# 38 更高品質的 3D 模型生成方式：研究與實作驗證（2026-12-04）

> 使用者：「研究更有效的生成 3D 模型的方式，看要找開源方案或其他方式，總之要比現在的 Blender 生成出來的品質更高」
> 研究員 session（分支 `research/model-gen`），主 session 審核。

## 0. 結論先講

1. **現在品質的天花板在「高模（形狀的來源）」**，不在減面、展 UV、烘焙這些後段步驟。現在的模型是球、圓柱拼起來的，再怎麼烘焙也只是「烘焙過的圓球」。
2. **我實際做了後段流程**（體素融合 → 程式雕刻 → 減面 → xatlas 展 UV → Cycles 烘焙法線／顏色／AO／發光 → 權重轉移 → .glb），全自動、CPU、55 秒、5488 三角形、動畫照用。**流程可用，但用現在的零件當來源時，樣本沒有比現在好**（見第 4 節，截圖逐格比過）。
3. **真正能跳一級的是「AI 圖轉 3D 產生高模」＋「我做好的後段流程」**。但這個容器：沒有 GPU、huggingface.co（含鏡像、ModelScope）連不到、雲端服務網域也被擋，**AI 這段我沒辦法在這裡實際跑**。
4. **推薦**：先付一個月雲端服務（**Meshy Pro 或 Tripo 付費版**，約 20 美元，付費版產出私有、可商用、有 API），用我們的 2D 設定圖生成提燈小僧高模，接本文件的後段流程（`research/model-gen/hilo_bake.py` 改成吃外部 .glb）。開源路線的首選是 **TRELLIS／TRELLIS.2（MIT）**，但要使用者提供 GPU 環境，且它的 nvdiffrast 相依是「非商用」授權，要確認我們的流程不用到它（第 1 節）。
5. **順便發現**：遊戲裡現在的 `chochin-kozo.glb` 實際是 **11,276 三角形**（docs/37 寫的 5727 是 Blender 的「面」，四邊形算一面）。玩家角色的預算「≤ 6000」其實早就超過，要主 session 決定要改預算還是改模型。

## 1. 開源 AI 圖轉 3D／文字轉 3D

授權是**逐字讀 LICENSE 原文**（2026-12-04 用 curl 從 raw.githubusercontent.com 抓的）；硬體與品質是讀官方 README 與論文，**沒有實測**（權重下載不到）。

