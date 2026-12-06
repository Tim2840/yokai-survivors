"""關節稽核（docs/29 第 4e 節，2026-12-05；使用者：「角色身體部位關節的部分要設定建模檢查，接合要自然」，docs/39）。

在 build.py 把身體綁上骨架、做完動畫之後、匯出之前呼叫 run()；任何一項不過就不匯出（exit 1）。
四項（第 4 項「關節特寫圖」在 scripts/shots/joints.mjs，由 model:turnaround 一起產生）：

  1. 連續：關節帶（同時被兩根骨頭影響、權重各 ≥ 0.2 的頂點）裡的頂點只在「一個」網格島上。
     沒有任何過渡權重（零件整塊綁在一根骨頭上＝現在的拼接做法）時，改量「關節中心 10 公分內、屬於這兩根骨頭的頂點」有幾個島，
     並且直接判不過：彎曲時一定會在接縫裂開（沒有頂點會被兩根骨頭一起拉）。
  2. 沒有折線：關節帶內相鄰兩面的法線夾角（最大值、第 95 百分位）≤ 35°；
     關節帶跨好幾個網格島時（球插在身體上），另外量「一個島的頂點貼到另一個島的表面」處兩邊法線的夾角——那就是接縫的折線，通常 60～90°。
  3. 彎曲不裂不穿：每個動畫取 8 個時間點擺姿勢，量關節帶：①翻面的三角形 ②三角形面積 ÷ 靜止姿勢的面積 在 0.3～3 之間
     ③頂點穿進身體（同一個網格島的另一側）的深度比靜止姿勢多出超過 2 公分。
配件（燈籠、武器、鐵鍊、腰帶、草鞋…）整塊綁在一根骨頭上，不會進關節帶，所以可以是分開的網格。
門檻放在 RULES；**不准為了過而放寬**（真的要改，在 docs/29 4e 寫原因）。
"""
import math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

RULES = {
    'band_weight': 0.2,      # 關節帶：兩根骨頭的權重都 ≥ 這個
    'fallback_radius': 0.10,  # 沒有過渡權重時，量關節中心多遠以內的頂點
    'crease_deg': 35.0,      # 相鄰面的法線夾角上限（最大值與第 95 百分位都要 ≤）
    'seam_gap': 0.015,       # 「貼到另一個島的表面」的距離
    'area_ratio': (0.3, 3.0),
    'penetration': 0.02,     # 公尺
    'poses_per_anim': 8,
}


def _weights(ob):
    names = {g.index: g.name for g in ob.vertex_groups}
    out = []
    for v in ob.data.vertices:
        w = {names[g.group]: g.weight for g in v.groups if g.weight > 0}
        s = sum(w.values())
        out.append({k: x / s for k, x in w.items()} if s > 0 else {})
    return out


