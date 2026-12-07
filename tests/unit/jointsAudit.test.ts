import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';

/**
 * 關節稽核・零件版（docs/29 4e，D109）：tools/blender/build.py 的 JOINTS_PENDING 是「還沒改手臂、暫不擋匯出」的模型清單。
 * 只准變少：新角色、提燈小僧不能加進去；河童、赤鬼改完就要拿掉。另外守著三隻玩家角色都在匯出前跑關節稽核。
 */
const build = readFileSync('tools/blender/build.py', 'utf8');

describe('關節稽核', () => {
  it('暫不擋匯出的清單只有河童、赤鬼（只准變少）', () => {
    const block = build.match(/JOINTS_PENDING = \{([\s\S]*?)\n\}/)?.[1] ?? '';
    const keys = [...block.matchAll(/'([\w-]+)':/g)].map((m) => m[1]);
    for (const k of keys) expect(['kappa', 'aka-oni']).toContain(k);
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
});
