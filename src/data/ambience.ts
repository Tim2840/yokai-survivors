/**
 * 場景氣氛（美術第一輪 A，docs/23）：每張地圖一組主題參數——天空與月、霧、環境光、地表細節、草叢、花、遠景樹、飄浮光點。
 * 全是資料：新地圖（竹林、水邊…）只要加一組；沒有對應的就用 highlands。數量是「整張地圖」的總數，手機用 mobileScale 打折。
 */
export interface AmbienceDef {
  sky: {
    /** 地平線、中段、頭頂（頂點色漸層）；地平線要和霧同色，地圖盡頭才接得起來 */
    horizon: string;
    mid: string;
    top: string;
    stars: { count: number; size: number; color: string };
    /** 月亮：方位角與仰角（度）、圓盤與光暈大小（天空球上的公尺） */
    moon: { azimuth: number; elevation: number; size: number; halo: number; color: string; light: number };
    /** 主光（月光／日光）真正照過來的方位角（度）。和月亮圓盤分開：預設鏡頭從 +z 看，光從鏡頭這一側來，角色的臉才不會背光（D72） */
    lightAzimuth: number;
    /** 雲帶（A7）：烘進天空球頂點色（不加 draw call）；強度 0 = 沒有 */
    clouds: { strength: number; tint: string };
    /** 月暈（A7）：月亮周圍的淡光與一圈暈環（半徑度數、強度、顏色）；強度 0 = 沒有 */
    moonRing: { radius: number; strength: number; tint: string };
  };
  fog: { color: string; near: number; far: number };
  /** 半球光（天空色／地面色）：補月光照不到的暗面，不增減光源數量 */
  hemi: { sky: string; ground: string; intensity: number };
  /** 地表細節貼圖：每張貼圖鋪幾公尺、強度（0 = 沒有）、葉片筆畫數與顏色範圍（亮度） */
  groundDetail: { tile: number; strength: number };
  tufts: { count: number; height: [number, number]; colors: readonly string[] };
  flowers: { clusters: number; perCluster: number; colors: readonly string[] };
  bushes: { count: number; colors: readonly string[] };
  trees: { count: number; canopy: readonly string[]; /** 紅葉的比例 */ autumn: number; autumnColors: readonly string[]; trunk: string };
  motes: { count: number; color: string; size: number; height: [number, number]; range: number };
  /** 手機（觸控裝置）的數量倍率 */
  mobileScale: number;
  /** 地形顏色的倍率（白天要更亮、更飽和；沒寫 = 不變） */
  terrainTint?: string;
  /** 明度表（D110）：地面顏色的飽和度倍率（往自己的明度靠；1 = 不變）與明度倍率。地面要中低明度、低飽和，敵人才跳出來 */
  terrainSat?: number;
  terrainValue?: number;
  /**
   * 玩家腳下的暖色光池（docs/37 第 7 節 A6）：只畫在地面材質（worldMaterial）上，不是真光源，角色不會被洗白。
   * radius = 全亮的半徑、fade = 往外漸冷的寬度（公尺）、strength = 加亮的幅度（乘在地面本身的顏色上）、color = 光的顏色。沒有就不畫（白天）。
   */
  groundPool?: { radius: number; fade: number; strength: number; color: string };
  /** 玩家身上那盞光的強度倍率（白天不需要那麼亮；沒寫 = 1） */
  playerLight?: number;
  /** 邊緣光強度倍率（look.rim × 這個；沒寫 = 1）：夜晚的月光邊緣光可以重一點 */
  rim?: number;
}

export const AMBIENCE: Record<string, AmbienceDef> = {
  highlands: {
    sky: {
      horizon: '#2b4a66',
      mid: '#27386e',
      top: '#0f1531',
      stars: { count: 260, size: 2.2, color: '#dfe6ff' },
      moon: { azimuth: 140, elevation: 14, size: 14, halo: 70, color: '#f2f4ff', light: 2.6 },
      lightAzimuth: 65,
    clouds: { strength: 0.5, tint: '#8ea6e0' },
    moonRing: { radius: 13, strength: 0.5, tint: '#b9c8ff' },
    },
    // D110 ③：霧往前拉（遊玩視角看得到的遠丘、村落開始泛藍，近處 25 公尺內的敵人不受影響），夜色更冷，燈籠的暖光才跳出來
    fog: { color: '#2b4a66', near: 26, far: 105 },
    hemi: { sky: '#6a86c8', ground: '#3d4a2e', intensity: 0.55 },
    groundDetail: { tile: 5, strength: 0.55 },
    // A6（主 session：「跟隨鏡頭下的地面是一片偏藍的深青綠，暗、冷、平」）：夜晚草地往暗橄欖綠／墨綠拉，和天空的藍分開；玩家腳下一圈暖黃的燈光
    terrainTint: '#c9c08a',
    terrainSat: 0.4,
    groundPool: { radius: 3.4, fade: 3.6, strength: 1.15, color: '#ffbf6e' },
    tufts: { count: 4300, height: [0.28, 0.5], colors: ['#78ad68', '#9bc474', '#5f9a64', '#b0c97a'] },
    // A5（docs/37 第 7 節）：跟隨鏡頭那一圈要有小花叢 → 叢數 36 → 70（實例化，同一次 draw call）
    flowers: { clusters: 70, perCluster: 14, colors: ['#f6f1e6', '#f6a6bf', '#ffe08a', '#c9b4ff'] },
    bushes: { count: 90, colors: ['#68a86c', '#7ab872', '#5a9a78', '#d08a4a'] },
    trees: { count: 90, canopy: ['#46805c', '#58935f', '#3a7066'], autumn: 0.28, autumnColors: ['#c9503a', '#e0793a', '#d9a23a'], trunk: '#5a4636' },
    motes: { count: 110, color: '#d6f08a', size: 0.36, height: [0.6, 3.2], range: 26 },
    mobileScale: 0.65,
    // D88：夜晚變成一般關卡的時段（以前只有大頭目關是夜晚），身上那盞光太強會把角色曬成一團白橘 → 降到 0.22
    playerLight: 0.22,
  },
};

