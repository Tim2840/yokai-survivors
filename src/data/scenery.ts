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
  apron: { width: 40, cell: 4, road: [1.2, 4.2] as [number, number], roadDirt: 0.85 },
  span: 52,
  step: 11,
  dist: 68,
  jitter: 1.5,
  weights: { minka: 3, machiya: 3, kura: 1.4, well: 0.6, wall: 1.2, hokora: 0.5 } as Record<string, number>,
  /** 建築旁邊放米俵堆的機率 */
  tawara: 0.35,
  trees: 13,
  treeDist: [76, 92] as [number, number],
  treeKinds: { sakura: 0.35, pine: 0.4, bamboo: 0.25 } as Record<string, number>,
  touchScale: 0.7,
  /** 村落自己的合併區塊（公尺見方）：大一點，看得到的塊數少（draw call） */
  chunk: 60,
} as const;
