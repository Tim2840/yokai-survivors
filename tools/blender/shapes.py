"""建模的共用小工具（D108 起：提燈小僧、河童、赤鬼都用）：沿折線的管子、身體表面的 BVH、射到表面、
從一整塊身體切出「頭」（只給五官稽核與貼片用）、貼片貼到實際的頭表面、不吃 AO 的記號、人體的布料展開。
（第二版造型 chochin.py／kappa.py 的同名函式搬過來；那兩個檔在 D108 拿掉了，在 git 歷史裡。）"""
import math
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from atlas import rect_uv


def tube(b, name, pts, r, color, bone, seg=6, uv=None, closed=False, rs=None):
    """沿折線掃一圈圓（rs：每個點的半徑倍率）；uv = 貼圖格（u 沿長度、v 繞一圈），None = 只用頂點色"""
    bm = bmesh.new()
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        a = pts[(i - 1) % n] if (closed or i > 0) else p
        c = pts[(i + 1) % n] if (closed or i < n - 1) else p
        t = (c - a).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        rr = r * (rs[i] if rs else 1.0)
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * rr) for k in range(seg)])
    m = n if closed else n - 1
    faces = []
    for i in range(m):
        A, B_ = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            faces.append((bm.faces.new((A[k], A[(k + 1) % seg], B_[(k + 1) % seg], B_[k])), i, k))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = b._finish(bm, name, color, bone)
    if uv:
        lay = ob.data.uv_layers['UVMap']
        L = [0.0]
        for i in range(1, n + (1 if closed else 0)):
            L.append(L[-1] + (pts[i % n] - pts[i - 1]).length)
        tot = L[-1] or 1
        for p in ob.data.polygons:
            if p.index >= len(faces):
                continue  # 兩端的蓋子：純白
            _, i, k = faces[p.index]
            for li in p.loop_indices:
                vi = ob.data.loops[li].vertex_index
                ring, kk = divmod(vi, seg)
                s_ = L[i] if ring == i else L[i + 1]
                v_ = 1.0 if (k == seg - 1 and kk == 0) else kk / seg
                lay.data[li].uv = rect_uv(uv, s_ / tot, v_)
    return ob


def body_bvh(ob, bones=None):
    """身體表面的 BVH；bones：只要「主要骨頭在這些裡面」的面（腰帶只貼軀幹，不會射到垂在腰邊的手）"""
    me = ob.data
    verts = [ob.matrix_world @ v.co for v in me.vertices]
    if bones is None:
        return BVHTree.FromPolygons(verts, [tuple(p.vertices) for p in me.polygons])
    names = {g.index: g.name for g in ob.vertex_groups}
    dom = [names.get(max(v.groups, key=lambda g: g.weight).group) if len(v.groups) else None for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons if all(dom[i] in bones for i in p.vertices)]
    return BVHTree.FromPolygons(verts, polys)


def surf(bvh, p, d, lift):
    """從 p 往 d 方向射到身體表面，回傳表面點＋法線 × lift"""
    h = bvh.ray_cast(p, d.normalized())
    if h[0] is None:
        h = bvh.find_nearest(p)
    return h[0] + h[1] * lift, h[1]


def head_proxy(body, hc, hr, chin=0.8, near=0.015):
    """給五官稽核與貼片用的「頭」：一整塊身體裡、在頭的橢球附近（±near）而且在下巴（中心以下 chin × 直向半徑）以上的面，複製成一個物件。
    量完要刪掉、不匯出（稽核規格 audit_only: ['head']，不算三角形）。"""
    me = body.data
    keep = set()
    for p in me.polygons:
        c = p.center
        q = Vector(((c.x - hc.x) / hr[0], (c.y - hc.y) / hr[1], (c.z - hc.z) / hr[2]))
        if abs(q.length - 1) * min(hr) < near and c.z > hc.z - hr[2] * chin:
            keep.add(p.index)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context='FACES')
    m2 = bpy.data.meshes.new('head')
    bm.to_mesh(m2)
    bm.free()
    ob = bpy.data.objects.new('head', m2)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def hug_decal(ob, bvh, hc, lift, back=-0.006):
    """貼片頂點挪到實際的頭表面上（從頭的中心往外射；build.decal() 先建前面一層（浮 lift）、再建後面一層（沉 back），各一半頂點）"""
    me = ob.data
    half = len(me.vertices) // 2
    inv = ob.matrix_world.inverted()
    for v in me.vertices:
        p = ob.matrix_world @ v.co
        d = (p - hc).normalized()
        h = bvh.ray_cast(hc + d * 0.8, -d, 0.79)  # 只接受頭中心以前打到的點：那一片不在切出來的頭裡時，射線會穿過中心打到後腦（嘴被放到頭頂後面）
        if h[0] is None:
            continue
        v.co = inv @ (h[0] + h[1] * (lift if v.index < half else back))
    me.update()
    return ob


def mark_no_ao(ob, sel=None):
    """角色色的 alpha 設 0.5：bake.bake_ao() 跳過這些角（之後還原成 1）。sel(面中心, 面) → True 才標"""
    me = ob.data
    col = me.color_attributes['Color']
    for p in me.polygons:
        if sel is not None and not sel(ob.matrix_world @ p.center, p):
            continue
        for li in p.loop_indices:
            c = col.data[li].color
            col.data[li].color = (c[0], c[1], c[2], 0.5)


def cyl_about(origin, axis, t0, t1):
    """圓柱展開：繞 axis（過 origin）一圈 = s 0→1，沿 axis 從 t0 到 t1 = t 0→1（給 clay.build 的 uv_of 用）"""
    axis = axis.normalized()
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(ref).normalized()
    v = axis.cross(u).normalized()

    def f(co):
        d = Vector(co) - origin
        a = math.atan2(d.dot(v), d.dot(u))
        h = d.dot(axis)
        return (a / (2 * math.pi)) % 1.0, (t1 - h) / (t1 - t0)
    return f
def ring_on_body(bvh, z, lift, n=24, sq=1.0):
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        d = Vector((math.cos(a), math.sin(a) * sq, 0))
        p, _ = surf(bvh, Vector((0, 0, z)) + d * 0.6, -d, lift)
        pts.append(p)
    return pts


