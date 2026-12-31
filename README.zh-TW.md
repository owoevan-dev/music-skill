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

裝上 music-skill，Claude Code、Codex 這類 AI agent 就能替你寫曲子。它以 [Agent Skill](https://agentskills.io) 的形式安裝，裡面是一套完整的音樂製作系統：agent 把每個音寫進樂譜，系統檢查樂譜、用取樣樂器和合成器演奏，再混音、做母帶。過程中沒有用到音訊生成模型。

你會拿到 MP3、WAV、FLAC、MIDI、每個聲部的分軌和整份專案檔。哪個音不喜歡，改掉那個音再渲染一次就好。想擴充的話，可以裝插件，也可以接上自己的 VST3 外掛和 SFZ 音色庫（[見下面](#自己擴充)）。

目前只做器樂，不會唱歌，也沒有歌詞。agent 能檢查樂譜、量測混音，但它聽不到聲音，好不好聽要你自己聽。

https://github.com/user-attachments/assets/a9705e16-6e01-4dbc-8bc5-117e2d6fb41f

## 試聽

六首曲子都是 Claude Opus 5.6（xhigh 或 max effort）做的。每首只給了一份需求，一次做完。需求寫得很細：風格、樂器、大致的段落、維護者以往的喜好，還要求修改幾輪。曲名和需求沒說到的部分由 agent 自己決定，每個音都是它寫的，審查和修改也是它自己做。作曲期間沒有人對音樂提過意見，也沒有人改過它的音符。錄音後來用 0.18.0 重新渲染，鋼琴聲部換成 Salamander。

<table>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3"><img src="docs/images/twenty-called-nineteen-answered.jpg" alt="《應到二十，實到十九》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3">《應到二十，實到十九》</a></b><br>戰鬥民謠，提琴、撥弦和手鼓的大合奏，4:22<br><sub><a href="examples/twenty-called-nineteen-answered">製作過程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="《墨未乾時》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">《墨未乾時》</a></b><br>古風無詞歌，二胡主奏，4:20<br><sub><a href="examples/while-the-ink-is-still-wet">製作過程</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/blob/main/README.zh-TW.md#試聽">副歌的鋼琴版</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3"><img src="docs/images/nettlewing.jpg" alt="《蕁麻之翼》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3">《蕁麻之翼》</a></b><br>演奏會鋼琴與弦樂，配 drum and bass，3:52<br><sub><a href="examples/nettlewing">製作過程</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3"><img src="docs/images/whale-on-a-pin.jpg" alt="《圖釘上的鯨》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3">《圖釘上的鯨》</a></b><br>鋼琴獨奏，寫給雙手的悲劇搖滾，4:10<br><sub><a href="examples/whale-on-a-pin">製作過程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3"><img src="docs/images/homeward-by-squid-light.jpg" alt="《漁火歸園》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3">《漁火歸園》</a></b><br>鋼琴獨奏，動漫歌曲改編手法的慢板敘事曲，4:56<br><sub><a href="examples/homeward-by-squid-light">製作過程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3"><img src="docs/images/the-dandelion-strikes-twelve.jpg" alt="《蒲公英敲響十二點》的鋼琴捲簾的一個瞬間"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3">《蒲公英敲響十二點》</a></b><br>鋼琴獨奏，帶變奏的音樂會圓舞曲，5:25<br><sub><a href="examples/the-dandelion-strikes-twelve">製作過程</a></sub></td>
</tr>
</table>

樂曲和錄音都是 CC0。更早的九首示範（Claude Opus 5.5）在 release [examples-6](https://github.com/owoevan-dev/music-skill/releases/tag/examples-6)。[原版與修改版對照](examples/before-after)把一首小曲改掉一個音，列出渲染結果裡跟著變的地方。

## 用哪個模型

每一個音都是 agent 寫的，所以模型相當重要，建議用 Claude Opus 或 Sonnet。拿同樣的需求給 Claude 的模型和 GPT-6.3 Astra（透過 Codex CLI）做，維護者比較喜歡 Claude 的作品。這是一個人的耳朵，不是正式評測；skill 本身用哪一個跑都一樣。想自己比較的話，release [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5) 有 0.7.0 時六個模型各做的一首，可以直接聽。

## 快速開始

1. 安裝這個 skill。在 Claude Code 裡：

   ```
   /plugin marketplace add owoevan-dev/music-skill
   /plugin install music-skill@music-skill
   ```

   Codex CLI：`codex plugin marketplace add owoevan-dev/music-skill`，再 `codex plugin add music-skill@music-skill`。其他 agent：`npx skills add owoevan-dev/music-skill`。
2. 請 agent 幫你裝渲染工具和音色庫。它會照[安裝](#install)一節的指令做：音色庫全裝的話要下載約 4 GB，在我們的測試電腦上，下載完約五分鐘就裝好。
3. 用平常的話點一首曲子：

   > 幫我的 RPG 寫一首一分鐘、可以循環的城鎮主題：直笛、豎琴和輕柔的弦樂。

### 要等多久

想花多少工夫，用平常的話說就好（[每種做法的內容](skills/music-production/SKILL.md#how-much-work)）：

| 你說 | 你會拿到 | 大約多久（實測） |
|---|---|---|
| 「快速」「幾分鐘內給我」「先聽個大概」 | 一首短曲（沒說長度就一分鐘左右），一次寫完，檢查過就渲染一次，有錯才重做 | 5～10 分鐘 |
| 沒有特別說 | 照步驟寫，再修一到兩輪 | 10～30 分鐘 |
| 「仔細做」「精修」，或直接說要修幾輪 | 修到沒有值得改的地方，或修滿你說的輪數 | 看修幾輪、曲子多大；有一首修了十輪，花了 83 分鐘（max effort） |

第一版一渲染好就能先聽。快速做的曲子不會再修一輪，會比較粗糙，之後也能請它接著做。前兩個時間是 Claude Opus 5.6 用 high effort 的實測；有一首快速做的曲子，同樣的需求改用 max，花了 2.3 倍的時間。這些時間都是在電腦忙著別的工作時量的，單獨跑可能會快很多。

想固定用其中一種，說一次就好，例如「以後沒特別說就用快速」。agent 會在它每次都會讀的檔案裡加一行（Claude Code 是 `~/.claude/CLAUDE.md`，Codex 是 `~/.codex/AGENTS.md`），所以每個 agent 要各說一次。某一首另外說了別的，就照那次說的做。

> **想改成鋼琴獨奏？** [piano-paraphrase](https://github.com/owoevan-dev/piano-paraphrase/blob/main/README.zh-TW.md) 能把整首歌改編成雙手彈的鋼琴譜，附指法。難度、華麗度、改編自由度和起伏都能分開調，從 1 到 5。目前還在實驗階段。

## 更多樂器

[instrument-library](https://github.com/owoevan-dev/instrument-library) 是可以裝進 music-skill 的免費樂器庫（CC0）：有發條、古木、深海、水晶等幻想世界的樂器，也有鋼弦吉他、烏克麗麗這些真樂器的擬態版，持續擴充中。大多數樂器參照真樂器的量測數據重新建模，素材是從 AI 生成的音裡挑出來的。

## 運作方式

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.zh-TW-dark.svg">
    <img src="docs/images/pipeline.zh-TW.svg" alt="寫譜、檢查、演奏、渲染、混音、量測" width="900">
  </picture>
</p>

1. **寫譜**：agent 先弄清楚你要什麼，再隨機抽十二個詞，和你的需求連成一個場景或故事，用它決定你沒說到的部分，所以同一個需求做兩次，出來的曲子會比較不像。詞也可以自己給，或乾脆不要。接著它會先寫計畫，再寫音符。鋼琴、管弦樂、搖滾、爵士、電子、lo-fi、遊戲和動漫配樂都有寫法指南；一首最長 30 分鐘、最多 64 個聲部，中途可以換拍號、改速度。
2. **檢查**：`review` 拿樂譜對照計畫，也對照每個取樣樂器涵蓋的音域，針對刺耳的音程、平行五八度和對不上計畫的地方提問。agent 會改掉，或寫下保留的理由；交件時還沒解決的問題，也會告訴你。
3. **演奏**：每個樂手進拍的早晚和力度都有一點起伏，和弦裡的音不會同時按下。主旋律可以圓滑奏，吉他可以推弦，鋼琴會依和聲踩踏板。
4. **渲染**：聲部用 32 套取樣音色庫（鋼琴、管弦樂、樂團、世界樂器……）、內建的合成器和鼓機，或 Surge Synth Team 開發的 Surge XT 和它的 3,008 個音色來演奏。
5. **混音與母帶**：可以用匯流排、殘響、側鏈閃避、跟著速度走的延遲、濾波掃頻，還有 Surge XT 的效果和其中 75 種 Airwindows 演算法，最後依你設定的目標響度做母帶。
6. **量測**：`analyze` 量每段的響度、頻譜和立體聲，`compare` 列出和上一版差在哪。之後每修一輪，都會照樣檢查、渲染、量測、比較一次。

改一個音，通常只有那個聲部要重新合成，其他聲部直接用快取。

遊戲用的曲子可以循環：循環點用 Godot 和 RPG Maker 讀得到的格式寫進 WAV 和 Ogg，也能拆成幾層，隨著遊戲的緊張程度一層層加厚。要重新混音的話，匯流排、殘響回送和延遲回送都有，疊起來就是完整的混音。做好的曲子也能轉成鋼琴捲簾影片。

如果同一個 agent 也在幫你剪片或做遊戲，它已經知道每個場景多長、轉場落在哪、關卡怎麼循環，可以照這些數字寫。剪輯改了，就只重寫受影響的那幾小節。

## 自己擴充

- **插件**：曲風包、合成器和 Surge XT 的音色、音色庫的下載配方、現成的編制、節奏型和處理工具都能做成插件，放在你自己的 GitHub 庫，別人一行指令就能裝。插件也可以執行程式，例如把渲染結果做成影片、幫忙寫音符、在檢查樂譜時多問幾個問題，或加入新的樂器和效果器。做法在 [plugins.md](skills/music-production/references/plugins.md)，也有[範本](skills/music-production/references/plugin-example/)。完整的例子可以看示範專案 [chuuni-titles](https://github.com/owoevan-dev/chuuni-titles)：它會替曲子多取一個中二曲名。
- **VST3**（目前只在 Windows 上實測過）：手上的 VST3 合成器和效果器可以接進來試。合成器的話，agent 會先量有沒有不發聲的音、是不是差了一個八度、彎音範圍對不對。見 [setup.md](skills/music-production/references/setup.md#vst3-instruments)。
- **音色庫和錄音**：網路上很多免費的 SFZ 鋼琴和管弦樂音色，透過 sfizz 就能直接演奏（[setup.md](skills/music-production/references/setup.md#sfz-instruments-sfizz)）。也可以加入 SF2 音色庫、把自己的錄音做成樂器，或把錄音和音效直接放進曲子裡。自己加的東西保留它原本的授權，發表作品前記得確認。

skill 會要求 agent 只在你開口時才安裝或啟用插件；版本是固定的，每個檔案都會核對雜湊；會執行程式的插件裝好後是關的，要用 `--code` 啟用才會跑。不過它一跑起來就是用你自己的權限，沒有沙盒隔離，所以只裝你信得過的作者做的插件。其他人做的插件，這個專案不審查、不代管，也不推薦；作者可以在 Discussions 的 [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) 分類自己分享。沒有用到插件的曲子，不管你裝了哪些插件，渲染結果都一樣。

> **題外話**：維護者原本只打算做到 0.6～0.8 就推出 1.0，結果每次一個版本還沒做完，就又冒出新想法，就這樣一路做到了 0.20。會支援自製插件，也是因為維護者手上還有一大堆點子：全塞進 music-skill 的話，大概要做到 0.30 以上，而且會變得太臃腫，所以先把擴充的空間留好，之後可以各自獨立做。有興趣的話，也歡迎做自己喜歡的插件；等 music-skill 更穩定之後，接受 Pull Request 的範圍也會逐步放寬（目前的範圍見 [CONTRIBUTING.md](CONTRIBUTING.md)）。

## 更多內容

<a id="install"></a>

<details>
<summary><b>安裝</b></summary>

**在哪裡跑。** 在你自己的電腦上，透過能執行指令的 agent 使用；Claude Code 和 Codex 都測過。安裝時要連一次網，之後會留著它的資料夾給下次用，大小從約 1 GB 到裝齊所有音色庫的約 15 GB。claude.ai 的對話和 Cowork 還沒測過；離線或每次對話都會重設的沙盒，沒辦法保留已安裝的環境。

**skill 本身。** 安裝指令在[快速開始](#快速開始)，也可以直接把 `skills/music-production` 複製到 agent 的 skills 資料夾。更新的方法：

- Claude Code：在 `/plugin` 的 Installed 分頁打開它，選 **Update now**，或在終端機執行 `claude plugin update music-skill@music-skill`。第三方 marketplace 預設不會自動更新，要的話可以在 Marketplaces 分頁打開。
- Codex CLI：先執行 `codex plugin marketplace upgrade music-skill`，再執行一次 `codex plugin add music-skill@music-skill`。
- 用 `npx skills` 裝的：`npx skills update`。

**渲染工具。** 每台電腦裝一次就好，可以交給 agent 代勞。指令裡的 `<folder>` 是你自己選的資料夾，放在 skill 資料夾外面，裝的東西都會留在那裡。之後的對話只會在 `~/.music-skill/` 或 `MUSIC_SKILL_CONFIG` 指定的位置找設定檔，怎麼設見 [setup.md](skills/music-production/references/setup.md#where-later-sessions-find-the-configuration)。

需要 Python 3.10 以上和 NumPy（Debian 和 Ubuntu 要先 `sudo apt install python3-venv`）：

```
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
```

鋼琴捲簾的影片和圖片另外需要 Pillow：`python -m pip install pillow`。

Windows x64 會下載鎖定版本的 FluidSynth 和 FFmpeg 免安裝版、Surge XT 和它的效果器與宿主程式（約 55 MB），以及 3,008 個音色（約 217 MB）。加上 `--no-surge-catalog` 只裝其中五十個音色，加上 `--no-surge` 就完全不裝 Surge：

```
python skills/music-production/scripts/bootstrap.py --runtime <folder>/.runtime --config <folder>/local-config.json
```

Linux（Ubuntu 24.04、Debian 13 或更新）和 macOS 用系統套件；Surge XT 和它的音色會像 Windows 一樣自動下載（Linux 限 x86-64）：

```
sudo apt install fluidsynth ffmpeg libarchive-tools        # macOS：brew install fluid-synth ffmpeg
python skills/music-production/scripts/bootstrap.py --system --runtime <folder>/.runtime --config <folder>/local-config.json
```

macOS 上 Homebrew 的 `ffmpeg` 沒辦法輸出遊戲循環的 Ogg 版本。需要的話請執行 `brew install ffmpeg-full`，並在 bootstrap 指令加上 `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"`。

接著下載音色庫。三十二個全裝約下載 4 GB、安裝後約 10 GB；除非加上 `--delete-sources`，下載的檔案會留在 runtime 資料夾，所以請預留約 14 GB。只想裝一部分，可以用 `--only orchestra`、`band`、`world` 或 `examples`（範例曲用到的），也能直接寫音色庫名稱（`--only vcsl,rusty`）；專案用到還沒裝的音色庫時，會停下來告訴你安裝指令。`--tier lite` 裝的是省空間的有損精簡版，全部約下載 1.7 GB、安裝後約 1.2 GB（Linux 和 macOS 上，有六套可能還是完整版）。其他選項見 [setup.md](skills/music-production/references/setup.md)。

```
python skills/music-production/scripts/fetch_soundbanks.py --config <folder>/local-config.json --runtime <folder>/.runtime --output <folder>/local-config.studio.json
```

安裝程式下載的工具和音色庫都來自發布者或本專案自己的 release，下載後會核對鎖定的雜湊值。

**它執行什麼、下載什麼、傳送什麼**：skill 執行的是它的 Python 腳本、FluidSynth、FFmpeg，以及有安裝時的 Surge XT，全部在你的電腦上跑，渲染不用連網；你另外加入的話，還有你在設定檔中指定的 VST3 外掛和 `sfizz_render`，以及你允許執行程式的插件（`plugin enable --code`）的程式：它的指令，還有 0.18 起的函式、檢查問題、樂器和效果器；這些都以你的權限執行。

skill 自己的下載程式只從 github.com 和 GitHub 的下載主機（api.github.com、raw.githubusercontent.com、objects.githubusercontent.com、release-assets.githubusercontent.com，以及插件壓縮檔所在的 codeload.github.com：skill 會要求 agent 只在你開口時才用 `plugin add` 下載插件、用 `install` 下載可信任清單上的項目）下載工具和音色庫，從 PyPI 的檔案主機（files.pythonhosted.org）下載 Surge XT 用的 pedalboard wheel；只有從原始錄音建置音色庫時，才會連到愛荷華大學的 theremin.music.uiowa.edu。它會拒絕轉址到其他主機。唯一的例外是插件的音色庫：`plugin fetch` 只在你開口時，從配方指定的主機（作者自己的網站）下載，並接受它透過 HTTPS 轉往的主機，每一個都會列出。安裝程式會以鎖定的大小和 SHA-256 核對 pedalboard 的 wheel，再讓 pip 離線安裝這個檔案；NumPy 透過 pip 下載，除非你替 pip 設定了其他套件索引，否則來自 PyPI。

它不傳送任何東西：沒有遙測、沒有帳號、不上傳（[PRIVACY.md](PRIVACY.md)）。

</details>

<details>
<summary><b>使用方式</b></summary>

直接用平常的話跟 agent 說就好：

> 幫我的益智遊戲標題畫面寫一首 90 秒的器樂曲，溫暖、帶點憂傷，用鋼琴和弦樂。

> 做一首 TV 尺寸的動漫片頭風格曲子，吉他樂團配鋼琴主旋律。

> 幫我的視覺小說寫一段悲傷場景的循環配樂：柔和的鋼琴和大提琴，安靜到可以邊聽邊讀。

> 幫我的賽車遊戲寫一段夜間駕駛的 synthwave 配樂：100 BPM，閘門殘響小鼓，滑音主旋律。

> 主旋律用我裝的 VST3 合成器來彈。

> 幫我裝這個曲風包，然後用它的曲風寫一首：`https://github.com/<作者>/<庫>@<完整的 commit>`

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
<summary><b>常見問題</b></summary>

**做出來的音樂可以用在影片、遊戲或商業作品嗎？** 如果用的是標準安裝提供的工具和音色庫，就可以，也不必註明用了 music-skill 或它安裝的音色庫。你自己加入的錄音、樂器或插件，請看它們各自的條款，並附上它們要求的署名。專案裡如果有別人的檔案或預設音色，分享之前請先確認可以分享。FFmpeg、Surge XT 和 Surge XT Effects 的 GPL 授權規範的是程式本身，不是經過它們處理的音樂。至於你對 agent 幫你寫的音樂有沒有著作權，要看你所在地的法律，以及你參與了多少。

**哪些 agent 可以用？** 能載入 Agent Skills、能執行 Python、也會自己寫音符的都可以：Claude Code 和 Codex CLI（用 plugin 安裝），以及其他 agent（用 `npx skills` 安裝）。

**需要網路或 GPU 嗎？** 不需要 GPU。只有安裝時，以及你之後要求下載東西（插件、音色庫）時需要網路；渲染在 CPU 上離線進行。skill 不會把你的專案檔傳給任何人；你的 agent 會把它讀到的內容送給它自己的模型。另外，你允許執行程式碼的插件和你加入的 VST3 外掛是獨立的程式，可能會自己連網。

**怎麼測試的？** `selfcheck.py` 共有 367 項檢查（沒有渲染設定時為 282 項），從 MIDI 來回轉換、壓縮檔安全，到實際渲染都有。舉例來說：測試曲只改一個音，就只有一個聲部重新合成，`compare` 也只在受影響的檔案裡找到差異，而且都從那個音開始。拿 BS.1770 的標準測試音來量，響度是 −3.01 LUFS。CI 會在 Ubuntu、macOS 和 Windows 上跑這些檢查，包括實際渲染。這些測的是軟體。音樂做得如何，上面那六首曲子就是這個 repo 最好的證據。

</details>

<details>
<summary><b>限制</b></summary>

- agent 聽不到聲音，skill 也要求它不能說自己聽過。
- VST3 目前只在 Windows 上實測過。agent 不開 VST3 外掛的視窗時，只能一個一個設參數，又聽不到結果，所以要做出特定的音色，最好用外掛的預設檔，或由你開視窗調好。外掛裡跟速度同步的效果，讀不到曲子的速度。
- sfizz 只有 Windows 版能從可信任清單安裝；Linux 和 macOS 要自己裝 `sfizz_render`，再用 `studio.py add-tool sfizz` 指定。
- 音色的上限取決於免費音色庫：YR 貝斯只有一層力度，弦樂起音偏慢，馬林巴、木琴和短笛的取樣稀疏，取樣吉他的推弦是整段取樣變調。
- 還沒有鋼弦木吉他、合唱，以及二胡和越南箏以外的東亞樂器音色庫；這些聲部只能用 MS Basic 取樣稀疏的 General MIDI 音色，或你自己加的音色。
- Surge XT 的振盪器每次都從隨機相位開始，同一個 Surge 聲部每次合成都會有一點點差異；部分 Surge XT 效果（例如 Tape）、有些 VST3 外掛和 music-skill 插件，每次的輸出也不同。渲染快取會保留其中一次的結果，直到它的輸入有改動為止。其他部分在同一台電腦上每次渲染都完全一樣。
- 長曲裡如果有很多合成器或效果處理的聲部，會吃不少記憶體；可用記憶體不夠時，渲染會自動減少同時處理的聲部數，也可以用 `--jobs` 指定。
- Linux 和 macOS 用系統的 FluidSynth 和 FFmpeg，渲染結果可能和 Windows 的鎖定版本有些微差異。

</details>

## 文件

- [SKILL.md](skills/music-production/SKILL.md)：agent 照著走的工作流程和主要指令
- [指南](skills/music-production/references)：作曲、演奏、混音，以及每種曲風各一份
- [schema.md](skills/music-production/references/schema.md)：專案檔的格式
- [plugins.md](skills/music-production/references/plugins.md)：安裝、使用和製作插件
- [setup.md](skills/music-production/references/setup.md)：在 Windows、Linux 和 macOS 安裝，以及 VST3、SFZ 和可信任清單
- [sources-and-rights.md](skills/music-production/references/sources-and-rights.md)：使用外部樂譜、MIDI 和取樣
- [CHANGELOG.md](CHANGELOG.md)：每一版改了什麼

這些文件是英文寫的。

## 參與貢獻

歡迎在 [Issues](https://github.com/owoevan-dev/music-skill/issues) 回報錯誤、給試聽意見或推薦音色庫。使用上的問題和想法請到 [Discussions](https://github.com/owoevan-dev/music-skill/discussions)，也歡迎在那裡分享你用它做的音樂和插件。文件和翻譯的 Pull Request 也很歡迎，目前開放的範圍和流程寫在 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 致謝

music-skill 的聲音來自許多人公開分享的成果。謝謝 Claes Johanson、Surge Synth Team 和 Surge XT 的每一位音色作者；錄製 Salamander 鋼琴的 Alexander Holm，以及製作 FLAC 版的 kinwie；提供錄音的 Versilian Studios、Ivy Audio、Karoryfer Samples、FreePats、Andrea Biasior、Jeff Learman、愛荷華大學電子音樂工作室和 sfzinstruments 專案，以及參與製作 Karoryfer x bigcat 大提琴音色庫的 bigcat instruments；製作 MS Basic 前身音色庫的 Frank Wen、Michael Cowgill 和 S. Christian Collins；寫出 Airwindows 的 Chris Johnson；還有 FluidSynth、FFmpeg、NumPy、pedalboard 和 MuseScore 的開發者。完整名單、出處和授權在 [THIRD_PARTY.md](THIRD_PARTY.md)。列名不代表這些作者參與或認可本專案。

## 授權

本專案自己的程式碼與文件採用 [MIT](LICENSE) 授權（下面列出的三個宿主程式除外）；第三方資料、對它們的量測結果和引用的片段保留各自的條款，列在 [THIRD_PARTY.md](THIRD_PARTY.md)。範例的錄音與樂曲以 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 釋出到公有領域。第三方工具和音色庫保留各自的授權，不包含在這個 repo 裡：工具和預設音色庫 MS Basic 從發布者下載，另外三十二個選用的音色庫預設從本專案的 release 下載，其中二十六個以發布者的取樣建置，六個是 FreePats 的原檔重新打包。`skills/music-production/scripts/surge_host.py` 和 `surgefx_host.py` 採用 GPL-3.0-or-later，與它們執行的 Surge XT、Surge XT Effects 相同；執行你設定的 VST3 外掛的一般宿主程式 `vst3_host.py` 也是（載入它們的 pedalboard 是 GPL-3.0）。VST 是 Steinberg Media Technologies GmbH 的註冊商標。範例的圖是程式直接從各自的專案檔畫出來的，圖中文字用 Noto Sans TC（SIL Open Font License）；logo 的文字是將 Noto Serif TC（SIL Open Font License）轉成外框。
