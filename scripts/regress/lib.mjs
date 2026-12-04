// 回歸共用函式（docs/07 第 2 節的規則都在這裡落實）。
// - 三種畫面：手機直式、手機橫式、桌面；手機用觸控（tap），桌面用滑鼠（click）。
// - 每步有 stall 上限；卡住偵測：畫面狀態連續 N 輪沒變且還沒完成 → 失敗並印出最後狀態。
// - 收集 pageerror 與 console.error；任何一個都算失敗。
// - 無頭瀏覽器只有 1～2 FPS：一律用 waitForFunction 或 __game.advance 快進，不用固定等待。
import { chromium } from 'playwright';
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { browserChoice } from '../browser.mjs';

export const BASE = process.env.BASE_URL || 'http://localhost:5173/';
export const SHOTS = 'screenshots';

export const VIEWPORTS = [
  { name: 'phone-portrait', width: 390, height: 780, isMobile: true, hasTouch: true, deviceScaleFactor: 1 },
  { name: 'phone-landscape', width: 800, height: 390, isMobile: true, hasTouch: true, deviceScaleFactor: 1 },
  { name: 'desktop', width: 1280, height: 720, isMobile: false, hasTouch: false, deviceScaleFactor: 1 },
];

export async function launch() {
  return chromium.launch({ ...browserChoice(), args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] });
}

/** 開一頁；回傳 { page, errors, close } */
export async function openPage(browser, vp, query = '') {
  const { name, ...opts } = vp;
  const ctx = await browser.newContext({ viewport: { width: opts.width, height: opts.height }, isMobile: opts.isMobile, hasTouch: opts.hasTouch, deviceScaleFactor: opts.deviceScaleFactor });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));
  page.on('console', (m) => {
    if (m.type() === 'error') errors.push(`console.error: ${m.text()}`);
  });
  await page.goto(BASE + query, { waitUntil: 'load' });
  return { page, errors, vp: { name, ...opts }, close: () => ctx.close() };
}

/** 一步：超過 stall 秒就失敗（步驟接近 45 秒的要在登記時調大 stall） */
export async function step(label, fn, stallSec = 30) {
  let timer;
  const t0 = Date.now();
  try {
    return await Promise.race([
      fn(),
      new Promise((_, rej) => {
        timer = setTimeout(() => rej(new Error(`步驟「${label}」超過 ${stallSec} 秒（stall）`)), stallSec * 1000);
      }),
    ]);
  } finally {
    clearTimeout(timer);
    if (process.env.VERBOSE) console.log(`    · ${label}（${((Date.now() - t0) / 1000).toFixed(1)} 秒）`);
  }
}

export function expect(cond, msg) {
  if (!cond) throw new Error(`斷言失敗：${msg}`);
}

/** 等到 __game 出現且狀態是 state */
export async function waitState(page, state, timeout = 20000) {
  await page.waitForFunction((s) => window.__game && window.__game.state === s, state, { timeout });
}

/** 用玩家的方式點：手機 tap、桌面 click。目標要看得見、在畫面內、沒被蓋住。 */
export async function press(ctx, selector) {
  const { page, vp } = ctx;
  const el = page.locator(selector).first();
  await el.waitFor({ state: 'visible', timeout: 10000 });
  const box = await el.boundingBox();
  expect(box, `${selector} 沒有位置`);
  const x = box.x + box.width / 2;
  const y = box.y + box.height / 2;
  expect(x >= 0 && y >= 0 && x <= vp.width && y <= vp.height, `${selector} 在畫面外（${vp.name}）`);
  const top = await page.evaluate(([px, py, sel]) => {
    const hit = document.elementFromPoint(px, py);
    const target = document.querySelector(sel);
    return !!hit && !!target && (hit === target || target.contains(hit));
  }, [x, y, selector]);
  if (!top) {
    // 找出是誰蓋住（診斷用）
    const who = await page.evaluate(([px, py]) => { const h = document.elementFromPoint(px, py); return h ? `${h.tagName}#${h.id}.${h.className}` + ' / 畫面：' + JSON.stringify(window.__game ? window.__game.screens : null) : 'null'; }, [x, y]);
    expect(false, `${selector} 被別的東西蓋住（${vp.name}）：蓋住的是 ${who}`);
  }
  if (vp.hasTouch) await page.touchscreen.tap(x, y);
  else await page.mouse.click(x, y);
}

/**
 * 卡住偵測：每輪呼叫 act()，再用 snapshot() 取畫面狀態字串；done(snap) 為真就結束。
 * 連續 maxSame 輪狀態沒變 → 失敗並印出最後狀態。
 */
