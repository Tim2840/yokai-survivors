import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';

/**
 * 關節稽核（docs/29 4e）：tools/blender/build.py 的 JOINTS_PENDING 是「還沒重做、暫不擋匯出」的模型清單。
 * 只准變少：新角色、提燈小僧、河童不能加進去；赤鬼重做完就要拿掉。另外守著三隻玩家角色都有呼叫關節稽核。
 */
const build = readFileSync('tools/blender/build.py', 'utf8');
const chochin = readFileSync('tools/blender/chochin.py', 'utf8');
const kappa = readFileSync('tools/blender/kappa.py', 'utf8');
const oni = readFileSync('tools/blender/oni.py', 'utf8');

describe('關節稽核', () => {
  it('暫不擋匯出的清單是空的（只准變少）', () => {
    const block = build.match(/JOINTS_PENDING = \{([\s\S]*?)\n\}/)?.[1] ?? '';
    const keys = [...block.matchAll(/'([\w-]+)':/g)].map((m) => m[1]);
    expect(keys).toEqual([]); // 三隻都重做成一整塊身體了（河童、赤鬼第二版 2026-12-05），清單只准是空的
  });
  it('提燈小僧、河童的關節稽核會擋匯出（沒有 pending）', () => {
    expect(chochin).toMatch(/M\.joints\.run\(mesh, arm, JOINTS, '提燈小僧'/);
    expect(chochin).not.toMatch(/M\.joints\.run\(.*pending/);
    expect(kappa).toMatch(/M\.joints\.run\(mesh, arm, JOINTS, '河童'/);
    expect(kappa).not.toMatch(/M\.joints\.run\(.*pending/);
  });
  it('三隻玩家角色都在匯出前跑關節稽核', () => {
    expect(oni).toMatch(/M\.joints\.run\(mesh, arm, JOINTS, '赤鬼'/);
    expect(oni).not.toMatch(/M\.joints\.run\(.*pending/);
  });
});
