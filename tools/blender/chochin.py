"""提燈小僧第二版（docs/39 第 2 節，D107，2026-12-05）：頭是一顆紅紙燈籠（提灯お化け風），身體是一整塊黏土。

造型（使用者設定圖的文字版）：
- 頭＝紅紙燈籠：橫向竹骨、上下黑蓋、頂上黑色提把，提把綁一撮黑髮（髷）＋麻繩。
- 臉畫在燈籠紙上：大黑眼＋白高光、粗短黑眉、腮紅、張大的嘴（一顆門牙）＋**長長的紅舌頭伸出來垂下**（立體，會晃）。
- 身體：深藍舊和服＋方形補丁（縫線）、粗麻繩腰帶＋背後大蝴蝶結、黑色短褲、草鞋；膚色圓手。1.5 頭身左右的嬰兒體型。
- 右手提一盞發黃光、有笑臉的小燈籠（腰的高度、身體外側：docs/29 第 4 節「手持物不放在臉的高度」）。
- 化身（docs/39 第 4 節）：一階 燈籠頭大一號＋背後金色家紋牌＋兩側金流蘇＋金邊；二階 再加燈籠頭發光、身邊兩盞漂浮的小燈籠。

做法：
- 身體（軀幹、脖子、手臂、手、腿、腳）用 sdfbody 的平滑聯集一次長成一整塊網格（clay.build）：關節自然、沒有接縫；
  權重沿表面擴散 → 關節帶有平滑的過渡；docs/29 4e 的關節稽核在匯出前量。
- 燈籠頭、舌頭、腰帶、草鞋、小燈籠是配件（整塊綁在一根骨頭上；稽核規定配件可以分開）。
- 臉照舊用貼片（decal）：docs/29 的五官稽核 C、D 照量。燈籠頭沒有頭髮：髮際線 = 燈籠紙的上緣（上蓋的下面），
  所以「眼睛高度、嘴的高度、離下巴」量的是「紙的上緣 → 紙的下緣」這段臉；頭髮連續與厚度（A、B）不適用（bald），
  提把上那撮髷是配件，不算頭髮。
"""
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bmesh
import lib
import sdfbody
import clay
from lib import Builder
from atlas import CHOCHIN as CA, LANTERN as LN, rect_uv

NAVY = '#2b3652'  # 深藏青（設定圖是暗的藍灰；第一版的寶藍太亮，主 session 審核）
SHORTS = '#2a2430'
SKIN = '#ffd8bd'
LACQUER = '#221c24'
GOLD = '#f2c14e'
ROPE = '#d8c08a'
HAIRK = '#1c1418'
TONGUE = '#e6455a'
COLLAR = '#1c2438'  # 和服同色系的深色領（設定圖沒有白領）
STRAP = '#c0392b'
LAMP = '#ffcf7a'
WHITE = '#ffffff'
DZ = 0.015  # 整個身體抬高（草鞋的厚度）
NECK_TOP = 0.47 + DZ  # 燈籠下蓋的底（第二版：身體壓矮，接近 1.5 頭身）
HEM, SHORTS_END, NECK_Z = 0.18 + DZ, 0.115 + DZ, 0.445 + DZ

BONES = ['body', 'head', 'armL', 'armR', 'handL', 'handR', 'legL', 'legR', 'footL', 'footR']
JOINTS = [('左肩', 'body', 'armL'), ('右肩', 'body', 'armR'), ('左手腕', 'armL', 'handL'), ('右手腕', 'armR', 'handR'),
          ('左胯', 'body', 'legL'), ('右胯', 'body', 'legR'), ('左腳踝', 'legL', 'footL'), ('右腳踝', 'legR', 'footR'), ('脖子', 'body', 'head')]
SPEC = {'head': ['head'], 'hair': [], 'eyes': ['eye'], 'mouth': ['mouth'], 'bald': True,
        'loose_ok': ['floatlamp', 'floatcap', 'floatcapb'], 'max_tris': 8000}


def shoulder(sx):
    return Vector((sx * 0.125, 0.0, 0.39 + DZ))


def hand_c(sx):
    return Vector((sx * 0.33, -0.05, 0.255 + DZ))


def wrist(sx):
    s, h = shoulder(sx), hand_c(sx)
    return s + (h - s) * 0.8


