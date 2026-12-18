# Three.js 手機端：約 200 隻動畫敵人、draw call ≤ ~80 的技術（原文補讀版）

> 讀取方式：Bash curl（UA 依指示），discourse 用 `.json`。**已讀原文（original-read）**：discourse 12388、41958、58196（前 20 篇）、89928、90075、42205、69344（第 1–9 篇）、93878、96910、搜尋 JSON；commarts.com Messenger 訪談。**失敗**：medium.com Bruno Simon case study → 403（Cloudflare 擋）；awwwards.com → 被代理拒絕（403）；agargaro 的 GitHub README、Fyrestar 外掛、luisherasme repo 未讀。
> 本版取代 web_mobile_tech_art.md 中「僅搜尋摘要」的說法；該檔 draw call 「200–500」等說法本輪未再驗證。

## Q1. 200 隻動畫敵人在手機上該怎麼畫（InstancedMesh／SkinnedMesh／VAT）

### Takeaway
原生 SkinnedMesh 的瓶頸是 CPU（mixer、bone 的 matrixWorld、Skeleton.update），不是 GPU：論壇實測 >200 隻就掉到 60 FPS 以下（舊筆電，非手機）。可行路線有三：①把動畫烘成 morph／頂點動畫貼圖（VAT）再用 InstancedMesh（單一開發者在 Pixel 6 Pro、iPhone 11 上確認可跑，**但只有他自述，無 FPS 數字**）②單一合併幾何＋shader 內程式化動畫的 InstancedMesh（一個 draw call）③SkinnedMesh＋動畫節流（每 4 幀更新）。以本專案「約 200 隻、頂視角、遠看」的條件，①或②最合適。

