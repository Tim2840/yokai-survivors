import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';

/**
 * 關節稽核（docs/29 4e）。D109 第六版（2026-12-10）起三隻玩家角色的軀幹＋手臂（提燈小僧：衣身＋袖子）是一體網格（tools/blender/fuse.py），
 * 稽核換成一體網格版 joints.run_fused（截面連續、擺手 ±45° 不自交、蒙皮後不破面）；零件版 joints.run 只留在自我測試裡當「舊做法要被抓到」的對照。
 * 這裡守著：三隻都融合、都跑一體網格版稽核且會擋匯出、自我測試證明零件拼接會被抓到、接縫檢查照跑。
 */
const build = readFileSync('tools/blender/build.py', 'utf8');
const selftest = readFileSync('tools/blender/audit_selftest.py', 'utf8');
const joints = readFileSync('tools/blender/joints.py', 'utf8');

describe('關節稽核', () => {
  it('三隻玩家角色的軀幹與手臂都融成一個網格（fuse.fuse）', () => {
    for (const [key, name] of [['chochin', 'robebody'], ['kappa', 'body'], ['oni', 'body']]) {
      expect(build).toMatch(new RegExp(`fuse\\.fuse\\(b, \\{[^}]*\\}, '${name}'[^\\n]*FUSE_TRIS\\['${key}'\\]`));
    }
  });
  it('三隻都在匯出前跑一體網格版關節稽核（不准關掉擋匯出），合併前先記零件編號', () => {
    for (const label of ['提燈小僧', '河童', '赤鬼']) {
      const line = build.split('\n').find((l) => l.includes('joints.run_fused(body, arm, fused_spec(') && l.includes(`'${label}'`));
      expect(line, label).toBeTruthy();
      expect(line).not.toMatch(/strict\s*=\s*False/);
    }
    expect(build.match(/names = joints\.tag\(b\.parts\)/g)?.length).toBe(3);
  });
  it('第七版：河童、赤鬼的手不融合、開手掌平滑與正面外輪廓檢查；門檻只准變嚴', () => {
    for (const key of ['kappa', 'oni']) {
      const call = build.match(new RegExp(`fuse\\.fuse\\(b, \\{([^}]*)\\}, 'body'[^\\n]*FUSE_TRIS\\['${key}'\\]`))?.[1] ?? '';
      expect(call, key).not.toContain("'palm'");
      expect(build).toMatch(new RegExp(`fused_spec\\('${key}'[^\\n]*hand_smooth=True, front_check=True`));
    }
    const rules = joints.match(/FUSED_RULES = \{([^}]*)\}/)?.[1] ?? '';
    expect(Number(rules.match(/'hand_dev': ([0-9.]+)/)?.[1])).toBeLessThanOrEqual(0.001);
    const fd = rules.match(/'front_deg': \(([0-9.]+), ([0-9.]+)\)/);
    expect(Number(fd?.[1])).toBeGreaterThanOrEqual(15);
    expect(Number(fd?.[2])).toBeLessThanOrEqual(25);
    expect(Number(rules.match(/'front_grow': ([0-9.]+)/)?.[1])).toBeLessThanOrEqual(0.03);
    expect(selftest).toContain("fused_body('v6')");
    expect(selftest).toContain("fused_body('v7')");
    expect(selftest).toContain('像墊肩的平台');
    expect(build).toMatch(/fused_spec\('kappa'[^\n]*shoulder_check=True[^\n]*flat_check=True/);
    expect(build).toMatch(/fused_spec\('oni'[^\n]*flat_check=True/);
    expect(Number(rules.match(/'flat_deg': ([0-9.]+)/)?.[1])).toBeGreaterThanOrEqual(1.5);
    expect(Number(rules.match(/'flat_cell': ([0-9.]+)/)?.[1])).toBeLessThanOrEqual(0.03);
    expect(selftest).toContain("fused_body('v9')");
    expect(selftest).toContain('肩膀的大片平面');
    expect(build).toMatch(/sdf=sdf_body\('kappa'\)/);
    expect(build).toMatch(/fused_spec\('oni'[^\n]*gap_check=True/);
    expect(Number(rules.match(/'gap_len': ([0-9.]+)/)?.[1])).toBeGreaterThanOrEqual(0.03);
    expect(Number(rules.match(/'gap_w': ([0-9.]+)/)?.[1])).toBeGreaterThanOrEqual(0.008);
    expect(Number(rules.match(/'cloth_over': ([0-9.]+)/)?.[1])).toBeLessThanOrEqual(0.01);
    expect(selftest).toContain('讀不出是一根手臂');
    expect(build).toMatch(/sdf=sdf_body\('oni'\)/);
    expect(build).toMatch(/fused_spec\('oni'[^\n]*shoulder_check=True/);
    expect(Number(rules.match(/'shelf_len': ([0-9.]+)/)?.[1])).toBeLessThanOrEqual(0.015);
    expect(Number(rules.match(/'shelf_deg': ([0-9.]+)/)?.[1])).toBeGreaterThanOrEqual(10);
    expect(Number(rules.match(/'bump_deg': ([0-9.]+)/)?.[1])).toBeLessThanOrEqual(10);
    expect(selftest).toContain('手掌表面不平滑');
  });
  it('預覽開關（JPREVIEW）只在建模時用，model:build 不帶', () => {
    const pkg = JSON.parse(readFileSync('package.json', 'utf8'));
    expect(pkg.scripts['model:build']).not.toMatch(/JPREVIEW/);
  });
  it('一體網格版的門檻：相鄰截面 ≤ 20%、擺手 ±45°、面積比 0.3～3（只准變嚴）', () => {
    const rules = joints.match(/FUSED_RULES = \{([^}]*)\}/)?.[1] ?? '';
    expect(Number(rules.match(/'step': ([0-9.]+)/)?.[1])).toBeLessThanOrEqual(0.2);
    expect(Number(rules.match(/'swing_deg': ([0-9.]+)/)?.[1])).toBeGreaterThanOrEqual(45);
    const area = rules.match(/'area_ratio': \(([0-9.]+), ([0-9.]+)\)/);
    expect(Number(area?.[1])).toBeGreaterThanOrEqual(0.3);
    expect(Number(area?.[2])).toBeLessThanOrEqual(3);
  });
  it('自我測試：零件拼接（第五版做法）要被一體網格版稽核抓到、融合後要通過；model:build 先跑自我測試', () => {
    expect(selftest).toContain("joints.audit_fused(*fused_body('v9'))");
    expect(selftest).toContain("joints.audit_fused(*fused_body('parts'))");
    expect(selftest).toContain('靜止時肩膀一帶就有');
    const pkg = JSON.parse(readFileSync('package.json', 'utf8'));
    expect(pkg.scripts['model:build']).toMatch(/^python3 tools\/blender\/audit_selftest\.py/);
  });
  it('接縫檢查（docs/29 4e 第 7 項）：model:build 最後一步，三隻都在量的清單裡（只准變多）', () => {
    const pkg = JSON.parse(readFileSync('package.json', 'utf8'));
    expect(pkg.scripts['model:build']).toMatch(/seam-all\.mjs$/);
    const seam = readFileSync('scripts/shots/seam-all.mjs', 'utf8');
    const list = seam.match(/SEAM_MODELS = \[([^\]]*)\]/)?.[1] ?? '';
    for (const id of ['aka-oni', 'chochin-kozo', 'kappa']) expect(list).toContain(`'${id}'`);
  });
});
