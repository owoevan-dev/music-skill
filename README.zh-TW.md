<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/logo-dark-1200.png">
    <img src="assets/brand/logo-1200.png" alt="music-skill" width="440">
  </picture>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <strong>繁體中文</strong> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/owoevan-dev/music-skill/actions/workflows/tests.yml"><img src="https://github.com/owoevan-dev/music-skill/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-111111" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-111111" alt="Python 3.10 or newer">
</p>

<p align="center"><strong>不是生成，是作曲。</strong></p>

簡單說，music-skill 雖然是用 [Agent Skill](https://agentskills.io) 的形式安裝，但它其實是一整套讓 AI agent 做音樂的製作系統：從寫譜、檢查樂譜、演奏、渲染，到混音和母帶，一路做完。

每一個音都是 agent 自己寫的，過程中沒有用到任何音訊生成模型。所以你拿到的不只是一個 MP3，還有 WAV、MIDI、每個聲部各自的分軌，以及整份專案檔。哪個音不滿意，就直接改那個音，再重新渲染。

https://github.com/user-attachments/assets/c3ed1032-8239-42ee-82c1-b0ed69fa7651

## 它是什麼、不是什麼

| 它是 | 它不是 |
|---|---|
| 從需求一路做到母帶的完整流程 | 輸入一句話就直接生成音訊的工具 |
| 每個音都能改的專案檔，以及 MIDI 和分軌 | 會唱歌、會寫歌詞的工具（目前只做器樂） |
| 每首曲子的樂譜都會檢查、混音都會量測，軟體本身也有超過 350 項自動測試 | 會跟你說「這首很好聽」的東西：好不好聽，要人聽了才算 |
| 可以用插件、VST3、SFZ 擴充的平台 | 只能用內建音色的封閉工具 |

## 它能做什麼

- **作曲**：鋼琴、管弦樂、搖滾、爵士、電子、lo-fi、遊戲和動漫配樂，各有對應的寫法指南。最長 30 分鐘、64 個聲部，可以換拍號、改速度。每首曲子都從隨機抽出的十二個詞開始：agent 把這些詞和你的需求連成一個場景，用它決定你沒說到的部分，所以同一個需求做兩次，出來的曲子也會比較不像。你也可以自己給詞，或乾脆不要。
- **音色**：32 套取樣音色庫（鋼琴、管弦樂、樂團、世界樂器……）、內建的合成器和鼓機，還有 Surge XT 和它的 3,008 個音色。0.14 起，也能接上你自己的 VST3 樂器和效果器，或直接演奏 SFZ 音色庫；0.18 起，還能把你自己的錄音和音效放進曲子裡。
- **演奏**：不是機器那種死板的節奏。每個樂手在時間和力度上都會有起伏，和弦裡的音不會同時按下，主旋律可以圓滑奏，吉他可以推弦。
- **混音與母帶**：匯流排、殘響、側鏈、跟著速度走的延遲、濾波掃頻，Surge XT 的效果和其中 75 種 Airwindows 演算法都能用，最後依你設定的目標響度做母帶。
- **檢查**：`review` 抓樂譜的問題（刺耳的音程、平行五八度、和計畫對不上的地方），`analyze` 量響度和頻譜，`compare` 告訴你兩版之間到底改了哪裡。
- **輸出**：MP3、WAV、FLAC、MIDI、分軌；遊戲用的循環（循環點直接寫進檔案）；也能做成鋼琴捲簾影片。

## 自己動手擴充它（0.14 新增）

從這一版開始，music-skill 不再只是一套固定的工具，而是可以長出更多東西的平台。

- **自製插件**：曲風包、合成器和 Surge XT 的音色、音色庫的下載配方、現成的編制、節奏型和處理工具都能做成插件，放在你自己的 GitHub 庫，別人一行指令就能裝。想再進一步，也可以做會執行程式的插件：例如把渲染結果做成影片的指令；0.18 起，還可以是幫忙寫音符的函式、檢查樂譜時多問的問題，或是樂器和效果器。做法在 [plugins.md](skills/music-production/references/plugins.md)，範本在 [plugin-example](skills/music-production/references/plugin-example/)。
- **接上你自己的 VST3**（目前只在 Windows 上實測過）：手上的 VST3 合成器和效果器可以接進來試。agent 聽不到聲音，所以會先跑一次相容性檢查，量出有沒有不發聲的音、是不是差了一個八度、彎音範圍對不對，再交給 `review` 把關。見 [setup.md](skills/music-production/references/setup.md#vst3-instruments)。
- **SFZ 音色庫**：網路上有很多免費的 SFZ 鋼琴和管弦樂音色，透過 sfizz 就能直接演奏。見 [setup.md](skills/music-production/references/setup.md#sfz-instruments-sfizz)。

安全也有顧到：skill 會要求 agent 只在你開口時才安裝或啟用插件；版本是固定的，每個檔案都會核對雜湊；會執行程式的插件裝好後是關的，要用 `--code` 啟用才會跑。不過它一跑起來就是用你自己的權限，沒有沙盒隔離，所以只裝你信得過的作者做的插件。

插件介面（第 1 版）會跟著 skill 一起調整：每次改了什麼、插件作者要跟著改什麼，都寫在[更新紀錄](CHANGELOG.md)。沒有用到插件的曲子，不管你裝了哪些插件，渲染結果都一樣。

> **題外話**：維護者原本只打算做到 0.6～0.8 就推出 1.0，結果每次一個版本還沒做完，就又冒出新想法，就這樣一路做到了 0.18。會支援自製插件，也是因為維護者手上還有一大堆點子：全塞進 music-skill 的話，大概要做到 0.30 以上，而且會變得太臃腫，所以先把擴充的空間留好，之後可以各自獨立做。有興趣的話，也歡迎做自己喜歡的插件；等 music-skill 更穩定之後，接受 Pull Request 的範圍也會逐步放寬（目前的範圍見 [CONTRIBUTING.md](CONTRIBUTING.md)）。

## 模型很重要

每一個音都是 agent 寫的，所以模型相當重要。建議用 Claude Opus 或 Sonnet，下面的範例全是 Claude Opus 5.5 做的。同樣的需求下，維護者比較喜歡 Claude 的作品，勝過透過 Codex CLI 使用的 GPT-6.2 Astra：後者的聲部和音符大概只有一半，聽起來也比較不協調。這是一個人的耳朵，不是正式評測；skill 本身用哪個模型都能跑。想自己比較的話，release [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5) 有 0.7.0 時六個模型各做的一首，可以直接聽。

## 試聽

九首曲子都是 Claude Opus 5.5（xhigh effort）用 0.12.0 發布前的版本做的，每首只給了一則訊息：[九首共用的開頭](examples/prompt.md)，加上幾句需求。需求除了風格也指定了樂器，多半還有段落安排；曲名和需求沒說到的部分由 agent 自己決定，每個音都是它寫的，審查和修改也是它自己做；過程中沒有人回它話，也沒有人改過它的音符。每個題目只做一次，九首全都在這。每首的頁面都列出它抽到的十二個詞，以及它用這些詞連成的場景。

<table>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3"><img src="docs/images/noon-comes-down-the-canyon.jpg" alt="《Noon Comes Down the Canyon》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">《Noon Comes Down the Canyon》</a></b><br>獨立搖滾與民謠流行的樂團器樂，2:36<br><sub><a href="examples/noon-comes-down-the-canyon">製作過程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/raft-of-lace.mp3"><img src="docs/images/raft-of-lace.jpg" alt="《Raft of Lace》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/raft-of-lace.mp3">《Raft of Lace》</a></b><br>華麗的鋼琴獨奏，動漫主題曲風，3:14<br><sub><a href="examples/raft-of-lace">製作過程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3"><img src="docs/images/neon-cloverleaf.jpg" alt="《Neon Cloverleaf》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">《Neon Cloverleaf》</a></b><br>合成器浪潮，入夜的公路，2:37<br><sub><a href="examples/neon-cloverleaf">製作過程</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/heron-hour.mp3"><img src="docs/images/heron-hour.jpg" alt="《Heron Hour》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/heron-hour.mp3">《Heron Hour》</a></b><br>讀書用的 lo-fi 節拍，可循環，2:05<br><sub><a href="examples/heron-hour">製作過程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/below-the-bungalow.mp3"><img src="docs/images/below-the-bungalow.jpg" alt="《Below the Bungalow》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/below-the-bungalow.mp3">《Below the Bungalow》</a></b><br>旋律浩室（melodic house），3:12<br><sub><a href="examples/below-the-bungalow">製作過程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3"><img src="docs/images/a-braid-of-three-roads.jpg" alt="《A Braid of Three Roads》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">《A Braid of Three Roads》</a></b><br>奇幻冒險主題，凱爾特色彩，2:41<br><sub><a href="examples/a-braid-of-three-roads">製作過程</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3"><img src="docs/images/the-haystack-beacons.jpg" alt="《The Haystack Beacons》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">《The Haystack Beacons》</a></b><br>史詩預告片，完整管弦樂團，2:30<br><sub><a href="examples/the-haystack-beacons">製作過程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-florist-rows-home.mp3"><img src="docs/images/the-florist-rows-home.jpg" alt="《The Florist Rows Home》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-florist-rows-home.mp3">《The Florist Rows Home》</a></b><br>輕鬆的搖擺，爵士四重奏，2:34<br><sub><a href="examples/the-florist-rows-home">製作過程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/halftime-at-dusk.mp3"><img src="docs/images/halftime-at-dusk.jpg" alt="《Halftime at Dusk》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/halftime-at-dusk.mp3">《Halftime at Dusk》</a></b><br>溫柔的鋼琴獨奏，2:33<br><sub><a href="examples/halftime-at-dusk">製作過程</a></sub></td>
</tr>
</table>

樂曲和錄音都是 CC0，MP3 放在 release [examples-6](https://github.com/owoevan-dev/music-skill/releases/tag/examples-6)。0.7.0 的六首示範（六個模型各一首）在 release [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5)。想看改一個音會牽動哪些地方，可以看[原版與修改版對照](examples/before-after)：把一首小曲改掉一個音，再用 `compare` 列出那個聲部、它的匯流排、殘響尾巴和母帶各自變了什麼。

## 快速開始

1. 安裝這個 skill。在 Claude Code 裡：

   ```
   /plugin marketplace add owoevan-dev/music-skill
   /plugin install music-skill@music-skill
   ```

   Codex CLI：`codex plugin marketplace add owoevan-dev/music-skill`，再 `codex plugin add music-skill@music-skill`。其他 agent：`npx skills add owoevan-dev/music-skill`。Codex 的模型目前不肯自己寫音符，見[在哪裡跑](#install)。
2. 請 agent 幫你裝渲染工具和音色庫。它會照[安裝](#install)一節的指令做：大約下載 4 GB，在我們的測試電腦上，之後約五分鐘就裝好。
3. 用平常的話點一首曲子：

   > 幫我的 RPG 寫一首一分鐘、可以循環的城鎮主題：直笛、豎琴和輕柔的弦樂。

你會拿到 MP3 和 WAV、MIDI、每個聲部的分軌、可以疊回完整混音的匯流排和殘響回送，還有專案檔。

> **在做遊戲嗎？** [sfx-skill](https://github.com/owoevan-dev/sfx-skill) 用同樣的思路做音效：每個聲音都是可以改的圖層，不用音訊生成模型，可以匯出到 Godot、Unity、Unreal、Roblox 和網頁。

## 為什麼不直接生成？

| | 文字轉音樂的模型 | music-skill |
|---|---|---|
| 想改一個音 | 整首或整段重新生成 | 直接改那個音，沒動到的聲部可以沿用快取 |
| 你拿到什麼 | 一個音訊檔 | 音訊、MIDI、每個聲部的分軌和專案檔 |
| 聲音從哪來 | 模型裡面 | 錄下來的真實樂器和合成器，每個都標明授權 |
| 配合場景或關卡 | 大致吻合 | 精確到小節：循環點、命中點、準確的長度 |
| 同一首再做一次 | 會重新生成一個版本 | 同一台電腦上，同一個專案渲染出一樣的聲音（Surge XT，以及每次輸出都不同的 VST3 外掛和 music-skill 插件除外） |

如果 Claude 或其他 agent 本來就在幫你剪片或做遊戲，它其實已經知道音樂要配合什麼：每個場景多長、轉場落在哪、旁白何時進來、關卡怎麼循環。它可以照著這些數字寫：揭曉那一刻推到最高點，旁白底下收小，循環剛好和關卡一樣長。剪輯改了，就只重寫被動到的那幾小節。

## 跟直接叫模型寫 MIDI 有什麼不一樣？

MIDI 檔帶著音符和演奏指令，但沒有聲音：聽起來如何，要看用什麼樂器、什麼設定來播放。music-skill 從音符出發，一路做到完成的錄音：

| | 模型寫的 MIDI 檔 | music-skill |
|---|---|---|
| 聲音 | 本身沒有聲音：取決於用什麼播放、怎麼設定 | 每個聲部選定錄下來的真實樂器、Surge XT 音色或合成器，渲染成音訊 |
| 演奏 | 模型寫進去的時間、力度和控制訊號 | 每個樂手各自的時間、力度、搖擺、圓滑奏和彎音 |
| 混音與母帶 | 沒有渲染好的混音或母帶 | 匯流排、EQ、壓縮、殘響、側鏈和延遲，依你設定的目標響度做母帶 |
| 配合樂器 | 檔案本身不會檢查音符是否適合樂器 | 音符會對照取樣音色涵蓋的鍵檢查；有量測數據的合成器音色，`review` 也能指出起音太慢，以及持續音聲部裡衰減太早的地方 |
| 怎麼寫出來 | 單看檔案看不出來 | 先寫計畫，再一輪一輪改：`review` 拿樂譜對照計畫提問，每題都要改掉或寫下理由 |
| 你拿到什麼 | 一個 MIDI 檔 | WAV、FLAC、MP3、每個聲部的分軌、專案檔和 MIDI；循環的曲子另有一個寫好循環點、尾音折回循環開頭的 WAV |
| 改一個音 | 改檔案；聽起來如何仍要看播放的軟體或設備 | 重新渲染：輸入沒變的聲部可以沿用快取的音訊，`compare` 告訴你哪裡變了 |

## 運作方式

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.zh-TW-dark.svg">
    <img src="docs/images/pipeline.zh-TW.svg" alt="寫譜、檢查、演奏、渲染、混音、量測" width="900">
  </picture>
</p>

<details>
<summary><b>六個步驟的細節</b></summary>

1. **寫譜**：agent 先弄清楚需求，再抽十二個詞，把需求和這些詞連成一個場景或一段故事，用它決定曲名、曲式和音色。接著寫下計畫：這首曲子靠什麼讓人記住、高潮在哪、每段要做到什麼，然後才寫專案檔。比較長的曲子，agent 通常寫一支小小的 Python 腳本來產生，和聲、貝斯線、鼓都清楚好改。`studio.py start` 會先幫它寫好第一版：段落和聲部都命名好，每個聲部的樂器從已安裝的音色庫裡找好。大多數風格還有一份作曲語彙（`studio.py vocabulary`），列出公開資料記載的和弦進行、終止式、織體和節奏。
2. **檢查樂譜**：`review` 先從樂譜算出三張表（每段有哪些聲部、和弦多久換一次、旋律的節奏），再拿樂譜和計畫比對，問出對不上的地方。它也會列出刺耳的小二度和小九度、沒有好好解決的非和弦音、平行五度和八度，以及低音區擠在一起的音程。每個問題都有編號，agent 要逐一回答：改掉，或寫下為什麼這樣是刻意的。
3. **演奏**：演奏模型會加上真人演奏才有的偏差：時間和音量緩慢的起伏、稍微拖拍的貝斯、樂句的弧線、和弦裡各音不同時按下也不同時放開。新曲子還會套用預設的演奏，例如樂句尾和段落前稍微放慢、依和聲踩踏板、吉他和弦的刷弦，每一項都可以關掉，渲染結果也會記下套用了哪些。
4. **渲染**：取樣聲部由 FluidSynth 用各自的音色庫演奏；電子聲部用內建的合成器和鼓機，或 Surge XT 的音色。0.14 起，也可以交給你自己的 VST3 樂器，或用 sfizz 演奏 SFZ 音色庫。電吉他和電貝斯可以按弦彈，能寫悶音和死音，再經過吉他或貝斯音箱發聲。
5. **混音與母帶**：各聲部經過鼓、貝斯、節奏、合奏和主旋律匯流排，加上自動生成的殘響，最後由母帶處理做到專案的目標響度（預設 −16 LUFS，串流常用 −14 LUFS），真峰值不超過 −1 dBTP。每個聲部都能各自加 EQ、壓縮器、噪音門和效果（Surge XT 的效果、其中 75 種 Airwindows 演算法，或 0.14 起你自己的 VST3 效果器）。第一輪之前，agent 會先決定由誰負責低頻，再依每個聲部的角色和風格，從效果目錄（`studio.py effects`）裡挑處理方式。
6. **量測**：`analyze` 量每段的響度、頻譜、立體聲，以及主旋律比伴奏大聲多少，還能拿去和已發表錄音的量測比較。這些數字能指出問題在哪，但取代不了耳朵。

改一個音，通常只有那個聲部會重新合成，其他沒受影響的聲部像 DAW 裡凍結的音軌一樣直接用快取；但改動如果移動了全曲共用的速度線（套用預設演奏時，主旋律的一個音就可能），其他聲部也會重新合成。每一輪修改用一次 `round`：檢查樂譜、渲染草稿、量測，再和上一輪比較，每一步都有簡短的摘要。`compare` 會列出兩次渲染之間哪些分軌、匯流排和殘響變了、變在哪、差多少。

遊戲用的專案可以設定循環：殘響尾巴會折回循環開頭，循環點用 Godot 和 RPG Maker 讀得到的格式寫進 WAV 和 Ogg。循環也能拆成幾層，讓音樂隨著遊戲的緊張程度一層層加厚。想展示作品的話，`studio.py video` 會做出捲動的鋼琴捲簾影片，`studio.py still` 則畫出其中一個瞬間。

</details>

## 更多內容

<a id="install"></a>

<details>
<summary><b>安裝</b></summary>

**在哪裡跑。** 在你自己的電腦上，透過能執行指令的 agent 使用，在 Claude Code 測過。在 Codex 裡裝得起來，指令也能跑，但我們在 2026 年 12 月 24 日試的四個模型都不肯自己寫音符，要人改用 OpenAI 的 Sound 插件，所以目前沒辦法在那裡做新曲子。我們同一天也試過，下面這些在 Codex 裡還是能做：改一首現成曲子的音量和樂器再重新渲染，以及幫一段錄音混音、做母帶。安裝時要連一次網，之後會留著它的資料夾給下次用，大小從約 1 GB 到裝齊所有音色庫的約 15 GB。claude.ai 的對話和 Cowork 還沒測過；離線或每次對話都會重設的沙盒，沒辦法保留已安裝的環境。

**Claude Code**

```
/plugin marketplace add owoevan-dev/music-skill
/plugin install music-skill@music-skill
```

更新：在 `/plugin` 的 Installed 分頁打開它，選 **Update now**，或在終端機執行 `claude plugin update music-skill@music-skill`。第三方 marketplace 預設不會自動更新，要的話可以在 `/plugin` 的 Marketplaces 分頁打開。

**Codex CLI**

```
codex plugin marketplace add owoevan-dev/music-skill
codex plugin add music-skill@music-skill
```

更新：先執行 `codex plugin marketplace upgrade music-skill`，再執行一次 `codex plugin add music-skill@music-skill`。

**其他 agent**

```
npx skills add owoevan-dev/music-skill
```

更新：`npx skills update`。也可以直接把 `skills/music-production` 複製到 agent 的 skills 資料夾。

**渲染工具**：每台電腦裝一次就好，可以交給 agent 代勞。指令裡的 `<folder>` 是你自己選的資料夾，放在 skill 資料夾外面，裝的東西都會留在那裡。之後的對話只會在 `~/.music-skill/` 或 `MUSIC_SKILL_CONFIG` 指定的位置找設定檔，怎麼設見 [setup.md](skills/music-production/references/setup.md#where-later-sessions-find-the-configuration)。

需要 Python 3.10 以上和 NumPy。Linux 和 macOS 上，用虛擬環境把 NumPy 和系統的 Python 分開，下面的指令就能直接用 `python`（Debian 和 Ubuntu 要先 `sudo apt install python3-venv`）：

```
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
```

鋼琴捲簾的影片和圖片另外需要 Pillow，安裝流程不會自動裝：`python -m pip install pillow`。

Windows x64 會下載鎖定版本的 FluidSynth 和 FFmpeg 免安裝版，以及 Surge XT 合成器、同一個壓縮檔裡的 Surge XT Effects 和執行它們的宿主程式（約 55 MB），還有它的 3,008 個音色（約 217 MB）。加上 `--no-surge-catalog` 就只裝其中五十個經量測挑選的基本音色，加上 `--no-surge` 就完全不裝 Surge：

```
python skills/music-production/scripts/bootstrap.py --runtime <folder>/.runtime --config <folder>/local-config.json
```

Linux（Ubuntu 24.04、Debian 13 或更新）和 macOS 用系統套件；Surge XT 和它的音色會像 Windows 一樣自動下載（Linux 限 x86-64）：

```
sudo apt install fluidsynth ffmpeg libarchive-tools        # macOS：brew install fluid-synth ffmpeg
python skills/music-production/scripts/bootstrap.py --system --runtime <folder>/.runtime --config <folder>/local-config.json
```

macOS 上 Homebrew 的 `ffmpeg` 沒辦法輸出遊戲循環的 Ogg 版本（`loop.ogg`）。需要的話請執行 `brew install ffmpeg-full`，並在 bootstrap 指令加上 `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"`。

接著下載音色庫（本專案建好的版本）：三十二個全裝約下載 4 GB、安裝後約 10 GB；除非加上 `--delete-sources`，下載的檔案會留在 runtime 資料夾，所以請預留約 14 GB。`--only orchestra`、`band`、`world` 或 `examples`（範例曲用到的）可以只裝一組，也能直接寫音色庫名稱（`--only vcsl,rusty`）；專案用到還沒裝的音色庫時，會停下來告訴你安裝指令。加上 `--from-source` 會改從各發布者的原始取樣自己建；加上 `--tier lite` 則改裝精簡版（以 Ogg Vorbis 壓縮，三十二個總共下載約 1.7 GB、安裝後約 1.2 GB；FreePats 的六套在安裝時才轉成精簡版，用 Linux、macOS 系統的 FFmpeg 可能轉不出鎖定的版本，那時會維持完整版），是為了省空間的有損版本，預設仍是完整版。

```
python skills/music-production/scripts/fetch_soundbanks.py --config <folder>/local-config.json --runtime <folder>/.runtime --output <folder>/local-config.studio.json
```

不需要 GPU、帳號或音訊模型。安裝程式下載的工具和音色庫都來自發布者或本專案自己的 release，下載後會核對鎖定的雜湊值。

**它執行什麼、下載什麼、傳送什麼**：skill 執行的是它的 Python 腳本、FluidSynth、FFmpeg，以及有安裝時的 Surge XT，全部在你的電腦上跑，渲染不用連網；你另外加入的話，還有你在設定檔中指定的 VST3 外掛和 `sfizz_render`，以及你允許執行程式的插件（`plugin enable --code`）的程式：它的指令，還有 0.18 起的函式、檢查問題、樂器和效果器；這些都以你的權限執行。skill 自己的下載程式只從 github.com 和 GitHub 的下載主機（api.github.com、raw.githubusercontent.com、objects.githubusercontent.com、release-assets.githubusercontent.com，以及插件壓縮檔所在的 codeload.github.com：skill 會要求 agent 只在你開口時才用 `plugin add` 下載插件、用 `install` 下載可信任清單上的項目）下載工具和音色庫，從 PyPI 的檔案主機（files.pythonhosted.org）下載 Surge XT 用的 pedalboard wheel；只有從原始錄音建置音色庫時，才會連到愛荷華大學的 theremin.music.uiowa.edu。它會拒絕轉址到其他主機。唯一的例外是插件的音色庫：`plugin fetch` 只在你開口時，從配方指定的主機（作者自己的網站）下載，並接受它透過 HTTPS 轉往的主機，每一個都會列出。安裝程式會以鎖定的大小和 SHA-256 核對 pedalboard 的 wheel，再讓 pip 離線安裝這個檔案；NumPy 透過 pip 下載，除非你替 pip 設定了其他套件索引，否則來自 PyPI。它不傳送任何東西：沒有遙測、沒有帳號、不上傳（[PRIVACY.md](PRIVACY.md)）。

</details>

<details>
<summary><b>使用方式</b></summary>

直接用平常的話跟 agent 說就好：

> 幫我的益智遊戲標題畫面寫一首 90 秒的器樂曲，溫暖、帶點憂傷，用鋼琴和弦樂。

> 做一首 TV 尺寸的動漫片頭風格曲子，吉他樂團配鋼琴主旋律。

> 幫我的視覺小說寫一段悲傷場景的循環配樂：柔和的鋼琴和大提琴，安靜到可以邊聽邊讀。

> 幫我的賽車遊戲寫一段夜間駕駛的 synthwave 配樂：100 BPM，閘門殘響小鼓，滑音主旋律。

> 主旋律用我裝的 VST3 合成器來彈。

> 幫我裝這個曲風包，然後用它的曲風寫一首：https://github.com/<作者>/<庫>@<完整的 commit>

> 這首不要隨機抽詞，用這幾個詞：燈塔、渡輪、霜。

> 第 33 小節的副歌旋律太忙了，簡化一下再重新渲染。

> 跟上一版比，改了哪裡？讓我聽聽差別。

> 也把 MIDI 和分軌給我。

</details>

<details>
<summary><b>音色庫</b></summary>

| 樂器 | 音色庫 | 授權 |
|---|---|---|
| 鋼琴與鍵盤 | Alexander Holm 的 [Salamander Grand Piano V3](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/)，以十六種力度錄下的 Yamaha C5，取自 sfzinstruments 專案的 [FLAC 版](https://github.com/sfzinstruments/SalamanderGrandPiano)，由本專案修剪、調齊音量，錄到腳步聲與碰撞聲的地方也做了修補；VCSL（Versilian Studios）的 Steinway B、Kawai 平台鋼琴、直立鋼琴、大鍵琴、Yamaha TX81Z FM 音色和管風琴；Versilian Studios 和 Karoryfer Samples 的 Osiris Piano，分別錄了踩與不踩延音踏板的版本 | CC0；Salamander：作者於 2022 年聲明為公有領域，之前是 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| 管弦樂 | VSCO 2 Community Edition（Versilian Studios）的弦樂（含分部、震音與撥奏）、銅管、長號、低音號、低音提琴、木管、短笛和鐘琴；VCSL 的豎琴、木槌類打擊樂、管鐘、定音鼓和管弦打擊樂；愛荷華大學電子音樂工作室的法國號、低音長號、單簧管、長笛、獨奏弦樂和打擊樂 | CC0；愛荷華：可自由用於任何用途，沒有限制 |
| 樂團 | FreePats FSBS 電吉他（兩種破音、一種乾淨音色，以及拾音器直錄）；Bass YR 撥片與指彈貝斯，取樣由 Andrea Biasior 錄製；Karoryfer Samples 的 Big Rusty Drums、五弦貝斯、撥奏低音提琴、弧頂爵士吉他、上低音薩克斯風和低音號；Karoryfer Lecolds 與 bigcat instruments 的獨奏大提琴；愛荷華大學電子音樂工作室的尼龍弦古典吉他 | CC0；愛荷華：可自由用於任何用途，沒有限制 |
| 獨奏與世界樂器 | VCSL 的次中音薩克斯風、saxello、直笛、陶笛、口琴、民謠豎琴、越南箏（đàn tranh）、psaltery（撥弦齊特琴）、卡林巴、巴拉風和世界打擊樂；二胡；次中音鋼鼓；人聲「啊」 | CC0；鋼鼓：Unlicense |
| 合成器 | 內建的合成器與鼓機；Surge XT 和它的 3,008 個原廠與第三方音色（其中五十個經量測挑選）、Surge XT Effects，選用、預設安裝 | 內建：MIT；Surge XT 與 Surge XT Effects：GPL-3.0-or-later，由獨立的 GPL 程式執行 |
| 其他樂器 | MuseScore MS Basic | MIT |

安裝程式提供的錄音音色庫，有的是 CC0，有的可以自由用於任何用途（愛荷華大學的錄音），有的由作者聲明為公有領域（Salamander 鋼琴和鋼鼓）；照我們的理解，用它們做的音樂都不用署名。Surge XT 和 Surge XT Effects 是 GPL-3.0-or-later，只在本專案獨立的 GPL 程式裡執行（`surge_host.py`、`surgefx_host.py`，當成 VST3 外掛用時則是一般宿主程式 `vst3_host.py`）；GPL 規範的是程式本身，不是它們演奏出來的音樂。MS Basic 是其他聲部備用的 General MIDI 音色庫，採用 MIT：複製或改作這個音色庫時要保留它的聲明，用它演奏的音樂同樣不用署名。你自己加的音色庫、VST3 和 SFZ 仍適用它們各自的授權。來源和我們對各項授權的解讀列在 [THIRD_PARTY.md](THIRD_PARTY.md)。

</details>

<details>
<summary><b>效果如何</b></summary>

`selfcheck.py` 共有 362 項檢查（沒有渲染設定時為 278 項），從 MIDI 來回轉換、壓縮檔安全，到實際渲染都有。舉例來說：測試曲只改一個音時，只有一個聲部重新合成，`compare` 也只在受影響的檔案裡、從那個音開始找到差異；響度量測對 BS.1770 的標準測試音讀出 −3.01 LUFS。CI 會在 Ubuntu、macOS 和 Windows 上跑這些檢查，包括實際渲染。

不過音樂好不好聽是另一回事，只有實際聽了才知道。上面那九首曲子，就是這個 repo 最好的證據。

</details>

<details>
<summary><b>常見問題</b></summary>

**做出來的音樂可以用在影片、遊戲或商業作品嗎？** 如果用的是標準安裝提供的工具和音色庫，就可以，也不必註明用了 music-skill 或它安裝的音色庫。你自己加入的錄音、樂器或插件，請看它們各自的條款，並附上它們要求的署名。專案裡如果有別人的檔案或預設音色，分享之前請先確認可以分享。FFmpeg、Surge XT 和 Surge XT Effects 的 GPL 授權規範的是程式本身，不是經過它們處理的音樂。至於你對 agent 幫你寫的音樂有沒有著作權，要看你所在地的法律，以及你參與了多少。

**哪些 agent 可以用？** 能載入 Agent Skills、能執行 Python、也會自己寫音符的都可以：Claude Code（用 plugin 安裝），以及其他 agent（用 `npx skills` 安裝）。Codex CLI 也能用 plugin 安裝，但它的模型目前不肯寫音符（見[在哪裡跑](#install)）。

**需要網路或 GPU 嗎？** 不需要 GPU。只有安裝時，以及你之後要求下載東西（插件、音色庫）時需要網路；渲染在 CPU 上離線進行。skill 不會把你的專案檔傳給任何人；你的 agent 會把它讀到的內容送給它自己的模型。另外，你允許執行程式碼的插件和你加入的 VST3 外掛是獨立的程式，可能會自己連網。

**可以用自己的樂器嗎？** 可以，而且方法不只一種：SF2 音色庫（`studio.py add-soundfont`）、你自己的 VST3 樂器和效果器（`studio.py add-vst3`）、SFZ 音色庫（透過 sfizz，`studio.py add-sfz`），或你自己錄的取樣（`soundbank.py folder` 一個指令就能做成音色庫）。自己加的東西保留它原本的授權，發表作品前記得確認。

**我可以做插件分享給別人嗎？** 可以，這正是 0.14 想要的。插件放在你自己的庫，這個專案不審查、不代管，也不推薦任何插件；作者可以在 Discussions 的 [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) 分類自己分享。做法、範本和檢查指令（`plugin check`）都在 [plugins.md](skills/music-production/references/plugins.md)。

</details>

<details>
<summary><b>限制</b></summary>

- 不會唱歌，也不寫歌詞。
- agent 聽不到聲音。`review` 和 `analyze` 只能找出問題，好不好聽要人聽；skill 也要求 agent 不能說自己聽過。
- VST3 目前只在 Windows 上實測過。agent 不開 VST3 外掛的視窗時，只能一個一個設參數，又聽不到結果，所以要做出特定的音色，最好用外掛的預設檔，或由你開視窗調好。宿主程式不會把速度和小節位置告訴外掛，所以跟著速度同步的效果不會跟著曲子的速度。
- sfizz 只有 Windows 版能從可信任清單安裝（`studio.py install sfizz`）；Linux 和 macOS 要自己裝 `sfizz_render`，再用 `add-tool sfizz` 指定。
- 音色的上限取決於免費音色庫：YR 貝斯只有一層力度，弦樂起音偏慢，馬林巴、木琴和短笛的取樣稀疏，取樣吉他的推弦是整段取樣變調。
- 還沒有鋼弦木吉他、合唱，以及二胡和越南箏以外的東亞樂器音色庫；這些聲部只能用 MS Basic 取樣稀疏的 General MIDI 音色，或你自己加的音色。
- Surge XT 的振盪器每次都從隨機相位開始，同一個 Surge 聲部每次合成都會有一點點差異；部分 Surge XT 效果（例如 Tape）、有些 VST3 外掛和 music-skill 插件，每次的輸出也不同。渲染快取會保留其中一次的結果，直到它的輸入有改動為止。其他部分在同一台電腦上每次渲染都完全一樣。
- 長曲裡如果有很多合成器或效果處理的聲部，會吃不少記憶體；可用記憶體不夠時，渲染會自動減少同時處理的聲部數，也可以用 `--jobs` 指定。
- Linux 和 macOS 用系統的 FluidSynth 和 FFmpeg，渲染結果可能和 Windows 的鎖定版本有些微差異。

</details>

## 文件

| | |
|---|---|
| [SKILL.md](skills/music-production/SKILL.md) | agent 照著走的工作流程和主要指令 |
| [plugins.md](skills/music-production/references/plugins.md) | 插件：安裝、使用，以及怎麼自己做一個 |
| [setup.md](skills/music-production/references/setup.md) | 在 Windows、Linux 和 macOS 安裝渲染工具，以及 VST3、SFZ 和可信任清單 |
| [schema.md](skills/music-production/references/schema.md) | 專案檔：樂譜、演奏與混音 |
| [arrangement.md](skills/music-production/references/arrangement.md) | 曲式、旋律、和聲配置與各聲部的職責 |
| [performance-and-mix.md](skills/music-production/references/performance-and-mix.md) | 演奏與匯流排混音 |
| [measuring.md](skills/music-production/references/measuring.md) | 怎麼讀 `analyze` 與 `compare` 的結果 |
| [soundbanks.md](skills/music-production/references/soundbanks.md) | 各音色庫，以及怎麼加入自己的音色庫 |
| [outputs.md](skills/music-production/references/outputs.md) | 各指令寫出的檔案，以及渲染資料夾的格式約定 |
| [曲風指南](skills/music-production/references) | 電子音樂與 techno、嘻哈節拍與 trap、爵士、藍調、巴薩諾瓦與放克、搖滾與金屬、流行與抒情曲、電影配樂與恐怖、動漫片頭、遊戲與場景配樂、管弦樂、巴洛克、管風琴、鋼琴與室內樂 |
| [sources-and-rights.md](skills/music-production/references/sources-and-rights.md) | 使用外部樂譜、MIDI 與取樣的注意事項 |

文件本身是英文寫的。

## 參與貢獻

歡迎在 [Issues](https://github.com/owoevan-dev/music-skill/issues) 回報錯誤、給試聽意見或推薦音色庫。使用上的問題和想法請到 [Discussions](https://github.com/owoevan-dev/music-skill/discussions)，也歡迎在那裡分享你用它做的音樂；做好的插件可以發到 [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) 分類。文件和翻譯的 Pull Request 也很歡迎，目前開放的範圍和流程寫在 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 授權

本專案自己的程式碼與文件採用 [MIT](LICENSE) 授權（下面列出的三個宿主程式除外）；第三方資料、對它們的量測結果和引用的片段保留各自的條款，列在 [THIRD_PARTY.md](THIRD_PARTY.md)。範例的錄音與樂曲以 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 釋出到公有領域。第三方工具和音色庫保留各自的授權，不包含在這個 repo 裡：工具從發布者下載，三十二個音色庫預設從本專案的 release 下載，其中二十六個以發布者的取樣建置，六個是 FreePats 的原檔重新打包。`skills/music-production/scripts/surge_host.py` 和 `surgefx_host.py` 採用 GPL-3.0-or-later，與它們執行的 Surge XT、Surge XT Effects 相同；執行你設定的 VST3 外掛的一般宿主程式 `vst3_host.py` 也是（載入它們的 pedalboard 是 GPL-3.0）。VST 是 Steinberg Media Technologies GmbH 的註冊商標。範例的圖是程式直接從各自的專案檔畫出來的，圖中文字用 Noto Sans TC（SIL Open Font License）；logo 的文字是將 Noto Serif TC（SIL Open Font License）轉成外框。