def body_sdf():
    B = sdfbody.Body()
    # 第二版：矮胖（軀幹高 0.36 → 0.33、寬 0.2 → 0.215），圓肚子更往前
    B.ellipsoid((0, 0.0, 0.29 + DZ), (0.215, 0.18, 0.18), 'body', 'torso', 0.0)
    B.ellipsoid((0, -0.035, 0.26 + DZ), (0.2, 0.175, 0.15), 'body', 'belly', 0.04)
    B.capsule((0, 0, 0.39 + DZ), (0, 0, 0.53 + DZ), 0.072, 0.068, 'head', 'neck', 0.08)
    for sx, s in ((-1, 'L'), (1, 'R')):
        B.capsule(tuple(shoulder(sx)), tuple(wrist(sx)), 0.068, 0.066, 'arm' + s, 'sleeve', 0.1)
        # 厚厚的圓手掌＋明顯的大拇指（往前、往身體內側、朝上；圓角小一點，拇指才分得出來）
        B.ellipsoid(tuple(hand_c(sx)), (0.06, 0.058, 0.064), 'hand' + s, 'hand', 0.03)
        B.ellipsoid(tuple(hand_c(sx) + Vector((-sx * 0.022, -0.05, 0.03))), (0.026, 0.03, 0.032), 'hand' + s, 'thumb', 0.012)
        B.capsule((sx * 0.11, 0, 0.17 + DZ), (sx * 0.115, -0.005, 0.08 + DZ), 0.068, 0.064, 'leg' + s, 'leg', 0.1)
        B.ellipsoid((sx * 0.115, -0.035, 0.05 + DZ), (0.064, 0.09, 0.05), 'foot' + s, 'foot', 0.04)
    return B


def color_of(p):
    """一整塊身體依位置上色（邊界在 clay.build 先沿平面切開，所以是乾淨的直線）"""
    ax = abs(p.x)
    sx = 1 if p.x > 0 else -1
    a, h = shoulder(sx), hand_c(sx)
    d = (h - a).normalized()
    t = max(0.0, min((p - a).dot(d), (h - a).length))
    # 手臂與手：只看離手臂軸線近的面（第一版用「|x| > 0.17」當手臂，矮胖的版本軀幹側面、褲子也被歸成手臂 → 下襬側面變鋸齒）
    if (p - (a + d * t)).length < 0.1 and (p - a).dot(d) > 0.02:
        return SKIN if (p - wrist(sx)).dot(d) > 0 else NAVY
    if p.z > NECK_Z and ax < 0.13:
        return SKIN
    if p.z < SHORTS_END:  # 褲管以下是腿（第一版多一個 |x| > 0.045 的條件：沒有切線，胯下出現黑色尖角）
        return SKIN
    if p.z < HEM:
        return SHORTS
    return NAVY


def cuts():
    # 選取範圍要比三角形大：矮胖的版本下襬附近的三角形比較大，中心落在範圍外就沒被切到 → 依面中心上色變成鋸齒（關節特寫圖抓到的）
    out = [((0, 0, HEM), (0, 0, 1), lambda c: abs(c.z - HEM) < 0.08 and abs(c.x) < 0.3),
           ((0, 0, SHORTS_END), (0, 0, 1), lambda c: abs(c.z - SHORTS_END) < 0.06),
           ((0, 0, NECK_Z), (0, 0, 1), lambda c: abs(c.z - NECK_Z) < 0.06 and abs(c.x) < 0.12)]
    for sx in (-1, 1):
        w = wrist(sx)
        d = (hand_c(sx) - shoulder(sx)).normalized()
        out.append((tuple(w), tuple(d), lambda c, w=w, sx=sx: (c - w).length < 0.1 and c.x * sx > 0.15))
    return out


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


