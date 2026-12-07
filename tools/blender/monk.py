"""提燈小僧（D108，2026-12-06）：v102 的造型（斗笠小和尚、右手竹竿提燈籠、化身三階），身體改成一整塊。

使用者看過設定圖版（燈籠頭）之後覺得原本的造型比較好看：「保留舊造型、只修關節」（docs/39 第 8 節）。
- 外觀照 v102（`git show 668e5f8:tools/blender/build.py` 的 build_chochin）：同樣的顏色、比例、配件、貼圖集、動漫杏眼。
- 差別只在：頭、脖子、僧衣、袖子、手、腳（白襪）是同一塊網格（sdfbody 的平滑聯集；僧衣用旋轉體，輪廓照 v102 的 lathe），
  肩、腋下、脖子、手腕、胯沒有「球插在身體上」的接縫，docs/29 4e 關節稽核要過。
- 五官稽核要一個「頭」：從一整塊身體切出頭的那一片（shapes.head_proxy），量完刪掉、不匯出；眼睛、嘴、腮紅的貼片貼到實際的頭表面上。
"""
import math
import bpy
from mathutils import Vector
import lib
import sdfbody
import clay
from lib import Builder
from atlas import CHOCHIN as CA, rect_uv
from shapes import body_bvh, head_proxy, hug_decal, mark_no_ao, cyl_about, ring_on_body, surf, tube

ROBE_PROF = [(0.28, 0.2), (0.325, 0.24), (0.315, 0.32), (0.27, 0.44), (0.205, 0.57), (0.115, 0.64)]  # v102 的僧衣輪廓（半徑, 高度）
HEM_Z = 0.205      # 僧衣下緣（白襪在下面）
NECK_Z = 0.63      # 衣領的高度（以上是皮膚）
BONES = ['body', 'head', 'armL', 'armR', 'handL', 'handR', 'legL', 'legR']
JOINTS = [('左肩', 'body', 'armL'), ('右肩', 'body', 'armR'), ('左手腕', 'armL', 'handL'), ('右手腕', 'armR', 'handR'),
          ('左胯', 'body', 'legL'), ('右胯', 'body', 'legR'), ('脖子', 'body', 'head')]


def shoulder(sx):
    return Vector((sx * 0.22, 0, 0.55))


def hand_c(sx):
    # 左手：v102 是 (-0.43, -0.03, 0.36)；往外 9 公分——寬袖貼著僧衣側面時，一整塊的身體會把袖子和身體連成一片（關節稽核的面積比 2.0、折線 45°）
    return Vector((-0.52, -0.03, 0.42)) if sx < 0 else Vector((0.485, -0.073, 0.6))


def cuff(sx):
    """袖口（v102：肩→手的 86% 處）"""
    s, h = shoulder(sx), hand_c(sx)
    return s + (h - s) * 0.86


