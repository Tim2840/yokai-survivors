# 單人開發者如何使用現成 3D 素材包與免費素材庫（風格化／低多邊形／和風，Three.js + glTF 網頁遊戲）

> 研究說明：本次研究環境的網路白名單很窄，許多官方頁（syntystore.com、unity.com、dev.epicgames.com、kaylousberg.itch.io、sketchfab.com、polyhaven.com、poly.pizza/about、opengameart.org/content/faq）無法直接抓取（DNS 解析失敗或 403）。因此下列多數授權描述來自「搜尋結果摘要」與少數成功抓到的官方頁（Kenney、Quaternius）。凡未能讀到授權原文者，一律標明「未讀到原文」，**正式採用前請人工到各素材頁確認授權原文**。
> 專案規則：只收 CC0、CC-BY、OGA-BY；SA、GPL、NC 不用。下面每節都標「符合專案規則？」。

## 一、主要素材來源：授權條款、價格、技術適配（能不能放進「建置檔公開可下載」的網頁遊戲）

### Takeaway
Kenney、Quaternius（CC0 套件）、KayKit 免費包、Poly Pizza 的 CC0 項目、Poly Haven／ambientCG 最符合專案規則且對網頁遊戲零風險；Synty、Unity Asset Store、Fab 標準授權屬「專有授權」，不在專案允許的 CC0／CC-BY／OGA-BY 清單內，且對「玩家可從網頁建置檔抽出素材」有明確或疑似限制，不建議採用。

### Cited Findings