def lantern_head(M, b, s, cz, lit):
    """燈籠頭（s = 大小倍率，cz = 中心高度）；回傳 (頭頂的高度, 下蓋底的高度)"""
    R, SZ, ZT, RIB, SAG = LN['R'] * s, LN['SZ'], LN['ZT'], LN['RIB'], LN['SAG'] * s
    # 紙：橢球的一段（±ZT），竹骨的地方最外、中間往內凹一點；兩圈一條竹骨
    prof = []
    nr = int(round(2 * ZT / RIB)) * 2
    for k in range(nr + 1):
        zn = -ZT + 2 * ZT * k / nr
        z = zn * s
        r = R * math.sqrt(max(1e-4, 1 - (z / (R * SZ)) ** 2)) - (SAG if k % 2 else 0.0)
        prof.append((r, z))
    key = 'headPaperLit' if lit else 'headPaper'
    b.uv(('cyl', lambda s_, t_: rect_uv(CA[key], s_, t_))).lathe('head', prof, (0, 0, cz), WHITE, 'head', seg=HEAD_SEG)
    rt = prof[-1][0]
    cap = GOLD if M.CUR_FORM else LACQUER
    # 上下黑蓋（木頭上漆）：蓋住紙的上下緣，邊緣一圈（化身是金邊）
    b.lathe('capbot', [(rt * 0.78, -0.045 * s), (rt * 1.04, -0.035 * s), (rt * 1.06, 0.004 * s), (rt * 0.92, 0.012 * s)], (0, 0, cz - ZT * s), LACQUER, 'head', seg=20)
    b.lathe('captop', [(rt * 0.92, -0.012 * s), (rt * 1.06, -0.004 * s), (rt * 1.04, 0.035 * s), (rt * 0.72, 0.05 * s)], (0, 0, cz + ZT * s), LACQUER, 'head', seg=20)
    b.torus('caprim', rt * 1.06, 0.008 * s, (0, 0, cz - ZT * s - 0.016 * s), cap, 'head', seg=18, tube=3)
    b.torus('caprim', rt * 1.06, 0.008 * s, (0, 0, cz + ZT * s + 0.016 * s), cap, 'head', seg=18, tube=3)
    top = cz + ZT * s + 0.05 * s
    # 提把：頂上一道黑色的拱（兩腳插在上蓋裡）
    arc = [Vector((math.cos(math.pi * k / 10) * 0.11 * s, 0.0, top - 0.012 + math.sin(math.pi * k / 10) * 0.1 * s)) for k in range(11)]
    tube(b, 'handle', arc, 0.017 * s, LACQUER, 'head', seg=6)
    peak = top - 0.012 + 0.1 * s
    # 髷：提把頂上綁一撮黑髮（往後翹的一束）＋麻繩綁三圈
    b.sphere('knot', 0.032 * s, (0, 0.0, peak + 0.012 * s), HAIRK, 'head', scale=(1.0, 1.2, 0.9), seg=10, rings=6)
    tuft = [Vector((0, 0.0, peak + 0.02 * s)), Vector((0, 0.035 * s, peak + 0.06 * s)), Vector((0, 0.08 * s, peak + 0.075 * s)), Vector((0, 0.12 * s, peak + 0.055 * s))]
    tube(b, 'tuft', tuft, 0.026 * s, HAIRK, 'head', seg=7, rs=[1.0, 1.1, 0.8, 0.35])
    for k in (-1, 1):
        b.torus('knotrope', 0.03 * s, 0.0065 * s, (0, k * 0.01 * s, peak + 0.012 * s), ROPE, 'head', rot=(math.pi / 2, 0, 0), seg=10, tube=3)
    return peak + 0.08 * s, cz - ZT * s - 0.045 * s, rt


HEAD_SEG = 22  # 燈籠紙的段數（lathe 的 seg；hug() 要知道）


def hug(ob, s, cz, lift, back=-0.006):
    """把貼片的頂點從「理想橢球」挪到「燈籠的外包絡」上：直向照舊是橢球（＝竹骨那一圈，紙在竹骨之間往內凹，貼片要蓋在竹骨外面），
    橫向改成 22 段多邊形的實際半徑——貼在理想橢球上時，多邊形的平面比橢球低 4 公釐，側面看得到貼片的邊浮起來（檢視圖抓到的）；
    第一次改成直接射到燈籠表面，竹骨的凸起從大眼睛中間穿出來（也是檢視圖抓到的）。
    build.decal() 先建前面一層、再建後面一層（各一半頂點），浮出距離是已知的 lift／back；高度不變（稽核量的五官高度不會跑掉）。"""
    R, SZ = LN['R'] * s, LN['SZ']
    me = ob.data
    half = len(me.vertices) // 2
    inv = ob.matrix_world.inverted()
    step = 2 * math.pi / HEAD_SEG
    for v in me.vertices:
        p = ob.matrix_world @ v.co
        th = math.atan2(p.y, p.x)
        phi = (th % step) - step / 2
        rv = R * math.sqrt(max(1e-6, 1 - ((p.z - cz) / (R * SZ)) ** 2))
        rp = rv * math.cos(step / 2) / math.cos(phi)
        off = lift if v.index < half else back
        r = rp + off
        v.co = inv @ Vector((math.cos(th) * r, math.sin(th) * r, p.z))
    me.update()
    return ob


