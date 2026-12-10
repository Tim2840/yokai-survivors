"""玩家角色的貼圖集（docs/37 第一、二批）：臉（眼睛、嘴、腮紅）、布料、編織、木紋、頭髮、燈籠紙、龜殼、虎皮，全部用程式畫（不是別人的圖）。
三隻妖怪共用同一個版面（atlas.py），每隻一張圖：chochin／kappa／oni-atlas.png；畫風一致（同一套眼睛的畫法），顏色與內容依 STYLES。
用法：python3 tools/blender/paint_atlas.py [輸出資料夾，預設 src/assets/textures] [角色]（build.py 建模前也會自動呼叫）
- chochin-atlas.png（1024）：base color；眼睛／嘴／腮紅／燈籠紙是真實顏色（頂點色白），布料／編織／木紋／頭髮是「細節」（≈0.8～1，乘在頂點色上）。
- chochin-glow.png（256）：發光貼圖，只有燈籠紙那一格亮（燈籠紙從獨立的發光網格改成身體的一部分，少一次 draw call）。
- 形狀先畫在 4 倍大的畫布上再縮小（抗鋸齒）；乾淨卡通：清楚的色塊＋柔和的漸層，不放照片雜訊。
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas import CHOCHIN as R, SIZE, SKIN, LANTERN as LN  # noqa: E402

# 每隻妖怪的臉：skin = 貼片底色（= 頭的頂點色，不然貼片邊緣看得出來）、虹彩的漸層、眼皮線、腮紅、嘴（None = 嘴是模型，例如河童的扁嘴）、兇一點的眉眼（赤鬼）
STYLES = {
    'chochin': {'skin': SKIN, 'iris': [(0.0, '#1c1028'), (0.42, '#3a1a34'), (0.68, '#8a3f2a'), (0.9, '#e09238'), (1.0, '#f2b450')], 'iglow': '#ffc866', 'lid': '#24121f', 'blush': '#ff8c8c', 'blushline': '#f0606e', 'mouth': 'open', 'brow': False},
    'kappa': {'skin': '#66a67c', 'iris': [(0.0, '#0a1c22'), (0.42, '#123a3c'), (0.7, '#1f7a6a'), (0.9, '#4fd0b0'), (1.0, '#8af0d0')], 'iglow': '#9fffe0', 'lid': '#0c2620', 'blush': '#ff9a8a', 'blushline': '#e86a6a', 'mouth': None, 'brow': False, 'eye': 'bean'},
    'oni': {'skin': '#d9503f', 'iris': [(0.0, '#1a0a08'), (0.42, '#3a1408'), (0.68, '#a8501a'), (0.9, '#f2b030'), (1.0, '#ffe070')], 'iglow': '#ffe080', 'lid': '#2a0c08', 'blush': '#ff8a72', 'blushline': '#b8302a', 'mouth': 'fangs', 'brow': True, 'eye': 'fierce'},
}

SS = 4  # 超取樣倍數


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def canvas(w, h, color):
    return Image.new('RGBA', (w * SS, h * SS), hexrgb(color) + (255,))


def down(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


def ellipse(d, cx, cy, rx, ry, **kw):
    d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], **kw)


def vgrad(w, h, stops):
    """直向漸層（stops：[(t, '#hex')…]，t = 0 在上）→ RGBA 圖"""
    t = np.linspace(0, 1, h)[:, None]
    out = np.zeros((h, w, 3))
    for k in range(3):
        xs = [s[0] for s in stops]
        ys = [hexrgb(s[1])[k] for s in stops]
        out[..., k] = np.interp(t, xs, ys)
    a = np.full((h, w, 1), 255.0)
    return Image.fromarray(np.concatenate([out, a], 2).astype(np.uint8), 'RGBA')


def mask_ellipse(w, h, cx, cy, rx, ry, blur=0):
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
    return m.filter(ImageFilter.GaussianBlur(blur)) if blur else m


# ── 眼睛 ──
def paint_eye(outer_left, st):
    w, h = 256, 320
    W, H = w * SS, h * SS
    im = canvas(w, h, st['skin'])
    cx, cy, rx, ry = 0.5 * w, 0.55 * h, 0.41 * w, 0.42 * h
    # 虹彩：上深（深紫）→ 中段酒紅 → 下面暖琥珀；下半部再亮一圈
    iris = vgrad(W, H, st['iris'])
    im.paste(iris, (0, 0), mask_ellipse(W, H, cx * SS, cy * SS, rx * SS, ry * SS))
    glowm = mask_ellipse(W, H, cx * SS, (cy + 0.2 * ry) * SS, rx * 0.72 * SS, ry * 0.5 * SS, blur=10 * SS)
    im.paste(Image.new('RGBA', (W, H), hexrgb(st['iglow']) + (255,)), (0, 0), glowm.point(lambda v: int(v * 0.55)))
    d = ImageDraw.Draw(im)
    # 瞳孔（直向的橢圓）＋外圈深色描線
    ellipse(d, cx, cy + 0.02 * h, rx * 0.42, ry * 0.5, fill=hexrgb('#120818'))
    ellipse(d, cx, cy, rx, ry, outline=hexrgb(st['lid']), width=5 * SS)
    # 上眼皮：粗的弧線蓋在眼睛上緣，外眼角往外上翹出一撮睫毛
    lid = hexrgb(st['lid'])
    d.arc([(cx - rx * 1.06) * SS, (cy - ry * 1.04) * SS, (cx + rx * 1.06) * SS, (cy + ry * 1.04) * SS], 200, 340, fill=lid, width=15 * SS)
    o = -1 if outer_left else 1  # 外眼角在哪一邊
    ox, oy = cx + o * rx * 0.95, cy - ry * 0.42
    d.polygon([((ox - o * 12) * SS, (oy - 16) * SS), ((ox + o * 16) * SS, (oy - 30) * SS), ((ox + o * 4) * SS, (oy + 6) * SS)], fill=lid)
    d.polygon([((ox - o * 4) * SS, (oy + 2) * SS), ((ox + o * 15) * SS, (oy + 4) * SS), ((ox + o * 1) * SS, (oy + 18) * SS)], fill=lid)
    if st['brow']:
        # 赤鬼：粗眉，內側低、外側高（眉頭壓下來比較兇，但眼睛仍然大而圓）
        ix, iy = cx - o * rx * 0.8, cy - ry * 0.98
        ox2, oy2 = cx + o * rx * 0.75, cy - ry * 1.2
        d.line([ix * SS, iy * SS, ox2 * SS, oy2 * SS], fill=lid, width=17 * SS)
        ellipse(d, ix, iy, 8.5, 8.5, fill=lid)
        ellipse(d, ox2, oy2, 8.5, 8.5, fill=lid)
    # 下睫毛：外側一小段細線
    d.arc([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], 20 if not outer_left else 120, 60 if not outer_left else 160, fill=hexrgb('#5a2a30'), width=4 * SS)
    # 高光：左上一個大的、右下一個小的、下面一點亮光（兩眼同一邊：光從同一個方向來）
    ellipse(d, cx - rx * 0.32, cy - ry * 0.36, rx * 0.3, ry * 0.25, fill=(255, 255, 255, 255))
    ellipse(d, cx + rx * 0.34, cy + ry * 0.2, rx * 0.12, ry * 0.1, fill=(255, 255, 255, 255))
    ellipse(d, cx - rx * 0.18, cy + ry * 0.58, rx * 0.07, ry * 0.05, fill=(255, 246, 220, 255))
    return down(im, w, h)


def paint_eye_fierce(outer_left, st):
    """赤鬼（D108，docs/39 第 8 節）：往上吊的兇萌眼——細長的杏仁形、內外眼角尖、外眼角往上吊；金色虹彩、瞳孔、兩顆高光；
    粗眉從眼頭壓低、往外上揚。貼片貼到臉上會直向拉長約 1.3 倍（貼片 0.145×0.235、格子 256×320），所以這裡畫得扁一點"""
    w, h = 256, 320
    W, H = w * SS, h * SS
    im = canvas(w, h, st['skin'])
    o = -1 if outer_left else 1
    cx, cy = 0.5 * w, 0.6 * h
    ix, iy = cx - o * 0.44 * w, cy + 0.03 * h      # 內眼角（低）
    ox, oy = cx + o * 0.46 * w, cy - 0.13 * h      # 外眼角（高：往上吊）
    up, lo = 0.2 * h, 0.12 * h                       # 上緣、下緣鼓起多少

    def curve(bulge, n=40):
        pts = []
        for k in range(n + 1):
            t = k / n
            x = ix + (ox - ix) * t
            y = iy + (oy - iy) * t - bulge * math.sin(math.pi * t) ** 0.8
            pts.append((x * SS, y * SS))
        return pts
    top, bot = curve(up), curve(-lo)
    shape = top + bot[::-1]
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon(shape, fill=255)
    # 眼白（偏暖）→ 金色虹彩（大圓，被眼形切掉上下）→ 瞳孔
    im.paste(Image.new('RGBA', (W, H), (255, 246, 232, 255)), (0, 0), m)
    icx, icy, ir = cx + o * 0.04 * w, cy - 0.04 * h, 0.27 * w
    from PIL import ImageChops
    t0, t1 = (icy - ir * 0.85) / h, (icy + ir * 0.85) / h  # 漸層只跨虹彩本身（跨整格時看到的只有中段的褐色，不是金色）
    st_ = [(0.0, '#6a300c'), (0.3, '#b0661a'), (0.65, '#f2b030'), (1.0, '#ffe680')]  # 金色虹彩（上緣略深）
    iris = vgrad(W, H, [(0.0, st_[0][1])] + [(t0 + (t1 - t0) * t, c) for t, c in st_] + [(1.0, st_[-1][1])])
    im.paste(iris, (0, 0), ImageChops.multiply(m, mask_ellipse(W, H, icx * SS, icy * SS, ir * SS, ir * 0.85 * SS)))
    pm = mask_ellipse(W, H, icx * SS, (icy + 0.01 * h) * SS, ir * 0.42 * SS, ir * 0.5 * SS)
    im.paste(Image.new('RGBA', (W, H), hexrgb('#140604') + (255,)), (0, 0), ImageChops.multiply(m, pm))
    d = ImageDraw.Draw(im)
    lid = hexrgb(st['lid'])
    d.line(top, fill=lid, width=14 * SS, joint='curve')     # 上眼線：粗
    d.line(bot, fill=lid, width=5 * SS, joint='curve')      # 下眼線：細
    # 外眼角拉出一撮尖尖的眼線（更吊）
    d.polygon([((ox - o * 18) * SS, (oy + 4) * SS), ((ox + o * 16) * SS, (oy - 14) * SS), ((ox - o * 4) * SS, (oy - 10) * SS)], fill=lid)
    hm = Image.new('L', (W, H), 0)
    hd = ImageDraw.Draw(hm)
    hd.ellipse([(icx - ir * 0.62) * SS, (icy - ir * 0.62) * SS, (icx - ir * 0.12) * SS, (icy - ir * 0.16) * SS], fill=255)
    hd.ellipse([(icx + ir * 0.25) * SS, (icy + ir * 0.12) * SS, (icx + ir * 0.47) * SS, (icy + ir * 0.32) * SS], fill=255)
    im.paste(Image.new('RGBA', (W, H), (255, 255, 255, 255)), (0, 0), ImageChops.multiply(m, hm))
    # 粗眉：眼頭上方壓低、往外上揚（兇），兩端圓頭
    bx0, by0 = cx - o * 0.42 * w, cy - 0.17 * h
    bx1, by1 = cx + o * 0.45 * w, cy - 0.36 * h
    bw = 0.085 * h
    d.line([bx0 * SS, by0 * SS, bx1 * SS, by1 * SS], fill=lid, width=int(bw * SS))
    for x, y in ((bx0, by0), (bx1, by1)):
        ellipse(d, x, y, bw / 2, bw / 2, fill=lid)
    return down(im, w, h)


def paint_mouth(st):
    w, h = 192, 128
    im = canvas(w, h, st['skin'])
    d = ImageDraw.Draw(im)
    cx, top, mw, mh = w / 2, h * 0.3, w * 0.34, h * 0.5
    # 張開的笑嘴：上緣平、下緣圓（半個橢圓），裡面暗紅、下面粉紅舌頭
    d.chord([(cx - mw) * SS, (top - mh) * SS, (cx + mw) * SS, (top + mh) * SS], 0, 180, fill=hexrgb('#6e1c2c'))
    tm = Image.new('L', im.size, 0)
    ImageDraw.Draw(tm).ellipse([(cx - mw * 0.6) * SS, (top + mh * 0.35) * SS, (cx + mw * 0.6) * SS, (top + mh * 1.25) * SS], fill=255)
    cm = Image.new('L', im.size, 0)
    ImageDraw.Draw(cm).chord([(cx - mw) * SS, (top - mh) * SS, (cx + mw) * SS, (top + mh) * SS], 0, 180, fill=255)
    from PIL import ImageChops
    im.paste(Image.new('RGBA', im.size, hexrgb('#ff7f8e') + (255,)), (0, 0), ImageChops.multiply(tm, cm))
    d.chord([(cx - mw) * SS, (top - mh) * SS, (cx + mw) * SS, (top + mh) * SS], 0, 180, outline=hexrgb('#4a1420'), width=3 * SS)
    d.line([(cx - mw) * SS, top * SS, (cx + mw) * SS, top * SS], fill=hexrgb('#4a1420'), width=4 * SS)
    if st['mouth'] == 'fangs':
        # 赤鬼：上緣兩顆白色小獠牙（朝下的圓頭三角）
        for sx in (-1, 1):
            fx = cx + sx * mw * 0.55
            d.polygon([((fx - 9) * SS, (top + 1) * SS), ((fx + 9) * SS, (top + 1) * SS), (fx * SS, (top + 22) * SS)], fill=(255, 250, 240, 255))
    return down(im, w, h)


def paint_blush(st):
    w, h = 192, 128
    W, H = w * SS, h * SS
    im = canvas(w, h, st['skin'])
    m = mask_ellipse(W, H, W / 2, H / 2, W * 0.36, H * 0.3, blur=12 * SS).point(lambda v: int(v * 0.9))
    im.paste(Image.new('RGBA', (W, H), hexrgb(st['blush']) + (255,)), (0, 0), m)
    d = ImageDraw.Draw(im)
    for k in (-1, 0, 1):
        x = w / 2 + k * w * 0.13
        d.line([(x + 7) * SS, (h * 0.38) * SS, (x - 7) * SS, (h * 0.62) * SS], fill=hexrgb(st['blushline']), width=4 * SS)
    return down(im, w, h)


# ── 細節貼圖（乘在頂點色上；平均約 0.8～0.9） ──
rng = np.random.default_rng(7)


def noise(w, h, scale, octaves=3):
    """可以左右無縫接起來的雜訊（用整數週期的正弦疊加，不用隨機貼片）"""
    y, x = np.mgrid[0:h, 0:w]
    out = np.zeros((h, w))
    for o in range(octaves):
        f = scale * (2 ** o)
        for _ in range(4):
            kx = rng.integers(1, max(2, int(f))) * 2 * math.pi / w
            ky = rng.uniform(0.5, 1.5) * f * 2 * math.pi / h
            ph = rng.uniform(0, 2 * math.pi)
            out += np.sin(x * kx + y * ky + ph) / (2 ** o)
    out -= out.min()
    return out / max(out.max(), 1e-6)


def to_img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).convert('RGBA')


def paint_robe():
    w, h = 512, 512
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    base = 0.95 - 0.05 * noise(w, h, 3)
    # 織紋：很細的經緯線
    weave = 0.97 + 0.03 * np.sign(np.sin(x * math.pi / 2)) * np.sign(np.sin(y * math.pi / 2))
    # 直向的皺褶：繞一圈 7 道，柔和的明暗
    folds = 0.9 + 0.1 * (0.5 + 0.5 * np.cos(x / w * 7 * 2 * math.pi + 0.8 * np.sin(y / h * 3)))
    # 青海波暗紋（一圈 10 個）：同心圓弧，線條只比底色暗一點
    cw = w / 10
    ch = cw / 2
    sea = np.ones((h, w))
    for row in range(int(h / ch) + 2):
        for col in range(11):
            cx = col * cw + (cw / 2 if row % 2 else 0)
            cy = row * ch
            r = np.hypot(((x - cx + w / 2) % w) - w / 2, y - cy)
            above = y <= cy
            ring = (np.abs((r % (cw / 8)) - cw / 16) < 1.2) & (r < cw / 2) & above
            sea = np.where(ring, np.minimum(sea, 0.84), sea)
    a = base * weave * folds * sea
    # 下襬的第二條細滾邊（以前是立體的 hem2 圓環，280 三角形；docs/37 7.9 改畫在這裡）：v ≈ 0.86 一道暗線
    a = a * (1 - 0.35 * np.exp(-((y / h - 0.86) / 0.008) ** 2))
    return to_img(a / a.mean() * 0.86)


def paint_straw():
    """斗笠的編織（第二版，docs/37 7.9：凹凸感＋兩圈編線）：
    一條一條斜編的草（每條中間亮、兩邊暗：像有厚度的凸起，光從上面來 → 上緣多一道亮線、下緣一道暗溝）、
    兩個方向交錯成格；v = 0.39、0.79 兩圈深色的編線＋下面一道亮邊（以前是兩個立體的圓環，448 三角形，改畫在這裡）。"""
    w, h = 256, 256
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    P = 16
    u1 = ((x + y) % P) / P
    u2 = ((x - y) % P) / P
    check = np.sign(np.sin(x * 2 * math.pi / 32)) * np.sign(np.sin(y * 2 * math.pi / 32))
    u = np.where(check > 0, u1, u2)
    ridge = np.sin(u * math.pi)                      # 一條草的斷面：中間高
    edge_hi = np.exp(-((u - 0.18) / 0.07) ** 2)      # 上緣的亮線
    groove = np.exp(-(np.minimum(u, 1 - u) / 0.06) ** 2)  # 草與草之間的暗溝
    a = 0.78 + 0.14 * ridge + 0.08 * edge_hi - 0.16 * groove - 0.04 * noise(w, h, 4)
    # 格子交界（換方向的地方）再暗一點：編織的高低差
    cell = np.minimum(np.abs(((x % 32) / 32) - 0.5), np.abs(((y % 32) / 32) - 0.5))
    a -= 0.06 * np.exp(-((0.5 - cell) / 0.04) ** 2)
    for v0 in (0.39, 0.79):
        d = y / h - v0
        a = a * (1 - 0.38 * np.exp(-(d / 0.012) ** 2)) + 0.1 * np.exp(-((d - 0.03) / 0.012) ** 2)
    return to_img(np.clip(a, 0, 1))


def paint_wood():
    w, h = 256, 256
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    g = np.sin((y + 6 * np.sin(x / w * 2 * math.pi * 2)) * 2 * math.pi / 22)
    a = 0.85 + 0.08 * g - 0.06 * noise(w, h, 6)
    return to_img(a)


def paint_hair():
    w, h = 256, 512
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    # 髮束（第二版）：第一版一圈 18 條等寬的稜，近看像南瓜。改成：每一束的寬度與位置用隨機的累積分布決定（寬窄不一），
    # 只在髮束之間畫一條細的暗線（不是整片的明暗起伏），髮尾往下慢慢偏一點（自然的流向）
    edges = np.cumsum(rng.uniform(0.6, 1.4, 22))
    edges = edges / edges[-1]
    u = (x / w + 0.03 * np.sin(y / h * 3 + 1.3) * (y / h)) % 1
    d = np.min(np.abs(u[..., None] - edges[None, None, :]), axis=2)
    d = np.minimum(d, 1 - d)
    gap = np.exp(-(d * w / 1.6) ** 2)
    strand = 0.9 - 0.12 * gap - 0.04 * noise(w, h, 3)
    # 天使環：頭頂下方一圈亮帶（v = 0.28～0.36），被髮束切成一段一段
    band = np.exp(-((y / h - 0.32) / 0.035) ** 2) * (1 - gap)
    a = strand + 0.2 * band
    return to_img(np.clip(a, 0, 1))


def paint_shell():
    """龜殼（河童；乘在殼的頂點色上）：一格一格的六角甲片——每片自己的明暗（鑲嵌感）、邊緣暗溝＋溝旁一圈亮邊（立體）、
    中間是一圈圈的生長紋，最中心再疊一個小小的青海波（水紋，和風）。階段 C 第二批加：每片明暗不同、亮邊、青海波。"""
    w, h = 512, 512
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    cw = w / 6
    best = np.full((h, w), 1e9)
    second = np.full((h, w), 1e9)
    tone = np.zeros((h, w))
    ids = np.zeros((h, w), dtype=np.int64)
    k = 0
    for row in range(-1, int(h / (cw * 0.87)) + 2):
        for col in range(6):  # 左右是接起來的（% w），只要一圈 6 個；多放會和繞回來的重疊、交界變成整片暗
            cx = col * cw + (cw / 2 if row % 2 else 0)
            cy = row * cw * 0.87
            dd = np.hypot(((x - cx + w / 2) % w) - w / 2, y - cy)
            t = 0.5 + 0.5 * math.sin(col * 2.399 + row * 1.7)  # 每片固定的明暗（不用亂數：每次畫都一樣）
            closer = dd < best
            second = np.where(closer, best, np.minimum(second, dd))
            tone = np.where(closer, t, tone)
            best = np.where(closer, dd, best)
    edge = second - best  # 離兩格交界的距離
    groove = 1 - 0.5 * np.exp(-(edge / 3.0) ** 2)
    lip = 1 + 0.07 * np.exp(-(((edge - 7.0) / 3.5) ** 2))  # 溝旁一圈亮邊
    rings = 0.94 + 0.06 * np.cos(best / 6.0 * 2 * math.pi)
    # 青海波：每片中心附近的同心半圓（只畫在中心 22 像素內，看起來像一小朵水紋）
    sea = 1 - 0.1 * (np.cos(best / 4.0 * 2 * math.pi) > 0.6) * (best < 22)
    tile = 0.9 + 0.1 * tone
    return to_img(np.clip(0.95 * groove * lip * rings * sea * tile - 0.04 * noise(w, h, 4), 0, 1))


def paint_tiger():
    """虎皮（赤鬼的腰布；乘在黃色頂點色上）：波浪狀、粗細不一的深色條紋（第一版是幾顆深色球，近看像斑點）"""
    w, h = 512, 512
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    a = np.ones((h, w))
    n = 9
    for k in range(n):
        cx = (k + rng.uniform(-0.2, 0.2)) * w / n
        wid = rng.uniform(7, 13)
        ln = rng.uniform(0.55, 0.9)
        wave = cx + 10 * np.sin(y / h * 2 * math.pi * 1.5 + k) + 6 * np.sin(y / h * 9 + k * 2)
        taper = np.clip(1 - np.abs(y / h - 0.5) / (ln / 2), 0, 1) ** 0.5
        dx = np.abs(((x - wave + w / 2) % w) - w / 2)
        a = np.minimum(a, np.where(dx < wid * taper, 0.22, 1.0))
    fur = 0.94 + 0.06 * noise(w, h, 8)
    return to_img(np.clip(a * fur, 0, 1))


def paint_curls():
    """捲髮（赤鬼）：一圈一圈的小捲（暗色弧線），代替直的髮束"""
    w, h = 256, 512
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    a = np.full((h, w), 0.92)
    cs = 32
    for row in range(int(h / cs) + 1):
        for col in range(int(w / cs) + 1):
            cx = col * cs + (cs / 2 if row % 2 else 0) + rng.uniform(-4, 4)
            cy = row * cs + rng.uniform(-4, 4)
            r = np.hypot(((x - cx + w / 2) % w) - w / 2, y - cy)
            ang = np.arctan2(y - cy, x - cx)
            arc = (np.abs(r - cs * 0.36) < 1.6) & (ang > -0.3) & (ang < 2.6)
            a = np.where(arc, 0.62, a)
            # 渦（階段 C）：外弧裡面再一小段反向的內弧＋中心一點，像渦卷的捲毛；外弧外側一道亮邊（立體）
            arc2 = (np.abs(r - cs * 0.18) < 1.3) & (ang > 2.4) | (np.abs(r - cs * 0.18) < 1.3) & (ang < -0.5)
            a = np.where(arc2, 0.7, a)
            a = np.where(r < 2.2, 0.66, a)
            a = np.where((np.abs(r - cs * 0.36 - 3.2) < 1.2) & (ang > -0.3) & (ang < 2.6), 1.0, a)
    return to_img(np.clip(a - 0.04 * noise(w, h, 3), 0, 1))


def tomoe(d, cx, cy, rx, ry, col):
    """三巴紋：三個逗點形（頭是圓、尾巴沿著圓繞出去）；rx／ry 分開是因為球面展開後橫向會被壓扁"""
    for i in range(3):
        a0 = i * 2 * math.pi / 3
        hx, hy = cx + math.cos(a0) * rx * 0.42, cy + math.sin(a0) * ry * 0.42
        ellipse(d, hx, hy, rx * 0.3, ry * 0.3, fill=col)
        pts = []
        for k in range(13):
            t = k / 12
            a = a0 + t * 2.1
            rr = 0.42 + 0.48 * t
            wdt = 0.28 * (1 - t)
            pts.append((cx + math.cos(a) * rx * (rr + wdt), cy + math.sin(a) * ry * (rr + wdt)))
        for k in range(12, -1, -1):
            t = k / 12
            a = a0 + t * 2.1
            rr = 0.42 + 0.48 * t
            wdt = 0.28 * (1 - t)
            pts.append((cx + math.cos(a) * rx * (rr - wdt * 0.2), cy + math.sin(a) * ry * (rr - wdt * 0.2)))
        d.polygon([(px * SS, py * SS) for px, py in pts], fill=col)


def paint_paper():
    """燈籠紙（真實顏色）：u 繞一圈（u = 0.75 是正面）、v 從上到下。中間最亮、上下偏橘；竹骨的影子；正面與背面各一個紅色的三巴紋"""
    w, h = 256, 512
    im = vgrad(w, h, [(0.0, '#d8601e'), (0.2, '#f59a3a'), (0.5, '#ffd98a'), (0.8, '#f59a3a'), (1.0, '#d8601e')])
    d = ImageDraw.Draw(im)
    for k in range(1, 9):
        yy = h * k / 9
        d.line([0, yy, w, yy], fill=hexrgb('#b8481e') + (255,), width=4)
    im = im.resize((w * SS, h * SS), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    for cu in (0.25, 0.75):
        # 第二版：外圈粗一點、三巴紋是真的逗點形（第一版是三顆圓加線，看起來像蟲）；橫向半徑 / 直向半徑 ≈ 0.62（球面展開後正面看是圓的）
        cx, cy, rx = cu * w, 0.5 * h, 0.13 * w
        ry = rx / 0.62 * (w / h) * 2
        col = hexrgb('#a01a16')
        ellipse(d, cx, cy, rx * 1.18, ry * 1.18, outline=col, width=8 * SS)
        tomoe(d, cx, cy, rx * 0.95, ry * 0.95, col)
    return down(im, w, h)


# ── 提燈小僧第二版（docs/39 第 2 節）：紅紙燈籠的頭、畫在紙上的臉、手上的笑臉小燈籠、麻繩、補丁、家紋 ──
# 紙的顏色只看高度（zn：除以頭的大小，0 = 燈籠中心）：燈籠頭那一格與臉上的貼片用同一個函式畫，貼片的邊緣看不出來
PAPER = {False: [(-0.22, '#a8222a'), (-0.12, '#cf3434'), (0.0, '#e2473c'), (0.12, '#cf3434'), (0.22, '#a01f28')],
         True: [(-0.22, '#c8321e'), (-0.12, '#f05a2c'), (0.0, '#ff9a4a'), (0.12, '#f05a2c'), (0.22, '#c02e1c')]}  # 發光的紅燈籠：仍然是紅橘色（第一版太淡，發光後變粉橘）
RIB_DARK = {False: '#6e1418', True: '#a8401c'}
RIB_HI = {False: '#ee7a62', True: '#fff0b0'}


def paper_rows(h, zn_top, zn_bot, lit):
    """h 列的紙（RGB float，0～255）：第 0 列 = zn_top；竹骨＝一條暗線＋下面一條亮線（光從上面來，竹骨是凸的）"""
    zn = np.linspace(zn_top, zn_bot, h)
    st = PAPER[lit]
    col = np.stack([np.interp(zn, [a for a, _ in st], [hexrgb(c)[k] for _, c in st]) for k in range(3)], 1)
    dz = abs(zn_bot - zn_top) / h  # 一列多高
    ribs = np.arange(-LN['ZT'], LN['ZT'] + 1e-6, LN['RIB'])
    d = np.min(np.abs(zn[:, None] - ribs[None, :]), 1)
    below = zn[:, None] - ribs[None, :]
    dark = np.exp(-(d / max(0.0016, dz * 0.9)) ** 2)
    hi = np.exp(-((np.min(np.where(below < 0, -below, 9), 1) - 0.0045) / max(0.0018, dz)) ** 2)
    for k in range(3):
        col[:, k] = col[:, k] * (1 - 0.75 * dark) + hexrgb(RIB_DARK[lit])[k] * 0.75 * dark
        col[:, k] = col[:, k] * (1 - 0.35 * hi) + hexrgb(RIB_HI[lit])[k] * 0.35 * hi
    return col


def paper_bg(w, h, zn_top, zn_bot, lit, ss=SS):
    rows = paper_rows(h * ss, zn_top, zn_bot, lit)
    a = np.repeat(rows[:, None, :], w * ss, 1)
    # 紙的纖維：很淡的直向紋（和燈籠頭同一個週期，不會在貼片邊緣斷掉太明顯）
    return Image.fromarray(np.concatenate([np.clip(a, 0, 255), np.full((h * ss, w * ss, 1), 255.0)], 2).astype(np.uint8), 'RGBA')


def paint_head_paper(lit):
    w, h = R['headPaper'][2:]
    zt = LN['ZT']
    return down(paper_bg(w, h, zt, -zt, lit), w, h)


def decal_span(key):
    zc, hh = LN[key][0], LN[key][1]
    return zc + hh / 2, zc - hh / 2


def paint_eye_v2(w, h, lit, outer_left):
    """第二版（主 session 審核，照設定圖）：深褐近黑的大圓眼（佔滿貼片寬的 84%）＋大白高光（約眼睛的 1/3）＋小高光＋粗短黑眉（離眼睛近）；底色＝燈籠紙"""
    zt, zb = decal_span('eye')
    im = paper_bg(w, h, zt, zb, lit)
    return big_eye(im, w, h, LN['eye'][1] / LN['eye'][2], outer_left, brow=True)


def big_eye(im, w, h, decal_hw, outer_left, brow=True, cy_t=0.615):
    """設定圖的大眼（三隻共用的畫法）：im 是已經畫好底色的超取樣畫布；decal_hw = 貼片的 高／寬（換算成貼到臉上之後是正圓）"""
    d = ImageDraw.Draw(im)
    rx = 0.42 * w
    ry = rx * (h / w) / decal_hw
    cx, cy = 0.5 * w, cy_t * h
    iris = vgrad(w * SS, h * SS, [(0.0, '#0c0608'), (0.6, '#1c0e10'), (0.9, '#3a2018'), (1.0, '#4a2a1e')])
    im.paste(iris, (0, 0), mask_ellipse(w * SS, h * SS, cx * SS, cy * SS, rx * SS, ry * SS))
    ellipse(d, cx, cy, rx, ry, outline=hexrgb('#08040a'), width=max(1, int(0.012 * w)) * SS)
    ellipse(d, cx - rx * 0.32, cy - ry * 0.34, rx * 0.34, ry * 0.34, fill=(255, 255, 255, 255))
    ellipse(d, cx + rx * 0.36, cy + ry * 0.34, rx * 0.13, ry * 0.13, fill=(255, 255, 255, 255))
    if not brow:
        return down(im, w, h)
    # 粗短眉：眼睛上緣上方一點點（眉頭略高＝開心、不兇）
    o = -1 if outer_left else 1
    top = cy - ry
    bx0, by0 = cx - o * rx * 0.45, top - 0.07 * h
    bx1, by1 = cx + o * rx * 0.5, top - 0.045 * h
    lw = 0.075 * h
    d.line([bx0 * SS, by0 * SS, bx1 * SS, by1 * SS], fill=hexrgb('#140a10'), width=int(lw * SS))
    for x, y in ((bx0, by0), (bx1, by1)):
        ellipse(d, x, y, lw / 2, lw / 2, fill=hexrgb('#140a10'))
    return down(im, w, h)


def paint_mouth_v2(w, h, lit):
    """第二版：張得很大的嘴（佔滿貼片）＋明顯的上排門牙＋舌根（立體的舌頭從這裡出去）。貼片 2:1、格子 3:2：畫在格子裡的形狀會被橫向拉 1.33 倍"""
    zt, zb = decal_span('mouth')
    im = paper_bg(w, h, zt, zb, lit)
    d = ImageDraw.Draw(im)
    cx, cy, mw, mh = w / 2, h * 0.5, w * 0.44, h * 0.44
    d.ellipse([(cx - mw) * SS, (cy - mh) * SS, (cx + mw) * SS, (cy + mh) * SS], fill=hexrgb('#3a0c14'), outline=hexrgb('#14040a'), width=4 * SS)
    d.ellipse([(cx - mw * 0.82) * SS, (cy - mh * 0.5) * SS, (cx + mw * 0.82) * SS, (cy + mh * 0.88) * SS], fill=hexrgb('#5e1622'))
    d.ellipse([(cx - mw * 0.6) * SS, (cy + mh * 0.0) * SS, (cx + mw * 0.6) * SS, (cy + mh * 1.0) * SS], fill=hexrgb('#e6455a'))
    # 門牙：上緣中間一顆，大而明顯
    d.rounded_rectangle([(cx - mw * 0.17) * SS, (cy - mh * 0.98) * SS, (cx + mw * 0.17) * SS, (cy - mh * 0.3) * SS], radius=5 * SS, fill=(255, 250, 240, 255), outline=hexrgb('#c8b8a8'), width=2 * SS)
    return down(im, w, h)


def paint_blush_v2_flat(st):
    """明顯的圓腮紅（第二版的畫法），底色＝皮膚"""
    w, h = R['blush'][2:]
    im = canvas(w, h, st['skin'])
    W, H = w * SS, h * SS
    m = mask_ellipse(W, H, W / 2, H / 2, W * 0.45, H * 0.44, blur=3 * SS).point(lambda v: int(v * 0.85))
    im.paste(Image.new('RGBA', (W, H), hexrgb(st['blush']) + (255,)), (0, 0), m)
    return down(im, w, h)


def paint_blush_v2(w, h, lit):
    zt, zb = decal_span('blush')
    im = paper_bg(w, h, zt, zb, lit)
    W, H = w * SS, h * SS
    # 第二版：明顯的圓（邊緣只柔一點點）
    m = mask_ellipse(W, H, W / 2, H / 2, W * 0.45, H * 0.44, blur=3 * SS).point(lambda v: int(v * 0.92))
    im.paste(Image.new('RGBA', (W, H), hexrgb('#ff8f9c' if not lit else '#ffe8b0') + (255,)), (0, 0), m)
    return down(im, w, h)


def paint_belly(skin, belly):
    """河童第二版的肚子（貼片，真實顏色）：白綠色的橢圓、邊緣柔一點，外面是皮膚色（= 身體的頂點色，貼片邊緣看不出來）"""
    w, h = R['patch'][2:]
    im = canvas(w, h, skin)
    W, H = w * SS, h * SS
    m = mask_ellipse(W, H, W / 2, H * 0.52, W * 0.43, H * 0.44, blur=4 * SS)
    im.paste(Image.new('RGBA', (W, H), hexrgb(belly) + (255,)), (0, 0), m)
    d = ImageDraw.Draw(im)
    for k in (-1, 0, 1):  # 三道淺淺的橫紋（肚子的分節）
        y = H * (0.52 + k * 0.16)
        d.arc([W * 0.22, y - H * 0.06, W * 0.78, y + H * 0.06], 20, 160, fill=hexrgb('#c4d8a0'), width=3 * SS)
    return down(im, w, h)


def paint_minilantern():
    """手上的小燈籠（會發光；u = 0.75 是正面）：黃色的紙、竹骨、正面一張笑臉（^ ^ 眼＋張開的笑嘴）"""
    w, h = R['paper'][2:]
    im = vgrad(w, h, [(0.0, '#e88418'), (0.25, '#ffbc48'), (0.5, '#ffe08a'), (0.75, '#ffbc48'), (1.0, '#e88418')])  # 第二版：暖一點
    d = ImageDraw.Draw(im)
    for k in range(1, 8):
        yy = h * k / 8
        d.line([0, yy, w, yy], fill=hexrgb('#c87818') + (255,), width=3)
    im = im.resize((w * SS, h * SS), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    cx, cy = 0.75 * w, 0.5 * h
    ink = hexrgb('#3a1608')
    ex = 0.085 * w
    for sx in (-1, 1):
        x = cx + sx * 0.11 * w
        d.arc([(x - ex) * SS, (cy - 0.18 * h) * SS, (x + ex) * SS, (cy - 0.04 * h) * SS], 200, 340, fill=ink, width=14 * SS)
    d.chord([(cx - 0.12 * w) * SS, (cy - 0.02 * h) * SS, (cx + 0.12 * w) * SS, (cy + 0.2 * h) * SS], 0, 180, fill=hexrgb('#a0281a'), outline=ink, width=8 * SS)
    for sx in (-1, 1):
        ellipse(d, cx + sx * 0.19 * w, cy + 0.0 * h, 0.04 * w, 0.025 * h, fill=hexrgb('#ff9a60'))
    return down(im, w, h)


def paint_rope():
    """麻繩：斜向的股（一股中間亮、兩邊暗），乘在頂點色上"""
    w, h = R['rope'][2:]
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    u = ((x * 32 / w + y * 3 / h) % 1)
    a = 0.72 + 0.28 * np.sin(u * math.pi) - 0.05 * noise(w, h, 6)
    return to_img(np.clip(a, 0, 1))


def paint_patch():
    """補丁（真實顏色）：比和服淺一點的藍、邊緣一圈白色的粗縫線、角落有一點磨白"""
    w, h = R['patch'][2:]
    im = canvas(w, h, '#5a6680')  # 第二版：比深藏青淺一階的灰藍
    d = ImageDraw.Draw(im)
    m = 0.1
    d.rectangle([w * m * SS, h * m * SS, w * (1 - m) * SS, h * (1 - m) * SS], outline=hexrgb('#3c465e'), width=6 * SS)
    for k in range(12):
        t = (k + 0.5) / 12
        for (x0, y0, x1, y1) in (((m + (1 - 2 * m) * t) * w, m * h, None, None), ((m + (1 - 2 * m) * t) * w, (1 - m) * h, None, None),
                                 (m * w, (m + (1 - 2 * m) * t) * h, None, None), ((1 - m) * w, (m + (1 - 2 * m) * t) * h, None, None)):
            vert = x0 in (m * w, (1 - m) * w)
            dx, dy = (0, 6) if vert else (6, 0)
            d.line([(x0 - dx) * SS, (y0 - dy) * SS, (x0 + dx) * SS, (y0 + dy) * SS], fill=hexrgb('#eef0f6'), width=7 * SS)
    a = np.asarray(down(im, w, h)).astype(np.float64)
    a[..., :3] *= (0.92 + 0.08 * noise(w, h, 5))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')


def paint_crest():
    """家紋牌（化身）：金色的圓牌＋深紅的三巴紋（整格貼在一片圓牌上）"""
    w, h = R['crest'][2:]
    im = canvas(w, h, '#f2c14e')
    d = ImageDraw.Draw(im)
    ellipse(d, w / 2, h / 2, w * 0.47, h * 0.47, outline=hexrgb('#b8841c'), width=10 * SS)
    ellipse(d, w / 2, h / 2, w * 0.38, h * 0.38, outline=hexrgb('#8a1a16'), width=8 * SS)
    tomoe(d, w / 2, h / 2, w * 0.33, h * 0.33, hexrgb('#8a1a16'))
    return down(im, w, h)


def paint_chochin_v2(atlas):
    """第二版的格子（docs/39 第 2 節）；回傳發光貼圖要亮的格子：[(格子, 亮度)]"""
    cells = [('eyeL', paint_eye_v2(*R['eyeL'][2:], False, True)), ('eyeR', paint_eye_v2(*R['eyeR'][2:], False, False)),
             ('mouth', paint_mouth_v2(*R['mouth'][2:], False)), ('blush', paint_blush_v2(*R['blush'][2:], False)),
             ('eyeLLit', paint_eye_v2(*R['eyeLLit'][2:], True, True)), ('eyeRLit', paint_eye_v2(*R['eyeRLit'][2:], True, False)),
             ('mouthLit', paint_mouth_v2(*R['mouthLit'][2:], True)), ('blushLit', paint_blush_v2(*R['blushLit'][2:], True)),
             ('headPaper', paint_head_paper(False)), ('headPaperLit', paint_head_paper(True)),
             ('paper', paint_minilantern()), ('rope', paint_rope()), ('patch', paint_patch()), ('crest', paint_crest())]
    for key, img in cells:
        x, y, w, h = R[key]
        atlas.paste(img.resize((w, h)), (x, y))
    return [('paper', 0.7), ('headPaperLit', 0.42), ('eyeLLit', 0.42), ('eyeRLit', 0.42), ('mouthLit', 0.42), ('blushLit', 0.42)]  # 小燈籠 1.0 時笑臉被光暈吃掉


def paint(out_dir, char='chochin'):
    """char：chochin／kappa／oni。版面一樣，每一格畫的東西依角色：robe 格 = 僧衣（小僧）、龜殼（河童）、虎皮（赤鬼）；hair 格 = 直髮束或捲髮。"""
    global rng
    rng = np.random.default_rng(7)  # 每次從同一個種子開始：同一個角色每次建模畫出來都一樣（.png 不會無故變動）
    st = STYLES[char]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    atlas = Image.new('RGBA', (SIZE, SIZE), (255, 255, 255, 255))
    if st.get('eye') == 'bean':
        # 河童（D108）：圓圓的大黑豆眼（深色瞳＋一大一小白高光，不畫睫毛與虹彩漸層）；貼片 0.155×0.235（build.py 的 K_EYE_W）→ 貼上去是正圓
        ew, eh = R['eyeL'][2:]
        cells = [('eyeL', big_eye(canvas(ew, eh, st['skin']), ew, eh, 0.235 / 0.155, True, brow=False, cy_t=0.55)),
                 ('eyeR', big_eye(canvas(ew, eh, st['skin']), ew, eh, 0.235 / 0.155, False, brow=False, cy_t=0.55)), ('blush', paint_blush(st))]
    elif st.get('eye') == 'fierce':
        cells = [('eyeL', paint_eye_fierce(True, st)), ('eyeR', paint_eye_fierce(False, st)), ('blush', paint_blush(st))]
    else:
        cells = [('eyeL', paint_eye(True, st)), ('eyeR', paint_eye(False, st)), ('blush', paint_blush(st))]
    if st['mouth']:
        cells.append(('mouth', paint_mouth(st)))
    if char == 'chochin':
        cells += [('paper', paint_paper()), ('robe', paint_robe()), ('straw', paint_straw()), ('wood', paint_wood()), ('hair', paint_hair())]
    elif char == 'kappa':
        cells += [('robe', paint_shell()), ('hair', paint_hair())]
    else:
        cells += [('robe', paint_tiger()), ('hair', paint_curls()), ('wood', paint_wood())]
    for key, img in cells:
        x, y, w, h = R[key]
        atlas.paste(img.resize((w, h)), (x, y))
    atlas.convert('RGB').save(out / f'{char}-atlas.png', optimize=True)
    if char != 'chochin':
        return out / f'{char}-atlas.png'
    # 發光貼圖：只有燈籠紙那一格（亮度照紙的顏色，家紋與竹骨比較暗）
    glow = Image.new('RGB', (SIZE, SIZE), (0, 0, 0))
    x, y, w, h = R['paper']
    glow.paste(atlas.crop((x, y, x + w, y + h)).convert('RGB'), (x, y))
    glow.resize((256, 256), Image.LANCZOS).save(out / 'chochin-glow.png', optimize=True)
    return out / 'chochin-atlas.png'


if __name__ == '__main__':
    print(paint(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / 'src/assets/textures', sys.argv[2] if len(sys.argv) > 2 else 'chochin'))
