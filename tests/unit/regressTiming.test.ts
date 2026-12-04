import { describe, it, expect } from 'vitest';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

/**
 * 回歸腳本的時間穩定性（2026-12-04，j1／e4 在慢的機器必紅）：
 * 有「預告後才落下的攻擊」（封魔陣、陰陽師紅圈…）又用真實輸入（拖搖桿、按鍵）的腳本，
 * 一定要用 __game.freeze(true) 凍住真實時間的迴圈，只靠 advance 前進——拖搖桿、截圖都花真實時間，
 * 迴圈每幀最多走 0.1 秒，攻擊會在量血量之前就落下。
 */
const DIR = 'scripts/regress';
const TIMED = /bossCast\(|curseZones|windup/;
const REAL_INPUT = /#stick-base|keyboard\.down\(/;

describe('回歸腳本：有預告攻擊＋真實輸入就要凍住真實時間', () => {
  it('全掃 scripts/regress', () => {
    const bad: string[] = [];
    for (const f of readdirSync(DIR).filter((n) => n.endsWith('.mjs') && n !== 'lib.mjs')) {
      const s = readFileSync(join(DIR, f), 'utf8');
      if (TIMED.test(s) && REAL_INPUT.test(s) && !/freeze\(true\)/.test(s)) bad.push(f);
    }
    expect(bad, `這些腳本要加 __game.freeze(true)：${bad.join('、')}`).toEqual([]);
  });
});
