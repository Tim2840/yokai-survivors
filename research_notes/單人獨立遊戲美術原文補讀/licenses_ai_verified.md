# 授權原文補讀與 AI 議題查證（查證日期 2026-12-18，第二輪：多數網域已可用 curl 讀到原文）

> 標記：**【原文讀到】** = 本次 session 直接抓到頁面全文；**【搜尋摘要】** = 只有搜尋結果片段；**查不到** = 抓不到。
> 第二輪仍抓不到（proxy 回 403「session 網路設定不允許此主機」）：support.unity.com、docs.ambientcg.com（ambientcg.com/license 302 轉到此）、olde-tinkerer.itch.io、reodesuxz.itch.io、kobo-assets.itch.io、elliottfhotmailfr.itch.io（Hanamori 作者頁）、thenevel.itch.io、www.blendernation.com。sketchfab 部落格回 HTTP 202 空內容。itch.io 多個 tag 頁偶回 429（未繞過）。

## 授權原文逐項查證

### Takeaway
Kenney、Quaternius（第一輪）、Poly Haven、KayKit（itch 頁）、Synty 皆已讀到原文：Kenney／Poly Haven／KayKit 為 CC0，符合專案規則；Synty 是自訂授權，明文禁止把素材當庫存素材散布或分享給第三方再用，且不得把原檔分享到團隊外，**與公開 GitHub 放原檔衝突，不可用**。Unity Asset Store、Sketchfab、ambientCG、Poly Pizza、OGA-BY 定義仍查不到原文。

