// 角色轉檯圖（docs/29 模型驗收第二道）：固定 9 個視角，從「真正的正面」算起（讀角色面向，不靠猜角度），沒有 HUD。
// 正面、右前 45°、右側、背面、左側、左前 45°、俯視、臉部特寫、手機遊玩大小。每格左上角有標籤。
// 用法：NODE_PATH=node_modules node scripts/shots/turnaround.mjs <標籤> [look] [角色，例 kappa] → screenshots/turnaround-<標籤>.png
// **回報任何模型改動前一定要跑，並把整張圖逐格讀過**（只看斜前方一個角度，側面與背面的缺陷看不到）。
import { execFileSync } from 'node:child_process';
import { launch, openPage, startRun, waitState, press } from '../regress/lib.mjs';

const tag = process.argv[2] || 'now';
const look = process.argv[3] ?? 'cel';
const VIEWS = [
  { name: '1 正面', dyaw: 0, pitch: 3, dist: 2.6 },
  { name: '2 右前 45°', dyaw: 45, pitch: 3, dist: 2.6 },
  { name: '3 右側', dyaw: 90, pitch: 3, dist: 2.6 },
  { name: '4 背面', dyaw: 180, pitch: 3, dist: 2.6 },
  { name: '5 左側', dyaw: -90, pitch: 3, dist: 2.6 },
  { name: '6 左前 45°', dyaw: -45, pitch: 3, dist: 2.6 },
  { name: '7 俯視', dyaw: 0, pitch: 60, dist: 3.2 },
  { name: '8 臉部特寫', dyaw: 0, pitch: 0, dist: 1.95 },
  { name: '9 遊玩視角與大小', dyaw: 180, pitch: 0, dist: 0, play: true },
];
const browser = await launch();
const ctx = await openPage(browser, { name: 'desktop', width: 1280, height: 720 }, `?q=1&seed=93&model=blender&look=${look}`);
const { page } = ctx;
// 第 4 個參數：角色（kappa）；用真實點擊在開局畫面選
const yokai = process.argv[4] || '';
if (yokai) {
  await waitState(page, 'MENU');
  await press(ctx, '#btn-start');
  await page.waitForFunction(() => window.__game.screens.includes('setup'), null, { timeout: 10000 });
  await press(ctx, `.yokai-card[data-yokai="${yokai}"]`);
  await press(ctx, '#btn-setup-go');
  await waitState(page, 'COMBAT');
} else await startRun(ctx);
await page.waitForFunction(() => window.__game.blenderReady, null, { timeout: 30000 });
// 第 5 個參數：化身第幾階（D94）；先升上去，等化身造型換好
const form = Number(process.argv[5] || 0);
if (form > 0) {
  await page.evaluate((n) => { window.__game.toForm(n); window.__game.render(); }, form);
  for (let i = 0; i < 6; i++) await page.evaluate(() => { window.__game.advance(0.5); window.__game.render(); });
}
await page.evaluate(() => { const g = window.__game; g.god = true; g.clearEnemies(); g.driveWorld(1, 0.4); for (let i = 0; i < 8; i++) g.advance(0.1); g.driveWorld(null); for (let i = 0; i < 20; i++) g.advance(0.1); });
// 藏掉所有介面，只留畫布與標籤
await page.addStyleTag({ content: 'body *:not(canvas):not(#ta-label){visibility:hidden !important} canvas{visibility:visible !important} #ta-label{position:fixed;left:50%;top:8px;transform:translateX(-50%);z-index:99999;font:700 22px sans-serif;color:#fff;background:rgba(0,0,0,.65);padding:4px 12px;border-radius:8px;visibility:visible !important}' });
await page.evaluate(() => { const d = document.createElement('div'); d.id = 'ta-label'; document.body.appendChild(d); });
const files = [];
for (let k = 0; k < VIEWS.length; k++) {
  const v = VIEWS[k];
  await page.evaluate((v) => {
    const g = window.__game;
    const yaw = g.facingDeg + v.dyaw;
    if (v.play) g.setCamera(yaw, g.playCamera.pitch, g.playCamera.dist); else g.setCamera(yaw, v.pitch, v.dist);
    document.getElementById('ta-label').textContent = v.name;
    g.advance(0.02); g.render(); g.render();
  }, v);
  const f = `screenshots/turnaround-${tag}-${k + 1}.png`;
  await page.screenshot({ path: f });
  files.push(f);
}
await ctx.close();
await browser.close();
execFileSync('python3', ['scripts/shots/sheet.py', `screenshots/turnaround-${tag}.png`, ...files], { stdio: 'inherit' });
console.log(`screenshots/turnaround-${tag}.png`);
// 關節特寫（docs/29 4e 第 4 項）：同一隻、同一階的 .glb，肩、胯、脖子 × 靜止與兩個極端姿勢
const id = yokai || 'chochin-kozo';
const tex = { 'chochin-kozo': ['src/assets/textures/chochin-atlas.png', 'src/assets/textures/chochin-glow.png'], kappa: ['src/assets/textures/kappa-atlas.png', ''], 'aka-oni': ['src/assets/textures/oni-atlas.png', ''] }[id] ?? ['', ''];
execFileSync('node', ['scripts/shots/joints.mjs', `screenshots/joints-${tag}.png`, `src/assets/models/${id}${form ? `-f${form}` : ''}.glb`, ...tex], { stdio: 'inherit', env: { ...process.env } });
