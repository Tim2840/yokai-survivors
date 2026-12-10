"""Blender 試作（docs/26）：用腳本建「提燈小僧」（帶骨架與走路、待機動畫）與「鳥居」，匯出 .glb。
用法：python3 tools/blender/build.py <裝了 bpy 的資料夾> <輸出資料夾>
（bpy 的安裝：pip install --target <資料夾> bpy；不進版本庫。）"""
import sys
import math

sys.path.insert(0, sys.argv[1])
OUT = sys.argv[2]
# 接縫檢查用的零件分類版模型（不進遊戲、不進版本庫）
import os  # noqa: E402
IDS = os.environ.get('IDS_DIR') or os.path.normpath(os.path.join(OUT, '..', '..', '..', 'screenshots', 'ids'))
sys.path.insert(0, __file__.rsplit('/', 1)[0])

import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector, Euler  # noqa: E402
import lib  # noqa: E402
import audit  # noqa: E402
import atlas  # noqa: E402
import paint_atlas  # noqa: E402
import bake  # noqa: E402  接縫的 AO、臉的陰影層次（docs/37 7.9）
import joints  # noqa: E402  關節稽核・零件版（docs/29 4e，D109）
import fuse  # noqa: E402  一體網格（D109 第六版：軀幹＋手臂＋手掌融成一塊）
import humans_jp  # noqa: E402  人類敵人的古代日本造型（docs/37 7.8）
from lib import Builder  # noqa: E402
from atlas import CHOCHIN as CA, rect_uv  # noqa: E402

# 顏色（和 src/art/palette.ts 對齊）
ROBE = '#3b52a8'
ROBE_SHADE = '#27387f'
SASH = '#f08a3c'
SKIN = '#ffd8bd'
BLUSH = '#ff7f7a'
STRAW = '#f2bd5a'
STRAW_DARK = '#c98f34'
RED = '#e4503f'
DARK = '#2b2530'
WHITE = '#ffffff'
WOOD = '#8a5a34'
BAMBOO = '#9aa860'
LAMP = '#ffcf7a'
VERMILION = '#f0361f'
STONE = '#9a9488'
ROPE = '#e6d6a8'
HAIR = '#5a3b33'
HEM = '#f3f0ff'
GOLD = '#f2c14e'
FLAME = '#ff9a3c'
INK = '#3a2438'


def rod(b, name, p1, p2, r1, r2, color, bone, seg=10):
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
    return b.cone(name, r1, r2, d.length, tuple((p1 + p2) / 2), color, bone, rot=tuple(rot), seg=seg)


# ── 頭的幾何（D88 第四版）：五官位置用橢球公式算在表面上，不憑感覺 ──
HC_Z = 0.94
HR = 0.36
HS = (1.1, 0.98, 0.96)


def head_y(x, z):
    """頭（橢球）表面在 (x, z) 處的 y（臉朝 -Y，所以是負的）"""
    t = 1 - (x / (HR * HS[0])) ** 2 - ((z - HC_Z) / (HR * HS[2])) ** 2
    return -HS[1] * HR * math.sqrt(max(t, 0.0))


def head_tilt(x, z):
    """表面法線的傾角（繞 X、Z 軸的弧度）：貼在表面上的五官依它轉，才不會在臉頰兩側翹出來"""
    a, b, c = HR * HS[0], HR * HS[1], HR * HS[2]
    y = head_y(x, z)
    nx, nz, ny = x / a ** 2, (z - HC_Z) / c ** 2, y / b ** 2
    return -math.atan2(nz, -ny), math.atan2(nx, -ny)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def hairline(x, y):
    """髮際線高度：前面是瀏海（中間微微分開、兩側垂下、有兩個瀏海尖），側面在耳朵上方，後面一路到後頸。頭髮是一整片，所以瀏海和後腦自然連在一起"""
    f = smooth((-y + 0.02) / 0.32)
    ax = abs(x)
    front = 1.05 - 0.08 * smooth(ax / 0.30) + 0.025 * (1 - smooth(ax / 0.07)) - 0.04 * math.exp(-(((ax - 0.17) / 0.05) ** 2))
    back = 0.72
    h = back + (front - back) * f
    # 耳朵上方：髮際線平滑地抬到 0.97（用平滑權重，不是硬切換，不然耳邊會有階梯）
    # 前緣從臉側就開始（y = -0.36），不然耳朵前面會先掉下去再抬起來，形成一個缺口（轉檯圖左側那一格抓到的）
    e = smooth((ax - 0.24) / 0.1) * smooth((y + 0.36) / 0.1) * smooth((0.28 - y) / 0.1)
    return h + (max(h, 0.97) - h) * e


def use_head(cz, r, sc):
    """切換「目前的頭」（head_y、head_tilt、hair_shell 都讀這組）：玩家角色的頭與敵人的頭大小不同"""
    global HC_Z, HR, HS
    HC_Z, HR, HS = cz, r, sc


