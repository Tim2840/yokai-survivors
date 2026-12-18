"""Meshy 白模 → 遊戲用的玩家角色（D110，docs/37 7.14）。

用法（不進 repo 的東西都用參數傳入）：
  python3 -I tools/blender/meshy/meshy_build.py <bpy 資料夾> <xatlas 資料夾> <角色設定.json> <白模.glb> <設定圖三視圖 或 -> <輸出.glb> [預覽圖資料夾]

流程：
1. 白模縮放到遊戲大小（腳底 z=0、臉朝 -Y）→ 體素重建（先粗）→ 減面到 max_tris（docs/38 的教訓：一次從十幾萬減到幾千會壓壞形狀）。
2. 綁骨：骨頭名同 build.py 的玩家角色（走路／待機動作照用）；權重 = 到骨頭線段的距離＋區域規則（頭、腿、整塊不變形的道具）＋鄰點平滑。
3. UV：xatlas（Blender 的 smart_project 對減面後的網格會切出上千個碎島）。
4. 上色：設定圖的正面／背面／側面各自「對齊輪廓 → 從那個方向投影」，三向依法線權重淡入混合（接縫不會一刀切）；
   都投不到的地方（腋下、袖子裡）用 3D 最近的已上色點補。投影只取輪廓內縮 10 px 以內的顏色（不取黑色描邊）。
5. 頂點色全白（遊戲端材質用 vertexColors，少了會多一個著色器版本）。
**輸出的 .glb 含設定圖內容：設定圖的工具與條款確認前（D110），不准進公開 repo、不准上主網址。**
"""
import sys
import json
import math
import collections

BPY, PYX, CFG, SRC, SHEET, OUT = sys.argv[1:7]
PREVIEW = sys.argv[7] if len(sys.argv) > 7 else None
sys.path.insert(0, BPY)
sys.path.insert(0, PYX)
sys.path.insert(0, __file__.rsplit('/', 2)[0])  # tools/blender（lib.py）
sys.path.insert(0, __file__.rsplit('/', 1)[0])  # tools/blender/meshy（anims.py）

import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
import xatlas  # noqa: E402
from mathutils import Vector  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402
import lib  # noqa: E402
from anims import ANIMS  # noqa: E402

cfg = json.load(open(CFG))
TS = 1024