### Cited Findings
- **Kenney【原文讀到】**：「all game assets on the asset pages are public domain licensed (CC0).」「Attribution is not required.」 — [Kenney Support](https://kenney.nl/support)
- **Quaternius FAQ【原文讀到】**：每包 CC0 或 QAL；「The only difference is that QAL does not allow direct reselling.」；「You can use any of them without the need for attribution in commercial, educational, and personal projects.」 — [Quaternius FAQ](https://quaternius.com/faq.html)
- **Quaternius QAL【原文讀到，經工具摘要，僅一句為逐字引號】**：全球、免版稅、非專屬、永久；「No attribution is required」；第 3 節禁止把素材（即使修改）以獨立項目／素材包／範本再轉售或再散布，也禁止「falsely claim that you created or own the Assets」；第 4 節「We retain all intellectual property rights in the Assets」；原文未談公開 repo 內含原檔是否算再散布。 — [Quaternius License](https://quaternius.com/license.html)
- **Synty One Time Purchase Licence【原文讀到，頁面標示 "As at 9 July 2026"】**：
  - 授權範圍：「to incorporate the Asset into Products produced under your direct control」；Product 定義為遊戲等。
  - 「You must not share the source files of any Assets outside your team.」
  - 「you must not distribute our Assets as stock images or stock art (2D or 3D) or otherwise share them for re-use by third parties.」
  - 禁止用途含：「Inclusion in datasets utilised by Generative AI Programs」、「Generation of 3D models utilising Generative AI Programs」、「You may not upload source files or models to third party services for the purpose of 3D model generation.」
  - 另有每份授權含五個團隊席位、需購買足夠席位、可稽核。
  — [Synty One Time Purchase Licence](https://syntystore.com/pages/one-time-purchase-licence)
- **Poly Haven【原文讀到】**：「Our assets are all licensed as CC0」；「You can use our assets for any purpose, including commercial work. You do not need to give credit or attribution」；「You can redistribute them … or even in a product you sell.」（網站本身另有 ToS，禁未經許可的爬取，但素材為 CC0。）—[Poly Haven License](https://polyhaven.com/license)
- **KayKit（Kay Lousberg）【原文讀到】**：
  - 作者頁：「I make 3D Game Assets, mostly for free」；整套「The Complete KayKit」$99（-34% 折扣中顯示）；Mystery Monthly 角色包約 $13.39。—[Kay Lousberg itch](https://kaylousberg.itch.io/)
  - Adventurers 與 Dungeon Pack 頁「Asset license: Creative Commons Zero v1.0 Universal」；「Free for personal and commercial use, no attribution required. (CC0 Licensed)」；「But please don't resell unmodified copies or claim them as your own.」；標示「No generative AI was used」；Adventurers：Free 2.0（12 MB）免費，Extra 2.0 付 $3.97 起，Source Files 付 $5.97 起（Dungeon Pack 價格階層相同）。—[Adventurers](https://kaylousberg.itch.io/kaykit-adventurers)、[Dungeon Pack](https://kaylousberg.itch.io/kaykit-dungeon-pack)
  - 作者目錄（頁面連結清單）未見和風／日式專屬包（推論自清單，未逐頁讀）。
- **DarkcomDev Sinto Shrine Essentials【原文讀到】**：售價 $10.49 USD 起、須購買才能下載；20 個低多邊形模型（橋、金屬燈籠、石燈、龍雕、手水舍外的紅色消防栓、寺鐘、祭典太鼓、郵筒），單一材質圖集，頂點總數 7,339；標籤含 "No AI"，「No generative AI was used」；釋出日 2025-04-21。**頁面上未顯示授權欄**（無 CC0／CC-BY 字樣），付費商用素材，視為不符專案規則（推論）。—[Sinto Shrine Essentials](https://darkcomdev.itch.io/sinto-shrine-essentials)　Japanese Graveyard 頁本次未抓，查不到。
- **Unity Asset Store EULA／support 文章**：查不到（support.unity.com 被 proxy 擋）。第一輪的「不得讓他人抽出」引文仍是搜尋摘要，不可當原文。 — [網址](https://support.unity.com/hc/en-us/articles/34387186019988)
- **Sketchfab CC 說明**：查不到（HTTP 202 空內容）。 — [網址](https://sketchfab.com/blogs/community/an-introduction-to-creative-commons-licenses)
- **ambientCG**：查不到 CC0 字樣（302 轉向 docs.ambientcg.com，被擋）。 — [網址](https://ambientcg.com/license)
- **Poly Pizza、OGA-BY 3.0 定義**：查不到（第一輪 403／無法解析，本輪未重試成功）。 — [Poly Pizza](https://poly.pizza/docs/press)、[OGA-BY](https://static.opengameart.org/OGA-BY-3.0.txt)

### Inferences
- Synty 的「不得分享給第三方再用」＋「原檔不得分享團隊外」使「公開 GitHub 放 glb／fbx」幾乎必然違反條款；且禁止把其模型用於 AI 3D 生成（與本專案 Meshy 路線無關，但若把 Synty 模型當參考圖餵 AI 就違反）。（推論，依上列原文）
- KayKit 與 Poly Haven 都是明確 CC0，可進 `LICENSES.json`；KayKit 風格偏西式奇幻、非和風。
- QAL 雖寬鬆，但專案只收 CC0／CC-BY／OGA-BY，仍建議只收 Quaternius 的 CC0 包。（推論）

### Gaps
- Unity、Sketchfab、ambientCG、Poly Pizza、OGA-BY 原文；DarkcomDev Japanese Graveyard；需放行 support.unity.com、docs.ambientcg.com、sketchfab.com 內文、static.opengameart.org。

## itch.io 和風 CC0／低多邊形資產搜尋

### Takeaway
itch.io 的 tag 篩選頁讀到了。「CC0＋japanese」共 3 筆全是 2D；「CC0＋shrine」0 筆；「CC0＋samurai」3 筆，其中 3D 的是 Hanamori 兩包（$5、標 CC0）。大量日式 3D 包存在（tag 3D＋japanese 共 409 筆），但授權需逐頁確認，多為付費或自訂。

### Cited Findings
- **tag CC0＋japanese（3 筆，全 2D）**：Sengoku Pixel Pack（willYEE，4,500+ CC0 像素精靈，含妖怪、頭目、地形）、Wafu Town 16x16 Tileset（keimori-lab，free, CC0）、Hiragana/Katakana PNG/SVG（ScaerieTale）。標籤說明：「Released under the Creative Commons Zero (CC0) public domain dedication: free to use, modify and redistribute … including commercially, without attribution.」【原文讀到】 — [itch tag-cc0/tag-japanese](https://itch.io/game-assets/tag-cc0/tag-japanese)
- **tag CC0＋shrine：0 筆**【原文讀到】 — [itch](https://itch.io/game-assets/tag-cc0/tag-shrine)
- **tag CC0＋samurai（3 筆）**【原文讀到】：Sengoku Pixel Pack（2D）；**Hanamori Characters – Animated Samurai Low Poly Pack**（BennyTheHeal，$5，六個動畫低多邊形武士時代角色、8 動畫、6 武器，GLB、FBX、Godot demo、CC0）；**Hanamori – Samurai-Era Japan 3D Kits (CC0)**（BennyTheHeal，$5，五套可拼接低多邊形：村、城、道場、山路、港）。 — [itch tag-cc0/tag-samurai](https://itch.io/game-assets/tag-cc0/tag-samurai)；作者頁連結為 elliottfhotmailfr.itch.io/hanamori、/hanamori-characters（頁面被 proxy 擋，未讀到內文與授權欄，授權僅依列表描述）
- **tag 3D＋japanese 共 409 筆**【原文讀到列表，未逐頁讀授權】，與鳥居／神社相關者：reodesuxz「Low Poly Japanese Shrine Pack – Free 3D Assets」（29 個免費模型：鳥居、塔、燈籠、櫻樹、枯山水）、「Low Poly Japanese Town Pack – Free」（31 個，含鳥居、神社）、Kobo Assets「Low Poly Feudal Japan Kit」（493 模型，Start free，-30%）、DarkcomDev（見上，$10.49）、heyheythere「PSX Japanese Town Kit」$5.94。**以上皆未讀到授權欄（reodesuxz／kobo 被 proxy 擋）**，不可假設為 CC0。 — [itch tag-3d/tag-japanese](https://itch.io/game-assets/tag-3d/tag-japanese)
- **olde-tinkerer Torii Gate**：頁面被 proxy 擋（403），查不到授權與價格；第一輪只有搜尋摘要。 — [網址](https://olde-tinkerer.itch.io/torii-gate)
- tag-cc0/tag-3d、tag-yokai、tag-torii：HTTP 429，未重試，查不到。

### Inferences
- 3D、和風、**明確 CC0** 的選項目前只確認 Hanamori（兩包各 $5）。其「CC0」來自 itch tag 篩選結果，單頁授權欄未讀，採用前需先開頁面確認授權欄與 AI 欄位。
- 鳥居／神社可自建（Blender）或先確認 reodesuxz 免費包授權後再決定。

### Gaps
- Hanamori、reodesuxz、Kobo 單頁授權欄與格式（皆被擋）；妖怪類 3D CC0 包（tag-yokai 429）。

## AI 議題：Steam、Indie Game Awards、AI 汙名

### Takeaway
三篇 PC Gamer 文章原文已讀到：Valve 2026-01 表單只要求揭露「隨遊戲出貨且玩家會消費」的生成式 AI 內容（含行銷素材），幕後效率工具不是重點；IGA 因開發中使用生成式 AI 而撤銷 Clair Obscur 兩個獎；Game Oracle 資料分析顯示揭露用 AI 的遊戲在控制變因後評論數少約 53%。

### Cited Findings
- **Steam 揭露表單【原文讀到】**（Andy Chalk，2026-01-16）：Valve 現在指明，發行者須揭露預先生成的 AI 素材「only when used in marketing materials or content that 'ships with your game, and is consumed by players.'」；文章解讀為不管幕後提升效率的 AI 工具（可能含程式輔助）；表單分兩類：Pre-generated（遊戲內以 AI 工具輔助創作的內容）與 live-generated（遊戲運行時生成）；Pre-generated 內容適用與非 AI 內容相同的規則；live-generated 需說明防護措施；Valve 另在 Steam overlay 加了讓玩家檢舉即時生成非法內容的按鈕。Simon Carless 引述表單：「Efficiency gains through the use of [AI powered dev tools] is not the focus of this section.」 — [PC Gamer](https://www.pcgamer.com/software/ai/steam-updates-ai-disclosure-form-to-specify-that-its-focused-on-ai-generated-content-that-is-consumed-by-players-not-efficiency-tools-used-behind-the-scenes/)
- **Indie Game Awards／Clair Obscur【原文讀到】**（Justin Wagner，2025-12-21）：IGA 於 12 月 18 日頒給 Sandfall 的 Game of the Year 與 Best Debut Game，後來追溯取消資格；Mike Towndrow：「We have a hard stance against gen AI in videogames」，並稱 Sandfall 在首映日確認製作中用了生成式 AI，且先前提交時曾同意沒有用；新得主：Best Debut Game 為 Sorry We're Closed、Game of the Year 為 Blue Prince；文章另述玩家在遊戲發售數日內就發現疑似 AI 生成貼圖，之後被修補說明為 "placeholder texture"。 — [PC Gamer](https://www.pcgamer.com/games/rpg/indie-game-awards-pulls-two-awards-from-clair-obscur-over-generative-ai-use-we-have-a-hard-stance-against-gen-ai-in-videogames)
- **AI 汙名約 53%【原文讀到】**（PC Gamer，2026-06-21，轉述 Game Oracle／Ross Burton 部落格）：取樣 2025-01～10 發售的 9,879 款遊戲（排除垃圾與純商業作品及免費遊戲），17.9% 揭露使用 AI；整體上沒揭露 AI 的遊戲評論略多、至少 100 則評論者中位數評分約高 4%；控制發行商、開發者經驗與遊戲類型後：「developers using AI see a ~53% reduction in reviews」；效果在較大、較有名的開發者上更明顯；報告稱「for low-quality games, AI makes no difference. But for high-potential games, the 'AI Stigma' is real」；亦舉 The Finals 為廣泛使用 AI 仍成功的例子。注意這是單一分析師的相關性研究（報告自己以控制變因處理，未稱因果證明），樣本排除免費遊戲。 — [PC Gamer](https://www.pcgamer.com/software/ai/data-analyst-finds-ai-stigma-on-steam-can-reduce-the-number-of-reviews-a-game-gets-by-around-53-percent-and-the-reviews-it-does-get-are-more-negative/)
- 同一篇另述：Epic 的 Tim Sweeney 主張商店不該用 AI 揭露標籤；Clair Obscur 與 Crimson Desert 儘管使用 AI 佔位素材仍熱賣。 — 同上（兩篇 PC Gamer）
- **【搜尋摘要，未讀原文】** Shrine's Legacy 被指控用 AI 而遭洗負評；Fragpunk、Heartopia、Big Walk 爭議。 — [PC Gamer](https://www.pcgamer.com/games/rpg/rpg-dev-pushes-back-against-steam-review-ai-accusations-we-poured-years-of-our-lives-into-this-game-and-only-worked-with-real-human-artists-on-everything)；[OpenCritic](https://opencritic.com/news/13776/fragpunk-s-alleged-use-of-ai-art-is-turning-players-away-from-the-game)
- **itch.io 現在有 AI 標示欄**：tag 頁出現篩選「AI Assistance: No AI／AI Assisted／AI Graphics／AI Text／AI Code」，素材頁有「No generative AI was used」欄位【原文讀到】。 — [itch tag 頁](https://itch.io/game-assets/tag-cc0/tag-japanese)、[KayKit Adventurers](https://kaylousberg.itch.io/kaykit-adventurers)

### Inferences
- 本專案若用 Meshy 等 AI 轉 3D 並出貨在遊戲內，屬 Steam 表單「pre-generated、隨遊戲出貨」類，需揭露（依 PC Gamer 轉述，未讀 Valve 原表單）。
- AI 汙名風險集中在「高潛力遊戲」，且資料為相關性；藝術風格被誤認為 AI 也有風險（Shrine's Legacy 案例僅摘要）。

### Gaps
- Valve 原始表單文字、Game Oracle 原報告、GamesRadar 文章均未讀。
