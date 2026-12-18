// w1：明度表（D110，docs/37 7.15；Tempest Tower 的 value chart 做法）。
// 遊玩畫面上「地面 → 外圈道具 → 敵人」的明度與飽和度要照表排：外圈道具比地面暗、敵人比地面亮又比地面鮮豔。
// 做法：截一張真正的畫面（沒有 HUD），再用同一個鏡頭畫一張「分區圖」（__game.roleMask：地面紅、外圈綠、敵人藍），逐像素對照取平均。
// 手機直式（主要客群）夜晚與黃昏各一張；站在地圖邊緣朝外看（看得到外圈林緣）、身邊放一圈敵人。
import { openPage, startRun, step, expect, reportErrors, VIEWPORTS } from './lib.mjs';
import { waitBlender } from '../shots/helpers.mjs';

export const meta = { id: 'w1', desc: '明度表：遊玩畫面上外圈道具比地面暗、敵人比地面亮又鮮豔（手機直式，夜晚與黃昏）', max: 240, stall: 60 };

/** 頁面裡算：兩張圖逐像素對照，回傳每一區的像素數、平均明度（0～1）、平均飽和度（HSV，0～1） */
async function measure(page, shotB64, maskUrl) {
  return page.evaluate(async ([a, b]) => {
    const load = (src) => new Promise((ok, no) => { const im = new Image(); im.onload = () => ok(im); im.onerror = no; im.src = src; });
    const [ia, ib] = await Promise.all([load('data:image/png;base64,' + a), load(b)]);
    const W = ib.width, H = ib.height;
    const px = (im) => { const c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d'); x.drawImage(im, 0, 0, W, H); return x.getImageData(0, 0, W, H).data; };
    const A = px(ia), B = px(ib);
    const acc = { ground: [0, 0, 0], outer: [0, 0, 0], enemy: [0, 0, 0] };
    for (let i = 0; i < A.length; i += 4) {
      const r = B[i], g = B[i + 1], bl = B[i + 2];
      // 只收「純」顏色的像素（邊緣混色的不要）
      const role = r > 200 && g < 50 && bl < 50 ? 'ground' : g > 200 && r < 50 && bl < 50 ? 'outer' : bl > 200 && r < 50 && g < 50 ? 'enemy' : null;
      if (!role) continue;
      const R = A[i] / 255, G = A[i + 1] / 255, Bb = A[i + 2] / 255;
      const mx = Math.max(R, G, Bb), mn = Math.min(R, G, Bb);
      const o = acc[role];
      o[0]++;
      o[1] += 0.2126 * R + 0.7152 * G + 0.0722 * Bb;
      o[2] += mx > 0 ? (mx - mn) / mx : 0;
    }
    const out = {};
    for (const [k, [n, l, s]] of Object.entries(acc)) out[k] = { n, L: n ? l / n : 0, S: n ? s / n : 0 };
    return out;
  }, [shotB64, maskUrl]);
}

export async function run(browser) {
  const vp = VIEWPORTS[0];
  for (const tod of ['night', 'dusk']) {
    const ctx = await openPage(browser, vp, `?q=4&seed=21&tod=${tod}&model=blender`);
    const { page } = ctx;
    try {
      await step(`${tod} 開局、等模型`, async () => {
        await startRun(ctx);
        await waitBlender(page);
      }, 50);
      await step(`${tod}：站在地圖邊緣朝外、身邊一圈敵人，量三區的明度與飽和度`, async () => {
        await page.evaluate(() => {
          const g = window.__game;
          g.god = true;
          g.clearEnemies();
          g.teleport(0, -50);
          g.advance(0.3);
          g.spawn('villager', 8);
          g.spawn('ashigaru', 6);
          g.advance(1.2);
          g.setCamera(0, 30, 9);
          g.advance(0.05);
          g.freeze(true);
          g.render();
          g.render();
        });
        await page.addStyleTag({ content: 'body *:not(canvas){visibility:hidden !important} canvas{visibility:visible !important}' });
        await page.evaluate(() => window.__game.render());
        const shotB64 = (await page.locator('canvas').first().screenshot()).toString('base64');
        const mask = await page.evaluate(() => window.__game.roleMask());
        const m = await measure(page, shotB64, mask);
        const f = (o) => `L ${o.L.toFixed(3)}、S ${o.S.toFixed(3)}（${o.n} px）`;
        console.log(`    ${tod}：地面 ${f(m.ground)}；外圈 ${f(m.outer)}；敵人 ${f(m.enemy)}`);
        expect(m.ground.n > 5000 && m.outer.n > 500 && m.enemy.n > 500, `分區像素太少（畫面沒拍到外圈或敵人）：${JSON.stringify(m)}`);
        expect(m.outer.L < m.ground.L, `外圈道具（${m.outer.L.toFixed(3)}）沒有比地面（${m.ground.L.toFixed(3)}）暗`);
        expect(m.enemy.L > m.ground.L, `敵人（${m.enemy.L.toFixed(3)}）沒有比地面（${m.ground.L.toFixed(3)}）亮`);
        expect(m.enemy.S > m.ground.S, `敵人（${m.enemy.S.toFixed(3)}）沒有比地面（${m.ground.S.toFixed(3)}）鮮豔`);
      });
      reportErrors(ctx);
    } finally {
      await ctx.close();
    }
  }
}
