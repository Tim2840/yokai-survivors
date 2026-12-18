# 單人／近單人獨立開發者：風格化 3D 遊戲的美術產出方式（案例研究）

> 研究限制（請報告撰寫者務必知道）：本次 WebFetch 對 blog.playstation.com、gamedeveloper.com、gamedevreport.beehiiv.com 等網域解析失敗（沙盒網路未放行），所以**只能使用 WebSearch 回傳的摘要**，無法打開原文核對逐字引述。因此下面沒有任何「逐字直接引語」，全部是搜尋摘要的轉述；凡搜尋沒給出內容的一律寫「查不到」。需要原文時，要先在環境網路設定放行上述網域。

## 問題一：各遊戲的美術是自製、買素材包、外包還是 AI？用了什麼工具？

### Takeaway
能查到明確工具資訊的只有少數：Vampire Survivors（用現成素材包起家，Phaser 引擎）、Halls of Torment（3ds Max → Blender、Photoshop、Godot，但團隊不是純單人）、Valheim（開發者自認 3D 美術不強，刻意選容易產出的風格）。Megabonk、Lethal Company、Schedule I、Bloodthief、Brotato 的實際美術工具鏈，本次搜尋「查不到」確切來源。

### Cited Findings
- **Megabonk（Vedinad，單人，Unity，2025/09/18 發售）**：搜尋摘要指出為單人開發、Unity 製作、2025 年 9 月 18 日發售 — [Wikipedia: Megabonk](https://en.wikipedia.org/wiki/Megabonk)
- Megabonk 自 2024 年 8 月起在 Unity 開發，並以 YouTube devlog 記錄；第一支 devlog 「I'm Making Vampire Survivors but 3D | Game Devlog #1」為 2025-02-26 — 搜尋摘要，來源為 [Vedinad (YouTube Fandom)](https://youtube.fandom.com/wiki/Vedinad)、[Megabonk Wikipedia](https://en.wikipedia.org/wiki/Megabonk)（此為二手整理，未打開原文核對）
- Megabonk 的角色為低多邊形造型，帶有類似停格動畫的卡頓感；摘要稱做法是「複製動畫影格並用 vertex shader」 — 同上搜尋結果（二手摘要，原始出處未驗證）。PC Gamer 形容為「像素藝術與粗獷 3D 模型的混合」 — [PC Gamer](https://www.pcgamer.com/games/roguelike/a-slot-machine-for-gags-disguised-as-a-vampire-survivors-like-is-taking-over-steam-and-im-just-as-addicted-to-pulling-the-lever-as-the-other-90k-people-playing-it/)
- 有人在 GitHub 以 PR 仿製 Megabonk 風格，描述其配方：每個模型上蓋一層粗像素貼圖、天空、描邊、輕微 bloom、調色與暈影（vignette） — [nickddev5/oldgods PR #4](https://github.com/nickddev5/oldgods/pull/4)（這是第三方仿製者的描述，不是原作者說法）
- 開發者身分匿名；「Vedinad 就是 Karlson/Muck 作者 Dani」僅為粉絲推測，未獲證實 — [Wikipedia: Megabonk](https://en.wikipedia.org/wiki/Megabonk)、[Sportskeeda](https://www.sportskeeda.com/esports/who-creator-megabonk-danidev-conspiracy-explored)
- **Vampire Survivors（Luca Galante，Phaser）**：用 Phaser（HTML5 開源引擎）做出基礎，一開始用預設／現成素材；其中一包素材包是 Castlevania 風格的 sprite，Galante 說他確認過沒有直接從 Castlevania 盜取；2022 年曾徵求「專業像素美術」來增加一致性 — [Game Developer](https://gamedeveloper.com/design/vampire-survivors-development-sounds-like-an-open-source-fueled-fever-dream)、[PC Gamer](https://www.pcgamer.com/vampire-survivors-didnt-rip-off-castlevania-sprites-after-all)、[Wikipedia](https://en.wikipedia.org/wiki/Vampire_Survivors)。素材包名稱與作者：查不到。
- **A Short Hike（Adam Robinson-Yu）**：解析度風格源自以 Game Boy 160x144 為題的 game jam；低解析度讓遠景不需太細也有細節感；色盤直接取樣自加拿大地盾秋季照片；有「低多邊形＋極少貼圖＋像素濾鏡（非正方形像素）」的分層做法描述；並提供像素大小選項給不喜歡的玩家 — 彙整自 [PlayStation Blog（作者本人）](https://blog.playstation.com/2021/08/05/crafting-a-tiny-open-world-a-look-behind-the-scenes-at-the-creation-of-a-short-hike/)、[Edge/PressReader](https://www.pressreader.com/australia/edge/20200813/281556588171738)、[Game Developer: Road to the IGF](https://www.gamedeveloper.com/disciplines/road-to-the-igf-adam-robinson-yu-s-i-a-short-hike-i-)、[itch.io 貼文](https://itch.io/post/1668507)（這些為搜尋摘要，未打開原文；建模軟體名稱：查不到）
- **Halls of Torment（Chasing Carrots，團隊非單人）**：目標為 90 年代中期預渲染（類 sprite）像素復古風；團隊自 3ds Max 轉到 Blender（「因為想學 Blender」）；工具列：3ds Max、Blender、Photoshop、Godot；前作 Good Company 用 Unity，本作改 Godot — [Polycount 討論](https://polycount.com/discussion/comment/2800486)、[Polycount 討論](https://polycount.com/discussion/comment/2795315)、[Godot showcase](https://godotengine.org/showcase/halls-of-torment/)、[W4 Games 訪談](https://www.w4games.com/blog/w4-games-news-1/interview-with-chasing-carrots-developer-of-halls-of-torment-120)（摘要層級）
- **Valheim（Iron Gate；起初 Richard Svensson 預計一人做，後來 5 人，1.0 時 8 人）**：Svensson 自稱不是強的 3D 美術，需要一種能快速產出的風格；他更在意構圖與光照而非貼圖品質與多邊形數；氛圍大量來自樹木周圍光影、天氣與霧 — [PCGamesN](https://www.pcgamesn.com/valheim/indie-game-works-chapter)、[Screen Rant](https://screenrant.com/valheim-good-graphics-lighting-low-resolution-textures/)、[Sportskeeda（Robin Eyre）](https://widgets.sportskeeda.com/esports/news-the-story-deathsquitoes-rule-cool-valheim-s-journey-robin-eyre-art-director-creative-lead-sportskeeda-exclusive)、[GamesBeat（8 人）](https://gamesbeat.com/?p=334184)（摘要層級；Sportskeeda 等為二手，需回原訪談核對）
- **Tiny Glade（Pounce Light，2 人：Anastasia Opara、Tomasz Stachowiak）**：從「程序式牆壁產生器」的週末專案起家；以程序化規則（procedural）取代手工逐件建模，工具設計目標是「像玩具」；用 Rust 與 Bevy — [80.lv 訪談](https://80.lv/articles/exclusive-tiny-glade-developers-discuss-bevy-proceduralism-publishers-cozy-games)、[indie-games.eu](https://indie-games.eu/en/?p=11764)（摘要層級）
- **Brotato（Blobfish／Thomas Gervraud，單人工作室）**：搜尋只確認為單人開發、2025 年 9 月由 Evil Empire 接手開發；第三方粉絲站稱他兼任美術但非官方 — [Wikipedia](https://en.wikipedia.org/wiki/Brotato)（美術自製或外包：**查不到可靠來源**）
- **Schedule I（TVGS）**：單人起家、Unity；後來成立辦公室並徵 3D/技術美術 — [PC Gamer](https://www.pcgamer.com/games/life-sim/schedule-1-developer-tvgs-is-an-actual-game-studio-now-with-an-office-desks-and-a-new-guy-named-rob-by-the-end-of-the-year-there-will-likely-be-4-people-working-on-schedule-1)。其美術來源（自製／Asset Store／外包）：**查不到**。
- **Lethal Company（Zeekerss，單人，Unity）**：搜尋僅得「偏好氣氛與美術風格多於華麗寫實」「低多邊形資產＋現代渲染技術混合」之類評述 — [Dot Esports](https://dotesports.com/indies/news/who-made-lethal-company-developers-explained)、[The Nerd Stash](https://thenerdstash.com/lethal-company-shows-the-timeless-power-of-low-poly-horror/)。是否 Blender、是否買素材：**查不到**。
- **Bloodthief（Blargis）**：主要受 Quake 的低解析度美學啟發，開發者為業餘時間開發的軟體工程師 — [Eneba](https://www.eneba.com/hub/?p=24877)。工具：**查不到**。
- Dome Keeper、Unpacking、Dredge、Content Warning、Peak、Ball x Pit：**本次沒有搜尋到，查不到**。

### Inferences
- 「單人成功作」的共同點是：不追求精細，而是選一個「資產數量與精度要求低」的風格（低解析度、粗像素貼圖、低模），再靠光照／後製補質感（Short Hike、Valheim、Megabonk 的仿製配方）。
- 對本專案（Three.js、程式建模＋Blender 腳本）而言，最可借用的是：粗像素貼圖覆蓋、描邊、調色、暈影、bloom 等「後製統一風格」配方，以及 Tiny Glade 的程序化思路（與我們「程式碼建模」路線同向）。這是推論，不是來源直接結論。

### Gaps
- Megabonk 作者本人對美術工具鏈（Blender？自製？買素材？）的第一手說法：沒找到。需要看 YouTube devlog 本身。
- Lethal Company、Schedule I、Brotato、Bloodthief、Dome Keeper 的美術來源（自製／素材商店／外包／AI）：沒找到。
- 是否有 AI 輔助美術的單人成功案例：本次沒搜尋，查不到。
- 無法打開原文（網域被擋），所有「摘要層級」項目都建議之後回原文核對。

## 問題二：用了哪些風格選擇讓有限的美術看起來一致？

### Takeaway
被反覆提到的手法：低解析度或像素化後製、極簡貼圖、取樣自真實照片的調色盤、重光照與霧（比多邊形更重要）、預渲染 sprite 風。

### Cited Findings
- 低解析度渲染，讓遠景不必細緻也有細節感；色盤取自真實照片；可調像素大小 — A Short Hike，出處見上（[PlayStation Blog](https://blog.playstation.com/2021/08/05/crafting-a-tiny-open-world-a-look-behind-the-scenes-at-the-creation-of-a-short-hike/)、[Edge](https://www.pressreader.com/australia/edge/20200813/281556588171738)）
- 構圖與光照優先於貼圖與多邊形數，氛圍來自光影、雨、霧 — Valheim，出處見上（[PCGamesN](https://www.pcgamesn.com/valheim/indie-game-works-chapter)）
- 粗像素貼圖＋描邊＋bloom＋調色＋暈影 — Megabonk 風格的仿製配方（[GitHub PR](https://github.com/nickddev5/oldgods/pull/4)）
- 90 年代預渲染 sprite 風（3D 做好再渲染成 2D）— Halls of Torment（[Polycount](https://polycount.com/discussion/comment/2800486)、[Godot showcase](https://godotengine.org/showcase/halls-of-torment/)）
- 以 Quake 式低解析度美學 — Bloodthief（[Eneba](https://www.eneba.com/hub/?p=24877)）
- 新增美術時以「消除不一致」為目標：Vampire Survivors 後期請像素美術統一（[Game Developer](https://gamedeveloper.com/design/vampire-survivors-development-sounds-like-an-open-source-fueled-fever-dream)、[PC Gamer](https://www.pcgamer.com/uk/vampire-survivors-creator-didnt-have-a-vision-when-he-started-making-the-game-that-allowed-him-to-quit-his-job/)）

### Inferences
- 與本專案「乾淨卡通＋描邊＋高飽和」方向一致時，可考慮把 `?look=jrpg` 一類的像素化或「粗貼圖覆蓋」當作可選的統一手段。純推論。

### Gaps
- 剪影與有限色盤的具體單人案例（例如專門談剪影可辨識度的訪談）：沒找到。

## 問題三：美術花了整個專案多少比例？是否聘請自由工作者做主視覺／UI／封面？

### Takeaway
本次搜尋幾乎沒有查到可靠的時間比例或外包資訊，只有 Vampire Survivors 後期補請像素美術、Schedule I 與 Brotato 成功後擴編的零星記錄。

### Cited Findings
- Vampire Survivors：2022 年找「專業像素美術」增加一致性 — 見上
- Brotato：成功後計畫組建團隊，2025 年 9 月 Evil Empire 接手開發 — [Wikipedia](https://en.wikipedia.org/wiki/Brotato)；[Gamespress（2023）](https://www.gamespress.com/Brotato-10-Release)
- Schedule I：成功後擴編並招募 3D/技術美術 — [PC Gamer](https://www.pcgamer.com/games/life-sim/schedule-1-developer-tvgs-is-an-actual-game-studio-now-with-an-office-desks-and-a-new-guy-named-rob-by-the-end-of-the-year-there-will-likely-be-4-people-working-on-schedule-1)

### Inferences
- 一個模式：先單人用最省美術的風格做出成功原型，爆紅後才補美術人力。這是由上述零星案例歸納，樣本太少，信心低。

### Gaps
- 美術占整體開發時間比例、封面／UI 外包費用：全部「查不到」。

## 問題四：有哪些 postmortem、GDC 演講、devlog、訪談可以回頭讀？（待讀清單）

### Takeaway
以下是本次搜尋到、值得之後放行網域後打開原文的來源；本次尚未讀原文。

### Cited Findings
- A Short Hike 的 GDC 2020 postmortem（Adam Robinson-Yu）及作者本人在 PlayStation Blog 的文章 — [PlayStation Blog](https://blog.playstation.com/2021/08/05/crafting-a-tiny-open-world-a-look-behind-the-scenes-at-the-creation-of-a-short-hike/)；[Game Developer: Road to the IGF](https://www.gamedeveloper.com/disciplines/road-to-the-igf-adam-robinson-yu-s-i-a-short-hike-i-)
- Vampire Survivors 開發經過 — [Game Developer](https://gamedeveloper.com/design/vampire-survivors-development-sounds-like-an-open-source-fueled-fever-dream)
- Tiny Glade 兩位開發者訪談 — [80.lv](https://80.lv/articles/exclusive-tiny-glade-developers-discuss-bevy-proceduralism-publishers-cozy-games)
- Halls of Torment 訪談 — [W4 Games](https://www.w4games.com/blog/w4-games-news-1/interview-with-chasing-carrots-developer-of-halls-of-torment-120)、[FullCleared](https://fullcleared.com/?p=16901)、[80.lv](https://80.lv/articles/halls-of-torment-a-survival-roguelite-with-90s-visual-style/)
- Megabonk：Vedinad 的 YouTube devlog 本身（第一支 2025-02-26）與 Game Dev Report 文章 — [Game Dev Report](https://gamedevreport.beehiiv.com/p/can-you-make-megabonk-8mil-or-do-players-like-pixel-art)
- Valheim：[PCGamesN](https://www.pcgamesn.com/valheim/indie-game-works-chapter)、[Inverse](https://inverse.com/gaming/valheim-devs-interview-breath-of-the-wild-skyrim)

### Inferences
- 對本專案最有價值的待讀順序：A Short Hike（後製統一風格）→ Megabonk devlog（同類型 survivors-like、3D）→ Tiny Glade（程序化）。

### Gaps
- 以上全部尚未讀到原文，無逐字引語。