# ── 1. 白模 → 低模 ──
def load_lowpoly():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    hi = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    P = np.array([v.co[:] for v in hi.data.vertices])
    zmin, zmax = P[:, 2].min(), P[:, 2].max()
    s = cfg['height'] / (zmax - zmin)
    cx, cy = (P[:, 0].min() + P[:, 0].max()) / 2, (P[:, 1].min() + P[:, 1].max()) / 2
    for v in hi.data.vertices:
        v.co = Vector(((v.co.x - cx) * s, (v.co.y - cy) * s, (v.co.z - zmin) * s))
    hi.data.update()
    hi.name = cfg['name']
    m = hi.modifiers.new('r', 'REMESH')
    m.mode = 'VOXEL'
    m.voxel_size = cfg['voxel']
    m.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier=m.name)
    bm = bmesh.new()
    bm.from_mesh(hi.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(hi.data)
    bm.free()
    d = hi.modifiers.new('d', 'DECIMATE')
    d.ratio = min(1.0, cfg['max_tris'] / len(hi.data.polygons))
    bpy.ops.object.modifier_apply(modifier=d.name)
    # 只留最大的連通塊之外、面數太少的碎片刪掉（體素重建會留下封閉的小空腔、懸空碎片）
    bm = bmesh.new()
    bm.from_mesh(hi.data)
    seen, comps = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, comp = [f], []
        seen.add(f.index)
        while stack:
            g = stack.pop()
            comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    dead = [f for c in comps[1:] if len(c) < 40 for f in c]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(hi.data)
    bm.free()
    bpy.ops.object.shade_smooth()
    print(f'低模三角形 {sum(len(p.vertices) - 2 for p in hi.data.polygons)}（刪掉碎片 {len(dead)} 面、連通塊 {len(comps)} 個）')
    return hi


# ── 2. 綁骨 ──
def rig(ob):
    arm = lib.make_armature(cfg['name'] + 'Rig', {k: (tuple(h), tuple(t), p) for k, (h, t, p) in cfg['bones'].items()})
    segs = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in arm.data.bones}
    names = list(segs)
    idx = {n: i for i, n in enumerate(names)}
    me = ob.data
    P = np.array([v.co[:] for v in me.vertices])
    x, z = P[:, 0], P[:, 2]

    def dseg(a, b):
        ab = b - a
        t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
        return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)

    W = 1.0 / (np.stack([dseg(*segs[n]) for n in names], 1) + 0.03) ** 4
    w = cfg['weights']
    mask = np.ones_like(W)
    if 'head' in idx:
        mask[:, idx['head']] = (z > w['head_blend_from']).astype(float)
        top = z > w['head_above']
        mask[top] = 0
        mask[top, idx['head']] = 1
    for leg, side in (('legL', 1), ('legR', -1)):
        if leg in idx:
            mask[:, idx[leg]] = ((z < w['legs_below']) & (side * x > -0.02)).astype(float)
    for armb, side in (('armL', 1), ('armR', -1)):
        if armb in idx:
            mask[:, idx[armb]] *= (side * x > w['arm_side_x'])
    mask[:, idx['body']] = 1.0  # 身體到處都有一點權重（區域規則之外）
    for r in w.get('rigid', []):
        bx = r['box']
        inb = (x > bx[0]) & (x < bx[1]) & (P[:, 1] > bx[2]) & (P[:, 1] < bx[3]) & (z > bx[4]) & (z < bx[5])
        mask[inb] = 0
        mask[inb, idx[r['bone']]] = 1
    W *= mask
    if 'skirt' in w:
        lo, hi_, k = w['skirt']
        sk = (z > lo) & (z < hi_)
        for leg in ('legL', 'legR'):
            if leg in idx:
                W[sk, idx[leg]] *= k
    W /= W.sum(1, keepdims=True)
    nb = [[] for _ in P]
    for e in me.edges:
        a, b = e.vertices
        nb[a].append(b)
        nb[b].append(a)
    for _ in range(w.get('smooth_iters', 3)):
        W2 = W.copy()
        for i, ns in enumerate(nb):
            if ns:
                W2[i] = 0.5 * W[i] + 0.5 * W[ns].mean(0)
        W = W2 / W2.sum(1, keepdims=True)
    for n in names:
        ob.vertex_groups.new(name=n)
    for i in range(len(P)):
        for n in names:
            if W[i, idx[n]] > 0.02:
                ob.vertex_groups[n].add([i], float(W[i, idx[n]]), 'REPLACE')
    lib.bind(ob, arm)
    for name, (frames, keys) in ANIMS[cfg['anims']].items():
        lib.make_action(arm, name, frames, keys)
    return arm


# ── 3. UV ──
def unwrap(ob):
    me = ob.data
    me.calc_loop_triangles()
    P = np.array([v.co[:] for v in me.vertices], dtype=np.float32)
    F = np.array([t.vertices[:] for t in me.loop_triangles], dtype=np.uint32)
    vm, ix, uvs = xatlas.parametrize(P, F)
    ix = ix.reshape(-1)
    assert (vm[ix.reshape(-1, 3)] == F).all(), 'xatlas 的面序和 Blender 不一致'
    uvl = me.uv_layers.new(name='UV')
    for fi, t in enumerate(me.loop_triangles):
        for k, li in enumerate(t.loops):
            uvl.data[li].uv = tuple(uvs[ix[fi * 3 + k]])
    print(f'UV 頂點 {len(uvs)}（原本 {len(P)}）')
    return P, F, uvs[ix.reshape(-1, 3)]


def tri_raster(W, H, A, B, C, fn):
    """把三角形 (A, B, C)（像素座標）蓋到的像素交給 fn(ys, xs, l1, l2, l3)"""
    x0, x1 = max(0, int(math.floor(min(A[0], B[0], C[0])))), min(W - 1, int(math.ceil(max(A[0], B[0], C[0]))))
    y0, y1 = max(0, int(math.floor(min(A[1], B[1], C[1])))), min(H - 1, int(math.ceil(max(A[1], B[1], C[1]))))
    if x1 < x0 or y1 < y0:
        return
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
    if abs(den) < 1e-9:
        return
    l1 = ((B[1] - C[1]) * (xs - C[0]) + (C[0] - B[0]) * (ys - C[1])) / den
    l2 = ((C[1] - A[1]) * (xs - C[0]) + (A[0] - C[0]) * (ys - C[1])) / den
    fn(ys, xs, l1, l2, 1 - l1 - l2, (x0, y0))