def _islands(me):
    parent = list(range(len(me.vertices)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b:
            parent[a] = b
    return [find(i) for i in range(len(me.vertices))]


def _tri_list(me):
    tris = []
    for p in me.polygons:
        vs = list(p.vertices)
        for k in range(1, len(vs) - 1):
            tris.append((vs[0], vs[k], vs[k + 1]))
    return tris


def _normal(a, b, c):
    n = (b - a).cross(c - a)
    return n.normalized() if n.length > 1e-12 else Vector((0, 0, 0)), n.length / 2


def _inside_depth(bvh, p):
    """p 在封閉網格裡面嗎（往 +X 射線的交點數是奇數）；在裡面就回傳到表面的大約距離（六個方向第一個交點的最小值），否則 0"""
    hits, o, d = 0, p.copy(), Vector((1, 0.0013, 0.0007)).normalized()
    for _ in range(32):
        h = bvh.ray_cast(o, d)
        if h[0] is None:
            break
        hits += 1
        o = h[0] + d * 1e-5
    if hits % 2 == 0:
        return 0.0
    best = 1e9
    for dd in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        h = bvh.ray_cast(p, Vector(dd))
        if h[0] is not None:
            best = min(best, h[3])
    return 0.0 if best == 1e9 else best


def _pct(xs, q):
    if not xs:
        return 0.0
    s = sorted(xs)
    return s[min(len(s) - 1, int(round(q * (len(s) - 1))))]


def _tracks(arm):
    ad = arm.animation_data
    return [t for t in ad.nla_tracks] if ad else []


def audit_joints(ob, arm, joints):
    """ob：綁好骨架的身體網格（合併後，有 Armature 修飾器）；arm：骨架；joints：[(名稱, 骨頭A, 骨頭B)]，B 的頭 = 關節中心。
    回傳 (problems, rows)；rows：每個關節一列數字（給報告與 docs）。"""
    me = ob.data
    mw = ob.matrix_world
    W = _weights(ob)
    isl = _islands(me)
    rest = [mw @ v.co for v in me.vertices]
    tris = _tri_list(me)
    vtris = [[] for _ in rest]
    for ti, t in enumerate(tris):
        for v in t:
            vtris[v].append(ti)
    rest_n = [_normal(rest[a], rest[b], rest[c]) for a, b, c in tris]
    # 頂點法線（靜止）
    vn = [Vector((0, 0, 0)) for _ in rest]
    for (a, b, c), (n, ar) in zip(tris, rest_n):
        for v in (a, b, c):
            vn[v] += n * ar
    vn = [n.normalized() if n.length > 0 else Vector((0, 0, 1)) for n in vn]
    # 每個網格島自己的 BVH（量穿入用）
    by_isl = {}
    for ti, t in enumerate(tris):
        by_isl.setdefault(isl[t[0]], []).append(ti)

    problems, rows, bands = [], [], {}
    for name, A, B in joints:
        bw = RULES['band_weight']
        band = [i for i, w in enumerate(W) if w.get(A, 0) >= bw and w.get(B, 0) >= bw]
        blended = bool(band)
        if not blended:
            piv = arm.matrix_world @ arm.data.bones[B].head_local
            band = [i for i, w in enumerate(W) if w and max(w, key=w.get) in (A, B) and (rest[i] - piv).length <= RULES['fallback_radius']]
        islands = sorted(set(isl[i] for i in band))
        bset = set(band)
        # 2. 折線：關節帶內的相鄰面
        angles = []
        worst_at = None
        for e in me.edges:
            a, b = e.vertices
            if a not in bset or b not in bset:
                continue
            fs = [ti for ti in vtris[a] if b in tris[ti]]
            if len(fs) == 2:
                n1, n2 = rest_n[fs[0]][0], rest_n[fs[1]][0]
                if n1.length and n2.length:
                    ang = math.degrees(n1.angle(n2))
                    if not angles or ang > max(angles):
                        worst_at = (rest[a] + rest[b]) / 2
                    angles.append(ang)
        # 跨島的接縫：一個島的頂點貼到另一個島的表面
        seam = []
        if len(islands) > 1:
            for k in islands:
                others = [ti for j in islands if j != k for ti in by_isl.get(j, [])]
                if not others:
                    continue
                bvh = BVHTree.FromPolygons(rest, [tris[ti] for ti in others], all_triangles=True)
                for i in band:
                    if isl[i] != k:
                        continue
                    hit = bvh.find_nearest(rest[i])
                    if hit[0] is not None and hit[3] <= RULES['seam_gap']:
                        seam.append(math.degrees(vn[i].angle(hit[1])))
        allang = angles + seam
        rows.append({'關節': name, '骨頭': f'{A}→{B}', '過渡權重': blended, '關節帶頂點': len(band), '網格島數': len(islands),
                     '夾角最大': round(max(allang), 1) if allang else 0.0, '夾角P95': round(_pct(allang, 0.95), 1),
                     '接縫折線（跨島）最大': round(max(seam), 1) if seam else 0.0})
        if angles and max(angles) > RULES['crease_deg'] and worst_at is not None:
            rows[-1]['折線位置'] = f'({worst_at.x:.2f}, {worst_at.y:.2f}, {worst_at.z:.2f})'  # 修的時候知道從哪裡下手
        bands[name] = (band, blended)

    # 3. 彎曲：每個動畫 8 個姿勢
    tracks = _tracks(arm)
    dg = bpy.context.evaluated_depsgraph_get()
    sc = bpy.context.scene
    saved = [t.mute for t in tracks]
    worst = {name: {'翻面': 0, '面積比最小': 1.0, '面積比最大': 1.0, '穿入最大（公分）': 0.0} for name, _, _ in joints}
    rest_depth = {}
    isl_bvh_rest = {k: BVHTree.FromPolygons(rest, [tris[ti] for ti in ts], all_triangles=True) for k, ts in by_isl.items()}

    def depth_against(bvhs, i, p, n):
        # 只量頂點自己所在的網格島（規格：穿進「另一側身體」）。2026-12-05 以前也量其他網格島——赤鬼的虎皮腰布是開口的筒子，
        # 「點在不在裡面」的奇偶判斷對開口的網格沒有意義，量出 40 公分的假穿入
        q = p + n * 0.001
        t = bvhs.get(isl[i])
        return _inside_depth(t, q) if t is not None else 0.0

    for name, (band, _) in bands.items():
        for i in band:
            rest_depth[(name, i)] = depth_against(isl_bvh_rest, i, rest[i], vn[i])
    poses = 0
    for ti_, tr in enumerate(tracks):
        for t in tracks:
            t.mute = t is not tr
        st = tr.strips[0]
        f0, f1 = st.frame_start, st.frame_end
        for k in range(RULES['poses_per_anim']):
            f = f0 + (f1 - f0) * k / RULES['poses_per_anim']
            sc.frame_set(int(f), subframe=f - int(f))
            dg = bpy.context.evaluated_depsgraph_get()
            ev = ob.evaluated_get(dg)
            em = ev.to_mesh()
            P = [mw @ v.co for v in em.vertices]
            ev.to_mesh_clear()
            poses += 1
            # 每根骨頭的變形矩陣（旋轉部分）：算「這個面應該朝哪」
            R = {pb.name: (pb.matrix @ pb.bone.matrix_local.inverted()).to_3x3() for pb in arm.pose.bones}
            pn = [Vector((0, 0, 0)) for _ in P]
            for (a, b, c) in tris:
                n, ar = _normal(P[a], P[b], P[c])
                for v in (a, b, c):
                    pn[v] += n * ar
            pn = [n.normalized() if n.length > 0 else Vector((0, 0, 1)) for n in pn]
            isl_bvh = None
            for name, (band, _) in bands.items():
                bset = set(band)
                tset = set(ti for i in band for ti in vtris[i])
                wv = worst[name]
                for ti in tset:
                    a, b, c = tris[ti]
                    n0, a0 = rest_n[ti]
                    if a0 < 1e-10:
                        continue
                    n1, a1 = _normal(P[a], P[b], P[c])
                    exp = Vector((0, 0, 0))
                    for v in (a, b, c):
                        for bn, w in W[v].items():
                            if bn in R:
                                exp += (R[bn] @ n0) * w
                    if exp.length and n1.dot(exp) < 0:
                        wv['翻面'] += 1
                    r = a1 / a0
                    if r < wv['面積比最小']:
                        c = (rest[a] + rest[b] + rest[c]) / 3
                        wv['擠壓位置'] = f'{tr.name}@{f:.0f} ({c.x:.2f}, {c.y:.2f}, {c.z:.2f})'
                    wv['面積比最小'] = min(wv['面積比最小'], r)
                    wv['面積比最大'] = max(wv['面積比最大'], r)
                if isl_bvh is None:
                    isl_bvh = {k: BVHTree.FromPolygons(P, [tris[ti] for ti in ts], all_triangles=True) for k, ts in by_isl.items()}
                for i in bset:
                    d = depth_against(isl_bvh, i, P[i], pn[i]) - rest_depth[(name, i)]
                    if d * 100 > wv['穿入最大（公分）']:
                        wv['穿入最大（公分）'] = d * 100
                        # 最深的那一點在哪（靜止姿勢的座標）、哪個動畫的第幾格：修的時候知道從哪裡下手
                        wv['穿入位置'] = f'{tr.name}@{f:.0f} ({rest[i].x:.2f}, {rest[i].y:.2f}, {rest[i].z:.2f})'
    for t, m in zip(tracks, saved):
        t.mute = m
    sc.frame_set(1)

    lo, hi = RULES['area_ratio']
    for row in rows:
        w = worst[row['關節']]
        row.update({k: (round(v, 2) if isinstance(v, float) else v) for k, v in w.items() if k not in ('穿入位置', '擠壓位置')})
        if w.get('擠壓位置') and w['面積比最小'] < RULES['area_ratio'][0]:
            row['擠壓位置'] = w['擠壓位置']
        if w.get('穿入位置') and w['穿入最大（公分）'] > RULES['penetration'] * 100:
            row['穿入位置'] = w['穿入位置']
        row['姿勢數'] = poses
        n = row['關節']
        if row['關節帶頂點'] == 0:
            problems.append(f'{n}：找不到關節帶的頂點（骨頭名稱對嗎？）')
            continue
        if not row['過渡權重']:
            problems.append(f'{n}：沒有過渡權重（每個零件整塊綁在一根骨頭上）——彎曲時接縫一定會裂開；關節中心 10 公分內有 {row["網格島數"]} 個網格島')
        elif row['網格島數'] != 1:
            problems.append(f'{n}：關節帶跨 {row["網格島數"]} 個網格島（要 1 個：身體、手腳、脖子要是同一塊連續的網格）')
        if row['夾角最大'] > RULES['crease_deg'] or row['夾角P95'] > RULES['crease_deg']:
            problems.append(f'{n}：關節帶有折線——相鄰面的法線夾角最大 {row["夾角最大"]}°、第 95 百分位 {row["夾角P95"]}°（上限 {RULES["crease_deg"]:.0f}°）' + (f'；跨島接縫 {row["接縫折線（跨島）最大"]}°' if row['接縫折線（跨島）最大'] else ''))
        if row['翻面']:
            problems.append(f'{n}：彎曲時有 {row["翻面"]} 個三角形翻面')
        if not lo <= row['面積比最小'] or row['面積比最大'] > hi:
            problems.append(f'{n}：彎曲時三角形面積變成靜止的 {row["面積比最小"]}～{row["面積比最大"]} 倍（要在 {lo}～{hi}：太小擠成一團、太大撕開）')
        if row['穿入最大（公分）'] > RULES['penetration'] * 100:
            problems.append(f'{n}：彎曲時頂點穿進身體 {row["穿入最大（公分）"]} 公分（上限 {RULES["penetration"] * 100:.0f}）')
    return problems, rows


def run(ob, arm, joints, label, strict=True, pending=None):
    """pending：還沒輪到重做的模型（寫原因）：照樣量、照樣印紅字，但不擋匯出。清單在 build.py 的 JOINTS_PENDING，單元測試守著不准變多。"""
    problems, rows = audit_joints(ob, arm, joints)
    print(f'── 關節稽核（docs/29 4e）：{label} ──')
    for r in rows:
        print('   ' + '、'.join(f'{k} {v}' for k, v in r.items()))
    for p in problems:
        print(f'   ✗ {p}')
    if problems and pending:
        print(f'   結果：✗ 不通過（{len(problems)} 項）——暫不擋匯出：{pending}')
    else:
        print(f'   結果：{"✗ 不通過（" + str(len(problems)) + " 項）" if problems else "✓ 通過"}')
    if problems and strict and not pending:
        raise SystemExit(1)
    return problems, rows
