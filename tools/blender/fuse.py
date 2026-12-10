"""一體網格（D109 第六版，2026-12-10；主 session 退件第五版：「分開的零件，交界一定看得出來」）。

零件照樣用 Builder 擺好（軀幹、脖子、肩頭、手臂、連指手套……），然後：
  1. 合併成一個物件，留一份原樣（來源：顏色、骨頭權重、貼圖座標都從它抄）；
  2. 體素重建（Remesh VOXEL，voxel 公尺）→ 交界變成一塊連續的網格；
  3. 平滑（Laplacian，保體積）→ 腋下、肩膀變成圓角，像一團黏土捏出來；
  4. 減面到預算（左右對稱）；
  5. 每個新頂點抄來源最近那一點的顏色與骨頭權重（最近的面上最近的那個頂點）；
  6. 肩膀附近的骨頭權重沿網格擴散（band 公尺寬的漸變帶）→ 擺手時肩膀柔和地變形、不裂；
  7. 平滑著色＋Weighted Normal（看不出多邊形的稜角）。
"""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


SRC = ['—']  # fsrc 編號 → 來源零件名（0 ＝ 不是融合出來的頂點）


def src_code(n):
    if n not in SRC:
        SRC.append(n)
    return SRC.index(n)


def _apply(ob, mod):
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=mod.name)


def _selfx(me):
    """網格自己互穿的三角形對數（不相鄰的）"""
    me.calc_loop_triangles()
    P = [v.co for v in me.vertices]
    T = [tuple(t.vertices) for t in me.loop_triangles]
    bvh = BVHTree.FromPolygons(P, T, all_triangles=True)
    return sum(1 for a, b in bvh.overlap(bvh) if a < b and not set(T[a]) & set(T[b]))


def _mirror(me):
    """左右對稱：只留右半（x ≥ 0），切口上的點貼齊 x = 0，再鏡像過去（MIRROR 修改器在 _quad 裡套）"""
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True)
    for v in bm.verts:
        if abs(v.co.x) < 1e-4:
            v.co.x = 0.0
    bm.to_mesh(me)
    bm.free()


def _quad(dup, tris, voxel):
    """規則的四邊形重拓撲（QuadriFlow）＋左右鏡像。減面（collapse）留下的三角形大小方向亂，
    卡通光照（3 階）的明暗交界沿著三角形走成鋸齒色塊；QuadriFlow 的四邊形整齊，交界是順的。
    QuadriFlow 偶爾會在窄縫（腋下、手腕）做出互穿的面：換體素大小／種子重做，都不行就回傳 False（改用減面）。"""
    keep = dup.data.copy()
    for seed in (0, 1, 2):
        for vs in (voxel, voxel * 1.2, voxel * 1.4, voxel * 1.7):
            dup.data = keep.copy()
            bpy.ops.object.select_all(action='DESELECT')
            dup.select_set(True)
            bpy.context.view_layer.objects.active = dup
            # QuadriFlow 不收 7 公釐體素＋平滑後的網格（拓撲檢查都過：封閉、方向一致、虧格 0，原因沒查到）；
            # 平滑之後再做一次粗一點的體素重建就收（有時要再粗一點，所以從 voxel 往上試）
            m = dup.modifiers.new('rv', 'REMESH')
            m.mode = 'VOXEL'
            m.voxel_size = vs
            m.adaptivity = 0.0
            _apply(dup, m)
            r = bpy.ops.object.quadriflow_remesh(target_faces=int(tris / 2), use_mesh_symmetry=False, use_preserve_sharp=False,
                                                 use_preserve_boundary=False, smooth_normals=False, mode='FACES', seed=seed)
            if 'FINISHED' not in r:
                continue
            _mirror(dup.data)
            m = dup.modifiers.new('mi', 'MIRROR')
            m.use_axis[0] = True
            m.use_clip = True
            m.use_mirror_merge = True
            m.merge_threshold = 1e-4
            _apply(dup, m)
            x = _selfx(dup.data)
            if x == 0:
                return True
            print(f'   （QuadriFlow 體素 {vs * 1000:.0f} 公釐、種子 {seed}：{x} 對三角形互穿，換一組）')
    dup.data = keep
    print('   （QuadriFlow 都不收，改用減面）')
    return False