def hair_shell(b, name, line=None, color=None, seg=(56, 36), grow=1.045):
    """貼著頭骨的一整片頭髮外殼：一顆比頭略大的橢球，低於髮際線的頂點沿球面收到髮際線上"""
    line = line or hairline
    r = HR * grow  # 低面數時頭的稜角會刺穿頭髮，要放大一點（稽核會抓）
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg[0], v_segments=seg[1], radius=r)
    def is_low(v):
        return HC_Z + v.co.z * HS[2] < line(v.co.x * HS[0], v.co.y * HS[1])

    # 整面都低於髮際線的面刪掉（不然下半球會攤開蓋在臉上）；留下的面裡低於髮際線的邊界點，沿球面貼到髮際線上
    dead = [f for f in bm.faces if all(is_low(v) for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    for v in list(bm.verts):
        if not v.link_faces:
            bm.verts.remove(v)
    for v in bm.verts:
        if is_low(v):
            H = line(v.co.x * HS[0], v.co.y * HS[1])
            zl = (H - HC_Z) / HS[2]
            den = math.sqrt(max(r * r - v.co.z ** 2, 1e-9))
            k = math.sqrt(max(r * r - zl * zl, 0.0)) / den
            v.co.x *= k
            v.co.y *= k
            v.co.z = zl
    return b._finish(bm, name, color or HAIR, 'head', (0, 0, HC_Z), (0, 0, 0), HS)


def decal(b, name, cx, cz, w, h, rect, bone='head', lift=0.0015, n=(6, 6)):
    """畫出來的五官（docs/37）：從頭的表面切下一小片（貼著曲面、往外浮 lift 公尺），貼上貼圖集裡 rect 那一格。
    做成有厚度的薄殼（背面在頭皮裡面 6 公釐）：和頭相交，稽核的「五官貼在臉上」「懸空零件」照樣量得到；
    零件的外框 = 貼圖那一格的範圍，所以稽核量到的眼寬、眼距、嘴的高度就是畫出來的位置。"""
    bm = bmesh.new()
    nx, nz = n

    def surf(x, z, off):
        y = head_y(x, z)
        a, bb, c = HR * HS[0], HR * HS[1], HR * HS[2]
        nv = Vector((x / a ** 2, y / bb ** 2, (z - HC_Z) / c ** 2)).normalized()
        return Vector((x, y, z)) + nv * off

    grids = []
    for off in (lift, -0.006):
        g = []
        for j in range(nz + 1):
            row = []
            for i in range(nx + 1):
                x = cx - w / 2 + w * i / nx
                z = cz - h / 2 + h * j / nz
                row.append(bm.verts.new(surf(x, z, off)))
            g.append(row)
        grids.append(g)
    front, back = grids
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((front[j][i], front[j + 1][i], front[j + 1][i + 1], front[j][i + 1]))
            bm.faces.new((back[j][i], back[j][i + 1], back[j + 1][i + 1], back[j + 1][i]))
    edge = [front[0][i] for i in range(nx + 1)] + [front[j][nx] for j in range(1, nz + 1)] + [front[nz][i] for i in range(nx - 1, -1, -1)] + [front[j][0] for j in range(nz - 1, 0, -1)]
    edgeb = [back[0][i] for i in range(nx + 1)] + [back[j][nx] for j in range(1, nz + 1)] + [back[nz][i] for i in range(nx - 1, -1, -1)] + [back[j][0] for j in range(nz - 1, 0, -1)]
    for k in range(len(edge)):
        a, c = edge[k], edge[(k + 1) % len(edge)]
        bm.faces.new((a, c, edgeb[(k + 1) % len(edge)], edgeb[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b.uv(('fn', lambda co: rect_uv(rect, (co.x - (cx - w / 2)) / w, 1 - (co.z - (cz - h / 2)) / h)))
    ob = b._finish(bm, name, WHITE, bone)
    # 法線照抄頭的（頭的法線是在粗網格上內插的，和真正的橢球法線有一點差）：不抄的話，卡通著色的明暗在貼片上和旁邊的臉不一樣，
    # 深色皮膚（河童、赤鬼）會看到一個方框（第二批轉檯圖抓到的）
    head = next((p for p in b.parts if p.name.split('.')[0] == 'head'), None)
    if head is not None:
        m = ob.modifiers.new('nrm', 'DATA_TRANSFER')
        m.object = head
        m.use_loop_data = True
        m.data_types_loops = {'CUSTOM_NORMAL'}
        m.loop_mapping = 'POLYINTERP_NEAREST'
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


# 稽核用：哪些零件是頭、頭髮、眼睛、嘴（名稱是 Builder 零件名，不含 .001 這種流水號）
# 畫出來的眼睛：中心、貼片大小（貼片 = 貼圖那一格，畫的眼睛約佔 84% 寬、80% 高）
EYE_X, EYE_Z, EYE_W, EYE_H = 0.14, 0.862, 0.145, 0.235
# 頭髮的頂點色比 HAIR 亮一點：貼圖（髮束線條＋天使環）平均約 0.83，乘上去之後整體亮度和以前差不多
HAIR_TEX = '#6a463c'
# max_tris：玩家角色每一階 ≤ 8000 三角形（主 session 2026-12-04；docs/37 以前寫的 5727 是「面」，實際三角形是 11,276——稽核改量三角形，含發光網格）
PLAYER_MAX_TRIS = 10000  # D109 第六版（主 session 2026-12-10）：8000 → 10000；整個畫面約 18 萬面，角色多 2000 面沒有影響；多的給頭（32×24）、提燈小僧的袖子、赤鬼手臂外緣
# 關節稽核・零件版（docs/29 4e，D109）：每隻的軀幹零件、肩（肩頭／上臂／手腕／手掌）、胯（腿的零件）
def joint_spec(torso, cap, upper, wrist, palm, legs, head=('head',), seam_torso=None, cloth=(), hang_max=40.0):
    return {'torso': torso, 'head': list(head), 'seam_torso': list(seam_torso or torso[:1]),
            'arms': [{'name': n, 'bone': b, 'cap': cap, 'upper': upper, 'wrist': wrist, 'palm': palm, 'cloth': list(cloth), 'hang_max': hang_max} for n, b in (('左肩', 'armL'), ('右肩', 'armR'))],
            'hips': [{'name': n, 'bone': b, 'parts': legs} for n, b in (('左胯', 'legL'), ('右胯', 'legR'))]}


# 暫不擋匯出的模型（寫原因）：照樣量、印紅字。只准是空的——tests/unit/jointsAudit.test.ts 守著
CHOCHIN_SPEC = {'hat': {'hat': ['hat'], 'hair': ['hair'], 'ears': ['ear']}, 'head': ['head'], 'hair': ['hair'], 'eyes': ['eye'], 'mouth': ['mouth'], 'loose_ok': ['halo', 'haloflame', 'minilamp', 'minicap'], 'max_tris': PLAYER_MAX_TRIS}


# ── 手臂（D109，三隻共用的做法；使用者：「手臂跟手掌部分直接連接身體顯得有些怪異」「肩膀太高像在聳肩、像兩個分開的零件、手臂和手掌像斷開」）──
# 第三版：肩的轉軸在胸口上緣（頭下緣往下約軀幹高度的 20%），轉軸稍微埋在軀幹表面下；
# 肩頭是大而扁的橢球（往外薄、上下前後寬），6～9 成嵌進軀幹，從軀幹順勢往外的一道斜線，和軀幹同色；
# 手臂是一條連續漸細的管子（旋轉體，肩 → 上臂 → 手腕一路變細，不是幾段圓柱拼起來）；手掌包住手腕末端（手腕插進手掌裡），手腕約手掌的 8 成粗。
# 每隻一組數字：sh 轉軸（右邊；左邊 x 取負）、hang 往外張的角度、fwd 往前、cap 肩頭（往外, 前後, 上下 的半徑）、
# tube [(離轉軸, 半徑)…] 手臂的外形、palm 手掌半徑、sleeve 袖子在哪裡結束（None＝光著手臂；提燈小僧：袖子到這裡，之後是手腕）
ARMS = {
    # 提燈小僧的僧衣是下寬的吊鐘：轉軸放在僧衣表面外一點、肩頭往內收（cap_in）深深嵌進去，袖子細一點，不然垂下的袖子內側會一路貼進僧衣
    # D109 第五版（使用者授權：袖子像一根獨立的筒）：和服的寬袖——袖子從肩膀連著衣身往外下垂、越往袖口越寬，
    # 袖子下面垂著一個袋（sode）；袖口往內收一圈（像布反摺），手腕從裡面伸出來。袖子是配件（和僧衣同一塊布），接縫檢查量手腕↔手掌
    'chochin': {'sh': (0.322, -0.01, 0.5), 'hang': 44.0, 'fwd': 0.05, 'cap': (0.05, 0.11, 0.105), 'cap_in': 0.044, 'cap_dz': 0.012, 'cap_tilt': 0.9,
                # D109 第六版：衣身＋肩頭＋袖子＋袖袋融成一塊（fuse）；袖子從肩膀往下越來越寬、袖袋垂得比手腕低（正面看得到）；
                # 手是一個旋轉體的連指手套（hand：手腕 → 拳頭 → 圓頂），從袖口伸出來
                'root': [(-0.058, 0.005), (-0.04, 0.058), (-0.01, 0.078)],
                'tube': [(0.03, 0.072), (0.08, 0.078), (0.12, 0.088), (0.155, 0.098), (0.18, 0.103), (0.19, 0.095), (0.192, 0.06)],
                'sleeve': 0.186, 'cuff_r': 0.1, 'sleeve_bag': {'at': 0.12, 'drop': 0.14, 'out': 0.05, 'r': (0.05, 0.1, 0.13), 'seg': (12, 9)},
                'hand': [(0.15, 0.04), (0.2, 0.042), (0.209, 0.046), (0.215, 0.048), (0.235, 0.056), (0.26, 0.06), (0.285, 0.056), (0.302, 0.042), (0.312, 0.022), (0.316, 0.004)],
                'hand_center': 0.26, 'hand_seg': 12, 'palm': 0.06, 'palm_start': 0.215,
                'seg': 16, 'cap_seg': (10, 8), 'cuff_seg': 16,
                # 袖口滾邊（相對 sleeve 的位置 dt、半徑 r，一圈封閉的截面）：外緣比袖子寬 1 公分、沿袖子方向厚 2.2 公分、往內包到手腕外 1.5 公分
                'cuff_band': [(-0.014, 0.1), (-0.013, 0.112), (0.001, 0.115), (0.008, 0.106), (0.008, 0.074), (0.0, 0.064), (-0.007, 0.08), (-0.014, 0.1)]},
    # D109 第五版（同赤鬼）：上臂根部半徑約軀幹半徑的 36%（0.117 ÷ 0.3255）、轉軸 → 手掌中心 0.213 → 0.173（短 19%）、肩點 0.45、手掌放大
    'kappa': {'sh': (0.345, -0.01, 0.45), 'hang': 22, 'fwd': 0.22, 'cap': (0.05, 0.095, 0.1), 'cap_in': 0.055,
              'root': [(-0.075, 0.005), (-0.072, 0.037), (-0.065, 0.061), (-0.055, 0.081), (-0.043, 0.096), (-0.03, 0.107), (-0.015, 0.114), (-0.003, 0.117)],
              'tube': [(0.013, 0.11), (0.03, 0.098), (0.045, 0.086), (0.06, 0.076), (0.075, 0.066), (0.09, 0.06), (0.11, 0.054)],
              'tip': [(0.125, 0.05), (0.14, 0.032), (0.152, 0.005)], 'palm_start': 0.078, 'palm': 0.086,
              'seg': 16, 'cap_seg': (14, 8), 'palm_seg': (24, 16), 'mitten': (1.0, 0.92, 1.18),
              'thumb': {'in': 0.6, 'up': 0.15, 'amp': 0.16, 'sigma': 0.5}, 'grip_c': 0.072,
              'sdf': {'phi': 65, 'inset': 1.0, 'r1': 0.105, 'r2': 0.066}},
    # 赤鬼（D109 第四版樣張，使用者：「手臂還是跟身體分離」）：手臂根部往外擴成喇叭狀（root：從軀幹裡的圓頂一路張開到轉軸，切線接上軀幹）、
    # 末端也是圓頂（tip，藏在手掌裡）；肩頭、手臂根部抄軀幹的法線、手掌靠手腕那段抄手臂的法線（nrm），交界的明暗連續；段數加到看不出稜角
    # D109 第五版（使用者授權：手臂太細、像一根管子掛在身側）：玩偶的肥短手臂——上臂根部半徑約軀幹半徑的 36%（0.135 ÷ 0.37）、
    # 整條縮短約 16%（轉軸 → 手掌中心 0.234 → 0.196）、肩點降到脖子以下（0.45）、往外再拉寬；手掌跟著放大（手腕／手掌 ≈ 0.82）
    'oni': {'sh': (0.44, -0.01, 0.42), 'hang': 24.5, 'fwd': 0.2, 'cap': (0.055, 0.11, 0.12), 'cap_in': 0.06,
            'root': [(-0.09, 0.006), (-0.086, 0.045), (-0.078, 0.075), (-0.066, 0.1), (-0.052, 0.118), (-0.036, 0.132), (-0.018, 0.141), (-0.004, 0.145)],
            'tube': [(0.015, 0.136), (0.035, 0.124), (0.05, 0.111), (0.064, 0.098), (0.077, 0.086), (0.09, 0.075), (0.13, 0.064)],
            'tip': [(0.15, 0.06), (0.165, 0.04), (0.175, 0.006)], 'palm_start': 0.14,
            'palm': 0.092, 'seg': 16, 'cap_seg': (14, 8), 'palm_seg': (24, 16), 'mitten': (1.0, 0.92, 1.18),
            'thumb': {'in': 0.6, 'up': 0.15, 'amp': 0.16, 'sigma': 0.5}, 'grip_c': 0.085,
            'sdf': {'phi': 55, 'inset': 1.0, 'r1': 0.11, 'r2': 0.072, 'elbow': True, 'rE': 0.07, 'k_elbow': 0.015, 'free': 0.0}},
}
FUSED_NAMES = {'body', 'robebody'}


def fused_spec(key, fused_names, legs, hand_parts=(), hang_max=40.0, arm_from_hands=False, arm_src=('arm', 'palm'), seam_cloth=(), cloth_parts=(), hand_smooth=False, front_check=False, shoulder_check=False, neck_x=0.0, flat_check=False, gap_check=False, gap_parts=(), cloth_part=None):
    """一體網格版關節稽核的規格（joints.run_fused）"""
    arms = []
    for n, bone, sx in (('左肩', 'armL', -1), ('右肩', 'armR', 1)):
        sh, dr = arm_dir(sx, key)
        A = ARMS[key]
        arm_ = {'name': n, 'bone': bone, 'palm_center': tuple(sh + dr * palm_at(key)), 'palm_start': A['palm_start'], 'hang_max': hang_max}
        if A.get('sdf'):  # 第九版：形狀量測沿手臂幾何的軸線（根部 a0 → 手掌中心），手掌從手腕 w0 開始
            a0, w0, _, _ = sdf_arm(sx, key)
            el = sdf_elbow(sx, key)
            if el:  # 第十版：形狀量測沿前臂（轉軸 → 手腕）
                a0 = el[0]
            arm_['m_from'] = tuple(a0)
            arm_['m_dir'] = tuple((w0 - a0).normalized())
            arm_['m_ps'] = (w0 - a0).length
            arm_['hand_dir'] = tuple(dr)
            arm_['m_free'] = A['sdf'].get('free', 0.45)
        arms.append(arm_)
    return {'fused': list(fused_names), 'hand_parts': list(hand_parts), 'arm_from_hands': arm_from_hands, 'arm_src': list(arm_src), 'seam_cloth': list(seam_cloth), 'cloth_parts': list(cloth_parts), 'hand_smooth': hand_smooth, 'front_check': front_check, 'shoulder_check': shoulder_check, 'neck_x': neck_x, 'flat_check': flat_check, 'gap_check': gap_check, 'gap_parts': list(gap_parts), 'cloth_part': cloth_part, 'arms': arms,
            'head_bottom': HC_Z - HR * HS[2], 'hips': [{'name': n, 'bone': b, 'parts': legs} for n, b in (('左胯', 'legL'), ('右胯', 'legR'))]}  # fuse.fuse() 產生的一體網格的零件名
FUSE_TRIS = {'oni': 2950, 'kappa': 2500, 'chochin': 1250}  # 一體網格減面後的三角形預算（D109 第六版）
# 肩膀骨頭權重的漸變帶（D109 第六版）：r ＝ 轉軸周圍多大範圍、iters ＝ 沿網格擴散幾次、off ＝ 中心從轉軸往外（x）／往上（z）挪多少
FUSE_BAND = {'oni': {'r': 0.28, 'iters': 400, 'off': (0, 0), 'top': 0.11, 'blur': 0.025},
             'kappa': {'r': 0.24, 'iters': 400, 'off': (0, 0), 'top': 0.1, 'blur': 0.022},
             'chochin': {'r': 0.3, 'iters': 400, 'off': (0, 0), 'top': 0.1, 'blur': 0.022}}


FUSE_SMOOTH = {'oni': {'smooth': (0.5, 12), 'relax': (0.3, 4)}, 'kappa': {'smooth': (0.5, 12), 'relax': (0.3, 4)}, 'chochin': {'smooth': (0.5, 10), 'relax': (0.3, 4)}}  # 體素重建後的平滑、減面後的鬆弛


K_CUC_SHIFT = 0.03     # 胡瓜中心從拳頭中心沿胡瓜往上挪（上面露多一點）
K_CUC_HOLE = 0.0395    # 拳頭兩端開口的半徑：比胡瓜在那裡的粗細（約 4.1 公分）小一點，開口的邊壓在胡瓜表面上
ONI_CLOTH_SX = 1.02  # 虎皮腰布的寬（第十版：1.14 時比同高度的軀幹寬 4.4 公分，正面把前臂蓋住）
ONI_CLUB_TOP = Vector((0.62, 0.46, 1.18))
ONI_GRIP_HOLE = 0.054  # 金棒在拳頭那裡約 5.5 公分粗
SHOULDER_HULL = {'kappa': {'x_from': 0.14, 'z_off': 0.0, 't_max': 0.05}, 'oni': {'x_from': 0.15, 'z_off': 0.0, 't_max': 0.05}}  # 填肩凸包：軀幹取脖子側面以外、轉軸高度以上；上臂取根部 t_max 以內
FUSE_SNAP = {'kappa': (0.045, 0.085), 'oni': (0.05, 0.095)}  # 手臂沿轉軸多遠開始貼回原始曲面（t0 → t1 漸變）


def fuse_snap(key):
    t0, t1 = FUSE_SNAP[key]
    return [(arm_dir(sx, key)[0], arm_dir(sx, key)[1], t0, t1) for sx in (-1, 1)]


def fuse_bands(key):
    B = FUSE_BAND[key]
    ox, oz = B['off']
    return {**FUSE_SMOOTH[key], 'bands': [('body', bone, arm_dir(sx, key)[0] + Vector((sx * ox, 0, oz)), B['r']) for sx, bone in ((-1, 'armL'), (1, 'armR'))],
            'band_iters': B['iters'], 'blur': B.get('blur', 0.0),
            'top': [('body', bone, arm_dir(sx, key)[0], B['top']) for sx, bone in ((-1, 'armL'), (1, 'armR'))] if B.get('top') else ()}
WRIST_SKIN = {}  # D109 第四版：手腕和手掌同色（第三版的深一點膚色在接縫檢查量到 11.5 的跳變；手腕發白是法線的問題，已用法線轉移解決）


def arm_dir(sx, key='chochin'):
    """肩的轉軸、手臂方向（往外張 hang°、往前 fwd）"""
    A = ARMS[key]
    a = math.radians(A['hang'])
    return Vector((sx * A['sh'][0], A['sh'][1], A['sh'][2])), Vector((sx * math.sin(a), -A['fwd'], -math.cos(a))).normalized()


def arm_bone(sx, key):
    """手臂骨頭：頭在肩的轉軸、往上（繞 X 轉＝以肩膀為軸前後擺）"""
    h, _ = arm_dir(sx, key)
    return (tuple(h), tuple(h + Vector((0, 0, 0.2))), 'body')


def arm_end(key):
    """手臂（含手腕）末端離轉軸多遠"""
    A = ARMS[key]
    return (A.get('wrist') or A['tube'])[-1][0]


def palm_at(key):
    """手掌中心離轉軸多遠：手掌（沿手臂方向的半徑 1.1 × palm）包住手臂末端，重疊 1.15 × 手腕半徑"""
    A = ARMS[key]
    if 'hand_center' in A:  # 第六版：連指手套（旋轉體）的拳頭中心
        return A['hand_center']
    if 'palm_start' in A and 'mitten' in A:  # 第六版：連指手套沿手臂方向的半徑是 palm × mitten[2]，從 palm_start 開始
        return A['palm_start'] + A['palm'] * A['mitten'][2]
    if 'palm_start' in A:  # 第五版：直接指定手掌從哪裡開始（肥短手臂：手臂收細到手腕之後馬上接手掌）
        return A['palm_start'] + A['palm'] * 1.1
    rw = (A.get('wrist') or A['tube'])[-1][1]
    return arm_end(key) + A['palm'] * 1.1 - rw * 1.15


def transfer_normals(ob, src, weight):
    """ob 的法線照抄 src 最近那一點的法線（卡通著色的明暗在交界連續）；weight(局部座標) → 0～1：1＝完全抄、0＝保留自己的。
    做法和臉的貼片一樣（Data Transfer 的自訂法線），多一個頂點群組控制每個頂點抄多少；套用後刪掉群組（不匯出）"""
    vg = ob.vertex_groups.new(name='nrmw')
    for v in ob.data.vertices:
        w = max(0.0, min(1.0, weight(v.co)))
        if w > 0:
            vg.add([v.index], w, 'REPLACE')
    m = ob.modifiers.new('nrm', 'DATA_TRANSFER')
    m.object = src
    m.use_loop_data = True
    m.data_types_loops = {'CUSTOM_NORMAL'}
    m.loop_mapping = 'POLYINTERP_NEAREST'
    m.vertex_group = 'nrmw'
    m.mix_mode = 'REPLACE'
    m.mix_factor = 1.0
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=m.name)
    ob.vertex_groups.remove(ob.vertex_groups['nrmw'])  # 套用後舊的參照失效，用名字找


SDF_BODY = {
    # 第九版（主 session：SDF 平滑聯集）：軀幹（橢球）、脖子、（胸）＋兩條手臂（錐形膠囊），smooth-min 混合半徑 k
    'kappa': {'torso': ((0, 0, 0.4), (0.3255, 0.2945, 0.3162)), 'neck': ((0, 0, 0.64), 0.13), 'chest': None,
              'k': 0.025, 'k_neck': 0.03, 'h': 0.0045, 'lo': (-0.62, -0.42, 0.02), 'hi': (0.62, 0.38, 0.82)},
    'oni': {'torso': ((0, 0, 0.42), (0.3696, 0.3168, 0.3366)), 'neck': ((0, 0, 0.66), 0.14), 'chest': ((0, -0.11, 0.48), (0.24, 0.168, 0.192)),
            'k': 0.035, 'k_neck': 0.03, 'h': 0.0045, 'lo': (-0.66, -0.46, 0.02), 'hi': (0.66, 0.40, 0.84)},
}


def sdf_arm(sx, key):
    """錐形膠囊手臂：根部（a0，半徑 r1）在軀幹表面「往下斜 phi 度」那一點、往內縮 inset × r1；末端（w0，半徑 r2）在手腕
    （轉軸沿手臂方向 palm_start 處，手照第七版接在那裡）"""
    A = ARMS[key]['sdf']
    (cx, cy, cz), (ra, rb, rc) = SDF_BODY[key]['torso']
    phi = math.radians(A['phi'])
    best = None
    for i in range(2000):
        t = math.pi * i / 2000 * 0.5
        x, z = ra * math.sin(t), rc * math.cos(t)
        n = Vector((x / ra ** 2, 0, z / rc ** 2)).normalized()
        ang = math.atan2(n.x, n.z)
        if best is None or abs(ang - phi) < best[0]:
            best = (abs(ang - phi), Vector((x, 0, z)), n)
    _, p, n = best
    surf = Vector((sx * p.x + cx, cy + A.get('y', 0.0), p.z + cz))
    nn = Vector((sx * n.x, 0, n.z))
    a0 = surf - nn * A['r1'] * A['inset']
    sh, dr = arm_dir(sx, key)
    w0 = sh + dr * ARMS[key]['palm_start']
    return a0, w0, A['r1'], A['r2']


def sdf_elbow(sx, key):
    """第十版（赤鬼）：手臂兩段——上臂從肩膀斜面（a0）到身體側面的轉軸（肩頭，半徑 rE），前臂從轉軸照骨頭方向垂到手腕；沒有 elbow 回傳 None"""
    A = ARMS[key]['sdf']
    if not A.get('elbow'):
        return None
    sh, _ = arm_dir(sx, key)
    return sh, A['rE']


def sdf_body(key):
    """(f, lo, hi, h)：fuse(sdf=…) 用"""
    import sdf as S
    B = SDF_BODY[key]
    f = S.ellipsoid(*B['torso'])
    if B['chest']:
        f = S.smin(f, S.ellipsoid(*B['chest']), 0.02)
    f = S.smin(f, S.sphere(*B['neck']), B['k_neck'])
    for sx in (-1, 1):
        a0, w0, r1, r2 = sdf_arm(sx, key)
        el = sdf_elbow(sx, key)
        if el:
            # 上臂照 k 和軀幹平滑融合（肩膀圓順）；前臂只用小的 k_elbow 接上（smooth-min 會把距離小於 k 的縫補成一層膜，前臂和身體之間要留得出背景空隙）
            e0, rE = el
            f = S.smin(f, S.round_cone(tuple(a0), tuple(e0), r1, rE), B['k'])
            f = S.smin(f, S.round_cone(tuple(e0), tuple(w0), rE, r2), ARMS[key]['sdf'].get('k_elbow', 0.015))
        else:
            f = S.smin(f, S.round_cone(tuple(a0), tuple(w0), r1, r2), B['k'])
    return f, B['lo'], B['hi'], B['h']


def shoulder_hull(b, key, torso_names, skin):
    """第八版（主 session：「肩膀是一塊水平平台，像墊肩」）：每一側把「軀幹上半部（脖子側面以外）」和「上臂根部」的頂點取凸包，
    當成一個填肩的零件（slope）一起融合——外輪廓從脖子一路往下、切過上臂根部再沿上臂外側往下（溜肩），中間沒有凹角就不會有平台。
    凸包的底面在轉軸高度（藏在身體和上臂根部裡）"""
    S = SHOULDER_HULL[key]
    for sx in (-1, 1):
        sh, dr = arm_dir(sx, key)
        pts = []
        for o in b.parts:
            base = o.name.split('.')[0]
            mw = o.matrix_world
            for v in o.data.vertices:
                p = mw @ v.co
                if p.x * sx <= 0 or p.z < sh.z + S['z_off']:
                    continue
                if base in torso_names and abs(p.x) >= S['x_from']:
                    pts.append(p)
                elif base in ('arm', 'shoulder') and (p - sh).dot(dr) <= S['t_max']:
                    pts.append(p)
        bm = bmesh.new()
        vs = [bm.verts.new(p) for p in pts]
        bmesh.ops.convex_hull(bm, input=vs)
        for v in [v for v in bm.verts if not v.link_faces]:
            bm.verts.remove(v)
        b.mesh_from_bmesh('slope', bm, skin, 'body')


def wrist_normals(b, key, body, reach=3.0):
    """第七版：手是另外的零件，手掌靠手腕那一圈（離手腕 reach × 手掌半徑內，漸變）抄一體網格手臂的法線——
    不然卡通光照的明暗階剛好落在手腕：手掌頂部朝上比較亮、手臂朝外比較暗（接縫檢查量到 20）"""
    A = ARMS[key]
    for o in [p for p in b.parts if p.name.split('.')[0] == 'palm']:
        sx = 1 if o.matrix_world.translation.x > 0 else -1
        sh, dr = arm_dir(sx, key)
        ps, R = A['palm_start'], reach * A['palm']
        mw = o.matrix_world.copy()
        # 沿手臂方向：手掌開始處以內全抄、往外 R 漸變回自己的法線（手腕一圈都在範圍內；用「離手腕中心多遠」會漏掉外圈）
        transfer_normals(o, body, lambda co: 1.0 - smooth((((mw @ co) - sh).dot(dr) - ps) / R))


def build_arm(b, sx, bone, key, cover, skin, uv=None, grip=None):
    """肩頭（cover 色）＋手臂管子（袖子 cover 色／光著手臂 skin 色）＋（袖口）＋手腕＋手掌＋小拇指；回傳 (轉軸, 方向, 手掌中心)"""
    A = ARMS[key]
    sh, dr = arm_dir(sx, key)
    rot = tuple(Vector((0, 0, 1)).rotation_difference(dr).to_euler())
    if A.get('sdf'):
        # 第九版：手臂是 SDF 的錐形膠囊（sdf_arm），這裡只放一個一樣形狀的來源零件（融合時抄顏色、骨頭權重、分手臂／軀幹），然後做手
        a0, w0, r1, r2 = sdf_arm(sx, key)
        el = sdf_elbow(sx, key)
        segs = [(a0, el[0], r1, el[1]), (el[0], w0, el[1], r2)] if el else [(a0, w0, r1, r2)]
        for p0, p1, q0, q1 in segs:
            ax = (p1 - p0)
            L = ax.length
            rc = tuple(Vector((0, 0, 1)).rotation_difference(ax.normalized()).to_euler())
            b.lathe('arm', [(0.002, -q0), (q0 * 0.7, -q0 * 0.7), (q0, 0.0), (q1, L), (q1 * 0.7, L + q1 * 0.7), (0.002, L + q1)], tuple(p0), skin, bone, seg=16, rot=rc)
        cap = tube = None
    else:
        cap = tube = 'parts'
    # 肩頭：局部 X 往外、Z 往上，沿手臂的傾斜轉一半（順著軀幹往外的斜線）
    cx, cy, cz = A['cap']
    if uv:
        b.uv(uv)
    cs, cr = A.get('cap_seg', (12, 8))
    cap = cap and b.sphere('shoulder', 1.0, tuple(sh - Vector((sx * A.get('cap_in', 0.0), 0, A.get('cap_dz', 0.0)))), cover, bone, scale=(cx, cy, cz), rot=(0, -sx * math.radians(A['hang']) * A.get('cap_tilt', 0.5), 0), seg=cs, rings=cr)
    prof = [(r, t) for t, r in A.get('root', []) + A['tube'] + A.get('tip', [])]
    if uv and A.get('sleeve'):
        b.uv(uv)
    tube = tube and b.lathe('sleeve' if A.get('sleeve') else 'arm', prof, tuple(sh), cover if A.get('sleeve') else skin, bone, seg=A.get('seg', 12), rot=rot)
    if A.get('sleeve'):
        t = A['sleeve']
        if A.get('cuff_band'):
            # 第六版第二輪：袖口是布的邊——一圈有厚度的白滾邊（截面是圓角的矩形，徑向 ≥ 1.5 公分），包住袖口布的邊緣
            b.lathe('cuff', [(r, t + dt) for dt, r in A['cuff_band']], tuple(sh), A.get('trim', HEM), bone, seg=A.get('cuff_seg', 12), rot=rot)
        else:
            b.torus('cuff', A.get('cuff_r', A['tube'][-1][1] + 0.004), 0.012, tuple(sh + dr * t), A.get('trim', HEM), bone, rot=rot, seg=A.get('cuff_seg', 12), tube=4)
        bag = A.get('sleeve_bag')
        if bag:
            # 袖子下面垂著的袋（和服的袂）：袖子中段往下、往外一點；同一塊布（同色、同貼圖）
            bc = sh + dr * bag['at'] + Vector((sx * bag['out'], 0, -bag['drop']))
            if uv:
                b.uv(uv)
            b.sphere('sode', 1.0, tuple(bc), cover, bone, scale=bag['r'], seg=bag.get('seg', (14, 9))[0], rings=bag.get('seg', (14, 9))[1])
        if A.get('hand'):
            # 第六版：手腕到拳頭是一個旋轉體（連指手套），從袖口伸出來；沒有交界、沒有大拇指小球
            b.lathe('hand', [(r, t) for t, r in A['hand']], tuple(sh), skin, bone, seg=A.get('hand_seg', 16), rot=rot)
            return sh, dr, sh + dr * A['hand_center']
        wrist = b.lathe('wrist', [(r, t) for t, r in A['wrist'] + A.get('wrist_tip', [])], tuple(sh), WRIST_SKIN.get(key, skin), bone, seg=A.get('wrist_seg', 10), rot=rot)
    pc = sh + dr * palm_at(key)
    pr = A['palm']
    ps, prr = A.get('palm_seg', (10, 7))
    if grip is not None:
        # 第七版：握著東西的手（小黃瓜、金棒）——繞著握的東西轉一圈的拳頭：截面是橢圓（半徑 pr、沿握的方向半長 grip_c），
        # 兩端開口剛好是握的東西的粗細（hole），東西從拳頭中間穿出去，外面看不到交錯的面；整個是一個截掉兩端的橢球（平滑度稽核照樣量）
        axis, hole = grip
        c = A.get('grip_c', pr * 0.85)
        zh = c * math.sqrt(max(0.0, 1 - (hole / pr) ** 2))
        n = A.get('grip_rings', 14)
        prof = [(pr * math.sqrt(max(0.0, 1 - (z / c) ** 2)), z) for z in (-zh + 2 * zh * k / (n - 1) for k in range(n))]
        b.lathe('palm', prof, tuple(pc), skin, bone, seg=A.get('grip_seg', 24), rot=tuple(Vector((0, 0, 1)).rotation_difference(Vector(axis)).to_euler()),
                close_top=False, close_bottom=False)
        return sh, dr, pc
    if A.get('mitten'):
        # 第七版：連指手套是高解析的平滑橢球（full：不降段數），大拇指是同一個曲面上的一個小隆起（往前、往內），不是另外黏的球；
        # 隆起的頂點記在屬性 jthumb（平滑度稽核不算這一區，量完刪掉）
        palm = b.sphere('palm', pr, tuple(pc), skin, bone, scale=A['mitten'], rot=rot, seg=ps, rings=prr, full=True)
        T = A.get('thumb')
        if T:
            me = palm.data
            R = palm.matrix_world.to_3x3().normalized().inverted()
            d = (R @ Vector((-sx * T['in'], -1.0, T['up']))).normalized()
            jt = me.attributes.new('jthumb', 'FLOAT', 'POINT')
            for v, a in zip(me.vertices, jt.data):
                u = v.co.normalized()
                ang = math.acos(max(-1.0, min(1.0, u.dot(d))))
                k = math.exp(-(ang / T['sigma']) ** 2)
                v.co = v.co + u * pr * T['amp'] * k
                a.value = k
        return sh, dr, pc
    palm = b.sphere('palm', pr, tuple(pc), skin, bone, scale=(1.0, 0.88, 1.1), rot=rot, seg=ps, rings=prr)
    ts, tr = A.get('thumb_seg', (6, 4))
    b.sphere('thumb', pr * 0.42, tuple(pc + Vector((-sx * pr * 0.35, -pr * 0.72, pr * 0.2))), skin, bone, seg=ts, rings=tr)
    N = A.get('nrm')
    if N:
        src = next(p for p in b.parts if p.name.split('.')[0] == N['src'])
        t0, t1 = N['arm']
        transfer_normals(tube, src, lambda co: 1.0 - smooth((co.z - t0) / (t1 - t0)))  # 手臂根部（局部 z ＝ 沿手臂離轉軸多遠）抄軀幹
        transfer_normals(cap, src, lambda co: N['cap'])                                # 肩頭幾乎全抄軀幹（看起來是軀幹鼓出來的一塊）
        k = N['palm']
        # 手掌靠手腕那段（局部 z 從 −pr 起）抄手腕／手臂的法線
        transfer_normals(palm, wrist if A.get('sleeve') else tube, lambda co: 1.0 - smooth((co.z / pr + 1.0) / (2 * k)))
    return sh, dr, pc


def arm_ao_fade(ob, names, arm_parts, reach=0.06, fused_too=False):
    """bake_ao 的 fade：手臂零件（arm_parts）不吃 AO；其他頂點離手臂零件 reach 公尺以內，AO 從 0 漸變回 1"""
    from mathutils.kdtree import KDTree
    part = [d.value for d in ob.data.attributes['jpart'].data]
    mw = ob.matrix_world
    # 第七版（fused_too，河童、赤鬼）：一體網格（含手臂那段）不吃 AO，手掌是另外的零件也不吃——不然手腕兩側一暗一亮（接縫檢查量到 23）
    arm = [i for i, k in enumerate(part) if names[k] in arm_parts or (fused_too and names[k] in FUSED_NAMES)]
    if not arm:
        # 一體網格（第六版）：那一塊不吃 AO——24 次取樣的 AO 烘在減面後的網格上是一塊一塊的斑（卡通著色會放大），
        # 一體網格本來就沒有接縫要靠 AO 修飾
        return {i: 0.0 for i, k in enumerate(part) if names[k] in FUSED_NAMES}
    kd = KDTree(len(arm))
    for n, i in enumerate(arm):
        kd.insert(mw @ ob.data.vertices[i].co, n)
    kd.balance()
    out = {i: 0.0 for i in arm}
    aset = set(arm)
    for v in ob.data.vertices:
        if v.index in aset:
            continue
        _, _, d = kd.find(mw @ v.co)
        if d < reach:
            out[v.index] = smooth(d / reach)
    return out


def build_chochin(form=0):
    """form 0 = 一般；1 = 化身一「燈籠僧」（金邊、斗笠垂穗、燈籠變大＋火冠）；2 = 化身二「百燈法師」（再加火焰光背、身邊兩盞小燈籠）。D94、docs/33。"""
    lib.reset()
    paint_atlas.paint(OUT.rsplit('/', 1)[0] + '/textures')  # 貼圖集（docs/37）：每次建模都重畫，版面和 UV 一定對得上
    b = Builder(atlas_white=rect_uv(CA['white'], 0.5, 0.5))
    cyl = lambda key: ('cyl', lambda s_, t_: rect_uv(CA[key], s_, t_))  # noqa: E731
    trim = GOLD if form else HEM
    # ── 身體（D88 第二版）：短胖的僧衣，下襬一條淺色滾邊、細腰帶＋背後的蝴蝶結、清楚的白色交領 ──
    b.uv(cyl('robe')).lathe('robe', [(0.28, 0.2), (0.325, 0.24), (0.315, 0.32), (0.27, 0.44), (0.205, 0.57), (0.115, 0.64)], (0, 0, 0), ROBE, 'body', seg=26)
    b.torus('hem', 0.322, 0.024, (0, 0, 0.212), trim, 'body', seg=20, tube=4)  # 第二條細滾邊（hem2）改畫在貼圖上（減面，docs/37 7.9）
    b.torus('sash', 0.286, 0.032, (0, 0, 0.4), SASH, 'body', seg=20, tube=5, scale=(1, 1, 1.15))
    for sx in (-1, 1):
        b.sphere('loop', 0.07, (sx * 0.085, 0.3, 0.42), SASH, 'body', scale=(1.2, 0.5, 0.85), rot=(0, sx * 0.3, 0), seg=6, rings=4)
        b.box('tail', (0.06, 0.025, 0.17), (sx * 0.05, 0.31, 0.3), SASH, 'body', rot=(0.15, 0, sx * 0.2), bevel=0.01)
    b.sphere('knotc', 0.04, (0, 0.305, 0.415), '#d06f2a', 'body', seg=8, rings=5)
    # 交領：左右兩片白領在胸前交叉成 V
    for sx in (-1, 1):
        rod(b, 'collar', (sx * 0.12, -0.11, 0.635), (-sx * 0.025, -0.268, 0.43), 0.04, 0.034, WHITE, 'body', seg=8)
    b.sphere('neck', 0.11, (0, 0, 0.63), SKIN, 'body', seg=10, rings=6)
    # 三角形（D109 第五版）：寬袖（袖子＋袋）又多約 650：袖子少兩圈、袋 12×7、手掌 12×8、手腕 10 段、肩頭 10×8、袖口 10 段、頭髮 38×24、頭 20×16（頭頂藏在斗笠裡）
    # 三角形（D109 第四版）：手臂 16 段、手掌 12×9 又多約 1000，從看不到的地方省：頭頂與頭髮藏在斗笠裡（頭 22×16、頭髮 40×26）、滾邊 20、腰帶 20、蝴蝶結 6×4、帽緣 16、帽帶 12、垂穗球 6×4、袈裟環 10、燈籠骨 12、燈籠紙 14×9、火冠 8×5、光背 20×4、光背火 6×3、小燈籠 8×5
    # 三角形（D109）：新的肩頭、手腕、手掌、勾子約 +650，化身二超過 8000 → 肩頭 12×7、耳朵與白襪 8×5、拿掉竹竿轉角的節、腰帶 5 段、光背 24×4、小燈籠 8×6、燈籠紙 16×10、帽緣 20 段、帽帶 16 段、竹節 6 段、袖口 10 段減回來
    # ── 袖子與手（D109，使用者：「手臂跟手掌直接連接身體顯得有些怪異」）──
    # 手臂從肩膀長出來：轉軸在軀幹最上緣（頭下方），一顆圓圓的肩頭蓋住接縫；袖子自然下垂、往外張 35°；
    # 手從袖口伸出：細手腕 → 厚圓的手掌＋小拇指（比手腕粗），手掌不貼身體。右手在同一個位置握住竹竿。
    ARMS['chochin']['trim'] = trim
    for sx, bone in ((-1, 'armL'), (1, 'armR')):
        build_arm(b, sx, bone, 'chochin', ROBE, SKIN, uv=cyl('robe'))
    # D109 第六版：衣身＋肩頭＋袖子＋袖袋融成一個網格（肩膀沒有接縫）；貼圖照僧衣的圓筒展開
    # D109 第六版第二輪（主 session：袖子融進衣身後看不出體積、袖口像鐵環）：只有肩頭和衣身融在一起；
    # 從腋下往下，袖子與袖袋是獨立的布筒（有自己的厚度，下緣和衣身之間有一條陰影縫），手從袖口伸出來
    fuse.fuse(b, {'robe', 'shoulder'}, 'robebody', voxel=0.007, tris=FUSE_TRIS['chochin'],
              uv=('cyl', lambda u, v: rect_uv(CA['robe'], u, v), 0.2, 0.64),
              **fuse_bands('chochin'))
    # ── 頭（第四版，使用者：「五官正確的位置」「瀏海跟後面頭髮分離」）──
    # 五官：眼睛在臉的上半部偏下（髮際線到下巴的 45% 處）、眼距約一個眼寬、嘴在 75% 處；位置用 head_y 算在表面上、依法線傾斜。
    # 頭髮：一整片貼著頭骨的外殼（hair_shell），髮際線是連續曲線，瀏海、鬢角、後頸同一片。
    b.sphere('head', HR, (0, 0, HC_Z), SKIN, 'head', scale=HS, seg=32, rings=24)  # 32×22 → 24×16 → 22×16（D109 第四版：頭頂藏在斗笠裡）（減面；貼片貼在理想橢球外 2 公釐，面數少時仍在多面體外面）
    b.uv(cyl('hair'))
    hair_ob = hair_shell(b, 'hair', color=HAIR_TEX, seg=(38, 24))  # 56×36 → 44×28（36×24 時瀏海邊緣看得到階梯，臉部特寫抓到的）
    for sx in (-1, 1):
        b.sphere('ear', 0.075, (sx * 0.385, 0.02, 0.88), SKIN, 'head', scale=(0.55, 0.8, 1), seg=12, rings=8)  # D109 第六版第二輪：8×5 → 12×8（側面看得到稜角）
    # 第五版（docs/37 第一批）：臉是「畫出來的」——眼睛（虹彩漸層、瞳孔、兩個高光、上眼皮與睫毛）、嘴、腮紅都是貼圖，貼在貼著臉的薄片上。
    # 位置仍用 head_y 算在表面上；稽核量的是貼片的範圍（= 畫的範圍）。
    for sx in (-1, 1):
        decal(b, 'eye', sx * EYE_X, EYE_Z, EYE_W, EYE_H, CA['eyeR' if sx > 0 else 'eyeL'], lift=0.002, n=(4, 4))
        decal(b, 'blush', sx * 0.268, 0.74, 0.12, 0.08, CA['blush'], lift=0.001, n=(3, 3))
    decal(b, 'mouth', 0.0, 0.706, 0.09, 0.058, CA['mouth'], n=(3, 3))
    # ── 斗笠（第二版）：抬高、小一圈、前緣微微翹起，露出額頭與瀏海；去掉下巴的紅帶 ──
    # D109（使用者：「斗笠像浮在頭上」）：斗笠往下戴——帽子的斜面內側壓在頭髮上、頭頂陷進帽子裡、兩側帽緣蓋到耳朵上方。
    # 帽子加高 1.25 倍（原本的扁斗笠往下戴時，頭頂會從帽子側面穿出來），高度 HZ 用頭髮的頂點算：往下移到「帽子斜面剛好碰到頭髮」為止
    # （稽核 H 量：內面離頭髮 ≤ 0.6 公分、頭髮穿出 ≤ 0.5 公分、帽緣離耳朵上緣 ≤ 6 公分）
    TILT = -0.15
    HAT_H = 1.25
    HAT_PROF = [(0.52, 0.0), (0.53, 0.02 * HAT_H), (0.36, 0.11 * HAT_H), (0.16, 0.25 * HAT_H), (0.03, 0.31 * HAT_H)]

    def hat_r(h):
        for (r0, h0), (r1, h1) in zip(HAT_PROF, HAT_PROF[1:]):
            if h0 <= h <= h1:
                return r0 + (r1 - r0) * (h - h0) / (h1 - h0)
        return -1.0
    rinv = Euler((TILT, 0, 0)).to_matrix().inverted()
    hair_w = [hair_ob.matrix_world @ v.co for v in hair_ob.data.vertices]

    def hat_excess(hz):
        worst = -1.0
        for p in hair_w:
            q = rinv @ (p - Vector((0, 0, hz)))
            if q.z >= 0:
                worst = max(worst, math.hypot(q.x, q.y) - hat_r(q.z) if q.z <= HAT_PROF[-1][1] else 1.0)
        return worst
    lo, hi = 0.8, 1.4
    for _ in range(30):
        mid = (lo + hi) / 2
        if hat_excess(mid) > -0.002:
            lo = mid
        else:
            hi = mid
    HZ = hi

    def on_hat(h, r=0.0):
        return tuple(Vector((0, 0, HZ)) + Euler((TILT, 0, 0)).to_matrix() @ Vector((0, 0, h)))
    b.uv(cyl('straw')).lathe('hat', HAT_PROF, (0, 0, HZ), STRAW, 'head', seg=32, rot=(TILT, 0, 0))
    b.torus('hatrim', 0.525, 0.018, on_hat(0.012), STRAW_DARK, 'head', seg=16, tube=4, rot=(TILT, 0, 0))
    # 斗笠的兩圈編線改畫在編織貼圖上（凹凸的明暗也在貼圖裡；減 448 三角形）
    hb = 0.22 * HAT_H
    b.torus('hatband', hat_r(hb) - 0.033, 0.028, on_hat(hb), RED, 'head', seg=12, tube=4, rot=(TILT, 0, 0))
    b.sphere('hatknob', 0.04, on_hat(HAT_PROF[-1][1] + 0.015), RED, 'head', seg=8, rings=5)
    if form:
        # 化身：斗笠兩側垂下紅穗（從帽緣往下）
        for sx in (-1, 1):
            top = Vector((sx * 0.5, 0, HZ + 0.01))
            rod(b, 'hattassel', top, top + Vector((sx * 0.03, 0, -0.26)), 0.016, 0.01, RED, 'head', seg=6)
            b.sphere('hattasselball', 0.035, tuple(top + Vector((sx * 0.03, 0, -0.27))), GOLD, 'head', seg=6, rings=4)
    # 念珠（docs/37 7.9）：左手腕一圈深褐的珠子＋一條紅色的房
    sh, dr = arm_dir(-1)
    lh = sh + dr * palm_at('chochin')
    jc = lh + Vector((0.0, -0.02, -0.09))  # 握在左手、垂在手下面的一圈（第一版套在手腕上，被袖口蓋住看不到）
    b.torus('juzu', 0.07, 0.018, tuple(jc), '#4a2c1c', 'armL', rot=(math.pi / 2, 0, 0.3), seg=12, tube=3)
    rod(b, 'juzufusa', jc + Vector((0.0, 0.0, -0.07)), jc + Vector((0.0, -0.01, -0.16)), 0.016, 0.008, RED, 'armL', seg=5)
    if form:
        # 袈裟（化身的升級記號，docs/33）：從左肩斜到右腰、繞到背後的一條金帶（貼著僧衣的表面走）；化身二多一個金色的袈裟環
        def robe_r(z):
            prof = [(0.2, 0.28), (0.24, 0.325), (0.32, 0.315), (0.44, 0.27), (0.57, 0.205), (0.64, 0.115)]
            for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
                if z0 <= z <= z1:
                    return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
            return prof[-1][1]
        pts = []
        for k in range(13):
            th = k / 12 * 2 * math.pi
            z = 0.45 + 0.13 * math.cos(th - math.radians(225))
            r = robe_r(z) + 0.012
            pts.append(Vector((r * math.cos(th), r * math.sin(th), z)))
        for k in range(12):
            rod(b, 'kesa', pts[k], pts[k + 1], 0.026, 0.026, GOLD if form == 1 else '#c8402f', 'body', seg=4)
        if form >= 2:
            ring_at = pts[8] * 1.06  # 袈裟帶上、左胸前（θ = 240°）
            b.torus('kesaring', 0.055, 0.014, tuple(ring_at), GOLD, 'body', rot=(math.pi / 2 - 0.35, 0, math.radians(-30)), seg=10, tube=4)
    # ── 腳：白襪＋木屐（兩齒） ──
    for sx, bone in ((-1, 'legL'), (1, 'legR')):
        b.sphere('tabi', 0.11, (sx * 0.14, -0.1, 0.14), WHITE, bone, scale=(1, 1.45, 0.85), seg=8, rings=5)
        b.uv(('fn', lambda co: rect_uv(CA['wood'], co.x / 0.21 + 0.5, co.y / 0.34 + 0.5)))
        b.box('geta', (0.21, 0.34, 0.04), (sx * 0.14, -0.1, 0.06), WOOD, bone, bevel=0.012)
        for dy in (-0.08, 0.07):
            b.box('tooth', (0.19, 0.05, 0.045), (sx * 0.14, -0.1 + dy, 0.022), WOOD, bone)
        rod(b, 'thong', (sx * 0.14, -0.24, 0.09), (sx * 0.14, -0.1, 0.2), 0.012, 0.012, RED, bone, seg=6)
    # ── 竹竿（有節）與掛繩 ──
    # 竹竿（D109）：右手垂在身邊握住竹竿的下段，竹竿往上斜，頂端一截往外的勾子，燈籠掛在勾子下面（竹竿不穿過燈籠）
    sh, dr = arm_dir(1)
    grip = sh + dr * palm_at('chochin')
    pd = Vector((0.3, -0.06, 0.95)).normalized()
    base = grip - pd * 0.1
    tip = grip + pd * 0.55
    hook = tip + Vector((0.13, -0.01, 0.03))
    rod(b, 'pole', base, tip, 0.024, 0.02, BAMBOO, 'armR', seg=8)
    rod(b, 'hook', tip, hook, 0.018, 0.016, BAMBOO, 'armR', seg=6)
    for k in (0.3, 0.62, 0.9):
        p = base + (tip - base) * k
        b.torus('node', 0.023, 0.007, tuple(p), '#6f7d40', 'armR', rot=tuple(Vector((0, 0, 1)).rotation_difference((tip - base).normalized()).to_euler()), seg=6, tube=3)  # 0.026 → 0.024 → 0.023：環的斷面是三角形，內側那一面在 R − r/2；竹竿細的那一端會剛好離開（稽核抓到懸空）
    lam = hook + Vector((0, 0, -0.29))
    tip = hook
    ls = 1.1 if form else 1.0  # 化身：燈籠大一號（1.25 時右側看過去整張臉被擋住，轉檯圖第 3 格）
    rod(b, 'string', tip, lam + Vector((0, 0, 0.2)), 0.008, 0.008, DARK, 'lantern', seg=5)
    # 燈籠的骨架、上下蓋、流蘇（燈籠紙本體是另一個會發光的網格）
    # 燈籠的骨：只留上下兩圈立體的（中間三圈的竹骨畫在燈籠紙的貼圖上；減 550 三角形）
    for z in (-0.14, 0.14):
        rr = 0.17 * ls * math.sqrt(max(0.05, 1 - (z / 0.215) ** 2))
        b.torus('rib', rr * 1.02, 0.009, tuple(lam + Vector((0, 0, z * ls))), GOLD if form else RED, 'lantern', seg=12, tube=3)
    b.cone('captop', 0.11 * ls, 0.09 * ls, 0.05, tuple(lam + Vector((0, 0, 0.215 * ls))), DARK, 'lantern', seg=14)
    b.cone('capbot', 0.09 * ls, 0.11 * ls, 0.05, tuple(lam + Vector((0, 0, -0.215 * ls))), DARK, 'lantern', seg=14)
    rod(b, 'tassel', lam + Vector((0, 0, -0.22 * ls)), lam + Vector((0, 0, -0.36 * ls)), 0.02, 0.006, RED, 'lantern', seg=6)
    # 燈籠紙（docs/37）：身體的一部分（貼圖的真實顏色＋發光貼圖），不再是獨立的發光網格——少一次 draw call，紙上看得到竹骨的影子與家紋
    b.uv(cyl('paper')).sphere('paper', 0.17 * ls, tuple(lam), WHITE, 'lantern', scale=(1, 1, 1.25), seg=14, rings=9)
    # 數字稽核（docs/29）：頭髮連續、五官位置、懸空零件；不過就不匯出
    g = Builder()
    if form:
        # 火冠：燈籠頂上三片火舌（發光）
        for k, a in enumerate((-0.5, 0, 0.5)):
            p = lam + Vector((math.sin(a) * 0.07, 0, 0.215 * ls + 0.06))
            # 圓頭的火舌（拉長的球，不用尖錐：風格規則不留銳利的邊；轉檯圖第 3 格看起來像鑽頭）
            g.sphere('flamecrown', 0.05 if k != 1 else 0.06, tuple(p + Vector((0, 0, 0.06))), FLAME, 'lantern', scale=(0.75, 0.75, 1.9), rot=(0, a * 0.6, 0), seg=8, rings=5)
    if form >= 2:
        # 火焰光背：背後一圈立著的火環（發光，不接觸身體）＋身邊兩盞浮著的小燈籠
        g.torus('halo', 0.46, 0.035, (0, 0.34, 0.95), FLAME, 'body', rot=(math.pi / 2, 0, 0), seg=20, tube=4)
        for k in range(8):
            a = k / 8 * math.pi * 2
            g.sphere('haloflame', 0.045, (math.cos(a) * 0.51, 0.34, 0.95 + math.sin(a) * 0.51), FLAME, 'body', scale=(0.7, 0.7, 1.7), rot=(0, -a + math.pi / 2, 0), seg=6, rings=3)
        for sx in (-1, 1):
            c = Vector((sx * 0.72, 0.18, 0.5))  # 腰的兩側（1.15 時塞在帽緣底下；0.82 時側面看擋在臉頰前面，轉檯圖第 3、5 格）
            g.sphere('minilamp', 0.085, tuple(c), LAMP, 'body', scale=(1, 1, 1.25), seg=8, rings=5)
            b.cone('minicap', 0.05, 0.04, 0.025, tuple(c + Vector((0, 0, 0.11))), DARK, 'body', seg=10)
    audit.run(b.parts + g.parts, CHOCHIN_SPEC, '提燈小僧' + ('' if not form else f'（化身{form}）'))
    humans_jp.tri_report(b)
    humans_jp.tri_report(g)
    bake.shade_face(b.parts, {'head', 'eye', 'blush', 'mouth', 'ear', 'neck'}, HC_Z, HR)  # 臉的陰影層次（第一批審核：夜晚膚色偏平）
    names = joints.tag(b.parts)  # 關節稽核要分得出哪個頂點是哪個零件
    body = b.join('Monk')
    glow = g.join('GlowLantern') if g.parts else None
    bake.bake_ao(body, fade=arm_ao_fade(body, names, {'shoulder', 'sleeve', 'cuff', 'wrist', 'palm', 'thumb'}))  # 接縫的接觸陰影（帽子、腰帶、衣領；docs/38 研究裡有效的一項）；手臂一帶不吃 AO（D109 第四版）

    arm = lib.make_armature('MonkRig', {
        'root': ((0, 0, 0), (0, 0, 0.12), None),
        'body': ((0, 0, 0.14), (0, 0, 0.6), 'root'),
        'head': ((0, 0, 0.62), (0, 0, 1.1), 'body'),
        'legL': ((-0.14, 0, 0.26), (-0.14, 0, 0.4), 'root'),
        'legR': ((0.14, 0, 0.26), (0.14, 0, 0.4), 'root'),
        'armL': arm_bone(-1, 'chochin'),
        'armR': arm_bone(1, 'chochin'),
        'lantern': (tuple(tip), tuple(tip + Vector((0, 0, 0.18))), 'armR'),
    })
    lib.bind(body, arm)
    if glow:
        lib.bind(glow, arm)
    # 走路（16 幀循環）：兩腳前後擺、手跟著擺、身體上下彈＋左右晃、頭反向穩住、燈籠晃
    # D109：腳是「在衣襬底下前後滑步」（以前繞胯轉 0.6 弧度，腳尖往上翹時整個穿進衣襬前面 9.7 公分，關節稽核抓到的）；
    # 手臂以肩膀為軸前後擺（左手 ±0.45、右手提著燈籠 ±0.12）
    s, st, lift = 0.12, 0.06, 0.012
    lib.make_action(arm, 'walk', 16, {
        'legL': {1: {'rot': (s, 0, 0), 'loc': (0, 0, -st)}, 5: {'rot': (0, 0, 0), 'loc': (0, lift, 0)}, 9: {'rot': (-s, 0, 0), 'loc': (0, 0, st)}, 13: {'rot': (0, 0, 0), 'loc': (0, 0, 0)}, 17: {'rot': (s, 0, 0), 'loc': (0, 0, -st)}},
        'legR': {1: {'rot': (-s, 0, 0), 'loc': (0, 0, st)}, 5: {'rot': (0, 0, 0), 'loc': (0, 0, 0)}, 9: {'rot': (s, 0, 0), 'loc': (0, 0, -st)}, 13: {'rot': (0, 0, 0), 'loc': (0, lift, 0)}, 17: {'rot': (-s, 0, 0), 'loc': (0, 0, st)}},
        'armL': {1: {'rot': (-0.45, 0, 0)}, 9: {'rot': (0.45, 0, 0)}, 17: {'rot': (-0.45, 0, 0)}},
        'armR': {1: {'rot': (0.12, 0, 0)}, 9: {'rot': (-0.12, 0, 0)}, 17: {'rot': (0.12, 0, 0)}},
        # 身體上下彈 0.045 → 0.03：彈到最高時衣襬離開白襪，胯露出 0.6 公分的縫（關節稽核抓到的）
        'body': {1: {'loc': (0, 0, 0), 'rot': (0.06, 0, 0.06)}, 5: {'loc': (0, 0.03, 0), 'rot': (0.06, 0, 0)}, 9: {'loc': (0, 0, 0), 'rot': (0.06, 0, -0.06)}, 13: {'loc': (0, 0.03, 0), 'rot': (0.06, 0, 0)}, 17: {'loc': (0, 0, 0), 'rot': (0.06, 0, 0.06)}},
        'head': {1: {'rot': (-0.04, 0, -0.05)}, 9: {'rot': (-0.04, 0, 0.05)}, 17: {'rot': (-0.04, 0, -0.05)}},
        'lantern': {1: {'rot': (0.25, 0, 0.2)}, 9: {'rot': (-0.25, 0, -0.2)}, 17: {'rot': (0.25, 0, 0.2)}},
    })
    # 待機（48 幀循環）：呼吸、頭輕輕歪、燈籠慢慢晃
    lib.make_action(arm, 'idle', 48, {
        'body': {1: {'loc': (0, 0, 0)}, 25: {'loc': (0, 0.014, 0)}, 49: {'loc': (0, 0, 0)}},
        'head': {1: {'rot': (0, 0, 0.03)}, 25: {'rot': (0.02, 0, -0.03)}, 49: {'rot': (0, 0, 0.03)}},
        'armL': {1: {'rot': (0, 0, 0)}, 25: {'rot': (0.05, 0, 0)}, 49: {'rot': (0, 0, 0)}},
        'lantern': {1: {'rot': (0.08, 0, 0.1)}, 25: {'rot': (-0.08, 0, -0.1)}, 49: {'rot': (0.08, 0, 0.1)}},
    })
    objs = [body] + ([glow] if glow else [])
    joints.run_fused(body, arm, fused_spec('chochin', ['robebody'], ['tabi'], hand_parts=['hand'], hang_max=45.0, arm_from_hands=True, arm_src=('shoulder', 'sleeve', 'sode'), seam_cloth=('sleeve', 'sode'), cloth_parts=('sleeve', 'sode', 'cuff')), names, '提燈小僧' + ('' if not form else f'（化身{form}）'))
    lib.export_glb(OUT + '/chochin-kozo' + ('' if not form else f'-f{form}') + '.glb', objs + [arm], animations=True)
    joints.export_ids(body, arm, IDS + '/' + 'chochin-kozo' + ('' if not form else f'-f{form}') + '-ids.glb', objs[1:])  # 接縫檢查用的零件分類版（docs/29 4e 第 7 項；不進遊戲）
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)  # 三角形（以前回傳的是「面」）


# ── 河童（D88 重新設計，照 docs/28 的臉部規則與 docs/29 的驗收）──
K_SKIN = '#66a67c'
K_SKIN_D = '#3f9a58'
K_BELLY = '#e6f3c6'
K_SHELL = '#6b4f2c'
K_SHELL_L = '#9c7a40'
K_HAIR = '#1f6b4a'
K_HAIR_TEX = '#237652'  # 髮束貼圖（平均約 0.88）乘上去之後和舊的 K_HAIR 差不多亮
K_SHELL_TEX = '#76582f'  # 龜殼貼圖（甲片的暗溝）乘上去之後整體和舊的 K_SHELL 差不多
K_BEAK = '#ffc23d'
K_DISH = '#f4f8f2'
K_WATER = '#7fd6e8'
K_CRYSTAL = '#aef0ff'
K_CAPE = '#4fb8d6'
K_LOTUS = '#ff9ec4'
K_ROPE = '#e8d8a8'  # 注連縄（稻草色）
K_PAPER = '#fbfbf4'  # 紙垂
K_CUC = '#4f9a3c'  # 胡瓜（河童的好物）
K_GOLD = '#e8bd4a'  # 化身的金色（殼緣、盤緣）
K_EYE_X, K_EYE_W = 0.168, 0.155  # D109 第五版：河童兩眼再拉開、眼睛大一點（眼距／眼寬 1.17，五官稽核 0.70～1.25）；paint_atlas 的大黑豆眼用同一個比例
K_DISC = (0.58, -0.14, 0.5)  # 浮在右手上方外側的水盤（D109：手臂改從胸口上緣垂下，跟著往下、往外移開不碰手臂）
KAPPA_SPEC = {'mouth_proud': 0.09, 'head': ['head'], 'hair': ['hair', 'dish'], 'eyes': ['eye'], 'mouth': ['beak'], 'loose_ok': ['disc', 'ring'], 'max_tris': PLAYER_MAX_TRIS}  # 階段 C 第二批：改前 9236／9574／11014（暫定上限 12000）


def kappa_hairline(x, y):
    """河童的頭髮：頭頂盤子周圍一圈短短的妹妹頭，前面到額頭、後面略長；邊緣有淺淺的波浪（一撮一撮的感覺）"""
    f = smooth((-y + 0.02) / 0.32)
    wave = 0.018 * math.cos(9 * math.atan2(x, -y))
    return 0.96 + (1.07 - 0.96) * f + wave


def belly_patch(b, ns=40, nr=5):
    """河童肚子的白圈（D109）：貼著身體（橢球）正面的一片薄殼，邊緣是 ns 段的平滑橢圓、中間鼓起 2 公分；
    以前是一顆 16×12 的球插進身體，兩個低面數的球交界是鋸齒（使用者：「太像素化」）。三角形 ns + 2·ns·(nr−1)，和舊的球差不多"""
    C = Vector((0, 0, 0.4))
    A, B, Cz = 0.31 * 1.05, 0.31 * 0.95, 0.31 * 1.02  # 身體（torso）的半軸
    W, H, zc = 0.2, 0.21, 0.37                          # 白圈的寬、高（x、z 的半徑）、中心高度
    bm = bmesh.new()

    def pt(rho, phi):
        x, z = W * rho * math.cos(phi), zc + H * rho * math.sin(phi)
        y = -B * math.sqrt(max(0.0, 1 - (x / A) ** 2 - ((z - C.z) / Cz) ** 2))
        n = Vector((x / A ** 2, y / B ** 2, (z - C.z) / Cz ** 2)).normalized()
        return Vector((x, y, z)) + n * (0.003 + 0.02 * (1 - rho * rho))
    center = bm.verts.new(pt(0.0, 0.0))
    rings = [[bm.verts.new(pt(k / (nr - 1), 2 * math.pi * i / ns)) for i in range(ns)] for k in range(1, nr)]
    for i in range(ns):
        bm.faces.new((center, rings[0][i], rings[0][(i + 1) % ns]))
    for k in range(nr - 2):
        for i in range(ns):
            j = (i + 1) % ns
            bm.faces.new((rings[k][i], rings[k + 1][i], rings[k + 1][j], rings[k][j]))
    bm.normal_update()
    if sum(f.normal.y for f in bm.faces) > 0:  # 要朝前（−Y）
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return b._finish(bm, 'belly', K_BELLY, 'body')


def build_kappa(form=0):
    """form 1 = 化身一（龜殼水晶稜、盤子發光、雙層水盤）；2 = 化身二「河伯」（再加蓮花冠、身邊水環）。D94、docs/33。"""
    lib.reset()
    paint_atlas.paint(OUT.rsplit('/', 1)[0] + '/textures', 'kappa')  # 貼圖集（docs/37 第二批）
    b = Builder(atlas_white=rect_uv(CA['white'], 0.5, 0.5))
    cyl = lambda key: ('cyl', lambda s_, t_: rect_uv(CA[key], s_, t_))  # noqa: E731
    # 三角形（D109 第四版）：手臂 16 段、手掌 12×10 多約 1000，從看不到的地方省：身體 22×15、龜殼 18×12、殼緣 20×5、甲片 6×4、頭髮 40×26、皿 24 段、蓮花瓣 6×4、皿緣 20、皿的水 14×6、水盤 16×8
    # 身體：圓滾滾、淺色肚子、背後龜殼（一圈淺色殼緣＋三片甲紋）
    b.sphere('torso', 0.31, (0, 0, 0.4), K_SKIN, 'body', scale=(1.05, 0.95, 1.02), seg=22, rings=15)
    belly_patch(b)  # D109：肚子的白圈（以前是一顆低面數的球插進身體，交界是鋸齒；使用者：「太像素化」）
    b.uv(cyl('robe')).sphere('shell', 0.3, (0, 0.13, 0.44), K_SHELL_TEX, 'body', scale=(1.06, 0.85, 1.06), seg=18, rings=12)  # 22 → 20：D109 的手臂與肚子多出的三角形
    b.torus('shellrim', 0.29, 0.03, (0, 0.12, 0.44), K_GOLD if form else K_SHELL_L, 'body', rot=(math.pi / 2, 0, 0), seg=20, tube=5, scale=(1.06, 1.06, 1))
    for (px, pz) in ((0, 0.52), (-0.13, 0.36), (0.13, 0.36)):
        b.sphere('scute', 0.085, (px, 0.365, pz), K_SHELL_L, 'body', scale=(1, 0.35, 1), seg=6, rings=4)
    b.sphere('neck', 0.13, (0, 0, 0.64), K_SKIN, 'body', seg=10, rings=6)
    # 和風配件（docs/37 7.12）：腰上一圈注連縄（水神的記號）、前面垂兩片紙垂
    b.torus('rope', 0.295, 0.024, (0, -0.005, 0.3), K_ROPE, 'body', seg=22, tube=4, scale=(1.06, 1.07, 1))
    for sx in (-1, 1):
        b.box('shide', (0.055, 0.008, 0.115), (sx * 0.075, -0.318, 0.245), K_PAPER, 'body', rot=(0.1, 0, sx * 0.12))
    if form:
        # 化身：龜殼長出水晶稜（沿著殼的上緣一排）
        for k, a in enumerate((-0.9, -0.45, 0.0, 0.45, 0.9)):
            x, z = math.sin(a) * 0.2, 0.44 + math.cos(a) * 0.17
            # 放在龜殼表面上（殼是橢球：中心 (0, 0.13, 0.44)、半軸 0.318／0.255／0.318）；稽核抓到外側兩顆浮在空中
            ys = 0.13 + 0.255 * math.sqrt(max(0.0, 1 - (x / 0.318) ** 2 - ((z - 0.44) / 0.318) ** 2))
            b.cone('crystal', 0.045, 0.0, 0.13 if k != 2 else 0.17, (x, ys + 0.03, z), K_CRYSTAL, 'body', seg=6, rot=(-math.pi / 2 + 0.3, 0, -a * 0.9))
    # （化身二原本有「身後水流披風」：轉檯圖背面看是一顆藍色大球蓋住整個龜殼，拿掉；化身二靠蓮花冠與水環區分）
    # 手（D109）：從肩膀長出來、自然下垂（build_arm）；水盤浮在右手上方外側
    for sx, bone in ((-1, 'armL'), (1, 'armR')):
        if sx < 0:
            # 左手握著一根胡瓜（第七版：手是繞著胡瓜的握拳，胡瓜從拳頭中間上下穿出去；露出一半以上）
            g = Euler((-0.25, 0, -0.15)).to_matrix() @ Vector((0, 0, 1))
            _, _, hand = build_arm(b, sx, bone, 'kappa', K_SKIN, K_SKIN, grip=(tuple(g), K_CUC_HOLE))
            cc = hand + g * K_CUC_SHIFT
            b.cone('cucumber', 0.045, 0.036, 0.44, tuple(cc), K_CUC, bone, rot=(-0.25, 0, -0.15), seg=16)
        else:
            build_arm(b, sx, bone, 'kappa', K_SKIN, K_SKIN)
    # D109 第六版：軀幹＋脖子＋肩頭＋手臂＋連指手套融成一個網格；肚子的白圈仍是貼在表面的一片（邊緣平滑）
    # 第七版：手不融合（另外的高解析平滑連指手套）；融合後手臂那段貼回原始平滑的旋轉體（snap），QuadriFlow 只留在肩膀過渡帶
    # 第九版：軀幹＋脖子＋手臂是 SDF 平滑聯集（sdf_body），surface nets 網格化、解析法線；手照第七版另外接在手腕
    fused = fuse.fuse(b, {'torso', 'neck', 'arm'}, 'body', tris=FUSE_TRIS['kappa'], sdf=sdf_body('kappa'), **fuse_bands('kappa'))
    wrist_normals(b, 'kappa', fused)
    # 腳：短腿＋黃色的蹼
    for sx, bone in ((-1, 'legL'), (1, 'legR')):
        rod(b, 'leg', (sx * 0.14, 0, 0.22), (sx * 0.14, -0.02, 0.08), 0.085, 0.075, K_SKIN, bone, seg=10)
        b.sphere('foot', 0.12, (sx * 0.14, -0.08, 0.06), K_BEAK, bone, scale=(1.0, 1.45, 0.5), seg=10, rings=6)
    # 頭：同一套臉的規則（眼睛放低、一個大高光、沒有多餘的線）；嘴是黃色的扁嘴
    b.sphere('head', HR, (0, 0, HC_Z), K_SKIN, 'head', scale=HS, seg=32, rings=24)  # 32×20 → 24×16（減面，同提燈小僧）
    b.uv(cyl('hair'))
    hair_shell(b, 'hair', kappa_hairline, K_HAIR_TEX, seg=(40, 26))
    # 第二版（docs/37 第二批）：眼睛與腮紅是畫出來的（同提燈小僧的做法；嘴仍是立體的黃色扁嘴）
    for sx in (-1, 1):
        decal(b, 'eye', sx * K_EYE_X, 0.9, K_EYE_W, EYE_H, CA['eyeR' if sx > 0 else 'eyeL'], lift=0.002, n=(4, 4))  # D109：兩眼拉開（0.14 → 0.154 → 0.168）、眼睛大一點
        decal(b, 'blush', sx * 0.27, 0.765, 0.12, 0.08, CA['blush'], lift=0.001, n=(3, 3))
    bz = 0.725
    # D109 第六版（主 session：「鳥喙正面看不出變長」）：鳥喙加厚（0.43 → 0.58）、尖端往下垂 14°（正面看是一塊又高又圓的黃色，
    # 側面看是往前下方伸的鴨嘴）；第二輪（正面仍看不出）再加厚到 0.66、寬 1.2、下垂 18°、往下 1.8 公分——露出臉 7.3 → 8.8 公分（上限 9 公分，docs/29 第 2 節）
    b.sphere('beak', 0.1, (0, head_y(0, bz) + 0.051 - 0.004, bz - 0.018), (K_BEAK, '#f0a020'), 'head', scale=(1.2, 1.17, 0.66), rot=(math.radians(18), 0, 0), seg=14, rings=9)  # D109 第五版：鳥喙看得出變長——露出臉 5.9 → 7.3 公分（河童的嘴上限 7.5，docs/29 第 2 節：使用者 2026-12-08 要求）、稍微收窄（寬 1.25 → 1.15）讓長度讀得出來
    # 頭頂的盤子（白色淺盤）：邊緣壓在頭髮上，裡面的水是另一個會發光的網格
    DZ = HC_Z + HR * HS[2] * 0.9
    b.lathe('dish', [(0.0, -0.05), (0.2, -0.05), (0.235, 0.0), (0.24, 0.035), (0.2, 0.045), (0.17, 0.02), (0.0, 0.01)], (0, 0, DZ), K_DISH, 'head', seg=24)
    if form >= 2:
        # 蓮花冠：盤子外圈一圈粉色花瓣
        for k in range(8):
            a = k / 8 * math.pi * 2
            b.sphere('lotus', 0.07, (math.cos(a) * 0.25, math.sin(a) * 0.25, DZ + 0.06), K_LOTUS, 'head', scale=(0.55, 0.3, 1.0), rot=(0.35 * math.sin(a), -0.35 * math.cos(a), a), seg=6, rings=4)
    if form:
        b.torus('dishrim', 0.222, 0.012, (0, 0, DZ + 0.035), K_GOLD, 'head', seg=20, tube=4)  # 化身：盤緣一圈金邊
    g = Builder()
    g.sphere('water', 0.17 * (1.15 if form else 1), (0, 0, DZ + 0.03), K_WATER, 'head', scale=(1, 1, 0.16), seg=14, rings=6)
    # 水盤：浮在右手上方（腰的高度，不擋臉）、一直轉的發光圓盤（故意不接觸身體）
    g.sphere('disc', 0.17, K_DISC, K_WATER, 'disc', scale=(1, 1, 0.2), seg=16, rings=8)
    if form:
        # 雙層水盤：外圈一個發光的環
        g.torus('disc', 0.23, 0.02, K_DISC, K_WATER, 'disc', seg=20, tube=4)
    if form >= 2:
        # 身邊一圈水環（腰的高度，不接觸身體）
        g.torus('ring', 0.62, 0.03, (0, 0, 0.42), K_WATER, 'body', seg=24, tube=4)  # 28 → 24、水盤 22 → 20、皿的水 18 → 16：D109 的肩頭與手腕讓化身二多出 54 個三角形
    # （臉的陰影層次、接縫 AO 在 join 之後；見下）
    audit.run(b.parts + g.parts, KAPPA_SPEC, '河童' + ('' if not form else f'（化身{form}）'))
    humans_jp.tri_report(b)
    humans_jp.tri_report(g)
    bake.shade_face(b.parts, {'head', 'eye', 'blush'}, HC_Z, HR)  # 臉的暖色陰影（docs/37 7.9）
    names = joints.tag(b.parts)  # 關節稽核要分得出哪個頂點是哪個零件
    body = b.join('Kappa')
    glow = g.join('GlowWater')
    bake.bake_ao(body, fade=arm_ao_fade(body, names, {'shoulder', 'arm', 'palm', 'thumb'}, fused_too=True))  # 接縫的接觸陰影（殼緣、腰繩、盤子、腳的接合處）；手臂一帶不吃 AO（D109 第四版）
    arm = lib.make_armature('KappaRig', {
        'root': ((0, 0, 0), (0, 0, 0.12), None),
        'body': ((0, 0, 0.14), (0, 0, 0.6), 'root'),
        'head': ((0, 0, 0.62), (0, 0, 1.1), 'body'),
        'armL': arm_bone(-1, 'kappa'),
        'armR': arm_bone(1, 'kappa'),
        'legL': ((-0.14, 0, 0.24), (-0.14, 0, 0.38), 'root'),
        'legR': ((0.14, 0, 0.24), (0.14, 0, 0.38), 'root'),
        'disc': (K_DISC, (K_DISC[0], K_DISC[1], K_DISC[2] + 0.16), 'root'),
    })
    lib.bind(body, arm)
    lib.bind(glow, arm)
    s = 0.6
    T = math.pi * 2
    lib.make_action(arm, 'walk', 16, {
        'legL': {1: {'rot': (s, 0, 0)}, 5: {'rot': (0, 0, 0), 'loc': (0, 0.05, 0)}, 9: {'rot': (-s, 0, 0), 'loc': (0, 0, 0)}, 13: {'rot': (0, 0, 0)}, 17: {'rot': (s, 0, 0)}},
        'legR': {1: {'rot': (-s, 0, 0)}, 5: {'rot': (0, 0, 0)}, 9: {'rot': (s, 0, 0)}, 13: {'rot': (0, 0, 0), 'loc': (0, 0.05, 0)}, 17: {'rot': (-s, 0, 0), 'loc': (0, 0, 0)}},
        'armL': {1: {'rot': (-0.5, 0, 0)}, 9: {'rot': (0.5, 0, 0)}, 17: {'rot': (-0.5, 0, 0)}},
        'armR': {1: {'rot': (0.1, 0, 0)}, 9: {'rot': (-0.1, 0, 0)}, 17: {'rot': (0.1, 0, 0)}},
        'body': {1: {'loc': (0, 0, 0), 'rot': (0.05, 0, 0.07)}, 5: {'loc': (0, 0.05, 0), 'rot': (0.05, 0, 0)}, 9: {'loc': (0, 0, 0), 'rot': (0.05, 0, -0.07)}, 13: {'loc': (0, 0.05, 0), 'rot': (0.05, 0, 0)}, 17: {'loc': (0, 0, 0), 'rot': (0.05, 0, 0.07)}},
        'head': {1: {'rot': (-0.03, 0, -0.06)}, 9: {'rot': (-0.03, 0, 0.06)}, 17: {'rot': (-0.03, 0, -0.06)}},
        'disc': {1: {'rot': (0, 0, 0), 'loc': (0, 0, 0)}, 5: {'rot': (0, T / 4, 0), 'loc': (0, 0.02, 0)}, 9: {'rot': (0, T / 2, 0), 'loc': (0, 0, 0)}, 13: {'rot': (0, T * 3 / 4, 0), 'loc': (0, 0.02, 0)}, 17: {'rot': (0, T, 0), 'loc': (0, 0, 0)}},
    })
    lib.make_action(arm, 'idle', 48, {
        'body': {1: {'loc': (0, 0, 0)}, 25: {'loc': (0, 0.014, 0)}, 49: {'loc': (0, 0, 0)}},
        'head': {1: {'rot': (0, 0, 0.03)}, 25: {'rot': (0.02, 0, -0.03)}, 49: {'rot': (0, 0, 0.03)}},
        'armL': {1: {'rot': (0, 0, 0)}, 25: {'rot': (0.05, 0, 0)}, 49: {'rot': (0, 0, 0)}},
        'disc': {1: {'rot': (0, 0, 0), 'loc': (0, 0, 0)}, 13: {'rot': (0, T / 4, 0), 'loc': (0, 0.025, 0)}, 25: {'rot': (0, T / 2, 0), 'loc': (0, 0, 0)}, 37: {'rot': (0, T * 3 / 4, 0), 'loc': (0, 0.025, 0)}, 49: {'rot': (0, T, 0), 'loc': (0, 0, 0)}},
    })
    joints.run_fused(body, arm, fused_spec('kappa', ['body'], ['leg'], hand_parts=['palm'], hand_smooth=True, front_check=True, shoulder_check=True, neck_x=0.13, flat_check=True), names, '河童' + ('' if not form else f'（化身{form}）'))
    lib.export_glb(OUT + '/kappa' + ('' if not form else f'-f{form}') + '.glb', [body, glow, arm], animations=True)
    joints.export_ids(body, arm, IDS + '/' + 'kappa' + ('' if not form else f'-f{form}') + '-ids.glb', [glow])  # 接縫檢查用的零件分類版（docs/29 4e 第 7 項；不進遊戲）
    return sum(len(p.vertices) - 2 for o in (body, glow) for p in o.data.polygons)  # 三角形


# ── 赤鬼（docs/35 ⑤）：紅皮膚、兩根圓頭的角、深色捲髮、虎皮腰布、右手扛金棒；化身一角變長＋金手環、化身二身上火紋＋背後雷鼓環 ──
O_SKIN = '#d9503f'
O_SKIN_D = '#b8382c'
O_HAIR = '#3a2620'
O_HAIR_TEX = '#43302a'  # 捲髮貼圖（平均約 0.88）乘上去之後和舊的 O_HAIR 差不多亮
O_HORN = '#f4e6c8'
O_TIGER = '#f2c14e'
O_STRIPE = '#3a2a1e'
O_CLUB = '#5a4a3e'
O_STUD = '#c9c2b0'
O_MARK = '#ffcf5a'
O_DRUM = '#ff8a3a'
O_OBI = '#7a5a3a'  # 腰上的粗繩
O_IRON = '#3c3a40'  # 金棒的鐵箍
ONI_SPEC = {'head': ['head'], 'hair': ['hair'], 'eyes': ['eye'], 'mouth': ['mouth'], 'loose_ok': ['drum', 'drumring'], 'max_tris': PLAYER_MAX_TRIS}  # 階段 C 第三批：改前 8676／9252／11540（暫定上限 12000）


def oni_hairline(x, y):
    """赤鬼的頭髮：一頂蓬蓬的捲髮，前面露出額頭（角從額頭上方長出來）、兩側蓋到耳朵上、後面到後頸；邊緣一撮一撮的波浪"""
    f = smooth((-y + 0.05) / 0.35)
    wave = 0.022 * math.cos(11 * math.atan2(x, -y))
    return 0.93 + (1.08 - 0.93) * f + wave


def build_oni(form=0):
    """form 1 = 化身一「大鬼」（角變長、金手環、金棒加金箍）；2 = 化身二「鬼神」（再加身上發光火紋、背後一圈雷鼓）。"""
    lib.reset()
    paint_atlas.paint(OUT.rsplit('/', 1)[0] + '/textures', 'oni')  # 貼圖集（docs/37 第二批）
    b = Builder(atlas_white=rect_uv(CA['white'], 0.5, 0.5))
    cyl = lambda key: ('cyl', lambda s_, t_: rect_uv(CA[key], s_, t_))  # noqa: E731
    # 身體：寬一點、胸前淺一點的紅
    # 三角形（D109 第四版）：手臂 16 段、手掌 12×10 多出約 1000 個，從遠處看不到的地方省：身體 22 段、胸 14、虎皮 22、腰繩 20、金棒的釘 5×3、鐵箍 12、腳 10×5、手環 10、化身二的鼓 8×5、腰帶 24、鼓環 28
    b.sphere('torso', 0.33, (0, 0, 0.42), O_SKIN, 'body', scale=(1.12, 0.96, 1.02), seg=22, rings=16)
    b.sphere('chest', 0.24, (0, -0.11, 0.48), O_SKIN_D, 'body', scale=(1.0, 0.7, 0.8), seg=14, rings=10)
    # 虎皮腰布：腰下一圈黃底、三條深色條紋
    # 虎皮（第二版）：條紋畫在貼圖上（第一版是幾顆深色球，近看像斑點）
    b.uv(cyl('robe')).sphere('cloth', 0.335, (0, 0, 0.3), O_TIGER, 'body', scale=(ONI_CLOTH_SX, 1.0, 0.52), seg=22, rings=10)  # 第十版：正面不比軀幹寬（1.14 → ONI_CLOTH_SX）
    # 和風配件（docs/37 7.12）：虎皮腰布上緣一條粗繩腰帶＋前面的結與兩條垂繩
    b.torus('obi', 0.335, 0.026, (0, 0, 0.45), O_OBI, 'body', seg=20, tube=4, scale=(1.1, 0.97, 1))
    b.sphere('obiknot', 0.05, (0, -0.325, 0.45), O_OBI, 'body', scale=(1.3, 0.8, 1), seg=8, rings=5)
    for sx in (-1, 1):
        b.box('obitail', (0.025, 0.02, 0.14), (sx * 0.035, -0.33, 0.38), O_OBI, 'body', rot=(0.1, 0, sx * 0.18))
    b.sphere('neck', 0.14, (0, 0, 0.66), O_SKIN, 'body', seg=10, rings=6)
    # 手（D109）：從肩膀長出來、自然下垂（build_arm）；左手握拳垂著，右手垂著握住金棒、棒身靠在右肩後面
    for sx, bone in ((-1, 'armL'), (1, 'armR')):
        if sx > 0:
            # 第七版：右手是繞著金棒的握拳，棒從拳頭中間穿過去
            shr, drr = arm_dir(sx, 'oni')
            pcr = shr + drr * palm_at('oni')
            sh, dr, hand = build_arm(b, sx, bone, 'oni', O_SKIN, O_SKIN, grip=(tuple((ONI_CLUB_TOP - pcr).normalized()), ONI_GRIP_HOLE))
            grip = hand
        else:
            sh, dr, hand = build_arm(b, sx, bone, 'oni', O_SKIN, O_SKIN)
        if form:
            # 化身：金手環（手腕上）
            tw, wr = ARMS['oni']['tube'][-1]
            b.torus('bangle', wr + 0.01, 0.02, tuple(sh + dr * (tw - 0.035)), GOLD, bone, rot=tuple(Vector((0, 0, 1)).rotation_difference(dr).to_euler()), seg=10, tube=4)
    # D109 第六版：軀幹＋胸＋脖子＋肩頭＋手臂＋連指手套融成一個網格（體素 7 公釐 → 平滑 → 減面），肩膀的骨頭權重有 5 公分左右的漸變帶
    # 第九版：軀幹＋脖子＋手臂是 SDF 平滑聯集（sdf_body），surface nets 網格化、解析法線；手照第七版另外接在手腕
    fused = fuse.fuse(b, {'torso', 'chest', 'neck', 'arm'}, 'body', tris=FUSE_TRIS['oni'], sdf=sdf_body('oni'), **fuse_bands('oni'))
    wrist_normals(b, 'oni', fused)
    # 金棒：右手握著，斜斜往上扛（前端粗、一圈圈的釘）
    # 扛在右肩、往後斜（側面看在頭的後面，不會擋到臉：轉檯圖第 3 格抓到的）；D109：握在下垂的右手裡，往上經過肩膀外側、靠到肩後
    c1 = ONI_CLUB_TOP
    c0 = grip - (c1 - grip).normalized() * 0.1  # 第七版：棒身的中心線穿過拳頭中心
    rod(b, 'club', c0, c1, 0.05, 0.1, O_CLUB, 'armR', seg=14)
    d = (c1 - c0)
    L = d.length
    dn = d.normalized()
    # 釘：沿棒身上半段，三圈各 6 顆，壓在表面上
    ax = Vector((1, 0, 0)).cross(dn).normalized()
    ay = dn.cross(ax).normalized()
    for r in range(3):
        t = 0.55 + r * 0.15
        rad = 0.05 + (0.1 - 0.05) * t
        ctr = c0 + d * t
        for k in range(6):
            a = k / 6 * math.pi * 2 + r * 0.5
            pt = ctr + (ax * math.cos(a) + ay * math.sin(a)) * rad
            b.sphere('stud', 0.026, tuple(pt), O_STUD, 'armR', seg=5, rings=3)
    for t in (0.72, 0.9):  # 金棒的鐵箍（兩圈深色鐵帶，一般就有；化身再加金箍）
        b.torus('ironband', 0.05 + 0.05 * t + 0.008, 0.014, tuple(c0 + d * t), O_IRON, 'armR', rot=(math.acos(max(-1, min(1, dn.z))), 0, -math.atan2(dn.x, dn.y)), seg=12, tube=4)
    if form:
        b.torus('clubband', 0.085, 0.02, tuple(c0 + d * 0.45), GOLD, 'armR', rot=(math.acos(max(-1, min(1, dn.z))), 0, -math.atan2(dn.x, dn.y)), seg=12, tube=4)
    # 腳：短腿＋大腳
    for sx, bone in ((-1, 'legL'), (1, 'legR')):
        rod(b, 'leg', (sx * 0.15, 0, 0.22), (sx * 0.15, -0.02, 0.08), 0.095, 0.085, O_SKIN, bone, seg=10)
        b.sphere('foot', 0.13, (sx * 0.15, -0.08, 0.06), O_SKIN_D, bone, scale=(1.0, 1.4, 0.5), seg=10, rings=5)
    # 頭：同一套臉的規則；嘴是咧開的小嘴＋兩顆小獠牙
    b.sphere('head', HR, (0, 0, HC_Z), O_SKIN, 'head', scale=HS, seg=32, rings=24)  # 32×20 → 24×16（減面，同提燈小僧）
    b.uv(cyl('hair'))
    hair_shell(b, 'hair', oni_hairline, O_HAIR_TEX, seg=(44, 28))
    # 第二版（docs/37 第二批）：眼睛（粗眉、金色虹彩）、腮紅、咧開的嘴＋兩顆小獠牙都是畫出來的
    for sx in (-1, 1):
        decal(b, 'eye', sx * 0.14, 0.9, EYE_W, EYE_H, CA['eyeR' if sx > 0 else 'eyeL'], lift=0.002, n=(4, 4))
        decal(b, 'blush', sx * 0.27, 0.765, 0.12, 0.08, CA['blush'], lift=0.001, n=(3, 3))
    decal(b, 'mouth', 0.0, 0.738, 0.1, 0.064, CA['mouth'], n=(5, 4))
    # 角：從頭髮上方長出來（底部埋進頭裡、圓頭不尖）；化身一更長、稍微往外彎
    hl = 0.2 if not form else 0.28
    for sx in (-1, 1):
        hx, hy = sx * 0.17, -0.08
        hz = HC_Z + HR * HS[2] * 0.72
        b.lathe('horn', [(0.0, 0.0), (0.075, 0.0), (0.065, hl * 0.5), (0.04, hl * 0.85), (0.0, hl)], (hx, hy, hz), (O_HORN, '#f2c14e') if form else O_HORN, 'head', seg=10, rot=(0, sx * (0.28 if not form else 0.38), 0))
    g = Builder()
    if form >= 2:
        # 鬼神：腰上一條發光的金色注連繩（胸前三顆發光點在轉檯圖上看起來像斑點，改成繩）
        g.torus('belt', 0.35, 0.04, (0, 0, 0.36), O_MARK, 'body', scale=(1.1, 0.96, 1), seg=24, tube=5)
        # 背後一圈雷鼓（不接觸身體，像風神雷神的鼓環）
        g.torus('drumring', 0.55, 0.025, (0, 0.34, 0.95), O_DRUM, 'body', rot=(math.pi / 2, 0, 0), seg=24, tube=5)
        for k in range(6):
            a = k / 6 * math.pi * 2
            g.sphere('drum', 0.09, (math.cos(a) * 0.55, 0.34, 0.95 + math.sin(a) * 0.55), O_DRUM, 'body', scale=(1, 0.6, 1), seg=6, rings=4)
    audit.run(b.parts + g.parts, ONI_SPEC, '赤鬼' + ('' if not form else f'（化身{form}）'))
    humans_jp.tri_report(b)
    humans_jp.tri_report(g)
    bake.shade_face(b.parts, {'head', 'eye', 'blush', 'mouth'}, HC_Z, HR)  # 臉的暖色陰影（docs/37 7.9）
    names = joints.tag(b.parts)  # 關節稽核要分得出哪個頂點是哪個零件
    body = b.join('AkaOni')
    bake.bake_ao(body, fade=arm_ao_fade(body, names, {'shoulder', 'arm', 'palm', 'thumb'}, fused_too=True))  # 接縫的接觸陰影（腰帶、腰布、手環、角根、頭髮邊）；手臂一帶不吃 AO（D109 第四版：兩側暗度不同會看到接縫）
    objs = [body]
    glowobj = None
    if g.parts:
        glowobj = g.join('GlowOni')
        objs.append(glowobj)
    arm = lib.make_armature('OniRig', {
        'root': ((0, 0, 0), (0, 0, 0.12), None),
        'body': ((0, 0, 0.14), (0, 0, 0.62), 'root'),
        'head': ((0, 0, 0.64), (0, 0, 1.12), 'body'),
        'armL': arm_bone(-1, 'oni'),
        'armR': arm_bone(1, 'oni'),
        'legL': ((-0.15, 0, 0.24), (-0.15, 0, 0.38), 'root'),
        'legR': ((0.15, 0, 0.24), (0.15, 0, 0.38), 'root'),
    })
    for o in objs:
        lib.bind(o, arm)
    s = 0.55
    lib.make_action(arm, 'walk', 16, {
        'legL': {1: {'rot': (s, 0, 0)}, 5: {'rot': (0, 0, 0), 'loc': (0, 0.05, 0)}, 9: {'rot': (-s, 0, 0), 'loc': (0, 0, 0)}, 13: {'rot': (0, 0, 0)}, 17: {'rot': (s, 0, 0)}},
        'legR': {1: {'rot': (-s, 0, 0)}, 5: {'rot': (0, 0, 0)}, 9: {'rot': (s, 0, 0)}, 13: {'rot': (0, 0, 0), 'loc': (0, 0.05, 0)}, 17: {'rot': (-s, 0, 0), 'loc': (0, 0, 0)}},
        'armL': {1: {'rot': (-0.45, 0, 0)}, 9: {'rot': (0.45, 0, 0)}, 17: {'rot': (-0.45, 0, 0)}},
        'armR': {1: {'rot': (0.08, 0, 0)}, 9: {'rot': (-0.08, 0, 0)}, 17: {'rot': (0.08, 0, 0)}},
        'body': {1: {'loc': (0, 0, 0), 'rot': (0.05, 0, 0.06)}, 5: {'loc': (0, 0.05, 0), 'rot': (0.05, 0, 0)}, 9: {'loc': (0, 0, 0), 'rot': (0.05, 0, -0.06)}, 13: {'loc': (0, 0.05, 0), 'rot': (0.05, 0, 0)}, 17: {'loc': (0, 0, 0), 'rot': (0.05, 0, 0.06)}},
        'head': {1: {'rot': (-0.03, 0, -0.05)}, 9: {'rot': (-0.03, 0, 0.05)}, 17: {'rot': (-0.03, 0, -0.05)}},
    })
    lib.make_action(arm, 'idle', 48, {
        'body': {1: {'loc': (0, 0, 0)}, 25: {'loc': (0, 0.014, 0)}, 49: {'loc': (0, 0, 0)}},
        'head': {1: {'rot': (0, 0, 0.03)}, 25: {'rot': (0.02, 0, -0.03)}, 49: {'rot': (0, 0, 0.03)}},
        'armR': {1: {'rot': (0, 0, 0)}, 25: {'rot': (-0.06, 0, 0)}, 49: {'rot': (0, 0, 0)}},
    })
    joints.run_fused(body, arm, fused_spec('oni', ['body'], ['leg'], hand_parts=['palm'], hand_smooth=True, front_check=True, shoulder_check=True, neck_x=0.14, flat_check=True, gap_check=True, gap_parts=('cloth', 'obi', 'obiknot', 'obitail'), cloth_part='cloth'), names, '赤鬼' + ('' if not form else f'（化身{form}）'))
    lib.export_glb(OUT + '/aka-oni' + ('' if not form else f'-f{form}') + '.glb', objs + [arm], animations=True)
    joints.export_ids(body, arm, IDS + '/' + 'aka-oni' + ('' if not form else f'-f{form}') + '-ids.glb', objs[1:])  # 接縫檢查用的零件分類版（docs/29 4e 第 7 項；不進遊戲）
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)  # 三角形


# ── 人類敵人共用的小工具（造型本身在 tools/blender/humans_jp.py，docs/37 7.8）：頭的大小、膚色、髮際線、裹頭的邊緣、匯出 ──
V_SKIN = '#f8dcbc'  # 敵人頭的膚色（humans_jp 的貼片底色要和它一樣）


def enemy_hairline(x, y):
    """敵人的髮際線（相對頭的大小）：前面到額頭、兩側在耳朵上方、後面到後頸"""
    yn = -y / (HR * HS[1])
    f = smooth((yn + 0.05) / 0.9)
    front = HC_Z + HR * (0.5 - 0.18 * smooth(abs(x) / (0.8 * HR)))
    back = HC_Z - HR * 0.45
    return back + (front - back) * f


def finish_enemy(b, spec, label, name, fname):
    audit.run(b.parts, spec, label)
    ob = b.join(name)
    lib.export_glb(OUT + '/' + fname, [ob], animations=False)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    use_head(0.94, 0.36, (1.1, 0.98, 0.96))
    return tris


def hood_line(x, y):
    """裹頭的邊緣：前面在額頭（和頭髮一樣），兩側與後面一路包到脖子（只露出臉）"""
    yn = -y / (HR * HS[1])
    f = smooth((yn + 0.05) / 0.9)
    front = HC_Z + HR * (0.45 - 0.12 * smooth(abs(x) / (0.8 * HR)))
    back = HC_Z - HR * 0.95
    return back + (front - back) * f


def build_torii():
    lib.reset()
    b = Builder()
    for sx in (-1, 1):
        b.cone('base', 0.3, 0.26, 0.22, (sx * 1.25, 0, 0.11), STONE, seg=14)
        b.cone('basering', 0.24, 0.22, 0.12, (sx * 1.25, 0, 0.28), DARK, seg=14)
        rod(b, 'pillar', (sx * 1.25, 0, 0.3), (sx * 1.17, 0, 3.0), 0.17, 0.145, VERMILION, None, seg=14)
        # 貫的楔子
        b.box('wedge', (0.1, 0.42, 0.12), (sx * 1.42, 0, 2.28), DARK, bevel=0.01)
    b.box('nuki', (3.1, 0.16, 0.2), (0, 0, 2.28), VERMILION, bevel=0.02)
    b.box('gaku', (0.34, 0.1, 0.46), (0, 0, 2.62), DARK, bevel=0.02)
    b.box('gakuin', (0.24, 0.12, 0.34), (0, -0.005, 2.62), '#e9c46a', bevel=0.01)
    # 島木與笠木：兩端往上翹（把方塊的頂點依 x 的平方抬高）
    for name, size, z, color, lift in (('shimaki', (3.5, 0.24, 0.2), 3.02, VERMILION, 0.05), ('kasagi', (4.0, 0.36, 0.16), 3.2, DARK, 0.075)):
        ob = b.box(name, size, (0, 0, z), color, bevel=0.03)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > 1.0], cuts=10)
        for v in bm.verts:
            v.co.z += lift * (v.co.x / (size[0] / 2)) ** 2 * 2.2
        bm.to_mesh(ob.data)
        bm.free()
        attr = ob.data.color_attributes.get('Color') or ob.data.color_attributes.new(name='Color', type='FLOAT_COLOR', domain='CORNER')
        col = lib.hex_color(color)
        for d in attr.data:
            d.color = col
    # 注連繩與紙垂
    for i in range(12):
        x = -1.05 + i * (2.1 / 11)
        sag = 0.12 * (1 - ((x / 1.05) ** 2))
        b.sphere('rope', 0.07, (x, -0.02, 2.05 - sag), ROPE, scale=(1.5, 1, 1), seg=8, rings=6)
    for x in (-0.6, 0, 0.6):
        sag = 0.12 * (1 - ((x / 1.05) ** 2))
        for k in range(3):
            b.box('shide', (0.1, 0.012, 0.11), (x + (0.04 if k % 2 else -0.04), -0.03, 1.93 - sag - k * 0.1), WHITE, rot=(0, 0, 0))
    ob = b.join('Torii')
    lib.export_glb(OUT + '/torii.glb', [ob], animations=False)
    return len(ob.data.polygons)


