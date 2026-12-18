# 單人／小型獨立開發者如何用 AI 工具產出遊戲美術（2024–2026）

查證日期：2026-12-18。條款與價格會變，下列皆為當日搜尋摘要所見；多數為搜尋結果摘要，未能抓取全文（WebFetch 對 pcgamer.com、gamesradar.com 網域被擋）。

## 1. Image-to-3D / text-to-3D：有沒有已出貨的獨立遊戲、要清理多少、授權

### Takeaway
找不到「用 Meshy／Tripo 出貨且記錄清理工時」的獨立遊戲 devlog；現有資料多為廠商行銷與論壇意見。共識是：道具與背景可用，要骨架動畫的角色仍須手動重拓樸、UV 與貼圖修正。授權上 Meshy 免費方案為 CC BY 4.0（要標示），付費才擁有；Tripo 條款互相矛盾；Hunyuan3D 授權排除歐盟、英國、南韓。

### Cited Findings
- 搜尋未找到任何獨立出貨遊戲的 Meshy／Tripo 清理 devlog，主要是廠商部落格與社群討論。 — [搜尋結果：Tripo cleanup 指南](https://www.tripo3d.ai/blog/explore/ai-3d-model-generator-mesh-cleanup-as-a-postprocess-model)
- Tripo 自家指南建議：全部資產先自動重拓樸，只有主角／角色再手動清理，並靠法線貼圖烘焙。（廠商自述） — [Tripo](https://www.tripo3d.ai/blog/ai-retopology-uv-cleanup-tools-generated-3d-models)
- Scenario 頁面同樣指出 AI 網格以視覺準確為先，動畫或遊戲製作前常需重拓樸。（廠商自述） — [Scenario 3D editing](https://www.scenario.com/features/3d-editing)
- Polycount 有人說把 Meshy、Tripo 輸出放進 UE5，道具與背景資產拓樸與貼圖「尚可用」。（單一論壇貼文，未獨立驗證） — [Polycount](https://polycount.com/discussion/comment/2808487)
- 有開發者做免費 3D 編輯器專修 AI 模型；其測試中兩個真實 Meshy 檔，QuadriFlow 拒絕原始網格、退回 voxel 方案。 — [itch.io 貼文](https://itch.io/t/5500603/i-built-a-free-3d-editor-to-fix-your-messy-ai-models-and-3d-scans)
- Meshy：免費方案輸出為 CC BY 4.0（可商用但需標示 Meshy）；Pro 以上含商用權、擁有輸出；降級後新產出依免費條款。 — [Meshy 說明](https://intercom.help/meshy/en/articles/16102098-can-i-use-meshy-assets-commercially)；[Meshy 定價](https://meshy.ai/pricing)
- Tripo：自家說明稱免費使用者的輸入與輸出權利歸 Tripo（條款 5.2.1），商用需付費；另一頁稱免費為公開模型 CC BY 4.0；另有頁面稱免費不支援商用——自家資料互相矛盾。 — [Tripo 商用說明](https://www.tripo3d.ai/help/privacy-policy/how-to-use-tripo-models-commercially)；[Tripo 部落格](https://www.tripo3d.ai/blog/ai-3d-commercial-use-license)
- Hunyuan3D 2.1 授權的「地域」排除歐盟、英國、南韓；月活超過 100 萬的產品須另向 Tencent 申請授權。 — [Hunyuan3D-2.1 LICENSE](https://gitserver.onethingai.com/ai-models/Hunyuan3D-2.1/raw/branch/main/LICENSE)

### Inferences
- 對本專案（Q 版妖怪角色、要骨架動畫）：AI 生成只適合當「高模參考／雕刻底」，仍需自家 Blender 管線重拓樸（推論，來源只有廠商建議與論壇意見）。
- 若採 Meshy，免費方案須在 `LICENSES.json` 記 CC BY 4.0 並標示；付費可免標示，但需逐月確認「生成當下的方案」（推論自 Meshy 降級規則）。
- 台灣開發者位於 Hunyuan3D 地域內，但若遊戲於歐盟／英國／南韓發行是否受限，條款解讀不明（需法律意見）。

### Gaps
- TRELLIS（MIT？）授權：搜尋未回傳結果，查不到。
- Rodin/Hyper3D、CSM、Luma Genie 的條款與案例：未搜尋到，查不到。
- 風格化 Q 版角色的實際品質評測：查不到獨立來源。
- 已出貨且公開清理工時的獨立遊戲：查不到。

## 2. 2D AI（概念、貼圖、UI、圖示）：風格一致性與授權／版權

### Takeaway
風格一致的主流做法是「自訓模型／LoRA」（Scenario 等），但獨立評論認為它只會放大既有美術方向，沒有一套現成風格的 solo 開發者獲益有限。Midjourney 付費方案擁有輸出，年營收逾 100 萬美元的公司須 Pro／Mega。美國著作權局：純提示詞不足以主張作者身分；台灣智慧局指引傾向由「實質控制 AI 的創作人」享有，但爭議時要自證人類創作部分。

### Cited Findings
- Scenario 官方稱約十張圖即可開始訓練自訂模型；其案例（Wild Blueberry Games、Mighty Bear Games、Nukebox）屬廠商行銷。 — [Wild Blueberry](https://www.scenario.com/case-studies/wild-blueberry-games)；[Mighty Bear](https://www.scenario.com/case-studies/mighty-bear-games)；[Nukebox](https://www.scenario.com/case-studies/nukebox-live-ops-art-engine)
- DataStudios 分析：自訓模型放大來源素材既有的一致性，沒有既定美術方向的 solo 開發者，用便宜的通用工具可能更划算。 — [DataStudios](https://www.datastudios.org/post/scenario-custom-trained-ai-game-asset-generation-style-consistency-and-pricing-explained)
- InnoGames（非獨立，大型）用自訓模型與參考模式維持既有美術方向。 — [InnoGames blog](https://blog.innogames.com/innogames-x-scenario-streamlining-our-game-production/)
- itch.io 開發者自述：AI 產出後逐一手工修飾，才讓風格統一；LoRA 設定有門檻（有人遇到黑圖錯誤）。（零散社群貼文） — [itch.io 部落格](https://itch.io/blog/830145/surviving-solo-dev-when-ai-and-i-argue-more-than-we-code)
- Midjourney：付費方案含商用權；免費試用輸出為 CC BY-NC 4.0；公司年營收逾 100 萬美元須 Pro／Mega 才擁有資產；無賠償條款。（二手整理，官方條款全文未讀到） — [Midjourney ToS](https://docs.midjourney.com/docs/terms-of-service)；[terms.law 指南](https://terms.law/2026/01/15/midjourney-commercial-use-rights-complete-2026-guide/)
- 美國著作權局 Part 2（2025-01-29）：著作權保護人類原創表達；用 AI 輔助或把 AI 素材放入較大人類作品不必然喪失保護；僅憑提示詞缺乏足夠表達控制；無需新立法。 — [Copyright Office 公告](https://copyright.gov/newsnet/2025/1060.html)
- 台灣智慧局「生成式人工智慧著作權指引」1.0（報導時間約 2026-08，尚稱「近日正式公告」，確切發布日期未查到）：生成式 AI 無法成為著作人，原則上由可實質控制 AI 的創作人享有；爭議時主張者須證明哪些部分為人類創作；個案由法院判定。 — [工商時報報導](https://www.ctee.com.tw/news/20260805701974-430503)；[中時 wantrich](https://wantrich.chinatimes.com/news/20260805900616-420101)

### Inferences
- 本專案已有明確風格（程式與 Blender 建模、乾淨卡通）；若用 AI 出概念圖或貼圖，保留「人類修改紀錄」有助於日後主張著作權（推論，結合美國與台灣指引）。
- 美、台標準不同：美國更嚴（提示詞不足），台灣指引較寬但需舉證；兩邊皆建議保存創作過程（推論）。

### Gaps
- OpenAI（ChatGPT image gen）輸出條款：未搜尋，查不到。
- Leonardo、Layer.ai、Flux 授權條款：查不到。
- 智慧局指引官方原文與正式發布日：只有報導，查不到。
- 具名 solo 開發者以 LoRA 一致風格出貨的完整 postmortem：查不到。

## 3. Steam AI 揭露政策與市場／玩家反應

### Takeaway
Steam 規則自 2024 年起要求揭露「預生成」與「即時生成」AI 內容；2026-01 改寫為只針對玩家會接觸到的內容，開發工具（如 Copilot）免揭露。揭露比例快速上升：2025 年約五分之一新作，2026-10 近半（單一網友統計）。小型作品揭露比例遠高於大作。玩家反彈主要針對「未揭露」與「被抓到」。

### Cited Findings
- 2026-01 更新：揭露範圍縮為玩家消費的內容；程式輔助、除錯等幕後工具免揭露；預生成內容於商店頁公開標示；即時生成須說明防護機制，Steam overlay 有舉報按鈕；開發者須對內容合法性負責。 — [PC Gamer](https://www.pcgamer.com/software/ai/steam-updates-ai-disclosure-form-to-specify-that-its-focused-on-ai-generated-content-that-is-consumed-by-players-not-efficiency-tools-used-behind-the-scenes/)；[Outlook Respawn](https://respawn.outlookindia.com/gaming/gaming-news/valve-clarifies-steam-ai-policy-focus-shifts-to-content-consumed)
- 2025 年 Steam 新作揭露 GenAI 約 1/5（Totally Human Media 約 20%；Haro 19.9%；網友統計約 24%）；7,818 款標示、約佔整體庫 7%。 — [Tom's Hardware](https://www.tomshardware.com/video-games/pc-gaming/1-in-5-steam-games-released-in-2025-use-generative-ai-up-nearly-700-percent-year-on-year-7-818-titles-disclose-genai-asset-usage-7-percent-of-entire-steam-library)；[80.lv](https://80.lv/articles/the-number-of-steam-games-featuring-gen-ai-has-increased-eightfold-in-a-year)
- 2026-10 新作 49.9% 揭露 AI（2024-01 為 1.7%；2025-10 為 26.4%），為單一 Reddit 使用者約 63,600 款的統計，非 Valve 官方；評論少於 10 則的遊戲 47% 揭露，逾 1,000 則的僅 14%。 — [Gadget Review](https://www.gadgetreview.com/49-9-of-all-new-games-released-on-steam-in-october-disclosed-using-ai-content-up-from-1-7-of-games-in-january-2024)；[Outlook Respawn](https://respawn.outlookindia.com/gaming/gaming-news/steam-ai-disclosures-near-50-in-october-2026)
- GDC 2026：36% 業界人士工作中使用生成式 AI，52% 認為對產業負面影響（前年 30%、再前年 18%）；另有後續報導稱 11 月更新為 40%／55%（僅二手轉述，未見 GDC 原頁）。 — [GamingOnLinux 2026-01](https://www.gamingonlinux.com/2026/01/gdc-26-report-36-of-devs-use-generative-ai-while-28-target-steam-deck-and-8-linux)；[GamingOnLinux 2026-11](https://www.gamingonlinux.com/2026/11/gdc-november-2026-survey-shows-40-percent-of-developers-using-generative-ai/)；[80.lv](https://80.lv/articles/gdc-2026-survey-55-of-developers-consider-ai-s-impact-on-games-negative/)
- 反彈案例：The Alters（11 bit, 2025-06）被玩家發現遺留的 AI 背景文字且 Steam 頁未揭露，工作室承認並道歉；遊戲 Steam 仍「Very Positive」、6,000+ 評價，但部分評論針對 AI。 — [Engadget](https://www.engadget.com/gaming/11-bit-studios-clarifies-its-ai-use-in-the-alters-after-player-outcry-220014181.html)；[PC Gamer](https://www.pcgamer.com/games/adventure/spitting-in-the-face-of-your-international-audience-the-alters-caught-using-generative-ai-for-background-text-and-translations-despite-not-disclosing-such-on-steam)
- Clair Obscur: Expedition 33 於 2025-12 被 Indie Game Awards 撤銷 GOTY 與最佳首作（獎項規則禁止開發任何階段使用 GenAI）。 — [PC Gamer](https://www.pcgamer.com/games/rpg/indie-game-awards-pulls-two-awards-from-clair-obscur-over-generative-ai-use-we-have-a-hard-stance-against-gen-ai-in-videogames)；[Engadget](https://www.engadget.com/gaming/the-indie-game-awards-snatches-back-two-trophies-from-clair-obscur-over-its-use-of-generative-ai-164730842.html)
- 成功案例（單一）：SlotBound，首次開發的 solo 開發者，AI 輔助 roguelike auto-battler，報導稱一週內 Steam 營收 130 萬美元（另一篇稱逾 100 萬，數字不一致，非 postmortem、未述及 AI 工具細節）。 — [GamesRadar](https://gamesradar.com/games/roguelike/a-solo-developers-first-game-made-usd1-3-million-on-steam-in-a-week-despite-gen-ai-use)

### Inferences
- 對 Steam 發行而言「揭露本身」已被普遍化，風險重點是「未揭露被抓」與特定獎項／社群排斥（推論）。
- 若美術含 AI 預生成素材，應在商店頁誠實揭露；本專案 CLAUDE.md 規定「別人的素材僅免費可商用」，AI 輸出另需補來源與授權紀錄（建議，推論）。

### Gaps
- 針對「獨立遊戲因 AI 美術被刷負評」的 Steam review-bomb 具體案例與數字：搜尋未找到，查不到。
- 具名 solo 開發者出貨案例的成本、工時、評價數字：除 SlotBound 外查不到。
- 概念圖、Steam capsule、UI／圖示用 AI 的實際案例與玩家反應：查不到。
- Steam 2024 原始規則與 Valve 官方頁原文：未直接抓取。