def fuse(b, names, name, voxel=0.007, smooth=(0.5, 12), tris=3000, uv=None, bands=(), band_iters=18, keep_color=None, color_iters=4, pin=(), top=(), blur=0.0, relax=(0.3, 4), nrm_from_hi=True, nrm_smooth=40, nrm_blur=0.045, nrm_src=0.05, quad=True, quad_voxel=0.01, snap=(), sdf=None):
    """b：Builder；names：要融成一塊的零件名（base name）；回傳新物件（已放回 b.parts，原零件刪掉）。
    uv(co) → (u, v)：新網格的貼圖座標（None ＝ 用 b.atlas_white）。
    bands：[(骨頭A, 骨頭B, 中心 Vector, 半徑)]：中心半徑內的頂點，A／B 兩根骨頭的權重沿網格擴散 band_iters 次（漸變帶）。
    top：[(骨頭A, 骨頭B, 轉軸 Vector, 高度)]：轉軸上方的頂點，B 的權重隨高度漸漸讓給 A（肩膀頂端跟著軀幹，擺手時肩頭不摺）。
    blur：漸變帶裡的權重再用空間距離（不是網格的邊）做一次高斯模糊（σ 公尺）——減面後三角形大小不一，只沿邊擴散會一格粗一格細。
    pin：來源零件名；這些零件來的頂點在擴散時權重釘住不動（手掌一定 100% 跟著手臂走，不被肩膀的漸變帶拉回軀幹）"""
    parts = [o for o in b.parts if o.name.split('.')[0] in names]
    for o in parts:
        b.parts.remove(o)
    # 每個零件記來源編號（1 起算）：融合後每個頂點記「最近的來源是哪個零件」（屬性 fsrc，給關節稽核分手臂／軀幹，不匯出）
    for o in parts:
        a = o.data.attributes.new('fsrc', 'INT', 'POINT')
        k = src_code(o.name.split('.')[0])
        for d in a.data:
            d.value = k
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    src = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    src.name = name + '_src'
    # 來源資料：每個頂點的位置、顏色（頂點的第一個角）、骨頭權重
    sme = src.data
    s_pos = [v.co.copy() for v in sme.vertices]
    s_col = [None] * len(s_pos)
    col = sme.color_attributes['Color']
    for li, lp in enumerate(sme.loops):
        if s_col[lp.vertex_index] is None:
            s_col[lp.vertex_index] = tuple(col.data[li].color)
    gname = {g.index: g.name for g in src.vertex_groups}
    s_w = [{gname[g.group]: g.weight for g in v.groups} for v in sme.vertices]
    s_src = [d.value for d in sme.attributes['fsrc'].data]
    s_tree = BVHTree.FromObject(src, bpy.context.evaluated_depsgraph_get())
    s_polys = [list(p.vertices) for p in sme.polygons]
    # 新網格
    dup = src.copy()
    dup.data = src.data.copy()
    bpy.context.scene.collection.objects.link(dup)
    dup.name = name
    for g in list(dup.vertex_groups):
        dup.vertex_groups.remove(g)
    if sdf is not None:
        # 第九版：形狀是 SDF 平滑聯集（sdf.py）——surface nets 抽等值面、頂點投影回零面；不做體素重建、平滑、QuadriFlow
        import sdf as _sdf
        sf, lo, hi_, h = sdf
        V, Q = _sdf.surface_nets(sf, lo, hi_, h)
        V = _sdf.project(sf, V)
        me2 = bpy.data.meshes.new(name)
        me2.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in q) for q in Q])
        me2.validate()
        old = dup.data
        dup.data = me2
        bpy.data.meshes.remove(old)
        smooth = None
        quad = False
    else:
        m = dup.modifiers.new('rm', 'REMESH')
        m.mode = 'VOXEL'
        m.voxel_size = voxel
        m.adaptivity = 0.0
        _apply(dup, m)
    if smooth:
        m = dup.modifiers.new('sm', 'LAPLACIANSMOOTH')
        m.lambda_factor = smooth[0]
        m.iterations = smooth[1]
        m.use_volume_preserve = True
        m.use_normalized = True
        _apply(dup, m)
    # 減面前留一份高解析的平滑網格：減面後的法線從它抄（大三角形上的法線內插在卡通光照的明暗階上會切出多邊形）
    hi = dup.copy()
    hi.data = dup.data.copy()
    bpy.context.scene.collection.objects.link(hi)
    for p in hi.data.polygons:
        p.use_smooth = True
    if nrm_smooth:
        # 法線來源再多平滑幾十次：體素重建留下的細小波紋（幾公釐）會被卡通光照的明暗階放大成一塊塊的斑；只影響明暗，不改外形
        m = hi.modifiers.new('ns', 'LAPLACIANSMOOTH')
        m.lambda_factor = 0.5
        m.iterations = nrm_smooth
        m.use_volume_preserve = True
        m.use_normalized = True
        _apply(hi, m)
    nt = sum(len(p.vertices) - 2 for p in dup.data.polygons)
    if quad and nt > tris and _quad(dup, tris, quad_voxel):
        nt = sum(len(p.vertices) - 2 for p in dup.data.polygons)
    if nt > tris:
        m = dup.modifiers.new('dc', 'DECIMATE')
        m.decimate_type = 'COLLAPSE'
        m.ratio = tris / nt
        m.use_symmetry = True
        m.symmetry_axis = 'X'
        m.use_collapse_triangulate = True
        _apply(dup, m)
        # 減面後再輕輕鬆弛：減面留下的細長三角形攤開，平滑著色才看不出稜角
        m = dup.modifiers.new('rx', 'LAPLACIANSMOOTH')
        m.lambda_factor = relax[0]
        m.iterations = relax[1]
        m.use_volume_preserve = True
        m.use_normalized = True
        _apply(dup, m)
    if sdf is not None:
        # 減面、鬆弛之後再投影回零面（形狀精確，三角形攤開）
        import sdf as _sdf
        P = np.array([tuple(v.co) for v in dup.data.vertices])
        P = _sdf.project(sdf[0], P)
        for v, p in zip(dup.data.vertices, P):
            v.co = tuple(p)
        snap = ()
    if snap:
        # 第七版（主 session：手臂表面一塊塊、像充氣氣球）：手臂那段（沿轉軸 t0 以外，t0 → t1 漸變）貼回原始平滑的旋轉體——
        # 重拓撲只留在肩膀過渡帶；只動「最近的來源是手臂」的頂點（軀幹靠近手臂的地方不會被吸過去）
        arm_polys = [p for p in s_polys if all(SRC[s_src[k]] == 'arm' for k in p)]
        if arm_polys:
            abvh = BVHTree.FromPolygons(s_pos, arm_polys)
            for v in dup.data.vertices:
                loc0, _, fi, _ = s_tree.find_nearest(v.co)
                if fi is None or SRC[s_src[s_polys[fi][0]]] != 'arm':
                    continue
                for piv, ax, t0, t1 in snap:
                    if v.co.x * piv.x <= 0:
                        continue
                    t = (v.co - Vector(piv)).dot(Vector(ax))
                    if t <= t0:
                        continue
                    loc, _, _, _ = abvh.find_nearest(v.co)
                    if loc is None:
                        continue
                    x = min(1.0, (t - t0) / (t1 - t0))
                    v.co = v.co.lerp(loc, x * x * (3 - 2 * x))
    me = dup.data
    # 顏色、權重：最近的面上最近的來源頂點
    pos = [v.co.copy() for v in me.vertices]
    near = []
    for p in pos:
        loc, _, fi, _ = s_tree.find_nearest(p)
        vs = s_polys[fi]
        near.append(min(vs, key=lambda k: (s_pos[k] - loc).length))
    # 顏色交界（赤鬼的胸口、河童的肚子）沿網格擴散幾次：最近頂點抄來的顏色在交界是一格一格的階梯
    VC = np.array([s_col[n] for n in near], float)
    E0 = np.array([e.vertices[:] for e in me.edges])
    for _ in range(color_iters):
        acc = VC.copy()
        deg = np.ones(len(VC))
        np.add.at(acc, E0[:, 0], VC[E0[:, 1]])
        np.add.at(acc, E0[:, 1], VC[E0[:, 0]])
        np.add.at(deg, E0[:, 0], 1)
        np.add.at(deg, E0[:, 1], 1)
        VC = acc / deg[:, None]
    while me.color_attributes:
        me.color_attributes.remove(me.color_attributes[0])
    ca = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
    for li, lp in enumerate(me.loops):
        c = tuple(VC[lp.vertex_index])
        ca.data[li].color = keep_color(pos[lp.vertex_index], c) if keep_color else c
    me.color_attributes.active_color = ca
    if 'fsrc' in me.attributes:
        me.attributes.remove(me.attributes['fsrc'])
    fa = me.attributes.new('fsrc', 'INT', 'POINT')
    for i, n in enumerate(near):
        fa.data[i].value = s_src[n]
    bones = sorted({k for w in s_w for k in w})
    W = np.zeros((len(pos), len(bones)))
    bi = {k: i for i, k in enumerate(bones)}
    for i, n in enumerate(near):
        for k, w in s_w[n].items():
            W[i, bi[k]] = w
    # 漸變帶：中心半徑內、兩根骨頭之間沿網格擴散
    pinned = np.array([SRC[s_src[n]] in pin for n in near], bool)
    if bands:
        E = np.array([e.vertices[:] for e in me.edges])
        P = np.array([tuple(p) for p in pos])
        for A, B, c, r in bands:
            if A not in bi or B not in bi:
                continue
            ia, ib = bi[A], bi[B]
            reg = np.linalg.norm(P - np.array(tuple(c)), axis=1) < r
            reg &= ~pinned
            for _ in range(band_iters):
                acc = W.copy()
                deg = np.ones(len(P))
                np.add.at(acc, E[:, 0], W[E[:, 1]])
                np.add.at(acc, E[:, 1], W[E[:, 0]])
                np.add.at(deg, E[:, 0], 1)
                np.add.at(deg, E[:, 1], 1)
                nw = acc / deg[:, None]
                # 只改區域內、只動 A／B 兩欄（其他骨頭的權重不變）
                for k in (ia, ib):
                    W[reg, k] = nw[reg, k]
        W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    if top:
        P = np.array([tuple(p) for p in pos])
        for A, B, c, h in top:
            if A not in bi or B not in bi:
                continue
            ia, ib = bi[A], bi[B]
            x = np.clip((P[:, 2] - c.z) / h, 0, 1)
            k = x * x * (3 - 2 * x)
            side = np.sign(c.x) * P[:, 0] > 0
            k = np.where(side & ~pinned, k, 0.0)
            mv = W[:, ib] * k
            W[:, ib] -= mv
            W[:, ia] += mv
    if blur and bands:
        P = np.array([tuple(p) for p in pos])
        kd = KDTree(len(pos))
        for i, p in enumerate(pos):
            kd.insert(p, i)
        kd.balance()
        reg = np.zeros(len(pos), bool)
        for A, B, c, r in bands:
            reg |= np.linalg.norm(P - np.array(tuple(c)), axis=1) < r
        reg &= ~pinned
        W2 = W.copy()
        for i in np.nonzero(reg)[0]:
            hits = kd.find_range(pos[i], 3 * blur)
            idx = np.array([h[1] for h in hits])
            d = np.array([h[2] for h in hits])
            g = np.exp(-0.5 * (d / blur) ** 2)
            W2[i] = (W[idx] * g[:, None]).sum(0) / g.sum()
        W = W2
    for k, i in bi.items():
        g = dup.vertex_groups.new(name=k)
        for vi in np.nonzero(W[:, i] > 1e-4)[0]:
            g.add([int(vi)], float(W[vi, i]), 'REPLACE')
    # 貼圖座標
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    layer = me.uv_layers.new(name='UVMap')
    if isinstance(uv, tuple) and uv[0] == 'cyl':
        # 繞 Z 軸的圓筒展開（同 Builder 的 cyl）：u ＝ 角度、v ＝ 高度；每個面以第一個角的角度為準，跨過背後接縫的面不會被拉成一整條
        _, rectf, zlo, zhi = uv
        for poly in me.polygons:
            ref = None
            for li in poly.loop_indices:
                co = pos[me.loops[li].vertex_index]
                a = math.atan2(co.y, co.x)
                if ref is None:
                    ref = a
                else:
                    while a - ref > math.pi:
                        a -= 2 * math.pi
                    while a - ref < -math.pi:
                        a += 2 * math.pi
                u = (ref / (2 * math.pi)) % 1.0 + (a - ref) / (2 * math.pi)
                layer.data[li].uv = rectf(u, 1 - (co.z - zlo) / max(zhi - zlo, 1e-6))
    else:
        for li, lp in enumerate(me.loops):
            layer.data[li].uv = uv(pos[lp.vertex_index]) if uv else (b.atlas_white or (0.5, 0.5))
    for p in me.polygons:
        p.use_smooth = True
    # 法線：照角度加權（面積加權在減面後大小不一的三角形上反而看得到一塊一塊）
    if sdf is not None:
        # 第九版：法線直接用 SDF 的梯度（解析法線）——卡通光照下不會有多邊形折線
        import sdf as _sdf
        me = dup.data
        V = np.array([tuple(v.co) for v in me.vertices])
        me.normals_split_custom_set_from_vertices([tuple(n) for n in _sdf.normals(sdf[0], V)])
    elif nrm_blur:
        # 法線：每個頂點取空間裡附近頂點法線的高斯平均（σ ＝ nrm_blur 公尺；方向差超過 90° 的不算，手掌和肚子不會互相影響）。
        # 遊戲的卡通光照只有 3 階：大片表面落在明暗交界附近時，幾度的法線波動（體素重建的細紋）就會切出不規則的斑
        me = dup.data
        V = np.array([tuple(v.co) for v in me.vertices])
        N0 = np.array([tuple(v.normal) for v in me.vertices])
        kd = KDTree(len(V))
        for i, p in enumerate(V):
            kd.insert(p, i)
        kd.balance()
        N1 = np.zeros_like(N0)
        for i in range(len(V)):
            hits = kd.find_range(V[i], 3 * nrm_blur)
            idx = np.array([h[1] for h in hits])
            d = np.array([h[2] for h in hits])
            w = np.exp(-0.5 * (d / nrm_blur) ** 2) * (N0[idx] @ N0[i] > 0)
            N1[i] = (N0[idx] * w[:, None]).sum(0)
        N1 /= np.maximum(np.linalg.norm(N1, axis=1, keepdims=True), 1e-9)
        if nrm_src:
            # 離交界遠的地方：法線抄「原始平滑零件」（球、旋轉體，法線是解析的、絕對順）——卡通光照的明暗交界和第五版一樣是順的曲線；
            # 交界（最近的來源零件不同的地方）nrm_src 公尺內漸漸改用上面的空間平均（兩個零件的法線在那裡本來就不連續）
            from mathutils.interpolate import poly_3d_calc
            SN = [v.normal.copy() for v in sme.vertices]
            code = np.array([s_src[n] for n in near])
            E1 = np.array([e.vertices[:] for e in me.edges])
            jv = np.unique(E1[code[E1[:, 0]] != code[E1[:, 1]]].ravel())
            if len(jv):
                kj = KDTree(len(jv))
                for k, i in enumerate(jv):
                    kj.insert(V[i], k)
                kj.balance()
                dj = np.array([kj.find(V[i])[2] for i in range(len(V))])
            else:
                dj = np.full(len(V), 1e9)
            x = np.clip(dj / nrm_src, 0, 1)
            wsrc = x * x * (3 - 2 * x)
            N2 = np.zeros_like(N1)
            for i in range(len(V)):
                loc, _, fi, _ = s_tree.find_nearest(Vector(V[i]))
                vs = s_polys[fi]
                wts = poly_3d_calc([s_pos[k] for k in vs], loc)
                n = sum((SN[k] * w for k, w in zip(vs, wts)), Vector())
                if n.length < 1e-9 or n.dot(Vector(N0[i])) < 0.3:  # 抄到裡面的面（藏在別的零件裡）就不抄
                    wsrc[i] = 0.0
                    continue
                N2[i] = tuple(n.normalized())
            N1 = wsrc[:, None] * N2 + (1 - wsrc[:, None]) * N1
            N1 /= np.maximum(np.linalg.norm(N1, axis=1, keepdims=True), 1e-9)
        me.normals_split_custom_set_from_vertices([tuple(n) for n in N1])
    elif nrm_from_hi:
        m = dup.modifiers.new('dt', 'DATA_TRANSFER')
        m.object = hi
        m.use_loop_data = True
        m.data_types_loops = {'CUSTOM_NORMAL'}
        m.loop_mapping = 'POLYINTERP_NEAREST'
        _apply(dup, m)
    else:
        m = dup.modifiers.new('wn', 'WEIGHTED_NORMAL')
        m.mode = 'CORNER_ANGLE'
        m.keep_sharp = False
        m.weight = 50
        _apply(dup, m)
    bpy.data.objects.remove(hi, do_unlink=True)
    import os
    if os.environ.get('FDEBUG'):
        me = dup.data
        vn = np.zeros((len(me.vertices), 3))
        for li, lp in enumerate(me.loops):
            vn[lp.vertex_index] += np.array(me.corner_normals[li].vector)
        vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)
        E = np.array([e.vertices[:] for e in me.edges])
        d = np.degrees(np.arccos(np.clip((vn[E[:, 0]] * vn[E[:, 1]]).sum(1), -1, 1)))
        print('FDEBUG', name, me.has_custom_normals, len(me.vertices), 'edge normal dev mean %.1f p90 %.1f max %.1f' % (d.mean(), np.percentile(d, 90), d.max()))
    bpy.data.objects.remove(src, do_unlink=True)
    b.parts.append(dup)
    return dup