def body_sdf(M):
    hc = Vector((0, 0, M.HC_Z))
    hr = tuple(M.HR * k for k in M.HS)
    B = sdfbody.Body()
    B.ellipsoid(tuple(hc), hr, 'head', 'head', 0.0)
    B.capsule((0, 0, 0.56), (0, 0, 0.74), 0.1, 0.1, 'head', 'neck', 0.06)
    # 僧衣：v102 的輪廓，上下收成圓頂（平的上下會在衣領口、下襬留一圈銳利的邊：關節稽核量到脖子 70°、胯的翻面）
    B.revolve(ROBE_PROF, 'body', 'robe', 0.2)  # 和頭（下巴壓在僧衣上緣）之間的圓角：0.06、0.12 時下巴底下折出 54°、43°（外面有白色交領蓋著）
    # 上下用扁橢球把平的邊包圓（旋轉體收成尖點時，下襬正中會折出 170°；平的上下會在衣領口、下襬留一圈銳利的邊）
    B.ellipsoid((0, 0, 0.215), (0.3, 0.3, 0.06), 'body', 'hembot', 0.04)
    B.ellipsoid((0, 0, 0.635), (0.135, 0.135, 0.04), 'body', 'robetop', 0.04)
    for sx, s in ((-1, 'L'), (1, 'R')):
        # 寬口袖：肩膀細、袖口寬（v102 的 rod 0.075 → 0.12）；袖口外是手
        B.capsule(tuple(shoulder(sx)), tuple(cuff(sx)), 0.075, 0.108, 'arm' + s, 'sleeve', K_SLEEVE)
        B.ellipsoid(tuple(hand_c(sx)), (0.085, 0.085, 0.085), 'hand' + s, 'hand', 0.04)
        # 腳：短短的腿＋白襪（v102 的 tabi：(±0.14, -0.1, 0.14) 半徑 0.11×1.45×0.85）
        # 兩隻腳分開一點（v102 的白襪幾乎碰在一起：兩腳之間折出 46°、腿擺動時擠成一團）
        B.capsule((sx * 0.155, -0.02, 0.24), (sx * 0.155, -0.06, 0.16), 0.078, 0.082, 'leg' + s, 'leg', KL)
        B.ellipsoid((sx * 0.155, -0.1, 0.14), (0.1, 0.155, 0.09), 'leg' + s, 'tabi', KT)
    return B, hc, hr


def make_color_of(M):
    SKIN, ROBE, WHITE = M.SKIN, M.ROBE, M.WHITE

    def color_of(p):
        for sx in (-1, 1):
            a, c = shoulder(sx), cuff(sx)
            d = (c - a).normalized()
            t = max(0.0, min((p - a).dot(d), (c - a).length + 0.2))
            if (p - (a + d * t)).length < 0.15 and (p - a).dot(d) > 0.05 and (p.x * sx) > 0.18:
                return SKIN if (p - c).dot(d) > 0 else ROBE
        if p.z > NECK_Z:
            return SKIN
        if p.z < HEM_Z:
            return WHITE
        return ROBE
    return color_of


def cuts():
    out = [((0, 0, HEM_Z), (0, 0, 1), lambda c: abs(c.z - HEM_Z) < 0.08),
           ((0, 0, NECK_Z), (0, 0, 1), lambda c: abs(c.z - NECK_Z) < 0.08 and abs(c.x) < 0.2)]
    for sx in (-1, 1):
        c, d = cuff(sx), (cuff(sx) - shoulder(sx)).normalized()
        out.append((tuple(c), tuple(d), lambda q, c=c, sx=sx: (q - c).length < 0.16 and q.x * sx > 0.15))
    return out


def uv_of(c):
    """僧衣、袖子有布料貼圖（v102 的 cyl('robe')）；皮膚、白襪是純白（只用頂點色）"""
    if c.z < HEM_Z or c.z > NECK_Z:
        return None
    to_uv = lambda s_, t_: rect_uv(CA['robe'], s_, t_)  # noqa: E731
    for sx in (-1, 1):
        a, cf = shoulder(sx), cuff(sx)
        d = (cf - a).normalized()
        if (c - a).dot(d) > 0.05 and c.x * sx > 0.2 and (c - cf).dot(d) < 0:
            return cyl_about(a, d, 0.0, (cf - a).length), to_uv
    return cyl_about(Vector((0, 0, 0)), Vector((0, 0, 1)), ROBE_PROF[0][1], ROBE_PROF[-1][1]), to_uv