# ── 場景道具（docs/37 第一批）：石燈籠、木柵欄 ──
# 遊戲端用場景的貼圖材質（src/art/worldMaterial.ts：三向投影的岩石／木頭細節貼圖）；哪一層寫在頂點色的 alpha：0.125 + 0.25 × 層（2 = 岩石、3 = 木頭）
def layer_color(h, layer):
    c = lib.hex_color(h)
    return (c[0], c[1], c[2], 0.125 + 0.25 * layer)


ROCK, WOODL = 2, 3
LANTERN_STONE = '#a39d90'
LANTERN_STONE_D = '#8c8678'
MOSS = '#7d8a5e'


def build_stone_lantern():
    """春日型石燈籠（約 1.6 公尺）：六角的基礎、圓柱（中間一圈節）、中台、火袋（六根細柱，中間是發光的燈室）、六角的笠（角往上翹）、寶珠。"""
    lib.reset()
    b = Builder()
    st = layer_color(LANTERN_STONE, ROCK)
    sd = layer_color(LANTERN_STONE_D, ROCK)
    b.lathe('kiso', [(0.38, 0.0), (0.38, 0.1), (0.33, 0.14), (0.2, 0.18)], (0, 0, 0), st, seg=6, rot=(0, 0, math.pi / 6))
    b.lathe('kisomoss', [(0.36, 0.0), (0.395, 0.01), (0.395, 0.055), (0.36, 0.075)], (0, 0, 0), layer_color(MOSS, ROCK), seg=6, rot=(0, 0, math.pi / 6))
    b.cone('sao', 0.1, 0.12, 0.66, (0, 0, 0.17 + 0.33), st, seg=12, caps=False)
    b.torus('fushi', 0.115, 0.022, (0, 0, 0.5), sd, seg=12, tube=5)
    b.lathe('chudai', [(0.14, 0.82), (0.24, 0.86), (0.3, 0.9), (0.3, 0.95)], (0, 0, 0), st, seg=6, rot=(0, 0, math.pi / 6))
    # 火袋：上下兩片六角板＋六根細柱（中間看得到發光的燈室）
    b.lathe('hibot', [(0.24, 0.95), (0.24, 0.99)], (0, 0, 0), sd, seg=6, rot=(0, 0, math.pi / 6))
    b.lathe('hitop', [(0.25, 1.24), (0.25, 1.28)], (0, 0, 0), sd, seg=6, rot=(0, 0, math.pi / 6))
    for k in range(6):
        a = k * math.pi / 3
        b.cone('hashira', 0.032, 0.032, 0.27, (math.cos(a) * 0.215, math.sin(a) * 0.215, 1.115), st, seg=6)
    # 笠：六角、邊緣往外延伸，六個角往上翹（蕨手）
    hat = b.lathe('kasa', [(0.47, 1.28), (0.47, 1.31), (0.36, 1.36), (0.2, 1.43), (0.07, 1.48)], (0, 0, 0), st, seg=6, rot=(0, 0, math.pi / 6))
    for v in hat.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        if r > 0.4:
            v.co.z += 0.045
    for k in range(6):
        a = k * math.pi / 3 + math.pi / 6
        b.sphere('warabite', 0.035, (math.cos(a) * 0.47, math.sin(a) * 0.47, 1.365), st, seg=6, rings=4)
    b.cone('ukebana', 0.05, 0.08, 0.06, (0, 0, 1.5), sd, seg=12)
    b.sphere('hoju', 0.07, (0, 0, 1.57), st, scale=(1, 1, 1.15), seg=10, rings=6)
    b.cone('hojutip', 0.0, 0.04, 0.06, (0, 0, 1.66), st, seg=10)
    g = Builder()
    g.lathe('light', [(0.175, 0.985), (0.175, 1.245)], (0, 0, 0), layer_color('#ffcf7a', ROCK), seg=6, rot=(0, 0, math.pi / 6))
    audit.run_prop(b.parts + g.parts, {'max_tris': 1000}, '石燈籠')  # 一張地圖約 16 座，按區塊合併成少數幾個網格（worldView）
    ob = b.join('StoneLantern')
    gl = g.join('GlowLantern')
    lib.export_glb(OUT + '/stone-lantern.glb', [ob, gl], animations=False)
    return len(ob.data.polygons)


