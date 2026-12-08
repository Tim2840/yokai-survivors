// model:build 的最後一步（docs/29 4e 第 7 項）：接縫檢查。不過的模型「不匯出」——還原成版本庫裡的檔案，並 exit 1。
// 要 vite：沒開就自己開一個（5173），量完關掉。
// SEAM_MODELS：已經改成「看不出接縫」做法的角色（D109 第四版：赤鬼先當樣張，主 session 看過再加提燈小僧、河童）。只准變多（tests/unit/jointsAudit.test.ts 守著）
import { execFileSync, spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
export const SEAM_MODELS = ['aka-oni'];
const TEX = { 'chochin-kozo': 'src/assets/textures/chochin-atlas.png', kappa: 'src/assets/textures/kappa-atlas.png', 'aka-oni': 'src/assets/textures/oni-atlas.png' };
const up = async () => { try { await fetch('http://localhost:5173/'); return true; } catch { return false; } };
let vite = null;
if (!(await up())) {
  vite = spawn('npx', ['vite', '--port', '5173'], { stdio: 'ignore', detached: true });
  for (let i = 0; i < 60 && !(await up()); i++) await new Promise((r) => setTimeout(r, 1000));
}
const failed = [];
for (const id of SEAM_MODELS) for (const f of ['', '-f1', '-f2']) {
  const glb = `src/assets/models/${id}${f}.glb`, ids = `screenshots/ids/${id}${f}-ids.glb`;
  if (!existsSync(ids)) { console.log(`   ✗ 找不到 ${ids}（build.py 沒匯出零件分類版）`); failed.push(glb); continue; }
  try { execFileSync('node', ['scripts/shots/seam.mjs', glb, ids, TEX[id]], { stdio: 'inherit', env: { ...process.env, NODE_PATH: 'node_modules' } }); }
  catch { failed.push(glb); }
}
if (vite) process.kill(-vite.pid);
if (failed.length) {
  for (const g of failed) { try { execFileSync('git', ['checkout', '--', g]); } catch {} }
  console.log(`接縫檢查：✗ ${failed.length} 個模型看得出接縫，不匯出（已還原成版本庫裡的檔案）：${failed.join('、')}`);
  process.exit(1);
}
console.log('接縫檢查：✓ 全部通過');
