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

# ── 關節稽核・零件版（docs/29 4e，D109）：從肩膀長出來的手臂要過；腰側橫插一截管子＋一顆球的手臂（main 上 v102 的做法）要被抓到 ──
import math  # noqa: E402
from mathutils import Vector  # noqa: E402
import joints  # noqa: E402

SPEC = {'torso': ['torso'], 'arms': [{'name': n, 'bone': bn, 'cap': ['cap'], 'upper': ['upper'], 'wrist': ['wrist'], 'palm': ['palm']}
                                      for n, bn in (('左肩', 'armL'), ('右肩', 'armR'))], 'hips': []}


def body(good):
    lib.reset()
    b = Builder()
    b.sphere('torso', 0.2, (0, 0, 0.32), SKIN, 'body', seg=24, rings=16)
    piv = {}
    for sx, bone in ((-1, 'armL'), (1, 'armR')):
        if good:
            sh = Vector((sx * 0.2, 0, 0.46))  # 軀幹最上面 25%（0.42～0.52）
            dr = Vector((sx * math.sin(math.radians(28)), -0.05, -math.cos(math.radians(28)))).normalized()
            b.sphere('cap', 0.06, tuple(sh), SKIN, bone, seg=12, rings=8)
            ln, pl = 0.13, 0.21
        else:
            sh = Vector((sx * 0.17, 0, 0.33))  # 腰側、水平橫伸、沒有肩頭、沒有手腕、手掌貼身體
            dr = Vector((sx, 0, -0.25)).normalized()
            ln, pl = 0.1, 0.09
        piv[bone] = sh
        a0, a1 = sh + dr * (0.03 if good else 0.0), sh + dr * ln
        rot = tuple(Vector((0, 0, 1)).rotation_difference(dr).to_euler())
        b.cone('upper', 0.05, 0.05, (a1 - a0).length, tuple((a0 + a1) / 2), SKIN, bone, rot=rot, seg=10)
        if good:
            w0, w1 = a1 - dr * 0.01, a1 + dr * 0.04
            b.cone('wrist', 0.025, 0.025, (w1 - w0).length, tuple((w0 + w1) / 2), SKIN, bone, rot=rot, seg=8)
        b.sphere('palm', 0.045 if good else 0.06, tuple(sh + dr * pl), SKIN, bone, seg=10, rings=7)
    names = joints.tag(b.parts)
    ob = b.join('Body')
    arm = lib.make_armature('R', {'root': ((0, 0, 0), (0, 0, 0.1), None), 'body': ((0, 0, 0.12), (0, 0, 0.5), 'root'),
                                  **{k: (tuple(v), tuple(v + Vector((0, 0, 0.18))), 'body') for k, v in piv.items()}})
    lib.bind(ob, arm)
    lib.make_action(arm, 'walk', 16, {'armL': {1: {'rot': (-0.5, 0, 0)}, 9: {'rot': (0.5, 0, 0)}, 17: {'rot': (-0.5, 0, 0)}},
                                      'armR': {1: {'rot': (0.5, 0, 0)}, 9: {'rot': (-0.5, 0, 0)}, 17: {'rot': (0.5, 0, 0)}}})
    return ob, arm, SPEC, names


p, rows = joints.audit_joints(*body(True))
print('從肩膀長出來的手臂：', [(r['關節'], r.get('下垂角'), r.get('肩頭')) for r in rows], '→', '通過' if not p else p)
ok = ok and not p
p, rows = joints.audit_joints(*body(False))
print('腰側橫插的手臂：', [(r['關節'], r.get('下垂角'), r.get('手掌離軀幹')) for r in rows])
for want in ('不在軀幹最上面', '沒有肩頭', '往外橫伸', '沒有手腕', '手掌貼在身體上', '靜止時就穿進軀幹'):
    hit = any(want in x for x in p)
    print(f'   {"✓ 抓到" if hit else "✗ 沒抓到"}：{want}')
    ok = ok and hit
print('稽核自我測試：', '✓ 通過' if ok else '✗ 不通過')
sys.exit(0 if ok else 1)