def build_fence():
    """四目垣風的木柵欄（一段 2 公尺、高 0.85）：三根方柱、三條橫的竹子、直的竹子，交叉處綁黑繩。沿 X 軸。"""
    lib.reset()
    b = Builder()
    post = layer_color('#7a5234', WOODL)
    bamboo = layer_color('#c2ad72', WOODL)
    rope = layer_color('#3a2a24', WOODL)
    for x in (-1.0, 0.0, 1.0):
        b.box('post', (0.09, 0.09, 0.9), (x, 0, 0.45), post, bevel=0.015)
        b.cone('postcap', 0.0, 0.07, 0.05, (x, 0, 0.92), post, seg=4, rot=(0, 0, math.pi / 4))
    for z in (0.3, 0.62):
        rod(b, 'rail', (-1.04, 0.06, z), (1.04, 0.06, z), 0.024, 0.024, bamboo, None, seg=8)
    for k in range(8):
        x = -0.875 + k * 0.25
        rod(b, 'slat', (x, 0.1, 0.04), (x, 0.1, 0.82), 0.018, 0.016, bamboo, None, seg=6)
        b.sphere('tie', 0.026, (x, 0.08, 0.62), rope, scale=(1, 0.9, 1.3), seg=6, rings=4)
    audit.run_prop(b.parts, {'max_tris': 900}, '木柵欄')
    ob = b.join('Fence')
    lib.export_glb(OUT + '/fence.glb', [ob], animations=False)
    return len(ob.data.polygons)



