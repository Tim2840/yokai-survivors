import * as THREE from 'three';
import { palette } from '../art/palette';
import { soft, softVertexColors, glow } from '../art/materials';
import { ball, mesh, pebble, roundedCylinder } from '../art/shapes';
import { fbm } from '../lib/noise';
import { Rng } from '../lib/random';
import { TERRAIN_IDS } from '../data/terrain';
import type { TerrainMap } from './terrainMap';
import { ambienceFor, type AmbienceDef } from '../data/ambience';
import { groundDetailTexture, groundDetailGain } from '../art/groundTexture';
import { GROUND_LAYERS, WORLD_TEX, currentLook } from '../data/look';
import { SANDO, VILLAGE, FIELDS, GROUND_PROPS, CONTACT_SHADOW, MAP_THEMES, type MapTheme } from '../data/scenery';
import { worldMaterial, setSplat, setColor, ensureGlow, setGroundPool, LAYER_MEAN, SPLAT } from '../art/worldMaterial';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

/**
 * 地形與場景物件的 3D 外觀（高度圖網格、水面、石頭與石燈籠）。一局建一次、結束時 dispose。
 * 顏色一律取自 palette；材質用 soft()／softVertexColors()／glow()，沒有 flatShading。
 */
export interface WorldView {
  group: THREE.Group;
  /**
   * 換上 Blender 的場景道具（載好之後呼叫）：石燈籠換成 Blender 版、加上參道兩側的石燈籠與木柵欄（docs/37）。
   * 幾何是「已經轉好世界座標以外」的原始幾何（含 color、aSplat）；這裡依每個擺放位置複製、合併進區塊。
   */
  upgradeProps(p: { lanternStone: THREE.BufferGeometry; lanternGlow: THREE.BufferGeometry; fence: THREE.BufferGeometry; village?: Record<string, THREE.BufferGeometry> }, touch?: boolean): void;
  /** 石燈籠的位置（燈室的高度已算進 y；s＝縮放）：燈籠真光（D110）分配用 */
  readonly lightSpots: readonly { x: number; y: number; z: number; s: number }[];
  /** 測試與量測用：靜態道具的區塊網格數 */
  chunkMeshes(): number;
  dispose(): void;
}

