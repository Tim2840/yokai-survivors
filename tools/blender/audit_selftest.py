"""稽核自己的測試（docs/29）：一顆「好的頭」要通過、一顆「壞的頭」要被抓到——壞的頭重現 2026-11-14 使用者指出的錯
（瀏海和後腦頭髮是兩個獨立物件、中間露出頭皮；眼距太寬；嘴和眼睛重疊；有懸空的零件）。
用法：python3 tools/blender/audit_selftest.py <裝了 bpy 的資料夾>；全部符合預期 exit 0，否則 exit 1。
改 audit.py 的規則之後一定要跑：確認它還抓得到這些錯（「舊版會紅」）。"""
import sys

sys.path.insert(0, sys.argv[1])
sys.path.insert(0, __file__.rsplit('/', 1)[0])

import lib  # noqa: E402
import audit  # noqa: E402
from lib import Builder  # noqa: E402

SPEC = {'head': ['head'], 'hair': ['hair', 'cap', 'fringe'], 'eyes': ['eye'], 'mouth': ['mouth']}
SKIN, HAIR, INK = '#ffd8bd', '#5a3b33', '#2a1830'


def head(b):
    b.sphere('head', 0.36, (0, 0, 0.94), SKIN, 'head', seg=32, rings=20)


def face(b, eye_x, eye_z, mouth_z):
    for sx in (-1, 1):
        b.sphere('eye', 0.08, (sx * eye_x, -(0.36 ** 2 - eye_x ** 2 - (eye_z - 0.94) ** 2) ** 0.5, eye_z), INK, 'head', scale=(0.8, 0.4, 1.2), seg=16, rings=10)
    b.sphere('mouth', 0.03, (0, -(0.36 ** 2 - (mouth_z - 0.94) ** 2) ** 0.5, mouth_z), INK, 'head', scale=(1.4, 0.5, 0.5), seg=12, rings=8)


def good():
    lib.reset()
    b = Builder()
    head(b)
    # 一整顆略大的球、往上往後一點：頭頂到髮際線都是頭髮，往下只換一次皮膚
    b.sphere('hair', 0.372, (0, 0.02, 0.975), HAIR, 'head', seg=32, rings=20)
    face(b, 0.125, 0.86, 0.72)
    return b.parts


def bad():
    lib.reset()
    b = Builder()
    head(b)
    b.sphere('cap', 0.372, (0, 0.13, 0.99), HAIR, 'head', seg=24, rings=16)  # 後腦一顆大球
    b.sphere('fringe', 0.2, (0, -0.255, 1.14), HAIR, 'head', scale=(1.6, 0.32, 0.45), seg=16, rings=10)  # 額頭另一塊，和後腦之間露出頭皮
    face(b, 0.2, 0.8, 0.79)  # 眼距太寬、嘴擠到眼睛的高度
    b.sphere('stray', 0.03, (0.7, 0, 1.5), INK, 'head')  # 懸空的零件
    return b.parts


ok = True
p, _, m = audit.audit_character(good(), SPEC)
print('好的頭：', m, '→', '通過' if not p else p)
if p:
    ok = False
p, _, m = audit.audit_character(bad(), SPEC)
print('壞的頭：', m)
for want in ('頭髮不連續', '頭髮太厚', '眼距不對', '嘴和眼睛上下重疊', '懸空'):
    hit = any(want in x for x in p)
    print(f'   {"✓ 抓到" if hit else "✗ 沒抓到"}：{want}')
    ok = ok and hit

# ── 關節稽核・零件版（docs/29 4e，D109 第三版）：胸口上緣長出來、大而扁的肩頭深深嵌進去、一條漸細的手臂、手掌包住手腕 → 要過；
#    上一版（肩頭頂在頭兩側、小圓肩頭只嵌一半、上臂和細手腕兩段圓柱、手掌只碰到手腕）→ 要抓到 ──
import math  # noqa: E402
from mathutils import Vector  # noqa: E402
import joints  # noqa: E402

SPEC = {'torso': ['torso'], 'head': ['head'], 'arms': [{'name': n, 'bone': bn, 'cap': ['cap'], 'upper': ['upper'], 'wrist': ['wrist'], 'palm': ['palm']}
                                                      for n, bn in (('左肩', 'armL'), ('右肩', 'armR'))], 'hips': []}