def build(M, form=0):
    lib.reset()
    M.CUR_FORM = form
    M.paint_atlas.paint(M.OUT.rsplit('/', 1)[0] + '/textures')
    b = Builder(atlas_white=rect_uv(CA['white'], 0.5, 0.5))
    cyl = lambda key: ('cyl', lambda s_, t_: rect_uv(CA[key], s_, t_))  # noqa: E731
    rod = M.rod
    GOLD, HEM, SASH, WHITE, RED, DARK, STRAW, STRAW_DARK, WOOD, BAMBOO, LAMP, FLAME = M.GOLD, M.HEM, M.SASH, M.WHITE, M.RED, M.DARK, M.STRAW, M.STRAW_DARK, M.WOOD, M.BAMBOO, M.LAMP, M.FLAME
    trim = GOLD if form else HEM
    # ── 一整塊的身體：頭、脖子、僧衣（v102 的輪廓）、寬口袖、手、白襪 ──
    B, hc, hr = body_sdf(M)
    body = clay.build(B, 'body', (-0.62, -0.45, -0.02), (0.62, 0.45, 1.32), 0.009, BONES, 4200, iters=90, fair_iters=10, fair_deg=25.0,
                      cuts=cuts(), color_of=make_color_of(M), uv_white=b.atlas_white, symmetric=False, uv_of=uv_of)
    b.parts.append(body)
    head = head_proxy(body, hc, hr, chin=1.0)
    cut_hidden_scalp(M, body)  # 整顆頭（下巴切在 0.8 時，稽核量到的「嘴離下巴」只剩 7%）
    b.parts.append(head)
    hb = body_bvh(head)
    # ── 僧衣的配件（v102）：下襬滾邊、腰帶＋背後蝴蝶結、白色交領 ──
    # 下襬滾邊、腰帶：沿著實際的身體表面繞一圈（v102 的 torus 半徑是照舊的僧衣輪廓；一整塊身體的表面稍微不同，固定半徑的圈會被埋進去一半）
    torso = body_bvh(body, {'body'})
    tube(b, 'hem', ring_on_body(torso, 0.212, 0.012, n=16), 0.024, trim, 'body', seg=4, closed=True)
    tube(b, 'sash', ring_on_body(torso, 0.4, 0.02, n=16), 0.034, SASH, 'body', seg=4, closed=True)
    for sx in (-1, 1):
        b.sphere('loop', 0.07, (sx * 0.085, 0.3, 0.42), SASH, 'body', scale=(1.2, 0.5, 0.85), rot=(0, sx * 0.3, 0), seg=7, rings=4)
        b.box('tail', (0.06, 0.025, 0.17), (sx * 0.05, 0.31, 0.3), SASH, 'body', rot=(0.15, 0, sx * 0.2))
    b.sphere('knotc', 0.04, (0, 0.305, 0.415), '#d06f2a', 'body', seg=8, rings=5)
    # 白色交領：v102 的兩條斜線（左右肩 → 胸前交叉），每一點從前面射到實際的身體表面再浮出來（固定位置的 rod 被變胖的衣領口埋住）
    fwd = Vector((0, 1, 0))
    for sx in (-1, 1):
        a0, a1 = Vector((sx * 0.12, -0.11, 0.635)), Vector((-sx * 0.025, -0.268, 0.43))
        pts = [surf(torso, Vector((p.x, -0.6, p.z)), fwd, 0.03 + (0.006 if sx > 0 else 0.0))[0] for p in (a0 + (a1 - a0) * (k / 4) for k in range(5))]
        tube(b, 'collar', pts, 0.036, WHITE, 'body', seg=5, rs=[1.1, 1.0, 1.0, 0.95, 0.9])
    # 袖口的滾邊（蓋住袖子與手的顏色交界）
    for sx, bone in ((-1, 'armL'), (1, 'armR')):
        d = (hand_c(sx) - shoulder(sx)).normalized()
        b.torus('cuff', 0.112, 0.016, tuple(cuff(sx)), trim, bone, rot=tuple(Vector((0, 0, 1)).rotation_difference(d).to_euler()), seg=10, tube=3)
    # ── 頭：頭髮、耳朵、畫出來的臉（v102 的位置；貼片貼到實際的頭表面上）──
    b.uv(cyl('hair'))
    M.hair_shell(b, 'hair', color=M.HAIR_TEX, seg=(38, 22))
    for sx in (-1, 1):
        b.sphere('ear', 0.075, (sx * 0.385, 0.02, 0.88), M.SKIN, 'head', scale=(0.55, 0.8, 1), seg=6, rings=5)
    for sx in (-1, 1):
        hug_decal(M.decal(b, 'eye', sx * M.EYE_X, M.EYE_Z, M.EYE_W, M.EYE_H, CA['eyeR' if sx > 0 else 'eyeL'], lift=0.003, n=(4, 4)), hb, hc, 0.003)
        hug_decal(M.decal(b, 'blush', sx * 0.268, 0.74, 0.12, 0.08, CA['blush'], lift=0.002, n=(3, 3)), hb, hc, 0.002)
    # 嘴：v102 在 0.706；往上 3 公釐——下巴底下被僧衣的圓角填起來，稽核量到的下巴變高，「嘴離下巴」只剩 7.5%（規則 ≥ 8%）
    hug_decal(M.decal(b, 'mouth', 0.0, 0.709, 0.09, 0.058, CA['mouth'], n=(3, 3)), hb, hc, 0.0025)
    # ── 斗笠（v102）──
    HZ, TILT = 1.2, -0.15
    b.uv(cyl('straw')).lathe('hat', [(0.52, 0.0), (0.53, 0.02), (0.36, 0.11), (0.16, 0.25), (0.03, 0.31)], (0, 0, HZ), STRAW, 'head', seg=28, rot=(TILT, 0, 0))
    b.torus('hatrim', 0.525, 0.018, (0, 0, HZ + 0.012), STRAW_DARK, 'head', seg=20, tube=3, rot=(TILT, 0, 0))
    b.torus('hatband', 0.17, 0.028, (0, -0.22 * math.sin(TILT), HZ + 0.22), RED, 'head', seg=16, tube=3, rot=(TILT, 0, 0))
    b.sphere('hatknob', 0.04, (0, -0.33 * math.sin(TILT), HZ + 0.325), RED, 'head', seg=8, rings=5)
    if form:
        for sx in (-1, 1):
            top = Vector((sx * 0.5, 0, HZ + 0.01))
            rod(b, 'hattassel', top, top + Vector((sx * 0.03, 0, -0.26)), 0.016, 0.01, RED, 'head', seg=6)
            b.sphere('hattasselball', 0.035, tuple(top + Vector((sx * 0.03, 0, -0.27))), GOLD, 'head', seg=6, rings=4)
    # ── 念珠（左手）──
    jc = hand_c(-1) + Vector((0.0, -0.02, -0.1))
    b.torus('juzu', 0.07, 0.018, tuple(jc), '#4a2c1c', 'handL', rot=(math.pi / 2, 0, 0.3), seg=12, tube=3)
    rod(b, 'juzufusa', jc + Vector((0.0, 0.0, -0.07)), jc + Vector((0.0, -0.01, -0.16)), 0.016, 0.008, RED, 'handL', seg=5)
    if form:
        # 袈裟（化身的升級記號）：從左肩斜到右腰、繞到背後的一條帶子，貼著僧衣的表面走
        def robe_r(z):
            for (r0, z0), (r1, z1) in zip(ROBE_PROF, ROBE_PROF[1:]):
                if z0 <= z <= z1:
                    return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
            return ROBE_PROF[-1][0]
        pts = []
        for k in range(9):
            th = k / 8 * 2 * math.pi
            z = 0.45 + 0.13 * math.cos(th - math.radians(225))
            r = robe_r(z) + 0.012
            pts.append(Vector((r * math.cos(th), r * math.sin(th), z)))
        for k in range(8):
            rod(b, 'kesa', pts[k], pts[k + 1], 0.026, 0.026, GOLD if form == 1 else '#c8402f', 'body', seg=4)
        if form >= 2:
            ring_at = pts[5] * 1.06  # 袈裟帶上、左胸前（θ = 225°）
            b.torus('kesaring', 0.055, 0.014, tuple(ring_at), GOLD, 'body', rot=(math.pi / 2 - 0.35, 0, math.radians(-30)), seg=10, tube=3)
    # ── 木屐（兩齒）＋紅帶（白襪是身體的一部分）──
    for sx, bone in ((-1, 'legL'), (1, 'legR')):
        b.uv(('fn', lambda co: rect_uv(CA['wood'], co.x / 0.21 + 0.5, co.y / 0.34 + 0.5)))
        b.box('geta', (0.21, 0.34, 0.04), (sx * 0.14, -0.1, 0.06), WOOD, bone)
        for dy in (-0.08, 0.07):
            b.box('tooth', (0.19, 0.05, 0.045), (sx * 0.14, -0.1 + dy, 0.022), WOOD, bone)
        rod(b, 'thong', (sx * 0.14, -0.24, 0.09), (sx * 0.14, -0.1, 0.2), 0.012, 0.012, RED, bone, seg=6)
    # ── 竹竿（有節）與燈籠（v102）──
    tip = Vector((0.66, -0.1, 0.97))
    base = Vector((0.4, -0.06, 0.42))
    rod(b, 'pole', base, tip, 0.024, 0.02, BAMBOO, 'handR', seg=8)
    for k in (0.3, 0.62, 0.9):
        p = base + (tip - base) * k
        b.torus('node', 0.024, 0.007, tuple(p), '#6f7d40', 'handR', rot=tuple(Vector((0, 0, 1)).rotation_difference((tip - base).normalized()).to_euler()), seg=6, tube=3)
    lam = Vector((0.66, -0.1, 0.68))
    ls = 1.1 if form else 1.0
    rod(b, 'string', tip, lam + Vector((0, 0, 0.2)), 0.008, 0.008, DARK, 'lantern', seg=5)
    for z in (-0.14, 0.14):
        rr = 0.17 * ls * math.sqrt(max(0.05, 1 - (z / 0.215) ** 2))
        b.torus('rib', rr * 1.02, 0.009, tuple(lam + Vector((0, 0, z * ls))), GOLD if form else RED, 'lantern', seg=12, tube=3)
    b.cone('captop', 0.11 * ls, 0.09 * ls, 0.05, tuple(lam + Vector((0, 0, 0.215 * ls))), DARK, 'lantern', seg=14)
    b.cone('capbot', 0.09 * ls, 0.11 * ls, 0.05, tuple(lam + Vector((0, 0, -0.215 * ls))), DARK, 'lantern', seg=14)
    rod(b, 'tassel', lam + Vector((0, 0, -0.22 * ls)), lam + Vector((0, 0, -0.36 * ls)), 0.02, 0.006, RED, 'lantern', seg=6)
    b.uv(cyl('paper')).sphere('paper', 0.17 * ls, tuple(lam), WHITE, 'lantern', scale=(1, 1, 1.25), seg=14, rings=9)
    g = Builder()
    if form:
        for k, a in enumerate((-0.5, 0, 0.5)):
            p = lam + Vector((math.sin(a) * 0.07, 0, 0.215 * ls + 0.06))
            g.sphere('flamecrown', 0.05 if k != 1 else 0.06, tuple(p + Vector((0, 0, 0.06))), FLAME, 'lantern', scale=(0.75, 0.75, 1.9), rot=(0, a * 0.6, 0), seg=6, rings=4)
    if form >= 2:
        g.torus('halo', 0.46, 0.035, (0, 0.34, 0.95), FLAME, 'body', rot=(math.pi / 2, 0, 0), seg=20, tube=3)
        for k in range(8):
            a = k / 8 * math.pi * 2
            g.sphere('haloflame', 0.045, (math.cos(a) * 0.51, 0.34, 0.95 + math.sin(a) * 0.51), FLAME, 'body', scale=(0.7, 0.7, 1.7), rot=(0, -a + math.pi / 2, 0), seg=5, rings=3)
        for sx in (-1, 1):
            c = Vector((sx * 0.72, 0.18, 0.5))
            g.sphere('minilamp', 0.085, tuple(c), LAMP, 'body', scale=(1, 1, 1.25), seg=7, rings=5)
            b.cone('minicap', 0.05, 0.04, 0.025, tuple(c + Vector((0, 0, 0.11))), DARK, 'body', seg=10)

    tri = {}
    for o in b.parts + g.parts:
        k = o.name.split('.')[0]
        tri[k] = tri.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print('   各零件三角形：', sorted(tri.items(), key=lambda kv: -kv[1]))
    spec = dict(M.CHOCHIN_SPEC, audit_only=['head'])
    M.audit.run(b.parts + g.parts, spec, '提燈小僧' + ('' if not form else f'（化身{form}）'))
    b.parts.remove(head)
    bpy.data.objects.remove(head)
    # 臉的陰影層次（v102：頭、眼睛、腮紅、嘴、耳朵、脖子一起）：頭在一整塊身體裡——身體上「脖子以上的皮膚面」一起上
    face_parts = [o for o in b.parts if o.name.split('.')[0] in ('eye', 'blush', 'mouth', 'ear')]
    M.bake.shade_face(face_parts, {'eye', 'blush', 'mouth', 'ear'}, M.HC_Z, M.HR)
    shade_body_face(M, body)
    mesh = b.join('Monk')
    glow = g.join('GlowLantern') if g.parts else None
    M.bake.bake_ao(mesh)

    arm = lib.make_armature('MonkRig', {
        'root': ((0, 0, 0), (0, 0, 0.12), None),
        'body': ((0, 0, 0.14), (0, 0, 0.6), 'root'),
        'head': ((0, 0, 0.62), (0, 0, 1.1), 'body'),
        'armL': (tuple(shoulder(-1)), tuple(shoulder(-1) + Vector((0, 0, 0.2))), 'body'),
        'armR': (tuple(shoulder(1)), tuple(shoulder(1) + Vector((0, 0, 0.2))), 'body'),
        'handL': (tuple(cuff(-1)), tuple(cuff(-1) + Vector((0, 0, 0.12))), 'armL'),
        'handR': (tuple(cuff(1)), tuple(cuff(1) + Vector((0, 0, 0.12))), 'armR'),
        'legL': ((-0.14, 0, 0.26), (-0.14, 0, 0.4), 'root'),
        'legR': ((0.14, 0, 0.26), (0.14, 0, 0.4), 'root'),
        'lantern': ((0.66, -0.1, 0.97), (0.66, -0.1, 1.15), 'handR'),
    })
    lib.bind(mesh, arm)
    if glow:
        lib.bind(glow, arm)
    # 走路（v102 的動作；腿的擺幅：v102 是 0.6，一整塊的身體下襬會被腿扯得太開——關節稽核決定）
    s = SWING
    lib.make_action(arm, 'walk', 16, {
        'root': {1: {'rot': (0, 0.06, 0)}, 9: {'rot': (0, -0.06, 0)}, 17: {'rot': (0, 0.06, 0)}},
        'legL': {1: {'rot': (s * 0.5, 0, 0)}, 5: {'rot': (0, 0, 0)}, 9: {'rot': (-s, 0, 0)}, 13: {'rot': (0, 0, 0)}, 17: {'rot': (s * 0.5, 0, 0)}},
        'legR': {1: {'rot': (-s, 0, 0)}, 5: {'rot': (0, 0, 0)}, 9: {'rot': (s * 0.5, 0, 0)}, 13: {'rot': (0, 0, 0)}, 17: {'rot': (-s, 0, 0)}},
        'armL': {1: {'rot': (-0.5, 0, 0)}, 9: {'rot': (0.5, 0, 0)}, 17: {'rot': (-0.5, 0, 0)}},
        'armR': {1: {'rot': (0.12, 0, 0)}, 9: {'rot': (-0.12, 0, 0)}, 17: {'rot': (0.12, 0, 0)}},
        'body': {1: {'loc': (0, 0, 0), 'rot': (0.06, 0, 0)}, 5: {'loc': (0, 0.045, 0), 'rot': (0.06, 0, 0)}, 9: {'loc': (0, 0, 0), 'rot': (0.06, 0, 0)}, 13: {'loc': (0, 0.045, 0), 'rot': (0.06, 0, 0)}, 17: {'loc': (0, 0, 0), 'rot': (0.06, 0, 0)}},
        'head': {1: {'rot': (-0.04, 0, -0.05)}, 9: {'rot': (-0.04, 0, 0.05)}, 17: {'rot': (-0.04, 0, -0.05)}},
        'lantern': {1: {'rot': (0.25, 0, 0.2)}, 9: {'rot': (-0.25, 0, -0.2)}, 17: {'rot': (0.25, 0, 0.2)}},
    })
    lib.make_action(arm, 'idle', 48, {
        'body': {1: {'loc': (0, 0, 0)}, 25: {'loc': (0, 0.014, 0)}, 49: {'loc': (0, 0, 0)}},
        'head': {1: {'rot': (0, 0, 0.03)}, 25: {'rot': (0.02, 0, -0.03)}, 49: {'rot': (0, 0, 0.03)}},
        'armL': {1: {'rot': (0, 0, 0)}, 25: {'rot': (0.05, 0, 0)}, 49: {'rot': (0, 0, 0)}},
        'lantern': {1: {'rot': (0.08, 0, 0.1)}, 25: {'rot': (-0.08, 0, -0.1)}, 49: {'rot': (0.08, 0, 0.1)}},
    })
    M.joints.run(mesh, arm, JOINTS, '提燈小僧' + ('' if not form else f'（化身{form}）'))
    objs = [mesh] + ([glow] if glow else [])
    lib.export_glb(M.OUT + '/chochin-kozo' + ('' if not form else f'-f{form}') + '.glb', objs + [arm], animations=True)
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


