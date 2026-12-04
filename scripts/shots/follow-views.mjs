// 遊戲中最常看的距離（docs/37 第 7 節 A4 驗收）：手機直式、預設的跟隨鏡頭（不改距離與俯角），站在幾個不同的地方各拍一張，
// 最後一張是滿場敵人（看地面精緻化之後敵人是否仍一眼可見）。
// 用法：NODE_PATH=node_modules node scripts/shots/follow-views.mjs <標籤> [額外網址參數，例 theme=shrine] → screenshots/follow-<標籤>-<位置>.png
import { launch, openPage, startRun, VIEWPORTS } from '../regress/lib.mjs';
import { waitBlender, clearOverlays } from './helpers.mjs';

const tag = process.argv[2] || 'now';
const extra = process.argv[3] ? `&${process.argv[3]}` : '';
const browser = await launch();
const ctx = await openPage(browser, VIEWPORTS[0], `?q=4&seed=93&model=blender${extra}`);
const { page } = ctx;
await startRun(ctx);
await waitBlender(page);
await page.evaluate(() => { const g = window.__game; g.god = true; g.clearEnemies(); });
// 位置：出生點、台地坡道的坡腳、地圖邊緣（看得到村落）
const spots = await page.evaluate(() => {
  const m = window.__game.map;
  const p = (m.plateaus ?? [])[0];
  const out = [['spawn', 0, 0, 0]];
  if (p) out.push(['ramp', p.x + Math.cos(p.rampDir) * (p.r + p.height * 1.6 + 4), p.z + Math.sin(p.rampDir) * (p.r + p.height * 1.6 + 4), Math.atan2(Math.cos(p.rampDir), Math.sin(p.rampDir)) * 180 / Math.PI]);
  out.push(['edge', 10, 54, 180]);
  return out;
});
for (const [name, x, z, yaw] of spots) {
  await page.evaluate(([x, z, yaw]) => { const g = window.__game; g.freeze(false); g.teleport(x, z); g.setCamera(yaw); g.freeze(true); g.render(); g.render(); }, [x, z, yaw]);
  await page.screenshot({ path: `screenshots/follow-${tag}-${name}.png` });
}
await page.evaluate(() => { const g = window.__game; g.freeze(false); g.teleport(0, 0); g.setCamera(0); g.spawn('villager', 60); g.spawn('ashigaru', 10); g.spawn('yumi', 6); g.tankEnemies(); for (let i = 0; i < 40; i++) g.advance(0.05); });
await clearOverlays(page);
await page.evaluate(() => { const g = window.__game; g.freeze(true); g.render(); g.render(); });
await page.screenshot({ path: `screenshots/follow-${tag}-busy.png` });
await browser.close();
