"""人類敵人的古代日本造型（docs/37 第 7 節 B、7.8）：Q 版大頭（D88）不變，服裝、武器、配件換成古代日本風；臉是畫出來的。

- 所有敵人共用一張 512 的小貼圖集 enemy-atlas.png（同一個材質、同一個著色器程式；docs/37 第 3 節）：
  左上角 (0, 0) 是純白——程式建的舊模型沒有 UV（或 UV 全是 0），取樣到這裡 = 只用頂點色，和以前一樣。
- 版面（ENEMY_ATLAS）只有一份：畫圖（paint()）與 UV（build_*）都讀它，每次建模都重畫，不會對不上。
- 貼圖格分兩種：「真實顏色」（臉、胴丸、陣笠、盾：零件的頂點色是白）與「細節」（乘在頂點色上）。
- 臉的貼片用 decal_lite()：一片 2×2 的曲面（8 個三角形），四個角沉進頭皮、其他點浮在表面外——
  和頭相交（稽核 D、E 量得到），而且五官的位置就是貼片的範圍（稽核 C 量的就是畫的位置）。玩家角色的 decal() 一片 64 個三角形，敵人每隻 ≤ 700，用不起。
- 敵人一次畫幾百隻（實例化網格），每隻 ≤ 700 三角形（頭目 ≤ 6000）；腳的頂點在 0.16 以下（頂點著色器做走路），其他零件的最低點要高於 0.16。

由 build.py 呼叫：humans_jp.init(build 模組)；build_ashigaru() 等等。建模小工具（rod、hair_shell、head_y…）用 build.py 的。
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import paint_atlas as pa

B = None  # build.py 模組（init() 設定）

SIZE = 1024  # 第三批從 512 加大（頭目放大 2.4 倍要更高的解析度；前兩批的格子像素位置不變）
# 版面：像素、原點左上 (x, y, w, h)
ENEMY_ATLAS = {
    'white': (0, 0, 32, 32),          # 純白：只用頂點色的零件都指到這裡；也是 UV (0, 0)
    'eyeL_stern': (32, 0, 64, 80),    # 兵（足輕…）的眼睛：粗眉、內低外高；x < 0 那隻（外眼角在左）
    'eyeR_stern': (96, 0, 64, 80),
    'mouth_frown': (160, 0, 64, 32),  # 抿著的「へ」字嘴
    'dou': (0, 128, 256, 128),        # 足輕的胴丸＋草摺（真實顏色）：上 8% 是領口、中間五段藍漆甲片＋朱色編繩、下面一圈草摺
    'kasa': (256, 128, 128, 128),     # 陣笠（真實顏色）：黑漆、放射狀的骨、正面金色三巴紋、金色帽緣
    'shield': (384, 128, 64, 128),    # 手盾（真實顏色）：三片直向木板、木紋、朱色三巴紋
    'sode': (448, 128, 64, 64),       # 袖（肩甲，真實顏色）：橫向甲片＋編繩
    'eyeL_plain': (224, 0, 64, 80),   # 村人的眼睛：沒有粗眉、眉毛細而上揚（緊張、憤怒的老百姓）
    'eyeR_plain': (288, 0, 64, 80),
    'mouth_shout': (160, 32, 64, 32), # 張開喊叫的小嘴
    'tenugui': (448, 192, 64, 64),    # 村人的手拭い（真實顏色）：淺藍底、白色豆絞り
    'yumi_body': (0, 256, 256, 128),  # 弓手的直垂＋袴（真實顏色）：橄欖綠、背後白色的襷（X 字）、深褐腰帶、袴的褶
    'nora': (256, 256, 256, 128),     # 村人的野良着（真實顏色）：土褐、細直條紋、深色腰帶、正面深藍前掛け
    'sohei_body': (0, 384, 256, 128), # 僧兵的僧衣（真實顏色）：墨黑、芥子黃的袈裟（從左肩斜到右腰）、白色的帶
    'kariginu': (256, 384, 256, 128), # 陰陽師的狩衣＋袴（真實顏色）：白底淡灰菱紋、胸前紺色的內衣、袖括りの紅い紐、紺袴
    'shinobi_body': (352, 0, 160, 96),# 忍裝束（真實顏色）：深藍黑、桃紅腰帶、手甲與脚絆的細帶
    'eboshi': (224, 80, 64, 48),      # 烏帽子（真實顏色）：黑漆、細的皺紋、正面朱色五芒星
    # ── 第三批（x ≥ 512）──
    'eyeL_monk': (512, 0, 64, 80),    # 退魔僧：白色的長壽眉（往下垂）、細長的眼
    'eyeR_monk': (576, 0, 64, 80),
    'drumhead': (704, 0, 128, 128),   # 太鼓的鼓皮（真實顏色）：米白、一圈鉚釘、中間三巴紋
    'drumbody': (832, 0, 192, 64),    # 太鼓的鼓身（真實顏色）：朱漆、上下兩圈金色鉚釘
    'happi': (512, 128, 256, 128),    # 太鼓兵的法被（真實顏色）：鼠色、白襟、紅帶、深色股引
    'kabuto': (768, 128, 256, 128),   # 獵河武士的兜（真實顏色）：鐵黑的鉢＋直向的筋＋鉚釘、下緣金邊
    'taimasou_body': (512, 256, 512, 256),  # 退魔僧（真實顏色）：紫衣、金色袈裟（田相的格子）、白襟
    'jinbaori': (512, 512, 512, 256), # 獵河武士（真實顏色）：深青陣羽織＋金邊、背後白色家紋；前面敞開露出黑漆胴＋紅編繩；下面草摺
}
# 敵人頭的頂點色（和 build.py 的 V_SKIN 同一個色號：貼片的底色要和頭一樣，邊緣才看不出來）
SKIN = '#f8dcbc'


def init(build_module):
    global B
    B = build_module


def uv_of(px, py):
    return px / SIZE, 1 - py / SIZE


def rect_uv(rect, s, t, pad=1):
    """rect 裡的相對位置 (s, t)（0～1，t = 0 在上緣）→ Blender UV；邊緣內縮 pad 像素"""
    x, y, w, h = rect
    s = min(max(s, 0.0), 1.0)
    t = min(max(t, 0.0), 1.0)
    return uv_of(x + pad + s * (w - 2 * pad), y + pad + t * (h - 2 * pad))


WHITE_UV = rect_uv(ENEMY_ATLAS['white'], 0.5, 0.5)


def cyl(key):
    return ('cyl', lambda s, t: rect_uv(ENEMY_ATLAS[key], s, t))


# ───────────────────────── 畫貼圖 ─────────────────────────
SS = pa.SS
hexrgb = pa.hexrgb


def paint_eye(outer_left, brow=True):
    """兵的眼睛（共用玩家角色的畫法，顏色是深褐、高光小一點）＋粗眉（內低外高：有點兇，但仍是 Q 版的大眼）"""
    # 虹彩：近黑、只有下緣一點點偏暖（第一版下半是亮褐色漸層，遊戲大小下像眼袋）；亮點靠白色高光
    st = {'skin': SKIN, 'iris': [(0.0, '#0e0808'), (0.7, '#1c1210'), (1.0, '#2e1e18')], 'iglow': '#3a2620',
          'lid': '#1a1010', 'brow': brow}
    return pa.paint_eye(outer_left, st)


def paint_mouth_frown():
    w, h = 192, 96
    im = pa.canvas(w, h, SKIN)
    d = ImageDraw.Draw(im)
    # 「へ」字：中間高、兩端往下的粗弧線
    d.arc([w * 0.22 * SS, h * 0.38 * SS, w * 0.78 * SS, h * 1.3 * SS], 205, 335, fill=hexrgb('#5a2020'), width=11 * SS)
    return pa.down(im, w, h)


def stripes_v(a, x0, x1, y0, y1, col):
    a[int(y0):int(y1), int(x0):int(x1)] = col


def paint_dou():
    """胴丸＋草摺（真實顏色，u 繞一圈、v 由上到下）。版面要配合 build_ashigaru 的 lathe：
    v 0～0.1 領口（深藍布）、0.1～0.66 五段甲片（藍漆，每段上緣一條亮邊、下緣暗線）＋每 1/16 圈一條朱色編繩（直線，跨過甲片）、
    0.66～0.7 腰帶（黃土色）、0.7～1 草摺（一片一片的甲片，片與片之間有縫，編繩橫向兩排）"""
    w, h = 256, 128
    W, H = w * SS, h * SS
    im = Image.new('RGBA', (W, H), hexrgb('#4a70c4') + (255,))
    d = ImageDraw.Draw(im)
    lace = hexrgb('#ff6040')
    dark = hexrgb('#1c2440')
    hi = hexrgb('#8eaae6')
    # 領口
    d.rectangle([0, 0, W, 0.1 * H], fill=hexrgb('#283454'))
    # 五段甲片
    top, bot = 0.1, 0.66
    n = 5
    for k in range(n):
        y0 = (top + (bot - top) * k / n) * H
        y1 = (top + (bot - top) * (k + 1) / n) * H
        d.rectangle([0, y0, W, y0 + 0.012 * H], fill=hi)
        d.rectangle([0, y1 - 0.016 * H, W, y1], fill=dark)
    # 編繩（素懸縅：稀疏、成對；第一版每 1/16 圈一對、太密，遠看像直條紋的睡衣）
    for i in range(8):
        x = (i + 0.5) / 8 * W
        for dx in (-0.008, 0.008):
            d.rectangle([x + (dx - 0.003) * W, top * H, x + (dx + 0.003) * W, bot * H], fill=lace)
    # 腰帶
    d.rectangle([0, 0.66 * H, W, 0.71 * H], fill=hexrgb('#ffd466'))
    # 草摺：一片一片（每圈 10 片），片間的縫＋兩排橫向編繩
    d.rectangle([0, 0.71 * H, W, H], fill=hexrgb('#4266b4'))
    for i in range(10):
        x = i / 10 * W
        d.rectangle([x - 0.005 * W, 0.71 * H, x + 0.005 * W, H], fill=dark)
    for yy in (0.8, 0.9):  # 草摺的編繩：金黃（遊戲距離下身上的一條亮帶）
        d.rectangle([0, yy * H, W, (yy + 0.035) * H], fill=hexrgb('#ffd466'))
    d.rectangle([0, 0.97 * H, W, H], fill=dark)
    return pa.down(im, w, h)


def paint_kasa():
    """陣笠（真實顏色；u 繞一圈 u = 0.75 是正面、v 由帽頂到帽緣）：朱漆＋放射狀的骨（暗線）、正面金色三巴紋、帽緣一圈金＋最外一條暗線。
    第一版是黑漆：夜晚的深綠地面上，200 隻的黑帽子連成一整圈黑，分不出一隻一隻（主 session 審核）→ 朱漆，頂視角每隻都是一個亮的圓；
    最外緣的暗線讓擠在一起的帽子之間有一條分界。"""
    w, h = 128, 128
    W, H = w * SS, h * SS
    im = pa.vgrad(W, H, [(0.0, '#f06a40'), (0.5, '#dc4a2c'), (0.85, '#c03a22'), (1.0, '#b03420')])
    d = ImageDraw.Draw(im)
    for i in range(12):
        x = i / 12 * W
        d.line([x, 0, x, 0.84 * H], fill=hexrgb('#9a2c1a'), width=2 * SS)
    gold = hexrgb('#ffd466')
    d.rectangle([0, 0.86 * H, W, 0.95 * H], fill=gold)
    d.rectangle([0, 0.84 * H, W, 0.86 * H], fill=hexrgb('#7a2414'))
    d.rectangle([0, 0.95 * H, W, H], fill=hexrgb('#2a1410'))
    # 三巴紋（正面 u = 0.75；橫向會被展開拉寬 → 橫向半徑小一點）：金色，外圈一條暗線讓它在朱色上清楚
    cx, cy = 0.75 * w, 0.56 * h
    pa.ellipse(d, cx, cy, 0.12 * w, 0.22 * h, fill=hexrgb('#5a1a10'))
    pa.ellipse(d, cx, cy, 0.105 * w, 0.2 * h, outline=gold, width=3 * SS)
    pa.tomoe(d, cx, cy, 0.085 * w, 0.16 * h, gold)
    return pa.down(im, w, h)


def paint_shield():
    """手盾（真實顏色）：三片直向木板（木紋、板縫）、上下兩條橫木、中間朱色三巴紋"""
    w, h = 64, 128
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    g = np.sin((x + 3 * np.sin(y / h * 2 * math.pi * 2)) * 2 * math.pi / 7)
    v = 0.92 + 0.06 * g
    wood = np.array(hexrgb('#c89a62'), float)
    arr = (wood[None, None, :] * v[..., None])
    for k in (1, 2):
        arr[:, int(k * w / 3) - 1:int(k * w / 3) + 1] *= 0.55
    for yy in (0.1, 0.86):
        arr[int(yy * h):int(yy * h) + 6] = np.array(hexrgb('#7a5434'), float)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB').convert('RGBA').resize((w * SS, h * SS), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    red = hexrgb('#d8382a')
    cx, cy = w / 2, h * 0.48
    pa.ellipse(d, cx, cy, w * 0.36, w * 0.36, outline=red, width=4 * SS)
    pa.tomoe(d, cx, cy, w * 0.3, w * 0.3, red)
    d.rectangle([0, 0, w * SS - 1, h * SS - 1], outline=hexrgb('#5a3a22'), width=3 * SS)
    return pa.down(im, w, h)


def paint_sode():
    """袖（肩甲）：四段橫向甲片（藍漆）＋朱色編繩"""
    w, h = 64, 64
    im = Image.new('RGBA', (w * SS, h * SS), hexrgb('#4a70c4') + (255,))
    d = ImageDraw.Draw(im)
    for k in range(4):
        y1 = (k + 1) / 4 * h * SS
        d.rectangle([0, y1 - 3 * SS, w * SS, y1], fill=hexrgb('#1c2440'))
    for i in range(2):
        x = (i + 0.5) / 2 * w * SS
        for dx in (-4, 4):
            d.rectangle([x + (dx - 1.5) * SS, 0, x + (dx + 1.5) * SS, h * SS], fill=hexrgb('#e8503a'))
    return pa.down(im, w, h)


def paint_mouth_shout():
    w, h = 192, 96
    im = pa.canvas(w, h, SKIN)
    d = ImageDraw.Draw(im)
    pa.ellipse(d, w / 2, h * 0.55, w * 0.16, h * 0.3, fill=hexrgb('#6e1c2c'), outline=hexrgb('#4a1420'), width=3 * SS)
    pa.ellipse(d, w / 2, h * 0.68, w * 0.09, h * 0.12, fill=hexrgb('#ff7f8e'))
    return pa.down(im, w, h)


def paint_eye_plain(outer_left):
    """村人：同一套眼睛的畫法、深褐虹彩，眉毛細而上揚（緊張、生氣的老百姓，不是兵的粗眉）"""
    st = {'skin': SKIN, 'iris': [(0.0, '#160c08'), (0.7, '#2a1810'), (1.0, '#3e2618')], 'iglow': '#4a3020', 'lid': '#22140e', 'brow': False}
    im = pa.paint_eye(outer_left, st)
    d = ImageDraw.Draw(im)
    w, h = im.size
    o = -1 if outer_left else 1
    # 細眉：內側高、外側低（八字眉＝緊張）
    d.line([w * 0.5 - o * w * 0.32, h * 0.06, w * 0.5 + o * w * 0.36, h * 0.13], fill=hexrgb('#3a2418'), width=7)
    return im


def paint_tenugui():
    """手拭い（豆絞り的反色：淺藍底、白點）"""
    w, h = 64, 64
    im = pa.canvas(w, h, '#78acec')
    d = ImageDraw.Draw(im)
    # 點要小而密（第一版 8×4 的大點，套在頭上像毒菇的傘）
    for r in range(8):
        for c in range(14):
            x = (c + 0.5 + (0.5 if r % 2 else 0)) * w / 14
            pa.ellipse(d, x % w, (r + 0.5) * h / 8, 1.1, 1.5, fill=(255, 255, 255, 255))
    return pa.down(im, w, h)


def paint_yumi_body():
    """弓手（u 繞一圈 u = 0.75 正面、u = 0.25 背面；v 由上到下，配合 build_yumi 的 lathe）：
    0～0.6 直垂（梅紫，胸前白色菊綴）、背後白色的襷（X 字）、0.6～0.66 深褐腰帶、0.66～1 袴（深一點的紫，直向的褶）。
    第一版是橄欖綠：卡通著色加飽和之後變成草綠，頂視角和草地混在一起 → 梅紫（不和任何玩家妖怪、其他敵人的主色撞）"""
    w, h = 256, 128
    W, H = w * SS, h * SS
    im = Image.new('RGBA', (W, H), hexrgb('#74508e') + (255,))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0.66 * H, W, H], fill=hexrgb('#4e3666'))
    for i in range(16):
        x = (i + 0.5) / 16 * W
        d.line([x, 0.7 * H, x, H], fill=hexrgb('#38264a'), width=2 * SS)
    d.rectangle([0, 0.6 * H, W, 0.66 * H], fill=hexrgb('#4a2e1c'))
    white = hexrgb('#f6f2e6')
    # 襷：背後（u = 0.25）一個 X，從兩肩到腰
    for sgn in (-1, 1):
        d.line([(0.25 + sgn * 0.13) * W, 0.02 * H, (0.25 - sgn * 0.1) * W, 0.6 * H], fill=white, width=7 * SS)
    # 正面的兩條帶子（從肩膀下來）＋胸前的菊綴
    for sgn in (-1, 1):
        d.line([(0.75 + sgn * 0.14) * W, 0.02 * H, (0.75 + sgn * 0.17) * W, 0.36 * H], fill=white, width=6 * SS)
        pa.ellipse(d, (0.75 + sgn * 0.05) * w, 0.3 * h, 2.5, 2.5, fill=white)
    d.rectangle([0, 0, W, 0.06 * H], fill=hexrgb('#3a2850'))
    return pa.down(im, w, h)


def paint_nora():
    """野良着（u = 0.75 正面）：土褐底＋細的深色直條紋（縞）、0.52～0.6 深色腰帶、正面 0.6～1 深藍前掛け（白色的邊）"""
    w, h = 256, 128
    W, H = w * SS, h * SS
    im = Image.new('RGBA', (W, H), hexrgb('#8e6c50') + (255,))
    d = ImageDraw.Draw(im)
    for i in range(32):
        x = (i + 0.5) / 32 * W
        d.line([x, 0, x, H], fill=hexrgb('#74563e'), width=2 * SS)
    d.rectangle([0, 0, W, 0.06 * H], fill=hexrgb('#f0e6d0'))  # 襟（白い半襟）
    d.rectangle([0, 0.52 * H, W, 0.6 * H], fill=hexrgb('#3a2a22'))
    d.rectangle([0.62 * W, 0.6 * H, 0.88 * W, H], fill=hexrgb('#2f4a86'))
    d.rectangle([0.62 * W, 0.6 * H, 0.88 * W, 0.64 * H], fill=hexrgb('#e8e0cc'))
    return pa.down(im, w, h)


def paint_sohei_body():
    """僧衣（u = 0.75 正面、0.25 背面；v 由上到下）：墨黑＋淡淡的布紋、芥子黃的袈裟一條斜帶（正面從左肩到右腰，背面反過來）、
    0.62～0.67 白色的帶、裾一條暗線"""
    w, h = 256, 128
    W, H = w * SS, h * SS
    im = Image.new('RGBA', (W, H), hexrgb('#34323c') + (255,))
    d = ImageDraw.Draw(im)
    for i in range(24):
        x = (i + 0.5) / 24 * W
        d.line([x, 0.67 * H, x, H], fill=hexrgb('#26242c'), width=2 * SS)
    kesa = hexrgb('#e0b030')
    # 袈裟：正面（u 0.62→0.9）從左肩（畫面右＝u 大）斜到右腰；背面接著回到左肩
    d.polygon([(0.86 * W, 0), (0.96 * W, 0), (0.7 * W, 0.62 * H), (0.6 * W, 0.62 * H)], fill=kesa)
    d.polygon([(0.04 * W, 0), (0.14 * W, 0), (0.4 * W, 0.62 * H), (0.3 * W, 0.62 * H)], fill=kesa)
    for x0 in (0.65, 0.35):  # 袈裟上的格子線（田相）
        d.line([(x0 + 0.08) * W, 0.2 * H, (x0 + 0.03) * W, 0.32 * H], fill=hexrgb('#a87818'), width=2 * SS)
    d.rectangle([0, 0.62 * H, W, 0.67 * H], fill=hexrgb('#f2eee4'))
    d.rectangle([0, 0, W, 0.05 * H], fill=hexrgb('#f2eee4'))
    return pa.down(im, w, h)


def paint_kariginu():
    """狩衣（u = 0.75 正面）：白底＋淡灰菱紋、正面中間一條紺色（內衣）、0.6～0.64 紅色的當帶、0.64～1 紺袴（直向的褶）"""
    w, h = 256, 128
    W, H = w * SS, h * SS
    im = Image.new('RGBA', (W, H), hexrgb('#f4f2f8') + (255,))
    d = ImageDraw.Draw(im)
    for r in range(6):
        for c in range(16):
            x = (c + (0.5 if r % 2 else 0)) / 16 * w
            y = (r + 0.5) / 6 * 0.58 * h
            d.polygon([((x) * SS, (y - 3.5) * SS), ((x + 3.5) * SS, y * SS), (x * SS, (y + 3.5) * SS), ((x - 3.5) * SS, y * SS)], outline=hexrgb('#c8c4d4'), width=SS)
    d.rectangle([0.72 * W, 0, 0.78 * W, 0.6 * H], fill=hexrgb('#2e3a6a'))
    d.rectangle([0, 0.6 * H, W, 0.64 * H], fill=hexrgb('#d8382a'))
    d.rectangle([0, 0.64 * H, W, H], fill=hexrgb('#2e3a6a'))
    for i in range(16):
        x = (i + 0.5) / 16 * W
        d.line([x, 0.66 * H, x, H], fill=hexrgb('#222c54'), width=2 * SS)
    return pa.down(im, w, h)


def paint_shinobi_body():
    """忍裝束（v 由上到下）：深藍黑、交叉的衿、0.5～0.58 桃紅腰帶、裾的細帶（脚絆）"""
    w, h = 160, 96
    W, H = w * SS, h * SS
    im = Image.new('RGBA', (W, H), hexrgb('#2a3050') + (255,))
    d = ImageDraw.Draw(im)
    for sgn in (-1, 1):
        d.line([(0.75 + sgn * 0.1) * W, 0, 0.75 * W, 0.4 * H], fill=hexrgb('#3e4670'), width=5 * SS)
    d.rectangle([0, 0.5 * H, W, 0.58 * H], fill=hexrgb('#ff4fa0'))
    for yy in (0.8, 0.9):
        d.rectangle([0, yy * H, W, (yy + 0.025) * H], fill=hexrgb('#1a1e34'))
    return pa.down(im, w, h)


def paint_eboshi():
    """烏帽子（u = 0.75 正面、v 由上到下）：黑漆＋細的橫向皺紋、正面朱色五芒星"""
    w, h = 64, 48
    im = pa.canvas(w, h, '#24222c')
    d = ImageDraw.Draw(im)
    for k in range(1, 8):
        y = k / 8 * h * SS
        d.line([0, y, w * SS, y + 2 * SS], fill=hexrgb('#34323e'), width=SS)
    cx, cy, r = 0.75 * w, 0.62 * h, 5.5
    pts = [(cx + r * math.sin(i * 4 * math.pi / 5) * 0.62, cy - r * math.cos(i * 4 * math.pi / 5)) for i in range(5)]
    d.line([(x * SS, y * SS) for x, y in pts + pts[:1]], fill=hexrgb('#ff4a30'), width=int(1.6 * SS))
    return pa.down(im, w, h)


def paint_eye_monk(outer_left):
    """退魔僧：深色虹彩＋長長往下垂的白眉（老和尚）"""
    st = {'skin': SKIN, 'iris': [(0.0, '#0e0808'), (0.7, '#1c1210'), (1.0, '#2e1e18')], 'iglow': '#3a2620', 'lid': '#1a1010', 'brow': False}
    im = pa.paint_eye(outer_left, st).resize((256 * SS, 320 * SS), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    o = -1 if outer_left else 1
    pts = [(128 - o * 100, 40), (128 + o * 40, 14), (128 + o * 118, 50), (128 + o * 124, 100), (128 + o * 70, 40)]
    d.polygon([(x * SS, y * SS) for x, y in pts], fill=hexrgb('#f4f2ec'))
    d.line([(x * SS, y * SS) for x, y in pts + pts[:1]], fill=hexrgb('#8a8478'), width=5 * SS)  # 描邊：白眉在膚色上才看得到
    return pa.down(im, 256, 320)


def paint_drumhead():
    w = h = 128
    im = pa.canvas(w, h, '#efe2c4')
    d = ImageDraw.Draw(im)
    pa.ellipse(d, 64, 64, 60, 60, outline=hexrgb('#a88a5a'), width=3 * SS)
    for i in range(16):
        a = i * 2 * math.pi / 16
        pa.ellipse(d, 64 + 55 * math.cos(a), 64 + 55 * math.sin(a), 3, 3, fill=hexrgb('#5a4430'))
    pa.tomoe(d, 64, 64, 30, 30, hexrgb('#c83020'))
    return pa.down(im, w, h)


def paint_drumbody():
    w, h = 192, 64
    im = pa.vgrad(w * SS, h * SS, [(0.0, '#a82a1e'), (0.5, '#d8402c'), (1.0, '#a82a1e')])
    d = ImageDraw.Draw(im)
    for yy in (0.12, 0.88):
        for i in range(24):
            pa.ellipse(d, (i + 0.5) / 24 * w, yy * h, 2.4, 2.4, fill=hexrgb('#ffd466'))
    return pa.down(im, w, h)


def paint_happi():
    """法被（u = 0.75 正面；v 由上到下）：鼠色＋白色的襟（正面兩條直帶）、0.55～0.62 紅帶、0.62～1 深色股引"""
    w, h = 256, 128
    W, H = w * SS, h * SS
    im = Image.new('RGBA', (W, H), hexrgb('#7c7c88') + (255,))
    d = ImageDraw.Draw(im)
    for sgn in (-1, 1):
        d.rectangle([(0.75 + sgn * 0.035 - 0.022) * W, 0, (0.75 + sgn * 0.035 + 0.022) * W, 0.55 * H], fill=hexrgb('#f6f2e8'))
    # 背後的大白圈（祭りの法被の背紋）
    pa.ellipse(d, 0.25 * w, 0.28 * h, 0.07 * w, 0.2 * h, outline=hexrgb('#f6f2e8'), width=4 * SS)
    d.rectangle([0, 0.55 * H, W, 0.62 * H], fill=hexrgb('#d8382a'))
    d.rectangle([0, 0.62 * H, W, H], fill=hexrgb('#34323c'))
    return pa.down(im, w, h)


def paint_kabuto():
    """兜的鉢（u 繞一圈、v 由頂到下緣）：鐵黑＋直向的筋（每圈 16 條）＋一排鉚釘、下緣金邊"""
    w, h = 256, 128
    im = pa.vgrad(w * SS, h * SS, [(0.0, '#3a3c48'), (0.8, '#2a2c36'), (1.0, '#22242c')])
    d = ImageDraw.Draw(im)
    for i in range(16):
        x = (i + 0.5) / 16 * w * SS
        d.line([x, 0, x, 0.88 * h * SS], fill=hexrgb('#5a5e70'), width=3 * SS)
        for yy in (0.3, 0.55, 0.8):
            pa.ellipse(d, (i + 0.5) / 16 * w, yy * h, 1.8, 1.8, fill=hexrgb('#8a90a4'))
    d.rectangle([0, 0.88 * h * SS, w * SS, h * SS], fill=hexrgb('#ffd466'))
    return pa.down(im, w, h)


def paint_taimasou_body():
    """退魔僧（u = 0.75 正面；v 由上到下）：紫衣、金色袈裟（正面從左肩斜到右腰的寬帶＋田相的格子）、白襟、裾的褶"""
    w, h = 512, 256
    W, H = w * SS, h * SS
    im = Image.new('RGBA', (W, H), hexrgb('#6a48a8') + (255,))
    d = ImageDraw.Draw(im)
    for i in range(40):
        x = (i + 0.5) / 40 * W
        d.line([x, 0.6 * H, x, H], fill=hexrgb('#523688'), width=2 * SS)
    gold, line = hexrgb('#f0c040'), hexrgb('#a87818')
    for poly in ([(0.84, 0), (1.0, 0), (0.72, 0.7), (0.56, 0.7)], [(0.0, 0), (0.16, 0), (0.44, 0.7), (0.28, 0.7)]):
        d.polygon([(x * W, y * H) for x, y in poly], fill=gold)
    # 田相：袈裟上的格子（斜帶裡的橫線＋沿帶的縱線）
    for k in range(1, 7):
        t = k / 7
        for (x0, x1) in ((0.92, 0.64), (0.08, 0.36)):
            xa = x0 + (x1 - x0) * t
            d.line([(xa - 0.08) * W, t * 0.7 * H, (xa + 0.08) * W, t * 0.7 * H], fill=line, width=3 * SS)
    d.rectangle([0, 0, W, 0.05 * H], fill=hexrgb('#f4f0e6'))
    return pa.down(im, w, h)


def paint_jinbaori():
    """獵河武士（u = 0.75 正面；v 由上到下）：深青的陣羽織（金邊），正面 u 0.66～0.84 敞開露出黑漆胴＋紅編繩；背後白色家紋（丸に波）；
    0.62～0.68 金色腰帶、0.68～1 草摺（黑漆＋紅編繩）"""
    w, h = 512, 256
    W, H = w * SS, h * SS
    im = Image.new('RGBA', (W, H), hexrgb('#24467e') + (255,))
    d = ImageDraw.Draw(im)
    gold = hexrgb('#ffd466')
    # 前面敞開：黑漆胴＋紅編繩
    d.rectangle([0.66 * W, 0, 0.84 * W, 0.62 * H], fill=hexrgb('#22222a'))
    for k in range(1, 6):
        y = k / 6 * 0.62 * H
        d.line([0.66 * W, y, 0.84 * W, y], fill=hexrgb('#3a3a48'), width=3 * SS)
    for i in range(6):
        x = (0.66 + (i + 0.5) / 6 * 0.18) * W
        d.line([x, 0, x, 0.62 * H], fill=hexrgb('#e0403a'), width=3 * SS)
    for x in (0.66, 0.84):
        d.rectangle([(x - 0.008) * W, 0, (x + 0.008) * W, 0.62 * H], fill=gold)
    d.rectangle([0, 0.6 * H, W, 0.62 * H], fill=gold)
    # 背後的家紋：白色的圓＋三道波
    cx, cy, r = 0.25 * w, 0.3 * h, 0.075 * w
    white = hexrgb('#f4f2ec')
    pa.ellipse(d, cx, cy, r, r * 1.1, outline=white, width=5 * SS)
    for k in (-1, 0, 1):
        yy = cy + k * r * 0.4
        d.arc([(cx - r * 0.7) * SS, (yy - r * 0.3) * SS, (cx) * SS, (yy + r * 0.3) * SS], 180, 360, fill=white, width=4 * SS)
        d.arc([(cx) * SS, (yy - r * 0.3) * SS, (cx + r * 0.7) * SS, (yy + r * 0.3) * SS], 0, 180, fill=white, width=4 * SS)
    d.rectangle([0, 0.62 * H, W, 0.68 * H], fill=gold)
    d.rectangle([0, 0.68 * H, W, H], fill=hexrgb('#22222a'))
    for i in range(12):
        x = i / 12 * W
        d.line([x, 0.68 * H, x, H], fill=hexrgb('#101016'), width=4 * SS)
    for yy in (0.78, 0.9):
        d.rectangle([0, yy * H, W, (yy + 0.03) * H], fill=hexrgb('#e0403a'))
    return pa.down(im, w, h)


def paint(out_dir):
    pa.rng = np.random.default_rng(11)
    atlas = Image.new('RGBA', (SIZE, SIZE), (255, 255, 255, 255))
    cells = [
        ('eyeL_stern', paint_eye(True)), ('eyeR_stern', paint_eye(False)), ('mouth_frown', paint_mouth_frown()),
        ('dou', paint_dou()), ('kasa', paint_kasa()), ('shield', paint_shield()), ('sode', paint_sode()),
        ('eyeL_plain', paint_eye_plain(True)), ('eyeR_plain', paint_eye_plain(False)), ('mouth_shout', paint_mouth_shout()),
        ('tenugui', paint_tenugui()), ('yumi_body', paint_yumi_body()), ('nora', paint_nora()),
        ('sohei_body', paint_sohei_body()), ('kariginu', paint_kariginu()), ('shinobi_body', paint_shinobi_body()), ('eboshi', paint_eboshi()),
        ('eyeL_monk', paint_eye_monk(True)), ('eyeR_monk', paint_eye_monk(False)), ('drumhead', paint_drumhead()), ('drumbody', paint_drumbody()),
        ('happi', paint_happi()), ('kabuto', paint_kabuto()), ('taimasou_body', paint_taimasou_body()), ('jinbaori', paint_jinbaori()),
    ]
    for key, img in cells:
        x, y, w, h = ENEMY_ATLAS[key]
        atlas.paste(img.resize((w, h), Image.LANCZOS), (x, y))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    atlas.convert('RGB').save(out / 'enemy-atlas.png', optimize=True)
    return out / 'enemy-atlas.png'


# ───────────────────────── 建模 ─────────────────────────
def decal_lite(b, name, cx, cz, w, h, rect, lift=0.006, sink=0.002):
    """敵人用的五官貼片（8 個三角形）：3×3 個點貼著頭的曲面，四個角沉進頭皮 sink、其他點浮在表面外 lift。
    畫的五官是橢圓（佔格子約 84%），角落本來就是皮膚色，沉下去看不到；和頭相交 → 稽核 D、E 量得到。
    lift 6 公釐：頭的緯線是一道稜（12×7 的球，一格 26°），貼片的點落在稜的兩側時，稜會凸出貼片 3～4 公釐、把眼睛中間切掉一條（樣張放大看到的）。"""
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new()
    # 貼著「實際的頭」（低面數的多面體，不是理想的橢球：一格的弦高可達 1.5 公分）：從正面往頭射線，打到的點再往外浮／往內沉
    head = next(p for p in b.parts if p.name.split('.')[0] == 'head')
    hb = bmesh.new()
    hb.from_mesh(head.data)
    hb.transform(head.matrix_world)
    tree = BVHTree.FromBMesh(hb)
    hb.free()
    g = []
    for j in range(3):
        row = []
        for i in range(3):
            x = cx - w / 2 + w * i / 2
            z = cz - h / 2 + h * j / 2
            hit, nrm, _, _ = tree.ray_cast(Vector((x, -2.0, z)), Vector((0, 1, 0)))
            off = -sink if (i != 1 and j != 1) else lift
            row.append(bm.verts.new(hit - nrm * 0 + Vector((0, -off, 0))))
        g.append(row)
    for j in range(2):
        for i in range(2):
            bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # 法線朝外（-Y）
    if sum(f.normal.y for f in bm.faces) > 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    b.uv(('fn', lambda co: rect_uv(rect, (co.x - (cx - w / 2)) / w, 1 - (co.z - (cz - h / 2)) / h)))
    ob = b._finish(bm, name, B.WHITE, None)
    # 法線照抄頭的（同玩家角色的 decal：卡通著色的明暗和旁邊的臉一樣，看不到方框）
    import bpy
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


def face(b, eye='stern', mouth='frown', eye_x=0.09, eye_z=0.8, eye_w=0.09, eye_h=0.115, mouth_z=0.69, mouth_w=0.07, mouth_h=0.035):
    """畫出來的臉：兩隻眼睛＋嘴（貼片）。位置用 head_y 算在表面上"""
    A = ENEMY_ATLAS
    for sx in (-1, 1):
        decal_lite(b, 'eye', sx * eye_x, eye_z, eye_w, eye_h, A[('eyeR_' if sx > 0 else 'eyeL_') + eye])
    if mouth:  # None = 嘴被布遮住（僧兵的裹頭、忍者的覆面）
        decal_lite(b, 'mouth', 0.0, mouth_z, mouth_w, mouth_h, A['mouth_' + mouth])


def body_base(b, hair_color, head_seg=(12, 7), hair_seg=(12, 8)):
    """頭（光滑的橢球）＋貼著頭的頭髮外殼"""
    b.sphere('head', B.HR, (0, 0, B.HC_Z), B.V_SKIN, None, scale=B.HS, seg=head_seg[0], rings=head_seg[1])
    B.hair_shell(b, 'hair', B.enemy_hairline, hair_color, seg=hair_seg, grow=1.08)


ASHIGARU_SPEC = {'head': ['head'], 'hair': ['hair'], 'eyes': ['eye'], 'mouth': ['mouth'], 'max_tris': 700}


def build_ashigaru():
    """足輕（第二版，D105 古代日本）：黑漆陣笠（正面金色三巴紋）、藍漆胴丸＋朱色編繩、草摺、肩上的袖、右手長槍、左前方木製手盾（盾照現有玩法保留）。
    輪廓靠「寬寬的斗笠＋比人高的槍＋前面一塊板子」；主色仍是藍（和舊版一樣，玩家認得）。"""
    B.lib.reset()
    B.use_head(0.86, 0.31, (1.02, 0.98, 0.96))
    b = B.Builder(atlas_white=WHITE_UV)
    A = ENEMY_ATLAS
    # 胴丸＋草摺：一個車削的身體（下面草摺外擴、腰收、胸口圓、肩膀收到脖子）；貼圖畫甲片、編繩、腰帶、草摺
    b.uv(cyl('dou')).lathe('dou', [(0.27, 0.17), (0.255, 0.3), (0.24, 0.33), (0.27, 0.45), (0.25, 0.58), (0.13, 0.66)], (0, 0, 0), B.WHITE, None, seg=12, close_top=False, close_bottom=True)  # 上面的封口在頭裡、看不到；下面封起來（腳的頂端插進去，貼圖那一列是暗色）
    # 腳：深色足袋（草摺下面露出來；腿藏在草摺裡，不做）
    for sx in (-1, 1):
        b.sphere('foot', 0.085, (sx * 0.11, -0.03, 0.085), '#3a3029', None, scale=(1, 1.35, 1.1), seg=5, rings=3)
    # 手臂：深藍的籠手（袖子）＋手；肩上一塊袖（肩甲）。左手往前伸、扶著盾
    for sx in (-1, 1):
        sh = (sx * 0.22, 0.0, 0.55)
        hand = (0.31, -0.08, 0.37) if sx > 0 else (-0.26, -0.2, 0.42)
        rod(b, 'arm', sh, hand, 0.075, 0.06, '#2e3550', None, seg=6, caps=False)
        b.sphere('hand', 0.07, hand, B.V_SKIN, None, seg=5, rings=3)
        b.uv(('fn', lambda co, sx=sx: rect_uv(A['sode'], co.y / 0.2 + 0.5, 0.5 - co.z / 0.17)))
        b.box('sode', (0.05, 0.2, 0.17), (sx * 0.285, 0.0, 0.5), B.WHITE, None, rot=(0, sx * 0.35, 0))
    body_base(b, '#2e2426')
    face(b)
    # 陣笠：寬而淺的圓錐（帽緣半徑 0.44，比頭寬），前緣微微抬起露出臉；內側蓋住頭頂（和頭髮相交）
    tilt = -0.12
    hz = B.HC_Z + 0.2
    b.uv(cyl('kasa')).lathe('jingasa', [(0.44, 0.0), (0.42, 0.03), (0.24, 0.11), (0.0, 0.175)], (0, 0, hz), B.WHITE, None, seg=12, rot=(tilt, 0, 0), close_top=False, close_bottom=False)
    # 帽子內側（從下面看是暗的，不是看穿）：一個更淺的反向圓錐，蓋在頭頂上
    b.lathe('kasain', [(0.43, -0.002), (0.0, 0.1)], (0, 0, hz), '#1e1a22', None, seg=12, rot=(tilt, 0, 0), close_top=False, close_bottom=False)
    # 長槍：右手握著、立在身體右前方（槍尖比陣笠高）；穗下一個朱色的槍纓
    px, py = 0.31, -0.08
    rod(b, 'pole', (px, py, 0.17), (px, py, 1.5), 0.022, 0.02, '#3a2a22', None, seg=5, caps=False)
    b.sphere('tassel', 0.04, (px, py, 1.5), '#d8382a', None, scale=(1, 1, 1.3), seg=4, rings=3)
    b.cone('blade', 0.04, 0.0, 0.24, (px, py, 1.64), '#e8eef4', None, seg=4, scale=(1, 0.4, 1))
    # 手盾：左前方一塊木板（往外轉一點，不會整個擋住胸前的胴丸）
    b.uv(('fn', lambda co: rect_uv(A['shield'], co.x / 0.3 + 0.5, 0.5 - co.z / 0.44)))
    b.box('shield', (0.3, 0.04, 0.44), (-0.2, -0.3, 0.44), B.WHITE, None, rot=(0.08, 0, -0.45))
    tri_report(b)
    return B.finish_enemy(b, ASHIGARU_SPEC, '足輕', 'Ashigaru', 'ashigaru.glb')


YUMI_SPEC = {'head': ['head'], 'hair': ['hair'], 'eyes': ['eye'], 'mouth': ['mouth'], 'max_tris': 700}


def build_yumi():
    """弓手（D105）：梅紫的直垂＋袴、背後白色的襷、白鉢卷（後面兩條長飄帶）、頭頂的髷、背上的箙（白箭羽）、
    左手一把比人高的和弓（黑漆、握把在下三分之一、白色握把）。頂視角的記號＝白鉢卷＋白箭羽；側面輪廓＝大弓。"""
    B.lib.reset()
    B.use_head(0.86, 0.31, (1.02, 0.98, 0.96))
    b = B.Builder(atlas_white=WHITE_UV)
    b.uv(cyl('yumi_body')).lathe('robe', [(0.27, 0.17), (0.25, 0.3), (0.24, 0.34), (0.265, 0.45), (0.24, 0.58), (0.12, 0.66)], (0, 0, 0), B.WHITE, None, seg=10, close_top=False, close_bottom=True)
    for sx in (-1, 1):
        b.sphere('foot', 0.085, (sx * 0.11, -0.03, 0.085), '#3a3029', None, scale=(1, 1.35, 1.1), seg=5, rings=3)
    # 手臂：左手往外伸、握著弓；右手在胸前（拉弦的手，戴弓懸＝褐色）
    bow_x, bow_y, grip_z = -0.4, -0.1, 0.46
    for sx in (-1, 1):
        sh = (sx * 0.21, 0.0, 0.55)
        hand = (bow_x + 0.03, bow_y, grip_z) if sx < 0 else (0.2, -0.2, 0.46)
        rod(b, 'arm', sh, hand, 0.075, 0.06, '#6a4884', None, seg=6, caps=False)
        b.sphere('hand', 0.065, hand, B.V_SKIN if sx < 0 else '#8a5a34', None, seg=4, rings=3)
    body_base(b, '#2e2426')
    face(b)
    # 髷：頭頂往後一小段
    rod(b, 'mage', (0, 0.04, B.HC_Z + B.HR * 0.95), (0, 0.17, B.HC_Z + B.HR * 1.0), 0.04, 0.035, '#2e2426', None, seg=5)
    # 白鉢卷（壓在髮際線上）＋後面兩條長飄帶
    b.torus('band', B.HR * 1.06, 0.035, (0, 0, B.HC_Z + B.HR * 0.36), '#fbf8f0', None, rot=(-0.12, 0, 0), seg=10, tube=3, scale=(B.HS[0], B.HS[1], 1))
    for sx in (-1, 1):
        rod(b, 'tail', (sx * 0.03, B.HR * 1.02, B.HC_Z + 0.1), (sx * 0.13, B.HR * 1.45, B.HC_Z - 0.16), 0.03, 0.022, '#fbf8f0', None, seg=4, caps=False)
    # 箙（背上的箭筒，往右上斜）＋露出來的白箭羽
    q0, q1 = (0.06, 0.25, 0.3), (0.2, 0.3, 0.82)
    rod(b, 'quiver', q0, q1, 0.075, 0.07, '#5a3a22', None, seg=6)
    b.sphere('fletch', 0.08, (0.22, 0.31, 0.9), '#fbf8f0', None, scale=(1.0, 0.8, 1.2), seg=5, rings=3)
    # 和弓：握把在下三分之一（z = grip_z），上下兩端往身體這邊彎；一段一段的細桿（黑漆），握把那段白
    lo, hi = 0.18, 1.62
    pts = []
    for k in range(7):
        t = k / 6
        z = lo + (hi - lo) * t
        # 弓身的彎：握把那裡最外，兩端往內（x 往 +）——上端比下端長
        u = (z - grip_z) / ((hi - grip_z) if z > grip_z else (grip_z - lo))
        pts.append((bow_x + 0.14 * u * u, bow_y, z))
    for k in range(6):
        mid = (pts[k][2] + pts[k + 1][2]) / 2
        col = '#f0e8d8' if abs(mid - grip_z) < 0.13 else '#2a2026'
        rod(b, 'bow', pts[k], pts[k + 1], 0.022, 0.022, col, None, seg=4, caps=False)
    rod(b, 'string', pts[0], pts[-1], 0.008, 0.008, '#e8e0d0', None, seg=3, caps=False)
    tri_report(b)
    return B.finish_enemy(b, YUMI_SPEC, '弓手', 'Yumi', 'yumi.glb')


VILLAGER_SPEC = {'head': ['head'], 'hair': ['hood'], 'eyes': ['eye'], 'mouth': ['mouth'], 'max_tris': 600}


def build_villager():
    """村人（D105）：土褐的野良着（細條紋、深藍前掛け）、淺藍白點的手拭い頬被り（蓋住頭頂與兩頰、下巴打結）、右手一把鍬（木柄、鐵刃）。
    頂視角的記號＝淺藍的頭；最多的敵人，面數比別人少（≤ 600）。"""
    B.lib.reset()
    B.use_head(0.86, 0.31, (1.02, 0.98, 0.96))
    b = B.Builder(atlas_white=WHITE_UV)
    b.uv(cyl('nora')).lathe('robe', [(0.26, 0.17), (0.25, 0.3), (0.265, 0.42), (0.24, 0.56), (0.12, 0.65)], (0, 0, 0), B.WHITE, None, seg=10, close_top=False, close_bottom=True)
    for sx in (-1, 1):
        b.sphere('foot', 0.085, (sx * 0.11, -0.03, 0.085), '#5a4030', None, scale=(1, 1.35, 1.1), seg=5, rings=3)
    hoe_x, hoe_y = 0.3, -0.1
    for sx in (-1, 1):
        sh = (sx * 0.21, 0.0, 0.54)
        hand = (hoe_x, hoe_y, 0.42) if sx > 0 else (-0.29, -0.05, 0.36)
        rod(b, 'arm', sh, hand, 0.07, 0.06, '#86664a', None, seg=6, caps=False)
        b.sphere('hand', 0.065, hand, B.V_SKIN, None, seg=4, rings=3)
    b.sphere('head', B.HR, (0, 0, B.HC_Z), B.V_SKIN, None, scale=B.HS, seg=12, rings=7)
    face(b, eye='plain', mouth='shout', mouth_h=0.04)
    # 手拭い頬被り：像頭髮一樣貼著頭的一片布（邊緣在額頭、兩側包住耳朵到下巴）＋下巴底下的結
    b.uv(cyl('tenugui'))
    B.hair_shell(b, 'hood', B.hood_line, B.WHITE, seg=(12, 8), grow=1.1)
    b.sphere('knot', 0.05, (0, -0.12, B.HC_Z - B.HR * 0.93), '#78acec', None, scale=(1.3, 0.8, 0.8), seg=5, rings=3)
    # 鍬：右手握著立在身側，鐵刃在上端往前彎
    rod(b, 'handle', (hoe_x, hoe_y, 0.17), (hoe_x, hoe_y, 1.12), 0.024, 0.022, '#8a6038', None, seg=4, caps=False)
    b.box('hoe', (0.15, 0.24, 0.03), (hoe_x, hoe_y - 0.1, 1.06), '#c6ccd4', None, rot=(-1.0, 0, 0))
    tri_report(b)
    return B.finish_enemy(b, VILLAGER_SPEC, '村人', 'Villager', 'villager.glb')


def shell_below(b, name, zline, color, seg=(12, 8), grow=1.08):
    """包住頭「下半部」的一片布（裹頭、忍者的覆面）：比頭大一點的橢球，只留 z 低於 zline 的面（眼睛以下、整圈）"""
    import bmesh
    r = B.HR * grow
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg[0], v_segments=seg[1], radius=r)
    dead = [f for f in bm.faces if all(B.HC_Z + v.co.z * B.HS[2] > zline for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    for v in list(bm.verts):
        if not v.link_faces:
            bm.verts.remove(v)
    # 上緣貼齊 zline（不然是鋸齒）
    for v in bm.verts:
        if B.HC_Z + v.co.z * B.HS[2] > zline:
            zl = (zline - B.HC_Z) / B.HS[2]
            den = math.sqrt(max(r * r - v.co.z ** 2, 1e-9))
            k = math.sqrt(max(r * r - zl * zl, 0.0)) / den
            v.co.x *= k
            v.co.y *= k
            v.co.z = zl
    return b._finish(bm, name, color, None, (0, 0, B.HC_Z), (0, 0, 0), B.HS)


SOHEI_SPEC = {'head': ['head'], 'hair': ['hood'], 'eyes': ['eye'], 'max_tris': 700}


def build_sohei():
    """僧兵（D105，護法）：白色裹頭（頭巾包住頭與下半臉，只露出眼睛）、墨黑僧衣＋芥子黃袈裟、白帶、右手比人高的薙刀（彎刃）。
    頂視角的記號＝整顆白頭；輪廓＝長柄＋彎刃。"""
    B.lib.reset()
    B.use_head(0.86, 0.31, (1.02, 0.98, 0.96))
    b = B.Builder(atlas_white=WHITE_UV)
    b.uv(cyl('sohei_body')).lathe('robe', [(0.28, 0.17), (0.265, 0.3), (0.275, 0.44), (0.25, 0.57), (0.12, 0.66)], (0, 0, 0), B.WHITE, None, seg=10, close_top=False, close_bottom=True)
    for sx in (-1, 1):
        b.sphere('foot', 0.085, (sx * 0.11, -0.03, 0.085), '#2a2628', None, scale=(1, 1.35, 1.1), seg=5, rings=3)
    px, py = 0.33, -0.1
    for sx in (-1, 1):
        sh = (sx * 0.22, 0.0, 0.55)
        hand = (px, py, 0.42) if sx > 0 else (0.1, -0.26, 0.5)  # 左手在胸前、也握著薙刀的柄
        rod(b, 'arm', sh, hand, 0.08, 0.065, '#3a3842', None, seg=6, caps=False)
        b.sphere('hand', 0.065, hand, B.V_SKIN, None, seg=4, rings=3)
    b.sphere('head', B.HR, (0, 0, B.HC_Z), B.V_SKIN, None, scale=B.HS, seg=12, rings=7)
    face(b, mouth=None)
    white = '#d6e2f6'  # 冷白：暖白在暖色的光下偏粉，頂視角像光頭（轉檯圖看到的）
    B.hair_shell(b, 'hood', B.hood_line, white, seg=(12, 8), grow=1.1)
    shell_below(b, 'mask', 0.742, white, seg=(12, 8), grow=1.1)
    # 薙刀：長柄（斜立在右手）＋彎的刃（兩段，往前彎）＋鍔
    top = (px, py - 0.06, 1.42)
    rod(b, 'pole', (px, py + 0.04, 0.17), top, 0.022, 0.022, '#4a2e20', None, seg=5, caps=False)
    b.sphere('tsuba', 0.045, top, '#c8a040', None, scale=(1, 1, 0.4), seg=5, rings=3)
    m = (px, py - 0.1, 1.62)
    tip = (px, py - 0.24, 1.78)
    rod(b, 'blade', top, m, 0.04, 0.032, '#e6ecf2', None, seg=4, caps=False)
    rod(b, 'blade', m, tip, 0.032, 0.004, '#e6ecf2', None, seg=4)
    tri_report(b)
    return B.finish_enemy(b, SOHEI_SPEC, '僧兵', 'Sohei', 'sohei.glb')


SHINOBI_SPEC = {'head': ['head'], 'hair': ['hood'], 'eyes': ['eye'], 'max_tris': 700}


def build_shinobi():
    """忍者（D105，衝刺）：深藍黑的忍裝束（瘦一號）、頭巾包住頭與下半臉（只露眼睛）、桃紅的鉢巻＋兩條長飄帶、桃紅腰帶、
    背上斜背的忍刀（柄在右肩上）、右手反握的苦無。頂視角的記號＝桃紅的鉢巻與飄帶；輪廓＝瘦小＋肩上的刀柄。"""
    B.lib.reset()
    B.use_head(0.86, 0.31, (1.02, 0.98, 0.96))
    b = B.Builder(atlas_white=WHITE_UV)
    b.uv(cyl('shinobi_body')).lathe('robe', [(0.22, 0.17), (0.215, 0.3), (0.235, 0.44), (0.215, 0.57), (0.11, 0.65)], (0, 0, 0), B.WHITE, None, seg=10, close_top=False, close_bottom=True)
    for sx in (-1, 1):
        b.sphere('foot', 0.08, (sx * 0.1, -0.03, 0.085), '#1e2236', None, scale=(1, 1.35, 1.1), seg=5, rings=3)
    for sx in (-1, 1):
        sh = (sx * 0.19, 0.0, 0.54)
        hand = (0.27, -0.14, 0.4) if sx > 0 else (-0.26, -0.06, 0.38)
        rod(b, 'arm', sh, hand, 0.065, 0.055, '#2a3050', None, seg=6, caps=False)
        b.sphere('hand', 0.06, hand, '#2a3050', None, seg=4, rings=3)  # 手甲（深色）
    b.sphere('head', B.HR, (0, 0, B.HC_Z), B.V_SKIN, None, scale=B.HS, seg=12, rings=7)
    face(b, mouth=None)
    navy = '#2e3456'
    B.hair_shell(b, 'hood', B.hood_line, navy, seg=(12, 8), grow=1.1)
    shell_below(b, 'mask', 0.742, navy, seg=(12, 8), grow=1.1)
    pink = '#ff4fa0'
    b.torus('band', B.HR * 1.12, 0.045, (0, 0, B.HC_Z + B.HR * 0.42), pink, None, rot=(-0.12, 0, 0), seg=10, tube=3, scale=(B.HS[0], B.HS[1], 1))
    for sx in (-1, 1):
        rod(b, 'tail', (sx * 0.03, B.HR * 1.08, B.HC_Z + 0.12), (sx * 0.16, B.HR * 1.7, B.HC_Z - 0.06), 0.03, 0.02, pink, None, seg=4, caps=False)
    # 忍刀：背上斜背（柄從右肩上露出來）
    rod(b, 'saya', (-0.18, 0.24, 0.3), (0.16, 0.26, 0.86), 0.03, 0.03, '#141420', None, seg=5, caps=False)
    rod(b, 'tsuka', (0.16, 0.26, 0.86), (0.25, 0.27, 1.02), 0.026, 0.026, '#7a2a50', None, seg=4)
    # 苦無：右手反握，刃朝下前方
    hx, hy, hz = 0.27, -0.14, 0.4
    rod(b, 'kunai', (hx, hy, hz), (hx + 0.02, hy - 0.06, hz - 0.2), 0.03, 0.002, '#c8d0dc', None, seg=4)
    b.sphere('pommel', 0.025, (hx - 0.01, hy + 0.02, hz + 0.06), '#c8d0dc', None, seg=4, rings=3)  # 苦無尾端的環（環要 36 個三角形，用一顆小球代替）
    tri_report(b)
    return B.finish_enemy(b, SHINOBI_SPEC, '忍者', 'Shinobi', 'shinobi.glb')


ONMYOJI_SPEC = {'head': ['head'], 'hair': ['hair'], 'eyes': ['eye'], 'mouth': ['mouth'], 'max_tris': 700}


def build_onmyoji():
    """陰陽師（D105，紅圈）：白狩衣（淡灰菱紋、胸前紺、紅色當帶）＋紺袴、兩邊垂下的寬袖、高高的黑烏帽子（正面朱色五芒星）、
    右手前面一張符（白紙紅字）。頂視角的記號＝兩塊白袖＋黑帽子；輪廓＝高帽子。"""
    B.lib.reset()
    B.use_head(0.86, 0.31, (1.02, 0.98, 0.96))
    b = B.Builder(atlas_white=WHITE_UV)
    b.uv(cyl('kariginu')).lathe('robe', [(0.29, 0.17), (0.27, 0.3), (0.27, 0.44), (0.25, 0.57), (0.12, 0.66)], (0, 0, 0), B.WHITE, None, seg=10, close_top=False, close_bottom=True)
    for sx in (-1, 1):
        b.sphere('foot', 0.085, (sx * 0.11, -0.03, 0.085), '#20202a', None, scale=(1, 1.35, 1.1), seg=5, rings=3)
    for sx in (-1, 1):
        # 寬袖：肩膀垂到腰（白；袖括りの紅紐要 72 個三角形，超過預算，不做——紅色靠當帶與符）
        b.sphere('sleeve', 0.16, (sx * 0.31, 0.02, 0.4), '#f4f2f8', None, scale=(0.6, 0.95, 1.2), seg=8, rings=5)
    hand = (0.24, -0.27, 0.48)
    b.sphere('hand', 0.06, hand, B.V_SKIN, None, seg=4, rings=3)
    rod(b, 'wrist', (0.3, -0.05, 0.42), hand, 0.06, 0.05, '#f4f2f8', None, seg=5, caps=False)
    body_base(b, '#2e2426')
    face(b, eye='plain', mouth='frown')
    # 立烏帽子：頭頂往上、往後微斜的高帽子（前後扁、上面圓；第一版收成尖頂，像巫師帽），底部壓進頭髮
    b.uv(cyl('eboshi')).lathe('eboshi', [(0.2, 0.0), (0.2, 0.15), (0.185, 0.3), (0.14, 0.41), (0.0, 0.46)], (0, 0.04, B.HC_Z + B.HR * 0.62), B.WHITE, None, seg=8, rot=(0.2, 0, 0), scale=(1, 0.72, 1), close_top=False, close_bottom=False)
    # 符：右手前面一張豎著的白紙（紅字畫在頂點色上：中間一條紅）
    b.box('ofuda', (0.1, 0.012, 0.22), (0.24, -0.33, 0.58), '#f8f2dc', None, rot=(0.15, 0, 0.2))
    b.box('seal', (0.03, 0.016, 0.14), (0.24, -0.335, 0.58), '#d8382a', None, rot=(0.15, 0, 0.2))
    tri_report(b)
    return B.finish_enemy(b, ONMYOJI_SPEC, '陰陽師', 'Onmyoji', 'onmyoji.glb')


TAIKO_SPEC = {'head': ['head'], 'hair': ['hair'], 'eyes': ['eye'], 'mouth': ['mouth'], 'max_tris': 700}


def disc(b, name, r, loc, rot, rect, color=None, seg=12):
    """一片圓（鼓皮）：貼圖那一格對應整個圓"""
    b.uv(('fn', lambda co: rect_uv(rect, co.x / (2 * r) + 0.5, 0.5 - co.y / (2 * r))))
    return b.lathe(name, [(r, 0.0), (0.0, 0.0)], loc, color or B.WHITE, None, seg=seg, rot=rot, close_top=False, close_bottom=False)


def build_taiko():
    """太鼓兵（D105，鼓舞）：鼠色的法被（白襟、背後白圈、紅帶）＋深色股引、紅鉢巻、胸前掛一面太鼓（朱漆鼓身、金鉚釘；
    鼓皮朝上前方，玩家從正面與頂視角都看得到米白的鼓皮＋三巴紋）、兩手各一根鼓槌舉起來。頂視角的記號＝鼓皮。"""
    B.lib.reset()
    B.use_head(0.86, 0.31, (1.02, 0.98, 0.96))
    b = B.Builder(atlas_white=WHITE_UV)
    A = ENEMY_ATLAS
    b.uv(cyl('happi')).lathe('robe', [(0.27, 0.17), (0.255, 0.3), (0.27, 0.44), (0.25, 0.57), (0.12, 0.66)], (0, 0, 0), B.WHITE, None, seg=10, close_top=False, close_bottom=True)
    for sx in (-1, 1):
        b.sphere('foot', 0.085, (sx * 0.11, -0.03, 0.085), '#2a2830', None, scale=(1, 1.35, 1.1), seg=5, rings=3)
    for sx in (-1, 1):
        sh = (sx * 0.21, 0.0, 0.55)
        hand = (sx * 0.29, -0.24, 0.62)
        rod(b, 'arm', sh, hand, 0.07, 0.06, '#7c7c88', None, seg=6, caps=False)
        b.sphere('hand', 0.065, hand, B.V_SKIN, None, seg=4, rings=3)
        # 鼓槌：往上斜舉（準備打下去）
        rod(b, 'bachi', hand, (sx * 0.36, -0.36, 0.9), 0.025, 0.03, '#c89a62', None, seg=4)
    body_base(b, '#2e2426')
    face(b, mouth='shout', mouth_h=0.04)
    b.torus('band', B.HR * 1.06, 0.036, (0, 0, B.HC_Z + B.HR * 0.36), '#e0382a', None, rot=(-0.12, 0, 0), seg=10, tube=3, scale=(B.HS[0], B.HS[1], 1))
    # 太鼓：掛在胸前、鼓皮朝上前方（Rx(0.65)：z 軸 → (0, -0.6, 0.8)）。第一版背在背上：敵人是面對玩家走過來的，鼓被頭擋住、頂視角看不到鼓皮
    ax = 0.65
    c = (0.0, -0.33, 0.4)
    depth, r = 0.16, 0.23
    b.uv(cyl('drumbody')).cone('drum', r, r, depth, c, B.WHITE, None, rot=(ax, 0, 0), seg=12, caps=False)
    n = (0.0, -math.sin(ax), math.cos(ax))
    disc(b, 'skin', r, (c[0], c[1] + n[1] * depth / 2, c[2] + n[2] * depth / 2), (ax, 0, 0), A['drumhead'])
    disc(b, 'skin', r, (c[0], c[1] - n[1] * depth / 2, c[2] - n[2] * depth / 2), (ax + math.pi, 0, 0), A['drumhead'])
    # 揹帶：兩肩到鼓
    for sx in (-1, 1):
        rod(b, 'strap', (sx * 0.15, -0.12, 0.6), (sx * 0.2, -0.3, 0.45), 0.02, 0.02, '#5a3a22', None, seg=4, caps=False)
    tri_report(b)
    return B.finish_enemy(b, TAIKO_SPEC, '太鼓兵', 'Taiko', 'taiko.glb')


# 頭目（遊戲裡放大 2.4 倍）：分段比較細（輪廓在畫面上大很多）；上限 6000（docs/37 第 3 節），這裡給 3000
TAIMASOU_SPEC = {'head': ['head'], 'hair': [], 'eyes': ['eye'], 'mouth': ['mouth'], 'bald': True, 'max_tris': 3000}


def build_taimasou():
    """退魔僧（第 1 關頭目，D105）：光頭、白色長壽眉、紫衣＋金色袈裟（田相）＋左胸的金色袈裟環、寬袖（金色袖口）、
    脖子一圈大念珠（中間一顆金珠）、右手錫杖（頂端金色的大環＋四個小環）、白足袋＋一本歯の高下駄。
    頂視角的記號＝金色袈裟＋錫杖的金環。比小兵華麗一階（主 session：頭目是最顯眼的角色）。"""
    B.lib.reset()
    B.use_head(0.86, 0.31, (1.02, 0.98, 0.96))
    b = B.Builder(atlas_white=WHITE_UV)
    b.uv(cyl('taimasou_body')).lathe('robe', [(0.31, 0.17), (0.3, 0.26), (0.29, 0.36), (0.3, 0.46), (0.27, 0.56), (0.2, 0.63), (0.12, 0.67)], (0, 0, 0), B.WHITE, None, seg=24, close_top=False, close_bottom=True)
    for sx in (-1, 1):
        b.sphere('foot', 0.09, (sx * 0.12, -0.03, 0.11), '#f2eee4', None, scale=(1, 1.35, 1.0), seg=8, rings=5)  # 白足袋
        # 高下駄（一本歯：修驗的感覺）＋紅鼻緒
        b.box('geta', (0.15, 0.3, 0.035), (sx * 0.12, -0.03, 0.05), '#8a6038', None)
        b.box('tooth', (0.13, 0.05, 0.05), (sx * 0.12, -0.03, 0.017), '#6a4828', None)
        b.sphere('sleeve', 0.17, (sx * 0.33, -0.02, 0.42), '#6a48a8', None, scale=(0.62, 0.95, 1.2), seg=12, rings=8)
        # 袖口的金邊
        b.torus('cuff', 0.085, 0.016, (sx * 0.35, -0.06, 0.25), '#f0c040', None, rot=(1.1, 0, sx * 0.2), seg=12, tube=4, scale=(1, 0.8, 1))
    staff_x, staff_y = 0.4, -0.14
    hands = [(staff_x, staff_y, 0.44), (-0.12, -0.27, 0.5)]  # 左手在胸前（合掌的手勢）
    for hnd in hands:
        b.sphere('hand', 0.07, hnd, B.V_SKIN, None, seg=8, rings=6)
    rod(b, 'wrist', (0.34, -0.06, 0.42), hands[0], 0.07, 0.06, '#6a48a8', None, seg=8, caps=False)
    rod(b, 'wrist', (-0.3, -0.08, 0.42), hands[1], 0.07, 0.06, '#6a48a8', None, seg=8, caps=False)
    b.sphere('head', B.HR, (0, 0, B.HC_Z), B.V_SKIN, None, scale=B.HS, seg=24, rings=16)
    # 袈裟環：左胸上一個金色的環（袈裟的扣）
    b.torus('kan', 0.06, 0.016, (-0.12, -0.255, 0.5), '#f0c040', None, rot=(math.pi / 2 - 0.3, 0, 0), seg=14, tube=4)
    face(b, eye='monk', mouth='frown', eye_h=0.12, eye_z=0.83, mouth_z=0.71)  # 光頭：稽核的「髮際線」是頭頂，眼睛要高一點
    # 念珠：脖子一圈 12 顆深褐的大珠＋正面一顆金珠（珠子要互相碰到，不然稽核的懸空零件會抓）
    for i in range(12):
        a = math.radians(i * 30)
        col = '#f0c040' if i == 0 else '#4a2c1c'
        b.sphere('bead', 0.06 if i else 0.07, (0.22 * math.sin(a), -0.2 * math.cos(a), 0.6 - 0.05 * math.cos(a)), col, None, seg=6, rings=4)
    # 錫杖：長杖＋頂端的金色大環＋四個小環＋寶珠
    rod(b, 'staff', (staff_x, staff_y, 0.17), (staff_x, staff_y, 1.42), 0.026, 0.024, '#5a3a22', None, seg=8, caps=False)
    top = (staff_x, staff_y, 1.55)
    b.torus('ring', 0.13, 0.02, top, '#f0c040', None, rot=(math.pi / 2, 0, 0), seg=16, tube=4)
    for k, dx in enumerate((-0.11, -0.05, 0.05, 0.11)):
        b.torus('ringlet', 0.04, 0.01, (staff_x + dx, staff_y, top[2] - 0.05 - 0.02 * (abs(dx) < 0.08)), '#f0c040', None, rot=(math.pi / 2, 0, 0), seg=8, tube=3)
    b.sphere('jewel', 0.04, (staff_x, staff_y, top[2] + 0.14), '#f0c040', None, seg=8, rings=5)
    tri_report(b)
    return B.finish_enemy(b, TAIMASOU_SPEC, '退魔僧', 'Taimasou', 'taimasou.glb')


KAWAGARI_SPEC = {'head': ['head'], 'hair': ['hair'], 'eyes': ['eye'], 'mouth': ['mouth'], 'max_tris': 3000, 'loose_ok': ['knot']}


def build_kawagari():
    """獵河武士（第 2 關頭目，D105）：兜（鐵黑的鉢、金色鍬形、日輪＋三日月の前立、吹返し、往外張的錣）、深青陣羽織（金色衣領、金邊、背後白色波紋家紋）、
    前面露出黑漆胴＋紅編繩、草摺、大袖、金邊的籠手、右手扛著的大太刀（白柄、金鍔、長刃靠在右肩）、左腰的打刀、左肩一圈捲起來的網。
    頂視角的記號＝金色鍬形＋深青陣羽織；輪廓＝兜的角＋肩上的長刀與網。"""
    B.lib.reset()
    B.use_head(0.86, 0.31, (1.02, 0.98, 0.96))
    b = B.Builder(atlas_white=WHITE_UV)
    A = ENEMY_ATLAS
    b.uv(cyl('jinbaori')).lathe('robe', [(0.3, 0.17), (0.29, 0.26), (0.27, 0.34), (0.29, 0.46), (0.27, 0.56), (0.2, 0.63), (0.12, 0.67)], (0, 0, 0), B.WHITE, None, seg=20, close_top=False, close_bottom=True)
    for sx in (-1, 1):
        b.sphere('foot', 0.09, (sx * 0.12, -0.03, 0.09), '#22222a', None, scale=(1, 1.35, 1.1), seg=8, rings=5)
        b.uv(('fn', lambda co: rect_uv(A['sode'], co.y / 0.24 + 0.5, 0.5 - co.z / 0.2)))
        b.box('sode', (0.05, 0.24, 0.2), (sx * 0.3, 0.0, 0.5), B.WHITE, None, rot=(0, sx * 0.35, 0))
    hands = [(0.3, -0.18, 0.5), (-0.3, -0.06, 0.4)]
    for k, hnd in enumerate(hands):
        sx = 1 if k == 0 else -1
        rod(b, 'arm', (sx * 0.22, 0.0, 0.55), hnd, 0.075, 0.065, '#22222a', None, seg=8, caps=False)
        b.sphere('hand', 0.07, hnd, B.V_SKIN, None, seg=8, rings=6)
    body_base(b, '#2e2426', head_seg=(24, 16), hair_seg=(24, 16))
    face(b, eye='stern', mouth='frown')
    # 陣羽織的金色衣領
    b.torus('collar', 0.15, 0.025, (0, -0.01, 0.635), '#ffd466', None, rot=(0.1, 0, 0), seg=16, tube=4)
    # 籠手：前臂的鐵板（黑）＋金色的手甲邊
    for k, hnd in enumerate(hands):
        sx = 1 if k == 0 else -1
        b.torus('kote', 0.06, 0.014, hnd, '#ffd466', None, rot=(1.2, 0, sx * 0.4), seg=10, tube=4)
    # 腰の刀（打刀）：左腰斜插（黑鞘、白柄、金鍔）
    rod(b, 'saya', (-0.24, -0.2, 0.36), (-0.2, 0.42, 0.22), 0.03, 0.026, '#141418', None, seg=6, caps=False)
    rod(b, 'tsuka2', (-0.24, -0.2, 0.36), (-0.26, -0.38, 0.4), 0.028, 0.028, '#f0ece0', None, seg=6)
    b.sphere('tsuba2', 0.05, (-0.24, -0.21, 0.36), '#ffd466', None, scale=(1, 0.35, 1), seg=8, rings=4)
    # 兜：鉢（蓋住頭頂、前緣在眉毛上）＋往外張的錣（後面與兩側）＋吹返し＋金色鍬形＋前立
    hz = B.HC_Z + 0.08
    b.uv(cyl('kabuto')).lathe('kabuto', [(0.355, 0.0), (0.35, 0.08), (0.31, 0.17), (0.22, 0.26), (0.1, 0.31), (0.0, 0.32)], (0, 0.01, hz), B.WHITE, None, seg=20, rot=(-0.08, 0, 0), close_top=False, close_bottom=False)
    sh = b.lathe('shikoro', [(0.345, 0.03), (0.4, -0.06), (0.45, -0.16)], (0, 0.02, hz + 0.01), '#24467e', None, seg=20, rot=(-0.08, 0, 0), close_top=False, close_bottom=False)
    trim_front(sh, -0.12)  # 錣只在後面與兩側（第一版一整圈，前面那段把臉蓋住）
    for sx in (-1, 1):
        b.box('fukigaeshi', (0.04, 0.12, 0.1), (sx * 0.32, -0.2, hz + 0.03), '#ffd466', None, rot=(0, sx * -0.4, sx * 0.5))
        # 鍬形：從額頭往上外張的兩根金角（V 字）
        base = (sx * 0.06, -0.33, hz + 0.08)
        rod(b, 'kuwagata', base, (sx * 0.2, -0.36, hz + 0.36), 0.03, 0.012, '#ffd466', None, seg=4)
    # 前立：金色的半月（日輪の上に三日月）
    b.sphere('maedate', 0.05, (0, -0.34, hz + 0.09), '#ffd466', None, scale=(1, 0.4, 1), seg=8, rings=5)
    b.torus('crescent', 0.09, 0.018, (0, -0.35, hz + 0.16), '#ffd466', None, rot=(math.pi / 2, 0, 0), seg=16, tube=4)
    # 大太刀：右手握著、刃靠在右肩往後上
    grip = hands[0]
    rod(b, 'tsuka', (grip[0], grip[1] - 0.04, grip[2] - 0.1), (grip[0], grip[1] + 0.03, grip[2] + 0.12), 0.03, 0.03, '#f0ece0', None, seg=6)
    tsuba = (grip[0], grip[1] + 0.04, grip[2] + 0.14)
    b.sphere('tsuba', 0.07, tsuba, '#ffd466', None, scale=(1, 0.35, 1), rot=(0.6, 0, 0), seg=8, rings=4)
    rod(b, 'blade', tsuba, (grip[0] - 0.02, 0.52, 1.32), 0.035, 0.008, '#e6ecf2', None, seg=4, caps=False)
    # 網：左肩扛一圈（往後斜）＋幾個結
    net_c, net_r = (-0.26, 0.08, 0.66), 0.17
    b.torus('net', net_r, 0.05, net_c, '#c8b48a', None, rot=(0.3, -1.2, 0), seg=14, tube=5)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        x, y, z = net_r * math.cos(a), net_r * math.sin(a), 0.0
        rx, ry = 0.3, -1.2
        y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
        x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
        b.sphere('knot', 0.045, (net_c[0] + x, net_c[1] + y, net_c[2] + z), '#a8925e', None, seg=6, rings=4)
    tri_report(b)
    return B.finish_enemy(b, KAWAGARI_SPEC, '獵河武士', 'Kawagari', 'kawagari.glb')


def trim_front(ob, ymax):
    """刪掉零件前面（局部座標 y < ymax 的面；臉朝 -Y）"""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    dead = [f for f in bm.faces if f.calc_center_median().y < ymax]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    for v in list(bm.verts):
        if not v.link_faces:
            bm.verts.remove(v)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def rod(b, name, p1, p2, r1, r2, color, bone=None, seg=6, caps=True):
    """兩點之間的圓錐桿（同 build.py 的 rod，多一個 caps：兩端埋在手裡、身體裡的不用封口，省三角形）"""
    from mathutils import Vector
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
    return b.cone(name, r1, r2, d.length, tuple((p1 + p2) / 2), color, bone, rot=tuple(rot), seg=seg, caps=caps)


def tri_report(b):
    """每個零件的三角形數（建模時印出來，超過預算時知道該砍哪裡）"""
    acc = {}
    for o in b.parts:
        n = o.name.split('.')[0]
        acc[n] = acc.get(n, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print('   三角形（零件）：' + '、'.join(f'{k} {v}' for k, v in sorted(acc.items(), key=lambda kv: -kv[1])))
