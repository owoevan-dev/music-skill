<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/logo-dark-1200.png">
    <img src="assets/brand/logo-1200.png" alt="music-skill" width="440">
  </picture>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <strong>简体中文</strong> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/owoevan-dev/music-skill/actions/workflows/tests.yml"><img src="https://github.com/owoevan-dev/music-skill/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-111111" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-111111" alt="Python 3.10 or newer">
</p>

<p align="center"><strong>不是生成，是作曲。</strong></p>

装上 music-skill，Claude Code、Codex 这类 AI agent 就能替你写曲子。它以 [Agent Skill](https://agentskills.io) 的形式安装，里面是一套完整的音乐制作系统：agent 把每个音写进乐谱，系统检查乐谱、用采样乐器和合成器演奏，再混音、做母带。过程中没有用到音频生成模型。

你会得到 MP3、WAV、FLAC、MIDI、每个声部的分轨和整份项目文件。哪个音不喜欢，改掉那个音再渲染一次就好。想扩展的话，可以装插件，也可以接上自己的 VST3 乐器和 SFZ 音色库（[见下面](#自己扩展)）。

目前只做器乐，不会唱歌，也没有歌词。agent 能检查乐谱、测量混音，但它听不到声音，好不好听要你自己听。

https://github.com/user-attachments/assets/a9705e16-6e01-4dbc-8bc5-117e2d6fb41f

## 试听

六首曲子都是 Claude Opus 5.6（xhigh 或 max effort）做的。每首只给了一份需求，一次做完。需求写得很细：风格、乐器、大致的段落、维护者以往的喜好，还要求修改几轮。曲名和需求没说到的部分由 agent 自己决定，每个音都是它写的，检查和修改也是它自己做。作曲期间没有人对音乐提过意见，也没有人改过它的音符。录音后来用 0.18.0 重新渲染，钢琴声部换成了 Salamander。

<table>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3"><img src="docs/images/twenty-called-nineteen-answered.jpg" alt="《应到二十，实到十九》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3">《应到二十，实到十九》</a></b><br>战斗民谣，提琴、拨弦和手鼓的大合奏，4:22<br><sub><a href="examples/twenty-called-nineteen-answered">制作过程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="《墨未干时》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">《墨未干时》</a></b><br>古风无词歌，二胡主奏，4:20<br><sub><a href="examples/while-the-ink-is-still-wet">制作过程</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/blob/main/README.zh-CN.md#试听">副歌的钢琴版</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3"><img src="docs/images/nettlewing.jpg" alt="《荨麻之翼》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3">《荨麻之翼》</a></b><br>音乐会钢琴与弦乐，配 drum and bass，3:52<br><sub><a href="examples/nettlewing">制作过程</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3"><img src="docs/images/whale-on-a-pin.jpg" alt="《图钉上的鲸》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3">《图钉上的鲸》</a></b><br>钢琴独奏，写给双手的悲剧摇滚，4:10<br><sub><a href="examples/whale-on-a-pin">制作过程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3"><img src="docs/images/homeward-by-squid-light.jpg" alt="《渔火归园》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3">《渔火归园》</a></b><br>钢琴独奏，动漫歌曲改编手法的慢板叙事曲，4:56<br><sub><a href="examples/homeward-by-squid-light">制作过程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3"><img src="docs/images/the-dandelion-strikes-twelve.jpg" alt="《蒲公英敲响十二点》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3">《蒲公英敲响十二点》</a></b><br>钢琴独奏，带变奏的音乐会圆舞曲，5:25<br><sub><a href="examples/the-dandelion-strikes-twelve">制作过程</a></sub></td>
</tr>
</table>

乐曲和录音都是 CC0。更早的九首示例（Claude Opus 5.5）在 release [examples-6](https://github.com/owoevan-dev/music-skill/releases/tag/examples-6)。[原版与修改版对照](examples/before-after)里，一首小曲只改了一个音，渲染结果里跟着变的地方都列了出来。

## 用哪个模型

每一个音都是 agent 写的，所以模型相当重要，建议用 Claude Opus 或 Sonnet。拿同样的需求给 Claude 的模型和 GPT-6.3 Astra（通过 Codex CLI）做，维护者更喜欢 Claude 的作品。这是一个人的耳朵，不是正式评测；skill 本身用哪一个运行都一样。想自己比较的话，release [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5) 有 0.7.0 时六个模型各做的一首，可以直接听。

## 快速开始

1. 安装这个 skill。在 Claude Code 里：

   ```
   /plugin marketplace add owoevan-dev/music-skill
   /plugin install music-skill@music-skill
   ```

   Codex CLI：`codex plugin marketplace add owoevan-dev/music-skill`，再 `codex plugin add music-skill@music-skill`。其他 agent：`npx skills add owoevan-dev/music-skill`。
2. 让 agent 帮你装渲染工具和音色库。它会按[安装](#install)一节的命令做：音色库全装的话要下载约 4 GB，在我们的测试电脑上，下载完约五分钟就装好。
3. 用平常的话说你想要什么曲子：

   > 给我的 RPG 写一首一分钟、可以循环的城镇主题：竖笛、竖琴和轻柔的弦乐。

### 要等多久

想让它花多少工夫，用平常的话说就好（[每种做法具体做什么](skills/music-production/SKILL.md#how-much-work)）：

| 你说 | 你会得到 | 大约多久（实测） |
|---|---|---|
| “快速”“几分钟内给我”“先听个大概” | 一首短曲（没说长度就一分钟左右），一次写完，检查过就渲染一次，有错才重做 | 5～10 分钟 |
| 没有特别说 | 按步骤写，再修一到两轮 | 10～30 分钟 |
| “仔细做”“精修”，或直接说要修几轮 | 修到没有值得改的地方，或修满你说的轮数 | 看修几轮、曲子多大；有一首修了十轮，花了 83 分钟（max effort） |

第一版一渲染好就能先听。快速做的曲子不会再修一轮，会比较粗糙，之后也能让它接着做。前两个时间是 Claude Opus 5.6 用 high effort 的实测；有一首快速做的曲子，同样的需求改用 max，花了 2.3 倍的时间。这些时间都是在电脑忙着别的工作时测的，单独跑可能会快很多。

想固定用其中一种，说一次就好，例如“以后没特别说就用快速”。agent 会在它每次都会读的文件里加一行（Claude Code 是 `~/.claude/CLAUDE.md`，Codex 是 `~/.codex/AGENTS.md`），所以每个 agent 要各说一次。某一首另有要求的话，就以那次说的为准。

> **想改成钢琴独奏？** [piano-paraphrase](https://github.com/owoevan-dev/piano-paraphrase/blob/main/README.zh-CN.md) 能把整首歌改编成双手弹的钢琴谱，附指法。难度、华丽度、改编自由度和起伏都能分开调，从 1 到 5。目前还在实验阶段。

## 更多乐器

[instrument-library](https://github.com/owoevan-dev/instrument-library) 是可以装进 music-skill 的免费乐器库（CC0）：有发条、古木、深海、水晶等幻想世界的乐器，也有钢弦吉他、尤克里里这些真乐器的拟态版，持续扩充中。大多数乐器参照真乐器的测量数据重新建模，素材是从 AI 生成的音里挑出来的。

## 工作原理

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.zh-CN-dark.svg">
    <img src="docs/images/pipeline.zh-CN.svg" alt="写谱、检查、演奏、渲染、混音、测量" width="900">
  </picture>
</p>

1. **写谱**：agent 先弄清楚你要什么，再随机抽十二个词，和你的需求连成一个场景或故事，用它决定你没说到的部分，所以同一个需求做两次，出来的曲子会没那么像。词也可以自己给，或者干脆不要。接着它会先写计划，再写音符。钢琴、管弦乐、摇滚、爵士、电子、lo-fi、游戏和动漫配乐都有作曲指南；一首最长 30 分钟、最多 64 个声部，中途可以换拍号、改速度。
2. **检查**：`review` 拿乐谱对照计划，也对照每个采样乐器覆盖的音域，针对刺耳的音程、平行五八度和对不上计划的地方提问。agent 会改掉，或写下保留的理由；交付时还没解决的问题，也会告诉你。
3. **演奏**：每个乐手进拍的早晚和力度都有一点起伏，和弦里的音不会同时按下。主旋律可以连奏，吉他可以推弦，钢琴会依和声踩踏板。
4. **渲染**：声部用 32 套采样音色库（钢琴、管弦乐、乐队、世界乐器……）、内置的合成器和鼓机，或 Surge Synth Team 开发的 Surge XT 和它的 3,008 个音色来演奏。
5. **混音与母带**：可以用总线、混响、侧链闪避、节拍同步延迟、滤波器扫频，还有 Surge XT 的效果和其中 75 种 Airwindows 算法，最后按你设定的目标响度做母带。
6. **测量**：`analyze` 测每段的响度、频谱和立体声，`compare` 列出和上一版差在哪里。之后每修一轮，都会照样检查、渲染、测量、比较一次。

改一个音，通常只有那个声部要重新合成，其他声部直接用缓存。

游戏用的曲子可以循环：循环点用 Godot 和 RPG Maker 读得到的格式写进 WAV 和 Ogg，也能拆成几层，随着游戏的紧张程度一层层加厚。要重新混音的话，总线、混响返回轨和延迟返回轨都有，叠起来就是完整的混音。做好的曲子也能转成钢琴卷帘视频。

如果同一个 agent 也在帮你剪视频或做游戏，它已经知道每个场景多长、转场落在哪里、关卡怎么循环，可以照这些数字写。剪辑改了，就只重写受影响的那几小节。

## 自己扩展

- **插件**：曲风包、合成器和 Surge XT 的音色、音色库的下载配置、现成的乐器编制、节奏型和处理工具都能做成插件，放在你自己的 GitHub 仓库，别人一条命令就能装。插件也可以执行程序，例如把渲染结果做成视频、帮忙写音符、在检查乐谱时多问几个问题，或加入新的乐器和效果器。做法在 [plugins.md](skills/music-production/references/plugins.md)，也有[模板](skills/music-production/references/plugin-example/)。完整的例子可以看示范项目 [chuuni-titles](https://github.com/owoevan-dev/chuuni-titles)：它会给曲子多起一个中二曲名。
- **VST3**（目前只在 Windows 上实测过）：手上的 VST3 合成器和效果器可以接进来试。合成器的话，agent 会先测有没有不发声的音、是不是差了一个八度、弯音范围对不对。见 [setup.md](skills/music-production/references/setup.md#vst3-instruments)。
- **音色库和录音**：网上很多免费的 SFZ 钢琴和管弦乐音色，通过 sfizz 就能直接演奏（[setup.md](skills/music-production/references/setup.md#sfz-instruments-sfizz)）。也可以加入 SF2 音色库、把自己的录音做成乐器，或把录音和音效直接放进曲子里。自己加的东西保留它原本的许可，发布作品前记得确认。

skill 会要求 agent 只在你要求时才安装或启用插件；版本是固定的，每个文件都会核对哈希；会执行程序的插件装好后默认关闭，要用 `--code` 启用才会运行。不过它一运行起来用的就是你自己的权限，没有沙盒隔离，所以只装你信得过的作者做的插件。其他人做的插件，这个项目不审查、不托管，也不推荐；作者可以在 Discussions 的 [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) 分类自己分享。没有用到插件的曲子，不管你装了哪些插件，渲染结果都一样。

> **题外话**：维护者原本只打算做到 0.6～0.8 就推出 1.0，结果每次一个版本还没做完，就又冒出新想法，就这样一路做到了 0.20。会支持自制插件，也是因为维护者手上还有一大堆点子：全塞进 music-skill 的话，大概要做到 0.30 以上，而且会变得太臃肿，所以先把扩展的空间留好，之后可以各自独立做。有兴趣的话，也欢迎做自己喜欢的插件；等 music-skill 更稳定之后，接受 Pull Request 的范围也会逐步放宽（目前的范围见 [CONTRIBUTING.md](CONTRIBUTING.md)）。

## 更多内容

<a id="install"></a>

<details>
<summary><b>安装</b></summary>

**运行环境。** 在你自己的电脑上，通过能执行命令的 agent 使用；Claude Code 和 Codex 都测试过。安装时要联网一次，之后会留着它的文件夹给下次用，大小从约 1 GB 到装齐所有音色库的约 15 GB。claude.ai 的对话和 Cowork 还没测试过；离线或每次对话都会重置的沙盒，没办法保留已安装的环境。

**skill 本身。** 安装命令在[快速开始](#快速开始)，也可以直接把 `skills/music-production` 复制到 agent 的 skills 文件夹。更新的方法：

- Claude Code：在 `/plugin` 的 Installed 标签页打开它，选 **Update now**，或在终端运行 `claude plugin update music-skill@music-skill`。第三方 marketplace 默认不会自动更新，需要的话可以在 Marketplaces 标签页打开。
- Codex CLI：先运行 `codex plugin marketplace upgrade music-skill`，再运行一次 `codex plugin add music-skill@music-skill`。
- 用 `npx skills` 装的：`npx skills update`。

**渲染工具。** 每台电脑装一次就好，可以交给 agent 代劳。命令里的 `<folder>` 是你自己选的文件夹，放在 skill 文件夹外面，装的东西都会留在那里。之后的会话只会在 `~/.music-skill/` 或 `MUSIC_SKILL_CONFIG` 指定的位置找配置文件，怎么设见 [setup.md](skills/music-production/references/setup.md#where-later-sessions-find-the-configuration)。

需要 Python 3.10 及以上版本和 NumPy（Debian 和 Ubuntu 要先 `sudo apt install python3-venv`）：

```
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
```

钢琴卷帘的视频和图片另外需要 Pillow：`python -m pip install pillow`。

Windows x64 会下载锁定版本的 FluidSynth 和 FFmpeg 便携版、Surge XT 和它的效果器与宿主程序（约 55 MB），以及 3,008 个音色（约 217 MB）。加上 `--no-surge-catalog` 只装其中五十个音色，加上 `--no-surge` 就完全不装 Surge：

```
python skills/music-production/scripts/bootstrap.py --runtime <folder>/.runtime --config <folder>/local-config.json
```

Linux（Ubuntu 24.04、Debian 13 或更新版本）和 macOS 用系统软件包；Surge XT 和它的音色会像 Windows 一样自动下载（Linux 限 x86-64）：

```
sudo apt install fluidsynth ffmpeg libarchive-tools        # macOS：brew install fluid-synth ffmpeg
python skills/music-production/scripts/bootstrap.py --system --runtime <folder>/.runtime --config <folder>/local-config.json
```

macOS 上 Homebrew 的 `ffmpeg` 没办法输出游戏循环的 Ogg 版本。需要的话请运行 `brew install ffmpeg-full`，并在 bootstrap 命令加上 `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"`。

接着下载音色库。32 套全装要下载约 4 GB，装好后约占 10 GB；除非加上 `--delete-sources`，下载的文件会留在 runtime 文件夹，所以请预留约 14 GB。只想装一部分，可以用 `--only orchestra`、`band`、`world` 或 `examples`（示例曲用到的），也能直接写音色库名称（`--only vcsl,rusty`）；项目用到还没装的音色库时，会停下来告诉你安装命令。`--tier lite` 装的是省空间的有损精简版，全装要下载约 1.7 GB，装好后约占 1.2 GB（Linux 和 macOS 上，有六套可能仍是完整版）。其他选项见 [setup.md](skills/music-production/references/setup.md)。

```
python skills/music-production/scripts/fetch_soundbanks.py --config <folder>/local-config.json --runtime <folder>/.runtime --output <folder>/local-config.studio.json
```

安装程序下载的工具和音色库都来自发布者或本项目自己的 release，下载后会核对锁定的哈希值。

**它运行什么、下载什么、发送什么**：skill 运行的是它的 Python 脚本、FluidSynth、FFmpeg，以及已安装时的 Surge XT，全部在你的电脑上运行，渲染不需要联网；你另外加入的话，还有你在配置文件中指定的 VST3 插件和 `sfizz_render`，以及你允许执行程序的 music-skill 插件（`plugin enable --code`）的程序：它的命令，还有 0.18 起的函数、检查问题、乐器和效果器；这些都以你的权限运行。

skill 自己的下载程序只从 github.com 和 GitHub 的下载主机（api.github.com、raw.githubusercontent.com、objects.githubusercontent.com、release-assets.githubusercontent.com，以及插件压缩包所在的 codeload.github.com：skill 会要求 agent 只在你开口时才用 `plugin add` 下载插件、用 `install` 下载可信任清单上的项目）下载工具和音色库，从 PyPI 的文件主机（files.pythonhosted.org）下载 Surge XT 用的 pedalboard wheel；只有从原始录音构建音色库时，才会连到爱荷华大学的 theremin.music.uiowa.edu。它会拒绝重定向到其他主机。唯一的例外是插件的音色库：`plugin fetch` 只在你开口时，从配方指定的主机（作者自己的网站）下载，并接受它通过 HTTPS 转往的主机，每一个都会列出。安装程序会用锁定的大小和 SHA-256 校验 pedalboard 的 wheel，再让 pip 离线安装这个文件；NumPy 通过 pip 下载，除非你给 pip 设置了其他包索引，否则来自 PyPI。

它不发送任何东西：没有遥测、没有账号、不上传（[PRIVACY.md](PRIVACY.md)）。

</details>

<details>
<summary><b>使用方法</b></summary>

直接用平常的话跟 agent 说就好：

> 给我的益智游戏标题画面写一首 90 秒的器乐曲，温暖、带点忧伤，用钢琴和弦乐。

> 做一首动漫片头曲风格的曲子，长度按 TV 版来，吉他乐队配钢琴主旋律。

> 给我的视觉小说写一段悲伤场景的循环配乐：柔和的钢琴和大提琴，安静到可以边听边读。

> 给我的赛车游戏写一段夜间驾驶的 synthwave 配乐：100 BPM，军鼓加门限混响，主旋律带滑音。

> 主旋律用我装的 VST3 合成器来弹。

> 帮我装这个曲风包，然后用它的曲风写一首：`https://github.com/<作者>/<仓库>@<完整的 commit>`

> 这首不要随机抽词，用这几个词：灯塔、渡轮、霜。

> 第 33 小节的副歌旋律太满了，简化一下再重新渲染。

> 跟上一版比，改了哪里？让我听听区别。

> 也把 MIDI 和分轨发给我。

</details>

<details>
<summary><b>音色库</b></summary>

| 乐器 | 音色库 | 许可 |
|---|---|---|
| 钢琴与键盘 | Alexander Holm 的 [Salamander Grand Piano V3](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/)，以十六种力度录下的 Yamaha C5，取自 sfzinstruments 项目的 [FLAC 版](https://github.com/sfzinstruments/SalamanderGrandPiano)，由本项目修剪、调齐音量，录到脚步声与碰撞声的地方也做了修补；VCSL（Versilian Studios）的 Steinway B、Kawai 三角钢琴、立式钢琴、羽管键琴、Yamaha TX81Z FM 音色和管风琴；Versilian Studios 和 Karoryfer Samples 的 Osiris Piano，分别录了踩与不踩延音踏板的版本 | CC0；Salamander：作者于 2022 年声明为公有领域，之前是 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| 管弦乐 | VSCO 2 Community Edition（Versilian Studios）的弦乐（含分部、震音和拨奏）、铜管、长号、大号、低音提琴、木管、短笛和钟琴；VCSL 的竖琴、木槌类打击乐、管钟、定音鼓和管弦打击乐；爱荷华大学电子音乐工作室的圆号、低音长号、单簧管、长笛、独奏弦乐和打击乐 | CC0；爱荷华：可自由用于任何用途，没有限制 |
| 乐队 | FreePats FSBS 电吉他（两种失真、一种干净音色，以及拾音器直录）；Bass YR 拨片与指弹贝斯，采样由 Andrea Biasior 录制；Karoryfer Samples 的 Big Rusty Drums、五弦贝斯、拨奏低音提琴、弧顶爵士吉他、上低音萨克斯和大号；Karoryfer Lecolds 与 bigcat instruments 的独奏大提琴；爱荷华大学电子音乐工作室的尼龙弦古典吉他 | CC0；爱荷华：可自由用于任何用途，没有限制 |
| 独奏与世界乐器 | VCSL 的次中音萨克斯、saxello、竖笛、陶笛、口琴、民谣竖琴、越南筝（đàn tranh）、psaltery（拨弦齐特琴）、卡林巴、巴拉风和世界打击乐；二胡；次中音钢鼓；人声“啊” | CC0；钢鼓：Unlicense |
| 合成器 | 内置的合成器与鼓机；Surge XT 和它的 3,008 个出厂与第三方音色（其中五十个经测量挑选）、Surge XT Effects，可选，默认安装 | 内置：MIT；Surge XT 与 Surge XT Effects：GPL-3.0-or-later，由独立的 GPL 程序运行 |
| 其他乐器 | MuseScore MS Basic | MIT |

安装程序提供的录音音色库，有的是 CC0，有的可以不受限制地用于任何用途（爱荷华大学的录音），有的由作者声明为公有领域（Salamander 钢琴和钢鼓）；按我们的理解，用它们制作的音乐都不需要署名。Surge XT 和 Surge XT Effects 采用 GPL-3.0-or-later，只在本项目独立的 GPL 程序里运行：`engine: surge` 的声部与 `mix.surge_fx` 效果链用 `surge_host.py` 和 `surgefx_host.py`；你把它们配置成 VST3 插件时，则和你配置的每个 VST3 插件一样在通用宿主 `vst3_host.py` 里运行；GPL 约束的是程序本身，不是它们演奏出来的音乐。MS Basic 是其他声部备用的 General MIDI 音色库，采用 MIT：复制或改编这个音色库时要保留它的声明，用它演奏的音乐同样不需要署名。来源和我们对各项许可的理解列在 [THIRD_PARTY.md](THIRD_PARTY.md)。

</details>

<details>
<summary><b>常见问题</b></summary>

**做出来的音乐可以用在视频、游戏或商业作品里吗？** 如果用的是标准安装提供的工具和音色库，就可以，也不需要为 music-skill 或它安装的音色库署名。你自己加入的录音、乐器或插件，请看它们各自的条款，并附上它们要求的署名。项目里如果有别人的文件或预设，分享之前请先确认可以分享。MS Basic 的 MIT 许可对用它演奏的音乐没有任何要求。FFmpeg、Surge XT 和 Surge XT Effects 的 GPL 许可约束的是程序本身，不是经过它们处理的音乐。至于你对 agent 帮你写的音乐是否享有著作权，取决于你所在地的法律，以及你参与创作的程度。

**哪些 agent 可以用？** 任何能加载 Agent Skills、能运行 Python、也会自己写音符的 agent：Claude Code 和 Codex CLI（作为插件安装），以及其他 agent（用 `npx skills` 安装）。

**需要网络或 GPU 吗？** 不需要 GPU。只有安装时，以及你之后要求下载东西（插件、音色库）时需要网络；渲染在 CPU 上离线进行。skill 不会把你的项目文件发给任何人；你的 agent 会把它读到的内容发给它自己的模型。另外，你允许运行代码的插件和你加入的 VST3 插件是独立的程序，可能会自己联网。

**怎么测试的？** `selfcheck.py` 共有 367 项检查（没有渲染配置时为 282 项），从 MIDI 往返转换、压缩包安全，到实际渲染都有。举例来说：测试曲只改一个音，就只有一个声部重新合成，`compare` 也只在受影响的文件里找到差异，而且都从那个音开始。用 BS.1770 的标准测试音校验，响度读数是 −3.01 LUFS。CI 会在 Ubuntu、macOS 和 Windows 上跑这些检查，包括实际渲染。这些测的是软件。音乐做得如何，上面那六首曲子就是这个仓库最好的证据。

</details>

<details>
<summary><b>局限</b></summary>

- agent 听不到声音，skill 也要求它不能说自己听过。
- VST3 目前只在 Windows 上实测过。agent 不打开 VST3 插件的窗口时，只能一个一个设参数，又听不到结果，所以要做出特定的音色，最好用插件的预设，或由你打开窗口调好。插件里跟速度同步的效果，读不到曲子的速度。
- sfizz 只有 Windows 版能从可信任清单安装；Linux 和 macOS 要自己装 `sfizz_render`，再用 `studio.py add-tool sfizz` 指定。
- 音色的上限取决于免费音色库：YR 贝斯只有一层力度，弦乐起音偏慢，马林巴、木琴和短笛的采样稀疏，采样吉他的推弦是整段采样变调。
- 还没有钢弦木吉他、合唱，以及二胡和越南筝以外的东亚乐器音色库；这些声部只能用 MS Basic 采样稀疏的 General MIDI 音色，或你自己加的音色。
- Surge XT 的振荡器每次都从随机相位开始，同一个 Surge 声部每次合成都会有一点点差异；部分 Surge XT 效果（例如 Tape）、有些 VST3 插件和有些 music-skill 插件，每次的输出也不同。渲染缓存会保留一次渲染的结果，直到它的输入有改动为止。其他部分在同一台电脑上每次渲染都完全一样。
- 长曲里如果有很多合成器或效果处理的声部，会占用不少内存；可用内存不够时，渲染会自动减少同时处理的声部数，也可以用 `--jobs` 指定。
- Linux 和 macOS 用系统的 FluidSynth 和 FFmpeg，渲染结果可能和 Windows 的锁定版本有细微差异。

</details>

## 文档

- [SKILL.md](skills/music-production/SKILL.md)：agent 照着走的工作流程和主要命令
- [指南](skills/music-production/references)：作曲、演奏、混音，以及每种曲风各一份
- [schema.md](skills/music-production/references/schema.md)：项目文件的格式
- [plugins.md](skills/music-production/references/plugins.md)：安装、使用和制作插件
- [setup.md](skills/music-production/references/setup.md)：在 Windows、Linux 和 macOS 安装，以及 VST3、SFZ 和可信任清单
- [sources-and-rights.md](skills/music-production/references/sources-and-rights.md)：使用外部乐谱、MIDI 和采样
- [CHANGELOG.md](CHANGELOG.md)：每一版改了什么

这些文档是英文写的。

## 参与贡献

欢迎在 [Issues](https://github.com/owoevan-dev/music-skill/issues) 报告错误、给试听意见或推荐音色库。使用上的问题和想法请到 [Discussions](https://github.com/owoevan-dev/music-skill/discussions)，也欢迎在那里分享你用它做的音乐和插件。也欢迎为文档和翻译提交 Pull Request，目前开放的范围和流程写在 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 致谢

music-skill 的声音来自许多人公开分享的成果。感谢 Claes Johanson、Surge Synth Team 和 Surge XT 的每一位音色作者；录制 Salamander 钢琴的 Alexander Holm，以及制作 FLAC 版的 kinwie；提供录音的 Versilian Studios、Ivy Audio、Karoryfer Samples、FreePats、Andrea Biasior、Jeff Learman、爱荷华大学电子音乐工作室和 sfzinstruments 项目，以及参与制作 Karoryfer x bigcat 大提琴音色库的 bigcat instruments；制作 MS Basic 前身音色库的 Frank Wen、Michael Cowgill 和 S. Christian Collins；写出 Airwindows 的 Chris Johnson；还有 FluidSynth、FFmpeg、NumPy、pedalboard 和 MuseScore 的开发者。完整名单、出处和许可在 [THIRD_PARTY.md](THIRD_PARTY.md)。列名不代表这些作者参与或认可本项目。

## 许可

本项目自己的代码与文档采用 [MIT](LICENSE) 许可（下文列出的三个插件宿主程序除外）；第三方数据、对它们的测量结果和引用的片段保留各自的条款，列在 [THIRD_PARTY.md](THIRD_PARTY.md)。示例的录音与乐曲以 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 贡献到公有领域。第三方工具和音色库保留各自的许可，不包含在这个仓库中：工具和默认音色库 MS Basic 从发布者下载，另外三十二个可选的音色库默认从本项目的 release 下载，其中二十六个用发布者的采样构建，六个是 FreePats 的原文件重新打包。`skills/music-production/scripts/surge_host.py` 和 `surgefx_host.py` 采用 GPL-3.0-or-later，与它们运行的 Surge XT、Surge XT Effects 相同；运行你配置的 VST3 插件的通用宿主 `vst3_host.py` 也是（加载它们的 pedalboard 是 GPL-3.0）。示例的图是程序直接从各自的项目文件画出来的，图中文字用 Noto Sans TC（SIL Open Font License）；logo 的文字是将 Noto Serif TC（SIL Open Font License）转为轮廓。VST 是 Steinberg Media Technologies GmbH 的注册商标。
