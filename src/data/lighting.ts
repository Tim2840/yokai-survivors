/**
 * 燈籠的真實光源（D110 場景升級 ②，docs/06 第 6 節光源規則）：
 * 一局開始就建好固定數量的暖色點光（數量中途不增減 → 著色器不重編、程式數不變），每一幀分配給「離玩家最近的幾座石燈籠」。
 * 超出 range 的燈籠不亮真光（燈室本身的發光材質照舊），光在 range 邊緣 fade 公尺內淡出，不會一閃就換位置。
 * 夜晚的冷藍（月光、半球光）＋燈籠的暖橘＝冷暖對比；白天與黃昏用 dayScale 打折。
 */
export const LANTERN_LIGHTS = {
  /** 光源數：桌面／觸控（手機的片段著色器每多一盞光就多一份計算） */
  count: 4,
  countTouch: 3,
  color: '#ffa654',
  /** 強度（three.js 物理單位，和玩家身上那盞光同一套）、照到多遠、衰減 */
  intensity: 24,
  distance: 8,
  decay: 1.3,
  /** 光源離燈籠底部的高度（乘燈籠的縮放）：放在燈室上方，不然石座被照到過曝、地面反而沒亮（第一版截圖） */
  height: 2.4,
  /** 離玩家多遠以內的燈籠才分配真光、邊緣淡出的寬度（公尺） */
  range: 24,
  fade: 5,
  /** 火光的搖曳（強度上下幾成；頻率 Hz）；每盞錯開相位 */
  flicker: 0.08,
  flickerHz: 2.3,
  /** 白天／黃昏的倍率（白天燈籠不用照亮什麼） */
  dayScale: 0,
  duskScale: 0.6,
} as const;

/**
 * 燈籠的加色光暈（D110：暖光以光暈貼片為主、真光源只用上面那幾盞）：和飄浮光點**同一個 Points**（同一次 draw call、同一個著色器）。
 * 每座燈籠 points 顆、在燈室周圍 radius 公尺內散開，疊出一團暖光；最多 maxLanterns 座（一開始就配好，不增減）。
 */
export const LANTERN_HALO = { maxLanterns: 40, points: 9, radius: 0.32, height: 0.92, color: '#ffb25a', brightness: 0.9 } as const;
