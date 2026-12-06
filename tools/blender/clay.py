"""把 sdfbody 的距離場變成 Blender 的身體網格（docs/39、docs/29 4e）：表面網格 → 骨頭權重（擴散）→ 左右對稱減面 → 依位置切出乾淨的色塊邊界 → 上色。
色塊的邊界（袖口、衣領、下襬、褲管）用「平面切開」：減面後的三角形邊不規則，直接依面上色邊界會鋸齒；先沿平面切一刀，邊界就是一條乾淨的線。"""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector
import lib


def build(body, name, lo, hi, h, bones, target_tris, iters=30, cuts=(), color_of=None, uv_white=(0.5, 0.5), keep_joints=0.0, smooth_iters=2, snap=0.0035, symmetric=True, uv_of=None, fair_deg=28.0, fair_iters=0):
    """body：sdfbody.Body；bones：骨頭名稱（vertex group）；cuts：[(平面上一點, 法線, 只切這些面的條件 f(面中心)→bool)]；
    color_of(面中心 Vector) → '#hex'。回傳 Blender 物件（有 'Color' 角色色、'UVMap'、vertex groups）。"""
    V, Q, lab = body.polygonize(lo, hi, h)
    W = body.weights(V, Q, lab, bones, iters)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], [tuple(q) for q in Q])
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    groups = [ob.vertex_groups.new(name=b) for b in bones]
    for gi, g in enumerate(groups):
        col = W[:, gi]
        for vi in np.nonzero(col > 0.002)[0]:
            g.add([int(vi)], float(col[vi]), 'REPLACE')
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    n0 = len(me.polygons) * 2
    dec = ob.modifiers.new('dec', 'DECIMATE')
    dec.decimate_type = 'COLLAPSE'
    dec.ratio = min(1.0, target_tris / max(n0, 1))
    dec.use_symmetry = symmetric  # 左右對稱減面（不對稱的配件，例如小黃瓜，不能開）
    dec.symmetry_axis = 'X'
    dec.use_collapse_triangulate = True
    if keep_joints > 0:
        # 關節帶少減一點面（彎曲的地方需要多一點頂點，不然減面後的大三角形會在腋下、胯下折出稜線）
        jw = 1 - W.max(1)  # 0 = 只屬於一根骨頭；越接近關節越大
        kg = ob.vertex_groups.new(name='_keep')
        for vi in range(len(V)):
            kg.add([vi], float(min(1.0, 1 - jw[vi] * 2.5)), 'REPLACE')
        dec.vertex_group = '_keep'
        dec.vertex_group_factor = keep_joints
    bpy.ops.object.modifier_apply(modifier='dec')
    if keep_joints > 0:
        ob.vertex_groups.remove(ob.vertex_groups['_keep'])
    # 色塊邊界：沿平面切開
    bm = bmesh.new()
    bm.from_mesh(me)
    # 減面後的細長三角形會在彎曲處折出稜線（關節稽核的夾角量得到）：先翻邊整理、再輕輕抹平兩次
    bmesh.ops.beautify_fill(bm, faces=bm.faces, edges=bm.edges)
    for _ in range(smooth_iters):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    # 只抹平「有稜線」的頂點（相鄰面夾角 > fair_deg）：減面後零星的稜線會讓關節稽核的折線超標；
    # 全體多抹幾次會讓網格縮、自相交（河童試過：穿入量到 37 公分的異常值），所以只動有稜線的地方
    for _ in range(fair_iters):
        bm.normal_update()
        vs = set()
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0) > math.radians(fair_deg):
                vs.update(e.verts)
        if not vs:
            break
        bmesh.ops.smooth_vert(bm, verts=list(vs), factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    for co, no, sel in cuts:
        faces = [f for f in bm.faces if sel(f.calc_center_median())]
        # 先把離切線很近的頂點吸到線上：不然切出來的三角形又細又長，彎曲時會翻面（關節稽核第一次就抓到左胯 6 個）
        co_v, no_v = Vector(co), Vector(no).normalized()
        for v in {v for f in faces for v in f.verts}:
            d = (v.co - co_v).dot(no_v)
            if abs(d) < snap:
                v.co -= no_v * d
        geom = list({e for f in faces for e in f.edges}) + faces + list({v for f in faces for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Vector(co), plane_no=Vector(no).normalized(), dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    attr = me.color_attributes.new(name='Color', type='FLOAT_COLOR', domain='CORNER')
    for p in me.polygons:
        c = lib.hex_color(color_of(p.center)) if color_of else (1, 1, 1, 1)
        for li in p.loop_indices:
            attr.data[li].color = c
    uvl = me.uv_layers.new(name='UVMap')
    for d in uvl.data:
        d.uv = uv_white
    if uv_of:
        # 布料貼圖（例：僧衣、袖子的織紋）：uv_of(面中心) → None（純白＝只用頂點色）或 (f(座標) → (繞一圈的 s, 直向的 t), 貼圖格→UV 的函式)；
        # s 是週期的：每個面自己決定分支（同 lib.Builder 的圓柱展開），跨過接縫的面不會被拉成一整圈
        for p in me.polygons:
            m = uv_of(p.center)
            if m is None:
                continue
            f, to_uv = m
            st = [f(me.vertices[me.loops[li].vertex_index].co) for li in p.loop_indices]
            ref = st[0][0]
            for li, (s_, t_) in zip(p.loop_indices, st):
                while s_ - ref > 0.5:
                    s_ -= 1
                while s_ - ref < -0.5:
                    s_ += 1
                uvl.data[li].uv = to_uv(s_ % 1.0 if s_ == ref else (ref % 1.0) + (s_ - ref), t_)
    # 權重：每個頂點最多 4 根骨頭（glTF），去掉太小的再正規化
    for v in me.vertices:
        ws = sorted(((g.group, g.weight) for g in v.groups), key=lambda x: -x[1])
        keep = [(gi, w) for gi, w in ws[:4] if w >= 0.02] or ws[:1]
        s = sum(w for _, w in keep)
        for gi, _ in ws:
            ob.vertex_groups[gi].remove([v.index])
        for gi, w in keep:
            ob.vertex_groups[gi].add([v.index], w / s, 'REPLACE')
    return ob
