/**
 * 出生點旁的一小段街景（docs/37 第一批）：參道（石板路）穿過鳥居，兩側一對石燈籠、鳥居後面是木柵欄。
 * **純裝飾**：不影響玩法（石板只是地面的貼圖權重，不改地形種類；石燈籠與柵欄沒有碰撞，和鳥居一樣）。
 * 座標是相對出生點（公尺）；都在出生點的平地半徑（12 公尺）內，所以不會壓在山坡或台地上。
 */
export const SANDO = {
  /** 石板路：從 from 到 to 的一條直線，半寬 halfWidth，邊緣 edge 公尺內漸變成泥土（踩出來的路邊） */
  from: { x: 5, z: 2.5 },
  to: { x: 5, z: -11.5 },
  halfWidth: 1.05,
  edge: 0.9,
  torii: { x: 5, z: -6 },
  lanterns: [
    { x: 2.9, z: -2.6 },
    { x: 7.1, z: -2.6 },
  ],
  /** 木柵欄：每段 2 公尺、沿 z 方向擺（yaw 90°），在路的兩側 */
  fences: [
    { x: 3.1, z: -8.6 },
    { x: 3.1, z: -10.7 },
    { x: 6.9, z: -8.6 },
    { x: 6.9, z: -10.7 },
  ],
} as const;

/**
 * 古代日本的村落（docs/37 第 7 節 A1，D105）：**全部在地圖邊界外面**（玩家走不出地圖，所以不需要碰撞、不影響玩法），當作戰場四周的背景。
 * - apron：地圖外一圈「外圍地面」（和地形同一個網格，不多 draw call），寬 width 公尺、格距 cell；邊界外 road 公尺內是一條泥土路。
 * - 每一邊從 -span 到 +span 每 step 公尺一個位置，離中心 dist 公尺（± jitter），依 weights 抽一種（Rng 用地圖種子，可重現）。
 * - 樹在建築後面（離中心 treeDist），每邊 trees 棵（觸控裝置乘 touchScale）；種類比例 treeKinds。
 */
export const VILLAGE = {
  apron: { width: 72, cell: 5, road: [1.2, 4.2] as [number, number], roadDirt: 0.85, mountainFrom: 40, mountainRise: 26, mountainHeight: [8, 30] as [number, number], mountainColor: '#24402f' },
  /** 聚落（A2：使用者「太稀、像模型展示」→ 改成幾個聚在一起的村落） */
  clusters: 4,
  clusterDist: 74,
  clusterR: 12,
  houses: [5, 8] as [number, number],
  spacing: 7.2,
  /** 建築離地圖邊界至少幾公尺（中間是泥土路） */
  roadClear: 6,
  weights: { minka: 3, machiya: 3, kura: 1.4, well: 0.8, hokora: 0.6 } as Record<string, number>,
  tawara: 0.4,
  fences: 6,
  clusterTrees: 6,
  /** 聚落之間的林帶 */
  forest: 60,
  forestBand: [7, 34] as [number, number],
  forestKinds: { bamboo: 0.45, pine: 0.4, sakura: 0.15 } as Record<string, number>,
  walls: 8,
  /** 戰鬥區邊緣內側的樹（以前球狀樹在地圖內的位置；沒有碰撞，和以前一樣） */
  innerTrees: 10,
  innerBand: [1.5, 6] as [number, number],
  treeKinds: { sakura: 0.35, pine: 0.4, bamboo: 0.25 } as Record<string, number>,
  touchScale: 0.7,
  /** 明度表（D110，docs/37 7.15）：村落、林帶、邊緣內側的樹的頂點色倍率（外圈道具比地面暗一階） */
  dim: 0.3,
  /** 村落自己的合併區塊（公尺見方）：大一點，看得到的塊數少（draw call） */
  chunk: 60,
  /**
   * 戰鬥區外圈（D110 ④）：邊界外 band 公尺內一圈密一點的竹叢、松、岩、竹籬，遊玩視角走到邊緣時看到的是一道林緣而不是空坡。
   * 明度表（docs/37 7.15）：外圈道具比地面再暗一階 → 頂點色乘 dim。和村落同一組大區塊、不投影子（draw call、三角形預算）。
   */
  edge: { count: 240, band: [0.8, 8] as [number, number], spacing: 2.2, dim: 0.3, scale: [0.85, 1.35] as [number, number], kinds: { bamboo_lo: 0.34, pine: 0.22, bamboo: 0.12, iwa0: 0.08, iwa1: 0.08, takegaki_s: 0.1, ishigaki: 0.06 } as Record<string, number> },
} as const;

/**
 * 戰鬥區內部的層次（docs/37 第 7 節 A2）：稻田（地面畫成濕泥＋低低的田埂，田埂沒有碰撞、高 0.14 公尺，走得過去）、小徑（出生點到台地坡腳與稻田）。
 * **純外觀**：地形種類、碰撞、要素位置、玩法數字都不變。稻田位置用地圖種子另外的 Rng 抽（不影響地圖生成）。
 */
export const FIELDS = {
  count: 4,
  tries: 600,
  size: [8, 13] as [number, number],
  awayFromStart: 15,
  maxSlope: 0.7,
  paddyColor: '#3f5658',
  /** 稻田的水面：發光頂點的強度（不加光源、不加 draw call；夜空映在水上的感覺） */
  waterGlow: 0.16,
  /** 秧苗：每格幾排、排的寬與高 */
  rice: { rows: 3, gap: 0.5, width: 0.07, height: 0.3, color: '#6fa04e' },
  /** 台地坡道上的兩條車轍（離中線 offset × 坡道寬、寬 width 公尺） */
  rut: { offset: 0.2, width: 0.55 },
  ridge: { width: 0.32, height: 0.14, color: '#5f7a4a' },
  pathWidth: 1.3,
  pathDirt: 0.75,
  /** 小徑彎曲的幅度（公尺） */
  pathWander: 9,
} as const;