# ── 古代日本的村落（docs/37 第 7 節 A1）：地圖外圈的建築、石垣、水井、米俵、樹 ──
# 全部用場景貼圖材質（worldMaterial）；層：None = 草（茅草、樹葉也用它當紋理）、0 泥土（灰泥）、1 石板（石垣）、2 岩石（瓦）、3 木頭。
# 名字以 Glow 開頭的零件 = 窗戶的燈光、吊燈籠（遊戲端用 aGlow 合併進同一個網格，不多一次 draw call）。
PLASTER = '#e6dcc4'
PLASTER_W = '#f2eee2'
TIMBER = '#5c3e2a'
TIMBER_L = '#8a6440'
THATCH = '#b39456'
THATCH_D = '#7d6438'
KAWARA = '#525a6a'
KAWARA_D = '#3a404c'
FOUND = '#8d877a'
WINDOW = '#ffb45a'
LANTERN_RED = '#ff6a3a'


def lay(h, layer=None):
    """layer None = 草（alpha 1）"""
    c = lib.hex_color(h)
    return c if layer is None else (c[0], c[1], c[2], 0.125 + 0.25 * layer)


DIRT, STONEL, ROCKL, WOODL2 = 0, 1, 2, 3


def gable_roof(b, W, D, eave, ridge, color, over=0.45, thick=0.14, rows=3, ridge_color=None):
    """切妻屋根：屋脊沿 X 軸；兩片屋面＋瓦的橫條＋屋脊"""
    half = D / 2 + over
    drop = (ridge - eave) / (D / 2)
    ang = math.atan(drop)
    ze = ridge - drop * half
    ln = math.hypot(half, ridge - ze)
    for sy in (-1, 1):
        b.box('roof', (W + 2 * over, ln, thick), (0, sy * half / 2, (ridge + ze) / 2 + thick / 2), color, rot=(-sy * ang, 0, 0), bevel=0.02)
        for k in range(rows):
            t = (k + 0.6) / (rows + 0.3)
            y = sy * half * t
            z = ridge - drop * half * t + thick + 0.01
            rod(b, 'tile', (-W / 2 - over, y, z), (W / 2 + over, y, z), 0.04, 0.04, color, None, seg=5)
    rod(b, 'ridge', (-W / 2 - over - 0.05, 0, ridge + thick + 0.06), (W / 2 + over + 0.05, 0, ridge + thick + 0.06), 0.11, 0.11, ridge_color or color, None, seg=8)


