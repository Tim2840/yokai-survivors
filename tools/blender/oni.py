"""赤鬼第二版（docs/39 第 1 節，D107，2026-12-05）：頭、身體、手腳是同一塊黏土（同河童，kappa.py）。

造型（使用者設定圖的文字版）：
- 紅色（帶一點珊瑚色）的皮膚，圓肚子有肚臍。
- 深褐色、蓬鬆的捲毛爆炸頭（一團一團的捲，從各角度都是圓圓一顆），前額露出。
- 兩支短角：黃黑相間的橫條紋，從頭頂兩側往上斜長出來。
- 臉：粗的深紅褐色眉毛（兇但可愛）、大黑眼＋白高光、嘴角一顆白色小獠牙、尖耳朵。
- 手腕、腳踝各一個黑色鐵環，掛一小段鐵鍊。
- 虎皮腰布：黃底黑條紋、毛茸茸的邊；後面露出一條短短的紅色尾巴（尖端）。
- 金棒：黑色鐵製、上粗下細、有圓錐釘，握把纏布、尾端有環（右手握著、往上斜靠在肩外側）。
- 化身（docs/39 第 4 節）：一階 角變大、金色角紋＋金棒的金釘與金箍、金腕環（一眼看出升級）；二階 再加背後的雷鼓環＋鬼火光暈（腰上發光的繩）。
捲毛：頭髮殼只比頭大 3%（捲毛貼圖）＋一顆一顆的捲毛球貼著頭（稽核 B 的厚度上限照舊）。
"""
import math
import bpy
from mathutils import Vector
import lib
import sdfbody
import clay
from lib import Builder
from atlas import CHOCHIN as CA, rect_uv
from chochin import tube, body_bvh, patch
import kappa as K

SKIN = '#e0604c'      # 紅、帶一點珊瑚色（顏色用遊戲截圖判斷）
HAIR = '#3a2418'
HAIR_TEX = '#43281c'
CURL = '#3a2418'
BROW = '#5a1a12'
IRON = '#26242a'
IRON_L = '#4a4850'
CLOTH = '#e8dcc0'     # 握把纏的布
CLOTH_D = '#b8402c'
TIGER = '#f2c14e'
FUR = '#fff0c8'
GOLD = '#f2c14e'
DRUM = '#ff8a3a'
MARK = '#ffcf5a'
WHITE = '#ffffff'

HC = Vector((0, 0, 0.92))
HR = (0.37, 0.35, 0.33)
DZ = 0.015
BONES = K.BONES
JOINTS = K.JOINTS
SPEC = {'head': ['head'], 'hair': ['hair', 'curl'], 'eyes': ['eye'], 'mouth': ['mouth'], 'loose_ok': ['drum', 'drumring'], 'max_tris': 8000, 'audit_only': ['head']}
EYE = (0.16, 0.93, 0.17, 0.2125)
BLUSH = (0.26, 0.79, 0.12, 0.08)
MOUTH = (0.0, 0.775, 0.13, 0.087)


def shoulder(sx):
    return Vector((sx * 0.24, 0.0, 0.47 + DZ))


def hand_c(sx):
    return Vector((sx * 0.38, -0.07, 0.33 + DZ))


def wrist(sx):
    s, h = shoulder(sx), hand_c(sx)
    return s + (h - s) * 0.8


