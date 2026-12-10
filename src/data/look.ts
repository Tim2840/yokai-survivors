/**
 * 畫面風格（美術方向評估，docs/23 第 8 節）：
 * - classic：現在的樣子（夜晚、平滑的 3D 卡通）。
 * - jrpg：日系 RPG 樣張——整個畫面先畫在低解析度再放大（像素風）、物件邊緣描線、上下移軸景深（模型屋感）、白天的光。
 * D89 起預設是 cel（乾淨卡通）；開發版可用 ?look=jrpg 看像素風、?look=classic 看最舊的樣子（打包時也可用 VITE_LOOK）。
 */
export interface LookDef {
  id: string;
  /** 像素化：低解析度畫面的「短邊」有幾個像素（0 = 不像素化）。依畫面大小換算放大倍率（可以不是整數），桌面與手機的像素粗細感一致 */
  pixelShort: number;
  /** 調色盤量化：每個色頻分幾階（0 = 不量化）、抖動強度（0～1；用 4×4 Bayer 矩陣，在低解析度像素上抖） */
  levels: number;
  dither: number;
  /** 描線：深色線的強度（0～1）、相對深度差從多少開始到多少算滿（越小越容易描到） */
  edge: number;
  edgeFrom: number;
  edgeTo: number;
  /** 移軸景深：模糊強度（0 = 不用）、清楚帶的位置（畫面高度比例，0 = 下緣） */
  tiltShift: number;
  tiltFocus: number;
  /** 卡通著色：光影分成幾階（0 = 平滑的一般著色）。像素畫的光影是一塊一塊的色階，不是平滑漸層 */
  toonSteps: number;
  /** 真陰影（太陽／月光投出來的影子，只有玩家、地圖上的物件、樹會投；敵人用腳下的圓影） */
  shadows: boolean;
  /** 真陰影的設定：覆蓋範圍（公尺，以玩家為中心的方形邊長的一半）、陰影圖邊長（像素；手機用 mobile）、偏移（避免自己的影子畫在自己身上） */
  shadow: { extent: number; size: number; sizeTouch: number; bias: number; normalBias: number };
  /** 依關卡換時段（白天→黃昏→夜晚，D72）；false = 永遠是基本主題（夜晚） */
  timeOfDay: boolean;
  /** 調色 */
  contrast: number;
  saturation: number;
  vignette: number;
  /** 真陰影的濃度（0～1；1 = 全黑）：太濃會變成一塊塊黑影 */
  shadowStrength: number;
  /** 卡通著色最暗那一階的亮度（0～1）：太低背光面會變黑塊 */
  rampMin: number;
  /** 卡通著色兩階之間的柔化帶半寬（0 = 硬分階；色階貼圖座標 0～1）。D109 第六版：角色是一體網格，硬分階的明暗交界會沿著三角形走成折線色塊；0.04 時折線看不到、仍然是分階 */
  rampSoft: number;
  /** 邊緣光強度（0 = 沒有）：角色、樹、建物的側面輪廓亮一圈，做出立體感（只有卡通著色有） */
  rim: number;
  /** 描線的顏色（乘上去的；冷色的深藍紫，不是純黑） */
  edgeTint: [number, number, number];
  /**
   * 光暈（Bloom）：強度、半徑、門檻（亮度超過門檻的才發光）。
   * 2026-11-10 使用者：「這個光太炫光」——白天主光變亮（D76）之後，一般受光的角色、地面也超過舊門檻 1.05，整個畫面起霧、人類發橘光；
   * 門檻提高到只有發光材質（glow()，亮度 2.5～3.2 倍）會超過，強度與半徑也降。
   */
  bloom: { strength: number; radius: number; threshold: number };
}

/** 預設風格：**乾淨卡通 cel**（D89，使用者 2026-11-15「換」，取代 D72 的像素風；參考妖怪手錶那種乾淨、高飽和、色塊對比強的畫面）。像素風用 ?look=jrpg、最舊的用 ?look=classic */
export const DEFAULT_LOOK = 'cel';

