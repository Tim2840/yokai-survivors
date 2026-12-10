"""關節稽核・零件版（docs/29 第 4e 節；D109，2026-12-07）。

使用者 2026-12-07：「我想退回以前的建模方式」＋「手臂跟手掌部分直接連接身體顯得有些怪異」。
身體回到零件組合（每個零件整塊綁在一根骨頭上），所以第一版（一整塊網格）的「關節帶同一個網格島」「關節帶法線夾角」兩項不適用：
零件做法的接縫本來就是兩個網格島、本來就有折線，要求它們等於要求回到一整塊身體。改成量零件做法看得到的毛病：

  ① 肩（D109 第三版，使用者：「肩膀太高像在聳肩、肩膀與身體像兩個分開的零件」）：手臂的轉軸在「頭的下緣往下 15%～25% 軀幹高度」（胸口上緣）；
     有一個肩頭零件包住轉軸（中心離轉軸 ≤ 半徑的一半），肩頭的頂點 60%～92% 在軀幹裡（大而扁、深深嵌進去；整顆埋掉等於沒有）；
     肩頭以外的手臂靜止時穿進軀幹 ≤ 2 公分（手臂根部沿手臂方向還在肩頭範圍內的不算：那是設計上嵌進去的）。
  ② 靜止下垂角：肩（轉軸）→ 手掌中心 與正下方的夾角 15°～40°（不是水平橫伸，也不是貼死在身體上）。
  ③ 手臂是一條連續漸細的管子：沿手臂分 10 段量外輪廓半徑，相鄰兩段差 ≤ 20%（幾段圓柱拼起來會在接縫跳一階）；
     手腕（手臂末端那一段）半徑是手掌的 75%～85%；手掌包住手腕末端（重疊 ≥ 手腕半徑）；手掌不貼在身體上（離軀幹 ≥ 1 公分）。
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
    'shoulder_band': (0.15, 0.25),  # 肩的轉軸在「頭的下緣」往下 這個比例 × 軀幹高度 的範圍內（D109 第三版：太高像聳肩）
    'cap_center': 0.5,            # 肩頭中心離轉軸 ≤ 肩頭半徑 × 這個
    'cap_embed': (0.6, 0.92),     # 肩頭的頂點有幾成在軀幹裡（大而扁、深深嵌進去；整顆埋掉就等於沒有）
    'tube_step': 0.2,             # 手臂（肩→上臂→手腕）沿著手臂每一段的外輪廓半徑，相鄰兩段差 ≤ 這個比例
    'tube_bins': 10,
    'wrist_palm': (0.75, 0.85),   # 手腕半徑 ÷ 手掌半徑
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
    hv = [i for i, nm in enumerate(pname) if nm in set(spec.get('head', ['head']))]
    hbot = min(rest[i].z for i in hv) if hv else None
    for j in spec.get('arms', []):
        n, b = j['name'], j['bone']
        head = arm.matrix_world @ arm.data.bones[b].head_local
        cap, up, wr, pa = (sel(j.get(k, []), b) for k in ('cap', 'upper', 'wrist', 'palm'))
        palm_main = sel(j.get('palm', [])[:1], b)
        tube = up + [i for i in wr if i not in set(up)]
        cl = sel(j.get('cloth', []), b)  # 寬袖這種配件：量穿入，不算手臂外輪廓
        body = tube + pa + cl
        row = {'關節': n}
        # ① 肩：高度、肩頭
        H = zhi - zlo
        if hbot is None:
            problems.append(f'{n}：找不到頭的零件（量肩的高度用）')
        else:
            lo_b, hi_b = RULES['shoulder_band']
            zt, zb = hbot - lo_b * H, hbot - hi_b * H
            row['肩高'] = f'{head.z:.3f}（頭下緣 {hbot:.3f}，要 {zb:.3f}～{zt:.3f}）'
            if head.z > zt:
                problems.append(f'{n}：肩的轉軸 {head.z:.3f} 太高（要在頭下緣往下 {lo_b:.0%}～{hi_b:.0%} 軀幹高度：{zb:.3f}～{zt:.3f}）——像在聳肩、肩頭頂在頭兩側')
            elif head.z < zb:
                problems.append(f'{n}：肩的轉軸 {head.z:.3f} 太低（要 {zb:.3f}～{zt:.3f}）——手臂從腰側長出來')
        capr = 0.0
        cap_bvh = None
        if not cap:
            problems.append(f'{n}：沒有肩頭（大而扁、深深嵌進軀幹的零件，蓋住手臂的接縫）')
        else:
            cc = _centroid(rest, cap)
            capr = sum((rest[i] - cc).length for i in cap) / len(cap)
            off = (cc - head).length
            emb = sum(1 for i in cap if _signed(tb, rest[i]) < 0) / len(cap)
            row['肩頭'] = f'半徑 {capr:.3f}、離轉軸 {off:.3f}、嵌進軀幹 {emb:.0%}'
            if off > RULES['cap_center'] * capr:
                problems.append(f'{n}：肩頭中心離手臂轉軸 {off:.3f} 公尺（上限 半徑×{RULES["cap_center"]} = {RULES["cap_center"] * capr:.3f}）——擺動時肩頭會滑開')
            lo, hi = RULES['cap_embed']
            if not lo <= emb <= hi:
                problems.append(f'{n}：肩頭只有 {emb:.0%} 嵌進軀幹（要 {lo:.0%}～{hi:.0%}）——' + ('太淺，看起來是另一顆零件頂在身上' if emb < lo else '整顆埋進身體'))
            cs = set(cap)
            cap_bvh = BVHTree.FromPolygons(rest, [t for t in tris if t[0] in cs], all_triangles=True)
        # 靜止穿入：手臂根部（沿手臂方向還在肩頭範圍內的部分）不算——肩頭與軀幹蓋住它，嵌進去是設計；
        # 量的是肩頭以外的手臂貼進身體側面（看起來手臂黏在身上、少一截）
        if pa and cap:
            ax0 = (_centroid(rest, sel(j.get('palm', [])[:1], b) or pa) - head).normalized()
            cap_end = max((rest[i] - head).dot(ax0) for i in cap)
        else:
            ax0, cap_end = None, -1e9

        def hidden(i):
            return ax0 is not None and (rest[i] - head).dot(ax0) <= cap_end

        def in_cap(i):  # 在肩頭裡面（看不到）
            return cap_bvh is not None and _signed([cap_bvh], rest[i]) < 0
        vis = [i for i in body if not hidden(i)]
        rest_pen, ri = max(((-_signed(tb, rest[i]), i) for i in vis), default=(0.0, None))
        row['靜止穿入（公分）'] = round(max(0.0, rest_pen) * 100, 1)
        if rest_pen > RULES['penetration']:
            q = rest[ri]
            problems.append(f'{n}：手臂靜止時就穿進軀幹 {rest_pen * 100:.1f} 公分（上限 {RULES["penetration"] * 100:.0f}；{pname[ri]} ({q.x:.2f}, {q.y:.2f}, {q.z:.2f})）')
        # ② 下垂角
        if pa and palm_main:
            pc = _centroid(rest, palm_main)
            d = pc - head
            ang = math.degrees(math.acos(max(-1.0, min(1.0, -d.z / max(d.length, 1e-9)))))
            row['下垂角'] = round(ang, 1)
            lo, hi = RULES['hang_deg']
            hi = j.get('hang_max', hi)  # docs/29 4e 第 2 項：寬袖（提燈小僧）可以到 45°
            if not lo <= ang <= hi:
                problems.append(f'{n}：靜止時手臂和正下方夾 {ang:.0f}°（要 {lo:.0f}°～{hi:.0f}°：' + ('貼著身體' if ang < lo else '往外橫伸／舉起來') + '）')
            ax = d.normalized()

            def perp(i):
                v = rest[i] - head
                return (v - ax * v.dot(ax)).length
            # ③ 手臂是一條連續漸細的管子：沿手臂分段量外輪廓半徑，相鄰兩段差 ≤ 20%
            # 只量看得到的頂點（在軀幹、肩頭外面）：手臂根部的圓頂、喇叭口藏在肩頭與軀幹裡（D109 第四版）
            # 也不量插進手掌裡的末端（圓頂藏在手掌裡）；「手掌包住手腕」照樣用整條手臂的末端量
            p_start = min((rest[i] - head).dot(ax) for i in palm_main)
            t_end = max(((rest[i] - head).dot(ax) for i in tube), default=0.0)
            # 從肩的轉軸開始量（轉軸以上是肩膀的圓頂、喇叭口，本來就是圓的，半徑變化快但連續；那一段歸肩頭與接縫檢查管）
            tube_v = [i for i in tube if _signed(tb, rest[i]) > 0 and not in_cap(i) and 0.0 <= (rest[i] - head).dot(ax) <= p_start + 0.005]
            if not tube_v:
                problems.append(f'{n}：找不到手臂（上臂／手腕）零件')
            else:
                # 範圍＝看得到的那段；每段的半徑用那一段所有的頂點（旋轉體同一圈半徑一樣，交界那圈只露出一部分也量得準）
                tv = [(rest[i] - head).dot(ax) for i in tube_v]
                t0, t1 = min(tv), max(tv)
                tube = [i for i in tube if t0 <= (rest[i] - head).dot(ax) <= t1]
                ts = [(rest[i] - head).dot(ax) for i in tube]
                nb = RULES['tube_bins']
                bins = [[] for _ in range(nb)]
                for i, t in zip(tube, ts):
                    bins[min(nb - 1, int((t - t0) / max(t1 - t0, 1e-9) * nb))].append(perp(i))
                prof = [max(x) for x in bins if len(x) >= 3]
                row['手臂外輪廓（公分）'] = '→'.join(f'{r * 100:.1f}' for r in prof)
                steps = [abs(b2 - a2) / max(a2, b2) for a2, b2 in zip(prof, prof[1:])]
                worst = max(steps, default=0.0)
                if worst > RULES['tube_step']:
                    problems.append(f'{n}：手臂不是連續漸細的一條：相鄰兩段的半徑差 {worst:.0%}（上限 {RULES["tube_step"]:.0%}；外輪廓 {row["手臂外輪廓（公分）"]} 公分）——看起來像幾段圓柱拼起來、斷開')
                # 手腕＝手臂進到手掌那裡的半徑：每個手臂零件（旋轉體）各自的圈 (位置, 半徑) 內插到手掌開始處，取跨過那裡的零件裡最粗的
                rings = {}
                for i in up + wr:
                    t = round((rest[i] - head).dot(ax), 4)
                    key = (part[i], t)
                    rings[key] = max(rings.get(key, 0.0), perp(i))
                by_part = {}
                for (pk, t), r in rings.items():
                    by_part.setdefault(pk, []).append((t, r))
                cand = []
                for pts in by_part.values():
                    pts.sort()
                    for (ta, ra), (tb2, rb) in zip(pts, pts[1:]):
                        if ta <= p_start <= tb2:
                            cand.append(ra + (rb - ra) * (p_start - ta) / max(tb2 - ta, 1e-9))
                rw = max(cand) if cand else (prof[-1] if prof else 0.0)
                rp = max(perp(i) for i in palm_main)
                row['手腕／手掌'] = f'{rw:.3f}／{rp:.3f}（{rw / rp:.0%}）'
                lo, hi = RULES['wrist_palm']
                if not lo <= rw / rp <= hi:
                    problems.append(f'{n}：手腕半徑是手掌的 {rw / rp:.0%}（要 {lo:.0%}～{hi:.0%}）——' + ('手腕太細，手和手臂像斷開' if rw / rp < lo else '手腕和手掌一樣粗，看不出手腕'))
                ov = t_end - p_start
                row['手掌包住手腕'] = f'{ov:.3f}（要 ≥ 手腕半徑 {rw:.3f}）'
                if ov < rw:
                    problems.append(f'{n}：手掌只包住手腕末端 {ov:.3f} 公尺（要 ≥ 手腕半徑 {rw:.3f}）——手腕要插進手掌裡')
            gap = min(_signed(tb, rest[i]) for i in pa)
            row['手掌離軀幹'] = round(gap, 3)
            if gap < RULES['palm_gap']:
                problems.append(f'{n}：手掌貼在身體上（離軀幹 {gap:.3f} 公尺，要 ≥ {RULES["palm_gap"]}）')
        else:
            problems.append(f'{n}：找不到手掌零件')
        arms.append((j, cap, vis, capr, {i: -_signed(tb, rest[i]) for i in vis}))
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


CLASSES = {}  # 網格名 → 每個頂點的零件分類（1 軀幹、2 肩頭與手臂、3 手掌、0 其他）：接縫檢查的分類版模型用


def classify(ob, spec, names):
    part = [d.value for d in ob.data.attributes[ATTR].data]
    torso = set(spec.get('seam_torso', spec['torso']))  # 接縫檢查只比和手臂同色的那塊軀幹（虎皮腰布、肚子的白圈是顏色不同，不是明暗）
    armp = set(n for j in spec.get('arms', []) for k in ('cap', 'upper', 'wrist') for n in j.get(k, []))
    palm = set(n for j in spec.get('arms', []) for n in j.get('palm', []))
    out = []
    for k in part:
        nm = names[k]
        out.append(1 if nm in torso else 2 if nm in armp else 3 if nm in palm else 0)
    return out


def export_ids(ob, arm, path, others=()):
    """匯出「零件分類版」的模型（docs/29 4e 第 7 項的接縫檢查用）：同一個網格與骨架，頂點色換成 軀幹＝紅、肩頭與手臂＝綠、手掌＝藍、其他＝黑。
    要在正式匯出之後呼叫（會改掉頂點色）"""
    import os
    cls = CLASSES.get(ob.name)
    if cls is None:
        return
    col = ob.data.color_attributes['Color']
    pal = {0: (0, 0, 0, 1), 1: (1, 0, 0, 1), 2: (0, 1, 0, 1), 3: (0, 0, 1, 1)}
    # 每個面只塗一種分類（頂點多數決）：頂點色在頂點之間會內插，一體網格的交界在面中間，漸層的那圈取不到「同一塊」的點
    from collections import Counter
    for poly in ob.data.polygons:
        c = Counter(cls[ob.data.loops[li].vertex_index] for li in poly.loop_indices).most_common(1)[0][0]
        for li in poly.loop_indices:
            col.data[li].color = pal[c]
    for o in others:  # 發光的配件（化身二的腰帶、鼓環…）：黑色，照樣擋住後面的東西（不然算圖和分類圖對不上）
        if o is None or 'Color' not in o.data.color_attributes:
            continue
        for d in o.data.color_attributes['Color'].data:
            d.color = (0, 0, 0, 1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    import lib
    lib.export_glb(path, [ob, arm] + [o for o in others if o is not None], animations=True)


def run(ob, arm, spec, names, label, strict=True, pending=None):
    """pending：還沒輪到改的模型（寫原因）：照樣量、印紅字，但不擋匯出。清單在 build.py 的 JOINTS_PENDING，單元測試守著只准變少"""
    problems, rows = audit_joints(ob, arm, spec, names)
    CLASSES[ob.name] = classify(ob, spec, names)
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


# ───────────────────────── 一體網格版（D109 第六版，2026-12-10）─────────────────────────
# 主 session：「分開的零件，交界一定看得出來」→ 軀幹＋手臂＋手掌融成一個網格（fuse.py）。零件項目（肩頭嵌入、手臂外輪廓的零件）不適用，改量：
#   ① 肩的轉軸高度（同零件版）  ② 靜止下垂角（同零件版）
#   ③ 腋下到手掌曲率連續：沿手臂方向每 1.5 公分切一刀，量「手臂那一側」的截面半徑（主要權重在手臂骨頭的頂點離手臂軸線的最大距離），相鄰兩刀差 ≤ 20%；
#      手腕（手掌開始處往回 1 公分）是手掌最粗處的 75%～85%
#   ④ 擺手 ±45°（繞肩的轉軸前後擺）與每個動畫 8 個姿勢：肩膀一帶（離轉軸 15 公分內）沒有自交（不相鄰的三角形互穿）
#   ⑤ 同上的姿勢：肩膀一帶的三角形沒有翻面、面積是靜止的 0.3～3 倍（蒙皮後不破面）
#   ⑥ 手掌離軀幹（主要權重在身體骨頭的部分）≥ 1 公分
# 「舊版要紅」：零件版的手臂插在軀幹裡，靜止時就有大量互穿的三角形（第 ④ 項）。
import os as _os
_DBG = bool(_os.environ.get('JDEBUG'))
FUSED_RULES = {'slice': 0.015, 'step': 0.2, 'swing_deg': 45.0, 'region': 0.15, 'area_ratio': (0.3, 3.0), 'pivot_skip': 0.12, 'cloth_gap': 0.005, 'cloth_below': 0.08,
               'hand_dev': 0.001, 'front_deg': (15.0, 25.0), 'front_grow': 0.03, 'front_from': 0.04, 'front_slice': 0.012,
               'shelf_len': 0.015, 'shelf_deg': 10.0, 'bump_deg': 10.0, 'outline_col': 0.005, 'outline_pad': 0.0, 'outline_base': 3, 'flat_region': 0.22, 'flat_below': 0.12, 'flat_cell': 0.03, 'flat_min_faces': 3, 'flat_deg': 1.5, 'gap_len': 0.03, 'gap_w': 0.008, 'cloth_over': 0.01, 'front_cell': 0.004}


def _normal(a, b, c):
    n = (b - a).cross(c - a)
    return (n.normalized() if n.length > 1e-12 else Vector((0, 0, 0))), n.length / 2


def _dominant(ob):
    gi = {g.index: g.name for g in ob.vertex_groups}
    out = []
    for v in ob.data.vertices:
        best = max(v.groups, key=lambda g: g.weight, default=None)
        out.append((gi[best.group], best.weight) if best else (None, 0.0))
    return out


def _self_hits(P, tris, region_tris):
    """region_tris 裡不相鄰的三角形互穿的對數"""
    sub = [tris[i] for i in region_tris]
    if not sub:
        return 0
    t = BVHTree.FromPolygons(P, sub, all_triangles=True)
    n = 0
    for a, b in t.overlap(t):
        if a >= b:
            continue
        if set(sub[a]) & set(sub[b]):
            continue
        n += 1
        if _DBG and _DBG_HITS is not None:
            _DBG_HITS.append((sum((P[v] for v in sub[a]), Vector()) / 3, sum((P[v] for v in sub[b]), Vector()) / 3))
    return n


_DBG_HITS = []


def _ellipsoid_dev(P, idx):
    """頂點擬合一般二次曲面（橢球）a·x²+b·y²+c·z²+d·xy+e·xz+f·yz+g·x+h·y+i·z = 1，回傳「到曲面的距離」（|F−1|／|∇F|）的標準差"""
    import numpy as np
    if len(idx) < 12:
        return 0.0
    X = np.array([tuple(P[i]) for i in idx])
    m = X.mean(0)
    x, y, z = (X - m).T
    A = np.stack([x * x, y * y, z * z, x * y, x * z, y * z, x, y, z], 1)
    c, *_ = np.linalg.lstsq(A, np.ones(len(X)), rcond=None)
    F = A @ c
    gx = 2 * c[0] * x + c[3] * y + c[4] * z + c[6]
    gy = 2 * c[1] * y + c[3] * x + c[5] * z + c[7]
    gz = 2 * c[2] * z + c[4] * x + c[5] * y + c[8]
    d = (F - 1) / np.maximum(np.sqrt(gx * gx + gy * gy + gz * gz), 1e-9)
    return float(np.std(d))


def audit_fused(ob, arm, spec, names):
    me = ob.data
    mw = ob.matrix_world
    rest = [mw @ v.co for v in me.vertices]
    tris = _tris(me)
    dom = _dominant(ob)
    pname = [names[d.value] for d in me.attributes[ATTR].data]
    fused = set(spec['fused'])
    hands = set(spec.get('hand_parts', []))
    in_fused = [nm in fused for nm in pname]
    import fuse as _fz
    fs = me.attributes.get('fsrc')
    fsrc = [_fz.SRC[d.value] for d in fs.data] if fs else pname  # 沒融合過（零件版）：來源就是零件本身
    arm_src = set(spec.get('arm_src', ('arm', 'palm')))
    hand_src = set(spec.get('hand_src', ('palm',)))  # 手掌（拳頭）的來源零件
    ja = me.attributes.get('jthumb')
    thumb = [d.value for d in ja.data] if ja else [0.0] * len(rest)
    tris = [t for t in tris if all(in_fused[v] for v in t)] + [t for t in tris if all(pname[v] in hands for v in t)]
    problems, rows = [], []
    head_z = spec.get('head_bottom')
    body_tris = [t for t in tris if all(in_fused[v] and fsrc[v] not in arm_src for v in t)]
    # 一體網格的軀幹是開口的面（手臂從那裡長出去），沒有「裡外」——手掌離軀幹量「沒有正負的最近距離」，
    # 而且不算轉軸附近（腋下、肩頭，本來就和手臂連著）的軀幹三角形
    pivs = [arm.matrix_world @ arm.data.bones[j['bone']].head_local for j in spec['arms']]
    far = [t for t in body_tris if all(min((rest[v] - p).length for p in pivs) > FUSED_RULES['pivot_skip'] for v in t)]
    body_bvh = BVHTree.FromPolygons(rest, far, all_triangles=True) if far else None
    zs = [rest[i].z for i in range(len(rest)) if dom[i][0] == 'body' and in_fused[i]]
    zlo, zhi = (min(zs), max(zs)) if zs else (0, 1)
    regions = {}
    for j in spec['arms']:
        n, b = j['name'], j['bone']
        piv = arm.matrix_world @ arm.data.bones[b].head_local
        row = {'關節': n}
        # ① 肩高
        H = zhi - zlo
        if head_z is not None:
            lo_b, hi_b = RULES['shoulder_band']
            zt, zb = head_z - lo_b * H, head_z - hi_b * H
            row['肩高'] = f'{piv.z:.3f}（要 {zb:.3f}～{zt:.3f}）'
            if not zb <= piv.z <= zt:
                problems.append(f'{n}：肩的轉軸 {piv.z:.3f} 不在頭下緣往下 {lo_b:.0%}～{hi_b:.0%} 軀幹高度（{zb:.3f}～{zt:.3f}）')
        # ② 下垂角
        pc = Vector(j['palm_center'])
        d = pc - piv
        ang = math.degrees(math.acos(max(-1.0, min(1.0, -d.z / max(d.length, 1e-9)))))
        row['下垂角'] = round(ang, 1)
        lo, hi = RULES['hang_deg'][0], j.get('hang_max', RULES['hang_deg'][1])
        if not lo <= ang <= hi:
            problems.append(f'{n}：靜止時手臂和正下方夾 {ang:.0f}°（要 {lo:.0f}°～{hi:.0f}°）')
        ax = d.normalized()
        # 形狀量測（截面、手腕、正面寬度）沿手臂幾何的軸線：第九版的手臂根部在軀幹斜面上（m_from），不在骨頭的轉軸上
        mp, axm, hax = piv, ax, ax
        if j.get('m_from'):
            mp = Vector(j['m_from'])
            axm = Vector(j['m_dir']).normalized()
            hax = Vector(j['hand_dir']).normalized()
        # ③ 截面連續：手臂骨頭為主的頂點（一體網格的手臂、或另外的手）
        side = 1 if piv.x > 0 else -1
        if spec.get('arm_from_hands'):  # 提燈小僧：袖子和衣身融在一起（配件），手臂截面只量從袖口伸出來的手
            av = [i for i in range(len(rest)) if rest[i].x * side > 0 and pname[i] in hands]
        else:
            # 手臂的頂點：融合前最近的來源是手臂／手掌零件（fsrc）。不能用「哪根骨頭權重最大」——肩膀的漸變帶會把腋下的軀幹也算進來
            av = [i for i in range(len(rest)) if rest[i].x * side > 0 and ((in_fused[i] and fsrc[i] in arm_src) or pname[i] in hands)]

        def tpos(i):
            return (rest[i] - mp).dot(axm)

        def perp(i):
            v = rest[i] - mp
            return (v - axm * v.dot(axm)).length
        ps = j.get('m_ps', j['palm_start'])
        if j.get('m_from'):
            # SDF 手臂：直的錐形筒減面後是很長的三角形（中間沒有頂點），截面和手腕在三角形面上取樣量
            avs = set(i for i in av if pname[i] not in hands)
            SA = []
            for tri in tris:
                if all(v in avs for v in tri):
                    A_, B_, C_ = (rest[v] for v in tri)
                    for u in range(7):
                        for w in range(7 - u):
                            q_ = A_ + (B_ - A_) * (u / 6) + (C_ - A_) * (w / 6)
                            v_ = q_ - mp
                            SA.append((v_.dot(axm), (v_ - axm * v_.dot(axm)).length))
        t0, t1 = j.get('profile_from', 0.02), ps + 0.03
        if j.get('m_from'):
            t0, t1 = ps * j.get('m_free', 0.45), ps  # 第九版：只量手臂離開身體之後那段（根部和軀幹平滑融在一起）、到手腕為止
        nb = max(2, int((t1 - t0) / FUSED_RULES['slice']))
        bins = [[] for _ in range(nb)]
        if j.get('m_from'):
            for t, pp in SA:
                if t0 <= t < t1:
                    bins[min(nb - 1, int((t - t0) / (t1 - t0) * nb))].append(pp)
        else:
            for i in av:
                t = tpos(i)
                if t0 <= t < t1:
                    bins[min(nb - 1, int((t - t0) / (t1 - t0) * nb))].append(perp(i))
        prof = [max(x) for x in bins if len(x) >= 3]
        row['截面半徑（公分）'] = '→'.join(f'{r * 100:.1f}' for r in prof)
        steps = [abs(q - p) / max(p, q) for p, q in zip(prof, prof[1:])]
        if steps and max(steps) > FUSED_RULES['step']:
            problems.append(f'{n}：腋下到手掌的截面有凹折／突變：相鄰兩刀差 {max(steps):.0%}（上限 {FUSED_RULES["step"]:.0%}；{row["截面半徑（公分）"]} 公分）')
        if j.get('m_from'):
            wr = [pp for t, pp in SA if ps - 0.01 <= t <= ps]
        else:
            wr = [perp(i) for i in av if ps - 0.01 <= tpos(i) <= ps]
        if j.get('m_from'):  # 手掌半徑沿手掌自己的方向量（骨頭方向，過手掌中心）
            pr = [((rest[i] - pc) - hax * (rest[i] - pc).dot(hax)).length for i in av if pname[i] in hands and thumb[i] < 0.05]
        else:
            pr = [perp(i) for i in av if tpos(i) > ps and thumb[i] < 0.05]  # 大拇指隆起不算手掌最粗處
        if _DBG:
            from collections import Counter as _C
            _mid = mp + axm * ps * 0.5
            _ii = min(range(len(rest)), key=lambda i: (rest[i] - _mid).length)
            print('DBG mid', n, tuple(round(x, 3) for x in _mid), 'nearest', tuple(round(x, 3) for x in rest[_ii]), round((rest[_ii] - _mid).length, 3), pname[_ii], fsrc[_ii], round(tpos(_ii), 3), round(perp(_ii), 3))
            print('DBG axis', n, tuple(round(x, 3) for x in mp), tuple(round(x, 3) for x in axm), round(ps, 3), 'piv', tuple(round(x, 3) for x in piv))
            print('DBG fore', n, _C((fsrc[i], pname[i]) for i in range(len(rest)) if rest[i].x * side > 0 and 0.06 < tpos(i) < 0.14 and perp(i) < 0.1))
            tv = [tpos(i) for i in av if pname[i] not in hands]
            print('DBG wrist', n, 'ps', round(ps, 3), 'near', sorted(round(t, 3) for t in tv if 0.08 < t < 0.2)[:30], 'wr', len(wr), 'pr', len(pr))
        if wr and pr:
            ratio = max(wr) / max(pr)
            row['手腕／手掌'] = f'{max(wr):.3f}／{max(pr):.3f}（{ratio:.0%}）'
            lo, hi = RULES['wrist_palm']
            if not lo <= ratio <= hi:
                problems.append(f'{n}：手腕是手掌最粗處的 {ratio:.0%}（要 {lo:.0%}～{hi:.0%}）')
        else:
            problems.append(f'{n}：量不到手腕或手掌（手臂骨頭的頂點對嗎？）')
        # ⑥ 手掌離軀幹
        if body_bvh is not None:
            # 手掌：融合進來的拳頭（fsrc）全部；另外的手（提燈小僧從袖口伸出來的手）只算手腕以外那段（手腕在袖子裡面，本來就貼著袖子）
            palm_v = [i for i in range(len(rest)) if rest[i].x * side > 0 and (fsrc[i] in hand_src or (pname[i] in hands and tpos(i) > ps))]
            gap = min((body_bvh.find_nearest(rest[i])[3] for i in palm_v), default=1.0)
            if _DBG:
                gi = min(palm_v, key=lambda i: body_bvh.find_nearest(rest[i])[3])
                print('DBG gap', n, tuple(round(x, 3) for x in rest[gi]), tuple(round(x, 3) for x in body_bvh.find_nearest(rest[gi])[0]), fsrc[gi], pname[gi], in_fused[gi], spec['fused'])
            row['手掌離軀幹'] = round(gap, 3)
            if gap < RULES['palm_gap']:
                problems.append(f'{n}：手掌貼在身體上（離軀幹 {gap:.3f} 公尺，要 ≥ {RULES["palm_gap"]}）')
        # ⑨ 手的表面平滑（D109 第七版，主 session：「手掌坑坑疤疤」）：手掌的頂點擬合一個橢球（一般二次曲面），量徑向偏差的標準差；
        #    大拇指隆起（屬性 jthumb）不算
        if spec.get('hand_smooth'):
            hv = [i for i in range(len(rest)) if rest[i].x * side > 0 and (fsrc[i] in hand_src or pname[i] in hands) and tpos(i) > ps - 0.005 and thumb[i] < 0.05]
            sd = _ellipsoid_dev(rest, hv)
            row['手掌橢球偏差（公釐）'] = round(sd * 1000, 1)
            if sd > FUSED_RULES['hand_dev']:
                problems.append(f'{n}：手掌表面不平滑——擬合橢球的徑向偏差標準差 {sd * 1000:.1f} 公釐（上限 {FUSED_RULES["hand_dev"] * 1000:.1f}）')
        # ⑩ 正面外輪廓（第七版，主 session：「像企鵝鰭」「像充氣的長氣球」）：手臂（不含手）投影到正面（x、z），
        #    沿手臂每 1.5 公分一刀：中心線和正下方夾 front_deg；寬度不能變粗再變細（相鄰兩刀變粗 > front_grow 就算）
        if spec.get('front_check'):
            fv = set(i for i in av if pname[i] not in hands and fsrc[i] not in hand_src)
            # 頂點太稀（重拓撲後一刀只有幾個點）：在手臂的三角形上均勻取樣
            SP = []
            bary = [(u / 4, w / 4) for u in range(5) for w in range(5 - u)]
            for tri in tris:
                if all(v in fv for v in tri):
                    A_, B_, C_ = (rest[v] for v in tri)
                    for u, w in bary:
                        SP.append(A_ + (B_ - A_) * u + (C_ - A_) * w)
            a2 = Vector((axm.x, axm.z)).normalized()
            p2 = Vector((mp.x, mp.z))
            cs, ws = [], []
            t, st = FUSED_RULES['front_from'], FUSED_RULES['front_slice']
            if j.get('m_from'):
                t = ps * j.get('m_free', 0.45)
            n2 = Vector((a2.y, -a2.x))
            while t + st <= ps:  # 到手掌開始處為止（再過去是包在手裡、看不到的手臂末端）
                sl = [pt for pt in SP if t <= (pt - mp).dot(axm) < t + st]
                if len(sl) >= 3:
                    q = [Vector((pt.x, pt.z)) - p2 for pt in sl]
                    pr_ = [qq.dot(n2) for qq in q]
                    ws.append(max(pr_) - min(pr_))
                    # 這一刀的中心：正面輪廓兩邊的中點（不受頂點疏密影響）
                    cs.append(a2 * (sum(qq.dot(a2) for qq in q) / len(q)) + n2 * ((max(pr_) + min(pr_)) / 2))
                    if _DBG:
                        print('DBG front', n, f't={t:.3f}', len(sl), f'w={ws[-1] * 100:.1f}', f'mid={(max(pr_) + min(pr_)) / 2 * 100:.1f}', f'min={min(pr_) * 100:.1f}', f'max={max(pr_) * 100:.1f}')
                t += st
            # 中心線：肩的轉軸 → 手掌中心（手的頂點重心），都投影到正面——上臂內側和軀幹融在一起，切片的中點會偏
            hc = [rest[i] for i in range(len(rest)) if rest[i].x * side > 0 and (pname[i] in hands or fsrc[i] in hand_src) and tpos(i) > ps]
            if j.get('m_from'):
                # 第九版：手臂是解析的錐形膠囊，根部和軀幹平滑融在一起；「不准變粗再變細」用沿手臂軸線量的截面半徑（離開身體之後到手腕）
                ws = list(prof)
                cs = [Vector((0, 0))] * 3
            if len(cs) >= 3 and hc:
                hcen = sum(hc, Vector()) / len(hc)
                d2 = Vector((hcen.x - piv.x, hcen.z - piv.z))
                fang = math.degrees(math.atan2(abs(d2.x), abs(d2.y)))
                row['正面下垂角'] = round(fang, 1)
                row['正面寬度（公分）'] = '→'.join(f'{w * 100:.1f}' for w in ws)
                lo_f, hi_f = FUSED_RULES['front_deg']
                if not lo_f <= fang <= hi_f:
                    problems.append(f'{n}：正面看手臂往外張 {fang:.0f}°（要 {lo_f:.0f}°～{hi_f:.0f}°，自然垂在身體兩側）')
                grow = [(w1 / w0 - 1) for w0, w1 in zip(ws, ws[1:]) if w0 > 0]
                if grow and max(grow) > FUSED_RULES['front_grow']:
                    problems.append(f'{n}：正面看手臂變粗再變細（相鄰兩刀變粗 {max(grow):.0%}，上限 {FUSED_RULES["front_grow"]:.0%}；{row["正面寬度（公分）"]} 公分）——像氣球')
            else:
                problems.append(f'{n}：正面外輪廓量不到手臂')
        reg = [ti for ti, t in enumerate(tris) if all(in_fused[v] for v in t) and any((rest[v] - piv).length < FUSED_RULES['region'] for v in t)]
        regions[n] = (b, piv, reg)
        rows.append(row)
    # ⑪ 正面肩線（D109 第八版，主 session：「肩膀是一塊水平平台，像墊肩」）：身體＋手臂投影到正面，
    #    每 0.5 公分一欄取最高點，得到上外輪廓 z(x)，從脖子側面量到手掌開始處的外側。
    #    規則一（不准平台）：連續 > shelf_len 的一段，往下的角度都 < shelf_deg；規則二（不准凸包）：角度先變陡、再變平（少 bump_deg 以上）、再變陡
    if spec.get('shoulder_check'):
        import numpy as _np
        bary = [(u / 8, w / 8) for u in range(9) for w in range(9 - u)]
        fset = [t for t in tris if all(in_fused[v] for v in t)]
        pts = []
        for tri in fset:
            A_, B_, C_ = (rest[v] for v in tri)
            for u, w in bary:
                q = A_ + (B_ - A_) * u + (C_ - A_) * w
                pts.append((q.x, q.z))
        pts = _np.array(pts)
        for j in spec['arms']:
            n = j['name']
            piv = arm.matrix_world @ arm.data.bones[j['bone']].head_local
            ax = (Vector(j['palm_center']) - piv).normalized()
            side = 1 if piv.x > 0 else -1
            x0 = spec['neck_x']
            psw = piv + ax * j['palm_start']
            x1 = abs(psw.x) + FUSED_RULES['outline_pad']
            col = FUSED_RULES['outline_col']
            xs, zs = [], []
            P = pts[pts[:, 0] * side > 0]
            for x in _np.arange(x0, x1, col):
                m = (_np.abs(P[:, 0]) >= x) & (_np.abs(P[:, 0]) < x + col)
                if m.sum():
                    xs.append(x + col / 2)
                    zs.append(P[m, 1].max())
            xs, zs = _np.array(xs), _np.array(zs)
            # 角度：往下為正（度），每欄
            # 角度用 outline_base 欄（1.5 公分）的間距算：一欄 0.5 公分取最高點會有取樣的鋸齒
            bs = FUSED_RULES['outline_base']
            ang = _np.degrees(_np.arctan2(-(zs[bs:] - zs[:-bs]), xs[bs:] - xs[:-bs]))
            if _DBG:
                print('DBG outline', n, ' '.join(f'{x * 100:.1f}:{z * 100:.1f}' for x, z in zip(xs[::2], zs[::2])), 'piv', round(piv.x, 3), round(piv.z, 3), 'psw', round(psw.x, 3), round(psw.z, 3))
            row = next(r for r in rows if r['關節'] == n)
            row['正面肩線角度（度）'] = '→'.join(f'{a:.0f}' for a in ang[::3])
            run, worst = 0.0, 0.0
            for a in ang:
                run = run + col if a < FUSED_RULES['shelf_deg'] else 0.0
                worst = max(worst, run)
            row['肩線最長平台（公分）'] = round(worst * 100, 1)
            if worst > FUSED_RULES['shelf_len']:
                problems.append(f"{n}：正面肩線有一段 {worst * 100:.1f} 公分接近水平（< {FUSED_RULES['shelf_deg']:.0f}°，上限 {FUSED_RULES['shelf_len'] * 100:.1f} 公分）——像墊肩的平台")
            # 凸包：角度平滑後，找「之前最陡」減「之後最平」再「之後又變陡」的落差
            k = 5
            sm = _np.convolve(ang, _np.ones(k) / k, mode='valid') if len(ang) >= k else ang
            bump = 0.0
            for i in range(1, len(sm) - 1):
                before, after = sm[:i].max(), sm[i + 1:].max()
                bump = max(bump, min(before, after) - sm[i])
            row['肩線凸包（度）'] = round(float(bump), 1)
            if bump > FUSED_RULES['bump_deg']:
                problems.append(f"{n}：正面肩線先變陡、再變平、再變陡（落差 {bump:.0f}°，上限 {FUSED_RULES['bump_deg']:.0f}°）——鼓出一個包")
    # ⑫ 不准有平面（D109 第九版，主 session：第八版凸包的肩膀是大片平面）：軀幹＋肩＋上臂（轉軸 flat_region 公尺內、
    #    轉軸往下 flat_below 以上）的三角形照中心分進 3×3×3 公分的格子，每格的面法線和平均法線的最大夾角＜ flat_deg 就是平面
    if spec.get('flat_check'):
        import numpy as _np
        fr = [t for t in tris if all(in_fused[v] for v in t)]
        cells = {}
        for j in spec['arms']:
            piv = arm.matrix_world @ arm.data.bones[j['bone']].head_local
            for tri in fr:
                A_, B_, C_ = (rest[v] for v in tri)
                c = (A_ + B_ + C_) / 3
                if (c - piv).length > FUSED_RULES['flat_region'] or c.z < piv.z - FUSED_RULES['flat_below']:
                    continue
                nrm, area = _normal(A_, B_, C_)
                if area < 1e-10:
                    continue
                key = tuple(int(math.floor(x / FUSED_RULES['flat_cell'])) for x in c)
                cells.setdefault(key, []).append(nrm)
        spreads = []
        for k, ns in cells.items():
            if len(ns) < FUSED_RULES['flat_min_faces']:
                continue
            m = sum(ns, Vector()).normalized()
            spreads.append((max(math.degrees(math.acos(max(-1.0, min(1.0, n.dot(m))))) for n in ns), k))
        spreads.sort()
        flat = [x for x in spreads if x[0] < FUSED_RULES['flat_deg']]
        for row in rows:
            row['最平的格子（度）'] = '、'.join(f'{x[0]:.1f}' for x in spreads[:3])
            row['平面格子'] = len(flat)
        if flat:
            problems.append(f"軀幹＋肩＋上臂有 {len(flat)} 個 3 公分的格子是平面（法線最大夾角 < {FUSED_RULES['flat_deg']:.1f}°；最平 {flat[0][0]:.2f}°）")
    # ⑬ 正面看得到手臂（D109 第十版，只套用赤鬼；主 session：「身體和手臂糊成一個梨形」）：
    #    正面投影，手臂下半段（沿手臂軸線後半、到手腕）和身體＋腰布之間，要有一段連續 ≥ gap_len、寬 ≥ gap_w 的空隙；
    #    另外量腰布比同高度的軀幹寬多少（≤ cloth_over）
    if spec.get('gap_check'):
        cellg = FUSED_RULES['front_cell']
        gp = set(spec.get('gap_parts', []))
        allt = _tris(me)

        def raster(ts, side, filt=None):
            occ = set()
            for tri in ts:
                T = [(rest[v].x * side, rest[v].z) for v in tri]
                if max(t[0] for t in T) <= 0:
                    continue
                (x0_, z0_), (x1_, z1_), (x2_, z2_) = T
                den = (z1_ - z2_) * (x0_ - x2_) + (x2_ - x1_) * (z0_ - z2_)
                if abs(den) < 1e-12:
                    continue
                for gx_ in range(int(min(t[0] for t in T) / cellg), int(max(t[0] for t in T) / cellg) + 1):
                    for gz_ in range(int(min(t[1] for t in T) / cellg), int(max(t[1] for t in T) / cellg) + 1):
                        px, pz = (gx_ + 0.5) * cellg, (gz_ + 0.5) * cellg
                        l1 = ((z1_ - z2_) * (px - x2_) + (x2_ - x1_) * (pz - z2_)) / den
                        l2 = ((z2_ - z0_) * (px - x2_) + (x0_ - x2_) * (pz - z2_)) / den
                        if l1 >= -0.02 and l2 >= -0.02 and l1 + l2 <= 1.02:
                            occ.add((gx_, gz_))
            return occ
        for j in spec['arms']:
            n = j['name']
            piv = arm.matrix_world @ arm.data.bones[j['bone']].head_local
            side = 1 if piv.x > 0 else -1
            mp = Vector(j.get('m_from', tuple(piv)))
            axm = Vector(j.get('m_dir', tuple((Vector(j['palm_center']) - piv).normalized())))
            ps = j.get('m_ps', j['palm_start'])
            # 正面剪影：一體網格＋腰布等（不含手、金棒）。手臂下半段那幾列，從最外側往內走過手臂那段，接著空著（背景）的寬度就是空隙
            sil = raster([t for t in allt if all(in_fused[v] or pname[v] in gp for v in t)], side)
            za, zb = (mp + axm * ps * 0.5).z, (mp + axm * ps).z
            best, run, prev = 0.0, 0.0, None
            for gz_ in range(int(za / cellg), int(zb / cellg) - 1, -1):
                xs_ = sorted((x for x, z in sil if z == gz_), reverse=True)
                if not xs_:
                    continue
                x = xs_[0]
                occ_row = set(xs_)
                while x in occ_row:
                    x -= 1
                empty = 0
                if x < 0:
                    gap = 0.0  # 手臂和身體連成一整段到中線：沒有空隙
                else:
                    while x >= 0 and x not in occ_row:
                        empty += 1
                        x -= 1
                    gap = empty * cellg if x >= 0 else 1.0  # 走到中線都是空的：這一列沒有身體
                if _DBG and side > 0 and abs(gz_ * cellg - 0.39) < 0.0021:
                    runs, st_ = [], None
                    for xx in range(0, xs_[0] + 2):
                        if xx in occ_row and st_ is None:
                            st_ = xx
                        if xx not in occ_row and st_ is not None:
                            runs.append((round(st_ * cellg, 3), round(xx * cellg, 3)))
                            st_ = None
                    print('DBG runs', runs)
                if _DBG and side > 0:
                    print('DBG gaprow', round(gz_ * cellg, 3), 'outer', round(xs_[0] * cellg, 3), 'armrun_end', round((x + empty + 1) * cellg, 3), 'empty', round(empty * cellg, 3), 'n', len(xs_))
                ok_ = gap >= FUSED_RULES['gap_w']
                run = run + cellg if (ok_ and prev == gz_ + 1 and run > 0) else (cellg if ok_ else 0.0)
                prev = gz_
                best = max(best, run)
            row = next(r for r in rows if r['關節'] == n)
            row['前臂和身體的空隙（公分）'] = round(best * 100, 1)
            if best < FUSED_RULES['gap_len']:
                problems.append(f"{n}：正面看前臂和身體＋腰布之間沒有空隙（寬 ≥ {FUSED_RULES['gap_w'] * 100:.1f} 公分的空隙最長連續 {best * 100:.1f} 公分，要 ≥ {FUSED_RULES['gap_len'] * 100:.0f}）——讀不出是一根手臂")
        if spec.get('cloth_part'):
            # 腰布每一列的最外側 vs 軀幹（一體網格的非手臂部分）同一列的最外側
            co = raster([t for t in allt if all(pname[v] == spec['cloth_part'] for v in t)], 1) | raster([t for t in allt if all(pname[v] == spec['cloth_part'] for v in t)], -1)
            to = raster([t for t in allt if all(in_fused[v] and fsrc[v] not in arm_src for v in t)], 1) | raster([t for t in allt if all(in_fused[v] and fsrc[v] not in arm_src for v in t)], -1)
            over = 0.0
            for gz_ in set(z for _, z in co):
                cx = max(x for x, z in co if z == gz_)
                tx = [x for x, z in to if z == gz_]
                if tx:
                    over = max(over, (cx - max(tx)) * cellg)
            for row in rows:
                row['腰布比軀幹寬（公分）'] = round(over * 100, 1)
            if over > FUSED_RULES['cloth_over']:
                problems.append(f"腰布正面比同高度的軀幹寬 {over * 100:.1f} 公分（上限 {FUSED_RULES['cloth_over'] * 100:.0f}）")
    # 配件布（提燈小僧的袖子、袖袋、袖口：獨立零件，肩膀以下不和衣身融合）：
    # ⑦ 靜止時腋下以下（轉軸往下 cloth_below 以外）的布離衣身 ≥ cloth_gap（袖子下緣和衣身之間有一條陰影縫）；
    # ⑧ 擺手、動畫時，靜止露在外面的布穿進衣身 ≤ RULES['penetration']
    cloth = set(spec.get('cloth_parts', []))
    cloth_v = [i for i in range(len(rest)) if pname[i] in cloth]
    body_ft = [t for t in tris if all(in_fused[v] for v in t)]
    cloth_out = []
    if cloth_v:
        bb = BVHTree.FromPolygons(rest, body_ft, all_triangles=True)
        cloth_out = [i for i in cloth_v if _signed([bb], rest[i]) > 0]
        for j in spec['arms']:
            piv = arm.matrix_world @ arm.data.bones[j['bone']].head_local
            side = 1 if piv.x > 0 else -1
            low = [i for i in cloth_v if rest[i].x * side > 0 and rest[i].z < piv.z - FUSED_RULES['cloth_below']]
            g = min((bb.find_nearest(rest[i])[3] if _signed([bb], rest[i]) > 0 else -1.0 for i in low), default=1.0)
            if _DBG:
                ins = [(round(_signed([bb], rest[i]) * 100, 1), pname[i], tuple(round(x, 2) for x in rest[i] - piv)) for i in low if _signed([bb], rest[i]) <= FUSED_RULES['cloth_gap']]
                print('DBG cloth', j['name'], len(ins), sorted(ins)[:4], sorted(ins)[-2:])
            for row in rows:
                if row['關節'] == j['name']:
                    row['袖子離衣身（公分）'] = round(g * 100, 1)
            if g < FUSED_RULES['cloth_gap']:
                problems.append(f"{j['name']}：腋下以下的袖子貼著衣身（離 {g * 100:.1f} 公分，要 ≥ {FUSED_RULES['cloth_gap'] * 100:.1f}）——袖子下緣和衣身之間要有一條陰影縫")
    cloth_pen = [0.0, '']
    # ④⑤ 靜止、擺手 ±45°、每個動畫 8 個姿勢
    rest_n = [_normal(rest[a], rest[b], rest[c]) for a, b, c in tris]
    worst = {n: {'自交': 0, '翻面': 0, '面積比': [9.0, 0.0], '位置': ''} for n in regions}
    rest_hits = {n: _self_hits(rest, tris, reg) for n, (_, _, reg) in regions.items()}
    ad = arm.animation_data
    tracks = list(ad.nla_tracks) if ad else []
    saved = [t.mute for t in tracks]
    sc = bpy.context.scene
    poses = [('靜止', None, 0, None)]
    for sgn in (1, -1):
        poses.append((f'擺手 {"+" if sgn > 0 else "−"}45°', None, 0, sgn))
    for tr in tracks:
        st = tr.strips[0]
        for k in range(RULES['poses_per_anim']):
            poses.append((tr.name, tr, st.frame_start + (st.frame_end - st.frame_start) * k / RULES['poses_per_anim'], None))
    for label, tr, f, swing in poses:
        for t in tracks:
            t.mute = (tr is None) or (t is not tr)
        for pb in arm.pose.bones:
            pb.location, pb.rotation_euler = (0, 0, 0), (0, 0, 0)
        sc.frame_set(int(f) if tr else 1, subframe=(f - int(f)) if tr else 0.0)
        if swing:
            for n, (b, _, _) in regions.items():
                arm.pose.bones[b].rotation_euler = (swing * math.radians(FUSED_RULES['swing_deg']), 0, 0)
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = ob.evaluated_get(dg)
        em = ev.to_mesh()
        P = [mw @ v.co for v in em.vertices]
        ev.to_mesh_clear()
        where = label + (f'@{f:.0f}' if tr else '')
        if cloth_out and (tr or swing):
            pb = BVHTree.FromPolygons(P, body_ft, all_triangles=True)
            d = max((-_signed([pb], P[i]) for i in cloth_out), default=0.0)
            if d > cloth_pen[0]:
                cloth_pen[0], cloth_pen[1] = d, where
        for n, (b, piv, reg) in regions.items():
            w = worst[n]
            _DBG_HITS.clear()
            h = _self_hits(P, tris, reg) - rest_hits[n] if tr or swing else rest_hits[n]
            if _DBG and h > 0:
                for pa, pb in _DBG_HITS:
                    print('DBG hit', n, where, tuple(round(x, 3) for x in pa - piv), tuple(round(x, 3) for x in pb - piv))
            if h > w['自交']:
                w['自交'], w['位置'] = h, where
            for ti in reg:
                a, bb, c = tris[ti]
                n0, a0 = rest_n[ti]
                if a0 < 1e-10:
                    continue
                n1, a1 = _normal(P[a], P[bb], P[c])
                if n1.dot(n0) < -0.2 and (tr or swing):
                    w['翻面'] += 1
                r = a1 / a0
                if _DBG and (r < 0.3 or r > 3.0 or (n1.dot(n0) < -0.2 and (tr or swing))):
                    cc = (rest[a] + rest[bb] + rest[c]) / 3 - piv
                    print('DBG', n, where, f'r={r:.2f}', 'flip' if n1.dot(n0) < -0.2 else '', f'rel=({cc.x:+.3f},{cc.y:+.3f},{cc.z:+.3f})', fsrc[a], fsrc[bb], fsrc[c], [f'{dom[v][0]}:{dom[v][1]:.2f}' for v in (a, bb, c)])
                w['面積比'][0] = min(w['面積比'][0], r)
                w['面積比'][1] = max(w['面積比'][1], r)
    for t, m in zip(tracks, saved):
        t.mute = m
    for pb in arm.pose.bones:
        pb.location, pb.rotation_euler = (0, 0, 0), (0, 0, 0)
    sc.frame_set(1)
    if cloth_out:
        for row in rows:
            row['袖子穿入（公分）'] = f'{cloth_pen[0] * 100:.1f}（{cloth_pen[1]}）'
        if cloth_pen[0] > RULES['penetration']:
            problems.append(f"袖子穿進衣身 {cloth_pen[0] * 100:.1f} 公分（{cloth_pen[1]}；上限 {RULES['penetration'] * 100:.0f}）")
    lo, hi = FUSED_RULES['area_ratio']
    for row in rows:
        n = row['關節']
        w = worst[n]
        row['靜止自交'] = rest_hits[n]
        row['擺手／動畫自交（比靜止多）'] = w['自交']
        row['翻面'] = w['翻面']
        row['面積比'] = f'{w["面積比"][0]:.2f}～{w["面積比"][1]:.2f}'
        row['姿勢數'] = len(poses)
        if rest_hits[n]:
            problems.append(f'{n}：靜止時肩膀一帶就有 {rest_hits[n]} 對三角形互穿（零件插在身體裡＝不是一體網格）')
        if w['自交']:
            problems.append(f'{n}：{w["位置"]} 肩膀一帶多出 {w["自交"]} 對三角形互穿（擺手時自交）')
        if w['翻面']:
            problems.append(f'{n}：擺手／動畫時肩膀一帶有 {w["翻面"]} 個三角形翻面（蒙皮破面）')
        if not (lo <= w['面積比'][0] and w['面積比'][1] <= hi):
            problems.append(f'{n}：擺手／動畫時肩膀一帶三角形面積變成靜止的 {row["面積比"]} 倍（要 {lo}～{hi}）')
    return problems, rows


def classify_fused(ob, arm, spec, names):
    """接縫檢查的零件分類（一體網格）：照每個頂點融合前最近的來源零件（fsrc）——軀幹＝1、肩頭與手臂＝2、手掌＝3、
    配件（提燈小僧的袖子、袖袋：和衣身同一塊布）與其他＝0。不能照「權重最大的骨頭」分：肩膀的漸變帶讓上臂大半歸身體骨頭。
    另外的手（hand_parts：提燈小僧從袖口伸出來的手）：手掌開始處之前＝2（手腕）、之後＝3"""
    import fuse as _fz
    me = ob.data
    mw = ob.matrix_world
    pname = [names[d.value] for d in me.attributes[ATTR].data]
    fs = me.attributes.get('fsrc')
    fsrc = [_fz.SRC[d.value] for d in fs.data] if fs else pname
    fused, hands = set(spec['fused']), set(spec.get('hand_parts', []))
    hand_src = set(spec.get('hand_src', ('palm',)))
    seam_arm = (set(spec.get('seam_arm', spec.get('arm_src', ('arm', 'palm')))) | {'shoulder'}) - hand_src  # 肩頭算手臂（同零件版）
    cloth = set(spec.get('seam_cloth', ()))
    geo = []
    for j in spec['arms']:
        piv = arm.matrix_world @ arm.data.bones[j['bone']].head_local
        geo.append((piv, (Vector(j['palm_center']) - piv).normalized(), j['palm_start']))
    out = []
    for i, v in enumerate(me.vertices):
        nm, src = pname[i], fsrc[i]
        if nm in hands:
            p = mw @ v.co
            piv, ax, ps = min(geo, key=lambda g: (p - g[0]).length)
            out.append(3 if (p - piv).dot(ax) >= ps else 2)
        elif nm not in fused or src in cloth:
            out.append(0)
        elif src in hand_src:
            out.append(3)
        elif src in seam_arm:
            out.append(2)
        else:
            out.append(1)
    return out


def run_fused(ob, arm, spec, names, label, strict=True):
    problems, rows = audit_fused(ob, arm, spec, names)
    hp, hrows = audit_joints(ob, arm, {'torso': spec['fused'], 'head': spec.get('head', ['head']), 'arms': [], 'hips': spec['hips']}, names)
    problems += hp
    rows += hrows
    CLASSES[ob.name] = classify_fused(ob, arm, spec, names)
    for a in (ATTR, 'fsrc', 'jthumb'):
        if a in ob.data.attributes:
            ob.data.attributes.remove(ob.data.attributes[a])
    print(f'── 關節稽核・一體網格版（docs/29 4e）：{label} ──')
    for r in rows:
        print('   ' + '、'.join(f'{k} {v}' for k, v in r.items()))
    for p in problems:
        print(f'   ✗ {p}')
    print(f'   結果：{"✗ 不通過（" + str(len(problems)) + " 項）" if problems else "✓ 通過"}')
    if problems and strict and not _os.environ.get("JPREVIEW"):  # JPREVIEW：只給建模時預覽（不准用在 model:build）
        raise SystemExit(1)
    return problems, rows