def face(M, b, s, cz, lit):
    M.use_head(cz, LN['R'] * s, (1.0, 1.0, LN['SZ']))
    headp = next(p for p in b.parts if p.name.split('.')[0] == 'head')
    suf = 'Lit' if lit else ''
    zc, h, w, x = LN['eye']
    for sx in (-1, 1):
        hug(M.decal(b, 'eye', sx * x * s, cz + zc * s, w * s, h * s, CA[('eyeR' if sx > 0 else 'eyeL') + suf], lift=0.0065, n=(6, 6)), s, cz, 0.0065)
    zc, h, w, x = LN['blush']
    for sx in (-1, 1):
        hug(M.decal(b, 'blush', sx * x * s, cz + zc * s, w * s, h * s, CA['blush' + suf], lift=0.007, n=(4, 3)), s, cz, 0.007)
    zc, h, w, x = LN['mouth']
    hug(M.decal(b, 'mouth', 0.0, cz + zc * s, w * s, h * s, CA['mouth' + suf], lift=0.0055, n=(6, 4)), s, cz, 0.0055)
    # 舌頭（招牌）：從嘴的下半部伸出來，貼著燈籠的下半部往下垂、過了下蓋再往前翹一點；扁的，一整塊（sdf 長出來）
    # 第二版：粗一點、垂到胸口、尖端圓（主 session 審核：設定圖的舌頭又粗又長）
    my = M.head_y(0.0, cz + (zc - 0.02) * s)
    capy = -(LN['R'] * s * 0.7)  # 下蓋前緣的 y（舌頭要在它前面）
    tip_z = NECK_TOP - 0.12
    T = sdfbody.Body()
    path = [Vector((0, my + 0.03, cz + (zc - 0.01) * s)), Vector((0, my - 0.03, cz + (zc - 0.045) * s)),
            Vector((0, min(my - 0.035, capy - 0.04), cz - 0.2 * s)), Vector((0, capy - 0.045, NECK_TOP - 0.02)), Vector((0, capy - 0.055, tip_z))]
    for k, (p, q) in enumerate(zip(path, path[1:])):
        for j in range(4):
            c = p + (q - p) * (j / 4)
            T.ellipsoid(tuple(c), (0.07 * (1 - 0.08 * k), 0.026, 0.04), 'tongue', 'tongue', 0.025)
    T.ellipsoid(tuple(path[-1]), (0.062, 0.028, 0.05), 'tongue', 'tongue', 0.025)
    lo = Vector((-0.11, capy - 0.15, tip_z - 0.08))
    hi = Vector((0.11, my + 0.08, cz + 0.0))
    tg = clay.build(T, 'tongue', tuple(lo), tuple(hi), 0.007, ['tongue'], 240, iters=1, color_of=lambda c: TONGUE, uv_white=b.atlas_white, smooth_iters=0)
    b.parts.append(tg)
    return my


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


def ring_on_body(bvh, z, lift, n=24, sq=1.0):
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        d = Vector((math.cos(a), math.sin(a) * sq, 0))
        p, _ = surf(bvh, Vector((0, 0, z)) + d * 0.6, -d, lift)
        pts.append(p)
    return pts


