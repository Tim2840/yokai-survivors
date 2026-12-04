// 頭目的造型驗收（docs/37 7.8）：遊戲裡的大小（放大 2.4 倍），第 1 關退魔僧、第 2 關獵河武士，各拍「近景」「遊玩鏡頭」「放招（預告中）」。
// 用法：NODE_PATH=node_modules node scripts/shots/boss-shots.mjs <標籤> → screenshots/boss-<標籤>-<頭目>-{close,play,cast}.png
import { launch, openPage, startRun, press, waitState, VIEWPORTS } from '../regress/lib.mjs';
import { waitBlender, clearOverlays } from './helpers.mjs';

const tag = process.argv[2] || 'now';
const browser = await launch();
const ctx = await openPage(browser, VIEWPORTS[0], '?q=4&seed=93&model=blender');
const { page } = ctx;
await startRun(ctx);
await waitBlender(page);
async function shootBoss(name, cast) {
  await page.evaluate(() => { const g = window.__game; g.god = true; g.summonBoss(); });
  for (let k = 0; k < 60; k++) {
    if (await page.evaluate(() => window.__game.run.boss)) break;
    await page.evaluate(() => window.__game.advance(0.1));
  }
  await clearOverlays(page);
  await page.evaluate(() => { const g = window.__game; g.bossOnly(); g.bossTo(0, -3.2); g.advance(0.05); g.setCamera(0, 14, 5.5); g.freeze(true); g.render(); g.render(); });
  await page.screenshot({ path: `screenshots/boss-${tag}-${name}-close.png` });
  await page.evaluate(() => { const g = window.__game; g.freeze(false); g.bossTo(0, -4.5); g.setCamera(0, g.playCamera.pitch, g.playCamera.dist); g.freeze(true); g.render(); g.render(); });
  await page.screenshot({ path: `screenshots/boss-${tag}-${name}-play.png` });
  // 放招（預告中）：主 session 要的「頭目放招時」的畫面
  await page.evaluate((cast) => { const g = window.__game; g.freeze(false); g.bossTo(0, -4.5); g.bossCast(cast); g.advance(0.4); g.freeze(true); g.render(); g.render(); }, cast);
  await page.screenshot({ path: `screenshots/boss-${tag}-${name}-cast.png` });
  await page.evaluate(() => window.__game.freeze(false));
}
await shootBoss('taimasou', 'seal');
await page.evaluate(() => { const g = window.__game; g.clearStage(); g.advance(0.1); });
await page.waitForFunction(() => window.__game.screens.includes('intermission'), null, { timeout: 30000 });
await press(ctx, '#btn-inter-next');
await waitState(page, 'COMBAT');
await shootBoss('kawagari', 'net');
await ctx.close();
await browser.close();
