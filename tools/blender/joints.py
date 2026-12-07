"""關節稽核・零件版（docs/29 第 4e 節；D109，2026-12-07）。

使用者 2026-12-07：「我想退回以前的建模方式」＋「手臂跟手掌部分直接連接身體顯得有些怪異」。
身體回到零件組合（每個零件整塊綁在一根骨頭上），所以第一版（一整塊網格）的「關節帶同一個網格島」「關節帶法線夾角」兩項不適用：
零件做法的接縫本來就是兩個網格島、本來就有折線，要求它們等於要求回到一整塊身體。改成量零件做法看得到的毛病：

  ① 肩：手臂的轉軸（骨頭的頭）在軀幹最上面 25% 的高度內；有一顆「肩頭」零件包住轉軸（中心離轉軸 ≤ 半徑的一半），
     肩頭埋進軀幹的深度在半徑的 25%～90%（太淺＝浮在外面分離、太深＝整顆埋進去等於沒有）；手臂其他零件靜止時穿進軀幹 ≤ 2 公分。
  ② 靜止下垂角：肩（轉軸）→ 手掌中心 與正下方的夾角 15°～40°（不是水平橫伸，也不是貼死在身體上）。
  ③ 手腕：要有手腕零件，手腕半徑 < 手掌、< 上臂（量的是零件頂點到「沿手臂方向、過零件中心的直線」的平均距離）；
     手掌不貼在身體上（離軀幹 ≥ 1 公分）。
  ④ 動畫：每個動畫（NLA 軌）取 8 個時間點擺姿勢：肩頭仍然埋在軀幹裡（沒有縫隙）、手臂穿進軀幹 ≤ 2 公分；
     胯：腿的零件仍然碰得到軀幹（沒有縫隙）、穿進軀幹 ≤ 2 公分。
     「穿進」只量靜止時露在外面的頂點（靜止時就藏在軀幹裡的腿根、袖根本來就看不到，轉得更深也看不到）；
     胯另外不算「從軀幹底面鑽進去」的（腿根收進圓肚子／衣襬底下，遊戲鏡頭在上方看不到），只算從側面、上面穿進去的。
  ⑤ 關節特寫圖：scripts/shots/joints.mjs（model:turnaround 一起產生）。
任何一項不過就不匯出（exit 1）。門檻放在 RULES；**不准為了過而放寬**（真的要改，在 docs/29 4e 寫原因）。

用法（build.py）：names = joints.tag(b.parts) → b.join → 骨架、bind、動畫 → joints.run(ob, arm, SPEC, names, label)。
tag() 在每個零件的頂點上記「零件編號」（網格屬性 jpart），合併之後還分得出哪個頂點是哪個零件；run() 量完就刪掉這個屬性（不匯出）。
"""
import math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

RULES = {
    'shoulder_top': 0.25,         # 肩的轉軸在軀幹最上面這個比例的高度內
    'cap_center': 0.5,            # 肩頭中心離轉軸 ≤ 肩頭半徑 × 這個
    'cap_overlap': (0.25, 0.9),   # 肩頭埋進軀幹的深度 ÷ 肩頭半徑
    'hang_deg': (15.0, 40.0),     # 靜止下垂角
    'palm_gap': 0.01,             # 手掌離軀幹至少（公尺）
    'seam_gap': 0.005,            # 胯：腿離軀幹超過這個＝縫隙
    'penetration': 0.02,          # 公尺
    'poses_per_anim': 8,
}
ATTR = 'jpart'


def base(name):
    return name.split('.')[0]


def tag(parts):
    """合併前呼叫：每個零件的頂點記上零件編號；回傳編號 → 零件名"""
    names = []
    for i, o in enumerate(parts):
        a = o.data.attributes.new(ATTR, 'INT', 'POINT')
        for d in a.data:
            d.value = i
        names.append(base(o.name))
    return names