KL, KT = 0.1, 0.08  # 腿、白襪和下襬之間的圓角（白襪和下襬交接處是內凹的：0.08／0.05 時折出 38°）
K_SLEEVE = 0.16  # 袖子和身體之間的圓角（0.13 時左腋下折出 39°）
SWING = 0.14  # 穿木屐的小碎步（v102 是 0.6）：腿藏在僧衣下，走路主要靠身體上下彈；0.3 時白襪腳背頂進下襬前緣（面積比 0.16、翻面），0.18 時 0.24


def cut_hidden_scalp(M, body):
    """頭頂被頭髮完全蓋住的那一片頭皮（髮際線以上 1.5 公分）從身體刪掉：看不到，省下的面數給關節（化身二的三角形預算很緊）"""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(body.data)
    hz = M.HC_Z
    dead = [f for f in bm.faces if all(v.co.z > M.hairline(v.co.x, v.co.y) + 0.015 and v.co.z > hz - 0.1 for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(body.data)
    bm.free()


def shade_body_face(M, body):
    """身體上脖子以上的皮膚面：和臉上的貼片一起上同一個暖色陰影漸層（bake.shade_face 的公式），並標記不吃 AO"""
    me = body.data
    col = me.color_attributes['Color']
    skin = lib.hex_color(M.SKIN)
    cz, r = M.HC_Z, M.HR
    for p in me.polygons:
        if p.center.z < NECK_Z - 0.02:
            continue
        li0 = p.loop_indices[0]
        c0 = col.data[li0].color
        if max(abs(c0[k] - skin[k]) for k in range(3)) > 0.02:
            continue
        for li in p.loop_indices:
            q = me.vertices[me.loops[li].vertex_index].co
            sm = M.bake.smooth
            s = 0.3 * sm((cz - 0.3 * r - q.z) / (0.5 * r)) + 0.2 * sm((abs(q.x) - 0.5 * r) / (0.45 * r))
            s += 0.2 * sm((q.z - (cz + 0.2 * r)) / (0.25 * r))
            c = col.data[li].color
            col.data[li].color = tuple(c[k] * (1 - min(s, 0.4) * (1 - M.bake.WARM[k])) for k in range(3)) + (0.5,)