def walls(b, W, D, H, plaster=PLASTER, band=0.7):
    """土壁＋木的柱與橫樑＋下半部的木板（腰板）＋石的基礎"""
    b.box('found', (W + 0.3, D + 0.3, 0.26), (0, 0, 0.13), lay(FOUND, STONEL))
    b.box('wall', (W, D, H), (0, 0, 0.26 + H / 2), lay(plaster, DIRT), bevel=0.02)
    b.box('koshi', (W + 0.04, D + 0.04, band), (0, 0, 0.26 + band / 2), lay(TIMBER, WOODL2))
    for x in (-W / 2, 0, W / 2):
        for y in (-D / 2, D / 2):
            b.box('post', (0.16, 0.16, H), (x, y, 0.26 + H / 2), lay(TIMBER, WOODL2))
    for y in (-D / 2, D / 2):
        b.box('beam', (W + 0.1, 0.17, 0.18), (0, y, 0.26 + H - 0.09), lay(TIMBER, WOODL2))


def window(b, g, x, z, w, h, front_y, bars=4):
    """發光的窗戶（障子透出的燈光）＋木格子"""
    g.box('Glowwin', (w, 0.04, h), (x, front_y - 0.01, z), lay(WINDOW))
    for k in range(bars + 1):
        xx = x - w / 2 + w * k / bars
        b.box('lattice', (0.045, 0.07, h + 0.06), (xx, front_y - 0.04, z), lay(TIMBER, WOODL2))
    b.box('sill', (w + 0.12, 0.09, 0.06), (x, front_y - 0.04, z - h / 2 - 0.03), lay(TIMBER, WOODL2))
    b.box('lintel', (w + 0.12, 0.09, 0.06), (x, front_y - 0.04, z + h / 2 + 0.03), lay(TIMBER, WOODL2))


