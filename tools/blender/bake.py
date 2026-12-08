"""玩家角色的「接縫陰影」與「臉的陰影層次」（docs/37 7.9，階段 C；docs/38 研究裡有效的兩項之一）。

- bake_ao()：用 Cycles 把環境光遮蔽（AO）烘進頂點色，再乘回原本的顏色——帽子與頭、袖口與手、腰帶與身體、衣領與脖子的接合處有一圈柔和的接觸陰影。
  距離只取 12 公分（只要接縫，不要「整張臉被帽簷蓋黑」）、強度與下限都有上限：不會變髒。
- shade_face()：頭與臉上的貼片（眼睛、腮紅、嘴、耳朵）一起乘上同一個「暖色的陰影漸層」（下巴底下、臉的兩側暗一點），
  貼片的底色和頭一樣，所以邊緣不會跑出來。
"""
import math
import bpy


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def bake_ao(ob, distance=0.12, strength=0.5, floor=0.6, samples=24, fade=None):
    """ob：合併後的身體（有 'Color' 頂點色）。color *= mix(1, max(ao, floor), strength)。
    fade：{頂點編號: 0～1} 這些頂點的 AO 強度乘上這個（D109 第四版：手臂與手掌不吃 AO、軀幹靠近手臂的地方漸弱——
    兩塊零件交界兩側烘出來的暗度不一樣，卡通著色下會看到一圈接縫，接縫檢查量到的）"""
    sc = bpy.context.scene
    if sc.world is None:
        sc.world = bpy.data.worlds.new('AOWorld')
    sc.world.light_settings.distance = distance
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    me = ob.data
    col = me.color_attributes['Color']
    ao = me.color_attributes.new('AO', 'FLOAT_COLOR', 'CORNER')
    me.color_attributes.active_color = ao
    if not me.materials:
        me.materials.append(bpy.data.materials.new(ob.name + 'Mat'))
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    for i, d in enumerate(col.data):
        c = d.color
        if c[3] < 0.99:
            # 臉（shade_face 用 alpha 做了記號）：不吃 AO——頭的頂點稀、臉上的貼片頂點密，烘出來的明暗不一樣，眼睛周圍會浮出一個方框（第一次試做的轉檯圖第 8 格）
            d.color = (c[0], c[1], c[2], 1.0)
            continue
        a = max(ao.data[i].color[0], floor)
        f = fade.get(me.loops[i].vertex_index, 1.0) if fade else 1.0
        k = 1 - strength * f * (1 - a)
        d.color = (c[0] * k, c[1] * k, c[2] * k, 1.0)
    me.color_attributes.remove(me.color_attributes['AO'])
    me.color_attributes.active_color = me.color_attributes['Color']
    return ob


# 暖色的陰影（膚色的暗部偏紅橘，不是灰）
WARM = (0.82, 0.7, 0.68)


def shade_face(parts, names, cz, r, chin=0.3, side=0.2, brow=0.2):
    """parts：合併前的零件；names：要一起上陰影的零件名（頭、眼睛、腮紅、嘴、耳朵）。
    cz、r：頭的中心高度與半徑。下巴底下（頭中心以下 0.45r 開始）、臉的兩側（|x| > 0.55r）、瀏海底下的額頭一條，往暖色暗部漸層。
    同時把這些零件的 alpha 設成 0.5 當記號：bake_ao() 不對它們乘 AO（之後 alpha 還原成 1）。"""
    for o in parts:
        if o.name.split('.')[0] not in names:
            continue
        me = o.data
        col = me.color_attributes['Color']
        mw = o.matrix_world
        for li, loop in enumerate(me.loops):
            p = mw @ me.vertices[loop.vertex_index].co
            s = chin * smooth((cz - 0.3 * r - p.z) / (0.5 * r)) + side * smooth((abs(p.x) - 0.5 * r) / (0.45 * r))
            s += brow * smooth((p.z - (cz + 0.2 * r)) / (0.25 * r))  # 瀏海下的額頭
            c = col.data[li].color
            col.data[li].color = tuple(c[k] * (1 - min(s, 0.4) * (1 - WARM[k])) for k in range(3)) + (0.5,)