def body_sdf():
    B = sdfbody.Body()
    B.ellipsoid(tuple(HC), HR, 'head', 'head', 0.0)
    # 壯一點的梨形：上身＋下半身＋往前凸的圓肚子
    B.ellipsoid((0, 0.0, 0.38 + DZ), (0.27, 0.23, 0.21), 'body', 'torso', 0.18)  # 頭與身體之間（脖子）的圓角：0.13、0.15 時脖子折出 37°
    B.ellipsoid((0, 0.0, 0.3 + DZ), (0.29, 0.25, 0.14), 'body', 'pear', 0.12)
    B.ellipsoid((0, -0.06, 0.33 + DZ), (0.245, 0.21, 0.17), 'body', 'belly', 0.05)
    B.ellipsoid((0, 0.01, 0.175 + DZ), (0.09, 0.12, 0.05), 'body', 'crotch', 0.06)
    for sx, s in ((-1, 'L'), (1, 'R')):
        B.capsule(tuple(shoulder(sx)), tuple(wrist(sx)), 0.09, 0.078, 'arm' + s, 'arm', 0.12)
        B.ellipsoid(tuple(hand_c(sx)), (0.072, 0.068, 0.074), 'hand' + s, 'hand', 0.05)
        B.ellipsoid(tuple(hand_c(sx) + Vector((-sx * 0.026, -0.058, 0.032))), (0.03, 0.034, 0.034), 'hand' + s, 'thumb', 0.012)
        B.capsule((sx * 0.15, 0, 0.19 + DZ), (sx * 0.15, -0.005, 0.085 + DZ), 0.085, 0.08, 'leg' + s, 'leg', 0.12)
        fc = Vector((sx * 0.15, -0.04, 0.045 + DZ))
        B.ellipsoid(tuple(fc), (0.082, 0.1, 0.048), 'foot' + s, 'foot', 0.1)
        for k in (-1, 0, 1):
            B.ellipsoid(tuple(fc + Vector((k * 0.04, -0.09 + abs(k) * 0.012, -0.012))), (0.024, 0.03, 0.022), 'foot' + s, 'toe', 0.04)
    return B


def head_proxy(body):
    saved = (K.HC, K.HR)
    K.HC, K.HR = HC, HR
    try:
        return K.head_proxy(body)
    finally:
        K.HC, K.HR = saved


def hug(p, bvh, off):
    d = (p - HC).normalized()
    h = bvh.ray_cast(HC + d * 0.8, -d)
    return h[0] + d * off if h[0] is not None else p


def hug_decal(ob, bvh, lift, back=-0.006):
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


def ring_chain(b, center, axis, r, bone, links=2):
    """鐵環＋垂下的一小段鐵鍊（兩個小環，一橫一直）"""
    axis = axis.normalized()
    rot = Vector((0, 0, 1)).rotation_difference(axis).to_euler()
    b.torus('ironring', r, 0.017, tuple(center), IRON, bone, rot=tuple(rot), seg=10, tube=3)
    side = axis.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
    out = (side * -1 if center.x < 0 else side)
    p = center + out * (r + 0.004) + Vector((0, 0, -0.012))
    for k in range(links):
        rr = (math.pi / 2, 0, 0) if k % 2 == 0 else (0, math.pi / 2, 0)
        b.torus('chain', 0.018, 0.0065, tuple(p), IRON_L, bone, rot=rr, seg=6, tube=3)
        p = p + Vector((0, 0, -0.026))


