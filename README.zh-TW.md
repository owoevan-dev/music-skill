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

music-skill 是一個 [Agent Skill](https://agentskills.io)，讓 AI agent 像作曲家加上一間小錄音室那樣，寫出原創的器樂曲。每一個音都由 agent 寫下，skill 負責檢查樂譜、用取樣樂器演奏、混音和母帶後製。

整個過程沒有用到任何音訊生成模型。除了 MP3 和 WAV，你還會拿到 MIDI、每個聲部各自的音軌，以及一份專案檔：裡面任何一個音都能改，改完再重新渲染。

每首曲子都從隨機抽出的十二個詞開始。agent 把這些詞和你的需求連成一個場景，由這個場景決定你沒說到的部分，所以同一個需求做出來的兩首曲子會比較不像。你也可以自己給詞，或是不要詞。

https://github.com/user-attachments/assets/c3ed1032-8239-42ee-82c1-b0ed69fa7651

## 試聽

九首曲子，都由 Claude Opus 5.5 以 xhigh effort 做成。每首都是單次完成，只給了一則訊息：[九首共用的開頭](examples/prompt.md)，加上幾句需求。曲名、曲式和音色都由 agent 自己決定，每個音都是它寫的，審查和修改也由它自己完成。製作期間沒有人回覆它，它寫的音符也沒有人修改過。每個題目只做一次，九首全部都在這裡。每首的頁面都列出它抽到的十二個詞，以及 agent 用這些詞連成的場景。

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

樂曲和錄音都是 CC0；錄音是 MP3 檔，放在 release [examples-6](https://github.com/owoevan-dev/music-skill/releases/tag/examples-6)。0.7.0 的六首示範（六個模型各一首）在 release [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5)。[原版與修改版對照](examples/before-after) 把一首小曲改掉一個音，再用 `compare` 列出渲染裡跟著變的所有地方：那個聲部、它的匯流排、殘響尾巴和母帶。

## 快速開始

1. 安裝這個 skill。在 Claude Code 裡：

   ```
   /plugin marketplace add owoevan-dev/music-skill
   /plugin install music-skill@music-skill
   ```

   Codex CLI：`codex plugin marketplace add owoevan-dev/music-skill`，再 `codex plugin add music-skill@music-skill`。其他 agent：`npx skills add owoevan-dev/music-skill`。
2. 請 agent 安裝渲染工具和音色庫。它會執行[安裝](#install)一節的指令：下載約 3.7 GB，在我們的測試電腦上接著約五分鐘就完成其餘步驟。
3. 用平常的話點一首曲子：

   > 幫我的 RPG 寫一首一分鐘、可以循環的城鎮主題：直笛、豎琴和輕柔的弦樂。

你會拿到 MP3 和 WAV、MIDI、每個聲部的分軌、加起來就是完整混音的匯流排與殘響回送，以及專案檔。

> **在做遊戲嗎？** [sfx-skill](https://github.com/owoevan-dev/sfx-skill) 用同樣的方式設計音效：每個聲音都是可編輯的圖層，不用音訊生成模型，可匯出到 Godot、Unity、Unreal、Roblox 和網頁。

## 為什麼不直接生成？

| | 文字轉音樂的模型 | music-skill |
|---|---|---|
| 改一個音 | 重新生成整首或其中一段 | 直接改那個音，不受影響的聲部直接用快取 |
| 你拿到什麼 | 一個音訊檔 | 音訊、MIDI、每個聲部的分軌和專案檔 |
| 聲音從哪裡來 | 模型內部 | 錄下的真實樂器和合成器，每一個都標明授權 |
| 配合場景或關卡 | 大致吻合 | 精確到小節：循環點、命中點、準確的長度 |
| 同一首再做一次 | 新的一次生成 | 同一個專案渲染出相同的聲音（Surge XT 聲部除外） |

如果 Claude 或其他 agent 已經在幫你剪影片或做遊戲，它本來就知道音樂要配合什麼：每個場景多長、轉場落在哪裡、旁白何時開始、關卡怎麼循環。它可以照著這些數字寫：在揭曉的那一刻推到最高點、旁白底下的配樂收小、循環和關卡一樣長；剪輯改了，就只重寫移動到的那幾小節。

## 運作方式

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.zh-TW-dark.svg">
    <img src="docs/images/pipeline.zh-TW.svg" alt="寫譜、檢查、演奏、渲染、混音、量測" width="900">
  </picture>
</p>

<details>
<summary><b>六個步驟的細節</b></summary>

1. **寫譜**：agent 先確定需求要的是什麼，再替這首曲子隨機抽出十二個詞，把需求和這十二個詞連成一個整體（一個場景或一段故事），由它決定需求沒說到的部分：曲名、曲式、音色。接著寫下計畫（這首曲子靠什麼辨認、高潮在哪裡、用什麼手段、每個段落要做到什麼），再寫出專案檔。每個音的音高和長度記在樂譜裡；怎麼演奏（力度、時間點、放開的時機）另外記錄。較長的曲子通常由 agent 寫一支簡短的 Python 腳本來產生，讓和聲配置、貝斯線和鼓的樂句都清楚好改。`studio.py start` 會寫出腳本的第一版：段落和聲部都已命名，每個聲部的樂器從已安裝的音色庫裡找好，再加上一個負責記帳的小工具（穩定的音符編號、每個音怎麼演奏，並逐一檢查每個音都落在該樂器有取樣的鍵上）。樂譜可以在不同段落換拍號；大多數風格還有一份作曲語彙（`studio.py vocabulary`），列出公開資料記載的和弦進行、終止式、織體和節奏，供 agent 選用或變化。
2. **檢查樂譜**：`review` 一開頭先列出三張從樂譜算出的表（每個段落有哪些聲部發聲、和弦多久換一次、旋律的節奏），再拿樂譜對照計畫，問出兩者不符的地方。它會列出聲部之間持續的小二度和小九度；為和弦外的每個音標出經過音、掛留音等非和弦音的類型，並詢問沒有級進解決的音；還會列出獨立聲部之間的平行五度、八度，以及音域過低的密集音程。每個問題都有識別碼，以它開頭的書面決定就是對那個問題的回答，讓每一處都是刻意的選擇，而不是意外。
3. **演奏**：演奏模型加上真人演奏會有的偏差：每位樂手在時間和音量上緩慢的起伏、稍微拖拍的貝斯、樂句的起伏弧線，以及和弦裡各音不會同時按下、也不會同時放開。取樣的主旋律可以圓滑奏，也可以推弦。新曲子渲染時還會套用預設的演奏，每一項都可以關閉：全曲共用的速度線，在樂句尾、段落前和結尾稍微放慢；持續音的漸強；依和聲踩踏板、突出旋律的鋼琴；吉他和弦的刷弦；以及稍微延後的鼓反拍。渲染結果會記錄套用了哪些。
4. **渲染**：FluidSynth 用有授權的 SoundFont 音色庫，讓每個取樣聲部用各自的樂器演奏；電子聲部則由內建的合成器和鼓機，或 Surge XT 合成器的音色演奏。電吉他和電貝斯可以按弦彈奏，能寫悶音和死音，並透過五種吉他音箱音色和一種貝斯音箱音色發聲。列出的 19 個音色上的持續獨奏聲部，也可以要求「自己的樂器」（`character`）：錄音的每個音依泛音與噪音的模型重建，保留每個音的起音；或依寫明的用途做改造（makeover）。兩者都不會預設套用。
5. **混音與母帶**：各聲部經過鼓、貝斯、節奏、合奏和主旋律匯流排，以及四種自動生成的殘響，最後由母帶處理做到 專案的目標響度（預設 −16 LUFS，串流常用 −14 LUFS），真峰值不超過 −1 dBTP。採用新版混音規則時，主旋律會保持在你寫的音量附近，母帶以真峰值限制器收尾；管弦樂曲還能指定聽起來離樂手多近，從樂手身邊到音樂廳的座位。每個聲部都可以各自加上 EQ、壓縮器、噪音門和效果（Surge XT 的殘響、合唱、鑲邊、相位、旋轉喇叭、破音、延遲、磁帶、顆粒、環形調變、移頻，以及其中內建的 75 種 Airwindows 演算法等），經過 Surge XT 的效果之後，聲部會回到進入效果前的音量。第一輪前，agent 會檢查每個聲部、先決定由哪些聲部負責低頻，再依每個聲部的角色和風格，從一份目錄（`studio.py effects`）裡一次決定它的處理：目錄寫明每個工具的作用，以及該風格的公開資料記載的用法。管弦樂與管風琴可以略過壓縮器，保留完整的強弱對比；電子音樂可以加上側鏈閃避、跟著速度走的延遲、濾波掃頻，以及俱樂部等級的響亮母帶。聲部可以在立體聲場裡移動，混音還可以另外輸出一個耳機版本，把每個聲部放在頭部周圍的某個方向。
6. **量測**：`analyze` 會量出每個段落的響度、頻譜和立體聲、主旋律比伴奏大聲多少，並把母帶的音色平衡拿去和已發表的商業錄音量測，或同曲風的參考比較。這些數字能指出問題所在，但不能取代實際聆聽。

改一個音，那個聲部會重新合成。一個聲部所依賴的一切（包括自己的音符、演奏和混音、實際播放的速度，以及側鏈壓低所跟隨的聲部）都沒變時，會像 DAW 裡凍結的音軌一樣，直接使用快取中處理好的分軌。套用預設演奏的曲子，如果改動移動了全曲共用的速度線（旋律的一個音就可能），其他聲部也會重新合成。每次渲染都會用所有聲部重新混音，所以共用殘響、殘響尾巴和母帶都會跟著改變。每一輪修改用一次 `round`：檢查樂譜、渲染草稿（聲音相同，只省去交付才需要的檔案）、測量，再與上一輪比較，每一步都給出簡短摘要。`compare` 會列出兩次渲染之間的差異：哪些聲部重新合成，以及哪些分軌、匯流排和殘響回送有變、變在哪裡、差多少。

遊戲用的專案可以設定循環：渲染時會把殘響尾巴折回循環開頭，並用 Godot 和 RPG Maker 讀取的格式，把循環點寫進 WAV 與 Ogg 檔，每個段落也標上提示點。循環還能拆成幾層，各層加起來就是完整混音，讓音樂隨著遊戲緊張程度逐層加厚。

想展示作品時，`studio.py video` 會把渲染結果做成捲動的鋼琴捲軸影片，音軌就是母帶：每個音照實際演奏的樣子呈現，每個聲部都列在圖例裡、演奏時會亮起（大編制放不下的名字會合併成「+N more」，只顯示數量），預設控制在 10 MB 以內（GitHub 上傳影片的上限）。`studio.py still` 則畫出其中一個瞬間的圖片。

</details>

## 更多內容

<a id="install"></a>

<details>
<summary><b>安裝</b></summary>

**在哪裡執行。** 在你自己的電腦上，透過能在那裡執行指令的 agent 使用；已在 Claude Code 和 Codex 測試過。安裝時需要連網一次，並會保留它的資料夾供之後的工作階段使用，大小從約 1 GB 到裝滿全部音色庫的約 12 GB。claude.ai 的對話和 Cowork 尚未測試；離線或每次對話都會重設的沙盒無法保留安裝。

**Claude Code**

```
/plugin marketplace add owoevan-dev/music-skill
/plugin install music-skill@music-skill
```

更新：在 `/plugin` 的 Installed 分頁打開它，選 **Update now**，或在終端機執行 `claude plugin update music-skill@music-skill`。第三方 marketplace 預設不會自動更新，要的話可以在 `/plugin` 的 Marketplaces 分頁開啟。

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

更新：`npx skills update`。

也可以直接把 `skills/music-production` 複製到 agent 的 skills 資料夾。

**渲染工具**：每台電腦設定一次，可以交給 agent 代勞。指令裡的 `<folder>` 是你自選的資料夾，放在 skill 自己的資料夾之外，安裝的內容會留在那裡。

需要 Python 3.10 以上和 NumPy。在 Linux 和 macOS 上，用虛擬環境把 NumPy 和系統的 Python 分開，下面的指令也就能用 `python`（Debian 和 Ubuntu 要先 `sudo apt install python3-venv`）：

```
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
```

鋼琴捲軸的影片和圖片另外需要 Pillow，安裝流程不會自動裝：`python -m pip install pillow`。

Windows x64 會下載鎖定版本的 FluidSynth 和 FFmpeg 免安裝版，以及 Surge XT 合成器、同一個壓縮檔裡的效果器（Surge XT Effects）和執行它們的外掛主程式（約 55 MB）與它的 3,008 個音色（約 217 MB）；加上 `--no-surge-catalog` 就不裝這些音色，加上 `--no-surge` 就完全不裝 Surge：

```
python skills/music-production/scripts/bootstrap.py --runtime <folder>/.runtime --config <folder>/local-config.json
```

Linux（Ubuntu 24.04、Debian 13 或更新）和 macOS 使用系統套件；Surge XT 和它的音色會像 Windows 一樣自動下載（Linux 限 x86-64）：

```
sudo apt install fluidsynth ffmpeg libarchive-tools        # macOS：brew install fluid-synth ffmpeg
python skills/music-production/scripts/bootstrap.py --system --runtime <folder>/.runtime --config <folder>/local-config.json
```

macOS 上 Homebrew 的 `ffmpeg` 無法輸出遊戲迴圈的 Ogg 版本（`loop.ogg`）。需要時請執行 `brew install ffmpeg-full`，並在 bootstrap 指令加上 `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"`。

接著下載音色庫（本專案建好的版本）：全部三十一個下載約 3.6 GB、安裝後約 8 GB；除非加上 `--delete-sources`，下載的檔案會留在 runtime 資料夾，所以請預留約 12 GB。`--only orchestra`、`band`、`world` 或 `examples`（範例曲用到的音色庫）可以只裝一組，也可以直接寫音色庫名稱（`--only vcsl,rusty`）；專案用到還沒安裝的音色庫時，會停下來並列出安裝指令。加上 `--from-source` 則改從各發布者的原始取樣自行建置。加上 `--tier lite` 則改裝各音色庫的精簡版：每個取樣各自以 Ogg Vorbis 編碼存在 SoundFont 裡，三十一個總共下載約 1.6 GB、安裝後約 1 GB。六個 FreePats 音色庫的精簡版是在安裝時現場轉換：用 Windows 安裝流程固定的 FFmpeg 會符合鎖定的 hash；用 Linux、macOS 系統的 FFmpeg 可能不符，這時就保留完整版，任何精簡版不符合鎖定 hash 的音色庫都一樣。精簡版是有損的副本，用來節省空間；預設仍是完整版。

```
python skills/music-production/scripts/fetch_soundbanks.py --config <folder>/local-config.json --runtime <folder>/.runtime --output <folder>/local-config.studio.json
```

不需要 GPU、帳號或音訊模型。所有檔案都從發布者或本專案自己的 release 下載，並以鎖定的 SHA-256 核對。

**它執行什麼、下載什麼、傳送什麼**：skill 執行的是它的 Python 腳本、FluidSynth、FFmpeg，以及已安裝時的 Surge XT，全部在你的電腦上執行，渲染不需要連網。skill 自己的下載程式只從 github.com 和 GitHub 的下載主機（api.github.com、raw.githubusercontent.com、objects.githubusercontent.com、release-assets.githubusercontent.com）下載工具和音色庫，從 PyPI 的檔案主機（files.pythonhosted.org）下載 Surge XT 用的 pedalboard wheel；只有從原始錄音建置音色庫時，才會連到愛荷華大學的 theremin.music.uiowa.edu。它會拒絕轉址到其他主機。安裝程式會以鎖定的大小和 SHA-256 核對 pedalboard 的 wheel，再讓 pip 離線安裝這個檔案；NumPy 透過 pip 下載，除非你替 pip 設定了其他套件索引，否則來自 PyPI。它不傳送任何東西：沒有遙測、沒有帳號、不上傳（[PRIVACY.md](PRIVACY.md)）。

</details>

<details>
<summary><b>使用方式</b></summary>

直接用平常的話告訴 agent：

> 幫我的益智遊戲標題畫面寫一首 90 秒的器樂曲，溫暖、帶點憂傷，用鋼琴和弦樂。

> 做一首 TV 尺寸的動漫片頭風格曲子，吉他樂團配鋼琴主旋律。

> 幫我的視覺小說寫一段悲傷場景的循環配樂：柔和的鋼琴和大提琴，安靜到可以邊聽邊讀。

> 寫兩分鐘的管弦樂：日出，從安靜的法國號獨奏到整個樂團。

> 幫我的賽車遊戲寫一段夜間駕駛的 synthwave 配樂：100 BPM，閘門殘響小鼓，滑音主旋律。

> 幫雨天咖啡館的場景寫一首巴薩諾瓦：尼龍弦吉他、長笛和輕柔的鼓。

> 這首不要隨機抽詞，用這幾個詞：燈塔、渡輪、霜。

> 這首不要聯想詞。

> 把完成的曲子做成鋼琴捲軸影片，放在我的專案頁面上。

> 用我放在 ~/samples/kalimba 的取樣做成一個樂器（檔名像 kalimba_C4.wav 這樣），拿來演奏旋律。

> 第 33 小節的副歌旋律太忙了，簡化一下再重新渲染。

> 跟上一版比，改了哪裡？讓我聽聽差別。

> 也把 MIDI 和分軌給我。

</details>

<details>
<summary><b>音色庫</b></summary>

| 樂器 | 音色庫 | 授權 |
|---|---|---|
| 鋼琴與鍵盤 | VCSL（Versilian Studios）的 Steinway B、Kawai 平台鋼琴、直立鋼琴、大鍵琴、Yamaha TX81Z FM 音色和管風琴；Karoryfer Samples 的 Osiris Piano，分別錄了踩與不踩延音踏板的版本 | CC0 |
| 管弦樂 | VSCO 2 Community Edition（Versilian Studios）的弦樂（含分部、震音與撥奏）、銅管、長號、低音號、低音提琴、木管、短笛和鐘琴；VCSL 的豎琴、木槌類打擊樂、管鐘、定音鼓和管弦打擊樂；愛荷華大學電子音樂工作室的法國號、低音長號、單簧管、長笛、獨奏弦樂和打擊樂 | CC0；愛荷華：可自由用於任何用途，沒有限制 |
| 樂團 | FreePats FSBS 電吉他（兩種破音、一種乾淨音色）；Bass YR 撥片與指彈貝斯，取樣由 Andrea Biasior 錄製；Karoryfer Samples 的 Big Rusty Drums、五弦貝斯、撥奏低音提琴、弧頂爵士吉他、上低音薩克斯風和低音號；Karoryfer Lecolds 與 bigcat instruments 的獨奏大提琴；愛荷華大學電子音樂工作室的尼龍弦古典吉他 | CC0；愛荷華：可自由用於任何用途，沒有限制 |
| 獨奏與世界樂器 | VCSL 的次中音薩克斯風、saxello、直笛、陶笛、口琴、民謠豎琴、越南箏（đàn tranh）、psaltery（撥弦齊特琴）、卡林巴、巴拉風和世界打擊樂；二胡；次中音鋼鼓；人聲「啊」 | CC0；鋼鼓：Unlicense |
| 合成器 | 內建的合成器與鼓機；Surge XT 和它的 3,008 個原廠與第三方音色（其中五十個精選）、Surge XT Effects，選用、預設安裝 | 內建：MIT；Surge XT 與 Surge XT Effects：GPL-3.0-or-later，由獨立的 GPL 程式執行 |
| 其他樂器 | MuseScore MS Basic | MIT |

錄音音色庫都是 CC0、可自由用於任何用途而沒有限制（愛荷華大學的錄音），或已捐贈給公有領域（鋼鼓），用它們做的音樂不需要署名。Surge XT 和 Surge XT Effects 採用 GPL-3.0-or-later，只在本專案獨立的 GPL 程式（`surge_host.py`、`surgefx_host.py`）裡執行；GPL 規範的是程式本身，不是它們演奏出來的音樂。MS Basic 是其他聲部退而使用的 General MIDI 音色庫，採用 MIT：它的聲明隨音色庫本身的複製和改作保留，用它演奏的音樂同樣不需要署名。來源和我們對各項授權的解讀列在 [THIRD_PARTY.md](THIRD_PARTY.md)。

</details>

<details>
<summary><b>效果如何</b></summary>

`selfcheck.py` 共有 264 項檢查（沒有渲染設定時為 211 項），從 MIDI 來回轉換、壓縮檔安全，到實際渲染都包括在內。例如：測試曲只改一個音時，只有一個聲部重新合成，而 `compare` 只在受影響的檔案裡、從那個音開始找到差異；舊的單一殘響混音能逐位元重現先前的版本；響度量測對 BS.1770 的標準測試音讀出 −3.01 LUFS。CI 會跑完所有檢查（包括渲染），環境是 Ubuntu（FluidSynth 2.3、FFmpeg 6.1）、macOS（FluidSynth 2.6、FFmpeg 9.0）和 Windows（固定版本的 FluidSynth 2.6.3、FFmpeg 9.0.2，加上 Surge XT）。

音樂好不好聽是另一回事，只有實際聆聽才知道。上面這些曲子是這個 repo 最好的證據。

</details>

<details>
<summary><b>常見問題</b></summary>

**做出來的音樂可以用在影片、遊戲或商業作品嗎？** 這個 skill 和它安裝的音色庫對你做出來的東西沒有任何要求。音色庫都不需要署名：選用音色庫是 CC0 或可自由使用，MS Basic 的 MIT 授權對用它演奏的音樂沒有任何要求。GPL 授權的程式（FFmpeg、Surge XT、Surge XT Effects）規範的是程式本身，不是經過它們處理的音樂。至於你對 agent 幫你寫的音樂是否享有著作權，取決於你所在地的法律，以及你參與塑造了多少。

**哪些 agent 可以用？** 任何能載入 Agent Skills 並執行 Python 的 agent：Claude Code 和 Codex CLI（以外掛安裝），以及透過 `npx skills` 安裝的其他 agent。

**需要網路或 GPU 嗎？** 只有安裝時需要網路；渲染在 CPU 上離線進行。你的專案檔不會傳給任何人，只有你的 agent 會把它讀到的內容送給它自己的模型。

**可以用自己的樂器嗎？** 任何 SF2 音色庫都可以：用 `studio.py add-soundfont` 加進設定檔，再在聲部裡指定它（見 [soundbanks.md](skills/music-production/references/soundbanks.md)）。自己加的音色庫保留它原本的授權，發表作品前請先確認。如果是自己錄的音，`soundbank.py folder` 一個指令就能建成音色庫，每個取樣的音高從檔名讀出；`soundbank.py sfz` 則能把 SFZ 樂器建成音色庫，並列出音色庫裝不下的部分（見 [soundbank-building.md](skills/music-production/references/soundbank-building.md)）。

</details>

<details>
<summary><b>限制</b></summary>

- 不會唱歌、不寫歌詞。外掛只支援 Surge XT 和 Surge XT Effects，還不能載入你自己的 VST 外掛。
- SFZ 樂器只讀取其中一部分：交叉淡化會改成切點，控制器、濾波器和效果則會列為未使用。
- 音色的上限取決於免費音色庫：YR 貝斯只有一層力度，弦樂起音偏慢，馬林巴、木琴與短笛的取樣稀疏，取樣吉他的推弦是把整段取樣變調，不會有真實琴弦的音色變化。
- 目前還沒有鋼弦木吉他、合唱，以及二胡和越南箏以外的東亞樂器音色庫；這些聲部只能用 MS Basic 取樣稀疏的 General MIDI 音色。
- Surge XT 的振盪器每次都從隨機相位開始，所以同一個 Surge 聲部每次合成都會有細微差異；渲染快取會保留一次的結果，直到它的合成輸入有改動為止。它的節拍同步延遲和 LFO 每個聲部只用一個速度：該聲部大多數音符起始時的樂譜速度，所以弱起拍或漸慢不會決定它，曲中變速也不會跟著改。其他部分每次渲染都完全相同。
- agent 聽不到聲音。`review` 和 `analyze` 只能找出問題，結果必須由人來聽；skill 也要求 agent 不得宣稱自己聽過。
- 長曲裡如果有很多合成器或效果處理的聲部，會用掉不少記憶體，同時渲染的每個聲部最多約 2 GB；可用記憶體不足時，渲染程式會自動減少同時處理的聲部數，也可以用 `--jobs` 指定。
- Linux 和 macOS 使用系統的 FluidSynth 和 FFmpeg，渲染出的取樣可能和 Windows 的鎖定版本有些微差異。

</details>

## 文件

| | |
|---|---|
| [SKILL.md](skills/music-production/SKILL.md) | agent 依循的工作流程，以及所有指令 |
| [schema.md](skills/music-production/references/schema.md) | 專案檔：樂譜、演奏與混音 |
| [arrangement.md](skills/music-production/references/arrangement.md) | 曲式、旋律、和聲配置與各聲部的職責 |
| [performance-and-mix.md](skills/music-production/references/performance-and-mix.md) | 演奏與匯流排混音 |
| [measuring.md](skills/music-production/references/measuring.md) | 如何解讀 `analyze` 與 `compare` |
| [soundbanks.md](skills/music-production/references/soundbanks.md) | 各音色庫，以及如何加入自己的音色庫；預設音色、測得的特性與如何製作音色庫見其連結的檔案 |
| [outputs.md](skills/music-production/references/outputs.md) | 各指令寫出的檔案，逐一說明每個鍵 |
| [曲風指南](skills/music-production/references) | 電子音樂與 techno、嘻哈節拍與 trap、爵士、藍調、巴薩諾瓦與放克、搖滾與金屬、流行與抒情曲、電影配樂與恐怖、動漫片頭、遊戲與場景配樂、管弦樂、巴洛克、管風琴、鋼琴與室內樂 |
| [setup.md](skills/music-production/references/setup.md) | 在 Windows、Linux 和 macOS 安裝渲染工具 |
| [sources-and-rights.md](skills/music-production/references/sources-and-rights.md) | 使用外部樂譜、MIDI 與取樣的注意事項 |

文件本身以英文撰寫。

## 參與貢獻

歡迎在 [Issues](https://github.com/owoevan-dev/music-skill/issues) 回報錯誤、提供試聽意見或推薦音色庫。使用上的問題和想法請到 [Discussions](https://github.com/owoevan-dev/music-skill/discussions)，也歡迎在那裡分享用這個 skill 做的音樂。歡迎對文件和翻譯送出 Pull Request，目前開放的範圍和流程寫在 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 授權

本專案自己的程式碼與文件採用 [MIT](LICENSE) 授權（下文列出的兩個外掛宿主程式除外）；第三方資料、對它們的測量結果和引用的片段保留各自的條款，列在 [THIRD_PARTY.md](THIRD_PARTY.md)。範例的錄音與樂曲以 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 釋出到公有領域。第三方工具和音色庫保留各自的授權，不包含在這個 repo 裡：工具從發布者下載，三十一個音色庫都從本專案的 release 下載，其中二十五個以發布者的取樣建置，六個是 FreePats 的原檔重新打包。`skills/music-production/scripts/surge_host.py` 和 `surgefx_host.py` 採用 GPL-3.0-or-later，與它們執行的 Surge XT、Surge XT Effects 相同（載入它們的 pedalboard 是 GPL-3.0）。範例的圖是程式直接從各自的專案檔畫出來的，圖中文字用 Noto Sans TC（SIL Open Font License）；logo 的文字是將 Noto Serif TC（SIL Open Font License）轉成外框。