def body(good):
    lib.reset()
    b = Builder()
    b.sphere('torso', 0.2, (0, 0, 0.32), SKIN, 'body', seg=24, rings=16)  # 軀幹 0.12～0.52
    b.sphere('head', 0.2, (0, 0, 0.7), SKIN, 'head', seg=20, rings=12)    # 頭下緣 0.5 → 肩要在 0.40～0.44
    piv = {}
    for sx, bone in ((-1, 'armL'), (1, 'armR')):
        if good:
            sh = Vector((sx * 0.175, 0, 0.43))
            dr = Vector((sx * math.sin(math.radians(37)), -0.05, -math.cos(math.radians(37)))).normalized()
            rot = tuple(Vector((0, 0, 1)).rotation_difference(dr).to_euler())
            b.sphere('cap', 1.0, tuple(sh - Vector((sx * 0.025, 0, 0.008))), SKIN, bone, scale=(0.03, 0.07, 0.06), seg=12, rings=8)
            b.lathe('upper', [(0.042, 0.0), (0.039, 0.05), (0.037, 0.09), (0.035, 0.13)], tuple(sh), SKIN, bone, seg=12, rot=rot)
            b.sphere('palm', 0.047, tuple(sh + dr * (0.13 + 0.0517 - 0.04)), SKIN, bone, scale=(1, 0.88, 1.1), rot=rot, seg=10, rings=7)
        else:
            sh = Vector((sx * 0.2, 0, 0.5))  # 上一版：頂在頭兩側、小圓肩頭、上臂＋細手腕兩段、手掌只碰到手腕
            dr = Vector((sx * math.sin(math.radians(30)), -0.05, -math.cos(math.radians(30)))).normalized()
            rot = tuple(Vector((0, 0, 1)).rotation_difference(dr).to_euler())
            b.sphere('cap', 0.06, tuple(sh), SKIN, bone, seg=12, rings=8)
            a0, a1 = sh + dr * 0.04, sh + dr * 0.13
            b.cone('upper', 0.05, 0.05, (a1 - a0).length, tuple((a0 + a1) / 2), SKIN, bone, rot=rot, seg=10)
            w0, w1 = a1 - dr * 0.01, a1 + dr * 0.04
            b.cone('wrist', 0.025, 0.025, (w1 - w0).length, tuple((w0 + w1) / 2), SKIN, bone, rot=rot, seg=8)
            b.sphere('palm', 0.045, tuple(sh + dr * 0.21), SKIN, bone, seg=10, rings=7)
        piv[bone] = sh
    names = joints.tag(b.parts)
    ob = b.join('Body')
    arm = lib.make_armature('R', {'root': ((0, 0, 0), (0, 0, 0.1), None), 'body': ((0, 0, 0.12), (0, 0, 0.5), 'root'),
                                  **{k: (tuple(v), tuple(v + Vector((0, 0, 0.18))), 'body') for k, v in piv.items()}})
    lib.bind(ob, arm)
    lib.make_action(arm, 'walk', 16, {'armL': {1: {'rot': (-0.5, 0, 0)}, 9: {'rot': (0.5, 0, 0)}, 17: {'rot': (-0.5, 0, 0)}},
                                      'armR': {1: {'rot': (0.5, 0, 0)}, 9: {'rot': (-0.5, 0, 0)}, 17: {'rot': (0.5, 0, 0)}}})
    return ob, arm, SPEC, names


p, rows = joints.audit_joints(*body(True))
print('新做法的手臂：', [(r['關節'], r.get('肩高'), r.get('肩頭'), r.get('手腕／手掌')) for r in rows], '→', '通過' if not p else p)
ok = ok and not p
p, rows = joints.audit_joints(*body(False))
print('上一版的手臂：', [(r['關節'], r.get('肩頭'), r.get('手臂外輪廓（公分）')) for r in rows])
for want in ('太高', '嵌進軀幹', '不是連續漸細', '手腕太細', '手腕要插進手掌'):
    hit = any(want in x for x in p)
    print(f'   {"✓ 抓到" if hit else "✗ 沒抓到"}：{want}')
    ok = ok and hit

# ── 關節稽核・一體網格版（docs/29 4e 第 8 項，D109 第六版）：同一組零件（軀幹、肩頭、手臂、連指手套）
#    分開插在一起（第五版的做法）→ 要抓到「靜止就互穿」；融成一個網格（fuse）→ 要過 ──
import fuse  # noqa: E402
import os  # noqa: E402
import runpy  # noqa: E402
_argv = sys.argv
sys.argv = [_argv[0], _argv[1], '/nonexistent/models']  # build.py 匯入時讀輸出路徑；run_name 不是 __main__，不會建模
B = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build.py'), run_name='selftest')  # build.py 的函式與參數
sys.argv = _argv


V6_KAPPA = {'sh': (0.33, -0.01, 0.45), 'hang': 36.0, 'fwd': 0.12, 'cap': (0.065, 0.12, 0.13), 'palm': 0.09, 'thumb': None}  # 第六版（v110）河童的手臂