def build(M, form=0):
    lib.reset()
    M.CUR_FORM = form
    M.paint_atlas.paint(M.OUT.rsplit('/', 1)[0] + '/textures', 'oni')
    b = Builder(atlas_white=rect_uv(CA['white'], 0.5, 0.5))
    saved_head = (M.HC_Z, M.HR, M.HS)
    r0 = HR[0]
    M.use_head(HC.z, r0, (1.0, HR[1] / r0, HR[2] / r0))
    body = clay.build(body_sdf(), 'body', (-0.5, -0.4, -0.02), (0.5, 0.4, 1.28), 0.009, BONES, 3500, iters=60,
                      color_of=lambda c: SKIN, uv_white=b.atlas_white)
    b.parts.append(body)
    torso = body_bvh(body, {'body', 'legL', 'legR'})
    head = head_proxy(body)
    b.parts.append(head)
    hb = body_bvh(head)
    # ── 臉 ──
    x, z, w, h = EYE
    for sx in (-1, 1):
        hug_decal(M.decal(b, 'eye', sx * x, z, w, h, CA['eyeR' if sx > 0 else 'eyeL'], lift=0.004, n=(4, 4)), hb, 0.004)
    x, z, w, h = BLUSH
    for sx in (-1, 1):
        hug_decal(M.decal(b, 'blush', sx * x, z, w, h, CA['blush'], lift=0.003, n=(3, 3)), hb, 0.003)
    x, z, w, h = MOUTH
    hug_decal(M.decal(b, 'mouth', x, z, w, h, CA['mouth'], lift=0.0035, n=(4, 3)), hb, 0.0035)
    # 尖耳朵：頭的兩側往外上方翹
    for sx in (-1, 1):
        base = hug(HC + Vector((sx * 1.0, 0.02, -0.06)), hb, -0.01)
        tip = base + Vector((sx * 0.1, 0.02, 0.07))
        tube(b, 'ear', [base, base + (tip - base) * 0.5, tip], 0.045, SKIN, 'head', seg=6, rs=[1.0, 0.75, 0.12])
    # ── 捲毛爆炸頭：薄髮殼＋一顆一顆的捲毛球（前額露出）──
    b.uv(('cyl', lambda s_, t_: rect_uv(CA['hair'], s_, t_)))
    M.hair_shell(b, 'hair', hairline, HAIR_TEX, seg=(24, 14), grow=1.03)
    rz = HR[2]
    k = 0
    for ring, (e_deg, n, r) in enumerate(((78, 4, 0.055), (52, 9, 0.054), (26, 11, 0.052), (0, 9, 0.05), (-25, 6, 0.048))):
        for i in range(n):
            th = 2 * math.pi * (i + 0.5 * (ring % 2)) / n
            if e_deg < 40 and math.cos(th) > (0.55 if e_deg > 15 else 0.2):
                continue  # 前額、臉露出來（θ = 0 是正面）
            e = math.radians(e_deg)
            p = HC + Vector((math.sin(th) * math.cos(e) * HR[0], -math.cos(th) * math.cos(e) * HR[1], math.sin(e) * rz))
            c = hug(p, hb, 0.016)  # 貼近一點：0.022 時捲毛加大後頭髮厚 7.5 公分（稽核 B 上限頭半徑的 20%）
            b.sphere('curl', r, tuple(c), CURL, 'head', seg=5, rings=4)
            k += 1
    # ── 角：黃黑橫條紋，從頭頂兩側往上斜（化身一：大一號、金色角紋）──
    hs = 1.0 if not form else 1.35
    key = 'rope' if form else 'crest'
    for sx in (-1, 1):
        root = hug(HC + Vector((sx * 0.45, -0.25, 0.8)), hb, -0.01)
        b.uv(('cyl', lambda s_, t_: rect_uv(CA[key], s_, t_))).lathe(
            'horn', [(0.0, -0.02), (0.06 * hs, -0.02), (0.055 * hs, 0.05 * hs), (0.042 * hs, 0.1 * hs), (0.025 * hs, 0.15 * hs), (0.0, 0.19 * hs)],
            tuple(root), WHITE, 'head', seg=10, rot=(-0.15, sx * 0.42, 0))
    # ── 虎皮腰布（黃底黑條紋、毛茸茸的邊）＋短紅尾巴 ──
    b.uv(('cyl', lambda s_, t_: rect_uv(CA['robe'], s_, t_))).lathe('loin', [(0.315, 0.0), (0.305, 0.06), (0.29, 0.13), (0.27, 0.17)], (0, -0.01, 0.17 + DZ), TIGER, 'body', seg=22, close_top=False, close_bottom=False, scale=(1.0, 0.92, 1.0))
    for i in range(12):
        a = 2 * math.pi * i / 12
        b.sphere('fur', 0.04, (math.cos(a) * 0.315, math.sin(a) * 0.315 * 0.92 - 0.01, 0.175 + DZ), FUR, 'body', scale=(1.3, 1.3, 0.8), seg=5, rings=3)
    tail = [Vector((0, 0.24, 0.24 + DZ)), Vector((0, 0.32, 0.2 + DZ)), Vector((0, 0.38, 0.24 + DZ)), Vector((0, 0.4, 0.31 + DZ))]
    tube(b, 'tail', tail, 0.03, SKIN, 'body', seg=6, rs=[1.0, 0.9, 0.7, 0.15])
    # 肚臍（貼片）
    patch(b, torso, 'navel', (0, -1, 0), 0.31 + DZ, 0.08, 0.0, 'body', rect=CA['patch'], N=3, lift=0.004)
    # ── 手腕、腳踝的鐵環＋短鐵鍊 ──
    for sx, s in ((-1, 'L'), (1, 'R')):
        wv = wrist(sx)
        ring_chain(b, shoulder(sx) + (wv - shoulder(sx)) * 0.93, wv - shoulder(sx), 0.085, 'arm' + s)
        ring_chain(b, Vector((sx * 0.15, -0.01, 0.105 + DZ)), Vector((0, 0, 1)), 0.088, 'leg' + s)
        if form:
            b.torus('bangle', 0.088, 0.02, tuple(shoulder(sx) + (wv - shoulder(sx)) * 0.55), GOLD, 'arm' + s,
                    rot=tuple(Vector((0, 0, 1)).rotation_difference((wv - shoulder(sx)).normalized()).to_euler()), seg=12, tube=4)
    # ── 金棒（黑鐵、上粗下細、圓錐釘、握把纏布、尾端環）：右手握著、往上斜靠在肩膀外側 ──
    hc = hand_c(1)
    c0 = hc + Vector((0.0, 0.0, -0.16))
    c1 = hc + Vector((0.14, 0.26, 0.62))
    d = (c1 - c0)
    L = d.length
    dn = d.normalized()
    rot = Vector((0, 0, 1)).rotation_difference(dn).to_euler()
    prof = [(0.0, 0.0), (0.032, 0.0), (0.03, 0.22 * L), (0.045, 0.3 * L), (0.075, 0.6 * L), (0.088, 0.9 * L), (0.07, 0.98 * L), (0.0, L)]
    b.lathe('club', prof, tuple(c0), IRON, 'handR', seg=12, rot=tuple(rot))
    for i, t in enumerate((0.04, 0.1, 0.16)):  # 握把纏布（紅白交錯的布條）
        b.torus('grip', 0.034, 0.009, tuple(c0 + dn * (t * L)), CLOTH if i % 2 == 0 else CLOTH_D, 'handR', rot=tuple(rot), seg=8, tube=3)
    b.torus('pommel', 0.03, 0.01, tuple(c0 + dn * -0.025), GOLD if form else IRON_L, 'handR', rot=(rot.x + math.pi / 2, rot.y, rot.z), seg=10, tube=3)
    ax = dn.cross(Vector((0, 0, 1))).normalized()
    ay = dn.cross(ax).normalized()
    for ri, t in enumerate((0.55, 0.72, 0.88)):
        rad = 0.045 + (0.088 - 0.045) * (t - 0.3) / 0.6
        for i in range(5):
            a = 2 * math.pi * (i + 0.5 * (ri % 2)) / 5
            out = ax * math.cos(a) + ay * math.sin(a)
            p = c0 + dn * (t * L) + out * (rad - 0.005)
            srot = Vector((0, 0, 1)).rotation_difference(out).to_euler()
            b.cone('stud', 0.022, 0.006, 0.042, tuple(p + out * 0.02), GOLD if form else IRON_L, 'handR', rot=tuple(srot), seg=4)
    if form:
        def prof_r(t):
            z = t * L
            for (r0_, z0), (r1_, z1) in zip(prof, prof[1:]):
                if z0 <= z <= z1:
                    return r0_ + (r1_ - r0_) * (z - z0) / max(z1 - z0, 1e-6)
            return prof[-1][0]
        for t in (0.42, 0.93):  # 金箍：照金棒的輪廓算半徑（第一次用估的，稽核抓到浮在外面）
            b.torus('clubband', prof_r(t) + 0.004, 0.014, tuple(c0 + dn * (t * L)), GOLD, 'handR', rot=tuple(rot), seg=12, tube=4)
    g = Builder()
    if form >= 2:
        # 鬼火光暈：腰上一條發光的繩；背後一圈雷鼓（不接觸身體）
        g.torus('belt', 0.315, 0.032, (0, -0.01, 0.35 + DZ), MARK, 'body', scale=(1.0, 0.9, 1.0), seg=24, tube=4)
        g.torus('drumring', 0.55, 0.022, (0, 0.36, 0.95), DRUM, 'body', rot=(math.pi / 2, 0, 0), seg=24, tube=3)
        for i in range(6):
            a = i / 6 * math.pi * 2
            g.sphere('drum', 0.085, (math.cos(a) * 0.55, 0.36, 0.95 + math.sin(a) * 0.55), DRUM, 'body', scale=(1, 0.6, 1), seg=6, rings=4)

    tri = {}
    for o in b.parts + g.parts:
        kk = o.name.split('.')[0]
        tri[kk] = tri.get(kk, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print('   各零件三角形：', sorted(tri.items(), key=lambda kv: -kv[1]))
    M.audit.run(b.parts + g.parts, SPEC, '赤鬼' + ('' if not form else f'（化身{form}）'))
    b.parts.remove(head)
    bpy.data.objects.remove(head)
    for o in b.parts:
        if o.name.split('.')[0] in ('eye', 'blush', 'mouth', 'navel'):
            K.mark_no_ao(o)
    K.mark_no_ao(body)  # 整塊皮膚不吃 AO（河童：只標臉時脖子上看得到明暗交界）
    mesh = b.join('AkaOni')
    glow = g.join('GlowOni') if g.parts else None
    M.bake.bake_ao(mesh)
    M.use_head(*saved_head)

    arm = lib.make_armature('OniRig', {
        'root': ((0, 0, 0), (0, 0, 0.12), None),
        'body': ((0, 0, 0.14 + DZ), (0, 0, 0.5 + DZ), 'root'),
        'head': ((0, 0, 0.6 + DZ), (0, 0, 1.12), 'body'),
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
    sw, sb = 0.3, 0.15  # 腿往前 sw、往後 sb（+X = 腳往後；粗短的腿往後擺會折進胯下：河童的關節稽核量到）
    lib.make_action(arm, 'walk', 16, {
        'root': {1: {'rot': (0, 0.06, 0)}, 9: {'rot': (0, -0.06, 0)}, 17: {'rot': (0, 0.06, 0)}},  # 搖擺放根骨頭（放身體上屁股會壓進大腿）
        'legL': {1: {'rot': (sb, 0, 0)}, 5: {'rot': (0, 0, 0)}, 9: {'rot': (-sw, 0, 0)}, 13: {'rot': (0, 0, 0)}, 17: {'rot': (sb, 0, 0)}},
        'legR': {1: {'rot': (-sw, 0, 0)}, 5: {'rot': (0, 0, 0)}, 9: {'rot': (sb, 0, 0)}, 13: {'rot': (0, 0, 0)}, 17: {'rot': (-sw, 0, 0)}},
        'footL': {1: {'rot': (-0.15, 0, 0)}, 9: {'rot': (0.12, 0, 0)}, 17: {'rot': (-0.15, 0, 0)}},
        'footR': {1: {'rot': (0.12, 0, 0)}, 9: {'rot': (-0.15, 0, 0)}, 17: {'rot': (0.12, 0, 0)}},
        'armL': {1: {'rot': (-0.4, 0, 0)}, 9: {'rot': (0.4, 0, 0)}, 17: {'rot': (-0.4, 0, 0)}},
        'armR': {1: {'rot': (0.08, 0, 0)}, 9: {'rot': (-0.08, 0, 0)}, 17: {'rot': (0.08, 0, 0)}},
        'body': {1: {'loc': (0, 0, 0), 'rot': (0.05, 0, 0)}, 5: {'loc': (0, 0.04, 0), 'rot': (0.05, 0, 0)}, 9: {'loc': (0, 0, 0), 'rot': (0.05, 0, 0)}, 13: {'loc': (0, 0.04, 0), 'rot': (0.05, 0, 0)}, 17: {'loc': (0, 0, 0), 'rot': (0.05, 0, 0)}},
        'head': {1: {'rot': (-0.03, 0, -0.05)}, 9: {'rot': (-0.03, 0, 0.05)}, 17: {'rot': (-0.03, 0, -0.05)}},
    })
    lib.make_action(arm, 'idle', 48, {
        'body': {1: {'loc': (0, 0, 0)}, 25: {'loc': (0, 0.014, 0)}, 49: {'loc': (0, 0, 0)}},
        'head': {1: {'rot': (0, 0, 0.03)}, 25: {'rot': (0.02, 0, -0.03)}, 49: {'rot': (0, 0, 0.03)}},
        'armR': {1: {'rot': (0, 0, 0)}, 25: {'rot': (-0.06, 0, 0)}, 49: {'rot': (0, 0, 0)}},
    })
    M.joints.run(mesh, arm, JOINTS, '赤鬼' + ('' if not form else f'（化身{form}）'))
    objs = [mesh] + ([glow] if glow else [])
    lib.export_glb(M.OUT + '/aka-oni' + ('' if not form else f'-f{form}') + '.glb', objs + [arm], animations=True)
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def hairline(x, y):
    """捲毛的髮殼下緣：前面在額頭上方（前額露出、角從額頭上方長出來）、兩側蓋到耳朵上、後面到後頸"""
    f = 1 - min(1.0, max(0.0, (-y + 0.05) / 0.35))
    f = f * f * (3 - 2 * f)
    return 1.12 + (0.78 - 1.12) * f