export async function untilDone({ snapshot, act, done, maxSame = 12, maxRounds = 200 }) {
  let last = '';
  let same = 0;
  for (let i = 0; i < maxRounds; i++) {
    const snap = await snapshot();
    if (done(snap)) return snap;
    same = snap === last ? same + 1 : 0;
    if (same >= maxSame) throw new Error(`卡住：狀態連續 ${maxSame} 輪沒變\n${snap}`);
    last = snap;
    await act(snap);
  }
  throw new Error(`超過 ${maxRounds} 輪還沒完成`);
}

export async function shot(ctx, name) {
  mkdirSync(SHOTS, { recursive: true });
  await ctx.page.evaluate(() => window.__game && window.__game.render());
  const file = join(SHOTS, `${name}-${ctx.vp.name}.png`);
  await ctx.page.screenshot({ path: file });
  return file;
}

export function reportErrors(ctx) {
  expect(ctx.errors.length === 0, `頁面錯誤（${ctx.vp.name}）：\n${ctx.errors.join('\n')}`);
}

/** 進一局：主選單 → 開始 → 選妖怪畫面 → 出發（全用真實點擊），等到 COMBAT。query 預設固定畫質與種子，結果可重現 */
export async function startRun(ctx) {
  await waitState(ctx.page, 'MENU');
  await press(ctx, '#btn-start');
  await ctx.page.waitForFunction(() => window.__game.screens.includes('setup'), null, { timeout: 10000 });
  await press(ctx, '#btn-setup-go');
  await waitState(ctx.page, 'COMBAT');
}

/** 畫面狀態字串（卡住偵測用）：目前看得到的畫面＋這一局的關鍵數字 */
export async function snapshotOf(page) {
  return page.evaluate(() => {
    const g = window.__game;
    const r = g.run;
    return JSON.stringify({ state: g.state, screens: g.screens, paused: g.paused, stage: r && r.stage, phase: r && r.phase, t: r && Math.floor(r.time), level: r && r.level, kills: r && r.kills, hp: r && Math.ceil(r.hp), pending: r && r.pending, picked: r && r.picked });
  });
}

/** 真實的觸控拖曳（CDP touch 事件 → 瀏覽器產生 pointerType = 'touch' 的指標事件）。Playwright 的 touchscreen 只有 tap，所以走 CDP */
export async function touchDrag(page, from, to, steps = 6) {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: from.x, y: from.y, id: 7 }] });
  for (let i = 1; i <= steps; i++) {
    const x = from.x + ((to.x - from.x) * i) / steps;
    const y = from.y + ((to.y - from.y) * i) / steps;
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x, y, id: 7 }] });
  }
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  await cdp.detach();
}

/** 滑鼠拖曳（按住左鍵）。把 yaw／pitch 變化回傳 */
export async function mouseDrag(page, from, to, steps = 6) {
  await page.mouse.move(from.x, from.y);
  await page.mouse.down();
  await page.mouse.move(to.x, to.y, { steps });
  await page.mouse.up();
}

const WALK_SIDES = [[-3, 0, 'KeyD', 1, 0], [3, 0, 'KeyA', -1, 0], [0, -3, 'KeyS', 0, 1], [0, 3, 'KeyW', 0, -1]];
/**
 * 傳送到 (x,z) 旁 3 公尺（挑沒被擋的一邊；鏡頭沒轉時螢幕方向 = 世界方向），再用真實輸入（鍵盤／搖桿）走到 0.8 公尺內放開。
 * 升級選卡跳出來（模擬暫停）就先停下來，回傳 false 讓呼叫端選完卡再走一次。
 */
export async function walkOnto(ctx, x, z, { press = true } = {}) {
  const { page, vp } = ctx;
  let side = null;
  for (const sd of WALK_SIDES) {
    const ok = await page.evaluate(([tx, tz]) => window.__game.teleport(tx, tz), [x + sd[0], z + sd[1]]);
    if (ok) { side = sd; break; }
  }
  expect(side, `目標四周都被擋住（${vp.name}）`);
  await page.evaluate(() => window.__game.advance(0.1));
  await page.evaluate(() => window.__game.freeze(true)); // 拖搖桿的幾幀不讓真實時間的迴圈走（見 j1）
  if (!vp.hasTouch) await page.keyboard.down(side[2]);
  else {
    const box = await page.locator('#stick-base').boundingBox();
    const sx = box.x + box.width / 2, sy = box.y + box.height / 2;
    await page.mouse.move(sx, sy);
    await page.mouse.down();
    await page.mouse.move(sx + side[3] * 40, sy + side[4] * 40, { steps: 4 });
  }
  let arrived = false;
  for (let i = 0; i < 20; i++) {
    await page.evaluate(() => window.__game.advance(0.1));
    if ((await page.evaluate(() => window.__game.screens)).includes('levelup')) break;
    const d = await page.evaluate(([tx, tz]) => { const r = window.__game.run; return Math.hypot(r.px - tx, r.pz - tz); }, [x, z]);
    if (d < 0.8) { arrived = true; break; }
  }
  if (!vp.hasTouch) await page.keyboard.up(side[2]);
  else await page.mouse.up();
  await page.evaluate(() => window.__game.freeze(false));
  // D99：走到要素上之後要按互動（桌面按 E、手機點「互動」鈕）
  if (arrived && press) await pressInteract(ctx);
  return arrived;
}