export const LOOKS: Record<string, LookDef> = {
  classic: { id: 'classic', toonSteps: 0, shadows: false, shadow: { extent: 24, size: 1024, sizeTouch: 1024, bias: -0.0005, normalBias: 0.05 }, pixelShort: 0, levels: 0, dither: 0, edge: 0, edgeFrom: 0.05, edgeTo: 0.1, tiltShift: 0, tiltFocus: 0.5, timeOfDay: false, contrast: 1.06, saturation: 1.1, vignette: 0.28, shadowStrength: 1, rampMin: 0.38, rampSoft: 0, rim: 0, edgeTint: [0, 0, 0], bloom: { strength: 0.5, radius: 0.3, threshold: 1.05 } },
  jrpg: { id: 'jrpg', toonSteps: 3, shadows: true, shadow: { extent: 24, size: 2048, sizeTouch: 1024, bias: -0.0005, normalBias: 0.06 }, pixelShort: 520, levels: 20, dither: 0.25, edge: 0.55, edgeFrom: 0.08, edgeTo: 0.2, tiltShift: 0, tiltFocus: 0.5, timeOfDay: true, contrast: 1.1, saturation: 1.15, vignette: 0.16, shadowStrength: 0.8, rampMin: 0.4, rampSoft: 0, rim: 0.8, edgeTint: [0.32, 0.36, 0.55], bloom: { strength: 0.28, radius: 0.15, threshold: 1.9 } },
  /** 正式預設（D89）：乾淨、高飽和、暖色暗部的卡通渲染；不像素化（短邊 1100，手機以下就是原生解析度）、多重取樣抗鋸齒、描線偏暖 */
  cel: { id: 'cel', toonSteps: 3, shadows: true, shadow: { extent: 24, size: 2048, sizeTouch: 1024, bias: -0.0005, normalBias: 0.06 }, pixelShort: 1100, levels: 0, dither: 0, edge: 0.7, edgeFrom: 0.08, edgeTo: 0.2, tiltShift: 0, tiltFocus: 0.5, timeOfDay: true, contrast: 1.06, saturation: 1.45, vignette: 0.06, shadowStrength: 0.8, rampMin: 0.62, rampSoft: 0.04, rim: 0.8, edgeTint: [0.3, 0.16, 0.2], bloom: { strength: 0.28, radius: 0.15, threshold: 1.9 } },
};

/** 目前的畫面風格：網址 ?look= 優先（開發），其次打包時的 VITE_LOOK，都沒有就用 DEFAULT_LOOK */
export function currentLook(): LookDef {
  let id = '';
  try {
    id = new URLSearchParams(location.search).get('look') ?? '';
  } catch {
    /* 非瀏覽器環境（sim、單元測試） */
  }
  // 一定要寫成 import.meta.env.VITE_LOOK（Vite 打包時只認得這個寫法，才會換成字串）
  if (!id) id = (import.meta.env.VITE_LOOK as string | undefined) ?? '';
  return LOOKS[id] ?? LOOKS[DEFAULT_LOOK];
}

/**
 * 地面的層次（2026-11-10 使用者：「不夠立體，太平了」）：
 * bigPatch = 大片明暗色塊的幅度（亮處偏暖、暗處偏冷）；cavity = 比周圍低多少公尺就暗多少（每公尺）、上限 cavityMax、看周圍幾格（cavityRadius）。
 */
export const GROUND_LAYERS = {
  bigPatch: 0.26,
  cavity: 0.22,
  cavityMax: 0.3,
  cavityRadius: 2,
  /** A5：中尺度的草色深淺（幅度、頻率：0.17 ≈ 6 公尺一塊）；岩石周圍一圈苔 */
  midPatch: 0.4,
  midScale: 0.17,
  mossRing: 1.6,
  mossColor: '#2f4a2c',
};

/**
 * 場景貼圖（docs/37 第一批，src/art/worldMaterial.ts）：每一層細節貼圖鋪多大（公尺；貼圖是 512 像素）。
 * 地面的權重：泥土斑塊（草地裡零星的泥土，打散重複感；fbm 超過 from 開始、到 to 是 max）、水底是泥土、陡處是岩石。
 * 靜態道具（岩石、石燈籠、柵欄）按 chunk 公尺見方合併成一個網格（少 draw call，又保留視錐剔除）。
 */
export const WORLD_TEX = {
  tile: { grass: 3.2, dirt: 4, stone: 2.6, rock: 2.5 },
  dirtPatch: { scale: 0.09, from: 0.6, to: 0.78, max: 0.7, wornScale: 0.45, wornFrom: 0.72, wornMax: 0.55 },
  waterBed: 0.85,
  chunk: 30,
  /** 發光頂點（窗戶、吊燈籠）的亮度倍率：要超過光暈門檻 1.9 */
  glow: 2.4,
  /** 參道石板的顏色（主 session 審核：palette.terrain.stone 在玩家燈光下像過曝 → 壓暗、偏暖一點的灰） */
  pathStone: '#57514a',
  /** 台地懸崖（石垣）的顏色（docs/37 第 7 節 A2） */
  cliffStone: '#7d776a',
};
