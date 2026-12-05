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

# ── 關節稽核（docs/29 4e）：一整塊的身體要過；零件拼接（球插在身體上、整塊綁一根骨頭）四項要被抓到 ──
import math  # noqa: E402
import joints  # noqa: E402
import sdfbody  # noqa: E402
import clay  # noqa: E402

BONES = ['body', 'armL', 'armR']
J = [('左肩', 'body', 'armL'), ('右肩', 'body', 'armR')]


def rig(ob):
    arm = lib.make_armature('R', {'root': ((0, 0, 0), (0, 0, 0.1), None), 'body': ((0, 0, 0.12), (0, 0, 0.5), 'root'),
                                  'armL': ((-0.13, 0, 0.42), (-0.13, 0, 0.6), 'body'), 'armR': ((0.13, 0, 0.42), (0.13, 0, 0.6), 'body')})
    lib.bind(ob, arm)
    lib.make_action(arm, 'walk', 16, {'armL': {1: {'rot': (-0.5, 0, 0)}, 9: {'rot': (0.5, 0, 0)}, 17: {'rot': (-0.5, 0, 0)}},
                                      'armR': {1: {'rot': (0.5, 0, 0)}, 9: {'rot': (-0.5, 0, 0)}, 17: {'rot': (0.5, 0, 0)}}})
    return arm


def good_body():
    lib.reset()
    B = sdfbody.Body()
    B.ellipsoid((0, 0, 0.32), (0.2, 0.175, 0.2), 'body', 'torso', 0.0)
    for sx, s in ((-1, 'L'), (1, 'R')):
        B.capsule((sx * 0.12, 0, 0.44), (sx * 0.3, -0.03, 0.33), 0.068, 0.066, 'arm' + s, 'arm', 0.1)
    ob = clay.build(B, 'Body', (-0.45, -0.3, 0.05), (0.45, 0.3, 0.6), 0.01, BONES, 1600, iters=40)
    return ob, rig(ob)


def bad_body():
    lib.reset()
    b = Builder()
    b.sphere('torso', 0.2, (0, 0, 0.32), SKIN, 'body', seg=24, rings=16)
    for sx, s in ((-1, 'L'), (1, 'R')):
        b.cone('arm', 0.066, 0.066, 0.26, (sx * 0.22, -0.015, 0.385), SKIN, 'arm' + s, rot=(0, sx * math.radians(-58), 0), seg=12)
    ob = b.join('Body')
    return ob, rig(ob)


p, rows = joints.audit_joints(*good_body(), J)
print('一整塊的身體：', [(r['關節'], r['網格島數'], r['夾角最大'], r['面積比最小']) for r in rows], '→', '通過' if not p else p)
ok = ok and not p
p, rows = joints.audit_joints(*bad_body(), J)
print('零件拼接的身體：', [(r['關節'], r['網格島數'], r['夾角最大']) for r in rows])
for want in ('沒有過渡權重', '折線'):
    hit = any(want in x for x in p)
    print(f'   {"✓ 抓到" if hit else "✗ 沒抓到"}：{want}')
    ok = ok and hit
print('稽核自我測試：', '✓ 通過' if ok else '✗ 不通過')
sys.exit(0 if ok else 1)
