// 地圖俯瞰（docs/37 第 7 節 A1 驗收）：把鏡頭拉到地圖上空往下看，看整張地圖的配置（村落、樹、道路、參道）。
// 為了拍得到整張地圖：鏡頭距離與俯角直接設（遊戲裡的上下限不管），霧暫時拿掉；只用在截圖，不改遊戲。
// 用法：NODE_PATH=node_modules node scripts/shots/map-overview.mjs <標籤> [種子] [額外網址參數，例 theme=bambooPath] → screenshots/overview-<標籤>.png
import { launch, openPage, startRun } from '../regress/lib.mjs';
import { waitBlender } from './helpers.mjs';

const tag = process.argv[2] || 'now';
const seed = process.argv[3] || '93';
const extra = process.argv[4] ? `&${process.argv[4]}` : ''; // 例 theme=bambooPath
const browser = await launch();
const ctx = await openPage(browser, { name: 'desktop', width: 1280, height: 1280 }, `?q=4&seed=${seed}&model=blender${extra}`);
const { page } = ctx;
await startRun(ctx);
await waitBlender(page);
for (const [name, yaw, pitch, dist] of [['top', 0, 89, 210], ['oblique', 30, 42, 120]]) {
  await page.evaluate(([yaw, pitch, dist]) => {
    const g = window.__game;
    g.god = true;
    g.clearEnemies();
    g.freeze(false);
    g.overviewCamera(yaw, pitch, dist);
    g.freeze(true);
    g.render();
    g.render();
  }, [yaw, pitch, dist]);
  await page.screenshot({ path: `screenshots/overview-${tag}-${name}.png` });
}
await browser.close();