def fused_body(mode):
    """河童真正的軀幹、脖子、手臂、連指手套（build.py 的 ARMS['kappa']、build_arm、fuse 參數）。
    mode：'v9' ＝ 現在的做法（SDF 平滑聯集）；'v8' ＝ 第八版（填肩凸包：肩膀是大片平面）；'v7' ＝ 第七版（沒有填肩：肩膀是水平平台）；
    'v6' ＝ 第六版（手也融進去、手臂下垂 36°）；'parts' ＝ 零件分開插在一起（第五版）"""
    lib.reset()
    A = B['ARMS']['kappa']
    saved = dict(A)
    if mode == 'v6':
        A.update(V6_KAPPA)
    if mode != 'v9':
        A.pop('sdf', None)  # 第六～八版沒有 SDF 手臂
    try:
        b = Builder(atlas_white=(0.5, 0.5))
        b.sphere('torso', 0.31, (0, 0, 0.4), SKIN, 'body', scale=(1.05, 0.95, 1.02), seg=22, rings=15)
        b.sphere('neck', 0.13, (0, 0, 0.64), SKIN, 'body', seg=10, rings=6)
        piv = {}
        for sx, bone in ((-1, 'armL'), (1, 'armR')):
            piv[bone] = B['build_arm'](b, sx, bone, 'kappa', SKIN, SKIN)[0]
        if mode == 'v9':
            fuse.fuse(b, {'torso', 'neck', 'arm'}, 'body', tris=B['FUSE_TRIS']['kappa'], sdf=B['sdf_body']('kappa'), **B['fuse_bands']('kappa'))
        elif mode == 'v8':
            B['shoulder_hull'](b, 'kappa', {'torso'}, SKIN)
            fuse.fuse(b, {'torso', 'neck', 'shoulder', 'arm', 'slope'}, 'body', voxel=0.007, tris=B['FUSE_TRIS']['kappa'], snap=B['fuse_snap']('kappa'), **B['fuse_bands']('kappa'))
        elif mode == 'v7':
            fuse.fuse(b, {'torso', 'neck', 'shoulder', 'arm'}, 'body', voxel=0.007, tris=B['FUSE_TRIS']['kappa'], snap=B['fuse_snap']('kappa'), **B['fuse_bands']('kappa'))
        elif mode == 'v6':
            fuse.fuse(b, {'torso', 'neck', 'shoulder', 'arm', 'palm'}, 'body', voxel=0.007, tris=B['FUSE_TRIS']['kappa'], pin={'palm'}, **B['fuse_bands']('kappa'))
        names = joints.tag(b.parts)
        ob = b.join('Body')
        arm = lib.make_armature('R', {'root': ((0, 0, 0), (0, 0, 0.1), None), 'body': ((0, 0, 0.12), (0, 0, 0.6), 'root'),
                                      **{k: (tuple(v), tuple(v + Vector((0, 0, 0.18))), 'body') for k, v in piv.items()}})
        lib.bind(ob, arm)
        lib.make_action(arm, 'walk', 16, {'armL': {1: {'rot': (-0.5, 0, 0)}, 9: {'rot': (0.5, 0, 0)}, 17: {'rot': (-0.5, 0, 0)}},
                                          'armR': {1: {'rot': (0.5, 0, 0)}, 9: {'rot': (-0.5, 0, 0)}, 17: {'rot': (0.5, 0, 0)}}})
        fused_names = ['body'] if mode != 'parts' else ['torso', 'neck', 'shoulder', 'arm', 'palm']
        spec = B['fused_spec']('kappa', fused_names, [], hand_parts=['palm'] if mode in ('v7', 'v8', 'v9') else [], hand_smooth=True, front_check=True, shoulder_check=True, neck_x=0.13, flat_check=True)
        spec['hips'] = []
        return ob, arm, spec, names
    finally:
        A.clear()
        A.update(saved)


p, rows = joints.audit_fused(*fused_body('v9'))
print('SDF 平滑聯集（第九版）：', [(r['關節'], r.get('手腕／手掌'), r.get('正面下垂角'), r.get('正面寬度（公分）'), r.get('肩線最長平台（公分）'), r.get('肩線凸包（度）'), r.get('最平的格子（度）'), r.get('擺手／動畫自交（比靜止多）'), r.get('翻面')) for r in rows], '→', '通過' if not p else p)
ok = ok and not p
p, rows = joints.audit_fused(*fused_body('v8'))
print('第八版（凸包填肩）：', [(r['關節'], r.get('最平的格子（度）'), r.get('平面格子')) for r in rows])
hit = any('是平面' in x for x in p)
print(f'   {"✓ 抓到" if hit else "✗ 沒抓到"}：肩膀的大片平面')
ok = ok and hit

