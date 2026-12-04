"""研究樣本（docs/38）：「高模 → 低模烘焙」流程，用提燈小僧做實驗。
不改遊戲正在用的模型；輸出放在 research/model-gen/out/。

流程：
  1. 用現在的 build.py 建提燈小僧（零件拼成，會先跑 docs/29 的數字稽核——稽核在「來源」上把關）
  2. 高模：把所有零件體素重建成「一整塊」（接縫處自然融合成圓角）、平滑，再用程式「雕」出細節
     （僧衣下襬的直向皺褶、袖子的橫向皺褶、頭髮的髮束溝、斗笠的編織稜），約 80～150 萬面
  3. 低模：高模減面到遊戲預算（≤ 6000 三角形），自動展 UV，臉部 UV 放大（眼睛解析度）
  4. 烘焙（Cycles CPU）：法線（高模 → 低模）、顏色（原本的零件＋貼圖集 → 低模）、環境光遮蔽（高模）、發光（燈籠紙）
  5. 骨架權重從原本的零件轉過來，沿用走路／待機動畫，匯出 .glb
用法：python3 research/model-gen/hilo_bake.py <bpy 資料夾> [輸出資料夾] [體素大小]
"""
import sys
import os
import math
import time

BPY = sys.argv[1] if len(sys.argv) > 1 else '/tmp/bpy'
HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'out')
VOXEL = float(sys.argv[3]) if len(sys.argv) > 3 else 0.004
TARGET_TRIS = 5600
LO_VOXEL = float(os.environ.get('LO_VOXEL', '0.014'))
TEX = 1024
os.makedirs(OUTDIR, exist_ok=True)
SCRATCH = os.path.join(OUTDIR, '_src')
os.makedirs(SCRATCH, exist_ok=True)
sys.argv = ['build.py', BPY, SCRATCH]
sys.path.insert(0, BPY)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'blender'))

import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from mathutils.geometry import barycentric_transform  # noqa: E402
import build  # noqa: E402
import lib  # noqa: E402
from atlas import CHOCHIN as CA, SIZE as ASIZE  # noqa: E402

T0 = time.time()


def log(*a):
    print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)


def activate(ob, others=()):
    bpy.ops.object.select_all(action='DESELECT')
    for o in others:
        o.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def rect_of(u, v):
    """UV → 貼圖集哪一格（名字）"""
    px, py = u * ASIZE, (1 - v) * ASIZE
    for k, (x, y, w, h) in CA.items():
        if x <= px < x + w and y <= py < y + h:
            return k, (px - x) / w, (py - y) / h
    return None, 0.0, 0.0


# ── 1. 來源：現在的提燈小僧（含稽核） ──
build.build_chochin(0)
src = bpy.data.objects['Monk']
rig = bpy.data.objects['MonkRig']
log('來源', len(src.data.polygons), '面')

# 來源的材質：貼圖集 × 頂點色（＝遊戲裡看到的顏色）；發光：發光貼圖
atlas_img = bpy.data.images.load(os.path.join(SCRATCH, '..', 'textures', 'chochin-atlas.png') if os.path.exists(os.path.join(SCRATCH, '..', 'textures', 'chochin-atlas.png')) else os.path.join(OUTDIR, 'textures', 'chochin-atlas.png'))
glow_path = atlas_img.filepath.replace('chochin-atlas.png', 'chochin-glow.png')
glow_img = bpy.data.images.load(glow_path)
glow_img.colorspace_settings.name = 'Non-Color'