export function buildWorldView(map: TerrainMap, seed: number, amb: AmbienceDef = ambienceFor(map.def.id), theme: MapTheme = MAP_THEMES.village): WorldView {
  const group = new THREE.Group();
  const geos: THREE.BufferGeometry[] = [];
  const mats: THREE.Material[] = [];
  const texs: THREE.Texture[] = [];
  const track = <T extends THREE.BufferGeometry>(g: T) => (geos.push(g), g);
  const trackM = <T extends THREE.Material>(m: T) => (mats.push(m), m);

  // ── 地形網格：每個頂點一個高度與一個顏色 ──
  const vc = map.cols + 1;
  const vr = map.rows + 1;
  const pos = new Float32Array(vc * vr * 3);
  const col = new Float32Array(vc * vr * 3);
  const c = new THREE.Color();
  const tmp = new THREE.Color();
  const rockColor = new THREE.Color(palette.terrain.rock);
  const tint = new THREE.Color(amb.terrainTint ?? '#ffffff');
  const detail = amb.groundDetail.strength > 0;
  // 場景貼圖（docs/37）：預設用 Poly Haven 的細節貼圖分層混合；像素風（?look=jrpg）保留舊的小草符號貼圖
  const textured = detail && currentLook().id !== 'jrpg';
  // 貼了細節貼圖（平均亮度 < 1）之後，頂點色要乘回來，整體亮度才不變
  const detailGain = textured ? 1 / LAYER_MEAN : detail ? groundDetailGain(amb.groundDetail.strength) : 1;
  const uv = new Float32Array(vc * vr * 2);
  const splat = new Float32Array(vc * vr * 4);
  const glowArr = new Float32Array(vc * vr);
  const sx0 = map.def.playerStart.x;
  const sz0 = map.def.playerStart.z;
  /** 參道（石板路）：點到線段的距離 → 石板權重；路邊一圈泥土 */
  const sando = (x: number, z: number): [number, number] => {
    const ax = sx0 + SANDO.from.x;
    const az = sz0 + SANDO.from.z;
    const bx = sx0 + SANDO.to.x - ax;
    const bz = sz0 + SANDO.to.z - az;
    const t = Math.max(0, Math.min(1, ((x - ax) * bx + (z - az) * bz) / (bx * bx + bz * bz)));
    const d = Math.hypot(x - ax - bx * t, z - az - bz * t) + (fbm(x * 1.3, z * 1.3, seed ^ 0x5a, 2) - 0.5) * 0.5;
    const stone = 1 - Math.min(1, Math.max(0, (d - SANDO.halfWidth) / 0.25));
    const dirt = 1 - Math.min(1, Math.max(0, (d - SANDO.halfWidth) / SANDO.edge));
    return [stone, dirt];
  };
  // ── 戰鬥區內部的層次（docs/37 第 7 節 A2）：稻田、小徑；純外觀（地形種類、碰撞、要素位置都不變） ──
  const F = FIELDS;
  const fr = new Rng(seed ^ 0x9add);
  const plateaus = map.def.plateaus ?? [];
  const nearPlateau = (x: number, z: number, extra: number) => plateaus.some((o) => Math.hypot(o.x - x, o.z - z) < o.r + o.height * 1.6 + 4 + extra);
  const nearZone = (x: number, z: number, extra: number) => map.def.zones.some((o) => Math.hypot(o.x - x, o.z - z) < o.r + extra);
  const nearObstacle = (x: number, z: number, extra: number) => map.def.obstacles.some((o) => Math.hypot(o.x - x, o.z - z) < o.r + extra);
  const nearSando = (x: number, z: number, extra: number) => Math.abs(x - sx0 - SANDO.from.x) < SANDO.halfWidth + 3 + extra && z < sz0 + SANDO.from.z + extra && z > sz0 + SANDO.to.z - extra;
  /** 稻田：一塊平坦的長方形（不在台地、水池、障礙、參道、出生點附近），分成幾格，格與格之間是田埂 */
  const paddies: { x: number; z: number; w: number; d: number; nx: number; nz: number }[] = [];
  const halfMap = map.def.size.w / 2;
  for (let t = 0; t < F.tries && paddies.length < theme.fields; t++) {
    const w = fr.range(F.size[0], F.size[1]);
    const d = fr.range(F.size[0] * 0.7, F.size[1] * 0.8);
    const x = fr.range(-halfMap + 10 + w / 2, halfMap - 10 - w / 2);
    const z = fr.range(-halfMap + 10 + d / 2, halfMap - 10 - d / 2);
    const rad = Math.hypot(w, d) / 2;
    if (Math.hypot(x - sx0, z - sz0) < F.awayFromStart + rad || nearPlateau(x, z, rad * 0.5) || nearZone(x, z, rad + 2) || nearObstacle(x, z, 0.5) || nearSando(x, z, rad)) continue;
    // 障礙不能在田裡（碰撞的岩石插在田中間很怪）
    if (map.def.obstacles.some((o) => Math.abs(o.x - x) < w / 2 + o.r && Math.abs(o.z - z) < d / 2 + o.r)) continue;
    if (paddies.some((o) => Math.hypot(o.x - x, o.z - z) < rad + Math.hypot(o.w, o.d) / 2 + 4)) continue;
    // 夠平才行（四角與中心的高度差）
    const hs = [[0, 0], [-1, -1], [1, -1], [-1, 1], [1, 1]].map(([a, b]) => map.heightAt(x + (a * w) / 2, z + (b * d) / 2));
    if (Math.max(...hs) - Math.min(...hs) > F.maxSlope) continue;
    paddies.push({ x, z, w, d, nx: w > 9 ? 3 : 2, nz: 2 });
  }
  const inPaddy = (x: number, z: number) => paddies.some((p) => Math.abs(x - p.x) < p.w / 2 && Math.abs(z - p.z) < p.d / 2);
  /** 小徑：出生點到每座台地緩坡的坡腳、到每塊稻田（泥土色的一條線，邊緣有雜訊） */
  const paths: [number, number, number, number][] = [];
  for (const pl of plateaus) {
    const reach = pl.r + pl.height * 1.6 + 3;
    paths.push([sx0, sz0, pl.x + Math.cos(pl.rampDir) * reach, pl.z + Math.sin(pl.rampDir) * reach]);
  }
  for (const p of paddies) paths.push([sx0, sz0, p.x, p.z]);
  const pathW = (x0: number, z0: number) => {
    // 小徑彎彎曲曲：查詢點先用低頻雜訊推開（直線看起來像用尺畫的）
    const x = x0 + (fbm(x0 * 0.06, z0 * 0.06, seed ^ 0x51, 2) - 0.5) * F.pathWander;
    const z = z0 + (fbm(x0 * 0.06 + 40, z0 * 0.06 - 40, seed ^ 0x52, 2) - 0.5) * F.pathWander;
    let best = 1e9;
    for (const [ax, az, bx, bz] of paths) {
      const dx = bx - ax;
      const dz = bz - az;
      const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)));
      best = Math.min(best, Math.hypot(x - ax - dx * t, z - az - dz * t));
    }
    best += (fbm(x * 0.9, z * 0.9, seed ^ 0x4d, 2) - 0.5) * 0.7;
    return 1 - Math.min(1, Math.max(0, (best - F.pathWidth / 2) / 0.6));
  };
  /**
   * 台地：懸崖（邊緣、不是坡道的那一段）→ 石垣；坡道 → 泥土路（小徑接上去，不會在陡處斷掉）。
   * 丘的陡坡不是石垣（A2 審核：整座丘像一顆石頭堆）：草地＋零星的自然岩壁。
   */
  const plateauRim = (x: number, z: number): [number, number] => {
    let rim = 0;
    let ramp = 0;
    for (const pl of plateaus) {
      const d = Math.hypot(x - pl.x, z - pl.z);
      let da = Math.atan2(z - pl.z, x - pl.x) - pl.rampDir;
      da = Math.atan2(Math.sin(da), Math.cos(da));
      const along = d * Math.cos(da);
      const across = Math.abs(d * Math.sin(da));
      const onRamp = Math.abs(da) < Math.PI / 2 && across < pl.rampWidth / 2 + 0.5 && along > pl.r - 2 && along < pl.r + pl.height * 1.6 + 3;
      // 坡道（A4：A3 整片塗泥土，俯瞰太大片太深）→ 兩條車轍，中間與兩邊留草
      if (onRamp) {
        const rut = Math.abs(across - pl.rampWidth * F.rut.offset);
        ramp = Math.max(ramp, 1 - Math.min(1, Math.max(0, (rut - F.rut.width / 2) / 0.35)));
      }
      else if (Math.abs(d - pl.r) < 2.5) rim = 1;
    }
    return [rim, ramp];
  };
  for (let j = 0; j < vr; j++) {
    for (let i = 0; i < vc; i++) {
      const k = j * vc + i;
      const x = map.minX + i * map.cell;
      const z = map.minZ + j * map.cell;
      const h = map.heights[k];
      pos[k * 3] = x;
      pos[k * 3 + 1] = h;
      pos[k * 3 + 2] = z;
      // 顏色：周圍四格的地形色平均 + 依高度提亮 + 低頻色斑
      let r = 0;
      let g = 0;
      let b = 0;
      let n = 0;
      for (const [di, dj] of [[-1, -1], [0, -1], [-1, 0], [0, 0]] as const) {
        const ci = i + di;
        const cj = j + dj;
        if (ci < 0 || cj < 0 || ci >= map.cols || cj >= map.rows) continue;
        c.set(palette.terrain[TERRAIN_IDS[map.types[cj * map.cols + ci]]]);
        r += c.r;
        g += c.g;
        b += c.b;
        n++;
      }
      c.setRGB(r / n, g / n, b / n);
      const patch = (fbm(x * 0.2, z * 0.2, seed, 2) - 0.5) * 0.18;
      const lift = Math.max(0, h) * 0.035;
      // 陡處（懸崖、陡坡）露出岩石色，高處略亮
      const hl = map.heightAt(x - map.cell, z);
      const hr = map.heightAt(x + map.cell, z);
      const hu = map.heightAt(x, z - map.cell);
      const hd = map.heightAt(x, z + map.cell);
      const steep = Math.min(1, Math.max(0, (Math.hypot(hr - hl, hd - hu) / (2 * map.cell) - 0.45) / 0.5));
      // 大片的明暗（約 20 公尺一塊，層次感 2026-11-10）：亮的地方偏暖黃綠、暗的地方偏冷藍綠，像日系 RPG 手繪草地的色塊
      const big = (fbm(x * 0.045 + 31, z * 0.045 - 17, seed ^ 0x9e37, 3) - 0.5) * GROUND_LAYERS.bigPatch;
      // 低窪處（比周圍低：懸崖底、台地邊下方、水池周圍）變暗一點，像環境光遮蔽，高低差更明顯
      const ring = GROUND_LAYERS.cavityRadius * map.cell;
      const around = (map.heightAt(x - ring, z) + map.heightAt(x + ring, z) + map.heightAt(x, z - ring) + map.heightAt(x, z + ring)) / 4;
      const occ = Math.min(GROUND_LAYERS.cavityMax, Math.max(0, around - h) * GROUND_LAYERS.cavity);
      // A5（跟隨鏡頭那一圈要有層次）：中尺度（約 4～7 公尺一塊）的草色深淺——暖黃綠與冷藍綠交錯，跟隨鏡頭的畫面裡一定看得到兩三塊
      const mid = textured ? (fbm(x * GROUND_LAYERS.midScale + 11, z * GROUND_LAYERS.midScale - 5, seed ^ 0x1234, 2) - 0.5) * GROUND_LAYERS.midPatch : 0;
      tmp.setRGB((1 + patch + lift + big * 0.75 + mid) * (1 - occ), (1 + patch + lift + big * 0.4 + mid * 0.5) * (1 - occ * 0.9), (1 + patch * 0.6 + lift - big * 0.5 - mid * 0.25) * (1 - occ * 0.6));
      c.multiply(tmp);
      if (steep > 0) c.lerp(rockColor, steep * 0.35);
      // 岩石周圍一圈苔（深綠）
      if (textured) {
        let moss = 0;
        for (const o of map.def.obstacles) {
          if (o.kind !== 'rock') continue;
          const d = Math.hypot(o.x - x, o.z - z) - o.r;
          if (d < GROUND_LAYERS.mossRing) moss = Math.max(moss, 1 - Math.max(0, d) / GROUND_LAYERS.mossRing);
        }
        if (moss > 0) c.lerp(tmp.set(GROUND_LAYERS.mossColor), moss * 0.55);
      }
      col[k * 3] = c.r * detailGain * tint.r;
      col[k * 3 + 1] = c.g * detailGain * tint.g;
      col[k * 3 + 2] = c.b * detailGain * tint.b;
      uv[k * 2] = x / amb.groundDetail.tile;
      uv[k * 2 + 1] = z / amb.groundDetail.tile;
      if (textured) {
        // 貼圖層的權重：周圍四格的地形種類平均（泥地 → 泥土、岩地 → 岩石、石地 → 石板、水底 → 泥土）＋陡處岩石＋零星的泥土斑塊＋參道
        let wd = 0;
        let ws = 0;
        let wr = 0;
        let m = 0;
        for (const [di, dj] of [[-1, -1], [0, -1], [-1, 0], [0, 0]] as const) {
          const ci = i + di;
          const cj = j + dj;
          if (ci < 0 || cj < 0 || ci >= map.cols || cj >= map.rows) continue;
          const t = TERRAIN_IDS[map.types[cj * map.cols + ci]];
          if (t === 'mud' || t === 'spring') wd += 1;
          else if (t === 'shallow' || t === 'deep') wd += WORLD_TEX.waterBed;
          else if (t === 'rock') wr += 1;
          else if (t === 'stone') ws += 1;
          m++;
        }
        wd /= m;
        ws /= m;
        // 懸崖（台地的邊）：石垣（石板層三向投影＝一塊塊的石頭），不是光滑的岩石
        wr = wr / m;
        const [rim, onRamp] = plateauRim(x, z);
        const cliff = rim ? steep : 0;
        // 丘的陡坡：零星的自然岩壁（雜訊決定哪裡露出岩石，其餘是草）
        const natural = rim ? 0 : steep * Math.min(1, Math.max(0, (fbm(x * 0.25, z * 0.25, seed ^ 0x6b, 2) - 0.42) * 4)) * 0.85;
        wr = Math.max(wr, natural);
        const P = WORLD_TEX.dirtPatch;
        const dpatch = fbm(x * P.scale + 7, z * P.scale - 3, seed ^ 0x77, 3);
        wd = Math.max(wd, Math.min(1, Math.max(0, (dpatch - P.from) / (P.to - P.from))) * P.max);
        // 小塊的踩禿處（A5：草地與泥土的過渡，一兩公尺大）
        const worn = fbm(x * P.wornScale - 13, z * P.wornScale + 21, seed ^ 0x5e, 2);
        wd = Math.max(wd, Math.min(1, Math.max(0, (worn - P.wornFrom) / 0.08)) * P.wornMax);
        const [sStone, sDirt] = sando(x, z);
        ws = Math.max(ws, sStone, cliff);
        const paddy = inPaddy(x, z) ? 1 : 0;
        const path = Math.max(pathW(x, z) * F.pathDirt, onRamp * F.pathDirt);
        wd = Math.max(wd, sDirt * 0.8, paddy, path) * (1 - sStone) * (1 - cliff) * (1 - natural);
        // 權重總和 ≤ 1（剩下的是草）：岩石優先（懸崖）、其次石板
        wr = Math.min(1, wr);
        ws = Math.min(ws, 1 - wr);
        wd = Math.min(wd, 1 - wr - ws);
        splat.set([wd, ws, wr, 0], k * 4);
        // 頂點色也跟著換：石板是石頭的灰、泥土斑塊與路邊是泥土色（不然石板會被草地的綠染成綠色）
        const lerpTo = (hex: string, w: number) => {
          if (w <= 0) return;
          tmp.set(hex);
          for (let q = 0; q < 3; q++) col[k * 3 + q] += (tmp.toArray()[q] * detailGain * [tint.r, tint.g, tint.b][q] * (1 + patch) - col[k * 3 + q]) * w;
        };
        lerpTo(WORLD_TEX.pathStone, sStone);
        lerpTo(WORLD_TEX.cliffStone, cliff);
        lerpTo(palette.terrain.rock, natural);
        if (paddy) {
          lerpTo(F.paddyColor, 0.9);
          glowArr[k] = F.waterGlow;
        }
        else lerpTo(palette.terrain.mud, Math.min(1, wd) * 0.75);
      }
    }
  }
  const idx = new Uint32Array(map.cols * map.rows * 6);
  let q = 0;
  for (let j = 0; j < map.rows; j++) {
    for (let i = 0; i < map.cols; i++) {
      const a = j * vc + i;
      idx.set([a, a + vc, a + 1, a + 1, a + vc, a + vc + 1], q);
      q += 6;
    }
  }
  const tg = track(new THREE.BufferGeometry());
  tg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  tg.setAttribute('color', new THREE.BufferAttribute(col, 3));
  tg.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  if (textured) tg.setAttribute('aSplat', new THREE.BufferAttribute(splat, 4));
  tg.setIndex(new THREE.BufferAttribute(idx, 1));
  tg.computeVertexNormals();
  // ── 外圍地面（docs/37 第 7 節 A1）：地圖邊界外一圈，和地形同一個網格（不多 draw call）；村落蓋在上面 ──
  const A = VILLAGE.apron;
  const half = map.def.size.w / 2;
  /** 遠景的山（A2：「外圍地面之外的暗色平地要有遠景」）：外圍地面的外半圈慢慢隆起成一圈山，霧裡看是剪影 */
  const mountain = (_x: number, _z: number, d: number) => {
    const t = Math.min(1, Math.max(0, (d - A.mountainFrom) / A.mountainRise));
    return t * t * (3 - 2 * t);
  };
  const mountainH = (x: number, z: number) => A.mountainHeight[0] + (A.mountainHeight[1] - A.mountainHeight[0]) * fbm(x * 0.018 + 5, z * 0.018 - 9, seed ^ 0x11, 3);
  /** 外圍地面的高度：邊界上等於地形邊緣的高度，往外慢慢回到 0，加一點起伏 */
  const apronY = (x: number, z: number) => {
    const cx = Math.max(-half + 0.01, Math.min(half - 0.01, x));
    const cz = Math.max(-half + 0.01, Math.min(half - 0.01, z));
    const d = Math.max(Math.abs(x), Math.abs(z)) - half;
    if (d < 0) return map.heightAt(x, z) - 0.08; // 邊界內側的一圈藏在地形下面，接縫不會露出縫隙
    const k = Math.min(1, d / 14);
    return map.heightAt(cx, cz) * (1 - k * k * (3 - 2 * k)) + (fbm(x * 0.05, z * 0.05, seed ^ 0x3c, 2) - 0.5) * 0.8 * k + mountain(x, z, d) * mountainH(x, z);
  };
  let apronGeo: THREE.BufferGeometry | null = null;
  if (textured) {
    const R = half + A.width;
    const n = Math.round((2 * R) / A.cell);
    const ap: number[] = [];
    const ac: number[] = [];
    const au: number[] = [];
    const as: number[] = [];
    const ai: number[] = [];
    const vid = new Map<number, number>();
    const grassC = new THREE.Color(palette.terrain.grass);
    const mudC = new THREE.Color(palette.terrain.mud);
    const mountC = new THREE.Color(theme.mountainColor);
    const vert = (i: number, j: number) => {
      const key = j * (n + 1) + i;
      const got = vid.get(key);
      if (got !== undefined) return got;
      const x = -R + i * A.cell;
      const z = -R + j * A.cell;
      const d = Math.max(Math.abs(x), Math.abs(z)) - half;
      const road = d >= A.road[0] && d <= A.road[1] ? A.roadDirt : 0;
      const patch = (fbm(x * 0.2, z * 0.2, seed, 2) - 0.5) * 0.18;
      const big = (fbm(x * 0.045 + 31, z * 0.045 - 17, seed ^ 0x9e37, 3) - 0.5) * GROUND_LAYERS.bigPatch;
      const mt = mountain(x, z, d);
      c.copy(grassC).lerp(mudC, road * 0.75).lerp(mountC, mt * 0.85);
      // 山上的樹林質感：一團一團的明暗（樹冠的感覺），只在山上
      if (mt > 0) c.multiplyScalar(1 + mt * (fbm(x * 0.16, z * 0.16, seed ^ 0x2f, 3) - 0.5) * 0.9);
      const g = detailGain;
      ap.push(x, apronY(x, z), z);
      ac.push(c.r * g * tint.r * (1 + patch + big * 0.75), c.g * g * tint.g * (1 + patch + big * 0.4), c.b * g * tint.b * (1 + patch * 0.6 - big * 0.5));
      au.push(x / amb.groundDetail.tile, z / amb.groundDetail.tile);
      as.push(road, 0, 0, 0);
      vid.set(key, ap.length / 3 - 1);
      return ap.length / 3 - 1;
    };
    for (let j = 0; j < n; j++) {
      for (let i = 0; i < n; i++) {
        const x0 = -R + i * A.cell;
        const z0 = -R + j * A.cell;
        // 完全在邊界內（往內超過一格）的格子不要（被地形蓋住）
        if (x0 >= -half + A.cell && x0 + A.cell <= half - A.cell && z0 >= -half + A.cell && z0 + A.cell <= half - A.cell) continue;
        const a = vert(i, j);
        const b2 = vert(i + 1, j);
        const c2 = vert(i, j + 1);
        const d2 = vert(i + 1, j + 1);
        ai.push(a, c2, b2, b2, c2, d2);
      }
    }
    apronGeo = new THREE.BufferGeometry();
    apronGeo.setAttribute('position', new THREE.Float32BufferAttribute(ap, 3));
    apronGeo.setAttribute('color', new THREE.Float32BufferAttribute(ac, 3));
    apronGeo.setAttribute('uv', new THREE.Float32BufferAttribute(au, 2));
    apronGeo.setAttribute('aSplat', new THREE.Float32BufferAttribute(as, 4));
    apronGeo.setIndex(ai);
    apronGeo.computeVertexNormals();
    ensureGlow(apronGeo);
    tg.setAttribute('aGlow', new THREE.BufferAttribute(glowArr, 1));
  }
  const terrainGeo = apronGeo ? track(mergeGeometries([tg, apronGeo], false)) : tg;
  apronGeo?.dispose();
  // 明度表（D110，docs/37 7.15）：地面中低明度、低飽和（敵人、玩家才是高飽和）——往自己的明度靠 terrainSat 倍；可以順便壓暗
  if (amb.terrainSat !== undefined || amb.terrainValue !== undefined) {
    const ca = terrainGeo.getAttribute('color') as THREE.BufferAttribute;
    const ks = amb.terrainSat ?? 1;
    const kv = amb.terrainValue ?? 1;
    for (let i = 0; i < ca.count; i++) {
      const r = ca.getX(i), g = ca.getY(i), b = ca.getZ(i);
      const l = 0.2126 * r + 0.7152 * g + 0.0722 * b;
      ca.setXYZ(i, (l + (r - l) * ks) * kv, (l + (g - l) * ks) * kv, (l + (b - l) * ks) * kv);
    }
  }
  const detailTex = detail && !textured ? groundDetailTexture(seed, amb.groundDetail.strength) : null;
  // 場景貼圖材質：地形、岩石、石燈籠、柵欄共用這一個（同一個著色器程式）
  const worldMat = trackM(worldMaterial());
  setGroundPool(amb.groundPool);
  const terrainMat = textured ? worldMat : trackM(softVertexColors(detailTex ? { map: detailTex } : {}));
  if (detailTex) texs.push(detailTex);
  const terrain = new THREE.Mesh(terrainGeo, terrainMat);
  terrain.userData.valueRole = 'ground'; // 明度表檢查（D110，devApi.roleMask）
  terrain.receiveShadow = true;
  group.add(terrain);

  // ── 地圖外的暗地：直式手機的視野看得到地圖盡頭，不能露出天空 ──
  const skirtGeo = track(new THREE.CircleGeometry(220, 48).rotateX(-Math.PI / 2));
  const skirt = new THREE.Mesh(skirtGeo, trackM(soft(palette.night.groundDark)));
  skirt.position.y = -0.8; // 要低於水池的最低處（約 -0.55），否則地形凹下去的地方會透出暗地，看起來像一塊塊深色斑
  group.add(skirt);

  // ── 水面：每個水域一片半透明圓 ──
  for (const z of map.def.zones) {
    if (z.type !== 'shallow' && z.type !== 'deep') continue;
    const geo = track(new THREE.CircleGeometry(z.r, 40));
    const m = trackM(
      new THREE.MeshStandardMaterial({
        color: z.type === 'deep' ? palette.water.deep : palette.water.shallow,
        transparent: true,
        opacity: z.type === 'deep' ? 0.6 : 0.34,
        roughness: 0.25,
        depthWrite: false,
      }),
    );
    const water = new THREE.Mesh(geo, m);
    water.rotation.x = -Math.PI / 2;
    // 水面高度 = 池中心的地面高度 + 一點點（池塘不放在山上，所以周圍大致等高）
    const outer = Math.max(...map.def.zones.filter((o) => o.x === z.x && o.z === z.z).map((o) => o.r));
    water.position.set(z.x, map.heightAt(z.x + outer, z.z) + 0.04 + (z.type === 'deep' ? 0.01 : 0), z.z);
    water.renderOrder = 1;
    group.add(water);
  }

  // ── 障礙：岩石（鵝卵石）與石燈籠（docs/37：按區塊合併成少數幾個網格，岩石、石燈籠用場景貼圖材質）──
  const rng = new Rng(seed ^ 0x51ed);
  const lampMat = trackM(glow(palette.fire.torch, 2.2));
  const rockMat = textured ? worldMat : trackM(soft(palette.terrain.rock));
  const stoneMat = textured ? worldMat : trackM(soft(palette.terrain.stone));
  // 每一筆：已經轉到世界座標的幾何、用哪個材質、屬於哪一類（換 Blender 版時整類換掉）
  type Piece = { geo: THREE.BufferGeometry; mat: THREE.Material; kind: 'rock' | 'lantern' | 'decor' | 'village' | 'ground' | 'edge'; x: number; z: number };
  let pieces: Piece[] = [];
  const m4 = new THREE.Matrix4();
  const place = (g: THREE.BufferGeometry, mat: THREE.Material, kind: Piece['kind'], x: number, y: number, z: number, yaw = 0, sx = 1, sy = 1, sz = 1, color?: string, layer?: number) => {
    const out = (g.index ? g.toNonIndexed() : g.clone()).applyMatrix4(m4.compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw), new THREE.Vector3(sx, sy, sz)));
    if (out.getAttribute('uv')) out.deleteAttribute('uv');
    if (textured && mat === worldMat) {
      if (!out.getAttribute('aSplat')) setSplat(out, [0, 0, 0, 0]);
      ensureGlow(out);
    }
    if (color) setColor(out, color, textured ? 1 / LAYER_MEAN : 1);
    if (layer !== undefined) {
      const w: [number, number, number, number] = [0, 0, 0, 0];
      w[layer] = 1;
      setSplat(out, w);
    }
    pieces.push({ geo: out, mat, kind, x, z });
  };
  const lanternSpots: { x: number; y: number; z: number; s: number; yaw: number }[] = [];
  const rockSpots: { x: number; y: number; z: number; r: number; yaw: number }[] = [];
  for (const o of map.def.obstacles) {
    const y = map.heightAt(o.x, o.z);
    if (o.kind === 'rock') {
      const g = pebble(o.r * 1.15, rng, 0.14, 12);
      const yaw = rng.range(0, Math.PI * 2);
      rockSpots.push({ x: o.x, y, z: o.z, r: o.r, yaw });
      place(g, rockMat, 'rock', o.x, y + o.r * 0.55, o.z, yaw, 1, 0.8, 1, palette.terrain.rock, SPLAT.rock);
      g.dispose();
    } else {
      lanternSpots.push({ x: o.x, y, z: o.z, s: Math.max(0.8, o.r / 0.6), yaw: rng.range(0, Math.PI * 2) });
    }
  }
  // 程式建的石燈籠（Blender 版載好之前、或開發版沒帶 ?model=blender）：底座、柱、燈室（發光）、笠。
  // 合併成區塊後整塊一起畫（看不到的那幾座也算三角形），所以分段數比以前少（p1 的三角形預算）
  const codeLantern = (() => {
    const parts: THREE.BufferGeometry[] = [];
    const add = (g: THREE.BufferGeometry, y: number, flip = false) => {
      if (flip) g.rotateX(Math.PI);
      g.translate(0, y, 0);
      parts.push(g.index ? g.toNonIndexed() : g);
    };
    add(roundedCylinder(0.34, 0.4, 0.18, 0.05, 12), 0);
    add(roundedCylinder(0.13, 0.15, 0.7, 0.04, 10), 0.18);
    add(roundedCylinder(0.0, 0.46, 0.2, 0.08, 12), 1.42, true);
    add(ball(0.09, 10, 6), 1.5);
    for (const p of parts) if (p.getAttribute('uv')) p.deleteAttribute('uv');
    const stone = mergeGeometries(parts, false);
    const box = roundedCylinder(0.26, 0.26, 0.34, 0.07, 12).translate(0, 0.88, 0);
    parts.forEach((p) => p.dispose());
    return { stone, glow: box };
  })();
  /** 把一件道具的頂點色乘上 k（明度表：外圈道具比地面暗一階；aGlow 發光的部分不動） */
  const dimPiece = (p: Piece, k: number) => {
    const c = p.geo.getAttribute('color') as THREE.BufferAttribute | undefined;
    if (!c) return;
    const gl = p.geo.getAttribute('aGlow') as THREE.BufferAttribute | undefined;
    for (let i = 0; i < c.count; i++) {
      if (gl && gl.getX(i) > 0.5) continue;
      c.setXYZ(i, c.getX(i) * k, c.getY(i) * k, c.getZ(i) * k);
    }
    c.needsUpdate = true;
  };
  const lightSpots: { x: number; y: number; z: number; s: number }[] = [];
  const addLanterns = (stone: THREE.BufferGeometry, glowGeo: THREE.BufferGeometry, fromModel: boolean) => {
    const spots = fromModel ? [...lanternSpots, ...SANDO.lanterns.map((l) => ({ x: sx0 + l.x, y: map.heightAt(sx0 + l.x, sz0 + l.z), z: sz0 + l.z, s: 1, yaw: 0 }))] : lanternSpots;
    lightSpots.length = 0;
    for (const l of spots) lightSpots.push({ x: l.x, y: l.y, z: l.z, s: l.s });
    for (const l of spots) {
      place(stone, stoneMat, 'lantern', l.x, l.y, l.z, l.yaw, l.s, l.s, l.s, fromModel ? undefined : palette.terrain.stone, fromModel ? undefined : SPLAT.rock);
      place(glowGeo, lampMat, 'lantern', l.x, l.y, l.z, l.yaw, l.s, l.s, l.s);
      if (fromModel) contactShadows.push({ x: l.x, z: l.z, r: CONTACT_SHADOW.lanternR * l.s, k: CONTACT_SHADOW.strength });
    }
  };
  addLanterns(codeLantern.stone, codeLantern.glow, false);
  codeLantern.stone.dispose();
  codeLantern.glow.dispose();
  // 稻田的田埂（docs/37 第 7 節 A2）：外框＋格與格之間，低低的長條（沒有碰撞，走得過去）
  if (textured) {
    const RG = F.ridge;
    const riceGeo = new THREE.ConeGeometry(F.rice.width, F.rice.height, 4, 1, true).translate(0, F.rice.height / 2, 0);
    for (const p of paddies) {
      const lines: [number, number, number, number][] = [];
      for (let i = 0; i <= p.nx; i++) {
        const x = p.x - p.w / 2 + (p.w * i) / p.nx;
        lines.push([x, p.z - p.d / 2, x, p.z + p.d / 2]);
      }
      for (let j = 0; j <= p.nz; j++) {
        const z = p.z - p.d / 2 + (p.d * j) / p.nz;
        lines.push([p.x - p.w / 2, z, p.x + p.w / 2, z]);
      }
      // 秧苗：每一格裡幾排細細的綠色長條（遠看是一排排的稻子；沒有碰撞）
      const RC = F.rice;
      const cw = p.w / p.nx;
      const cd = p.d / p.nz;
      for (let i = 0; i < p.nx; i++) {
        for (let j = 0; j < p.nz; j++) {
          for (let r = 0; r < RC.rows; r++) {
            // 一株一株（A4）：每株是一個細的四角錐（4 個三角形），沿著一排每 RC.gap 公尺一株
            const rz = p.z - p.d / 2 + cd * j + ((r + 0.5) / RC.rows) * cd;
            const n = Math.max(1, Math.floor((cw - 0.8) / RC.gap));
            for (let q2 = 0; q2 < n; q2++) {
              const rx = p.x - p.w / 2 + cw * i + 0.4 + (q2 + 0.5) * ((cw - 0.8) / n);
              place(riceGeo, worldMat, textured ? 'ground' : 'decor', rx, map.heightAt(rx, rz), rz, (q2 * 1.7) % 3, 1, 1, 1, RC.color, undefined);
            }
          }
        }
      }
      for (const [ax, az, bx, bz] of lines) {
        const len = Math.hypot(bx - ax, bz - az);
        // 分段跟著地面高度（田不一定完全平）
        const nseg = Math.max(1, Math.round(len / 3));
        for (let k = 0; k < nseg; k++) {
          const t0 = k / nseg;
          const t1 = (k + 1) / nseg;
          const mx = ax + (bx - ax) * (t0 + t1) / 2;
          const mz = az + (bz - az) * (t0 + t1) / 2;
          const g = new THREE.BoxGeometry(len / nseg + RG.width, RG.height * 2, RG.width);
          place(g, worldMat, textured ? 'ground' : 'decor', mx, map.heightAt(mx, mz), mz, Math.atan2(-(bz - az), bx - ax), 1, 1, 1, RG.color, undefined);
          g.dispose();
        }
      }
    }
    riceGeo.dispose();
  }

  // 區塊：WORLD_TEX.chunk 公尺見方一格，同一格、同一個材質的全部合併成一個網格（保留視錐剔除；draw call = 看得到的格數）
  const chunkGroup = new THREE.Group();
  group.add(chunkGroup);
  let chunkGeos: THREE.BufferGeometry[] = [];
  /**
   * 貼地的小東西（A5：小道具、秧苗、田埂）合併進地形網格：地形本來就整張一次畫完、不投影子，
   * 放進區塊的話每一塊的包圍球都變成整格大，看得到的區塊與陰影那一輪都變多（實測手機直式 draw call 52 → 56）。
   */
  let terrainMerged: THREE.BufferGeometry | null = null;
  /**
   * 接地陰影（A7）：矮小道具併進地形網格後沒有影子——改成把一圈柔和的暗色烘進地形頂點色（不加 draw call、不加著色器）。
   * 影子往背光那一側偏一點（月光方位 lightAzimuth），範圍 = 道具半徑 + 一圈漸淡。
   */
  const contactShadows: { x: number; z: number; r: number; k: number }[] = [];
  const terrainColAttr = terrainGeo.getAttribute('color') as THREE.BufferAttribute;
  const baseTerrainCol = Float32Array.from(terrainColAttr.array as ArrayLike<number>);
  const bakeContactShadows = () => {
    const arr = terrainColAttr.array as Float32Array;
    arr.set(baseTerrainCol);
    const CS = CONTACT_SHADOW;
    const laz = amb.sky.lightAzimuth * (Math.PI / 180);
    const ox = -Math.sin(laz) * CS.offset;
    const oz = -Math.cos(laz) * CS.offset;
    const vc = map.cols + 1;
    for (const s of contactShadows) {
      const cx = s.x + ox * s.r;
      const cz = s.z + oz * s.r;
      const reach = s.r + CS.fade;
      const i0 = Math.max(0, Math.floor((cx - reach - map.minX) / map.cell));
      const i1 = Math.min(map.cols, Math.ceil((cx + reach - map.minX) / map.cell));
      const j0 = Math.max(0, Math.floor((cz - reach - map.minZ) / map.cell));
      const j1 = Math.min(map.rows, Math.ceil((cz + reach - map.minZ) / map.cell));
      for (let j = j0; j <= j1; j++) {
        for (let i = i0; i <= i1; i++) {
          const d = Math.hypot(map.minX + i * map.cell - cx, map.minZ + j * map.cell - cz);
          const t = Math.min(1, Math.max(0, (d - s.r * CS.core) / (reach - s.r * CS.core)));
          const dark = s.k * (1 - t * t * (3 - 2 * t));
          if (dark <= 0) continue;
          const k = (j * vc + i) * 3;
          const m = 1 - dark;
          arr[k] *= m;
          arr[k + 1] *= m;
          arr[k + 2] *= m;
        }
      }
    }
    terrainColAttr.needsUpdate = true;
  };
  const rebuildTerrain = () => {
    bakeContactShadows();
    const ground = pieces.filter((p) => p.kind === 'ground');
    terrainMerged?.dispose();
    terrainMerged = null;
    if (ground.length && terrainMat === worldMat) {
      const parts = ground.map((p) => {
        const g = p.geo;
        const n = g.getAttribute('position').count;
        if (!g.getAttribute('uv')) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
        if (!g.index) g.setIndex(Array.from({ length: n }, (_, i) => i));
        return g;
      });
      terrainMerged = mergeGeometries([terrainGeo, ...parts], false);
    }
    terrain.geometry = terrainMerged ?? terrainGeo;
  };
  const rebuildChunks = () => {
    for (const g of chunkGeos) g.dispose();
    chunkGeos = [];
    chunkGroup.clear();
    rebuildTerrain();
    const cells = new Map<string, Piece[]>();
    const C = WORLD_TEX.chunk;
    for (const p of pieces) {
      if (p.kind === 'ground') continue;
      // 地圖外的村落：自己一組大區塊（VILLAGE.chunk 公尺見方）、不投影子——和邊緣區塊合併的話，整塊（含遠處的村落）都會進陰影那一輪，三角形多一倍
      // 外圈（D110 ④）和村落同一組大區塊：自己一組 30 公尺小區塊時，橫式鏡頭看得到地圖邊緣、多了 5 次 draw call（p1 抓到的）。
      // 併進村落區塊仍會把區塊的包圍球往內撐大：p1「帶滿技法」那三列 +1（54→55），手機直式預設 79 不變（docs/37 7.15）
      const v = p.kind === 'village' || p.kind === 'edge';
      const CC = v ? VILLAGE.chunk : C;
      const key = `${v ? 'v' : ''}${Math.floor(p.x / CC)},${Math.floor(p.z / CC)},${p.mat.uuid}`;
      (cells.get(key) ?? cells.set(key, []).get(key)!).push(p);
    }
    for (const list of cells.values()) {
      const geo = mergeGeometries(list.map((p) => p.geo), false);
      if (!geo) continue;
      geo.computeBoundingSphere();
      chunkGeos.push(geo);
      const isGlow = list[0].mat === lampMat;
      const cm = mesh(geo, list[0].mat, !isGlow && list[0].kind !== 'village' && list[0].kind !== 'edge', !isGlow);
      if (!isGlow && (list[0].kind === 'village' || list[0].kind === 'edge')) cm.userData.valueRole = 'outer'; // 明度表檢查（D110）
      chunkGroup.add(cm);
    }
  };
  rebuildChunks();

  /**
   * 村落（docs/37 第 7 節 A1→A2）：地圖外圈 3～4 個聚落（每個 5～8 棟＋柵欄、水井、米俵、樹叢圍著），聚落之間是竹林／松林帶；
   * 全部在邊界外（玩家走不到，沒有碰撞）。另外：戰鬥區邊緣一圈內側的樹（原本球狀樹的位置）換成松、櫻花、竹叢（同樣沒有碰撞，和以前一樣）。
   */
  const placeVillage = (geo: Record<string, THREE.BufferGeometry>, touch: boolean) => {
    const vr = new Rng(seed ^ 0x7a11);
    const V = { ...VILLAGE, ...theme.village };
    const pick = (w: Record<string, number>) => {
      const tot = Object.values(w).reduce((a, b) => a + b, 0);
      let r = vr.next() * tot;
      for (const [k, v] of Object.entries(w)) if ((r -= v) <= 0) return k;
      return Object.keys(w)[0];
    };
    const put = (kind: string, x: number, z: number, yaw: number, s = 1, kindOf: 'village' | 'decor' | 'edge' = 'village', y?: number) => {
      const g = geo[kind];
      if (!g) return;
      place(g, worldMat, kindOf, x, y ?? apronY(x, z), z, yaw, s, s, s);
      // 明度表（D110）：地圖外的村落、林帶、外圈都是「外圈道具」→ 比地面暗一階；戰鬥區內的 decor 不壓
      if (kindOf !== 'decor') dimPiece(pieces[pieces.length - 1], kindOf === 'edge' ? VILLAGE.edge.dim : VILLAGE.dim);
    };
    /** 方形環上的點：角度 θ、離中心 D（取 max(|x|,|z|) = D） */
    const ring = (th: number, D: number): [number, number] => {
      const cx = Math.cos(th);
      const cz = Math.sin(th);
      const k = D / Math.max(Math.abs(cx), Math.abs(cz));
      return [cx * k, cz * k];
    };
    const outside = (x: number, z: number, m: number) => Math.max(Math.abs(x), Math.abs(z)) >= half + m;
    const facing = (x: number, z: number) => Math.atan2(-x, -z);
    const scale = touch ? V.touchScale : 1;
    // 聚落
    const base = vr.range(0, Math.PI * 2);
    const centers: [number, number][] = [];
    let shrineDone = false;
    for (let c2 = 0; c2 < V.clusters; c2++) {
      if (theme.shrinePerCluster) shrineDone = false;
      const [cx, cz] = ring(base + (c2 * Math.PI * 2) / V.clusters + vr.range(-0.25, 0.25), V.clusterDist);
      centers.push([cx, cz]);
      const want = vr.int(V.houses[0], V.houses[1]);
      const placed: [number, number][] = [];
      let well = false;
      for (let t = 0; t < 80 && placed.length < want; t++) {
        const a = vr.range(0, Math.PI * 2);
        const r = Math.sqrt(vr.next()) * V.clusterR;
        const x = cx + Math.cos(a) * r;
        const z = cz + Math.sin(a) * r;
        if (!outside(x, z, V.roadClear) || placed.some(([px, pz]) => Math.hypot(px - x, pz - z) < V.spacing)) continue;
        placed.push([x, z]);
        let kind = pick(V.weights);
        if (kind === 'hokora') kind = shrineDone ? 'minka' : ((shrineDone = true), 'hokora');
        if (kind === 'well') kind = well ? 'machiya' : ((well = true), 'well');
        put(kind, x, z, facing(x, z) + vr.range(-0.3, 0.3));
        if ((kind === 'minka' || kind === 'machiya' || kind === 'kura') && vr.next() < V.tawara) {
          const yaw = facing(x, z);
          put('tawara', x + Math.cos(yaw) * 4.2 + Math.sin(yaw) * 2, z - Math.sin(yaw) * 4.2 + Math.cos(yaw) * 2, yaw + vr.range(-0.5, 0.5));
        }
      }
      // 聚落外圍的柵欄（幾段，沿著圓的切線）
      const fr0 = vr.range(0, Math.PI * 2);
      for (let k = 0; k < V.fences; k++) {
        const ph = fr0 + (k / V.fences) * Math.PI * 1.6;
        const x = cx + Math.cos(ph) * (V.clusterR + 3.5);
        const z = cz + Math.sin(ph) * (V.clusterR + 3.5);
        if (!outside(x, z, V.roadClear - 1)) continue;
        put('fence', x, z, Math.atan2(-Math.cos(ph), -Math.sin(ph)));
      }
      // 圍著聚落的樹叢
      for (let k = 0; k < Math.round(V.clusterTrees * scale); k++) {
        const a = vr.range(0, Math.PI * 2);
        const r = V.clusterR + vr.range(4, 10);
        const x = cx + Math.cos(a) * r;
        const z = cz + Math.sin(a) * r;
        if (!outside(x, z, V.roadClear)) continue;
        put(pick(V.treeKinds), x, z, vr.range(0, Math.PI * 2), vr.range(1.0, 1.5));
      }
    }
    // 神社主題（A4）：地圖外一側，從邊界往外一條參道：一排鳥居、兩側石燈籠、盡頭是拜殿，旁邊一棵神木
    const SC = theme.shrineComplex;
    if (SC) {
      const sides = [[0, -1], [0, 1], [-1, 0], [1, 0]];
      // 選離聚落最遠的那一邊
      let best = sides[0];
      let bestD = -1;
      for (const sd of sides) {
        const px = sd[0] * (half + 20);
        const pz = sd[1] * (half + 20);
        const dmin = Math.min(...centers.map(([cx, cz]) => Math.hypot(cx - px, cz - pz)));
        if (dmin > bestD) [best, bestD] = [sd, dmin];
      }
      const [nx, nz] = best;
      const tx = -nz;
      const tz = nx;
      const yawIn = Math.atan2(-nx, -nz); // 正面朝地圖
      const at = (d: number, side = 0): [number, number] => [nx * d + tx * side, nz * d + tz * side];
      for (let k = 0; k < SC.torii; k++) {
        const [x, z] = at(half + SC.from + k * SC.spacing);
        put('torii_w', x, z, yawIn + Math.PI / 2 * 0);
        if (k % SC.lanternEvery === 0) for (const sd of [-2.6, 2.6]) put('tourou', ...at(half + SC.from + k * SC.spacing + SC.spacing / 2, sd), yawIn);
      }
      const end = half + SC.from + SC.torii * SC.spacing + 4;
      put('haiden', ...at(end + 2.5), yawIn);
      put('shinboku', ...at(end - 1, 9), 0);
      for (const sd of [-6.5, 6.5]) put('ishigaki', ...at(end - 4, sd), yawIn + Math.PI / 2);
      centers.push(at(end));
    }
    // 聚落之間的林帶（竹林、松林為主）＋路邊幾段石垣
    for (let k = 0; k < Math.round(V.forest * scale); k++) {
      const th = vr.range(0, Math.PI * 2);
      const [x, z] = ring(th, half + vr.range(V.forestBand[0], V.forestBand[1]));
      if (centers.some(([cx, cz]) => Math.hypot(cx - x, cz - z) < V.clusterR + 7)) continue;
      put(pick(V.forestKinds), x, z, vr.range(0, Math.PI * 2), vr.range(1.0, 1.6));
    }
    for (let k = 0; k < V.walls; k++) {
      const th = vr.range(0, Math.PI * 2);
      const [x, z] = ring(th, half + 5.5);
      if (centers.some(([cx, cz]) => Math.hypot(cx - x, cz - z) < V.clusterR + 4)) continue;
      // 石垣沿著路：長邊和最近的地圖邊平行
      const yaw = Math.abs(x) > Math.abs(z) ? Math.PI / 2 : 0;
      put('ishigaki', x, z, yaw);
    }
    // 戰鬥區外圈（D110 ④）：邊界外一圈密一點的林緣，頂點色壓暗一階（明度表：地面 > 外圈道具）
    const E = VILLAGE.edge;
    const edgeSpots: [number, number][] = [];
    for (let k = 0, made = 0; k < E.count * 6 && made < Math.round(E.count * scale); k++) {
      const th = vr.range(0, Math.PI * 2);
      const [x, z] = ring(th, half + vr.range(E.band[0], E.band[1]));
      if (centers.some(([cx, cz]) => Math.hypot(cx - x, cz - z) < V.clusterR + 2)) continue;
      if (edgeSpots.some(([px, pz]) => Math.hypot(px - x, pz - z) < E.spacing)) continue;
      edgeSpots.push([x, z]);
      const kind = pick(E.kinds);
      put(kind, x, z, kind === 'ishigaki' || kind === 'takegaki_s' ? (Math.abs(x) > Math.abs(z) ? Math.PI / 2 : 0) : vr.range(0, Math.PI * 2), vr.range(E.scale[0], E.scale[1]), 'edge');
      made++;
    }
    // 戰鬥區邊緣內側的樹（以前球狀樹在地圖內的那一圈）：避開障礙、水池、台地、稻田、參道、陡處
    for (let k = 0, made = 0; k < 200 && made < Math.round(V.innerTrees * scale); k++) {
      const th = vr.range(0, Math.PI * 2);
      const [x, z] = ring(th, half - vr.range(V.innerBand[0], V.innerBand[1]));
      if (nearObstacle(x, z, 2) || nearZone(x, z, 2) || nearPlateau(x, z, 0) || inPaddy(x, z) || nearSando(x, z, 2)) continue;
      const h0 = map.heightAt(x, z);
      if (Math.abs(map.heightAt(x + 1.5, z) - h0) + Math.abs(map.heightAt(x, z + 1.5) - h0) > 0.8) continue;
      put(pick(V.treeKinds), x, z, vr.range(0, Math.PI * 2), vr.range(0.9, 1.3), 'village', h0 - 0.05); // 不投影子（和村落同一組區塊）：三角形預算
      made++;
    }
  };

  /**
   * 戰鬥區的矮小道具（docs/37 第 7 節 A5）：地藏、小祠、道標石、竹籬片段、石子堆、落葉，均勻撒在戰鬥區（跟隨鏡頭的畫面裡看得到兩三個）。
   * 很矮（≤ 0.9 公尺）、沒有碰撞（不擋敵人走路）；避開障礙、水池、稻田、參道、台地邊緣、陡處、出生點。
   */
  const placeGroundProps = (geo: Record<string, THREE.BufferGeometry>) => {
    const gr = new Rng(seed ^ 0x6a5d);
    const counts = { ...GROUND_PROPS.counts, ...(theme.groundProps ?? {}) } as Record<string, number>;
    const placed: [number, number][] = [];
    for (const [kind, n] of Object.entries(counts)) {
      const g = geo[kind];
      if (!g) continue;
      const big = GROUND_PROPS.big.includes(kind);
      for (let t = 0, made = 0; t < n * 30 && made < n; t++) {
        const x = gr.range(-half + 3, half - 3);
        const z = gr.range(-half + 3, half - 3);
        if (Math.hypot(x - sx0, z - sz0) < GROUND_PROPS.awayFromStart) continue;
        if (nearObstacle(x, z, 1.2) || nearZone(x, z, 1) || inPaddy(x, z) || nearSando(x, z, 1)) continue;
        if (plateaus.some((o) => Math.abs(Math.hypot(o.x - x, o.z - z) - o.r) < 2.5)) continue;
        const h0 = map.heightAt(x, z);
        if (Math.abs(map.heightAt(x + 0.8, z) - h0) + Math.abs(map.heightAt(x, z + 0.8) - h0) > 0.35) continue;
        // 大一點的（地藏、小祠、道標石、竹籬）彼此離遠一點，平均分布
        if (big && placed.some(([px, pz]) => Math.hypot(px - x, pz - z) < GROUND_PROPS.spacing)) continue;
        if (big) placed.push([x, z]);
        const sc = GROUND_PROPS.scale[kind] ?? 1;
        place(g, worldMat, 'ground', x, h0 - 0.02, z, gr.range(0, Math.PI * 2), sc, sc, sc);
        g.computeBoundingBox();
        const bb = g.boundingBox!;
        const rr = (Math.max(bb.max.x - bb.min.x, bb.max.z - bb.min.z) / 2) * sc;
        const CS = CONTACT_SHADOW;
        contactShadows.push({ x, z, r: Math.max(CS.minR, rr), k: big ? CS.strength : CS.strength * CS.smallK });
        made++;
      }
    }
  };

  /** 岩石換成有稜角的岩塊（docs/37 第 7 節 A2）：位置、半徑（碰撞）不變，只換外觀 */
  const replaceRocks = (iwa: THREE.BufferGeometry[]) => {
    for (const p of pieces) if (p.kind === 'rock') p.geo.dispose();
    pieces = pieces.filter((p) => p.kind !== 'rock');
    rockSpots.forEach((r, i) => place(iwa[i % iwa.length], worldMat, 'rock', r.x, r.y - r.r * 0.08, r.z, r.yaw, r.r * 1.05, r.r * 0.95, r.r * 1.05));
  };

  return {
    group,
    lightSpots,
    upgradeProps({ lanternStone, lanternGlow, fence, village }, touch = false) {
      if (!textured) return;
      if (village) {
        placeVillage({ ...village, fence }, touch);
        const iwa = ['iwa0', 'iwa1', 'iwa2'].map((k) => village[k]).filter(Boolean);
        if (iwa.length) replaceRocks(iwa);
        placeGroundProps(village);
      }
      for (const p of pieces) if (p.kind === 'lantern') p.geo.dispose();
      pieces = pieces.filter((p) => p.kind !== 'lantern');
      addLanterns(lanternStone, lanternGlow, true);
      for (const f of SANDO.fences) {
        const x = sx0 + f.x;
        const z = sz0 + f.z;
        place(fence, worldMat, 'decor', x, map.heightAt(x, z), z, Math.PI / 2);
      }
      rebuildChunks();
    },
    chunkMeshes: () => chunkGroup.children.length,
    dispose() {
      for (const p of pieces) p.geo.dispose();
      for (const g of chunkGeos) g.dispose();
      terrainMerged?.dispose();
      for (const g of geos) g.dispose();
      for (const m of mats) m.dispose();
      for (const t of texs) t.dispose();
      group.removeFromParent();
    },
  };
}