# ── 4. 上色 ──
def texel_space(P, F, UVT):
    Nf = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    Nf /= np.linalg.norm(Nf, axis=1, keepdims=True) + 1e-12
    Nv = np.zeros_like(P)
    for k in range(3):
        np.add.at(Nv, F[:, k], Nf)
    Nv /= np.linalg.norm(Nv, axis=1, keepdims=True) + 1e-12
    pos = np.zeros((TS, TS, 3), np.float32)
    nor = np.zeros((TS, TS, 3), np.float32)
    cov = np.zeros((TS, TS), bool)
    uvp = UVT * (TS - 1)
    for fi in range(len(F)):
        pf, nf = P[F[fi]], Nv[F[fi]]

        def put(ys, xs, l1, l2, l3, _o):
            m = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
            pos[ys[m], xs[m]] = l1[m, None] * pf[0] + l2[m, None] * pf[1] + l3[m, None] * pf[2]
            nor[ys[m], xs[m]] = l1[m, None] * nf[0] + l2[m, None] * nf[1] + l3[m, None] * nf[2]
            cov[ys[m], xs[m]] = True
        tri_raster(TS, TS, *uvp[fi], put)
    nor /= np.linalg.norm(nor, axis=2, keepdims=True) + 1e-9
    return pos, nor, cov


def load_view(sheet, crop, mirror):
    im = sheet.crop(tuple(crop))
    if mirror:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    w, h = im.size
    bg = im.copy()
    for c in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)):
        ImageDraw.floodfill(bg, c, (255, 0, 255), thresh=38)
    a = np.array(bg)
    mask = ~((a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255))
    # 只留最大的一塊（設定圖角落的小裝飾、小幽靈不要算進輪廓）
    lab = np.zeros(mask.shape, np.int32)
    best, best_n, cur = 0, 0, 0
    for y0, x0 in zip(*np.nonzero(mask[::4, ::4])):
        y0, x0 = y0 * 4, x0 * 4
        if lab[y0, x0]:
            continue
        cur += 1
        n = 0
        q = collections.deque([(y0, x0)])
        lab[y0, x0] = cur
        while q:
            y, x = q.popleft()
            n += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = cur
                    q.append((yy, xx))
        if n > best_n:
            best, best_n = cur, n
    mask = lab == best
    return np.array(im.convert('RGB')).astype(np.float32), mask


def depth_buffer(P, F, W, H, col, row, dep):
    D = np.full((H, W), 1e9, np.float32)
    for fi in range(len(F)):
        i = F[fi]
        z = dep[i]

        def put(ys, xs, l1, l2, l3, o):
            m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
            d = l1 * z[0] + l2 * z[1] + l3 * z[2]
            sub = D[o[1]:o[1] + ys.shape[0], o[0]:o[0] + ys.shape[1]]
            u = m & (d < sub)
            sub[u] = d[u]
        tri_raster(W, H, (col[i[0]], row[i[0]]), (col[i[1]], row[i[1]]), (col[i[2]], row[i[2]]), put)
    return D


VIEW_AXES = {  # 相機的方向（從角色往外）、圖片橫軸對應的 3D 軸
    'front': ((0, -1, 0), (1, 0, 0)),
    'back': ((0, 1, 0), (-1, 0, 0)),
    '-X': ((-1, 0, 0), (0, -1, 0)),
    '+X': ((1, 0, 0), (0, 1, 0)),
}


