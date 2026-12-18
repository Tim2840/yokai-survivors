# 單人獨立遊戲美術與地圖：原文補讀（驗證輪重試，2026-12-18）

> 讀取方式：Bash curl（UA `Mozilla/5.0 (compatible; research-bot)`）。**這次 8 篇指定文章中讀到 7 篇原文**；Bloodmoon Survivors devlog（thenevel.itch.io）被代理 403 擋下，**查不到**。另外讀了 4 篇新增原文（Kidbash、Shumi Come Home、Easy Delivery Co.、Sagebrush）。Blendernation（Haven Park）也被 403。
> 標記：【原文已讀】= 本輪讀到全文；【搜尋摘要】= 只有搜尋結果；引語皆為原文短句。
> 重要更正見第 1 節。

## 1. 指定原文逐篇結果與對上輪摘要的更正

### Takeaway
A Short Hike 的「160x144、加拿大地盾秋景色盤」**不在** PlayStation 部落格這篇原文裡（該說法無法由此篇驗證，應撤回或另找來源）；Vampire Survivors 的素材包與 Phaser 說法得到證實但有細節修正；Dogwalk 是 Blender Studio 團隊專案而非一人團隊；日式神社是學生三週作品、用傳統 PBR 管線，與獨立遊戲一人團隊的參考價值有限。