def _bone_of(ob):
    gi = {g.index: g.name for g in ob.vertex_groups}
    out = []
    for v in ob.data.vertices:
        best = max(v.groups, key=lambda g: g.weight, default=None)
        out.append(gi[best.group] if best else None)
    return out


def _tris(me):
    out = []
    for p in me.polygons:
        vs = list(p.vertices)
        for k in range(1, len(vs) - 1):
            out.append((vs[0], vs[k], vs[k + 1]))
    return out


def _signed(bvhs, p, normal=False):
    """p 到軀幹表面的有號距離（外面正、裡面負）。bvhs：每個封閉零件一棵；單一零件用最近那一面的法線判斷內外，聯集取最小值。
    normal=True 時另外回傳最近那一面的法線"""
    best, bn = 1e9, Vector((0, 0, 1))
    for bvh in bvhs:
        loc, n, _, d = bvh.find_nearest(p)
        if loc is not None:
            sd = d if (p - loc).dot(n) >= 0 else -d
            if sd < best:
                best, bn = sd, n
    return (best, bn) if normal else best


def _group_radius(P, idx, axis):
    """零件群組的半徑：頂點到「沿 axis、過群組中心的直線」的平均距離"""
    if not idx:
        return 0.0
    c = _centroid(P, idx)
    return sum(((P[i] - c) - axis * (P[i] - c).dot(axis)).length for i in idx) / len(idx)


def _centroid(P, idx):
    return sum((P[i] for i in idx), Vector()) / len(idx)


