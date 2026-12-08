// 接縫看得出來嗎（docs/29 4e 第 7 項，D109 第四版；使用者：「手臂還是跟身體分離」）：
// 用遊戲同一個卡通材質（joints.html 的 lit()）算圖，沿著「軀幹↔手臂」「手臂↔手掌」的交界量兩側的明暗跳變；超過門檻就失敗（exit 1）。
// 零件分類版的模型（*-ids.glb）由 build.py 匯出到 screenshots/ids/。要開著 vite 5173。
// 用法：NODE_PATH=node_modules node scripts/shots/seam.mjs <glb> <ids.glb> [atlas] [--json]
import { launch } from './../regress/lib.mjs';
const args = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const [glb, ids, atlas = ''] = args;
// 門檻（0～255 的亮度差，交界兩側各往內 3 像素）：所有視角合起來的平均、第 90 百分位，以及最差那個視角的平均。
// 平均、第 90 百分位、最差視角都先扣掉「底噪」（同一塊上、交界附近相隔同樣距離的差：貼圖花紋、著色漸層），量的是接縫本身。
// 怎麼定的（2026-12-08，赤鬼）：main 上的版本（v108）肩 7.0／17.6、手腕 15.1／27.1 → 紅；第四版樣張 肩 1.7、手腕 3.8 → 綠，關節特寫肉眼看不出接縫。
// 卡通著色的明暗分界線剛好壓在交界上時會有幾個很大的差（單一視角的第 90 百分位會到 20），所以第 90 百分位用合起來的
export const SEAM = { mean: 4.5, p90: 12, viewMean: 8 };
// 左肩從左前、左側、正面；右肩從右前、右側；靜止＋走路兩端
const VIEWS = [];
for (const [bone, yaws] of [['armL', [-50, -90, -15]], ['armR', [50, 90]]]) for (const yaw of yaws) for (const [clip, t] of [[null, 0], ['walk', 0], ['walk', 0.5]]) VIEWS.push([bone, yaw, 12, 1.0, clip, t]);
const browser = await launch();
const page = await browser.newPage({ viewport: { width: 440, height: 440 } });
const u = (p) => (p ? '/' + p.replace(/^\/+/, '') : '');
await page.goto(`http://localhost:5173/scripts/shots/joints.html?glb=${u(glb)}&atlas=${u(atlas)}&ids=${u(ids)}`);
await page.waitForFunction(() => window.__ready === true, null, { timeout: 60000 });
const res = { shoulder: [], wrist: [] };
for (const v of VIEWS) {
  const r = await page.evaluate((v) => window.__seam(...v), v);
  for (const k of ['shoulder', 'wrist']) if (r[k].n >= 20) res[k].push({ view: v.slice(0, 2).join(' ') + (v[4] ? ` ${v[4]}@${v[5]}` : ''), ...r[k] });
}
await browser.close();
const problems = [];
const summary = {};
const name = { shoulder: '肩（軀幹↔手臂）', wrist: '手腕（手臂↔手掌）' };
for (const k of ['shoulder', 'wrist']) {
  const rows = res[k];
  const all = rows.flatMap((r) => r.raw).sort((p, q) => p - q);
  const ref = rows.flatMap((r) => r.ref).sort((p, q) => p - q);
  const q = (v, f) => (v.length ? v[Math.floor(f * (v.length - 1))] : 0);
  const avg = (v) => v.reduce((p, x) => p + x, 0) / Math.max(1, v.length);
  // 扣掉底噪（同一塊上相隔同樣距離的差：貼圖花紋、卡通著色本身的漸層）
  const noise = avg(ref), noise90 = q(ref, 0.9);
  const mean = Math.max(0, avg(all) - noise);
  const p90 = Math.max(0, q(all, 0.9) - noise90);
  // 最差視角只看取樣 ≥ 50 的視角：交界被配件擋掉大半時（河童左手的小黃瓜）剩下二十幾個點，平均很不穩；這些點照樣算進合起來的平均與第 90 百分位
  const worst0 = rows.filter((r) => r.n >= 50).reduce((p, r) => (r.mean > p.mean ? r : p), { mean: 0, view: '', ref: [] });
  const worst = { ...worst0, mean: Math.max(0, worst0.mean - (worst0.ref.length ? avg(worst0.ref) : noise)) };
  summary[k] = { 視角數: rows.length, 取樣: all.length, 底噪平均: +noise.toFixed(1), 平均: +mean.toFixed(1), 第90百分位: +p90.toFixed(1), 最差視角平均: +worst.mean.toFixed(1), 最差視角: worst.view };
  if (!rows.length) {
    // 手腕被配件整圈蓋住（赤鬼化身的金手環）：看不到交界＝看不到接縫；肩找不到交界就是模型或分類錯了
    if (k === 'wrist') { summary[k].備註 = '手腕的交界被配件蓋住，看不到'; continue; }
    problems.push(`${name[k]}：找不到交界（零件分類版的模型對嗎？）`); continue;
  }
  // 交界大部分被配件擋住（取樣 < 150：河童化身二的水環＋小黃瓜）量不準——手臂和同一隻的一般型完全一樣，seam-all 一定會量一般型，那裡要過
  if (all.length < 150) { summary[k].備註 = `取樣只有 ${all.length}（交界大多被配件擋住），以一般型的結果為準`; continue; }
  if (mean > SEAM.mean) problems.push(`${name[k]}：交界兩側的明暗平均差 ${mean.toFixed(1)}（上限 ${SEAM.mean}）——看得出是兩塊零件`);
  if (p90 > SEAM.p90) problems.push(`${name[k]}：明暗差第 90 百分位 ${p90.toFixed(1)}（上限 ${SEAM.p90}）`);
  if (worst.mean > SEAM.viewMean) problems.push(`${name[k]}：最差的視角（${worst.view}）平均差 ${worst.mean.toFixed(1)}（上限 ${SEAM.viewMean}）`);
}
console.log(`── 接縫檢查（docs/29 4e 第 7 項）：${glb} ──`);
for (const [k, v] of Object.entries(summary)) console.log(`   ${k === 'shoulder' ? '肩' : '手腕'}：${JSON.stringify(v)}`);
for (const p of problems) console.log(`   ✗ ${p}`);
console.log(`   結果：${problems.length ? `✗ 不通過（${problems.length} 項）` : '✓ 通過'}`);
if (process.argv.includes('--json')) console.log(JSON.stringify(Object.fromEntries(Object.entries(res).map(([k, v]) => [k, v.map(({ raw, ref, ...r }) => r)]))));
process.exit(problems.length ? 1 : 0);
