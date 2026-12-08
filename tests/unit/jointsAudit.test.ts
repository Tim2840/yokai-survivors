import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';

/**
 * 關節稽核・零件版（docs/29 4e，D109）：tools/blender/build.py 的 JOINTS_PENDING 是「還沒改手臂、暫不擋匯出」的模型清單。
 * D109（2026-12-07）三隻都改完，清單清空、只准維持空的。另外守著三隻玩家角色都在匯出前跑關節稽核。
 */
const build = readFileSync('tools/blender/build.py', 'utf8');

describe('關節稽核', () => {
  it('暫不擋匯出的清單是空的（D109 三隻都改完；只准維持空的）', () => {
    expect(build).toMatch(/^JOINTS_PENDING = \{\}/m);
  });
  it('提燈小僧的關節稽核會擋匯出（沒有 pending）', () => {
    expect(build).toMatch(/joints\.run\(body, arm, CHOCHIN_JOINTS, names, '提燈小僧'.*pending=None\)/);
  });
  it('三隻玩家角色都在匯出前跑關節稽核，合併前先記零件編號', () => {
    for (const [spec, label] of [['CHOCHIN_JOINTS', '提燈小僧'], ['KAPPA_JOINTS', '河童'], ['ONI_JOINTS', '赤鬼']]) {
      expect(build).toContain(`joints.run(body, arm, ${spec}, names, '${label}'`);
    }
    expect(build.match(/names = joints\.tag\(b\.parts\)/g)?.length).toBe(3);
  });
  it('接縫檢查（docs/29 4e 第 7 項）：model:build 最後一步，三隻都在量的清單裡（只准變多）', () => {
    const pkg = JSON.parse(readFileSync('package.json', 'utf8'));
    expect(pkg.scripts['model:build']).toMatch(/seam-all\.mjs$/);
    const seam = readFileSync('scripts/shots/seam-all.mjs', 'utf8');
    const list = seam.match(/SEAM_MODELS = \[([^\]]*)\]/)?.[1] ?? '';
    for (const id of ['aka-oni', 'chochin-kozo', 'kappa']) expect(list).toContain(`'${id}'`);
  });
});
