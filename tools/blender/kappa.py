"""河童第二版（docs/39 第 3 節，D107，2026-12-05）：頭、身體、手腳是同一塊黏土（sdfbody 的平滑聯集），脖子自然長出來。

造型（使用者設定圖的文字版）：
- 淺綠（帶一點黃）的皮膚、白綠色的肚子。
- 頭頂的皿：灰色邊、裡面是水（淺藍＋水光）加兩三片葉子；皿的四周是深綠色、一撮一撮的蓬鬆瀏海，後腦整片深綠。
- 臉：大黑眼＋白高光、腮紅、黃色鴨嘴（上下兩片）。
- 背上咖啡色龜殼：六角甲片凸起、邊緣一圈。
- 左手拿一根小黃瓜；腳是有蹼的三趾圓腳。
- 化身（docs/39 第 4 節）：一階 皿裡的水發光、龜殼金邊；二階 再加蓮花冠＋身邊水環。

做法（和提燈小僧第二版同一套，見 chochin.py）：
- 身體一整塊（頭也在裡面：河童的頭是皮膚，頭和身體分開就是「球插在身體上」）；權重沿表面擴散；關節稽核 docs/29 4e。
- 五官稽核（docs/29 C、D）要一個「頭」：從一整塊身體切出「在頭的橢球附近、下巴以上」的那些面，做成只給稽核與貼片用的「head」，
  稽核完就刪掉（不匯出）——量的就是實際的頭表面。眼睛、腮紅是貼片，貼到實際的頭表面上（從頭的中心往外射）。
- 龜殼、瀏海、皿、鴨嘴、小黃瓜是配件（整塊綁一根骨頭）。
"""
import math
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import lib
import sdfbody
import clay
from lib import Builder
from atlas import CHOCHIN as CA, rect_uv
from chochin import tube, surf, body_bvh, patch

SKIN = '#b4bf86'      # 柔和偏黃的淡綠（像抹茶牛奶；#93c46e 在遊戲的卡通著色下是螢光綠，主 session 審核）
HAIR = '#1f5a3c'      # 深綠
HAIR_TEX = '#236543'  # 乘上髮束貼圖（平均約 0.88）之後約等於 HAIR
SHELL = '#7a5230'
SHELL_L = '#a07444'
RIM = '#5e3e22'
BEAK = '#ffc23d'
BEAK_D = '#f0a020'
DISH = '#a4aab0'      # 灰色的皿
WATER = '#8fdcf0'
LEAF = '#4f9a3c'
CUC = '#3f8f32'
CUC_TIP = '#c8d86a'
GOLD = '#e8bd4a'
LOTUS = '#ff9ec4'
WHITE = '#ffffff'
INK = '#2a1830'

HC = Vector((0, 0, 0.9))        # 頭的中心
HR = (0.36, 0.34, 0.33)         # 頭的半軸（x, y, z）
DZ = 0.015
BONES = ['body', 'head', 'armL', 'armR', 'handL', 'handR', 'legL', 'legR', 'footL', 'footR']
JOINTS = [('左肩', 'body', 'armL'), ('右肩', 'body', 'armR'), ('左手腕', 'armL', 'handL'), ('右手腕', 'armR', 'handR'),
          ('左胯', 'body', 'legL'), ('右胯', 'body', 'legR'), ('左腳踝', 'legL', 'footL'), ('右腳踝', 'legR', 'footR'), ('脖子', 'body', 'head')]
SPEC = {'head': ['head'], 'hair': ['hair', 'dish', 'tuft'], 'eyes': ['eye'], 'mouth': ['beak'], 'loose_ok': ['ring'], 'max_tris': 8000, 'audit_only': ['head']}
# 臉的貼片（中心 x、中心 z、寬、高）：大眼（貼片寬 0.17、畫的眼睛佔 84%）、眼距約 0.8 個貼片寬
EYE = (0.155, 0.93, 0.17, 0.2125)
BLUSH = (0.25, 0.775, 0.12, 0.08)  # 上緣在眼睛貼片下緣以下（重疊時眼睛貼片的底色蓋掉腮紅一角）


def shoulder(sx):
    return Vector((sx * 0.22, 0.0, 0.46 + DZ))


def hand_c(sx):
    return Vector((sx * 0.37, -0.07, 0.33 + DZ))


def wrist(sx):
    s, h = shoulder(sx), hand_c(sx)
    return s + (h - s) * 0.8