| 方案 | 程式／權重授權（原文重點） | 能不能商用 | 硬體（官方） | 沒 GPU 能跑嗎 | 輸出與 Q 版適合度（推論） | 來源 |
|---|---|---|---|---|---|---|
| **TRELLIS**（微軟） | MIT | 程式與權重可以；**相依的 nvdiffrast 是 NVIDIA Source Code License，第 3.3 條「只能非商用（研究或評估）」**，用在算圖／貼圖烘焙；diffoctreerast 等也要逐一確認 | 官方要 16 GB 以上顯示卡 | 實務上不行（CUDA 擴充） | 幾何與貼圖品質是開源中前段；卡通角色 OK，細部（手指、五官）常糊 | [repo](https://github.com/microsoft/TRELLIS)、[LICENSE](https://raw.githubusercontent.com/microsoft/TRELLIS/main/LICENSE)、[nvdiffrast LICENSE](https://github.com/NVlabs/nvdiffrast/blob/main/LICENSE.txt) |
| **TRELLIS.2** | MIT；README 明寫 nvdiffrast、nvdiffrec「受各自授權約束」 | 同上（nvdiffrast 非商用） | **「至少 24 GB 顯示卡」**，在 A100／H100 驗證 | 不行 | 解析度與 PBR 貼圖比一代好；輸出面數很高（要減面） | [repo](https://github.com/microsoft/TRELLIS.2) |
| **Hunyuan3D 2.0／2.1**（騰訊） | 騰訊社群授權：**不適用於歐盟、英國、南韓**；「不得在授權地區以外使用、散布、展示……產出」；月活躍使用者超過 100 萬要另外申請；騰訊不主張產出的權利 | **有風險**：網頁遊戲會被歐盟、英國、南韓的玩家看到 = 在授權地區以外「展示產出」。**不建議** | 形狀 6 GB、形狀＋貼圖 16 GB 顯示記憶體；2mini 是 0.6B 參數 | 官方沒有 CPU 路線 | 開源裡形狀品質最好的之一，有多視角版 | [LICENSE 2.1](https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan3D-2.1/main/LICENSE)、[README](https://github.com/Tencent-Hunyuan/Hunyuan3D-2) |
| **TripoSR** | MIT（Tripo AI & Stability AI） | 可以 | A100 上 < 0.5 秒；約 6 GB 顯示記憶體 | 官方說「沒有 GPU 也能跑」，**沒查到 CPU 的實測秒數** | 2024 年的模型，形狀偏圓糊、貼圖是頂點色，**品質不會比我們現在好** | [LICENSE](https://raw.githubusercontent.com/VAST-AI-Research/TripoSR/main/LICENSE)、[技術報告](https://arxiv.org/abs/2403.02151)、[發表文](https://stability.ai/news/triposr-3d-generation) |
| **TripoSG** | MIT | 可以（權重授權沒逐字查到，要再確認 HF 頁面） | 要 GPU | 不行 | 只出形狀（沒貼圖），形狀細節好 | [LICENSE](https://raw.githubusercontent.com/VAST-AI-Research/TripoSG/main/LICENSE) |
| **Stable Fast 3D／SPAR3D**（Stability） | Stability AI Community License：**年營收 < 100 萬美元可商用**，但要到官網登記、附授權檔、在網站或介面顯示「Powered by Stability AI」；產出歸使用者 | 條件式可以 | 要 GPU（約 6～7 GB） | 慢，沒查到實測 | 快、有 UV 與貼圖，但卡通角色細節普通 | [LICENSE](https://raw.githubusercontent.com/Stability-AI/stable-fast-3d/main/LICENSE.md) |
| **InstantMesh** | 程式 Apache-2.0；**權重與它用的 Zero123++ 權重授權沒查完** | 未確認 | 要 GPU | 不行 | 2024 年水準，被上面幾個超過 | [LICENSE](https://raw.githubusercontent.com/TencentARC/InstantMesh/main/LICENSE) |
| **Step1X-3D** | Apache-2.0（程式） | 程式可以；權重沒查 | 要 GPU | 不行 | — | [LICENSE](https://raw.githubusercontent.com/stepfun-ai/Step1X-3D/main/LICENSE) |
| **CraftsMan3D** | **查不到**：repo 根目錄沒有 LICENSE 檔（404），GitHub API 也被這個 session 的權限擋住 | 不明 → 不用 | — | — | — | [repo](https://github.com/wyysf-98/CraftsMan3D) |

**這個容器裡試過的（全部失敗）**：`huggingface.co`、`hf-mirror.com`、`modelscope.cn` 都連不上（連線被擋）；權重只放在這些地方。PyTorch 的 CPU 版下載站 `download.pytorch.org` 也被擋。**沒有偽裝 User-Agent 繞過。** 要跑開源 AI 模型，使用者要提供：①有 GPU（≥ 24 GB 最穩）的環境，②開放 `huggingface.co`（與 `cdn-lfs*.huggingface.co`）網域。

## 2. 雲端 AI 服務（沒註冊、沒付費、沒申請金鑰；數字取自官方頁面與搜尋結果，價格會變）

| 服務 | 免費版 | 付費版 | 產出所有權／商用 | API | 來源 |
|---|---|---|---|---|---|
| **Meshy** | 每月 100 點；免費版產出 **CC BY 4.0**（可商用但要標示 Meshy）；說明中心與價目頁對「免費能不能下載」說法不一 | Pro 20 美元／月、Studio 60 美元／月 | 付費版私有授權、不用標示 | Pro 以上才有；預付點數；另有重拓樸、展 UV、綁骨架的 API | [價目](https://meshy.ai/pricing)、[API 價格](https://docs.meshy.ai/api/pricing) |
| **Tripo** | **免費版產出不能商用**（CC BY 4.0＋非商用限制） | Pro 約 20 美元／月 | 付費版完整商用權 | API 與網站分開計費；官方部落格估一個模型約 0.4～0.5 美元（**廠商自己的估計，沒在價目頁看到**） | [價目](https://tripo3d.ai/pricing)、[商用說明](https://www.tripo3d.ai/blog/commercial-use-ai-3d-models) |
| **Rodin（Hyper3D）** | 有免費額度；第三方說免費可商用，**官方頁面沒確認到** | 點數 1.5 美元／點；Business 方案寫「含商用授權」與完整 API | Business 才明寫 | Business 以上 | [價目](https://hyper3d.ai/pricing) |

**要使用者決定／提供**：選一家、付一個月、把 API 金鑰用環境的「網路密鑰」給（不要貼在對話裡），並開放該服務的 API 網域（例：`api.meshy.ai`；目前被擋）。

## 3. 非 AI、但能更高品質的方式

| 方式 | 能做到的 | 自動化 | 授權 | 評估 |
|---|---|---|---|---|
| **體素融合＋程式雕刻＋烘焙**（本次實作） | 零件接縫變圓角、皺褶與髮束變成真的凹凸（法線貼圖）、AO 陰影 | 全自動（55 秒） | 全部是我們自己的 | **流程可用，但來源還是圓球，品質沒有變好**（第 4 節） |
| Blender 雕刻＋多解析度＋烘焙法線 | 專業做法，品質最高 | **要人手雕刻**，腳本做不到真正的「造型」 | — | 我們沒有美術人力，不實際 |
| Geometry Nodes／SDF 平滑聯集（smooth union）建形 | 比拼球多「黏土感」的圓角接合 | 可以全自動 | — | 本次的體素融合＋平滑就是這個概念；能改善接縫，**不能改善造型本身** |
| 2D 設定圖 → AI 多視角圖 → 建模 | 形狀照設定圖 | 多視角那步要 AI（同樣卡在 GPU／權重） | 看用哪個模型 | 和第 1 節同樣卡住 |
| VRoid Studio 等角色產生器 | 動漫人形角色 | 半自動（要人操作介面） | 產出可商用（pixiv 的使用規範；**沒逐字查**） | 只能做人形少年少女，**做不了提燈小僧（斗笠大頭）、河童、赤鬼**；網站連不到 |

## 4. 實作驗證：提燈小僧「高模 → 低模烘焙」樣本

**腳本**：`research/model-gen/hilo_bake.py`（不動遊戲的模型檔；輸出到 `research/model-gen/out/`，不進版本庫）。
**對照**：`research/model-gen/viewer.html`＋`compare.mjs`：同一盞光、**遊戲同一個卡通材質 `lit()`**、9 個和 `model:turnaround` 一樣的視角。
（沒用 `npm run model:turnaround`：它會載入遊戲裡正在用的 `chochin-kozo.glb`，要換掉那個檔才拍得到樣本，而任務規定不能改遊戲裡正在用的模型。）

```
pip install --target /tmp/pyx xatlas     # MIT；自動展 UV
python3 research/model-gen/hilo_bake.py /tmp/bpy research/model-gen/out 0.004
NODE_PATH=node_modules node research/model-gen/compare.mjs out.png src/assets/models/chochin-kozo.glb:current research/model-gen/out/chochin-hilo.glb:baked
```

**流程與數字（體素 4 公釐，4 核 CPU）**
| 步驟 | 結果 |
|---|---|
| 來源 | 現在的 `build_chochin()`（**docs/29 稽核在來源上照跑、通過**） |
| 高模 | 體素重建 66 萬面 → 刪掉 661 個內部空腔（頭髮殼與頭皮之間）→ 平滑 → 程式雕刻（僧衣直向皺褶、袖子橫向皺褶、髮束溝、斗笠編織稜、木紋）= 64 萬面 |
| 低模 | 先用 14 公釐體素重建（4.2 萬面）再減面 → **5488 三角形**、2744 頂點（預算 ≤ 6000，腳本裡有斷言擋） |
| UV | xatlas，461 個島、利用率 82%；頭放大 2.2 倍、臉再 1.7 倍分到更多貼圖面積 |
| 烘焙 | 1024：法線（高模）、顏色（原本的零件＋貼圖集）、AO（高模，乘 0.55 進底色）、發光（燈籠紙） |
| 骨架 | 權重從原本的零件轉移（0 個頂點沒權重），走路、待機動畫照用 |
| 時間 | 全部 54 秒 |

**截圖**：`screenshots/review/research-hilo-chochin-vs-v6.jpg`（上排現在的 v6、下排樣本）、`screenshots/review/research-hilo-maps.jpg`（顏色、法線、AO、合成底色）。

**逐格看到的（誠實）**
- 比較好：斗笠的編織凹凸與帽緣下的陰影（第 1、4、7 格）；袖子、腰帶和身體的接合處有接觸陰影；僧衣下襬看得到皺褶；**三角形只有現在的一半**（5488 vs 11,276）。
- 比較差：**頭髮變暗、變亂**，髮際線的形狀不見了（第 1、4、8 格）；**側臉膚色有斑塊**（第 3、5、6 格，UV 接縫＋頭髮殼與頭皮重疊處顏色取樣跳動）；耳朵被平滑掉一半；衣領、下襬的白邊變毛躁；整體顏色偏暗（AO 吃掉亮度）。
- 一樣：臉部特寫（第 8 格）的眼睛清晰度接近現在；遊玩大小（第 9 格）兩者幾乎分不出來——**遊玩距離下這些細節本來就看不到**（docs/29 第 3 節的結論再次成立）。
- **整體判斷：樣本沒有比現在好**。原因是來源仍是同一組基本形；後段流程只能「保留」來源的品質，不能「創造」造型。

**這次修掉的坑（給之後接 AI 高模時用）**
1. 一次從 56 萬三角形減到 5600，Blender 減面器會把形狀壓壞（外框縮小、頂點只剩 1972）→ 先粗體素重建再減面。
2. Blender 的 QuadriFlow 在無介面模式下不執行（面數不變、不報錯）→ 不用。
3. Blender 的 smart_project 對減面後的網格切出上千個碎島 → 改用 xatlas。
4. 體素重建會留下封閉的內部空腔，烘出一大片雜訊 → 只留最大的連通塊。
5. 來源掛著骨架修飾器，烘焙時是待機動畫第 1 格的姿勢 → 先拿掉。
6. 低模複製了高模的材質槽，烘焙寫進了貼圖集（「Circular dependency」訊息）→ 先清材質槽。

## 5. 推薦方案與導入步驟

**推薦：雲端 AI 產高模 ＋ 我們的後段流程**（開源 TRELLIS 是備案）
1. **使用者決定**：付 Meshy Pro 或 Tripo Pro 一個月（約 20 美元）。免費版不行（Tripo 免費不能商用；Meshy 免費要標示且下載有限制）。
2. 主 session 準備 2D 正面設定圖（Q 版大頭、斗笠、燈籠；**要我們自己有權利的圖**——AI 服務的輸入圖也要沒有授權問題）。
3. 開放 API 網域、用網路密鑰給金鑰 → 腳本呼叫 API 生成（形狀＋貼圖），下載高模 .glb。
4. `hilo_bake.py` 改成「來源 = 外部高模」：減面到預算 → xatlas → 烘焙顏色與法線 → **骨架權重另外做**（AI 高模沒有零件可以轉；要用 Blender 的自動權重或 Meshy 的綁骨架 API）。
5. **稽核要改**：docs/29 的稽核是量「零件」（頭、頭髮、眼睛分開）；一整塊的 AI 模型沒有零件。要新增「一整塊模型」用的稽核：三角形上限、懸空碎片、底部貼地、**從正面算圖找眼睛位置**（顏色偵測）來量五官比例。
6. 先做一隻（提燈小僧）→ 轉檯圖＋遊戲距離對照 → 使用者看過才擴大到河童、赤鬼、敵人。
7. 遊戲端：角色材質要接法線貼圖（`blenderModels.ts` 的 `Skin` 加 `normal`），三隻都用才不會多一份著色器。

**現在不用花錢就能做的（小幅改善，不是跳級）**：把本次流程裡**有效的兩件**放回現在的建模方式——帽子、衣服接縫的 AO（烘進現有貼圖集或頂點色），和斗笠的編織法線。頭髮與臉不要用這套。

## 6. 風險
- **授權**：AI 產出的著作權在各國未定（台灣、美國對純 AI 產出可能不受著作權保護 → 別人可以拿走用）；服務條款會改，每次生成時的條款要存檔。開源模型的相依套件（nvdiffrast）授權要一個個查。
- **風格一致**：AI 產的每隻角色風格會漂；同一套設定圖畫風與後段流程（同一套色票、同一個卡通材質）才拉得回來。
- **預算**：AI 高模動輒數十萬面；減到 6000 後的細節靠法線貼圖，手機上多一張貼圖的記憶體與讀取；測試頁大小（≤ 15 MB）要量。
- **臉**：Q 版的臉是遊戲的辨識重點，AI 常把眼睛做成凹凸而不是「畫出來的」；可能要保留我們現在的「貼片臉」，只用 AI 做身體與衣服。
- 我不能判斷「可不可愛」，最後要使用者看圖決定。