### Cited Findings
- 官方論壇（2020/2021）：InstancedMesh 不能用於 SkinnedMesh，Mugen87 答「No, that is not yet possible」（2021-10-05）— [InstancedMesh animations, like with SkinnedMesh?](https://discourse.threejs.org/t/instancedmesh-animations-like-with-skinnedmesh/12388) [original-read]
- 2023 年一位 RTS 開發者（DolphinIQ）：每隻都是獨立 SkinnedMesh＋AnimationMixer，模型已壓到 700 頂點／900 三角形／128×128 貼圖／25 骨；「超過 200 隻就掉到 60 FPS 以下（無陰影）」；測試機為 i7-4720HQ／8GB 舊筆電（非手機）；CPU 時間 75% 在 AnimationMixer.update()、updateMatrixWorld()（300×25＝7500 個巢狀 Object3D）、projectObject()/Skeleton.update() — [Optimization of large amounts (100-1000) of Skinned Meshes](https://discourse.threejs.org/t/optimization-of-large-amounts-100-1000-of-skinned-meshes-cpu-bottlenecks/58196) [original-read，2023-11]
- 同串解法：動畫節流「每 N 幀更新一次」，N=4 為甜蜜點，N=12 明顯變卡頓（「Starcraft1-looking」）；搭配 `SkinnedMesh.bindMode="detached"`、根骨加進 scene、`rootBone.matrixWorldAutoUpdate=false`，最終「500 隻 SkinnedMesh 60fps」（螢幕錄影略低）；但需改 three.js 內部（加 Skeleton.needsUpdate、PR #27261）。WASM(Rust) 矩陣乘法反而更慢。「三個月內的一般 bone 隱藏不影響效能」— 同上 [original-read]
- 另一人（luisherasme）自述：2,000 instances 從 10 fps 到 144 fps（動畫節流＋instanced skinned mesh＋動畫 LOD），但 DolphinIQ 在 500 instances 仍只有 40fps（CPU），PavelBoytchev 2000 隻 Firefox 5fps／Chrome 10fps；作者說桌機瓶頸在 CPU、平板瓶頸在 GPU — 同上 [original-read]
- Fyrestar（2022-08/09）自製 `SkinnedInstancer`：每實例獨立動畫狀態＋骨頭 LOD。實測表：LOD0 67 骨 bone texture 32×32＝1 MB；LOD1 14 骨 8×8＝0.0625 MB；max 256 instances/LOD。他估「數百到數千」。**從 2022 到 2023-05、2023-11 都說快要釋出，本輪未見釋出證據** — [Animated Instanced Skinned Meshes (GLTF)](https://discourse.threejs.org/t/animated-instanced-skinned-meshes-gltf/41958) [original-read]
- 同串：他估 100 骨×100 隻，bone texture 約 400×400 32-bit「每幀上傳」；結論「主要限制是變換矩陣的上傳」— 同上 [original-read]。另 CodyJasonBennett 提供 user-land 移植 PR #22667 的 codesandbox（2023-02）— 同上
- **VAT 路線**（最貼近需求）：開發者 11156（2022-09）說可讓 ≤2000 頂點的低多邊形模型用 InstancedMesh 個別播 morph 動畫；自動由 morph 資料產生 Vertex Animation Texture；附 Blender addon 把骨骼動畫轉成 morph；MacBook Pro 2019 上 240 個 avatar 各自播走路／待機，Chrome「CPU 6x slowdown」仍 60 FPS；「在 Pixel 6 Pro 確認可跑，iPhone 11 也行」。**自述，無手機 FPS，且當時未釋出模組** — [Playback the animation of many low-poly models as they are moved around](https://discourse.threejs.org/t/playback-the-animation-of-many-low-poly-models-as-they-are-moved-around/42205) [original-read]
- 官方 gpgpu birds gltf 範例被引為 morph/VAT 烘焙基礎（鳥群，把骨骼動畫轉 shape key）— [12388](https://discourse.threejs.org/t/instancedmesh-animations-like-with-skinnedmesh/12388) 與 42205 [original-read]
- **單一 draw call 群眾**（2026-02）：red-reddington 用「全角色共用一份合併幾何、單一 InstancedMesh，每頂點小 ID 讓 shader 區分頭／身／腿」，顏色與旗標壓進最少 instance attribute；LOD 在 vertex shader 內（遠處合併肢體、背向相機時降級）；每幀只更新部分角色（攤平 CPU）；眼睛、條紋、鈕扣、眨眼全用 shader 程序化；快取三角函數「回收約 25 fps」。作者自己的機器：10 萬人 240 FPS、GPU <2ms、CPU ~0.1ms；**無手機數據**，並承認「not infinitely」會撞 fill rate／頻寬 — [One Draw Call, Massive Crowd](https://discourse.threejs.org/t/one-draw-call-massive-crowd-performance-engineering-in-three-js/89928) [original-read]
- 函式庫 **@three.ez/instanced-mesh（InstancedMesh2，agargaro）**：per-instance frustum culling、sorting、dynamic BVH、per-instance visibility／opacity、per-instance uniforms、LOD、shadow LOD、**skinning**；需 three r159+；0.3.1 版（2025-03 更新貼文）；示範 100 萬棵靜態樹；README 另依賴 bvh.js — [Three.ez/InstancedMesh2](https://discourse.threejs.org/t/three-ez-instancedmesh2-enhanced-instancedmesh-with-frustum-culling-fast-raycasting-bvh-sorting-visibility-management-lod-skinning-and-more/69344) [original-read，僅讀論壇貼文，未讀 repo 文件，skinning 的實際效能／手機表現查不到]
- BatchedMesh 實例：AFK City（2026-11）自述「建築用 BatchedMesh；道具、車、樹用 InstancedMesh 壓低 draw call」，three r186、WebGL2，有從手機到桌機的畫質分級；**無數字** — [AFK City](https://discourse.threejs.org/t/afk-city-a-city-that-builds-itself-while-you-watch-three-js-r186-runs-on-phones/96910) [original-read]。（該貼文自述程式由 LLM 撰寫，作者設計與美術指導。）
- 論壇搜尋 "BatchedMesh mobile" 另列「BatchedMesh 1 milion instances using a BVH」(2025-05)、「A forest of octahedral impostors」(2025-08)（impostor 做遠景）— [search.json](https://discourse.threejs.org/search.json?q=BatchedMesh%20mobile)；兩串內文**未讀**

### Inferences
- 對 200 隻、draw call ≤80：每種敵人 1 個 InstancedMesh（約 5–8 種＝5–8 calls），動畫用 VAT／shader 程式化（bob、擠壓、擺臂，用每頂點 ID 分部位），不要用 SkinnedMesh；真要 SkinnedMesh 就只留近景少數，並節流 N≈4。
- 動畫混合（走→受擊）在 VAT 上要自己寫，社群無現成通用解（本輪未讀到相反證據）。
- 頂視角遠看，骨頭 LOD／節流造成的「卡頓感」風險較低（推論）。

### Gaps
- 手機（真機）上 200 隻 VAT／instanced skinned 的 FPS：查不到（所有實測皆桌機或自述）。
- Fyrestar 外掛是否釋出：未見證據。VAT 模組 11156 是否釋出：未見證據。
- 論壇搜尋 "outline performance mobile"、"toon gradientMap" 只回傳不相關主題（標題列表），未發現可用的 outline 手機實測。

## Q2. 成品案例的自述技術

### Takeaway
極端低 draw call 的做法是「烘焙成單一貼圖＋合併成單一 primitive」；Messenger 團隊自述用 Blender＋Houdini＋three.js、自製 shader/相機/網路，強調描邊與色彩選擇與「手繪感」，但**沒有給 draw call、FPS 或實例數**。

### Cited Findings
- Expeditione（單人，2026-02-27）：整個體驗約 1MB、draw call 從 168 → 35（用 `gltf-transform instance` + `draco` 把重複網格轉 instanced）→ 9（「Material Purge」：靜態場景烘焙成單一 1k/2k atlas，在 Blender 刪掉所有材質槽、連到單一 Master Material、Ctrl+J 合併、匯出 GLB，載入後套 MeshBasicMaterial）。作者後續回覆：光照**完全烘焙、無即時光**；取捨是靜態「diorama」；下一章節含 7 個有骨架動畫角色約 30 draw call（自述）— [Expeditione](https://discourse.threejs.org/t/expeditione-how-i-packed-an-interactive-3d-encyclopedia-into-1mb-and-9-draw-calls/90075) [original-read]
- Messenger（Abeto，2 人小組）：Communication Arts 訪談（Vicente Lucendo）：建模用 Blender 與 Houdini，前端用 three.js，「shaders、controls、camera、networking、back end 幾乎都自製」；描邊與配色是從一開始就定下的美術決策、「幾天時間最佳化」讓環境精緻又有手繪感；同世界玩家上限刻意設 10 人；上線數月後仍常有數百人在線；原文未提 5MB、draw call、toon 著色（前一輪筆記中的「toon／5MB」來自次級來源，本輪未能在原文驗證）— [Communication Arts: Messenger](https://www.commarts.com/webpicks/messenger) [original-read]
- Keikoku Camp（2026-08）：全程式生成貼圖／網格／音效、three r185＋Rapier、桌機限定；作者請三個 LLM 盲評截圖，20 張全判為「hobby project」，抱怨「實例重複、大片平面、光與場景缺乏互動」— [Keikoku Camp](https://discourse.threejs.org/t/keikoku-camp-a-camping-sim-where-every-texture-mesh-and-sound-is-generated-in-code/93878) [original-read；非手機、與本專案 cel 風格無關，僅作「程式化資產的天花板」參考]
- Bruno Simon 作品集 Medium case study：**403（Cloudflare 擋），未能讀原文**。

### Inferences
- 「烘焙＋單一材質」只適用靜態場景；本專案地圖若為靜態，可照 Expeditione 把場景烘焙成少數 atlas，敵人與玩家另走 instancing。
- Messenger 的「描邊＋色彩一致性」被作者本人視為核心，支持本專案保留暖色描線，但其描邊實作方式原文未揭露。

### Gaps
- Bruno Simon 的 matcap／烘焙細節、實例數：Medium 403，awwwards 被代理拒絕，查不到。
- Messenger 的 draw call／FPS／裝置：訪談未提供，查不到。
- 論壇 "toon gradientMap" 搜尋僅列舊主題（如 2020 MeshToonMaterial shading contrast、2024 Weird toon-shading），未讀內文，無結論。