def body_sdf():
    B = sdfbody.Body()
    B.ellipsoid(tuple(HC), HR, 'head', 'head', 0.0)
    # 第二版（主 session 審核：設定圖是圓滾的梨形身體、圓肚子明顯前凸）：上身＋下半身更寬的一顆＋往前凸的肚子
    B.ellipsoid((0, 0.0, 0.37 + DZ), (0.25, 0.22, 0.21), 'body', 'torso', 0.13)  # 頭和身體之間是脖子的圓角（k 大 = 脖子粗而順）
    B.ellipsoid((0, 0.0, 0.3 + DZ), (0.29, 0.25, 0.14), 'body', 'pear', 0.12)  # 下緣在胯上面：太低時腿往後擺，大腿內側後方折進胯下（穿入 2.4 公分）
    B.ellipsoid((0, -0.06, 0.32 + DZ), (0.235, 0.21, 0.17), 'body', 'belly', 0.05)  # 肚子的下緣在胯上面（太低時大腿往前擺會穿進肚子）
    B.ellipsoid((0, 0.01, 0.175 + DZ), (0.09, 0.12, 0.05), 'body', 'crotch', 0.06)  # 把兩腿之間的胯下填圓（鞍點減面後太尖：關節稽核的折線在 (0, 0, 0.12)）
    for sx, s in ((-1, 'L'), (1, 'R')):
        # 手臂短而粗（上臂粗、末端圓手＋小拇指凸起）
        B.capsule(tuple(shoulder(sx)), tuple(wrist(sx)), 0.085, 0.074, 'arm' + s, 'arm', 0.12)
        B.ellipsoid(tuple(hand_c(sx)), (0.07, 0.066, 0.072), 'hand' + s, 'hand', 0.05)
        B.ellipsoid(tuple(hand_c(sx) + Vector((-sx * 0.026, -0.056, 0.032))), (0.03, 0.034, 0.034), 'hand' + s, 'thumb', 0.012)
        B.capsule((sx * 0.15, 0, 0.19 + DZ), (sx * 0.15, -0.005, 0.085 + DZ), 0.082, 0.078, 'leg' + s, 'leg', 0.12)  # 短胖的腿；兩腿內側相距 > 圓角（太近會被圓角連在一起，反向擺時互相穿過）  # 兩腿內側相距 > 圓角（太近會被圓角連在一起，反向擺時互相穿過）
        # 有蹼的三趾圓腳：腳掌＋三根圓圓的腳趾（腳趾之間用小圓角連起來＝蹼）
        fc = Vector((sx * 0.15, -0.04, 0.045 + DZ))
        B.ellipsoid(tuple(fc), (0.08, 0.095, 0.048), 'foot' + s, 'foot', 0.1)
        for k in (-1, 0, 1):
            B.ellipsoid(tuple(fc + Vector((k * 0.045, -0.085 + abs(k) * 0.012, -0.012))), (0.026, 0.034, 0.024), 'foot' + s, 'toe', 0.05)
    return B


def head_proxy(body):
    """給稽核與貼片用的「頭」：一整塊身體裡、在頭的橢球附近（±1.5 公分）而且在下巴以上的面，複製成一個物件"""
    me = body.data
    keep = []
    for p in me.polygons:
        c = p.center
        q = Vector(((c.x - HC.x) / HR[0], (c.y - HC.y) / HR[1], (c.z - HC.z) / HR[2]))
        if abs(q.length - 1) * min(HR) < 0.015 and c.z > HC.z - HR[2] * 0.8:
            keep.append(p.index)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    ks = set(keep)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in ks], context='FACES')
    m2 = bpy.data.meshes.new('head')
    bm.to_mesh(m2)
    bm.free()
    ob = bpy.data.objects.new('head', m2)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def hug_head(ob, bvh, lift, back=-0.006):
    """貼片頂點挪到實際的頭表面上（從頭的中心往外射；前面一層浮 lift、後面一層沉 back；decal() 先建前一層）"""
    me = ob.data
    half = len(me.vertices) // 2
    for v in me.vertices:
        p = ob.matrix_world @ v.co
        d = (p - HC).normalized()
        h = bvh.ray_cast(HC + d * 0.8, -d)
        if h[0] is None:
            continue
        v.co = ob.matrix_world.inverted() @ (h[0] + h[1] * (lift if v.index < half else back))
    me.update()
    return ob


