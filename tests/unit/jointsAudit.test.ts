import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';

/**
 * 關節稽核（docs/29 4e）：tools/blender/build.py 的 JOINTS_PENDING 是「還沒重做、暫不擋匯出」的模型清單。
 * 只准變少：新角色、提燈小僧、河童不能加進去；赤鬼重做完就要拿掉。另外守著三隻玩家角色都有呼叫關節稽核。
 */
const build = readFileSync('tools/blender/build.py', 'utf8');
const chochin = readFileSync('tools/blender/chochin.py', 'utf8');
const kappa = readFileSync('tools/blender/kappa.py', 'utf8');

describe('關節稽核', () => {
  it('暫不擋匯出的清單只有赤鬼（只准變少）', () => {
    const block = build.match(/JOINTS_PENDING = \{([\s\S]*?)\n\}/)?.[1] ?? '';
    const keys = [...block.matchAll(/'([\w-]+)':/g)].map((m) => m[1]);
    for (const k of keys) expect(['aka-oni']).toContain(k); // 河童第二版（2026-12-05）重做完，已拿掉
  });
  it('提燈小僧、河童的關節稽核會擋匯出（沒有 pending）', () => {
    expect(chochin).toMatch(/M\.joints\.run\(mesh, arm, JOINTS, '提燈小僧'/);
    expect(chochin).not.toMatch(/M\.joints\.run\(.*pending/);
    expect(kappa).toMatch(/M\.joints\.run\(mesh, arm, JOINTS, '河童'/);
    expect(kappa).not.toMatch(/M\.joints\.run\(.*pending/);
  });
  it('三隻玩家角色都在匯出前跑關節稽核', () => {
    expect(build).toMatch(/joints\.run\(objs\[0\], arm, JOINTS_BASIC, '赤鬼'/);
  });
});