def hanging_lantern(b, g, pos, s=1.0):
    p = Vector(pos)
    rod(b, 'lhook', p + Vector((0, 0, 0.32 * s)), p + Vector((0, 0, 0.2 * s)), 0.012, 0.012, lay(TIMBER, WOODL2), None, seg=4)
    b.cone('lcap', 0.09 * s, 0.11 * s, 0.05 * s, tuple(p + Vector((0, 0, 0.2 * s))), lay('#2b2530', WOODL2), seg=8)
    b.cone('lcapb', 0.11 * s, 0.09 * s, 0.05 * s, tuple(p + Vector((0, 0, -0.2 * s))), lay('#2b2530', WOODL2), seg=8)
    g.sphere('Glowlamp', 0.16 * s, tuple(p), lay(LANTERN_RED), scale=(1, 1, 1.25), seg=10, rings=7)


def finish_prop(b, g, label, fname, max_tris):
    audit.run_prop(b.parts + g.parts, {'max_tris': max_tris}, label)
    obs = [b.join(fname.replace('-', '_'))]
    if g.parts:
        obs.append(g.join('Glow' + fname.replace('-', '_')))
    lib.export_glb(OUT + '/village/' + fname + '.glb', obs, animations=False)
    return sum(len(o.data.polygons) for o in obs)


def build_minka():
    """茅葺きの農家（6×4.2 公尺）：土壁＋木柱、厚厚的寄棟茅草屋頂（八角車削再壓扁成長方形，邊緣圓潤）、屋脊的棟、兩扇發光的窗"""
    lib.reset()
    b, g = Builder(), Builder()
    W, D, H = 6.0, 4.2, 2.0
    walls(b, W, D, H)
    window(b, g, -1.4, 1.35, 1.2, 0.7, -D / 2)
    window(b, g, 1.5, 1.35, 0.9, 0.7, -D / 2, bars=3)
    b.box('door', (1.0, 0.06, 1.55), (0.15, -D / 2 - 0.03, 0.26 + 0.78), lay(TIMBER_L, WOODL2))
    eave = 0.26 + H - 0.05
    roof = b.lathe('thatch', [(1.0, 0.0), (1.0, 0.22), (0.62, 1.3), (0.2, 2.15), (0.0, 2.25)], (0, 0, eave), lay(THATCH), seg=8, rot=(0, 0, math.pi / 8), scale=((W / 2 + 0.7) / 0.924, (D / 2 + 0.7) / 0.924, 1))
    b.box('mune', (W * 0.55, 0.55, 0.32), (0, 0, eave + 2.05), lay(THATCH_D), bevel=0.08)
    for x in (-W * 0.22, 0, W * 0.22):
        rod(b, 'munepin', (x, -0.3, eave + 2.1), (x, 0.3, eave + 2.1), 0.05, 0.05, lay(TIMBER, WOODL2), None, seg=5)
    return finish_prop(b, g, '農家（茅草）', 'minka', 1000)


def build_machiya():
    """瓦屋頂的町屋（5×4 公尺、兩層樓的低矮版）：正面整排格子窗透出燈光、屋簷下吊一盞紅燈籠"""
    lib.reset()
    b, g = Builder(), Builder()
    W, D, H = 5.0, 4.0, 2.4
    walls(b, W, D, H, band=0.5)
    window(b, g, -1.05, 1.3, 1.7, 0.85, -D / 2, bars=5)
    window(b, g, 1.25, 1.3, 1.3, 0.85, -D / 2, bars=4)
    window(b, g, 0.0, 2.25, 3.2, 0.32, -D / 2, bars=6)
    b.box('noren', (0.9, 0.05, 0.55), (1.25, -D / 2 - 0.12, 2.05), lay('#2c3a6a', DIRT))
    gable_roof(b, W, D, 0.26 + H, 0.26 + H + 1.25, lay(KAWARA, ROCKL), over=0.55, rows=2, ridge_color=lay(KAWARA_D, ROCKL))
    # 一樓的小屋簷（庇）
    b.box('hisashi', (W + 0.3, 0.9, 0.08), (0, -D / 2 - 0.42, 1.95), lay(KAWARA, ROCKL), rot=(0.32, 0, 0))
    hanging_lantern(b, g, (-W / 2 + 0.35, -D / 2 - 0.62, 1.45))
    return finish_prop(b, g, '町屋（瓦）', 'machiya', 1200)


def build_kura():
    """土藏（倉庫，3.6×3 公尺、高）：白灰泥、下半部深色、瓦屋頂、一個小鐵窗"""
    lib.reset()
    b, g = Builder(), Builder()
    W, D, H = 3.6, 3.0, 3.1
    b.box('found', (W + 0.3, D + 0.3, 0.3), (0, 0, 0.15), lay(FOUND, STONEL))
    b.box('wall', (W, D, H), (0, 0, 0.3 + H / 2), lay(PLASTER_W, DIRT), bevel=0.04)
    b.box('namako', (W + 0.04, D + 0.04, 1.0), (0, 0, 0.8), lay('#3c3f48', ROCKL))
    b.box('mado', (0.6, 0.1, 0.55), (0, -D / 2 - 0.02, 2.7), lay('#2b2530', WOODL2))
    gable_roof(b, W, D, 0.3 + H, 0.3 + H + 1.0, lay(KAWARA, ROCKL), over=0.4, rows=2, ridge_color=lay(KAWARA_D, ROCKL))
    return finish_prop(b, g, '土藏', 'kura', 800)


def build_hokora():
    """小社殿（2.2×1.8 公尺）：石的基壇、高床、木的社殿、大屋簷、屋脊上的千木與鰹木、兩盞吊燈籠"""
    lib.reset()
    b, g = Builder(), Builder()
    b.box('kidan', (3.0, 2.6, 0.45), (0, 0, 0.225), lay(FOUND, STONEL), bevel=0.04)
    for x in (-0.95, 0.95):
        for y in (-0.75, 0.75):
            b.box('legs', (0.14, 0.14, 0.6), (x, y, 0.75), lay(TIMBER_L, WOODL2))
    b.box('floor', (2.4, 2.0, 0.12), (0, 0, 1.1), lay(TIMBER_L, WOODL2))
    b.box('body', (2.0, 1.6, 1.3), (0, 0, 1.8), lay('#b8452e', WOODL2), bevel=0.03)
    b.box('doors', (1.0, 0.06, 0.95), (0, -0.82, 1.7), lay('#6a4630', WOODL2))
    # 階梯：三段實心的台階（每段往下伸進下一段／基壇，彼此相交）
    for (y0, y1, z0, z1) in ((-1.15, -1.45, 0.4, 1.06), (-1.4, -1.75, 0.3, 0.76), (-1.7, -2.05, 0.0, 0.46)):
        b.box('step', (1.0, abs(y1 - y0), z1 - z0), (0, (y0 + y1) / 2, (z0 + z1) / 2), lay(TIMBER_L, WOODL2))
    gable_roof(b, 2.0, 1.6, 2.45, 3.15, lay('#6e5a48', WOODL2), over=0.6, rows=2, ridge_color=lay(TIMBER, WOODL2))
    for sx in (-1, 1):
        x = sx * 1.6
        rod(b, 'chigi', (x, -0.35, 3.0), (x, 0.35, 3.75), 0.045, 0.045, lay(TIMBER, WOODL2), None, seg=5)
        rod(b, 'chigi', (x, 0.35, 3.0), (x, -0.35, 3.75), 0.045, 0.045, lay(TIMBER, WOODL2), None, seg=5)
    for x in (-0.6, 0.0, 0.6):
        rod(b, 'katsuogi', (x - 0.22, 0, 3.42), (x + 0.22, 0, 3.42), 0.07, 0.07, lay('#c9a24a', WOODL2), None, seg=6)
    for sx in (-1, 1):
        hanging_lantern(b, g, (sx * 1.05, -1.25, 2.0), 0.85)
    return finish_prop(b, g, '小社殿', 'hokora', 1200)


def build_ishigaki():
    """石垣（一段 4 公尺、高 1.3、往後斜）：石板貼圖用三向投影會在牆面上看到石塊"""
    lib.reset()
    b, g = Builder(), Builder()
    b.box('ishi', (4.0, 1.2, 0.8), (0, 0.15, 0.4), lay('#9a9384', STONEL), bevel=0.05)
    b.box('ishi2', (4.0, 1.0, 0.6), (0, 0.25, 1.0), lay('#948d7e', STONEL), bevel=0.05)
    b.box('ishitop', (4.05, 0.9, 0.18), (0, 0.25, 1.32), lay('#7f7a6c', STONEL))
    return finish_prop(b, g, '石垣', 'ishigaki', 400)


def build_well():
    """水井：石的井筒、兩根柱子撐一個小屋頂、吊桶"""
    lib.reset()
    b, g = Builder(), Builder()
    b.lathe('idozutsu', [(0.62, 0.0), (0.64, 0.7), (0.52, 0.74), (0.5, 0.45)], (0, 0, 0), lay('#8f897a', STONEL), seg=16)
    for sx in (-1, 1):
        b.box('idopost', (0.12, 0.12, 1.9), (sx * 0.7, 0, 0.95), lay(TIMBER, WOODL2))
    rod(b, 'idobar', (-0.78, 0, 1.6), (0.78, 0, 1.6), 0.04, 0.04, lay(TIMBER, WOODL2), None, seg=6)
    gable_roof(b, 1.5, 0.9, 1.85, 2.2, lay(KAWARA, ROCKL), over=0.25, rows=1)
    rod(b, 'rope', (0.1, 0, 1.58), (0.1, 0, 1.0), 0.012, 0.012, lay('#c9b48a', WOODL2), None, seg=4)
    b.lathe('oke', [(0.13, 0.82), (0.15, 1.02)], (0.1, 0, 0), lay(TIMBER_L, WOODL2), seg=10)
    return finish_prop(b, g, '水井', 'well', 700)


def build_tawara():
    """米俵堆（五袋）＋兩個木桶：放在建築旁邊"""
    lib.reset()
    b, g = Builder(), Builder()
    for (x, y, z) in ((-0.38, 0, 0.28), (0.38, 0, 0.28), (0, 0.55, 0.28), (0, 0, 0.72), (0.4, 0.55, 0.28)):
        b.cone('tawara', 0.28, 0.28, 0.75, (x, y, z), lay('#c9ad6a'), rot=(math.pi / 2, 0, 0), seg=9)
        b.cone('tawaraend', 0.2, 0.2, 0.79, (x, y, z), lay('#8a7040', WOODL2), rot=(math.pi / 2, 0, 0), seg=7)
    for x in (1.2, 1.75):
        b.lathe('taru', [(0.3, 0.0), (0.34, 0.35), (0.3, 0.7), (0.0, 0.7)], (x, -0.1, 0), lay(TIMBER_L, WOODL2), seg=10)
        b.torus('hoop', 0.335, 0.02, (x, -0.1, 0.35), lay('#3a2a24', WOODL2), seg=10, tube=4)
    return finish_prop(b, g, '米俵與木桶', 'tawara', 900)


