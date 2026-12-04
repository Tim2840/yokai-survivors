// A7 驗收：天空（雲帶、月暈）與接地陰影的近景。用法：NODE_PATH=node_modules node scripts/shots/a7-sky-props.mjs <標籤> [theme]
// → screenshots/a7-<標籤>-{sky,sky2,lantern}.png
import { launch, openPage, startRun, VIEWPORTS } from '../regress/lib.mjs';
import { waitBlender } from './helpers.mjs';

const tag = process.argv[2] || 'now';
const theme = process.argv[3] || 'village';
const browser = await launch();
const ctx = await openPage(browser, VIEWPORTS[0], `?q=4&seed=93&model=blender&theme=${theme}`);
const { page } = ctx;
await startRun(ctx);
await waitBlender(page);
await page.evaluate(() => { const g = window.__game; g.god = true; g.clearEnemies(); g.freeze(true); });
const shot = async (name, x, z, yaw, pitch, dist) => {
  await page.evaluate(([x, z, yaw, pitch, dist]) => { const g = window.__game; g.freeze(false); g.teleport(x, z); g.setCamera(yaw, pitch, dist); g.freeze(true); g.render(); g.render(); }, [x, z, yaw, pitch, dist]);
  await page.screenshot({ path: `screenshots/a7-${tag}-${name}.png` });
};
await shot('sky', 0, 0, 140, 3, 8);     // 面向月亮（方位 140）、壓低俯角
await shot('sky2', 0, 0, 320, 3, 8);    // 背向月亮
await shot('lantern', 5, -3, 0, 40, 6); // 參道旁的石燈籠與小道具近景
await browser.close();
