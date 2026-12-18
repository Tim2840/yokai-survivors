# 網頁／手機（Three.js／WebGL）下，小團隊讓低成本 3D 看起來精緻且一致的技術

> 研究限制（務必先讀）：本次環境只有 WebSearch 能用，WebFetch 對 discourse.threejs.org、medium.com、web.dev、commarts.com 全部 DNS 解析失敗（網路白名單未開）。因此以下所有「已引用」內容只來自搜尋結果摘要，**沒有讀過原文全文**，沒有任何數字經過原文核對。查不到的項目一律標「查不到」。其中「Inferences」是我的推論，不是來源所述。

## 1. 外觀技術（toon／outline／調色盤貼圖／頂點色／烘焙／霧／LUT／bloom／低解析度）：哪個每毫秒最有「高級感」

### Takeaway
Three.js 內建 MeshToonMaterial 與 OutlineEffect（inverted hull 類），官方文件有提供；但關於手機上各技術的實測毫秒成本，這次**查不到**可信量測。其餘（調色盤圖集、頂點色、烘焙 AO、LUT、bloom）本次搜尋沒有取得具名來源，只能列為推論。

### Cited Findings
- Three.js 官方提供 `OutlineEffect`，只能搭配 WebGLRenderer；WebGPURenderer 要改用 `ToonOutlinePassNode` — [Three.js docs: OutlineEffect](https://threejs.org/docs/pages/OutlineEffect.html)
- 一篇 Three.js 教學文章把 inverted hull 描述為便宜的做法，而 post-process 邊緣偵測可得到較精準的輪廓（僅見於搜尋摘要，未讀全文）— [Three.js From Zero s4-09](https://masterallarts.pages.dev/learn/threejs-from-zero/s4-09-stylized-npr/)
- Godot 論壇一位使用者在手機上試 inverted hull 式輪廓，回報看起來不好看、線寬不一致（僅摘要）— [Godot forum](https://forum.godotengine.org/t/how-does-stencil-outline-work-and-is-it-efficient-on-mobile-gpus/133096)
- Unreal 論壇討論：後製描邊只用 5–9 個取樣也能得到堪用結果（Unreal，非 Three.js，僅摘要）— [Unreal forum](https://forums.unrealengine.com/t/ink-outline-for-mobile/63580)
- Unity 論壇討論：當時的 Edge Detection 效果在手機硬體上不支援（舊討論，年份未確認）— [Unity discussions](https://discussions.unity.com/t/is-there-a-supported-implementation-of-edge-detection-effect-for-mobile/147347)
- 材質／貼圖共用才能合批：一篇網頁遊戲效能文章說明共用 material／texture／shader 的物件可併成同一個 draw call；貼圖圖集把多張圖併成一次 bind，但有子圖邊界濾波的取捨 — [abratabia web-game-performance](https://www.abratabia.com/web-game-performance/)；另見 [palette mesh optimization](https://dmnshd.gg/blog/palette-mesh-optimization)（僅標題層級，未讀內容）
- 手機瀏覽器 WebGL 的實務 draw call 上限約 200–500（單一指南的估計，不是通用標準）— [abratabia reducing-draw-calls](https://abratabia.com/mobile-browser-performance/reducing-draw-calls.php)
- Bruno Simon 於 2024 訪談中推薦用 matcap 學習（matcap 是用一張球面貼圖模擬光照、不需即時光源的做法）— [Mux 訪談](https://www.mux.com/blog/3d-web-development-and-beyond-a-chat-with-bruno-simon)

### Inferences
- 以「每毫秒高級感」排序（推論，非來源）：①單一調色盤／漸層圖集＋頂點色（幾乎零執行期成本）②烘焙光影進貼圖或頂點色③cel ramp 的 MeshToonMaterial／自訂 ramp④加性發光＋輕量 bloom⑤LUT 調色（一次全螢幕 pass）⑥雾（成本極低）⑦輪廓。輪廓中 inverted hull 會讓每個被描邊的 mesh 多畫一次，對 200 隻敵人會吃掉 draw call 預算，除非用 instancing 同批處理；後製邊緣偵測成本固定但手機上要看頻寬。
- 角色在手機上只有 40–60 px 高時，細節輪廓與 ramp 層次大多看不出，剪影、色塊對比、一致的色盤比描邊更划算。
- 本專案已用「cel 預設畫面、暖色描線」，建議實測 `?look=cel` 在目標手機的 pass 成本，再決定描邊是否保留。

### Gaps
- 手機 GPU 上 inverted hull／後製描邊／bloom／LUT 的實測毫秒：查不到。
- 具名遊戲（Genshin、Guilty Gear Xrd 等 GDC 演講）的 toon 作法：本次沒搜到可用來源，未納入。
- 烘焙 AO、light probe、漸層天空盒、低解析度渲染的具名來源：查不到（未搜到）。

## 2. 大量角色渲染（InstancedMesh、GPU skinning、VAT／烘焙動畫）

### Takeaway
InstancedMesh 本身不支援骨架動畫；社群的主流解法是把動畫烘焙成貼圖（VAT／骨骼矩陣貼圖）並用實例 ID 在 shader 取樣，代價是難以混合多個動畫。Three.js 也有 BatchedMesh 可降 draw call。

### Cited Findings
- 論壇討論指出 InstancedMesh 不支援動畫，`InstancedMesh.updateMorphTargets` 是空的 — [InstancedMesh animations, like with SkinnedMesh?](https://discourse.threejs.org/t/instancedmesh-animations-like-with-skinnedmesh/12388/18)；[Applying morphTargetInfluences to InstancedMesh](https://discourse.threejs.org/t/applying-morphtargetinfluences-shape-keys-to-instancedmesh/58593)
- 做法之一：把各骨頭的全域位置按時間間隔錄進貼圖，每個個體的資料傳進 shader、以 instance ID 當索引 — [Packt 書摘](https://subscription.packtpub.com/book/business_&_other/9781800208087/15/ch15lvl1sec32/summary)
- Three.js 論壇「Animated Instanced Skinned Meshes (GLTF)」描述以一個動畫母體加上自訂 shader 與類骨骼貼圖查表；預設所有實例共用同一動畫狀態，要各自動畫需擴成貼圖圖集；另有人回報做了個別動畫狀態與減少幾何與骨頭的 LOD — [forum thread](https://discourse.threejs.org/t/animated-instanced-skinned-meshes-gltf/41958)
- 有人回報這類 GPU 端做法無法在多個動畫之間混合 — 同上（摘要層級）
- 「One Draw Call, Massive Crowd」：所有角色共用一份合併幾何、單一 InstancedMesh，並用每頂點的小 ID 讓 shader 區分頭、身、腿；（具體實例數與 FPS 摘要中未提供）— [forum post](https://discourse.threejs.org/t/one-draw-call-massive-crowd-performance-engineering-in-three-js/89928)
- 另有討論 100–1000 隻 SkinnedMesh 的 CPU 瓶頸 — [Optimization of large amounts of Skinned Meshes](https://discourse.threejs.org/t/optimization-of-large-amounts-100-1000-of-skinned-meshes-cpu-bottlenecks/58196)
- `BatchedMesh` 官方文件稱可降低 draw call；若不支援 WEBGL_multi_draw 擴充會退回效能較差的備援路徑；r164 新增 `getInstanceCount()/setInstanceCount()` — [BatchedMesh docs](https://threejs.org/docs/pages/BatchedMesh.html)；[r164 releases](https://www.github.com/mrdoob/three.js/releases)
- 有論壇回覆指出 BatchedMesh 並無魔法，靜態且不需切換／剔除時，一個大合併 mesh 也行 — [BatchedMesh tag](https://discourse.threejs.org/tag/batchedmesh/1121)
- Babylon.js 有 VAT 烘焙工作流程可對照 — [Babylon forum](https://forum.babylonjs.com/t/vertex-animation-textures/6325)

### Inferences
- 針對 200 隻、手機 draw call ≤ 80 的目標：同一敵人種類一個 InstancedMesh（每種 1 call），動畫用「少數循環（走、受擊）」烘成 VAT 或用程式化形變（位移、擠壓、旋轉）處理；因為角色在畫面上僅 40–60 px，低骨數＋程式化動畫通常足夠。
- 3 個動畫以上要混合的話，VAT 不易；不混合、用狀態切換即可。
- 這是推論；沒找到「手機上 200 隻 VAT」的實測。

### Gaps
- 具名 VAT 函式庫（如 three-instanced-mesh 的 skinning 支援）的版本與實測效能：查不到確切來源。
- 手機實測 FPS：查不到。

## 3. 低成本多光源（假光池、emissive＋bloom、clustered）

### Takeaway
Three.js WebGPU 端有官方 `TiledLightsNode` 與 `ClusteredLightsNode`，但仍屬 WebGPU 路徑、有論壇回報的燈光問題；WebGL 手機端沒有對應內建方案，需靠假光（貼圖、加性發光）。

### Cited Findings
- `TiledLightsNode` 為 LightsNode 的 tiled lighting 版本，經 `TiledLighting` 指派給 renderer，預設 tile 大小 32，建構時給最大燈數 — [TiledLightsNode docs](https://threejs.org/docs/pages/TiledLightsNode.html)；[TiledLighting docs](https://threejs.org/docs/pages/TiledLighting.html)
- `ClusteredLightsNode` 相較 2D tiled，可依深度剔除同螢幕像素但不同深度的燈，適合景深複雜場景 — [ClusteredLightsNode docs](https://threejs.org/docs/pages/ClusteredLightsNode.html)
- 2025 論壇串回報 WebGPURenderer 下燈光不作用、動態增減燈的問題，可能已修 — [forum](https://discourse.threejs.org/t/webgpu-lighting-issue-unable-to-dynamically-add-or-remove-lights/74708)
- 論壇串「Clustered Rendering on WebGPU」存在（內容未讀）— [forum](https://discourse.threejs.org/t/clustered-rendering-on-webgpu/81042)

### Inferences
- 對本專案（WebGL 手機、頂視角）：用貼地的加性光圈／光暈 sprite（本專案已有光源池）加 emissive 比真燈便宜；點光源數量變動會觸發 shader 重編，本專案 CLAUDE.md 已記錄光源池做法，與此一致。
- 針對 WebGPU 的 tiled／clustered：手機瀏覽器支援度與穩定度本次沒查，勿當作近期可靠選項。

### Gaps
- tiled／clustered 的效能數字與手機支援度：查不到。
- fake light pool 的具名範例：查不到。

## 4. 精緻的 Three.js／WebGL 作品與其自述技術

### Takeaway
能確認的具名案例有 Bruno Simon 作品集（自述為「一堆簡單技巧」）與 Abeto 的 Messenger（低多邊形、卡通著色、約 5MB），但具體渲染細節（烘焙、貼圖、shader）本次因無法讀全文而**查不到**。

### Cited Findings
- Bruno Simon 作品集 case study：自述碰撞用簡化基本幾何、細模型只做視覺；用 Cannon.js 物理並每幀同步到 Three.js；用 URL hash 開 debug 模式 — [Bruno Simon case study（摘要）](https://medium.com/@bruno_simon/bruno-simon-portfolio-case-study-960402cc259b)；[Awwwards 版](https://www.awwwards.com/brunos-portfolio-case-study.html)
- Bruno 的 Three.js Journey 課程教 matcap 等；課程時數各處說法不一（Codrops 說約 91 小時、Bruno 在 Mux 訪談說約 72 小時，後者較早，可能已增長）— [Mux 訪談](https://www.mux.com/blog/3d-web-development-and-beyond-a-chat-with-bruno-simon)
- Messenger（Abeto）：多家媒體稱以 Three.js／WebGL 製作；一篇西班牙語報導列出 three-mesh-bvh、Houdini、Blender、Substance、Node.js WebSocket（次級來源）；Game*Spark 稱 toon 著色；Hacker News 留言稱低多邊形、總下載約 5MB；GamingPH 稱使用壓縮貼圖與資產、手機桌機皆可玩 — [Wikiwand](https://www.wikiwand.com/en/articles/Messenger_(video_game))；[Game*Spark](https://www.gamespark.jp/article/2026/06/16/168037.html)；[GamingPH](https://gamingph.com/2025/09/messenger-a-free-short-game-where-a-kid-delivers-messages-in-a-small-round-world-playable-in-browser)；[HN](https://hn.svelte.dev/item/45396441)；[80.lv](https://80.lv/articles/deliver-mail-on-tiny-colorful-planet-in-this-relaxing-web-game)
- Messenger 開發者訪談（Vicente Lucendo）在 Communication Arts：[commarts](https://www.commarts.com/webpicks/messenger)（未能讀取）
- 體積／draw call 極簡範例：「Expeditione」自述 1MB、9 個 draw call 的互動 3D 百科 — [forum](https://discourse.threejs.org/t/expeditione-how-i-packed-an-interactive-3d-encyclopedia-into-1mb-and-9-draw-calls/90075)；「7 款零模型零貼圖零音檔、約 900KB 的小型 3D 瀏覽器遊戲」— [forum](https://discourse.threejs.org/t/7-small-3d-browser-games-with-zero-model-texture-or-audio-files-900-kb-each/95438)
- 其他可讀來源（僅見標題，未讀）：Slow Roads 的 web.dev 個案 [web.dev/slow-roads](https://web.dev/slow-roads/)；Shopify WebGPU 滑板遊戲 [The New Stack](https://thenewstack.io/shopify-webgpu-skateboarding-game/)；Codrops 2026 年作品集案例 [Brice Deguigne '26](https://tympanus.net/codrops/?p=126514)

### Inferences
- Messenger 的路線（低多邊形＋卡通著色＋壓縮貼圖、總量 ~5MB）與本專案「乾淨卡通＋小檔案」方向相符，可作參考；但其角色與敵人數量遠少於 200 隻，不能直接類比群體渲染。

### Gaps
- Krunker、Venge.io、Poki 3D 遊戲、Coastal World、Little Workshop 的技術自述：搜尋只得到行銷頁，**查不到**可信技術細節。
- Bruno Simon 作品集的烘焙光影與貼圖細節：未能讀全文，查不到（常識上其作品集使用烘焙貼圖，但此處無來源，不採信）。
- GDC 的 Guilty Gear Xrd、Genshin toon 演講：本次未搜尋，未納入。

## 建議後續（給報告撰寫者）
開放 discourse.threejs.org、medium.com、web.dev、commarts.com 網路白名單後，優先讀：InstancedSkinnedMesh／VAT 論壇串（41958、89928、58196）、Bruno Simon 的 Medium case study、Messenger 的 Communication Arts 訪談，再補手機實測數據。
