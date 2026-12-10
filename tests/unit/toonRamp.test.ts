import { describe, it, expect } from 'vitest';
import { LOOKS, DEFAULT_LOOK } from '../../src/data/look';

/**
 * 卡通著色的柔化帶（D109 第六版，2026-12-10，主 session 同意 0.04）：預設畫面（cel）兩階之間 ±0.04 的 smoothstep，
 * 讓一體網格的明暗交界不沿著三角形走成折線色塊；像素風（jrpg）維持硬分階。寬到 0.1 以上分階感就沒了，所以守上限。
 */
describe('卡通著色的柔化帶', () => {
  it('預設畫面是 cel、柔化 0.04（0 < 值 ≤ 0.06）', () => {
    expect(DEFAULT_LOOK).toBe('cel');
    expect(LOOKS.cel.rampSoft).toBeGreaterThan(0);
    expect(LOOKS.cel.rampSoft).toBeLessThanOrEqual(0.06);
  });
  it('像素風（?look=jrpg）與 classic 維持硬分階', () => {
    expect(LOOKS.jrpg.rampSoft).toBe(0);
    expect(LOOKS.classic.rampSoft).toBe(0);
  });
});