def audit_joints(ob, arm, spec, names):
    me = ob.data
    mw = ob.matrix_world
    part = [d.value for d in me.attributes[ATTR].data]
    pname = [names[k] for k in part]
    bone = _bone_of(ob)
    rest = [mw @ v.co for v in me.vertices]
    tris = _tris(me)
    torso_set = set(spec['torso'])
    torso_tris = {}
    for t in tris:
        if pname[t[0]] in torso_set:
            torso_tris.setdefault(part[t[0]], []).append(t)
    torso_v = [i for i, n in enumerate(pname) if n in torso_set]
    zlo, zhi = min(rest[i].z for i in torso_v), max(rest[i].z for i in torso_v)

    def bvh_of(P):
        # 軀幹常是好幾顆互相重疊的零件（河童：身體＋肚子＋殼）：每個零件各一棵，有號距離取最小值（聯集）
        return [BVHTree.FromPolygons(P, ts, all_triangles=True) for ts in torso_tris.values()]

    def sel(names_, b):
        s = set(names_)
        return [i for i in range(len(rest)) if pname[i] in s and bone[i] == b]

    problems, rows = [], []
    tb = bvh_of(rest)
    arms = []
    for j in spec.get('arms', []):
        n, b = j['name'], j['bone']
        head = arm.matrix_world @ arm.data.bones[b].head_local
        cap, up, wr, pa = (sel(j.get(k, []), b) for k in ('cap', 'upper', 'wrist', 'palm'))
        body = up + wr + pa
        row = {'關節': n}
        # ① 肩
        top = zhi - RULES['shoulder_top'] * (zhi - zlo)
        row['肩高'] = f'{head.z:.3f}（軀幹 {zlo:.2f}～{zhi:.2f}，要 ≥ {top:.3f}）'
        if not (top <= head.z <= zhi + 0.02):
            problems.append(f'{n}：手臂的轉軸在 {head.z:.3f} 公尺，不在軀幹最上面 25%（{top:.3f}～{zhi:.3f}）——手臂要從肩膀長出來，不是腰側')
        capr = 0.0
        if not cap:
            problems.append(f'{n}：沒有肩頭（一顆圓圓的零件包住手臂的轉軸、蓋住接縫）')
        else:
            cc = _centroid(rest, cap)
            capr = sum((rest[i] - cc).length for i in cap) / len(cap)
            off = (cc - head).length
            ov = capr - _signed(tb, cc)
            row['肩頭'] = f'半徑 {capr:.3f}、離轉軸 {off:.3f}、埋進軀幹 {ov / capr:.0%}'
            if off > RULES['cap_center'] * capr:
                problems.append(f'{n}：肩頭中心離手臂轉軸 {off:.3f} 公尺（上限 半徑×{RULES["cap_center"]} = {RULES["cap_center"] * capr:.3f}）——擺動時肩頭會滑開')
            lo, hi = RULES['cap_overlap']
            if not lo * capr <= ov <= hi * capr:
                problems.append(f'{n}：肩頭埋進軀幹 {ov / capr:.0%}（要 {lo:.0%}～{hi:.0%}）——' + ('太淺，和身體分開' if ov < lo * capr else '太深，整顆埋進身體'))
        rest_pen, ri = max(((-_signed(tb, rest[i]), i) for i in body), default=(0.0, None))
        row['靜止穿入（公分）'] = round(max(0.0, rest_pen) * 100, 1)
        if rest_pen > RULES['penetration']:
            q = rest[ri]
            problems.append(f'{n}：手臂靜止時就穿進軀幹 {rest_pen * 100:.1f} 公分（上限 {RULES["penetration"] * 100:.0f}；{pname[ri]} ({q.x:.2f}, {q.y:.2f}, {q.z:.2f})）')
        # ② 下垂角
        if pa:
            d = _centroid(rest, pa) - head
            ang = math.degrees(math.acos(max(-1.0, min(1.0, -d.z / max(d.length, 1e-9)))))
            row['下垂角'] = round(ang, 1)
            lo, hi = RULES['hang_deg']
            if not lo <= ang <= hi:
                problems.append(f'{n}：靜止時手臂和正下方夾 {ang:.0f}°（要 {lo:.0f}°～{hi:.0f}°：' + ('貼著身體' if ang < lo else '往外橫伸／舉起來') + '）')
            ax = d.normalized()
            # ③ 手腕
            ru, rw, rp = (_group_radius(rest, g, ax) for g in (up, wr, pa))
            row['半徑 上臂／手腕／手掌'] = f'{ru:.3f}／{rw:.3f}／{rp:.3f}'
            if not wr:
                problems.append(f'{n}：沒有手腕（上臂直接接一顆球當手）——要有比上臂、手掌細的手腕')
            elif not (rw < rp and rw < ru):
                problems.append(f'{n}：手腕半徑 {rw:.3f} 不比手掌 {rp:.3f}、上臂 {ru:.3f} 細')
            gap = min(_signed(tb, rest[i]) for i in pa)
            row['手掌離軀幹'] = round(gap, 3)
            if gap < RULES['palm_gap']:
                problems.append(f'{n}：手掌貼在身體上（離軀幹 {gap:.3f} 公尺，要 ≥ {RULES["palm_gap"]}）')
        else:
            problems.append(f'{n}：找不到手掌零件')
        arms.append((j, cap, body, capr, {i: -_signed(tb, rest[i]) for i in body}))
        rows.append(row)
    hips = []
    for j in spec.get('hips', []):
        n, b = j['name'], j['bone']
        lv = sel(j['parts'], b)
        if not lv:
            problems.append(f'{n}：找不到腿的零件')
            continue
        hips.append((j, lv, {i: -_signed(tb, rest[i]) for i in lv}))
        rows.append({'關節': n})

    # ④ 動畫：每個 NLA 軌取 8 個姿勢
    ad = arm.animation_data
    tracks = list(ad.nla_tracks) if ad else []
    saved = [t.mute for t in tracks]
    sc = bpy.context.scene
    worst = {r['關節']: {'穿入': 0.0, '縫隙': 0.0, '穿入位置': '', '縫隙位置': ''} for r in rows}

    def deeper(w, P, idx, rp, where, under_ok=False):
        # 只量靜止時看得到（在軀幹外面）的頂點：靜止時就藏在軀幹裡的腿根、袖根，轉進更深的地方也看不到，不是穿模。
        # under_ok（胯）：從軀幹「底面」（最近那一面朝下）鑽進去的不算——腿往前後擺時腿根收進圓肚子／衣襬底下是正常的，遊戲鏡頭在上方看不到
        for i in idx:
            if rp[i] > 0:
                continue
            dd, n = _signed(bv, P[i], True)
            dd = -dd
            if under_ok and n.z < -0.5:
                continue
            if dd > w['穿入']:
                w['穿入'], w['穿入位置'] = dd, where + f' ({rest[i].x:.2f}, {rest[i].y:.2f}, {rest[i].z:.2f})'
    poses = 0
    for tr in tracks:
        for t in tracks:
            t.mute = t is not tr
        st = tr.strips[0]
        f0, f1 = st.frame_start, st.frame_end
        for k in range(RULES['poses_per_anim']):
            f = f0 + (f1 - f0) * k / RULES['poses_per_anim']
            for pb in arm.pose.bones:  # 這個動畫沒動到的骨頭回到靜止姿勢（遊戲裡一次只播一個動畫；不重設會留著上一個動畫的姿勢）
                pb.location, pb.rotation_euler = (0, 0, 0), (0, 0, 0)
            sc.frame_set(int(f), subframe=f - int(f))
            dg = bpy.context.evaluated_depsgraph_get()
            ev = ob.evaluated_get(dg)
            em = ev.to_mesh()
            P = [mw @ v.co for v in em.vertices]
            ev.to_mesh_clear()
            poses += 1
            bv = bvh_of(P)
            where = f'{tr.name}@{f:.0f}'
            for j, cap, body, capr, rp in arms:
                w = worst[j['name']]
                if cap:
                    ov = capr - _signed(bv, _centroid(P, cap))
                    if ov <= 0 and -ov > w['縫隙']:
                        w['縫隙'], w['縫隙位置'] = -ov, where
                deeper(w, P, body, rp, where)
            for j, lv, rp in hips:
                w = worst[j['name']]
                g = min(_signed(bv, P[i]) for i in lv)
                if g > RULES['seam_gap'] and g > w['縫隙']:
                    w['縫隙'], w['縫隙位置'] = g, where
                deeper(w, P, lv, rp, where, under_ok=True)
    for t, m in zip(tracks, saved):
        t.mute = m
    sc.frame_set(1)
    for row in rows:
        n = row['關節']
        w = worst[n]
        row['姿勢數'] = poses
        row['動畫穿入（公分）'] = round(w['穿入'] * 100, 1)
        row['動畫縫隙（公分）'] = round(w['縫隙'] * 100, 1)
        if w['縫隙'] > 0:
            problems.append(f'{n}：動畫時接縫裂開 {w["縫隙"] * 100:.1f} 公分（{w["縫隙位置"]}）')
        if w['穿入'] > RULES['penetration']:
            problems.append(f'{n}：動畫時穿進軀幹 {w["穿入"] * 100:.1f} 公分（上限 {RULES["penetration"] * 100:.0f}；{w["穿入位置"]}）')
    return problems, rows


def run(ob, arm, spec, names, label, strict=True, pending=None):
    """pending：還沒輪到改的模型（寫原因）：照樣量、印紅字，但不擋匯出。清單在 build.py 的 JOINTS_PENDING，單元測試守著只准變少"""
    problems, rows = audit_joints(ob, arm, spec, names)
    ob.data.attributes.remove(ob.data.attributes[ATTR])  # 只給稽核用，不匯出
    print(f'── 關節稽核・零件版（docs/29 4e）：{label} ──')
    for r in rows:
        print('   ' + '、'.join(f'{k} {v}' for k, v in r.items()))
    for p in problems:
        print(f'   ✗ {p}')
    print(f'   結果：{"✗ 不通過（" + str(len(problems)) + " 項）" if problems else "✓ 通過"}' + (f'——暫不擋匯出：{pending}' if problems and pending else ''))
    if problems and strict and not pending:
        raise SystemExit(1)
    return problems, rows