def build_sakura():
    """櫻花樹（約 4.5 公尺）：彎曲的樹幹分兩枝、三團粉紅的花（草的貼圖當花的紋理）"""
    lib.reset()
    b, g = Builder(), Builder()
    bark = lay('#4a3428', WOODL2)
    rod(b, 'trunk', (0, 0, 0.04), (0.25, 0.1, 1.6), 0.24, 0.17, bark, None, seg=7)
    rod(b, 'trunk2', (0.25, 0.1, 1.55), (1.1, 0.2, 2.7), 0.16, 0.08, bark, None, seg=5)
    rod(b, 'trunk3', (0.25, 0.1, 1.55), (-0.7, -0.15, 2.9), 0.15, 0.08, bark, None, seg=5)
    for (c, r, col) in (((1.1, 0.2, 3.1), 1.1, '#f6b8cc'), ((-0.7, -0.15, 3.25), 1.2, '#f0a8c0'), ((0.2, 0.3, 3.9), 0.95, '#fbcad8')):
        b.sphere('hana', r, c, lay(col), scale=(1, 1, 0.78), seg=8, rings=5)
    return finish_prop(b, g, '櫻花', 'sakura', 420)


def build_pine():
    """松（約 5 公尺）：斜斜的樹幹、三層扁平的枝葉團（日本庭園的松）"""
    lib.reset()
    b, g = Builder(), Builder()
    bark = lay('#5a3a2a', WOODL2)
    rod(b, 'ptrunk', (0, 0, 0.045), (0.5, 0, 2.6), 0.22, 0.14, bark, None, seg=7)
    rod(b, 'ptrunk2', (0.5, 0, 2.55), (0.1, 0.1, 4.2), 0.14, 0.07, bark, None, seg=6)
    for (c, r, col) in (((0.9, 0.1, 2.45), 1.15, '#2f5c44'), ((-0.3, 0.0, 3.35), 1.05, '#386a4c'), ((0.2, 0.1, 4.25), 0.85, '#2a5440')):
        b.sphere('matsuba', r, c, lay(col), scale=(1, 0.95, 0.42), seg=8, rings=5)
    return finish_prop(b, g, '松', 'pine', 420)


def build_bamboo():
    """竹叢：五根竹子＋頂上的葉團"""
    lib.reset()
    b, g = Builder(), Builder()
    import random
    rnd = random.Random(5)
    for k in range(5):
        a = k / 5 * math.pi * 2
        x, y = math.cos(a) * rnd.uniform(0.15, 0.6), math.sin(a) * rnd.uniform(0.15, 0.6)
        h = rnd.uniform(4.0, 5.5)
        top = (x * 1.6 + rnd.uniform(-0.3, 0.3), y * 1.6 + rnd.uniform(-0.3, 0.3), h)
        rod(b, 'take', (x, y, 0.008), top, 0.07, 0.05, lay('#7aa05a', WOODL2), None, seg=5)
        b.sphere('takeha', 0.6, top, lay('#5e9a4e'), scale=(1, 1, 0.55), seg=7, rings=4)
    return finish_prop(b, g, '竹叢', 'bamboo', 700)


def build_iwa(variant):
    """有稜角的岩塊（docs/37 第 7 節 A2；取代圓的鵝卵石）：幾塊倒角的方塊斜斜疊在一起（不隨機推頂點：風格規則）。
    底面半徑約 1（遊戲端依障礙半徑縮放），高約 0.9；三種形狀讓同一張地圖看起來不重複。"""
    lib.reset()
    b, g = Builder(), Builder()
    col = lay('#8b8a86', ROCKL)
    cold = lay('#74736f', ROCKL)
    shapes = {
        0: [((1.5, 1.2, 0.9), (0, 0, 0.42), (0.12, 0.05, 0.3), col), ((0.9, 0.8, 0.7), (0.45, 0.25, 0.62), (0.3, -0.2, 0.9), cold), ((0.7, 0.6, 0.45), (-0.55, -0.3, 0.3), (-0.2, 0.1, -0.4), cold)],
        1: [((1.3, 1.5, 1.1), (0, 0, 0.52), (-0.1, 0.12, 0.6), col), ((0.8, 0.7, 0.5), (0.6, -0.3, 0.3), (0.2, 0.25, 0.2), cold)],
        2: [((1.6, 1.0, 0.7), (0, 0, 0.32), (0.05, -0.08, -0.2), col), ((1.0, 0.9, 0.8), (-0.25, 0.15, 0.7), (0.25, 0.3, 0.7), col), ((0.6, 0.5, 0.4), (0.7, 0.35, 0.22), (0, 0.2, 1.2), cold)],
    }
    for size, loc, rot, c in shapes[variant]:
        b.box('iwa', size, loc, c, rot=rot, bevel=0.09)
    # 底部壓平到地面（斜放的方塊有角會插進地裡：沉下去的部分本來就看不到，稽核要的是「最低點在地面」）
    for o in b.parts:
        mw = o.matrix_world
        inv = mw.inverted()
        for v in o.data.vertices:
            w = mw @ v.co
            if w.z < 0:
                w.z = 0
                v.co = inv @ w
    return finish_prop(b, g, f'岩塊 {variant}', f'iwa{variant}', 400)


def build_torii_w():
    """鳥居（場景材質版，docs/37 第 7 節 A4）：可以一排擺很多座、和村落合併成同一個網格（原本的 torii.glb 是獨立網格，每座一次 draw call）"""
    lib.reset()
    b, g = Builder(), Builder()
    red = lay('#d8402a', WOODL2)
    dark = lay('#2b2530', WOODL2)
    for sx in (-1, 1):
        b.cone('base', 0.26, 0.22, 0.2, (sx * 1.25, 0, 0.1), lay('#8d877a', STONEL), seg=10)
        rod(b, 'pillar', (sx * 1.25, 0, 0.18), (sx * 1.17, 0, 3.0), 0.16, 0.14, red, None, seg=10)
    b.box('nuki', (3.1, 0.16, 0.2), (0, 0, 2.3), red)
    b.box('gaku', (0.34, 0.1, 0.68), (0, 0, 2.65), dark)
    for name, size, z, col, lift in (('shimaki', (3.5, 0.24, 0.2), 3.0, red, 0.05), ('kasagi', (4.0, 0.34, 0.16), 3.18, dark, 0.075)):
        ob = b.box(name, size, (0, 0, z), col)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > 1.0], cuts=6)
        for v in bm.verts:
            v.co.z += lift * (v.co.x / (size[0] / 2)) ** 2 * 2.2
        bm.to_mesh(ob.data)
        bm.free()
        attr = ob.data.color_attributes.get('Color')
        for d in attr.data:
            d.color = col
    return finish_prop(b, g, '鳥居（場景版）', 'torii_w', 500)


def build_haiden():
    """拜殿（6×4.5 公尺）：石的基壇、木的柱與格子、大的檜皮屋頂（木頭層）、正面垂下的鈴緒與注連繩、兩盞吊燈籠、窗戶透出燈光"""
    lib.reset()
    b, g = Builder(), Builder()
    W, D, H = 6.0, 4.5, 2.6
    b.box('kidan', (W + 1.4, D + 1.4, 0.5), (0, 0, 0.25), lay('#8d877a', STONEL), bevel=0.04)
    b.box('body', (W, D, H), (0, 0, 0.5 + H / 2), lay('#b8452e', WOODL2), bevel=0.03)
    for x in (-W / 2, -W / 6, W / 6, W / 2):
        b.box('hashira', (0.22, 0.22, H), (x, -D / 2 - 0.05, 0.5 + H / 2), lay('#c9502e', WOODL2))
    window(b, g, -1.4, 1.75, 1.4, 1.1, -D / 2, bars=5)
    window(b, g, 1.4, 1.75, 1.4, 1.1, -D / 2, bars=5)
    for k in range(3):
        b.box('step', (2.2, 0.4, 0.5 - k * 0.16), (0, -D / 2 - 0.9 - k * 0.38, (0.5 - k * 0.16) / 2), lay('#8d877a', STONEL))
    gable_roof(b, W, D, 0.5 + H, 0.5 + H + 1.7, lay('#5a4636', WOODL2), over=0.9, rows=3, ridge_color=lay('#3a2a24', WOODL2))
    # 注連繩（正面，一條粗繩＋四片紙垂）
    rod(b, 'shimenawa', (-1.6, -D / 2 - 0.25, 2.75), (1.6, -D / 2 - 0.25, 2.75), 0.1, 0.1, lay('#d8c690'), None, seg=8)
    for x in (-1.0, -0.35, 0.35, 1.0):
        b.box('shide', (0.14, 0.03, 0.34), (x, -D / 2 - 0.27, 2.5), lay('#f4f2ea'))
    for sx in (-1, 1):
        hanging_lantern(b, g, (sx * 2.4, -D / 2 - 0.7, 2.4), 1.1)
    return finish_prop(b, g, '拜殿', 'haiden', 1400)


def build_shinboku():
    """神木（約 8 公尺的大樹）：粗樹幹、三團深綠的樹冠、腰間一圈注連繩＋紙垂、根部一圈石的玉垣"""
    lib.reset()
    b, g = Builder(), Builder()
    bark = lay('#4a3428', WOODL2)
    b.cone('miki', 0.75, 0.45, 4.2, (0, 0, 2.1), bark, seg=10, caps=False)
    rod(b, 'eda', (0, 0, 3.6), (1.6, 0.3, 5.2), 0.32, 0.15, bark, None, seg=6)
    rod(b, 'eda2', (0, 0, 3.8), (-1.4, -0.2, 5.6), 0.3, 0.14, bark, None, seg=6)
    for (c, r, col) in (((1.7, 0.3, 5.9), 2.0, '#25503a'), ((-1.5, -0.2, 6.3), 2.1, '#2b5a40'), ((0.1, 0.1, 7.2), 1.9, '#2f6244')):
        b.sphere('kozue', r, c, lay(col), scale=(1, 1, 0.75), seg=9, rings=6)
    b.torus('nawa', 0.66, 0.09, (0, 0, 1.9), lay('#d8c690'), seg=14, tube=5)
    for k in range(4):
        a = k / 4 * math.pi * 2
        b.box('shide', (0.12, 0.03, 0.3), (math.cos(a) * 0.72, math.sin(a) * 0.72, 1.76), lay('#f4f2ea'), rot=(0, 0, a + math.pi / 2))
    for k in range(10):
        a = k / 10 * math.pi * 2
        b.box('tamagaki', (0.22, 0.22, 0.6), (math.cos(a) * 1.8, math.sin(a) * 1.8, 0.3), lay('#8d877a', STONEL))
    b.torus('tamarail', 1.8, 0.05, (0, 0, 0.5), lay('#8d877a', STONEL), seg=20, tube=4)  # 玉垣的橫木：把每根石柱接起來
    return finish_prop(b, g, '神木', 'shinboku', 1100)


def build_bamboo_lo():
    """遠處的竹叢（便宜版，A4：竹林山道要密、三角形預算有限）：六根三角柱的竹子＋兩團葉"""
    lib.reset()
    b, g = Builder(), Builder()
    import random
    rnd = random.Random(9)
    tops = []
    for k in range(6):
        a = k / 6 * math.pi * 2
        x, y = math.cos(a) * rnd.uniform(0.2, 0.55), math.sin(a) * rnd.uniform(0.2, 0.55)
        h = rnd.uniform(4.5, 6.0)
        top = (x * 1.5, y * 1.5, h)
        tops.append(top)
        b.cone('take', 0.07, 0.04, h, (x * 1.25, y * 1.25, h / 2), lay('#7aa05a', WOODL2), rot=(-(y * 0.5) / h * 2, (x * 0.5) / h * 2, 0), seg=3, caps=False)
    b.cone('takene', 0.3, 0.8, 0.2, (0, 0, 0.1), lay('#4a5a36'), seg=6)  # 根元的土堆：每根竹子都插在上面（稽核：不懸空）
    for c in ((0.4, 0.2, 5.0), (-0.4, -0.2, 5.4)):
        b.sphere('takeha', 0.95, c, lay('#5e9a4e'), scale=(1, 1, 0.5), seg=6, rings=3)
    return finish_prop(b, g, '竹叢（便宜版）', 'bamboo_lo', 160)


# ── 戰鬥區的矮小道具（docs/37 第 7 節 A5：跟隨鏡頭那一圈要有東西看）：都很矮（≤ 0.9 公尺）、三角形很少、沒有碰撞 ──
def build_jizo():
    """地藏（0.75 公尺）：圓圓的石身＋光頭、紅色的前掛、石台座"""
    lib.reset()
    b, g = Builder(), Builder()
    st = lay('#9c978a', ROCKL)
    b.box('daiza', (0.42, 0.36, 0.16), (0, 0, 0.08), lay('#86817a', ROCKL))
    b.sphere('karada', 0.17, (0, 0, 0.33), st, scale=(1, 0.85, 1.2), seg=8, rings=5)
    b.sphere('atama', 0.12, (0, 0, 0.6), st, seg=8, rings=5)
    b.cone('maekake', 0.17, 0.07, 0.2, (0, -0.03, 0.43), lay('#d8402a'), seg=6, caps=False)
    return finish_prop(b, g, '地藏', 'jizo', 220)


def build_hokora_s():
    """路邊的小祠（0.85 公尺）：石台上的木箱、切妻小屋頂"""
    lib.reset()
    b, g = Builder(), Builder()
    b.box('ishidai', (0.5, 0.45, 0.3), (0, 0, 0.15), lay('#8d877a', STONEL))
    b.box('hako', (0.36, 0.3, 0.3), (0, 0, 0.45), lay('#8a6440', WOODL2))
    b.box('tobira', (0.2, 0.02, 0.2), (0, -0.155, 0.44), lay('#3a2a24', WOODL2))
    gable_roof(b, 0.36, 0.3, 0.6, 0.78, lay('#4a4e5a', ROCKL), over=0.08, thick=0.05, rows=0)
    return finish_prop(b, g, '小祠', 'hokora_s', 200)


def build_michishirube():
    """道標石（0.7 公尺）：長方形的石柱、頂端圓、台石"""
    lib.reset()
    b, g = Builder(), Builder()
    b.box('dai', (0.36, 0.36, 0.12), (0, 0, 0.06), lay('#86817a', ROCKL))
    b.box('hashira', (0.18, 0.16, 0.56), (0, 0, 0.38), lay('#a29d90', ROCKL), bevel=0.02)
    return finish_prop(b, g, '道標石', 'michishirube', 120)


def build_takegaki_s():
    """竹籬的片段（1.4 公尺寬、0.6 高）"""
    lib.reset()
    b, g = Builder(), Builder()
    bam = lay('#c2ad72', WOODL2)
    for x in (-0.65, 0.65):
        b.cone('kui', 0.04, 0.04, 0.62, (x, 0, 0.31), lay('#7a5234', WOODL2), seg=5)
    for z in (0.2, 0.48):
        rod(b, 'yoko', (-0.7, 0.04, z), (0.7, 0.04, z), 0.02, 0.02, bam, None, seg=4)
    for k in range(5):
        x = -0.5 + k * 0.25
        rod(b, 'tate', (x, 0.07, 0.02), (x, 0.07, 0.56), 0.017, 0.015, bam, None, seg=4)
    return finish_prop(b, g, '竹籬（片段）', 'takegaki_s', 220)


def build_koishi():
    """石子堆：四顆小石頭（倒角方塊）"""
    lib.reset()
    b, g = Builder(), Builder()
    for (x, y, sx, sy, sz, r) in ((0, 0, 0.22, 0.18, 0.12, 0.3), (0.2, 0.1, 0.14, 0.12, 0.09, 1.1), (-0.17, 0.12, 0.12, 0.1, 0.08, 2.0), (0.06, -0.18, 0.1, 0.09, 0.07, 0.7)):
        b.box('ishi', (sx, sy, sz), (x, y, sz / 2), lay('#8b8a86', ROCKL), rot=(0, 0, r))
    b.box('kokeban', (0.5, 0.45, 0.012), (0, 0, 0.006), lay('#3f5a32'))  # 石子下面一小片苔
    return finish_prop(b, g, '石子堆', 'koishi', 120)


def build_ochiba():
    """落葉：五片小葉子散在地上（橘、咖啡、黃），貼地"""
    lib.reset()
    b, g = Builder(), Builder()
    import random
    rnd = random.Random(3)
    cols = ['#c8642e', '#9a5a2e', '#d9a13a']
    for k in range(5):
        a = rnd.uniform(0, math.pi * 2)
        r = rnd.uniform(0, 0.5)
        b.box('ha', (0.11, 0.07, 0.012), (math.cos(a) * r, math.sin(a) * r, 0.006 + k * 0.001), lay(cols[k % 3]), rot=(0, 0, rnd.uniform(0, 3.1)))
    b.box('tsuchi', (1.2, 1.1, 0.01), (0, 0, 0.005), lay('#4a4a30', DIRT))  # 葉子底下一小片土色（每片葉子都碰得到，稽核：不懸空）
    return finish_prop(b, g, '落葉', 'ochiba', 140)


def build_village():
    import os
    os.makedirs(OUT + '/village', exist_ok=True)
    return [build_minka(), build_machiya(), build_kura(), build_hokora(), build_ishigaki(), build_well(), build_tawara(), build_sakura(), build_pine(), build_bamboo(), build_iwa(0), build_iwa(1), build_iwa(2), build_torii_w(), build_haiden(), build_shinboku(), build_bamboo_lo(), build_jizo(), build_hokora_s(), build_michishirube(), build_takegaki_s(), build_koishi(), build_ochiba()]


if __name__ == '__main__':
    n1 = build_chochin()
    n3 = build_kappa()
    nf = [build_chochin(1), build_chochin(2), build_kappa(1), build_kappa(2), build_oni(), build_oni(1), build_oni(2)]
    humans_jp.init(sys.modules[__name__])
    humans_jp.paint(OUT.rsplit('/', 1)[0] + '/textures')  # 敵人共用的貼圖集（每次建模都重畫）
    n4 = humans_jp.build_villager()
    n5 = [humans_jp.build_ashigaru(), humans_jp.build_yumi(), humans_jp.build_taimasou(), humans_jp.build_kawagari(), humans_jp.build_sohei(), humans_jp.build_shinobi(), humans_jp.build_onmyoji(), humans_jp.build_taiko()]
    n2 = build_torii()
    n6 = [build_stone_lantern(), build_fence()]
    n7 = build_village()
    print('faces: forms', nf, 'chochin', n1, 'kappa', n3, 'torii', n2, 'villager tris', n4, 'props', n6, 'village', n7, 'ashigaru/yumi/taimasou tris', n5)