/** 白天版（日系 RPG 樣張用，docs/23 第 8 節）：亮藍天空、暖白日光、明亮飽和的草地 */
AMBIENCE['highlands@day'] = {
  ...AMBIENCE.highlands,
  sky: {
    horizon: '#cfe6f2',
    mid: '#8cc4ec',
    top: '#4f93d8',
    stars: { count: 0, size: 2, color: '#ffffff' },
    moon: { azimuth: 140, elevation: 22, size: 9, halo: 60, color: '#fff2d6', light: 3.9 },
    lightAzimuth: 65,
    clouds: { strength: 0.32, tint: '#ffffff' },
    moonRing: { radius: 13, strength: 0.0, tint: '#fff6da' },
  },
  fog: { color: '#cfe6f2', near: 40, far: 150 },
  hemi: { sky: '#a9c6f0', ground: '#6c8a4a', intensity: 1.2 },
  groundDetail: { tile: 5, strength: 0.3 },
  tufts: { count: 1700, height: [0.32, 0.55], colors: ['#5fae54', '#74be5c', '#4c9a54', '#86c264'] },
  flowers: { clusters: 22, perCluster: 12, colors: ['#ffffff', '#ff9cc0', '#ffe066', '#b9a4ff'] },
  bushes: { count: 90, colors: ['#5fb55a', '#78c562', '#4aa36a', '#e09a4a'] },
  trees: { count: 90, canopy: ['#4f9a4e', '#63ad55', '#3f8a5a'], autumn: 0.2, autumnColors: ['#e0663a', '#f0943a', '#e8c14a'], trunk: '#7a5a3e' },
  // 白天沒有螢火（以前這裡的亮點在白天看起來像灰塵）
  motes: { count: 0, color: '#fff6c0', size: 0.25, height: [0.8, 3.0], range: 24 },
  terrainTint: '#dcf8bc',
  playerLight: 0.12, // 2026-11-10「太炫光」：白天身上那盞光只留一點點（照在地上會亮成一圈）
};

/** 黃昏版：橘紅的天、低斜的暖光、偏紫的影子 */
AMBIENCE['highlands@dusk'] = {
  ...AMBIENCE['highlands@day'],
  sky: {
    horizon: '#f2b483',
    mid: '#c9789a',
    top: '#4a4f8f',
    stars: { count: 60, size: 2, color: '#ffe9d6' },
    moon: { azimuth: 140, elevation: 9, size: 16, halo: 90, color: '#ffd09a', light: 3.6 },
    lightAzimuth: 75,
    clouds: { strength: 0.38, tint: '#ffc7a0' },
    moonRing: { radius: 13, strength: 0.18, tint: '#ffd9b0' },
  },
  fog: { color: '#f2b483', near: 40, far: 150 },
  hemi: { sky: '#c4a8d8', ground: '#7a7090', intensity: 1.35 },
  terrainTint: '#f2e0b4',
  terrainSat: 0.15,
  groundPool: { radius: 2.5, fade: 3, strength: 0.25, color: '#ffc98a' },
  motes: { count: 60, color: '#ffe08a', size: 0.3, height: [0.8, 3.0], range: 24 },
  tufts: { count: 1700, height: [0.32, 0.55], colors: ['#8aa850', '#a0b45a', '#7a9a50', '#b8b866'] },
  playerLight: 0.3,
};

/**
 * 時段（D88，使用者 2026-11-12：「主題其實是想要在夜晚的，特殊情況才在白天」；取代 D72 的「第 1 關白天、第 2 關黃昏」）：
 * **一般關卡一律是夜晚**（沒有後綴的基本主題）；黃昏與白天是「特殊情況」：D96 起由 `src/data/timeOfDay.ts` 的 todForStage 決定、
 * Run.tod 記著，加成在 TOD_BONUS（docs/28 第四節）。開發版可用網址 ?tod=day／dusk 強制（截圖用）。
 */
export const TIME_OF_DAY = { night: '', dusk: '@dusk', day: '@day' } as const;
export type TimeOfDay = keyof typeof TIME_OF_DAY;
/** 開發版網址 ?tod=night|dusk|day 強制的時段（主網址不讀；沒給回傳 undefined）。D96 起也會強制那一關的加成 */
export function forcedTod(): TimeOfDay | undefined {
  try {
    if (import.meta.env.MODE === 'single-main') return undefined;
    const f = new URLSearchParams(location.search).get('tod');
    return f && f in TIME_OF_DAY ? (f as TimeOfDay) : undefined;
  } catch {
    return undefined; // 非瀏覽器環境
  }
}
/** 場景主題的後綴：這一關的時段（D96：Run.tod）；開發版 ?tod= 優先 */
export function timeOfDaySuffix(special: TimeOfDay = 'night'): string {
  return TIME_OF_DAY[forcedTod() ?? special];
}

/** mapId 的主題；suffix（例 '@day'）有對應的就用，沒有就退回 mapId、再退回 highlands */
export function ambienceFor(mapId: string, suffix = ''): AmbienceDef {
  return AMBIENCE[mapId + suffix] ?? (suffix ? AMBIENCE['highlands' + suffix] : undefined) ?? AMBIENCE[mapId] ?? AMBIENCE.highlands;
}