def patch(b, bvh, name, center_dir, z, size, rot, bone, rect=None, aspect=1.0, N=3, lift=0.003):
    """補丁：從身體外面往中心射，貼在表面上的一片（有厚度、背面沉進身體 4 公釐：稽核的懸空零件量得到）"""
    d = Vector(center_dir).normalized()
    c, nrm = surf(bvh, Vector((0, 0, z)) + d * 0.6, -d, 0.0)
    t1 = nrm.cross(Vector((0, 0, 1))).normalized()
    t2 = nrm.cross(t1).normalized()
    ca, sa = math.cos(rot), math.sin(rot)
    t1, t2 = t1 * ca + t2 * sa, t2 * ca - t1 * sa
    bm = bmesh.new()
    grids = []
    order = []  # 頂點建立的順序 = 網格裡的編號
    for off in (lift, -0.004):
        g = []
        for j in range(N + 1):
            row = []
            for i in range(N + 1):
                q = c + t1 * size * (i / N - 0.5) + t2 * size * aspect * (j / N - 0.5)
                p, nn = surf(bvh, q + nrm * 0.1, -nrm, off)
                row.append(bm.verts.new(p))
                order.append((i / N, j / N))
            g.append(row)
        grids.append(g)
    F, Bk = grids
    for j in range(N):
        for i in range(N):
            bm.faces.new((F[j][i], F[j][i + 1], F[j + 1][i + 1], F[j + 1][i]))
            bm.faces.new((Bk[j][i], Bk[j + 1][i], Bk[j + 1][i + 1], Bk[j][i + 1]))
    edge = [(0, i) for i in range(N + 1)] + [(j, N) for j in range(1, N + 1)] + [(N, i) for i in range(N - 1, -1, -1)] + [(j, 0) for j in range(N - 1, 0, -1)]
    for k in range(len(edge)):
        (j0, i0), (j1, i1) = edge[k], edge[(k + 1) % len(edge)]
        bm.faces.new((F[j0][i0], Bk[j0][i0], Bk[j1][i1], F[j1][i1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = b._finish(bm, name, WHITE, bone)
    lay = ob.data.uv_layers['UVMap']
    for li, loop in enumerate(ob.data.loops):
        s_, t_ = order[loop.vertex_index]
        lay.data[li].uv = rect_uv(rect or CA['patch'], s_, t_)
    return ob


def medal(b, bvh, name, origin, d, radius, rect, bone, rings=2, seg=16):
    """圓牌（家紋）：從 origin 往 d 射到表面的位置，一片貼著曲面的圓（前面浮 6 公釐、背面沉 4 公釐），整片貼 rect 那一格"""
    c, nrm = surf(bvh, Vector(origin), Vector(d), 0.0)
    t1 = nrm.cross(Vector((0, 0, 1))).normalized()
    t2 = nrm.cross(t1).normalized()
    bm = bmesh.new()
    lay_pos = []
    layers = []
    for off in (0.006, -0.004):
        ring_vs = []
        ctr, _ = surf(bvh, c + nrm * 0.1, -nrm, off)
        cv = bm.verts.new(ctr)
        lay_pos.append((0.0, 0.0))
        for r in range(1, rings + 1):
            row = []
            for k in range(seg):
                a = 2 * math.pi * k / seg
                ox, oy = math.cos(a) * radius * r / rings, math.sin(a) * radius * r / rings
                p, _ = surf(bvh, c + t1 * ox + t2 * oy + nrm * 0.1, -nrm, off)
                v = bm.verts.new(p)
                lay_pos.append((ox / radius, oy / radius))
                row.append(v)
            ring_vs.append(row)
        layers.append((cv, ring_vs))
    for li_, (cv, ring_vs) in enumerate(layers):
        flip = li_ == 1
        for k in range(seg):
            f = (cv, ring_vs[0][k], ring_vs[0][(k + 1) % seg])
            bm.faces.new(f[::-1] if flip else f)
            for r in range(rings - 1):
                q = (ring_vs[r][k], ring_vs[r + 1][k], ring_vs[r + 1][(k + 1) % seg], ring_vs[r][(k + 1) % seg])
                bm.faces.new(q[::-1] if flip else q)
    F, Bk = layers[0][1][-1], layers[1][1][-1]
    for k in range(seg):
        bm.faces.new((F[k], Bk[k], Bk[(k + 1) % seg], F[(k + 1) % seg]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = b._finish(bm, name, WHITE, bone)
    lay = ob.data.uv_layers['UVMap']
    for li, loop in enumerate(ob.data.loops):
        u, v = lay_pos[loop.vertex_index]
        lay.data[li].uv = rect_uv(rect, 0.5 - 0.5 * u, 0.5 - 0.5 * v)
    return ob


def build(M, form=0):
    lib.reset()
    M.CUR_FORM = form
    M.paint_atlas.paint(M.OUT.rsplit('/', 1)[0] + '/textures')
    b = Builder(atlas_white=rect_uv(CA['white'], 0.5, 0.5))
    saved_head = (M.HC_Z, M.HR, M.HS)
    s = 1.25 if form == 0 else 1.32  # 第二版：燈籠頭大一號（設定圖約 1.5 頭身）；化身再大 6%（1.4 時近看頭蓋住身體，主 session 審核）
    lit = form >= 2
    cz = NECK_TOP + (LN['ZT'] + 0.045) * s
    # ── 一整塊的身體 ──
    body = clay.build(body_sdf(), 'body', (-0.45, -0.3, -0.02), (0.45, 0.3, 0.7), 0.008, BONES, 2650, iters=60,
                      cuts=cuts(), color_of=color_of, uv_white=b.atlas_white)
    b.parts.append(body)
    bvh = body_bvh(body)
    # ── 燈籠頭與臉 ──
    top, capb, rt = lantern_head(M, b, s, cz, lit)
    face(M, b, s, cz, lit)
    # ── 和服的細節：交領、補丁、麻繩腰帶＋背後蝴蝶結 ──
    torso = body_bvh(body, {'body', 'legL', 'legR'})
    down = Vector((0, 0, -1))
    for sx in (-1, 1):
        # 交領：從後頸沿肩膀上緣繞到胸前、交叉到另一邊（x > 0 那條在上面）；肩膀上從上往下射、胸前從前往後射
        ctrl = [(sx * 0.03, 0.085, None), (sx * 0.085, 0.045, None), (sx * 0.095, -0.03, None), (sx * 0.07, -0.085, None)]
        pts = [surf(bvh, Vector((x, y, 0.75)), down, 0.009)[0] for x, y, _ in ctrl]  # 從上往下射（燈籠頭不在這個 BVH 裡）
        for k in range(1, 6):
            t = k / 5
            x = sx * (0.06 - 0.075 * t)  # 停在交叉點稍過一點：兩條合起來是 V（第一版延伸太多，看起來是 X）
            z = NECK_Z - 0.03 - 0.12 * t
            pts.append(surf(torso, Vector((x, -0.5, z)), Vector((0, 1, 0)), 0.009 + (0.005 if sx > 0 else 0.0))[0])
        tube(b, 'collar', pts, 0.016, COLLAR, 'body', seg=5)
    patch(b, torso, 'patch', (-0.6, -1, 0), 0.28 + DZ, 0.09, 0.2, 'body')
    patch(b, torso, 'patch', (0.7, 1, 0), 0.32 + DZ, 0.1, -0.15, 'body')
    belt = ring_on_body(torso, 0.225 + DZ, 0.012, n=20)
    tube(b, 'belt', belt, 0.021, ROPE, 'body', seg=6, uv=CA['rope'], closed=True)
    back = max(belt, key=lambda p: p.y)
    for sx in (-1, 1):
        loop = [back + Vector((sx * (0.09 * math.sin(math.pi * k / 8) ** 0.8) * (1 if k else 0), 0.035 * math.sin(math.pi * k / 8), 0.06 * math.sin(2 * math.pi * k / 8) * 0.6)) for k in range(9)]
        tube(b, 'bow', loop, 0.019, ROPE, 'body', seg=6, uv=CA['rope'])
        tail = [back + Vector((sx * 0.015, 0.02, -0.01)), back + Vector((sx * 0.05, 0.04, -0.07)), back + Vector((sx * 0.07, 0.035, -0.13))]
        tube(b, 'bowtail', tail, 0.017, ROPE, 'body', seg=6, uv=CA['rope'], rs=[1.0, 1.0, 0.8])
    b.sphere('bowknot', 0.03, tuple(back + Vector((0, 0.02, 0))), ROPE, 'body', seg=8, rings=6)
    # ── 草鞋（草履）＋紅色的帶子 ──
    foot_bvh = {k: body_bvh(body, {k}) for k in ('footL', 'footR')}
    for sx, bone in ((-1, 'footL'), (1, 'footR')):
        c = Vector((sx * 0.115, -0.035, 0.0))
        b.uv(('fn', lambda co: rect_uv(CA['rope'], co.x / 0.15 + 0.5, co.y / 0.24 + 0.5)))
        b.lathe('zori', [(0.001, 0.0), (0.072, 0.0), (0.076, 0.009), (0.07, 0.018), (0.001, 0.018)], tuple(c), ROPE, bone, seg=10, scale=(1.0, 1.42, 1.0))
        # 帶子（鼻緒）：從腳掌兩側沿著腳背繞到腳尖的 V；每一點吸到腳的表面上（第一版只有幾個點、從太高射，看起來是兩根直桿）
        fb = foot_bvh[bone]
        strap = []
        for k in range(9):
            a = math.pi * k / 8
            q = c + Vector((math.cos(a) * 0.075 * (-sx), -0.02 - math.sin(a) * 0.09, 0.03 + DZ + 0.035 * math.sin(a)))
            h = fb.find_nearest(q)
            strap.append(h[0] + h[1] * 0.008)
        strap = [c + Vector((sx * 0.066, -0.02, 0.014))] + strap + [c + Vector((-sx * 0.066, -0.02, 0.014))]
        tube(b, 'strap', strap, 0.011, STRAP, bone, seg=5)
    # ── 右手的小燈籠（有笑臉、會發光）──
    hc = hand_c(1)
    # 第二版：大一點（笑臉在遊戲距離要看得出來）；提把是一道拱，上端穿過手掌＝握住
    lr, lh = 0.088, 0.1
    lc = Vector((hc.x + 0.07, hc.y - 0.03, hc.z - 0.05 - lh))
    top_l = lc + Vector((0, 0, lh + 0.01))
    grip = [top_l + Vector((-0.035, 0, 0)), hc + Vector((-0.012, -0.005, -0.015)), hc + Vector((0.025, -0.01, 0.0)), top_l + Vector((0.035, 0, 0))]
    tube(b, 'lampstring', grip, 0.011, LACQUER, 'lantern', seg=5)
    b.uv(('cyl', lambda s_, t_: rect_uv(CA['paper'], s_, t_))).sphere('lamp', lr, tuple(lc), WHITE, 'lantern', scale=(1, 1, lh / lr), seg=16, rings=10)  # u = 0.75 = 正面（-Y）
    b.cone('lampcap', 0.055, 0.048, 0.03, tuple(lc + Vector((0, 0, lh - 0.005))), LACQUER, 'lantern', seg=12)
    b.cone('lampcapb', 0.048, 0.055, 0.03, tuple(lc + Vector((0, 0, -lh + 0.005))), LACQUER, 'lantern', seg=12)
    g = Builder()
    if form >= 1:
        # 化身一：背後的金色家紋牌、下蓋兩側的金流蘇
        headp = next(p for p in b.parts if p.name.split('.')[0] == 'head')
        medal(b, body_bvh(headp), 'crest', (0, 1.0, cz + 0.01 * s), (0, -1, 0), 0.095 * s, CA['crest'], 'head')
        for sx in (-1, 1):
            r0 = rt * 0.98
            top_ = Vector((sx * r0, 0.0, capb + 0.02))
            # 流蘇（第二版放大：第一版太小，像肩上兩顆金點）：繩頭的結＋往下散開的一束
            tube(b, 'tassel', [top_, top_ + Vector((sx * 0.01, 0, -0.07)), top_ + Vector((sx * 0.012, 0, -0.17)), top_ + Vector((sx * 0.013, 0, -0.26))], 0.016, GOLD, 'head', seg=6, rs=[0.7, 0.9, 1.5, 2.0])
            b.sphere('tasselball', 0.034, tuple(top_ + Vector((sx * 0.008, 0, -0.06))), GOLD, 'head', seg=7, rings=5)
    if form >= 2:
        # 化身二：身邊兩盞漂浮的小燈籠（發光；腰的高度，不擋臉）
        for sx in (-1, 1):
            c = Vector((sx * 0.62, 0.14, 0.42))
            g.sphere('floatlamp', 0.07, tuple(c), LAMP, 'body', scale=(1, 1, 1.2), seg=10, rings=6)
            b.cone('floatcap', 0.04, 0.035, 0.022, tuple(c + Vector((0, 0, 0.088))), LACQUER, 'body', seg=10)
            b.cone('floatcapb', 0.035, 0.04, 0.022, tuple(c + Vector((0, 0, -0.088))), LACQUER, 'body', seg=10)
    tri = {}
    for o in b.parts + g.parts:
        k = o.name.split('.')[0]
        tri[k] = tri.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print('   各零件三角形：', sorted(tri.items(), key=lambda kv: -kv[1]))
    M.audit.run(b.parts + g.parts, SPEC, '提燈小僧' + ('' if not form else f'（化身{form}）'))
    M.bake.shade_face(b.parts, {'head', 'eye', 'blush', 'mouth'}, cz, LN['R'] * s)
    mesh = b.join('Monk')
    glow = g.join('GlowLantern') if g.parts else None
    M.bake.bake_ao(mesh)
    M.use_head(*saved_head)

    tz = cz + (LN['mouth'][0] - 0.03) * s
    arm = lib.make_armature('MonkRig', {
        'root': ((0, 0, 0), (0, 0, 0.12), None),
        'body': ((0, 0, 0.13 + DZ), (0, 0, 0.4 + DZ), 'root'),
        'head': ((0, 0, 0.43 + DZ), (0, 0, cz + 0.2), 'body'),
        'tongue': ((0, -LN['R'] * s, tz), (0, -LN['R'] * s - 0.05, tz - 0.3 * s), 'head'),
        'armL': (tuple(shoulder(-1)), tuple(shoulder(-1) + Vector((0, 0, 0.15))), 'body'),
        'armR': (tuple(shoulder(1)), tuple(shoulder(1) + Vector((0, 0, 0.15))), 'body'),
        'handL': (tuple(wrist(-1)), tuple(wrist(-1) + Vector((0, 0, 0.12))), 'armL'),
        'handR': (tuple(wrist(1)), tuple(wrist(1) + Vector((0, 0, 0.12))), 'armR'),
        'legL': ((-0.11, 0, 0.17 + DZ), (-0.11, 0, 0.29 + DZ), 'root'),
        'legR': ((0.11, 0, 0.17 + DZ), (0.11, 0, 0.29 + DZ), 'root'),
        'footL': ((-0.115, 0, 0.085 + DZ), (-0.115, 0, 0.19 + DZ), 'legL'),
        'footR': ((0.115, 0, 0.085 + DZ), (0.115, 0, 0.19 + DZ), 'legR'),
        'lantern': (tuple(hc + Vector((0, 0, 0.02))), tuple(hc + Vector((0, 0, 0.17))), 'handR'),
    })
    lib.bind(mesh, arm)
    if glow:
        lib.bind(glow, arm)
    # 走路（16 幀）：腿前後擺 0.4（太大胯下會擠成一團：關節稽核的面積比量到）、腳掌跟著翹、手擺、身體上下彈＋晃、頭反向穩住、小燈籠與舌頭晃
    sw = 0.4
    lib.make_action(arm, 'walk', 16, {
        'legL': {1: {'rot': (sw, 0, 0)}, 5: {'rot': (0, 0, 0)}, 9: {'rot': (-sw, 0, 0)}, 13: {'rot': (0, 0, 0)}, 17: {'rot': (sw, 0, 0)}},
        'legR': {1: {'rot': (-sw, 0, 0)}, 5: {'rot': (0, 0, 0)}, 9: {'rot': (sw, 0, 0)}, 13: {'rot': (0, 0, 0)}, 17: {'rot': (-sw, 0, 0)}},
        'footL': {1: {'rot': (-0.2, 0, 0)}, 9: {'rot': (0.15, 0, 0)}, 17: {'rot': (-0.2, 0, 0)}},
        'footR': {1: {'rot': (0.15, 0, 0)}, 9: {'rot': (-0.2, 0, 0)}, 17: {'rot': (0.15, 0, 0)}},
        'armL': {1: {'rot': (-0.45, 0, 0)}, 9: {'rot': (0.45, 0, 0)}, 17: {'rot': (-0.45, 0, 0)}},
        'armR': {1: {'rot': (0.12, 0, 0)}, 9: {'rot': (-0.12, 0, 0)}, 17: {'rot': (0.12, 0, 0)}},
        'handL': {1: {'rot': (-0.15, 0, 0)}, 9: {'rot': (0.15, 0, 0)}, 17: {'rot': (-0.15, 0, 0)}},
        'body': {1: {'loc': (0, 0, 0), 'rot': (0.06, 0, 0.06)}, 5: {'loc': (0, 0.035, 0), 'rot': (0.06, 0, 0)}, 9: {'loc': (0, 0, 0), 'rot': (0.06, 0, -0.06)}, 13: {'loc': (0, 0.035, 0), 'rot': (0.06, 0, 0)}, 17: {'loc': (0, 0, 0), 'rot': (0.06, 0, 0.06)}},
        'head': {1: {'rot': (-0.04, 0, -0.05)}, 9: {'rot': (-0.04, 0, 0.05)}, 17: {'rot': (-0.04, 0, -0.05)}},
        'lantern': {1: {'rot': (0.25, 0, 0.15)}, 9: {'rot': (-0.25, 0, -0.15)}, 17: {'rot': (0.25, 0, 0.15)}},
        'tongue': {1: {'rot': (0.12, 0, 0.1)}, 5: {'rot': (-0.05, 0, 0)}, 9: {'rot': (0.12, 0, -0.1)}, 13: {'rot': (-0.05, 0, 0)}, 17: {'rot': (0.12, 0, 0.1)}},
    })
    # 待機（48 幀）：呼吸、燈籠頭輕輕歪、手、小燈籠與舌頭慢慢晃
    lib.make_action(arm, 'idle', 48, {
        'body': {1: {'loc': (0, 0, 0)}, 25: {'loc': (0, 0.012, 0)}, 49: {'loc': (0, 0, 0)}},
        'head': {1: {'rot': (0, 0, 0.04)}, 25: {'rot': (0.03, 0, -0.04)}, 49: {'rot': (0, 0, 0.04)}},
        'armL': {1: {'rot': (0, 0, 0)}, 25: {'rot': (0.06, 0, 0)}, 49: {'rot': (0, 0, 0)}},
        'lantern': {1: {'rot': (0.08, 0, 0.1)}, 25: {'rot': (-0.08, 0, -0.1)}, 49: {'rot': (0.08, 0, 0.1)}},
        'tongue': {1: {'rot': (0.0, 0, 0.06)}, 25: {'rot': (0.08, 0, -0.06)}, 49: {'rot': (0.0, 0, 0.06)}},
    })
    M.joints.run(mesh, arm, JOINTS, '提燈小僧' + ('' if not form else f'（化身{form}）'))
    objs = [mesh] + ([glow] if glow else [])
    lib.export_glb(M.OUT + '/chochin-kozo' + ('' if not form else f'-f{form}') + '.glb', objs + [arm], animations=True)
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)