def project(P, F, pos, nor, cov, img, mask, axes, zlimit=None, zmax=None, min_facing=0.15):
    nv, ua = np.array(axes[0], np.float32), np.array(axes[1], np.float32)
    H, W = mask.shape
    u, z, dep = P @ ua, P[:, 2], -(P @ nv)
    ys, xs = np.nonzero(mask)
    s0 = (ys.max() - ys.min()) / (z.max() - z.min())
    icx, ibot = (xs.min() + xs.max()) / 2, ys.max()
    best = (-1, None)
    for s in s0 * np.array([0.95, 0.975, 1.0, 1.025, 1.05]):
        uc = (u.min() + u.max()) / 2
        col, row = icx + s * (u - uc), ibot - s * (z - z.min())
        mm = depth_buffer(P, F, W, H, col, row, dep) < 1e8
        for dx in range(-24, 25, 4):
            for dy in range(-16, 17, 4):
                m2 = np.roll(np.roll(mm, dy, 0), dx, 1)
                iou = (m2 & mask).sum() / ((m2 | mask).sum() + 1)
                if iou > best[0]:
                    best = (iou, (s, uc, dx, dy))
    s, uc, dx, dy = best[1]
    col, row = icx + dx + s * (u - uc), ibot + dy - s * (z - z.min())
    D = depth_buffer(P, F, W, H, col, row, dep)
    tc = icx + dx + s * (pos @ ua - uc)
    tr = ibot + dy - s * (pos[..., 2] - z.min())
    ix = np.clip(np.round(tc).astype(int), 0, W - 1)
    iy = np.clip(np.round(tr).astype(int), 0, H - 1)
    vis = cov & (np.abs(D[iy, ix] + (pos @ nv)) < 0.02)
    er = np.array(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(21))) > 0
    vis &= er[iy, ix]
    facing = np.clip((nor @ nv - min_facing) / (1 - min_facing), 0, 1) ** 2  # 越正對相機權重越高
    wgt = vis * facing
    if zlimit is not None:
        wgt *= np.clip((pos[..., 2] - zlimit) / 0.04, 0, 1)
    if zmax is not None:  # 側面圖不用在頭：設定圖的側臉和白模對不準，眼睛會疊到臉頰（第一次試做多出兩隻眼睛）
        wgt *= np.clip((zmax - pos[..., 2]) / 0.04, 0, 1)
    # 取色：3×3 裡比較亮的一半平均（避開描線）
    pa = np.stack([img[np.clip(iy + oy, 0, H - 1), np.clip(ix + ox, 0, W - 1)] for oy in (-1, 0, 1) for ox in (-1, 0, 1)], 0)
    order = np.argsort(pa.sum(-1), 0)
    colr = np.take_along_axis(pa, order[4:, ..., None].repeat(3, -1), 0).mean(0)
    return colr, wgt, best[0]


def paint(ob, P, F, UVT):
    pos, nor, cov = texel_space(P, F, UVT)
    sheet = Image.open(SHEET).convert('RGB')
    acc = np.zeros((TS, TS, 3), np.float32)
    wsum = np.zeros((TS, TS), np.float32)
    for name, v in cfg['views'].items():
        cam = v.get('camera', name)
        img, mask = load_view(sheet, v['crop'], False)
        c, w, iou = project(P, F, pos, nor, cov, img, mask, VIEW_AXES[cam], zmax=v.get('max_z'), min_facing=v.get('min_facing', 0.15))
        w = w ** 3  # 混合偏向最正對的那張圖（接縫仍淡入，但不會兩張圖疊成重影）
        acc += c * w[..., None]
        wsum += w
        print(f'投影 {name}（{cam}）輪廓吻合 IoU {iou:.3f}、上色 {(w > 0.05).sum() / cov.sum():.0%}')
        if 'mirror_above_z' in v:  # 另一側：側面圖左右鏡像，只用在頭（身體兩側不對稱：燈籠只在一邊）
            img, mask = load_view(sheet, v['crop'], True)
            other = '+X' if cam == '-X' else '-X'
            c, w, iou = project(P, F, pos, nor, cov, img, mask, VIEW_AXES[other], v['mirror_above_z'], min_facing=v.get('min_facing', 0.15))
            w = w ** 3
            acc += c * w[..., None]
            wsum += w
            print(f'投影 {name} 鏡像（{other}，z > {v["mirror_above_z"]}）IoU {iou:.3f}')
    known = cov & (wsum > 0.0005)
    out = np.where(known[..., None], acc / np.maximum(wsum[..., None], 1e-6), 0)
    print(f'投影上色 {known.sum() / cov.sum():.0%}，其餘用最近的已上色點補')
    kp, kc = pos[known], out[known]
    pick = np.random.default_rng(1).choice(len(kp), min(len(kp), 40000), replace=False)
    kp, kc = kp[pick], kc[pick]
    unk = np.argwhere(cov & ~known)
    for i in range(0, len(unk), 4000):
        ch = unk[i:i + 4000]
        q = pos[ch[:, 0], ch[:, 1]]
        d2 = ((q[:, None, :] - kp[None]) ** 2).sum(-1)
        nn = np.argpartition(d2, 6, axis=1)[:, :6]  # 最近 6 點、距離加權（只取 1 點會補出一塊一塊的色塊）
        wk = 1.0 / (np.take_along_axis(d2, nn, 1) + 1e-5)
        out[ch[:, 0], ch[:, 1]] = (kc[nn] * wk[..., None]).sum(1) / wk.sum(1, keepdims=True)
    filled = cov.copy()
    for _ in range(6):  # UV 島外擴 6 px（縮圖取樣時接縫不露底色）
        a = np.zeros_like(out)
        n = np.zeros(filled.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(filled, dy, 0), dx, 1)
            a += np.roll(np.roll(out, dy, 0), dx, 1) * sh[..., None]
            n += sh
        new = (~filled) & (n > 0)
        out[new] = a[new] / n[new, None]
        filled |= new
    grade = cfg.get('grade')
    if grade:
        out = color_grade(out, grade)
    return np.clip(out[::-1], 0, 255).astype(np.uint8)  # Blender 的 UV 原點在左下，圖片的第 0 列在上


