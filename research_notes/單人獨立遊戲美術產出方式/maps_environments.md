# 單人／小團隊獨立開發者如何高效產出地圖與場景（俯視／第三人稱動作、倖存者類競技場）

> 研究限制說明：本次執行環境只放行少數網域，WebFetch 對 gamedeveloper.com、80.lv、studio.blender.org、unity.com、itch.io 全部解析失敗（只有 github.com 取得全文）。下列多數條目來自 WebSearch 回傳的摘要，**未讀到全文**，已在各條註明「搜尋摘要」。時間成本、GDC 講稿細節大多查不到。

## 1. 單人開發者有文件紀錄的場景製作流程（工具名稱與時間成本）

### Takeaway
有紀錄的高效流程集中在三類：模組化套件（KayKit 等 CC0 套件）、WFC／模型合成式的程序生成（Bad North、Townscaper）、Blender 內做規則散佈再烘成實體網格匯出。具體「花了幾天」的單人時間成本幾乎查不到，只有 Rasmus Westlund 神社場景「約三週」這類個案。

### Cited Findings
- Oskar Stålberg 在 2018 年 Breda University 的 Everything Procedural 研討會講過 Bad North 如何用 Wave Function Collapse 從手工 tileset 產生島嶼小景（diorama），涵蓋理論、實作與工具管線；搜尋結果**未**證實有 GDC 版本 — [80.lv：using wave function collapse algorithm for dioramas（搜尋摘要）](https://80.lv/articles/using-wave-function-collapse-algorithm-for-dioramas)
- Game Developer 有一篇 Stålberg 訪談「How Townscaper works: a story four games in the making」，是講 Townscaper 如何生成城鎮的最接近來源（搜尋摘要，未讀全文）— [Game Developer](https://www.gamedeveloper.com/game-platforms/how-townscaper-works-a-story-four-games-in-the-making)
- WFC 原始專案（mxgmn）：從單一範例生成 bitmap／tilemap，也可用於 tilemap、3D 與使用者限制；演算法交替「觀察（collapse 熵最低處）」與「傳播限制」；作者稱矛盾（contradiction）在實務上出現得出乎意料地少。列出使用 WFC 的遊戲：Bad North、Caves of Qud、Dead Static Drive、Townscaper、Matrix Awakens、Proc Skater 2016、Bug with a Gun 等；實作涵蓋 Unity（Tessera 商用）、Unreal 5 外掛、Godot 4（Godot_Fast_WFC）、Houdini、DeBroglie、MarkovJunior — [mxgmn/WaveFunctionCollapse（已讀全文）](https://github.com/mxgmn/WaveFunctionCollapse)
- KayKit Medieval Hexagon Pack（Kay Lousberg）：CC0；200+ 個低面數中世紀六角格地塊、建築與道具；整套共用一張 1024×1024 漸層色盤貼圖，可縮到 128×128 — [itch.io 頁面（搜尋摘要）](https://kaylousberg.itch.io/kaykit-medieval-hexagon)；Godot Asset Library 同樣標示 CC0 — [Godot Asset Library](https://godotengine.org/asset-library/asset/2900)
- Blender Studio《Dogwalk》：最終關卡在 Godot 編輯器內組裝；Geometry Nodes 用於模組化／程序元素，但散佈的草與蘆葦用「Visual Geometry to Objects」轉成可編輯物件，岩石與樹是手放 — [Blender Studio（搜尋摘要）](https://studio.blender.org/blog/dogwalk-assembling-the-world/)
- Blender 的 glTF 匯出器不原生匯出 Geometry Nodes 實例；要實用需 EXT_mesh_gpu_instancing，現階段要先把實例烘成真網格；材質限 Metal/Rough PBR，自訂節點材質需重建 — [Blender 開發者追蹤 T94953（搜尋摘要）](https://developer.blender.org/T94953)、[Blender glTF 手冊](https://docs.blender.org/manual/en/5.3/addons/scene_gltf2.html)
- 社群的 Geometry Nodes 森林產生器工作流：realize 修改器 → 轉 mesh → 原點設到幾何 → 以含貼圖單檔 glTF 匯出（Bala Grovescape，社群貼文，非權威）— [Unreal 論壇貼文](https://forums.unrealengine.com/t/bala-grovescape-free-forest-generator-for-blender/2451266)
- 付費散佈外掛 Scatter Forge（US$15，Blender 5.0+）宣稱含 LOD 與 glTF/GLB 一鍵匯出（廠商宣傳，未驗證）— [Superhive](https://superhivemarket.com/products/scatter-forge/docs)
- 場景「約三週」個案：Rasmus Westlund 的日式神社場景，重點在光照、PBR 材質與後製（單人作品集，非遊戲）— [80.lv：modular environment created in 3 weeks（搜尋摘要）](https://80.lv/articles/modular-environment-created-in-3-weeks/)

### Inferences
- 對本專案（Three.js 程式碼建模＋Blender 腳本）而言，最接近的可行路線是「Blender 內以規則散佈 → 烘成實體網格 → 以 glTF 匯入」，並配合實例化（InstancedMesh）在 Three.js 端重做重複物件，避開 glTF 實例限制。
- KayKit 這類單張漸層色盤的 CC0 套件，與本專案「CC0 才用、乾淨卡通」規則相容，但風格為西式中世紀，需自行改色或只借其「共用色盤、模組尺寸一致」的做法。

### Gaps
- Stålberg 的 GDC 講稿、Townscaper 製作的具體時程與 tile 數量：查不到（gamedeveloper.com 無法讀取）。
- Blender Geometry Nodes 散佈到 Three.js 的實際單人開發紀錄（附工時）：查不到。
- Tiled／LDtk 輸出到 3D、TrenchBroom 匯出 glTF 的實際遊戲案例：本次未搜尋到可引用來源。

## 2. 讓場景豐富的技法（set dressing 規則、明度階層、地標、光、霧、貼花）

### Takeaway
可引用的來源一致指向「明度優先」：背景低對比、敵人與玩家有明確明度差，並輔以輪廓／邊緣光；單純降飽和不夠。

### Cited Findings
- 明度（value）比色相更能引導注意；更高明度吸引更多注意，兩者的對比才造就視覺清晰 — [Tempest Tower／Half Past Yellow（Unity 部落格，搜尋摘要）](https://unity.com/blog/half-past-yellow-creating-enemy-visuals-tempest-tower)
- Tempest Tower 團隊用明度圖（value chart）控制背景，不讓背景搶走注意，並對敵人加 rim light 使其在不同光照下仍清楚（同上，搜尋摘要）
- 清晰度指南建議以形狀、輪廓、色盤或材質／shader 把敵人與可互動物件和背景分開 — [Game Developer：How to reduce visual confusion in your game（搜尋摘要）](https://gamedeveloper.com/design/how-to-reduce-visual-confusion-in-your-game)；另有 [Ice Wyrm Games 整理版](https://icewyrmgames.github.io/research/reducing-visual-confusion-in-your-game)
- 彈幕類遊戲的失敗案例：背景、敵人、可走區域都是相同灰階明度（搜尋摘要，來源為 itch.io 貼文，未驗證出處）
- 純降低背景飽和可能讓玩家角色消失，通常需同時調整玩家與敵人（搜尋摘要，同上，社群意見）
- 地標、光照熱點、霧分層、貼花的專門單人開發紀錄：查不到可引用來源。

### Inferences
- 對百鬼陣：地面保持中低明度、低飽和；敵人用高飽和＋暖色描線（已是既有決定）；邊緣道具（鳥居、竹、燈籠）放在競技場外圈，並以霧／暗角壓低明度，避免與敵人搶明度。

### Gaps
- 地標、燈光熱點、霧分層、貼花的具體數值與單人案例：查不到。

## 3. 倖存者類遊戲的競技場設計

### Takeaway
查不到各作官方的場景設計說明；現有證據只有玩家／評論對可讀性的反應：Vampire Survivors 起手是平坦低細節地面，真正的可讀性問題出在後期特效堆疊。

### Cited Findings
- Vampire Survivors 第一關被評論描述為平坦、極簡細節的綠草地磚往各方向捲動；後期武器特效填滿畫面造成「視覺過載」 — [Creative Bloq（搜尋摘要）](https://creativebloq.com/news/vampire-survivors)
- Steam 討論：問題在「看不見東西」，進化武器可使地圖幾乎無法辨識（玩家意見）— [Steam 討論](https://steamcommunity.com/app/1794680/discussions/0/4631482569784862180)
- 同類 clone 開發者：單一高對比物件佔滿一格時，地磚重複會「痛苦地明顯」；另一位以「無縫無限背景、不露出重複」為核心目標 — [Bloodmoon Survivors devlog（搜尋摘要）](https://thenevel.itch.io/bloodmoon-survivors/devlog/784006/new-ui-palette-redesigning-tilemaps-and-a-new-level)、[Matthias Broske](https://matthiasbroske.github.io/vampire-survivors.html)
- Megabonk（單人 vedinad，Unity，2025/9/18 發售）：單人製作、曾示範 2 萬敵人同屏測試；**其地圖生成／地形的製作紀錄查不到** — [Wikipedia](https://en.wikipedia.org/wiki/Megabonk)
- Deep Rock Galactic: Survivor：原型由小團隊約一週做出；地形可挖掘成為機制；每張地圖五層、尾王 Dreadnought；其地圖如何生成查不到（原作 DRG 為「手作元件加程式碼」的程序生成）— [NME](https://www.nme.com/features/deep-rock-galactic-survivor-finds-joy-in-breaking-the-rules-of-vampire-survivors-3461649)、[Unreal Engine 專文](https://www.unrealengine.com/en-US/spotlights/how-ghost-ship-games-found-success-with-deep-rock-galactic)
- Halls of Torment（Chasing Carrots，Godot）：美術參考 Arcanum、Nox、Fallout、Planescape: Torment 等 90 年代 RPG；可讀性相關訪談內容查不到 — [FullCleared 訪談（僅見摘要）](https://fullcleared.com/?p=16901)、[Godot 展示](https://godotengine.org/showcase/halls-of-torment/)
- Brotato：單人 Thomas Gervraud（Blobfish），競技場／背景設計訪談查不到 — [Wikipedia](https://en.wikipedia.org/wiki/Brotato)
- Soulstone Survivors：本次未搜尋，查不到。

### Inferences
- 地面磚重複感是已知痛點：可用 3～4 種低對比變體＋極少量隨機貼花／小道具打破重複，而不是做高對比單一裝飾。
- 3D 版（Megabonk 類）的地形起伏是否影響可讀性，無來源，僅屬推論。

### Gaps
- 各作「邊緣道具密度」「地面對比」的官方說法：全部查不到。

## 4. 程序生成 vs 手作（單人取捨）與可輸出 glTF／Three.js 的工具

### Takeaway
證據支持「混合」：規則散佈／WFC 產生骨架，手放主要地標；Blender 端必須烘焙實例才能走 glTF。

### Cited Findings
- WFC 對 tilemap 與 3D 皆可用、可加使用者限制，且有 Godot、Unity、UE、Houdini 實作（見第 1 節 mxgmn 來源）。
- Dogwalk 的實踐為「程序元素＋手放大型物件」混合（見第 1 節 Blender Studio）。
- Godot 論壇有人主張腳本比 Geometry Nodes 更適合參數化散佈（單一意見）— [Godot 論壇](https://forum.godotengine.org/t/advanced-asset-scattering/139879)
- Three.js 專用的 tile／WFC 工具與 Tiled/LDtk→3D 流程：查不到可引用來源。

### Inferences
- 本專案已有種子化 `Rng` 與 `TreeField`，直接在 TypeScript 內寫散佈規則（距離、避讓、大小差異）可能比引入 Blender 散佈外掛更省工；Blender 適合做「高品質單一資產」。此為推論。

### Gaps
- 單人實際工時比較（程序 vs 手作）：查不到。

## 5. 日式主題場景參考

### Takeaway
找到的多為作品集式拆解而非上市獨立遊戲，可借用「模組化＋植被＋光照」做法；上市遊戲的建置細節查不到。

### Cited Findings
- 80.lv 日式神社拆解（皆為作品集／挑戰賽，非遊戲）：Forgotten Shrine（UE4、Maya、Substance Painter、SpeedTree）、Oni Shrine（Unity，ArtStation Feudal Japan 挑戰第三名）、Shrine of the Lost Children（參考嚴島神社鳥居）、Tranquil Forest Shrine（受對馬戰鬼啟發）、Mountain Shrine（岩石套件流程）— [Forgotten Shrine](https://80.lv/articles/001agt-004adk-crafting-a-forgotten-shrine-in-ue4)、[Oni Shrine](https://80.lv/articles/001agt-environment-production-oni-shrine-breakdown)、[Mountain Shrine](https://80.lv/articles/designing-mountain-shrine-environment-in-traditional-east-asian-style)（皆為搜尋摘要）
- Path of Kami devlog：描述傳統日式村落（傳統風格房屋、泥土路、荒廢的地祠）；引擎與工具未證實 — [itch.io devlog（搜尋摘要）](https://itch.io/devlog/251045/process-behind-making-the-village-in-path-of-kami.amp)
- Three.js 日式相關：Sakura Crossing（Three.js 低面數日式郊區）、Keikoku Camp（所有貼圖、網格、音效皆由程式生成的露營遊戲）— [Sakura Crossing wiki](https://github.com/Kenton-GMI/sakura-crossing/wiki)、[Keikoku Camp](https://discourse.threejs.org/t/keikoku-camp-a-camping-sim-where-every-texture-mesh-and-sound-is-generated-in-code/93878)（皆搜尋摘要）
- Shumi Come Home 的軟質美術深度解析（Game Developer）— [連結](https://gamedeveloper.com/art/deep-dive-cultivating-the-soft-art-of-shumi-come-home)（僅見標題，內容未讀）

### Inferences
- Keikoku Camp 與本專案「程式碼建模」路線相近，值得日後實際閱讀其貼文作為參考。

### Gaps
- 上市獨立日式遊戲（例如鳥居、竹林、江戶村）的場景建置細節與工時：查不到。
- 以上多數條目只讀到搜尋摘要；若網域放行（gamedeveloper.com、80.lv、itch.io、unity.com、studio.blender.org），建議補讀全文。
