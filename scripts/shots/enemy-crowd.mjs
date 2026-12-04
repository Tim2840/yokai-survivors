// 敵人造型的驗收（docs/37 7.8）：①一隻的近景（臉、盔甲的貼圖）②同一種 200 隻滿場（手機直式、遊玩鏡頭：分不分得出來、會不會和地面混在一起）＋ draw call／三角形。
// ③ 60 隻剛圍過來（還沒擠成一圈）。
// 用法：NODE_PATH=node_modules node scripts/shots/enemy-crowd.mjs <標籤> <敵人 id，逗號分隔＝多種混合> [數量=200] → screenshots/crowd-<標籤>-{face,crowd,spread}.png
import { launch, openPage, startRun, VIEWPORTS } from '../regress/lib.mjs';
import { waitBlender } from './helpers.mjs';

const tag = process.argv[2] || 'now';
const ids = (process.argv[3] || 'ashigaru').split(','); // 逗號分隔 = 多種混合（數量平均分）
const id = ids[0];
const n = Number(process.argv[4] || 200);
const browser = await launch();
{
  const ctx = await openPage(browser, { name: 'desktop', width: 900, height: 900 }, '?q=4&seed=93&model=blender');
  const { page } = ctx;
  await startRun(ctx);
  await waitBlender(page);
  await page.addStyleTag({ content: 'body *:not(canvas){visibility:hidden !important} canvas{visibility:visible !important}' });
  await page.evaluate((id) => {
    const g = window.__game;
    g.god = true;
    g.clearEnemies();
    g.freeze(true);
    g.hidePlayer(true);
    const a = g.spawnAt(id[0], -0.55, -2.2, 0, 0);
    g.enemyYaw(a, 0);
    const b = g.spawnAt(id[1] ?? id[0], 0.75, -2.2, 0, 0);
    g.enemyYaw(b, 35);
    g.setCamera(0, 10, 0.55);
    g.render(); g.render();
  }, ids);
  await page.screenshot({ path: `screenshots/crowd-${tag}-face.png` });
  await ctx.close();
}
{
  const ctx = await openPage(browser, VIEWPORTS[0], '?q=4&seed=93&model=blender');
  const { page } = ctx;
  await startRun(ctx);
  await waitBlender(page);
  const perf = await page.evaluate(([id, n]) => {
    const g = window.__game;
    g.god = true;
    g.teleport(0, 0);
    g.setCamera(0, g.playCamera.pitch, g.playCamera.dist);
    for (const k of id) g.spawn(k, Math.round(n / id.length));
    g.tankEnemies();
    for (let i = 0; i < 60; i++) g.advance(0.05);
    g.freeze(true);
    g.render();
    g.render();
    return { ...g.perf, enemies: g.run.enemies.count ?? g.run.enemiesAlive };
  }, [ids, n]);
  await page.screenshot({ path: `screenshots/crowd-${tag}-crowd.png` });
  console.log(JSON.stringify(perf));
  await ctx.close();
}
{
  // ③ 比較常見的情況：60 隻剛圍過來（還沒擠成一圈），手機直式、預設跟隨鏡頭——一隻一隻分不分得出來
  const ctx = await openPage(browser, VIEWPORTS[0], '?q=4&seed=93&model=blender');
  const { page } = ctx;
  await startRun(ctx);
  await waitBlender(page);
  await page.evaluate((id) => {
    const g = window.__game;
    g.god = true;
    g.teleport(0, 0);
    g.setCamera(0, g.playCamera.pitch, g.playCamera.dist);
    for (const k of id) g.spawn(k, Math.round(60 / id.length));
    g.tankEnemies();
    for (let i = 0; i < 24; i++) g.advance(0.05);
    g.freeze(true);
    g.render();
    g.render();
  }, ids);
  await page.screenshot({ path: `screenshots/crowd-${tag}-spread.png` });
  await ctx.close();
}
await browser.close();