def color_grade(rgb, g):
    """分顏色調色（設定圖是淡水彩，遊戲是高飽和色塊）：只加強指定色相，膚色另外處理"""
    im = rgb / 255
    mx, mn = im.max(-1), im.min(-1)
    d = mx - mn + 1e-6
    r, gg, b = im[..., 0], im[..., 1], im[..., 2]
    h = np.where(mx == r, ((gg - b) / d) % 6, np.where(mx == gg, (b - r) / d + 2, (r - gg) / d + 4)) / 6
    s = np.where(mx > 0, (mx - mn) / (mx + 1e-6), 0)
    v = mx
    gray = np.clip((s - 0.06) / 0.08, 0, 1)
    smul, vmul = np.ones_like(s), np.ones_like(v)
    for band in g['bands']:
        dd = np.abs(((h - band['hue'] + 0.5) % 1) - 0.5)
        wgt = np.clip(1 - dd / band['width'], 0, 1) ** 0.7 * gray
        if band.get('skin'):  # 亮、淡的暖色＝膚色
            wgt = wgt * np.clip((v - 0.72) / 0.1, 0, 1) * np.clip((0.42 - s) / 0.1, 0, 1)
        elif band.get('not_skin'):
            wgt = wgt * (1 - np.clip((v - 0.72) / 0.1, 0, 1) * np.clip((0.42 - s) / 0.1, 0, 1))
        smul += wgt * (band.get('sat', 1) - 1)
        vmul += wgt * (band.get('val', 1) - 1)
    s2, v2 = np.clip(s * smul, 0, 1), np.clip(v * vmul, 0, 1)
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p, q, t = v2 * (1 - s2), v2 * (1 - s2 * f), v2 * (1 - s2 * (1 - f))
    o = np.zeros_like(im)
    for k, trip in enumerate(((v2, t, p), (q, v2, p), (p, v2, t), (p, q, v2), (t, p, v2), (v2, p, q))):
        m = i == k
        o[m] = np.stack([c[m] for c in trip], -1)
    return o * 255


# ── 主流程 ──
ob = load_lowpoly()
arm = rig(ob)
P, F, UVT = unwrap(ob)
col = ob.data.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
for d in col.data:
    d.color = (1, 1, 1, 1)
ob.data.color_attributes.active_color = col
mat = bpy.data.materials.new(cfg['name'] + 'Mat')
mat.use_nodes = True
if SHEET != '-':
    tex = paint(ob, P, F, UVT)
    path = OUT[:-4] + '-tex.png'
    Image.fromarray(tex).save(path)
    img = bpy.data.images.load(path)
    img.pack()
    tn = mat.node_tree.nodes.new('ShaderNodeTexImage')
    tn.image = img
    mat.node_tree.links.new(tn.outputs['Color'], mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
ob.data.materials.clear()
ob.data.materials.append(mat)
tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
assert tris <= cfg['max_tris'] * 1.02, f'三角形 {tris} 超過 {cfg["max_tris"]}'
zmin = min(v.co.z for v in ob.data.vertices)
assert abs(zmin) < 0.01, f'底部沒貼地（最低點 z={zmin:.3f}）'
lib.export_glb(OUT, [ob, arm], animations=True)
print(f'匯出 {OUT}：三角形 {tris}、骨頭 {len(arm.data.bones)}')
