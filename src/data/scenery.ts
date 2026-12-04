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
  /** 村落自己的合併區塊（公尺見方）：大一點，看得到的塊數少（draw call） */
  chunk: 60,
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
  paddyColor: '#4f5a3c',
  ridge: { width: 0.32, height: 0.14, color: '#5f7a4a' },
  pathWidth: 1.3,
  pathDirt: 0.75,
  /** 小徑彎曲的幅度（公尺） */
  pathWander: 9,
} as const;