/** 按互動鍵（D99）：桌面按 E；手機點畫面上的「互動」鈕（要看得到才點，看不到就失敗）。沒有可以按的要素時不做事 */
export async function pressInteract(ctx) {
  const { page, vp } = ctx;
  await page.evaluate(() => { window.__game.advance(0.05); window.__game.render(); });
  const can = await page.evaluate(() => !document.querySelector('#btn-interact')?.classList.contains('hidden'));
  if (!can) return false;
  if (!vp.hasTouch) await page.keyboard.press('KeyE');
  else {
    const btn = page.locator('#btn-interact');
    expect(await btn.isVisible(), `「互動」鈕看不到（${vp.name}）`);
    // 鈕有呼吸動畫（Playwright 會判定「不穩定」一直等）：直接點中心，跟手指一樣；並確認沒被別的東西蓋住、沒超出畫面
    const b = await btn.boundingBox();
    expect(b && b.x >= 0 && b.y >= 0 && b.x + b.width <= vp.width + 1 && b.y + b.height <= vp.height + 1, `「互動」鈕超出畫面（${vp.name}）：${JSON.stringify(b)}`);
    const hit = await page.evaluate(([x, y]) => !!document.elementFromPoint(x, y)?.closest('#btn-interact'), [b.x + b.width / 2, b.y + b.height / 2]);
    expect(hit, `「互動」鈕被別的東西蓋住（${vp.name}）`);
    await page.touchscreen.tap(b.x + b.width / 2, b.y + b.height / 2);
  }
  await page.evaluate(() => { window.__game.advance(0.1); window.__game.render(); });
  return true;
}

/** HUD 頂端列沒有被中間的長提示擠壞：「能力」鈕只有一行字、血條夠長、三塊互不重疊、提示不蓋住兩側（全畫面尺寸都要過） */
export async function hudTopOk(ctx, label = '') {
  const { page, vp } = ctx;
  const r = await page.evaluate(() => {
    const box = (sel) => { const e = document.querySelector(sel); if (!e) return null; const b = e.getBoundingClientRect(); return { x: b.x, y: b.y, w: b.width, h: b.height }; };
    const ab = document.querySelector('#btn-abilities');
    const rg = document.createRange();
    rg.selectNodeContents(ab);
    const lines = new Set([...rg.getClientRects()].map((q) => Math.round(q.top))).size;
    // 頂端提示下面那些框（頭目血條、要素說明、箭頭、試煉、聯動）：看得到的才量（全掃，不列清單外的）
    const under = [...document.querySelectorAll('.hud-boss, .hud-element, .hud-portal, .hud-trial, .hud-synergy')]
      .filter((e) => !e.classList.contains('hidden') && e.getBoundingClientRect().width > 0)
      .map((e) => ({ id: e.id || e.className, ...box('#' + e.id) }));
    return { hp: box('.hud-hp'), bar: box('.hud-hp .bar'), wave: box('.hud-wave'), btns: box('.hud-btns'), note: document.querySelector('#wave-note')?.textContent ? box('#wave-note') : null, under, lines };
  });
  expect(r.lines === 1, `「能力」鈕被擠成 ${r.lines} 行（${vp.name}${label}）`);
  expect(r.bar && r.bar.w >= 40, `血條被擠太短（${vp.name}${label}）：${JSON.stringify(r.bar)}`);
  const ov = (a, b) => a && b && a.w > 0 && b.w > 0 && a.x < b.x + b.w - 1 && b.x < a.x + a.w - 1 && a.y < b.y + b.h - 1 && b.y < a.y + a.h - 1;
  expect(!ov(r.hp, r.wave) && !ov(r.wave, r.btns), `頂端列重疊（${vp.name}${label}）：${JSON.stringify(r)}`);
  expect(!ov(r.note, r.hp) && !ov(r.note, r.btns), `提示蓋住血條或右上的鈕（${vp.name}${label}）：${JSON.stringify(r)}`);
  for (const u of r.under) expect(!ov(r.note, u), `提示字蓋住 ${u.id}（${vp.name}${label}）：${JSON.stringify({ note: r.note, box: u })}`);
  for (let i = 0; i < r.under.length; i++) for (let k = i + 1; k < r.under.length; k++) expect(!ov(r.under[i], r.under[k]), `${r.under[i].id} 和 ${r.under[k].id} 重疊（${vp.name}${label}）：${JSON.stringify([r.under[i], r.under[k]])}`);
}