### Cited Findings
- 【原文已讀】A Short Hike：作者 Adam Robinson-Yu 說「For the most part, I've been working on A Short Hike by myself. Between the programming, design, art, and testing…」；美術目標是「I wanted to see if I could make a beautiful (and readable) 3D world using as few pixels as possible」，並因此採「flat cohesive shading and no anti-aliasing」，加「a soft outline effect to objects to help them stand out」；因為有人不愛像素感，「I included the option to fine tune the pixel size to your preference」。音樂是外部作曲 Mark Sparling。**更正：原文沒有提到 160x144 解析度，也沒有提到色盤取自加拿大地盾；上輪這兩點未被原文支持，不可引用。**「game jam 起源」亦不在此篇（此篇說靈感來自公路旅行與健行）— [PlayStation Blog](https://blog.playstation.com/2021/08/05/crafting-a-tiny-open-world-a-look-behind-the-scenes-at-the-creation-of-a-short-hike/)
- 【原文已讀】Vampire Survivors（Game Developer 轉述 Game Informer 訪談，2024-08-14）：Galante「specifically used the HTML5 open-source game engine Phaser, and built the basics of Vampire Survivors with default engine assets」；一開始「grabbed a Castlevania-themed pack of sprites」，sprites「were not getting rendered at the right size」，他愛上這種瑕疵；設計角色與武器的方式是「mercenary」，從素材包挑單張圖並當場寫攻擊模式，「with little thought for character, feel, or consistency」。**更正：文中沒有「2022 徵像素美術」；原文是素材包（free sprite packs）起家，這點屬實。** — [Game Developer](https://www.gamedeveloper.com/design/vampire-survivors-development-sounds-like-an-open-source-fueled-fever-dream)
- 【原文已讀】Tiny Glade（80.lv）：美術是「procedural」。Anastasia Opara：「In Tiny Glade, everything was hand-crafted by Tom and me」、「I create every single rule that goes into the system」；起點是「a hobby weekend project to test rendering」，原型用 Bevy，後來改用自寫 Vulkan 管線以便「control pretty much the whole pipeline, all the way from authoring textures and assets to how you ultimately see them」；兩人，自行發行。無關像素或貼圖外包。 — [80.lv](https://80.lv/articles/exclusive-tiny-glade-developers-discuss-bevy-proceduralism-publishers-cozy-games)
- 【原文已讀】Dogwalk（Blender Studio，Andy Goralczyk）：是 Blender Studio 團隊專案（多位藝術家、開發者），不是一人。關卡做法：「Our goal from the get-go was to construct our levels as much as possible inside Blender and keep the linking hierarchy intact」，在 glTF 匯出上自製工具追蹤資產、還原連結、去重貼圖；關卡稱「Sets」，以前綴分類（CH、PR、LI、SE、SL），「multiple artists can work on different parts of the same level simultaneously」；溪流、池塘、小徑用 Geometry Nodes 以曲線生成含 UV 的網格；草與蘆葦先用 Geometry Nodes 散佈，再用「Visual Geometry to Objects」轉成可手調的物件；「Most of the environment assets such as rocks and trees are carefully placed by hand」；雪堆也是 Geometry Nodes 由封閉曲線生成，附自動碰撞形狀。內文部分段落需登入才看得到。 — [Blender Studio](https://studio.blender.org/blog/dogwalk-assembling-the-world/)
- 【原文已讀】Tempest Tower（Unity 客座文，Half Past Yellow）：敵人視覺靠材質與著色器——「we use a 'ramp' texture that dictates how light transitions into shadow」（卡通色帶）；「Curated glow」用專屬貼圖控制自發光；「Rimlight (MatCaps)」做輪廓邊緣光；探針光（低解析度、低更新頻率的反射探針）做環境光；新場景用「value chart」限制貼圖灰階值，讓「the background never has too much attention-grabbing contrast, while characters and enemies are allowed to stand out」。文中沒說團隊人數（未查到是否一人）。 — [Unity Blog](https://unity.com/blog/half-past-yellow-creating-enemy-visuals-tempest-tower)
- 【原文已讀】日式神社模組場景（80.lv，2016-11-14，學生 Rasmus Westlund）：三週完成；「I used Maya and Zbrush」做石面、階梯、燈籠；階梯與石牆「needed to be modular」；樹葉用 Photoshop 畫貼圖貼在平面上；材質用 Quixel 與 Bitmap2Material；Unreal 引擎；建議「spent time on the lighting and post-processing stage」。這是 PBR 寫實管線的學生作品，不是遊戲專案，也非一人獨立遊戲，與本專案卡通風格參考價值低。 — [80.lv](https://80.lv/articles/modular-environment-created-in-3-weeks/)
- 【查不到】Bloodmoon Survivors devlog（thenevel.itch.io）：代理 HTTP 403（網路設定不允許該主機），原文未讀；上輪相關宣稱仍未驗證 — [網址](https://thenevel.itch.io/bloodmoon-survivors/devlog/784006/new-ui-palette-redesigning-tilemaps-and-a-new-level)
- 【原文已讀（部分）】PC Gamer Megabonk：描述畫面為「a crude mixture of pixel art and chunky 3D models」；開發者 Vedinad 自稱「Vampire Survivors but 3D」；已賣出一百萬份；**全文沒有講美術工具或流程**（我對全文抓取內容用 grep 搜尋 Blender/Unity/asset 等，沒有開發流程資訊） — [PC Gamer](https://www.pcgamer.com/games/roguelike/a-slot-machine-for-gags-disguised-as-a-vampire-survivors-like-is-taking-over-steam-and-im-just-as-addicted-to-pulling-the-lever-as-the-other-90k-people-playing-it/)

### Inferences
- Vampire Survivors 的成功案例是「現成素材包＋不求一致」，這跟本專案「模型只准自製或免費可商用且記錄授權」的規則可以對照：素材包來源授權要逐檔記錄。
- 不要再引用「A Short Hike 160x144／加拿大地盾色盤」。

### Gaps
- Bloodmoon Survivors devlog：被 403。需要放行 itch.io 子網域。
- Tempest Tower 團隊規模、Dogwalk 以外的 Blender→引擎細節（Simon 的 Godot 管線文章）未讀。

## 2. 新增原文：單人／小團隊如何做美術與場景

### Takeaway
這些一人開發者的共同做法是「用限制換一致性與速度」：低多邊形加簡單貼圖、固定色調/統一環境光與霧、少量自製著色器，細節放在貼圖而非幾何。

### Cited Findings
- 【原文已讀】Easy Delivery Co.（80.lv，2026-05-07，Sam C.，Unity，一人）：「I'm more of a programmer than an artist」；「The art style is really just me working within the limits of what I can do, or whatever was fastest」；「I like to use as little geometry as possible and rely on textures for details」；工具：「I use Blockbench for modelling and texturing」，環境用 Photoshop 照片拼貼（近期試 Aseprite）；燈光：「no shadows or sunlight, just one ambient colour that changes based on the time of day」，霧用同色，讓白色物體自然融入；想像一個虛構引擎，解析度定在「456x256」；自承管線「really simple but not very efficient」。 — [80.lv](https://80.lv/articles/inside-the-making-of-easy-delivery-co)
- 【原文已讀】Shumi Come Home（Game Developer，2022-07-28，Noah Lone，一人，音樂外包）：3D 像素風且可選關閉；「I draw all of the textures for every model by hand」；工具 Unity、Blender、Aseprite 來回；「flat-shaded low poly models pair well with less detailed textures」，但每個模型貼圖加一點細節（如鐵桶上的鏽、花瓣色變化）；景深（Unity post-processing）做柔和感；「Everything required custom shaders」（水的邊緣卡通描、像素精準陰影、地形 splatmap 銳利化）；參考 A Short Hike、Loddlenaut。 — [Game Developer](https://gamedeveloper.com/art/deep-dive-cultivating-the-soft-art-of-shumi-come-home)
- 【原文已讀】Sagebrush（80.lv，2018-11-16，Nathaniel Berens，一人，Unity）：「scaled down to something much more manageable for a solo developer, something that focused on what I was good at (writing and environment design) and played down my weaknesses (complex systems design, animation, and high-poly modeling)」；風格核心「low-poly models and low-resolution textures with no filtering」；刻意只「evoke the look of the era」，同時用高度圖地形、茂密植被、即時光影。 — [80.lv](https://80.lv/articles/sagebrush-a-successful-title-by-one-man-studio/)
- 【原文已讀】Kidbash: Super Legend（80.lv，2026-08-06，Irfansyah Aryabima；Authentic Remixes 工作室，非一人）：「all the visuals are modeled, animated, and rendered purely in Blender, then turned into a sprite sheet in Aseprite」，在 Unity 組裝；「It was mostly a technical shortcut」，因為工作室是動畫工作室、第一次用 Unity；靈感來自 Donkey Kong Country 的預渲染流程。 — [80.lv](https://80.lv/articles/interview-how-kidbash-super-legend-adapts-retro-style-graphics-with-a-modern-art-pipeline)

### Inferences
- 對本專案（Three.js＋Blender 腳本模型）：Easy Delivery Co. 的「單一環境光＋同色霧」與 Tempest Tower 的「色帶光照＋value chart 壓低背景對比」是低成本讓敵人在背景上可讀的方法；Shumi 的「少量手繪貼圖細節＋景深」是低成本升級質感的方法。以上為推論，非任一文章對本專案的建議。
- Kidbash 的「Blender 渲染成 sprite」與本專案的 3D 即時模型不同，參考價值主要是「用熟悉的工具、少換工具」。

### Gaps
- Megabonk 開發者談美術流程的原始訪談：WebSearch 兩輪沒找到，只有身分與銷量的二手報導（[Sportskeeda](https://www.sportskeeda.com/esports/who-creator-megabonk-danidev-conspiracy-explored)、[Game Dev Report](https://gamedevreport.beehiiv.com/p/can-you-make-megabonk-8mil-or-do-players-like-pixel-art)，後者未讀）；Unity 引擎的說法只來自二手來源，Blender 無來源。查不到。
- 倖存者類（survivors-like）一人開發者的專門美術流程文章：搜尋 80.lv 沒找到；Neverway 搜尋摘要稱其原為 Vampire Survivors 式原型，未讀原文。
- Haven Park（Blendernation）被 403，未讀。
