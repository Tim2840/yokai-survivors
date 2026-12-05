// 研究用（docs/38）：現在的模型 vs 研究樣本，同一個光、同一個材質、同樣 9 個視角，並排成一張。
// 用法：NODE_PATH=node_modules node research/model-gen/compare.mjs <輸出 png> <左 glb>:<current|baked> <右 glb>:<current|baked> …（要開著 vite 5173）
import { launch } from '../../scripts/regress/lib.mjs';
import { execFileSync } from 'node:child_process';
const [out, ...models] = process.argv.slice(2);
const VIEWS = [
  ['1 正面', 0, 3, 2.6], ['2 右前 45°', 45, 3, 2.6], ['3 右側', 90, 3, 2.6], ['4 背面', 180, 3, 2.6], ['5 左側', -90, 3, 2.6],
  ['6 左前 45°', -45, 3, 2.6], ['7 俯視', 0, 60, 3.2], ['8 臉部特寫', 0, 0, 1.2, false, 0.9], ['9 遊玩大小', 20, 35, 3.0, true],
];
const browser = await launch();
const files = [];
for (const [i, m] of models.entries()) {
  const [glb, kind] = m.split(':');
  const page = await browser.newPage({ viewport: { width: 440, height: 520 } });
  page.on('pageerror', (e) => console.error('頁面錯誤', e.message));
  await page.goto(`http://localhost:5173/research/model-gen/viewer.html?glb=${encodeURIComponent("/" + glb.replace(/^\//, ""))}&kind=${kind}${process.env.ATLAS ? `&atlas=${encodeURIComponent(process.env.ATLAS)}&glow=${encodeURIComponent(process.env.GLOW || '/src/assets/textures/black.png')}` : ''}`);
  await page.waitForFunction(() => window.__ready, null, { timeout: 120000 });
  console.log(glb, '三角形', await page.evaluate(() => window.__tris));
  for (const [k, v] of VIEWS.entries()) {
    await page.evaluate((v) => window.__view(...v), v);
    const f = `/tmp/cmp-${i}-${k}.png`;
    await page.screenshot({ path: f });
    files.push(f);
  }
  await page.close();
}
await browser.close();
execFileSync('python3', ['research/model-gen/compare_sheet.py', out, String(models.length), ...files], { stdio: 'inherit' });
console.log(out);