def build(M, form=0):
    lib.reset()
    M.CUR_FORM = form
    M.paint_atlas.paint(M.OUT.rsplit('/', 1)[0] + '/textures', 'kappa')
    b = Builder(atlas_white=rect_uv(CA['white'], 0.5, 0.5))
    saved_head = (M.HC_Z, M.HR, M.HS)
    r0 = HR[0]
    M.use_head(HC.z, r0, (1.0, HR[1] / r0, HR[2] / r0))
    # ── 一整塊的身體（頭、軀幹、手腳）──
    body = clay.build(body_sdf(), 'body', (-0.5, -0.4, -0.02), (0.5, 0.4, 1.26), 0.009, BONES, 3900, iters=60,
                      color_of=lambda c: SKIN, uv_white=b.atlas_white)
    b.parts.append(body)
    bvh = body_bvh(body)
    torso = body_bvh(body, {'body', 'legL', 'legR'})
    head = head_proxy(body)
    b.parts.append(head)
    hb = body_bvh(head)
    # ── 臉：大黑眼、腮紅（貼片）、黃色鴨嘴（上下兩片）──
    x, z, w, h = EYE
    for sx in (-1, 1):
        hug_head(M.decal(b, 'eye', sx * x, z, w, h, CA['eyeR' if sx > 0 else 'eyeL'], lift=0.004, n=(4, 4)), hb, 0.004)
    x, z, w, h = BLUSH
    for sx in (-1, 1):
        hug_head(M.decal(b, 'blush', sx * x, z, w, h, CA['blush'], lift=0.003, n=(3, 3)), hb, 0.003)
    # 鴨嘴：上片大、下片小一點微微張開；一半埋在臉裡（凸出 ≤ 6 公分，稽核 D），上緣在眼睛下面（稽核 C）
    bz = 0.77
    by = M.head_y(0.0, bz)
    b.sphere('beak', 0.1, (0, by + 0.02, bz + 0.01), (BEAK, BEAK_D), 'head', scale=(1.2, 0.75, 0.34), seg=12, rings=7)
    b.sphere('beak', 0.085, (0, by + 0.025, bz - 0.035), (BEAK, BEAK_D), 'head', scale=(1.05, 0.68, 0.26), rot=(0.18, 0, 0), seg=10, rings=6)
    # ── 頭髮（第二版，主 session 審核：不是一顆深綠圓頂）：薄薄一層髮殼＋一撮一撮沿頭形垂下、尖端分明的髮束 ──
    # 輪廓只比頭大一點（髮殼 grow 1.03）；蓬鬆靠「撮的形狀與尖端」，不加厚（稽核 B 的上限照舊）。
    # 前面：瀏海垂到眼睛上緣、尖端分明，正中留一道分線（瀏海蓋到正中時，稽核 C 量的「髮際線」會掉到眼睛高度）；兩側與後面：長髮束一路垂到後頸
    b.uv(('cyl', lambda s_, t_: rect_uv(CA['hair'], s_, t_)))
    M.hair_shell(b, 'hair', hairline, HAIR_TEX, seg=(30, 16), grow=1.03)
    top = HC.z + HR[2]
    dz = top - 0.02  # 皿的底（第一版 -0.035：皿的邊幾乎被頭髮埋住；-0.008 時皿的外緣離下面的頭皮 8 公分，稽核 B 量到）
    rz = HR[2]
    strands = [(a, 1.065 + 0.012 * (abs(a) < 25), 0.034) for a in (-18, 18)] + [(a, 1.05, 0.04) for a in (-38, 38)] + [(a, 0.99, 0.038) for a in (-58, 58)] + [(a, 0.9, 0.042) for a in (-78, 78)]
    strands += [(a, 0.78 - 0.05 * (abs(a) > 140), 0.044 - 0.004 * (k % 2)) for k, a in enumerate((-98, 98, -118, 118, -138, 138, -158, 158, 180))]
    strands += [(a, 0.86, 0.036) for a in (-108, 108, -148, 148)]
    for a_deg, tip_z, r in strands:
        th = math.radians(a_deg)
        e0 = math.asin(min(0.99, (dz - 0.01 - HC.z) / rz))
        e1 = math.asin(max(-0.99, min(0.99, (tip_z - HC.z) / rz)))
        pts = []
        for k in range(4):
            e = e0 + (e1 - e0) * k / 3
            p = HC + Vector((math.sin(th) * math.cos(e) * HR[0], -math.cos(th) * math.cos(e) * HR[1], math.sin(e) * rz))
            pts.append(hug_out(p, hb, 0.016 - 0.008 * k / 3))
        tube(b, 'tuft', pts, r, HAIR, 'head', seg=5, rs=[0.85, 1.0, 0.7, 0.12])
    # ── 皿（灰色的邊）＋水＋葉子 ──
    b.lathe('dish', [(0.0, -0.02), (0.16, -0.02), (0.19, 0.0), (0.195, 0.03), (0.172, 0.038), (0.15, 0.015), (0.0, 0.008)], (0, 0, dz), DISH, 'head', seg=16)
    g = Builder()
    wtarget = g if form else b
    wtarget.sphere('water', 0.15, (0, 0, dz + 0.02), WATER, 'head', scale=(1, 1, 0.12), seg=18, rings=6)
    b.sphere('sheen', 0.035, (-0.05, -0.06, dz + 0.035), WHITE, 'head', scale=(1.6, 0.5, 0.12), rot=(0, 0, 0.5), seg=8, rings=4)
    for k, (lx, ly, ra) in enumerate(((0.06, 0.02, 0.4), (-0.03, 0.07, 2.2), (0.02, -0.08, -1.0))):
        b.sphere('leaf', 0.04 if k else 0.05, (lx, ly, dz + 0.035), LEAF, 'head', scale=(1.0, 0.55, 0.12), rot=(0, 0, ra), seg=6, rings=4)
    if form:
        b.torus('dishrim', 0.192, 0.011, (0, 0, dz + 0.034), GOLD, 'head', seg=22, tube=4)
    if form >= 2:
        for k in range(8):
            a = k / 8 * math.pi * 2
            b.sphere('lotus', 0.065, (math.cos(a) * 0.2, math.sin(a) * 0.2, dz + 0.045), LOTUS, 'head', scale=(0.55, 0.3, 1.0), rot=(0.35 * math.sin(a), -0.35 * math.cos(a), a), seg=6, rings=4)
        g.torus('ring', 0.66, 0.03, (0, 0, 0.42), WATER, 'body', seg=24, tube=3)
    # ── 背上的龜殼：圓頂＋一圈殼緣＋凸起的六角甲片 ──
    sc, sr = Vector((0, 0.13, 0.37 + DZ)), (0.29, 0.17, 0.3)
    b.uv(('cyl', lambda s_, t_: rect_uv(CA['robe'], s_, t_))).sphere('shell', 1.0, tuple(sc), SHELL, 'body', scale=sr, seg=16, rings=10)
    b.torus('shellrim', sr[0] * 0.98, 0.042, (0, sc.y, sc.z), GOLD if form else RIM, 'body', rot=(math.pi / 2, 0, 0), scale=(1.0, sr[2] / sr[0], 1.0), seg=20, tube=5)  # 厚的殼緣

    def on_shell(px, pz):
        t = 1 - (px / sr[0]) ** 2 - ((pz - sc.z) / sr[2]) ** 2
        return Vector((px, sc.y + sr[1] * math.sqrt(max(0.0, t)), pz))
    for (px, pz) in ((0, sc.z + 0.13), (0, sc.z), (0, sc.z - 0.13), (-0.145, sc.z + 0.065), (0.145, sc.z + 0.065), (-0.145, sc.z - 0.075), (0.145, sc.z - 0.075)):
        p = on_shell(px, pz)
        nrm = Vector((px / sr[0] ** 2, (p.y - sc.y) / sr[1] ** 2, (pz - sc.z) / sr[2] ** 2)).normalized()
        rot = Vector((0, 0, 1)).rotation_difference(nrm).to_euler()
        b.sphere('scute', 0.064, tuple(p), SHELL_L, 'body', scale=(1.0, 1.0, 0.42), rot=tuple(rot), seg=6, rings=4)  # 圓圓凸起的甲片（第一版是六角錐）
    # ── 肚子（白綠，貼片）＋左手的小黃瓜 ──
    patch(b, torso, 'belly', (0, -1, 0), 0.33 + DZ, 0.27, 0.0, 'body', rect=CA['patch'], aspect=1.12, N=6, lift=0.008)  # 大貼片貼在彎曲的肚子上：格子要密、浮出要夠（第一版 5 格、2 公釐，和身體互相穿插成白色條紋）
    hc = hand_c(-1)
    C = sdfbody.Body()
    # 小黃瓜（第二版放大一倍：設定圖幾乎和前臂一樣長）
    a0, a1 = hc + Vector((0.045, -0.015, -0.15)), hc + Vector((-0.055, -0.045, 0.2))
    C.capsule(tuple(a0), tuple(a1), 0.046, 0.052, 'handL', 'cuc', 0.0)
    for k in range(8):
        t = (k + 0.5) / 8
        p = a0 + (a1 - a0) * t
        C.ellipsoid(tuple(p + Vector((0.0, -0.045, 0.0))), (0.011, 0.011, 0.011), 'handL', 'bump', 0.01)
    lo = Vector((min(a0.x, a1.x) - 0.06, min(a0.y, a1.y) - 0.07, min(a0.z, a1.z) - 0.05))
    hi = Vector((max(a0.x, a1.x) + 0.06, max(a0.y, a1.y) + 0.06, max(a0.z, a1.z) + 0.05))
    mx = max(abs(lo.x), abs(hi.x))
    cuc = clay.build(C, 'cucumber', (-mx, lo.y, lo.z), (mx, hi.y, hi.z), 0.006, ['handL'], 160, iters=1,
                     color_of=lambda c: CUC_TIP if (c - a1).length < 0.05 else CUC, uv_white=b.atlas_white, smooth_iters=0, symmetric=False)
    b.parts.append(cuc)

    tri = {}
    for o in b.parts + g.parts:
        k = o.name.split('.')[0]
        tri[k] = tri.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print('   各零件三角形：', sorted(tri.items(), key=lambda kv: -kv[1]))
    M.audit.run(b.parts + g.parts, SPEC, '河童' + ('' if not form else f'（化身{form}）'))
    # 「頭」只給稽核與貼片用：刪掉，不匯出
    b.parts.remove(head)
    bpy.data.objects.remove(head)
    for o in b.parts:
        if o.name.split('.')[0] in ('eye', 'blush'):
            mark_no_ao(o)
    mark_no_ao(body)  # 整塊皮膚不吃 AO（只標臉那一面時，脖子上看得到一條鋸齒狀的明暗交界：關節特寫圖抓到的）；AO 留給龜殼、頭髮、皿這些配件
    mesh = b.join('Kappa')
    glow = g.join('GlowWater') if g.parts else None
    M.bake.bake_ao(mesh)
    M.use_head(*saved_head)

    arm = lib.make_armature('KappaRig', {
        'root': ((0, 0, 0), (0, 0, 0.12), None),
        'body': ((0, 0, 0.14 + DZ), (0, 0, 0.5 + DZ), 'root'),
        'head': ((0, 0, 0.58 + DZ), (0, 0, 1.1), 'body'),
        'armL': (tuple(shoulder(-1)), tuple(shoulder(-1) + Vector((0, 0, 0.15))), 'body'),
        'armR': (tuple(shoulder(1)), tuple(shoulder(1) + Vector((0, 0, 0.15))), 'body'),
        'handL': (tuple(wrist(-1)), tuple(wrist(-1) + Vector((0, 0, 0.12))), 'armL'),
        'handR': (tuple(wrist(1)), tuple(wrist(1) + Vector((0, 0, 0.12))), 'armR'),
        'legL': ((-0.15, 0, 0.19 + DZ), (-0.15, 0, 0.31 + DZ), 'root'),
        'legR': ((0.15, 0, 0.19 + DZ), (0.15, 0, 0.31 + DZ), 'root'),
        'footL': ((-0.15, 0, 0.085 + DZ), (-0.15, 0, 0.19 + DZ), 'legL'),
        'footR': ((0.15, 0, 0.085 + DZ), (0.15, 0, 0.19 + DZ), 'legR'),
    })
    lib.bind(mesh, arm)
    if glow:
        lib.bind(glow, arm)
    sb = 0.15
    sw = 0.3  # 腿的擺幅（0.6 時胯下擠成一團：提燈小僧的關節稽核量到；河童腿短，0.35 時大腿後側往後擺會折進屁股 2.8 公分，稽核的穿入量到）
    lib.make_action(arm, 'walk', 16, {
        # 腿往前擺 sw、往後只擺 sb（搖擺走路；粗短的腿往後擺時大腿內側後方會折進胯下，關節稽核的穿入量到）
        # （+X 旋轉 = 腳往後：骨頭朝上、腿在關節下面）
        'legL': {1: {'rot': (sb, 0, 0)}, 5: {'rot': (0, 0, 0)}, 9: {'rot': (-sw, 0, 0)}, 13: {'rot': (0, 0, 0)}, 17: {'rot': (sb, 0, 0)}},
        'legR': {1: {'rot': (-sw, 0, 0)}, 5: {'rot': (0, 0, 0)}, 9: {'rot': (sb, 0, 0)}, 13: {'rot': (0, 0, 0)}, 17: {'rot': (-sw, 0, 0)}},
        'footL': {1: {'rot': (-0.2, 0, 0)}, 9: {'rot': (0.15, 0, 0)}, 17: {'rot': (-0.2, 0, 0)}},
        'footR': {1: {'rot': (0.15, 0, 0)}, 9: {'rot': (-0.2, 0, 0)}, 17: {'rot': (0.15, 0, 0)}},
        'armL': {1: {'rot': (-0.15, 0, 0)}, 9: {'rot': (0.15, 0, 0)}, 17: {'rot': (-0.15, 0, 0)}},
        'armR': {1: {'rot': (0.45, 0, 0)}, 9: {'rot': (-0.45, 0, 0)}, 17: {'rot': (0.45, 0, 0)}},
        'handR': {1: {'rot': (0.15, 0, 0)}, 9: {'rot': (-0.15, 0, 0)}, 17: {'rot': (0.15, 0, 0)}},
        # 左右搖擺放在根骨頭（整隻一起晃）：放在身體上時屁股會壓進大腿後側 2.8 公分（關節稽核的穿入量到）
        'root': {1: {'rot': (0, 0.07, 0)}, 9: {'rot': (0, -0.07, 0)}, 17: {'rot': (0, 0.07, 0)}},
        'body': {1: {'loc': (0, 0, 0), 'rot': (0.05, 0, 0)}, 5: {'loc': (0, 0.04, 0), 'rot': (0.05, 0, 0)}, 9: {'loc': (0, 0, 0), 'rot': (0.05, 0, 0)}, 13: {'loc': (0, 0.04, 0), 'rot': (0.05, 0, 0)}, 17: {'loc': (0, 0, 0), 'rot': (0.05, 0, 0)}},
        'head': {1: {'rot': (-0.03, 0, -0.06)}, 9: {'rot': (-0.03, 0, 0.06)}, 17: {'rot': (-0.03, 0, -0.06)}},
    })
    lib.make_action(arm, 'idle', 48, {
        'body': {1: {'loc': (0, 0, 0)}, 25: {'loc': (0, 0.014, 0)}, 49: {'loc': (0, 0, 0)}},
        'head': {1: {'rot': (0, 0, 0.04)}, 25: {'rot': (0.03, 0, -0.04)}, 49: {'rot': (0, 0, 0.04)}},
        'armL': {1: {'rot': (0, 0, 0)}, 25: {'rot': (-0.08, 0, 0)}, 49: {'rot': (0, 0, 0)}},
        'armR': {1: {'rot': (0, 0, 0)}, 25: {'rot': (0.05, 0, 0)}, 49: {'rot': (0, 0, 0)}},
    })
    M.joints.run(mesh, arm, JOINTS, '河童' + ('' if not form else f'（化身{form}）'))
    objs = [mesh] + ([glow] if glow else [])
    lib.export_glb(M.OUT + '/kappa' + ('' if not form else f'-f{form}') + '.glb', objs + [arm], animations=True)
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def hairline(x, y):
    """髮殼的下緣（第二版）：前面在額頭上緣、兩側到耳朵上方、後面到後頸；一撮一撮的尖端由髮束做，髮殼的邊在髮束根部附近"""
    f = 1 - min(1.0, max(0.0, (-y + 0.02) / 0.3))  # 0 = 正面、1 = 後面
    f = f * f * (3 - 2 * f)
    return 1.13 + (0.8 - 1.13) * f


def hug_out(p, bvh, off=0.012):
    """把頭頂附近的一點吸到頭的表面、再往外浮 off"""
    d = (p - HC).normalized()
    h = bvh.ray_cast(HC + d * 0.8, -d)
    return h[0] + d * off if h[0] is not None else p


def mark_no_ao(ob, sel=None):
    """角色色的 alpha 設 0.5：bake.bake_ao() 跳過這些角（之後還原成 1）"""
    me = ob.data
    col = me.color_attributes['Color']
    for p in me.polygons:
        if sel is not None and not sel(ob.matrix_world @ p.center):
            continue
        for li in p.loop_indices:
            c = col.data[li].color
            col.data[li].color = (c[0], c[1], c[2], 0.5)
