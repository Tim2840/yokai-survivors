// 關節特寫圖（docs/29 4e 第 4 項）：肩、胯、脖子 × 靜止／兩個極端姿勢（走路動畫的兩端；脖子用待機的兩端）= 9 格，排成一張。
// **逐格讀完才能回報**：每格問「接縫看得到嗎？彎的時候有沒有裂、擠成一團、穿進身體？」
// 用法：NODE_PATH=node_modules node scripts/shots/joints.mjs <輸出 png> <glb> [atlas] [glow]（要開著 vite 5173）；model:turnaround 會自動跑
import { launch } from '../regress/lib.mjs';
import { execFileSync } from 'node:child_process';
const [out, glb, atlas = '', glow = ''] = process.argv.slice(2);
// 左肩從左前方、左胯從左側、脖子從右前方（鏡頭在 +Z = 角色正面）
const VIEWS = [
  ['左肩 靜止', 'armL', -50, 15, 1.05, null, 0], ['左肩 擺到前面', 'armL', -50, 15, 1.05, 'walk', 0.5], ['左肩 擺到後面', 'armL', -50, 15, 1.05, 'walk', 0],
  ['左胯 靜止', 'legL', -80, 5, 1.0, null, 0], ['左胯 腿往前', 'legL', -80, 5, 1.0, 'walk', 0], ['左胯 腿往後', 'legL', -80, 5, 1.0, 'walk', 0.5],
  ['脖子 靜止', 'head', 30, 10, 1.2, null, 0], ['脖子 待機一端', 'head', 30, 10, 1.2, 'idle', 0], ['脖子 待機另一端', 'head', 30, 10, 1.2, 'idle', 0.5],
];
const browser = await launch();
const page = await browser.newPage({ viewport: { width: 440, height: 440 } });
page.on('pageerror', (e) => console.error('頁面錯誤', e.message));
const u = (p) => (p ? encodeURIComponent('/' + p.replace(/^\//, '')) : '');
await page.goto(`http://localhost:5173/scripts/shots/joints.html?glb=${u(glb)}&atlas=${u(atlas)}&glow=${u(glow)}`);
await page.waitForFunction(() => window.__ready, null, { timeout: 120000 });
const files = [];
for (const [k, v] of VIEWS.entries()) {
  await page.evaluate((v) => window.__view(...v), v);
  const f = `/tmp/joints-${k}.png`;
  await page.screenshot({ path: f });
  files.push(f);
}
await browser.close();
execFileSync('python3', ['-c', `
import sys
from PIL import Image
fs = sys.argv[2:]
S = Image.new('RGB', (440 * 3, 440 * 3))
for i, f in enumerate(fs):
    S.paste(Image.open(f).convert('RGB'), ((i % 3) * 440, (i // 3) * 440))
S.save(sys.argv[1])`, out, ...files], { stdio: 'inherit' });
console.log(out);