def source_material():
    m = bpy.data.materials.new('SrcMat')
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = atlas_img
    tex.interpolation = 'Cubic'
    vc = nt.nodes.new('ShaderNodeVertexColor')
    vc.layer_name = 'Color'
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    nt.links.new(tex.outputs['Color'], mul.inputs[6])
    nt.links.new(vc.outputs['Color'], mul.inputs[7])
    nt.links.new(mul.outputs[2], bsdf.inputs['Base Color'])
    gt = nt.nodes.new('ShaderNodeTexImage')
    gt.image = glow_img
    nt.links.new(gt.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 1.0
    return m


src.data.materials.clear()
src.data.materials.append(source_material())
# 來源掛著骨架修飾器（待機動畫第 1 格會讓頭和燈籠偏一點）：烘焙要用靜止姿勢
for _m in list(src.modifiers):
    src.modifiers.remove(_m)
src.parent = None

# 來源每個面的 UV 格子與骨頭（之後給高模分區用）
sbm = bmesh.new()
sbm.from_mesh(src.data)
sbm.verts.ensure_lookup_table()
sbm.faces.ensure_lookup_table()
uvl = sbm.loops.layers.uv['UVMap']
deform = sbm.verts.layers.deform.active
gname = {g.index: g.name for g in src.vertex_groups}
src_tris = []
tri_face = []
for f in sbm.faces:
    for k in range(1, len(f.loops) - 1):
        src_tris.append((f.loops[0], f.loops[k], f.loops[k + 1]))
        tri_face.append(f.index)
src_bvh = BVHTree.FromPolygons([v.co.copy() for v in sbm.verts], [tuple(l.vert.index for l in t) for t in src_tris], all_triangles=True)


def sample_src(co):
    """表面上最近的點 → (格子名稱, 格子內 s, t, 主要骨頭)"""
    hit = src_bvh.find_nearest(co)
    if hit[0] is None:
        return None, 0, 0, None
    t = src_tris[hit[2]]
    a, b, c = (l.vert.co for l in t)
    uv = barycentric_transform(hit[0], a, b, c, *(Vector((l[uvl].uv.x, l[uvl].uv.y, 0)) for l in t))
    k, s, tt = rect_of(uv.x, uv.y)
    w = t[0].vert[deform]
    bone = gname[max(w.items(), key=lambda kv: kv[1])[0]] if len(w) else None
    return k, s, tt, bone


# ── 2. 高模 ──
hi_me = src.data.copy()
hi = bpy.data.objects.new('High', hi_me)
bpy.context.scene.collection.objects.link(hi)
# 貼片（眼睛、嘴、腮紅）不進高模的形狀：它們浮在臉上 1～2 公釐，融進去會變成凸起；顏色另外從來源烘
bm = bmesh.new()
bm.from_mesh(hi_me)
uvh = bm.loops.layers.uv['UVMap']
kill = [f for f in bm.faces if rect_of(sum(l[uvh].uv.x for l in f.loops) / len(f.loops), sum(l[uvh].uv.y for l in f.loops) / len(f.loops))[0] in ('eyeL', 'eyeR', 'mouth', 'blush')]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bm.to_mesh(hi_me)
bm.free()
activate(hi)
hi_me.remesh_voxel_size = VOXEL
hi_me.remesh_voxel_adaptivity = 0.0
bpy.ops.object.voxel_remesh()
log('體素重建', len(hi_me.polygons), '面')
# 體素重建會在頭髮殼與頭皮之間留下封閉的小空腔（實測 284 塊，都在身體裡面）：只留最大的那一塊
bm = bmesh.new()
bm.from_mesh(hi_me)
bm.verts.ensure_lookup_table()
seen = set()
comps = []
for v in bm.verts:
    if v.index in seen:
        continue
    stack = [v]
    seen.add(v.index)
    part = []
    while stack:
        x = stack.pop()
        part.append(x)
        for e in x.link_edges:
            o = e.other_vert(x)
            if o.index not in seen:
                seen.add(o.index)
                stack.append(o)
    comps.append(part)
comps.sort(key=len, reverse=True)
bmesh.ops.delete(bm, geom=[v for c in comps[1:] for v in c], context='VERTS')
bm.to_mesh(hi_me)
bm.free()
log('刪掉內部空腔', len(comps) - 1, '塊；剩', len(hi_me.polygons), '面')
# 接縫處修成圓角（像黏土雕塑），不動大形
sm = hi.modifiers.new('smooth', 'CORRECTIVE_SMOOTH')
sm.iterations = 6
sm.factor = 0.5
sm.smooth_type = 'SIMPLE'
sm.use_only_smooth = True
bpy.ops.object.modifier_apply(modifier='smooth')

# 程式雕刻：依每個頂點最近的來源零件（貼圖格子＋骨頭）加位移
hv = np.zeros((len(hi_me.vertices), 3), np.float32)
hi_me.vertices.foreach_get('co', hv.ravel())
hn = np.zeros_like(hv)
hi_me.vertices.foreach_get('normal', hn.ravel())
disp = np.zeros(len(hv), np.float32)
rng = np.random.default_rng(7)
phase = rng.uniform(0, 2 * math.pi, 64)


def noise1(x, n=6):
    """便宜的 1D 雜訊（幾個正弦相加），讓皺褶不要太規則"""
    return sum(math.sin(x * (k + 1.7) + phase[k]) / (k + 1.5) for k in range(n)) * 0.5


cnt = {}
for i, co in enumerate(hv):
    k, s, t, bone = sample_src(Vector(co))
    cnt[k] = cnt.get(k, 0) + 1
    x, y, z = co
    if k == 'robe':
        if bone in ('armL', 'armR'):
            # 袖子：沿手臂方向的橫向皺褶（寬口袖的布堆在手肘）
            along = t
            d = math.sin(along * math.pi * 7 + noise1(s * 9) * 1.2) * 0.0045 * (0.5 + 0.5 * math.sin(s * math.pi * 2 * 3 + 1.0))
        else:
            # 僧衣：下半身直向的皺褶（越往下越深）＋腰帶上方的放射皺褶
            ang = math.atan2(y, x)
            low = min(1.0, max(0.0, (0.46 - z) / 0.2))
            d = (math.sin(ang * 11 + noise1(ang * 3) * 1.6) * 0.5 + 0.5) ** 2 * 0.009 * low
            up = min(1.0, max(0.0, (z - 0.44) / 0.06)) * min(1.0, max(0.0, (0.6 - z) / 0.1))
            d += math.sin(ang * 17 + 0.7) * 0.003 * up
    elif k == 'hair':
        # 髮束：繞頭一圈的溝（寬窄不一）
        ang = math.atan2(y, x)
        w = math.sin(ang * 14 + noise1(ang * 2) * 1.2)
        d = (abs(w) ** 0.6 - 0.6) * 0.0025
    elif k == 'straw':
        ang = math.atan2(y - (-0.0), x)
        d = (abs(math.sin(ang * 70)) - 0.5) * 0.0016 + (abs(math.sin(math.hypot(x, y) * 160)) - 0.5) * 0.0008
    elif k == 'wood':
        d = math.sin(x * 220 + noise1(y * 40)) * 0.0006
    else:
        d = 0.0
    disp[i] = d
hv += hn * disp[:, None]
hi_me.vertices.foreach_set('co', hv.ravel())
hi_me.update()
log('雕刻完成', cnt)
for p in hi_me.polygons:
    p.use_smooth = True

# ── 3. 低模：減面到預算 ──
lo_me = hi_me.copy()
lo = bpy.data.objects.new('ChochinHiLo', lo_me)
bpy.context.scene.collection.objects.link(lo)
activate(lo)
# 先回到雕刻前的平滑形（低模不需要皺褶的位移，那些進法線貼圖）：用平滑修飾器抹掉高頻
sm = lo.modifiers.new('smooth', 'SMOOTH')
sm.iterations = 4
sm.factor = 0.6
bpy.ops.object.modifier_apply(modifier='smooth')
# 先用較粗的體素重建一次（約 3 萬面）再減面：從 56 萬三角形一次減到 5600，Blender 的減面器會把形狀壓壞（實測外框縮成 0.95 × 1.08 公尺，頂點數只剩 1972）
lo_me.remesh_voxel_size = LO_VOXEL
lo_me.remesh_voxel_adaptivity = 0.0
bpy.ops.object.voxel_remesh()
log('低模體素', LO_VOXEL, len(lo_me.polygons), '面')
# 減面（Blender 的 QuadriFlow 在無介面模式下不執行，實測面數不變；改用減面＋xatlas 展 UV）
for _ in range(4):  # 量了再補減面，直到 ≤ 預算
    bm = bmesh.new()
    bm.from_mesh(lo_me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(lo_me)
    bm.free()
    n = len(lo_me.polygons)
    if n <= TARGET_TRIS:
        break
    dec = lo.modifiers.new('dec', 'DECIMATE')
    dec.decimate_type = 'COLLAPSE'
    dec.ratio = TARGET_TRIS / n * 0.98
    bpy.ops.object.modifier_apply(modifier='dec')
_d = [round(x, 3) for x in lo.dimensions]
log('低模', len(lo_me.polygons), '三角形', len(lo_me.vertices), '頂點；外框', _d, '高模外框', [round(x, 3) for x in hi.dimensions])
for p in lo_me.polygons:
    p.use_smooth = True

# UV：xatlas（MIT，遊戲業常用的自動展 UV／打包，切出來的島少而大）。
# 頭（含臉）在展開前先放大 2.2 倍 → 貼圖上分到的面積較大（眼睛的解析度）；脖子在衣領下面，過渡區看不到
sys.path.insert(0, os.environ.get('XATLAS_HOME', '/tmp/pyx'))
import xatlas  # noqa: E402
V = np.zeros((len(lo_me.vertices), 3), np.float32)
lo_me.vertices.foreach_get('co', V.ravel())
F = np.zeros((len(lo_me.polygons), 3), np.uint32)
lo_me.polygons.foreach_get('vertices', F.ravel())
HEAD_K = 2.2
w = np.clip((V[:, 2] - 0.6) / 0.06, 0, 1)[:, None]
Vw = V.copy()
c0 = np.array([0, 0, 0.6], np.float32)
Vw = c0 + (V - c0) * (1 + (HEAD_K - 1) * w)
# 臉的正面再放大（眼睛、嘴、腮紅那一帶）：繞頭的中心，權重平滑漸變，不會折疊
FACE_K = float(os.environ.get('FACE_K', '1.7'))
hc = np.array([0, 0, 0.94], np.float32)
wf = (np.clip((-V[:, 1] - 0.12) / 0.1, 0, 1) * np.clip((V[:, 2] - 0.6) / 0.06, 0, 1) * np.clip((1.1 - V[:, 2]) / 0.06, 0, 1))[:, None]
Vw = (Vw - (c0 + (hc - c0) * HEAD_K)) * (1 + (FACE_K - 1) * wf) + (c0 + (hc - c0) * HEAD_K)
atl = xatlas.Atlas()
atl.add_mesh(Vw, F)
po = xatlas.PackOptions()
po.resolution = TEX
po.padding = 4
po.bilinear = True
po.rotate_charts = True
co_ = xatlas.ChartOptions()
co_.max_iterations = 4
co_.max_cost = float(os.environ.get('XA_COST', '6'))
co_.normal_deviation_weight = 1.0
atl.generate(co_, po)
vmap, idx, uvs = atl[0]
assert idx.shape == F.shape and (vmap[idx] == F).all(), 'xatlas 的面順序和輸入不同'
uvlayer = lo_me.uv_layers[0] if len(lo_me.uv_layers) else lo_me.uv_layers.new(name='UVMap')
while len(lo_me.uv_layers) > 1:
    lo_me.uv_layers.remove(lo_me.uv_layers[-1])
loop_uv = uvs[idx].reshape(-1, 2)
uvlayer.data.foreach_set('uv', loop_uv.ravel())
log('UV 完成（xatlas）：島', atl.chart_count, '利用率', round(float(atl.utilization[0]) if hasattr(atl.utilization, '__len__') else float(atl.utilization), 3))

# ── 4. 烘焙 ──
scn = bpy.context.scene
scn.render.engine = 'CYCLES'
scn.cycles.device = 'CPU'
scn.cycles.samples = 16
scn.render.bake.margin = 6
scn.render.bake.use_selected_to_active = True
scn.render.bake.use_cage = False


def new_img(name, srgb=True):
    img = bpy.data.images.new(name, TEX, TEX, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    return img


lo_mat = bpy.data.materials.new('HiLoMat')
lo_mat.use_nodes = True
lo_me.materials.clear()
lo_me.materials.append(lo_mat)
lnt = lo_mat.node_tree
bake_node = lnt.nodes.new('ShaderNodeTexImage')
lnt.nodes.active = bake_node
hi.data.materials.clear()
hi.data.materials.append(bpy.data.materials.new('HiMat'))


def bake(kind, source, img, extrusion, dist, **kw):
    bake_node.image = img
    lnt.nodes.active = bake_node
    activate(lo, [source])
    t = time.time()
    scn.render.bake.cage_extrusion = extrusion
    scn.render.bake.max_ray_distance = dist
    bpy.ops.object.bake(type=kind, **kw)
    log('烘焙', kind, f'{time.time() - t:.1f}s')


img_n = new_img('normal', srgb=False)
bake('NORMAL', hi, img_n, 0.03, 0.06, normal_space='TANGENT')
img_c = new_img('color')
bake('DIFFUSE', src, img_c, 0.05, 0.1, pass_filter={'COLOR'})
img_e = new_img('emit')
bake('EMIT', src, img_e, 0.05, 0.1)
# 環境光遮蔽：在高模上算（來源藏起來，不擋光）
src.hide_render = True
scn.cycles.samples = 64
scn.world = scn.world or bpy.data.worlds.new('w')
img_ao = new_img('ao', srgb=False)
bake('AO', hi, img_ao, 0.03, 0.06)
src.hide_render = False


def px(img):
    a = np.array(img.pixels[:], np.float32).reshape(TEX, TEX, 4)
    return a


def save(img, arr, name):
    img.pixels.foreach_set(arr.ravel())
    img.filepath_raw = os.path.join(OUTDIR, name)
    img.file_format = 'PNG'
    img.save()


c = px(img_c)
save(img_c, c.copy(), 'chochin-hilo-color-raw.png')
log('顏色漏掉（黑）的比例', round(float((c[..., :3].sum(-1) < 0.01).mean()), 3))
ao = px(img_ao)[..., :1]
# 顏色 × 柔和的 AO（卡通：不要黑，只要接縫與帽緣下的陰影；0.55 的強度）
mix = 1 - 0.55 * (1 - np.clip(ao, 0, 1))
c[..., :3] = c[..., :3] * mix
save(img_c, c, 'chochin-hilo-albedo.png')
save(img_n, px(img_n), 'chochin-hilo-normal.png')
save(img_e, px(img_e), 'chochin-hilo-glow.png')
save(img_ao, px(img_ao), 'chochin-hilo-ao.png')

# ── 5. 骨架權重：從來源轉過來 ──
for g in src.vertex_groups:
    lo.vertex_groups.new(name=g.name)
activate(lo)
dt = lo.modifiers.new('wt', 'DATA_TRANSFER')
dt.object = src
dt.use_vert_data = True
dt.data_types_verts = {'VGROUP_WEIGHTS'}
dt.vert_mapping = 'POLYINTERP_NEAREST'
dt.layers_vgroup_select_src = 'ALL'
dt.layers_vgroup_select_dst = 'NAME'
bpy.ops.object.modifier_apply(modifier='wt')
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
_zero = sum(1 for v in lo_me.vertices if sum(g.weight for g in v.groups) < 1e-4)
log('權重轉移：沒有權重的頂點', _zero, '/', len(lo_me.vertices))
# 頂點色全白（遊戲的材質開了 vertexColors；沒有這個屬性會變黑）
ca = lo_me.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
for d in ca.data:
    d.color = (1, 1, 1, 1)
lib.bind(lo, rig)

# 匯出用的材質：底色＋法線＋發光（glTF 會帶上這三張貼圖；遊戲端可以只取需要的）
lnt.nodes.clear()
out = lnt.nodes.new('ShaderNodeOutputMaterial')
bsdf = lnt.nodes.new('ShaderNodeBsdfPrincipled')
lnt.links.new(bsdf.outputs[0], out.inputs[0])
tc = lnt.nodes.new('ShaderNodeTexImage')
tc.image = bpy.data.images.load(os.path.join(OUTDIR, 'chochin-hilo-albedo.png'))
lnt.links.new(tc.outputs['Color'], bsdf.inputs['Base Color'])
tn = lnt.nodes.new('ShaderNodeTexImage')
tn.image = bpy.data.images.load(os.path.join(OUTDIR, 'chochin-hilo-normal.png'))
tn.image.colorspace_settings.name = 'Non-Color'
nm = lnt.nodes.new('ShaderNodeNormalMap')
lnt.links.new(tn.outputs['Color'], nm.inputs['Color'])
lnt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
te = lnt.nodes.new('ShaderNodeTexImage')
te.image = bpy.data.images.load(os.path.join(OUTDIR, 'chochin-hilo-glow.png'))
lnt.links.new(te.outputs['Color'], bsdf.inputs['Emission Color'])
bsdf.inputs['Emission Strength'].default_value = 1.0
bsdf.inputs['Roughness'].default_value = 0.8

# 匯出：低模（帶骨架與動畫）；高模另存一份只給研究看（不進遊戲）
for o in list(bpy.data.objects):
    if o not in (lo, rig):
        o.hide_set(True)
lib.export_glb(os.path.join(OUTDIR, 'chochin-hilo.glb'), [lo, rig], animations=True)
# 遊戲預算檢查（docs/29 第 4b 節的上限精神：超過就不算完成）
assert len(lo_me.polygons) <= 6000, f'低模 {len(lo_me.polygons)} 三角形，超過玩家角色的預算 6000'
log('完成：低模', len(lo_me.polygons), '三角形；高模', len(hi_me.polygons), '面')