/**
 * 每張地圖一個主題（docs/37 第 7 節 A3）：同一套建築與植物，換聚落的組成、植物比例、稻田數量。
 * 一局的第 1、3、5… 關是「村落」，第 2、4… 關是「竹林山道」（themeForStage）。只換外觀，不碰玩法。
 */
export interface MapTheme {
  id: string;
  /** 蓋掉 VILLAGE 的欄位 */
  village: Partial<{ clusters: number; houses: [number, number]; weights: Record<string, number>; forest: number; forestKinds: Record<string, number>; treeKinds: Record<string, number>; innerTrees: number; walls: number; clusterTrees: number }>;
  /** 每個聚落都可以有一座小社殿（竹林山道：參拜路上的小村） */
  shrinePerCluster: boolean;
  /** 神社主題：地圖外一側一座神社（參道上一排鳥居、兩側石燈籠、拜殿、神木） */
  shrineComplex?: { torii: number; spacing: number; lanternEvery: number; from: number };
  /** 戰鬥區小道具的數量（蓋掉 GROUND_PROPS.counts） */
  groundProps?: Record<string, number>;
  fields: number;
  mountainColor: string;
}
export const MAP_THEMES: Record<string, MapTheme> = {
  village: { id: 'village', village: {}, shrinePerCluster: false, fields: 4, mountainColor: '#24402f' },
  bambooPath: {
    id: 'bambooPath',
    village: {
      clusters: 3,
      houses: [3, 5],
      weights: { minka: 1.6, machiya: 0.8, kura: 0.5, well: 0.5, hokora: 1.6 },
      // 竹林要密（A4）：林帶大多用便宜版竹叢（104 三角形，原版 290），棵數多一倍
      forest: 170,
      forestKinds: { bamboo_lo: 0.7, bamboo: 0.08, pine: 0.18, sakura: 0.04 },
      treeKinds: { bamboo: 0.6, pine: 0.3, sakura: 0.1 },
      innerTrees: 14,
      walls: 14,
      clusterTrees: 7,
    },
    groundProps: { takegaki_s: 24, jizo: 8, hokora_s: 5, ochiba: 50 },
    shrinePerCluster: true,
    fields: 1,
    mountainColor: '#1e3a30',
  },
};
MAP_THEMES.shrine = {
  id: 'shrine',
  village: {
    clusters: 2,
    houses: [3, 5],
    weights: { minka: 1.2, machiya: 1.6, kura: 0.6, well: 0.5 },
    forest: 90,
    forestKinds: { pine: 0.55, sakura: 0.3, bamboo_lo: 0.15 },
    treeKinds: { sakura: 0.45, pine: 0.45, bamboo: 0.1 },
    innerTrees: 12,
    walls: 10,
    clusterTrees: 5,
  },
  shrinePerCluster: false,
  shrineComplex: { torii: 5, spacing: 4.5, lanternEvery: 2, from: 4 },
  groundProps: { jizo: 20, hokora_s: 12, michishirube: 10, takegaki_s: 6 },
  fields: 2,
  mountainColor: '#21402f',
};

/** 一局裡輪流：村落 → 竹林山道 → 神社 → 村落…（A4 起三種） */
const THEME_ORDER = ['village', 'bambooPath', 'shrine'];
export function themeForStage(stageIndex: number): MapTheme {
  return MAP_THEMES[THEME_ORDER[((stageIndex % THEME_ORDER.length) + THEME_ORDER.length) % THEME_ORDER.length]];
}

/**
 * 戰鬥區的矮小道具（docs/37 第 7 節 A5；主題可以改數量）：沒有碰撞、不影響玩法。
 * 數量的估算：手機直式跟隨鏡頭一個畫面約 14×24 公尺 ≈ 戰鬥區的 1/40，大一點的道具約 60 個 → 每個畫面平均 1.5 個，加上石子堆與落葉約 3 個。
 */
/** 接地陰影（A7）：烘進地形頂點色的暗圈。強度 = 變暗的比例；核心 = 全暗的半徑倍率；漸淡 = 往外多少公尺淡掉；偏移 = 往背光側偏的半徑倍率 */
export const CONTACT_SHADOW = { strength: 0.5, smallK: 0.7, core: 0.8, fade: 0.8, offset: 0.35, minR: 0.35, lanternR: 0.5 } as const;

export const GROUND_PROPS = {
  counts: { jizo: 16, hokora_s: 10, michishirube: 14, takegaki_s: 18, koishi: 45, ochiba: 45 } as Record<string, number>,
  /** 放大倍率（A5 第一次截圖：原尺寸在跟隨鏡頭下只有幾個像素） */
  scale: { jizo: 1.45, hokora_s: 1.4, michishirube: 1.4, takegaki_s: 1.25, koishi: 1.6, ochiba: 1.6 } as Record<string, number>,
  /** 會彼此保持距離的（其餘的石子、落葉可以靠在一起） */
  big: ['jizo', 'hokora_s', 'michishirube', 'takegaki_s'] as readonly string[],
  spacing: 6,
  /** 出生點附近留空（開局第一個畫面乾淨） */
  awayFromStart: 6,
} as const;