p, rows = joints.audit_fused(*fused_body('v7'))
print('第七版（肩膀是水平平台）：', [(r['關節'], r.get('肩線最長平台（公分）'), r.get('肩線凸包（度）')) for r in rows])
hit = any('像墊肩的平台' in x for x in p)
print(f'   {"✓ 抓到" if hit else "✗ 沒抓到"}：肩膀的水平平台')
ok = ok and hit
p, rows = joints.audit_fused(*fused_body('v6'))
print('第六版（手融進去、下垂 36°）：', [(r['關節'], r.get('手掌橢球偏差（公釐）'), r.get('正面下垂角')) for r in rows])
for want in ('手掌表面不平滑', '正面看手臂往外張'):
    hit = any(want in x for x in p)
    print(f'   {"✓ 抓到" if hit else "✗ 沒抓到"}：{want}')
    ok = ok and hit
p, rows = joints.audit_fused(*fused_body('parts'))
print('零件拼接（第五版的做法）：', [(r['關節'], r.get('靜止自交')) for r in rows])
hit = any('靜止時肩膀一帶就有' in x for x in p)
print(f'   {"✓ 抓到" if hit else "✗ 沒抓到"}：零件插在身體裡（不是一體網格）')
ok = ok and hit

# ── ⑬ 正面看得到手臂（第十版，只套用赤鬼）：第九版（手臂直的、腰布寬）要抓到「讀不出是一根手臂」「腰布比軀幹寬」；第十版要過 ──
V9_ONI = {'sh': (0.395, -0.01, 0.45), 'hang': 22.0, 'palm': 0.098, 'palm_start': 0.09, 'sdf': {'phi': 65, 'inset': 1.0, 'r1': 0.11, 'r2': 0.072, 'free': 0.0}}


def oni_body(mode):
    lib.reset()
    A = B['ARMS']['oni']
    saved = {k: (dict(v) if isinstance(v, dict) else v) for k, v in A.items()}
    if mode == 'v9':
        A.update(V9_ONI)
    try:
        b = Builder(atlas_white=(0.5, 0.5))
        b.sphere('torso', 0.33, (0, 0, 0.42), SKIN, 'body', scale=(1.12, 0.96, 1.02), seg=22, rings=16)
        b.sphere('chest', 0.24, (0, -0.11, 0.48), SKIN, 'body', scale=(1.0, 0.7, 0.8), seg=14, rings=10)
        b.sphere('neck', 0.14, (0, 0, 0.66), SKIN, 'body', seg=10, rings=6)
        b.sphere('cloth', 0.335, (0, 0, 0.3), SKIN, 'body', scale=(1.14 if mode == 'v9' else B['ONI_CLOTH_SX'], 1.0, 0.52), seg=22, rings=10)
        b.torus('obi', 0.335, 0.026, (0, 0, 0.45), SKIN, 'body', seg=20, tube=4, scale=(1.1, 0.97, 1))
        piv = {}
        for sx, bone in ((-1, 'armL'), (1, 'armR')):
            piv[bone] = B['build_arm'](b, sx, bone, 'oni', SKIN, SKIN)[0]
        fuse.fuse(b, {'torso', 'chest', 'neck', 'arm'}, 'body', tris=B['FUSE_TRIS']['oni'], sdf=B['sdf_body']('oni'), **B['fuse_bands']('oni'))
        names = joints.tag(b.parts)
        ob = b.join('Body')
        arm = lib.make_armature('R', {'root': ((0, 0, 0), (0, 0, 0.1), None), 'body': ((0, 0, 0.12), (0, 0, 0.6), 'root'),
                                      **{k: (tuple(v), tuple(v + Vector((0, 0, 0.18))), 'body') for k, v in piv.items()}})
        lib.bind(ob, arm)
        spec = B['fused_spec']('oni', ['body'], [], hand_parts=['palm'], gap_check=True, gap_parts=('cloth', 'obi'), cloth_part='cloth')
        spec['hips'] = []
        return ob, arm, spec, names
    finally:
        A.clear()
        A.update(saved)


for mode, want_fail in (('v10', False), ('v9', True)):
    p, rows = joints.audit_fused(*oni_body(mode))
    gp = [x for x in p if '讀不出是一根手臂' in x or '腰布正面比' in x]
    print(f'赤鬼 {mode}：', [(r['關節'], r.get('前臂和身體的空隙（公分）'), r.get('腰布比軀幹寬（公分）')) for r in rows], gp)
    if want_fail:
        for want in ('讀不出是一根手臂', '腰布正面比'):
            hit = any(want in x for x in p)
            print(f'   {"✓ 抓到" if hit else "✗ 沒抓到"}：{want}')
            ok = ok and hit
    else:
        ok = ok and not gp
print('稽核自我測試：', '✓ 通過' if ok else '✗ 不通過')
sys.exit(0 if ok else 1)