**Kenney（CC0）— 符合專案規則**
- 官方支援頁寫明：「all game assets on the asset pages are public domain licensed (CC0)」，「You're free to use them, even in commercial projects」，且「Attribution is not required」（建議但不強制標示 Kenney）。 — [Kenney Support](https://kenney.nl/support)
- 3D 套件清單含 Animated Characters、Mini Characters、Mini Shop、City Kit 等；該頁未列出日式／亞洲 3D 套件，也未顯示檔案格式（glTF 是否提供：此頁查不到）。 — [Kenney 3D 列表](https://kenney.nl/assets?q=3d)

**Quaternius（CC0 或 QAL）— CC0 套件符合；QAL 套件需逐包確認，不建議收**
- 官方 FAQ：「each kit uses either CC0 or the QAL License. The only difference is that QAL does not allow direct reselling.」；可在商業、教育、個人專案使用，不需標示（「credit is always appreciated」）。 — [Quaternius FAQ](https://quaternius.com/faq.html)
- 該 FAQ 未提及日式／忍者／妖怪套件。 — 同上
- QAL 條文原文未讀到（查不到）；因專案只收 CC0／CC-BY／OGA-BY，QAL 包應視為「不確定、先不用」，除非逐包確認為 CC0。

**KayKit（Kay Lousberg）— 免費包 CC0，符合專案規則**
- 搜尋結果摘要：免費 Adventurers 包為有骨架、有動畫的低多邊形角色（25+ 配件），含 .FBX 與 .GLTF，授權 CC0；作者請求勿轉售未修改版本或據為己有。Dungeon Remastered 有 200+ 件，亦 CC0；舊版 Dungeon Pack 提供 FBX/OBJ/DAE/GLTF。 — [KayKit Adventurers](https://kaylousberg.itch.io/kaykit-adventurers)、[KayKit Dungeon Remastered](https://kaylousberg.itch.io/kaykit-dungeon-remastered)、[KayKit Dungeon](https://kaylousberg.itch.io/kaykit-dungeon)（以上為搜尋摘要，官方頁本次無法直接開啟，原文未讀到）
- 付費「Extra」層級增加角色與替代貼圖（價格：查不到）。 — [KayKit Adventurers](https://kaylousberg.itch.io/kaykit-adventurers)
- Kay Lousberg 的 City Builder Bits 在 Poly Pizza 上標示 Public Domain (CC0)。 — [Poly Pizza bundle](https://poly.pizza/bundle/City-Builder-Bits-1wLdnIddSx)
- 注意：KayKit 的「付費／Extra」內容授權是否為 CC0：查不到，採用前須確認。

**Poly Pizza — 逐模型標示 CC0 或 CC-BY，符合專案規則（須逐檔記錄）**
- 站方 fact sheet：7000+ 精選 CC 與公有領域低多邊形模型。 — [Poly Pizza Fact Sheet](https://poly.pizza/docs/press)
- 第三方整理：多數為 CC-BY、部分 CC0，逐模型顯示；免帳號直接下載；預設 .glb；CC-BY 4.0 需署名創作者。 — [Cinevva 2026 免費 3D 站整理](https://app.cinevva.com/guides/free-3d-model-sites)（二手來源）
- 風格不一（匯集不同作者），混用時需做統一（見第四節）。

**Sketchfab — CC0／CC-BY 可用；NC、ND、SA、Editorial 排除**
- Sketchfab 說明：CC0 為公有領域；CC BY 可商用但須署名作者與來源；CC BY-NC 不可商用；CC BY-ND 不可修改；CC BY-SA 衍生須同授權；Editorial 授權不可商業或宣傳使用。可下載模型提供原檔與轉出的 glTF／GLB。 — [Sketchfab 授權介紹部落格](https://sketchfab.com/blogs/community/an-introduction-to-creative-commons-licenses)、[Sketchfab 授權頁](https://sketchfab.com/licenses)、[Sketchfab 署名說明](https://help.sketchfab.com/en/articles/16152215-crediting-users-for-3d-model-downloads)（皆為搜尋摘要，原文未讀到）
- 符合專案規則：只限 CC0 與 CC BY（且作者自上傳，須確認非盜用）。ND 對「要修改」的需求不合，建議排除。

**OpenGameArt（OGA）與 OGA-BY**
- OGA-BY 3.0：以 CC-BY 3.0 為基礎、去除「禁止以技術手段阻止再散布」的限制；核心仍是署名；可轉為 CC-BY 3.0；CC 並未背書。 — [OGA OGA-BY FAQ（搜尋摘要）](https://opengameart.org/node/39445)；授權全文位於 static.opengameart.org/OGA-BY-3.0.txt（本次未取得）
- OGA 的 FAQ 頁本次回 403，無法取得其授權清單原文。
- 符合專案規則：CC0、CC-BY、OGA-BY 項目可用；OGA 上同時有 CC-BY-SA、GPL 項目，須逐項過濾。專案既有的 `scripts/assets/fetch-oga.mjs` 只收 CC0（CLAUDE.md 所述），OGA-BY／CC-BY 項目需手動處理署名。

**Poly Haven／ambientCG**
- Poly Haven 授權頁與 ambientCG 頁本次無法抓取（polyhaven.com DNS 失敗）。依一般知識二者為 CC0，但**本次未取得來源驗證**，標記為「未驗證」。主要提供 HDRI、PBR 貼圖與少量模型（對卡通風格價值有限，較適合天空球／環境光）。

**Synty（POLYGON 系列）— 專有 EULA，不在專案允許清單**
- 搜尋摘要：One Time Purchase 授權為全球、不限引擎／平台；限制為不得把素材當作庫存圖／庫存藝術（2D 或 3D）散布、或以其他方式分享供第三方再利用；可修改，但禁止轉售編輯後的素材。 — [Synty One Time Purchase Licence](https://syntystore.com/pages/one-time-purchase-licence)、[Synty FAQ](https://syntystore.com/community/faq)（搜尋摘要，條文原文未讀到）
- 關於網頁（WebGL）建置檔可被玩家抽出素材：搜尋結果中沒有 Synty 官方明確說法；只有 itch.io 上第三方賣家回答「只要不單獨提供原始素材檔就可以」，**不是 Synty 的立場**。 — [itch.io 討論](https://itch.io/post/16284859)（二手；Synty 官方立場：查不到）
- 和風套件：POLYGON Samurai Pack 在 Unity Asset Store 售 $32.99（245 件 + 7 角色）；POLYGON Samurai Empire $199.99、775+ 預製件。Synty 官網頁面顯示折扣但標示 sold out，價格以現行為準。 — [POLYGON Samurai Pack（Unity）](https://assetstore.unity.com/packages/3d/environments/polygon-samurai-pack-89551)、[Synty Samurai Pack](https://syntystore.com/products/polygon-samurai-pack)、[Samurai Empire](https://syntystore.com/products/polygon-samurai-empire)
- 還有一個「Feudal Japan Megapack」（Unity Asset Store），發行者與授權未查。 — [Feudal Japan Megapack](https://assetstore.unity.com/packages/3d/environments/feudal-japan-megapack-273750)
- 符合專案規則？**否**（專有授權，非 CC0/CC-BY/OGA-BY）；且專案「建置檔公開可下載、GitHub 公開」情境與「不得分享供再利用」直接衝突。

**Unity Asset Store — 專有 EULA，不符合專案規則**
- Unity 官方支援文章（搜尋摘要）：可在其他引擎使用 Asset Store 素材，但須遵守 EULA；「Assets cannot be redistributed as standalone items or in a way that allows others to extract them from your final product.」標準 EULA 不允許把單一素材於大型產品外轉售。 — [Unity Support：Can I use assets from the Asset Store with other engines](https://support.unity.com/hc/en-us/articles/34387186019988-Can-I-use-assets-from-the-Asset-Store-with-other-engines)、[商業遊戲 FAQ](https://support.unity.com/hc/en-us/articles/205623589-Can-I-use-assets-from-the-Asset-Store-in-my-commercial-game)（皆為搜尋摘要；EULA 原文 unity.com/legal/as-terms 本次無法抓取）
- 對網頁遊戲的含意：glb/貼圖放在公開網址等於「他人可抽出」，與上述條文有高度衝突風險（此為推論）。

**Fab（Epic）— 專有「標準授權」，不符合專案規則**
- 搜尋摘要：標準授權可用於任何相容工具（不限 Unreal），分 Personal（營收低於 $100k）與 Professional 兩層；禁止逆向工程；Fab 自己的摘要「不具法律效力」，以 EULA 為準。 — [Fab 授權與定價](https://dev.epicgames.com/documentation/en-us/fab/licenses-and-pricing-in-fab)（搜尋摘要）、[論壇 Fab License](https://forums.unrealengine.com/t/fab-license/2693908.md)
- 「網頁建置檔可被抽出」是否允許：查不到原文。
- Fab 上也有免費或 CC 項目（個別標示），須逐項看；且部分舊免費內容有 Standard License 疑慮。 — [論壇討論](https://forums.unrealengine.com/t/all-free-assets-including-ue-ones-are-now-standard-license-on-fab-meaning-no-commercial-use/2080626)

### Inferences
- 對「公開 GitHub + 公開網頁建置檔」的專案，Synty／Unity／Fab 的商業素材即使可商用，也因「不得讓第三方抽出／再利用」而風險高，與專案「只收 CC0/CC-BY/OGA-BY」規則一致。
- Kenney + KayKit 免費包 + Quaternius CC0 包 + Poly Pizza CC0 篩選，是零授權風險的主力組合；CC-BY 項目要建立署名檔（專案已有 `src/assets/LICENSES.json`）。

### Gaps
- Synty／Unity／Fab EULA 原文、Poly Haven／ambientCG 授權頁、OGA 授權清單：因網路白名單無法讀取原文，只有搜尋摘要。
- Kenney／Quaternius 各包是否提供 glTF、面數、骨架與動畫細節：未讀到逐包資料。
- KayKit 付費層（Extra）授權與價格：查不到。

## 二、和風／妖怪／神社／江戶主題的低多邊形或 Q 版素材

### Takeaway
CC0／CC-BY 等級的和風 3D 素材很稀少；Kenney、Quaternius、KayKit 的主要套件不含和風。可見的和風包多為付費專有授權（itch.io 單包、Fab、Synty）。妖怪專題包幾乎沒有找到可用的公開授權項目，需靠自製（Blender）或 Poly Pizza／Sketchfab／OGA 逐件搜 CC0/CC-BY。

### Cited Findings
- Sinto Shrine Essentials（DarkcomDev，itch.io）：20 個低多邊形神社模型（橋、燈籠、燈、雕刻等），標示 PBR 材質，售價 $30 → $18 起（pay what you want 類）。授權原文：未讀到。 — [Sinto Shrine Essentials](https://darkcomdev.itch.io/sinto-shrine-essentials)
- Japanese Graveyard Asset Pack（DarkcomDev）：22 個模型（墓碑、石柱、狛犬等）；頁面摘要未顯示授權。 — [Japanese Graveyard Asset Pack](https://darkcomdev.itch.io/japanese-graveyard-asset-pack)
- Mini Japan（Ely Dev，itch.io）：標示為「Japanese Village – Tiny Low-Poly Pack」，免費標籤；是否 CC0：未確認。 — [Mini Japan](https://ely-dev.itch.io/mini-japan)
- Japanese Shrine Voxel（seyauni，itch.io）：體素風；授權未查。 — [Japanese Shrine Voxel](https://seyauni.itch.io/japanese-shrine-voxel)
- Fab 上「Low Poly Abandoned Japanese Shrine」（25 件低多邊形廢棄神社與墓地）；發行者稱之後會出更多日式恐怖／妖怪包，非免費。 — [Fab listing](https://www.fab.com/listings/1f3c4e60-1709-455b-ae74-69fd9064b9bc)（搜尋摘要）
- Midnight Misfit Studio「Low Poly Japanese Village Pack」（Unreal 論壇發表）、LowPolyBoy「Samurai Town」：付費。 — [論壇](https://forums.unrealengine.com/t/midnight-misfit-studio-low-poly-japanese-village-pack/2873224)、[論壇](https://forums.unrealengine.com/t/lowpolyboy-samurai-town-asset-pack/2696218)
- Synty POLYGON Samurai Pack／Samurai Empire，見上節（價格 $32.99／$199.99，專有授權）。
- Unity Asset Store 另有 Japanese Shrine Pack 等；授權為 Asset Store EULA。 — [Japanese Shrine Pack](https://assetstore.unity.com/packages/3d/props/exterior/japanese-shrine-pack-184069)
- 搜尋「CC0 yokai low poly」沒有找到明確 CC0 的妖怪專題包。 — [本次搜尋結果](https://itch.io/game-assets/tag-cc0/tag-low-poly)

### Inferences
- 符合專案規則且和風的「現成包」目前幾乎找不到；最可行路線是：以 CC0 通用包（樹、石、燈籠類以外的環境、通用道具）打底，和風關鍵件（鳥居、燈籠、神社、妖怪）用 Blender 自製（與專案現行流程一致）。
- itch.io 的和風付費包授權通常是「自訂 EULA」，多半不含 CC-BY／CC0，除非頁面明寫，否則視為不符規則。

### Gaps
- 沒有找到任何確認為 CC0／CC-BY 的和風神社／江戶包完整清單（itch.io 搜尋頁無法直接爬取）。
- Quaternius、Kenney 是否有未被搜到的和風或忍者套件：未驗證。

## 三、讓混用素材看起來統一的做法（具體例子）

### Takeaway
業界與社群共識：一致性來自「共用調色盤／貼圖圖集、統一材質／著色器、全域後製」，不是來自素材本身；但後製無法修正幾何風格與貼圖密度（texel density）不一致。最有效是把「玩家最常看的」（主角、關鍵 NPC、UI）做原創，背景道具用統一處理後的現成素材。

### Cited Findings
- 重新上色：把混用的素材重新上色到同一調色盤，風格相近時效果明顯；有人為 Kenney、KayKit、TinyTreats 的圖集貼圖做部分重新上色的工具（MIT 授權，2026 年 2 月上架 Godot asset library）。 — [Atlas Recolor（Godot）](https://godotengine.org/asset-library/asset/4780)、[itch.io 討論](https://itch.io/post/15445959)
- 共用調色盤／大圖集：有做包的作者主張「少數、依氛圍分的調色盤」，並用 2048 的共用圖集預留空白供日後加色。 — [itch.io 討論](https://itch.io/post/15447703)
- 共用著色器：論壇使用者表示「所有素材用同一個著色器」是它們看起來融合的原因。 — [itch.io 討論](https://itch.io/post/15450741)
- 小型核心調色盤（4–5 主色 + 少數強調色）、對購入素材重新上色。 — [Wayline：asset pack visual consistency](https://www.wayline.io/blog/unity-asset-pack-visual-consistency)（廠商部落格，視為經驗建議）
- 全域後製調色、bloom；風格化著色器（cel／色階化／像素化）比逐一重製貼圖更省。 — [Unity 論壇：Using shaders/filters to avoid asset flip comments](https://discussions.unity.com/t/using-shaders-filters-to-avoid-asset-flip-comments-to-store-purchases/940283)、[Bugnet：How to avoid the asset store look](https://bugnet.io/blog/how-to-avoid-the-asset-store-look)
- 限制：後製不能修補幾何與貼圖密度不一致；避免鏡頭光暈、色差等會放大不協調的特效。 — [Wayline：Troubleshooting asset pack style clashes](https://www.wayline.io/blog/troubleshooting-asset-pack-style-clashes-solutions)（二手）
- 混合策略：把原創資源投在主角、UI、關鍵 NPC，背景用統一的素材。 — [Wayline：asset packs vs indie visual identity](https://www.wayline.io/blog/asset-packs-vs-indie-visual-identity)（二手）

### Inferences
- 對 Three.js：可用「單一 ShaderMaterial／MeshToonMaterial + 梯度貼圖 + 描邊（反向殼或後製邊緣偵測）+ 統一燈光與色彩分級」，把所有 glb 的材質轉成同一套，這是將上述業界做法在 Three.js 的落地（本專案已有 `cel` 畫面與暖色描線，屬同一方向）。
- 先把 glb 的貼圖換成「單一調色盤色塊貼圖」（頂點色／調色盤 UV）最便宜，也最容易讓多包統一。

### Gaps
- 找不到有公開數據的具體 Three.js／web 專案案例（含面數、貼圖處理流程）；上述多為 Unity／Godot／部落格經驗。
- 無單人開發者「混用 Kenney+Quaternius+KayKit」的完整 postmortem（未找到）。

## 四、玩家與媒體如何看待素材包遊戲（asset flip 汙名）與緩解

### Takeaway
「asset flip」原指幾乎不改素材、低價倉促上架的遊戲；媒體（如 Kotaku）批評詞義已被擴大成「只要用過現成素材」的攻擊語。真正被罵的是「素材未處理、風格不一、可辨識的商店素材」。緩解方式：自訂風格化處理、關鍵角色原創、玩法與識別度明確。

### Cited Findings
- Steam 2017 年清理了 Silicon Echo 等發行者的 173 款 asset flip；維基稱其引發「Steampocalypse」，使多數獨立開發者曝光下降。 — [Wikipedia: Asset flip](https://en.wikipedia.org/wiki/Asset_flip)
- Kotaku 主張定義已被擴大到「任何用過現成素材」，成為被武器化的辱罵語。 — [Kotaku：No, PUBG is not an asset flip](https://kotaku.com/no-pubg-is-not-an-asset-flip-1826935848)
- 辯護：Glass Bottom Games 的 Megan Fox 稱 Sword With Sauce 大賣，而它基本上就是 UE4 的示範／免費角色放在灰色多邊形上。 — [GamesBeat：In defense of asset flips on Steam](https://gamesbeat.com/in-defense-of-asset-flips-on-steam/)（搜尋摘要）
- Unity 論壇警告：購買「可辨識的 Asset Store 素材」會被視為 asset flip。 — [Unity 論壇](https://discussions.unity.com/t/dont-buy-recognizable-asset-store-assets-it-will-be-seen-as-an-asset-flip/928444)
- 事後檢討：一個團隊說因為不敢投資原創美術而讓「夢想專案慢慢死去」。 — [Wayline：asset flip regret](https://www.wayline.io/blog/asset-flip-regret-freebies-killed-sales)（二手）
- Steam 有策展人專門標示 asset flip 遊戲，供玩家避開。 — [PC Games 專題](https://www.pcgames.de/Spiele-Thema-239104/Specials/Asset-Flips-Der-schnelle-Reibach-mit-Fake-Spielen-1353441/)（搜尋摘要）

### Inferences
- 對本專案：Kenney／Quaternius／KayKit 是廣為人知的免費素材，若原樣使用，辨識度高、被貼標籤風險大；以自製和風角色 + 統一著色器 + 場景升級（專案現行方向）可降低風險。
- 汙名與授權是兩件事：CC0 完全可商用，風險在「觀感」，不在法律。

### Gaps
- 沒找到 Reddit r/gamedev／r/IndieDev 原帖的直接引文（搜尋只回傳 itch.io、Unity 論壇、部落格）；也沒有針對「CC0 素材包遊戲」玩家評論的量化資料。
- 沒找到 Game Developer（Gamasutra）的專文。

## 附：符合專案規則速查表

| 來源 | 授權 | 符合專案規則？ | 備註 |
|---|---|---|---|
| Kenney | CC0 | 是 | 無需署名 |
| Quaternius | CC0 或 QAL（逐包） | 僅 CC0 包 | QAL 先不用 |
| KayKit 免費包 | CC0 | 是 | 付費層授權查不到 |
| Poly Pizza | 逐模型 CC0／CC-BY | 是（須署名紀錄） | 風格不一 |
| Sketchfab | 逐模型 | 僅 CC0／CC-BY | 排除 NC/ND/SA/Editorial |
| OpenGameArt | 逐項 | 僅 CC0／CC-BY／OGA-BY | 排除 SA／GPL |
| Poly Haven／ambientCG | 一般為 CC0（本次未驗證） | 待驗證 | 適合 HDRI／貼圖 |
| itch.io 付費和風包 | 多為自訂 | 否（除非頁面標 CC0／CC-BY） | 逐包確認 |
| Synty／Unity Asset Store／Fab 標準授權 | 專有 EULA | 否 | 網頁建置檔可被抽出的衝突 |
