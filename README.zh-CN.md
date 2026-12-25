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

简单说，music-skill 虽然是以 [Agent Skill](https://agentskills.io) 的形式安装，但它其实是一整套让 AI agent 做音乐的制作系统：从写谱、检查乐谱、演奏、渲染，到混音和母带，一路做完。

每一个音都是 agent 自己写的，过程中没有用到任何音频生成模型。所以你拿到的不只是一个 MP3，还有 WAV、MIDI、每个声部各自的分轨，以及整份项目文件。哪个音不满意，就直接改那个音，再重新渲染。

https://github.com/user-attachments/assets/c3ed1032-8239-42ee-82c1-b0ed69fa7651

## 它是什么、不是什么

| 它是 | 它不是 |
|---|---|
| 从需求一路做到母带的完整流程 | 输入一句话就直接生成音频的工具 |
| 每个音都能改的项目文件，以及 MIDI 和分轨 | 会唱歌、会写歌词的工具（目前只做器乐） |
| 每首曲子的乐谱都会检查、混音都会测量，软件本身也有超过 350 项自动测试 | 会跟你说“这首很好听”的东西：好不好听，要人听了才算 |
| 可以用插件、VST3、SFZ 扩展的平台 | 只能用内置音色的封闭工具 |

## 它能做什么

- **作曲**：钢琴、管弦乐、摇滚、爵士、电子、lo-fi、游戏和动漫配乐，各有对应的写法指南。最长 30 分钟、64 个声部，可以换拍号、改速度。每首曲子都从随机抽出的十二个词开始：agent 把这些词和你的需求连成一个场景，用它决定你没说到的部分，所以同一个需求做两次，出来的曲子也会没那么像。你也可以自己给词，或者干脆不要。
- **音色**：32 套采样音色库（钢琴、管弦乐、乐队、世界乐器……）、内置的合成器和鼓机，还有 Surge XT 和它的 3,008 个音色。0.14 起，也能接上你自己的 VST3 乐器和效果器，或直接演奏 SFZ 音色库；0.18 起，还能把你自己的录音和音效放进曲子里。
- **演奏**：不是机器那种死板的节奏。每个乐手在时间和力度上都会有起伏，和弦里的音不会同时按下，主旋律可以连奏，吉他可以推弦。
- **混音与母带**：总线、混响、侧链、跟着速度走的延迟、滤波扫频，Surge XT 的效果和其中 75 种 Airwindows 算法都能用，最后按你设定的目标响度做母带。
- **检查**：`review` 找乐谱的问题（刺耳的音程、平行五八度、和计划对不上的地方），`analyze` 测响度和频谱，`compare` 告诉你两版之间到底改了哪里。
- **输出**：MP3、WAV、FLAC、MIDI、分轨；游戏用的循环（循环点直接写进文件）；也能做成钢琴卷帘视频。

## 自己动手扩展它（0.14 新增）

从这一版开始，music-skill 不再只是一套固定的工具，而是可以长出更多东西的平台。

- **自制插件**：曲风包、合成器和 Surge XT 的音色、音色库的下载配方、现成的编制、节奏型和处理工具都能做成插件，放在你自己的 GitHub 仓库，别人一条命令就能装。想再进一步，也可以做会执行程序的插件：比如把渲染结果做成视频的命令；0.18 起，还可以是帮忙写音符的函数、检查乐谱时多问的问题，或是乐器和效果器。做法在 [plugins.md](skills/music-production/references/plugins.md)，模板在 [plugin-example](skills/music-production/references/plugin-example/)。
- **接上你自己的 VST3**（目前只在 Windows 上实测过）：手上的 VST3 合成器和效果器可以接进来试。agent 听不到声音，所以会先跑一次兼容性检查，测出有没有不发声的音、是不是差了一个八度、弯音范围对不对，再交给 `review` 把关。见 [setup.md](skills/music-production/references/setup.md#vst3-instruments)。
- **SFZ 音色库**：网上有很多免费的 SFZ 钢琴和管弦乐音色，通过 sfizz 就能直接演奏。见 [setup.md](skills/music-production/references/setup.md#sfz-instruments-sfizz)。

安全也有顾到：skill 会要求 agent 只在你开口时才安装或启用插件；版本是固定的，每个文件都会核对哈希；会执行程序的插件装好后是关的，要用 `--code` 启用才会运行。不过它运行时用的就是你自己的权限，没有沙盒隔离，所以只装你信得过的作者做的插件。

插件接口（第 1 版）会跟着 skill 一起调整：每次改了什么、插件作者要跟着改什么，都写在[更新日志](CHANGELOG.md)。没有用到插件的曲子，不管你装了哪些插件，渲染结果都一样。

> **题外话**：维护者原本只打算做到 0.6～0.8 就推出 1.0，结果每次一个版本还没做完，就又冒出新想法，就这样一路做到了 0.18。会支持自制插件，也是因为维护者手上还有一大堆点子：全塞进 music-skill 的话，大概要做到 0.30 以上，而且会变得太臃肿，所以先把扩展的空间留好，之后可以各自独立做。有兴趣的话，也欢迎做自己喜欢的插件；等 music-skill 更稳定之后，接受 Pull Request 的范围也会逐步放宽（目前的范围见 [CONTRIBUTING.md](CONTRIBUTING.md)）。

## 模型很重要

每一个音都是 agent 写的，所以模型相当重要。建议用 Claude Opus 或 Sonnet，下面的示例全是 Claude Opus 5.5 做的。同样的需求下，维护者更喜欢 Claude 的作品，胜过通过 Codex CLI 使用的 GPT-6.2 Astra：后者的声部和音符大约只有一半，听起来也更不协调。这是一个人的耳朵，不是正式评测；skill 本身用哪个模型都能运行。想自己比较的话，release [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5) 有 0.7.0 时六个模型各做的一首，可以直接听。

## 试听

九首曲子，都由 Claude Opus 5.5 以 xhigh effort、用 0.12.0 发布前的版本做成。每首都是一次完成，只给了一条消息：[九首共用的开头](examples/prompt.md)，加上几句需求。需求除了风格也指定了乐器，多半还有段落安排；曲名和需求没说到的部分由 agent 自己决定，每个音都是它写的，审查和修改也由它自己完成。制作期间没有人回复它，它写的音符也没有人修改过。每个题目只做一次，九首全部都在这里。每首的页面都列出它抽到的十二个词，以及 agent 用这些词连成的场景。

<table>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3"><img src="docs/images/noon-comes-down-the-canyon.jpg" alt="《Noon Comes Down the Canyon》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">《Noon Comes Down the Canyon》</a></b><br>独立摇滚与民谣流行的乐队器乐，2:36<br><sub><a href="examples/noon-comes-down-the-canyon">制作过程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/raft-of-lace.mp3"><img src="docs/images/raft-of-lace.jpg" alt="《Raft of Lace》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/raft-of-lace.mp3">《Raft of Lace》</a></b><br>华丽的钢琴独奏，动漫主题曲风，3:14<br><sub><a href="examples/raft-of-lace">制作过程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3"><img src="docs/images/neon-cloverleaf.jpg" alt="《Neon Cloverleaf》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">《Neon Cloverleaf》</a></b><br>合成器浪潮，入夜的公路，2:37<br><sub><a href="examples/neon-cloverleaf">制作过程</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/heron-hour.mp3"><img src="docs/images/heron-hour.jpg" alt="《Heron Hour》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/heron-hour.mp3">《Heron Hour》</a></b><br>读书用的 lo-fi 节拍，可循环，2:05<br><sub><a href="examples/heron-hour">制作过程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/below-the-bungalow.mp3"><img src="docs/images/below-the-bungalow.jpg" alt="《Below the Bungalow》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/below-the-bungalow.mp3">《Below the Bungalow》</a></b><br>旋律浩室（melodic house），3:12<br><sub><a href="examples/below-the-bungalow">制作过程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3"><img src="docs/images/a-braid-of-three-roads.jpg" alt="《A Braid of Three Roads》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">《A Braid of Three Roads》</a></b><br>奇幻冒险主题，凯尔特色彩，2:41<br><sub><a href="examples/a-braid-of-three-roads">制作过程</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3"><img src="docs/images/the-haystack-beacons.jpg" alt="《The Haystack Beacons》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">《The Haystack Beacons》</a></b><br>史诗预告片，完整管弦乐团，2:30<br><sub><a href="examples/the-haystack-beacons">制作过程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-florist-rows-home.mp3"><img src="docs/images/the-florist-rows-home.jpg" alt="《The Florist Rows Home》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-florist-rows-home.mp3">《The Florist Rows Home》</a></b><br>轻松的摇摆，爵士四重奏，2:34<br><sub><a href="examples/the-florist-rows-home">制作过程</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/halftime-at-dusk.mp3"><img src="docs/images/halftime-at-dusk.jpg" alt="《Halftime at Dusk》的钢琴卷帘的一个瞬间"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/halftime-at-dusk.mp3">《Halftime at Dusk》</a></b><br>温柔的钢琴独奏，2:33<br><sub><a href="examples/halftime-at-dusk">制作过程</a></sub></td>
</tr>
</table>

乐曲和录音都是 CC0；录音是 MP3 文件，放在 release [examples-6](https://github.com/owoevan-dev/music-skill/releases/tag/examples-6)。0.7.0 的六首示范（六个模型各一首）在 release [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5)。[原版与修改版对照](examples/before-after) 把一首小曲改掉一个音，再用 `compare` 列出渲染里随之改变的所有地方：那个声部、它的总线、混响尾巴和母带。

## 快速开始

1. 安装这个 skill。在 Claude Code 里：

   ```
   /plugin marketplace add owoevan-dev/music-skill
   /plugin install music-skill@music-skill
   ```

   Codex CLI：`codex plugin marketplace add owoevan-dev/music-skill`，再 `codex plugin add music-skill@music-skill`。其他 agent：`npx skills add owoevan-dev/music-skill`。Codex 的模型目前不肯自己写音符，见[在哪里运行](#install)。
2. 让 agent 安装渲染工具和音色库。它会执行[安装](#install)一节的命令：下载约 4 GB，在我们的测试电脑上接着约五分钟就完成其余步骤。
3. 用平常的话点一首曲子：

   > 给我的 RPG 写一首一分钟、可以循环的城镇主题：竖笛、竖琴和轻柔的弦乐。

你会得到 MP3 和 WAV、MIDI、每个声部的分轨、加起来就是完整混音的总线与混响返回，以及项目文件。

> **在做游戏吗？** [sfx-skill](https://github.com/owoevan-dev/sfx-skill) 用同样的方式设计音效：每个声音都是可编辑的图层，不用音频生成模型，可导出到 Godot、Unity、Unreal、Roblox 和网页。

## 为什么不直接生成？

| | 文本生成音乐的模型 | music-skill |
|---|---|---|
| 改一个音 | 重新生成整首或其中一段 | 直接改那个音，不受影响的声部可以沿用缓存 |
| 你得到什么 | 一个音频文件 | 音频、MIDI、每个声部的分轨和项目文件 |
| 声音从哪里来 | 模型内部 | 录下的真实乐器和合成器，每一个都标明许可 |
| 配合场景或关卡 | 大致吻合 | 精确到小节：循环点、命中点、准确的时长 |
| 同一首再做一次 | 重新生成一个版本 | 同一台电脑上，同一个项目渲染出相同的声音（Surge XT，以及每次输出都不同的 VST3 插件和 music-skill 插件除外） |

如果 Claude 或其他 agent 已经在帮你剪视频或做游戏，它本来就知道音乐要配合什么：每个场景多长、转场落在哪里、旁白何时开始、关卡怎么循环。它可以照着这些数字写：在揭晓的那一刻推到最高点、旁白底下的配乐收小、循环和关卡一样长；剪辑改了，就只重写挪动到的那几小节。

## 和直接让模型写 MIDI 有什么不同？

MIDI 文件带有音符和演奏指令，但没有声音：听起来怎样，取决于用什么乐器、什么设置来播放。music-skill 从音符出发，一直做到完成的录音：

| | 模型写的 MIDI 文件 | music-skill |
|---|---|---|
| 声音 | 本身没有声音：取决于用什么播放、怎么设置 | 每个声部选定录下的真实乐器、Surge XT 音色或合成器，渲染成音频 |
| 演奏 | 模型写进去的时间、力度和控制信号 | 每个乐手各自的时间、力度、摇摆、连奏和弯音 |
| 混音与母带 | 没有渲染好的混音或母带 | 总线、EQ、压缩、混响、侧链和延迟，按你设定的目标响度做母带 |
| 配合乐器 | 文件本身不会检查音符是否适合乐器 | 音符会对照采样音色覆盖的键检查；有测量数据的合成器音色，`review` 也能指出起音太慢，以及持续音声部里衰减太早的地方 |
| 怎么写出来 | 单看文件看不出来 | 先写计划，再一轮一轮地改：`review` 拿乐谱对照计划提问，每个问题都要改掉或写下理由 |
| 你得到什么 | 一个 MIDI 文件 | WAV、FLAC、MP3、每个声部的分轨、项目文件和 MIDI；循环的曲子另有一个写好循环点、尾音折回循环开头的 WAV |
| 改一个音 | 改文件；听起来怎样仍取决于播放的软件或设备 | 重新渲染：输入没变的声部可以沿用缓存的音频，`compare` 告诉你哪里变了 |

## 工作原理

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.zh-CN-dark.svg">
    <img src="docs/images/pipeline.zh-CN.svg" alt="写谱、检查、演奏、渲染、混音、测量" width="900">
  </picture>
</p>

<details>
<summary><b>六个步骤的细节</b></summary>

1. **写谱**：agent 先确定需求要的是什么，再为这首曲子随机抽出十二个词，把需求和这十二个词连成一个整体（一个场景或一段故事），由它决定需求没说到的部分：曲名、曲式、音色。接着写下计划（这首曲子靠什么辨认、高潮在哪里、用什么手段、每个段落要做到什么），再写出项目文件。每个音的音高和时值记在乐谱里；怎么演奏（力度、时间点、松开的时机）另外记录。较长的曲子通常由 agent 写一个简短的 Python 脚本来生成，让和声配置、贝斯线和鼓的乐句都清晰、好改。`studio.py start` 会写出脚本的第一版：段落和声部都已命名，每个声部的乐器从已安装的音色库里找好，再加上一个负责记账的小工具（稳定的音符编号、每个音怎么演奏，并逐一检查每个音都落在该乐器有采样的键上）。乐谱可以在不同段落换拍号；大多数风格还有一份作曲词汇（`studio.py vocabulary`），列出公开资料记载的和弦进行、终止式、织体和节奏，供 agent 选用或变化。
2. **检查乐谱**：`review` 一开头先列出三张从乐谱算出的表（每个段落有哪些声部发声、和弦多久换一次、旋律的节奏），再拿乐谱对照计划，问出两者不符的地方。它会列出声部之间持续的小二度和小九度；为和弦外的每个音标出经过音、挂留音等非和弦音的类型，并询问没有级进解决的音；还会列出独立声部之间的平行五度、八度，以及音区过低的密集音程。每个问题都有标识符，以它开头的书面决定就是对那个问题的回答，让每一处都是有意的选择，而不是意外。
3. **演奏**：演奏模型加入真人演奏会有的偏差：每位乐手在时间和音量上缓慢的起伏、略微靠后的贝斯、乐句的起伏弧线，以及和弦中各音不会同时按下、也不会同时松开。采样的主旋律可以连奏，也可以推弦。新曲子渲染时还会套用默认的演奏，每一项都可以关闭：全曲共用的速度线，在乐句尾、段落前和结尾稍微放慢；持续音的渐强；依和声踩踏板、突出旋律的钢琴；吉他和弦的扫弦；以及稍微延后的鼓反拍。渲染结果会记录套用了哪些。
4. **渲染**：FluidSynth 用有许可的 SoundFont 音色库，让每个采样声部用各自的乐器演奏；电子声部则由内置的合成器和鼓机，或 Surge XT 合成器的音色演奏。电吉他和电贝斯可以按弦演奏，能写闷音和死音，并通过五种吉他音箱音色和一种贝斯音箱音色发声。列出的 19 个音色上的持续独奏声部，也可以要求“自己的乐器”（`character`）：录音的每个音按泛音与噪声的模型重建，保留每个音的起音；或按写明的用途做改造（makeover）。两者都不会默认套用。0.14 起，也可以交给你自己的 VST3 乐器，或用 sfizz 演奏 SFZ 音色库。
5. **混音与母带**：各声部经过鼓、贝斯、节奏、合奏和主旋律总线，以及四种自动生成的混响，最后由母带处理做到 项目的目标响度（默认 −16 LUFS，流媒体常用 −14 LUFS），真峰值不超过 −1 dBTP。采用新版混音规则时，主旋律会保持在你写的音量附近；管弦乐曲还能指定听起来离乐手多近，从乐手身边到音乐厅的座位。每个声部都可以单独加上 EQ、压缩器、噪声门和效果（Surge XT 的混响、合唱、镶边、移相、旋转扬声器、失真、延迟、磁带、颗粒、环形调制、移频，以及其中内置的 75 种 Airwindows 算法等），经过 Surge XT 的效果之后，声部会回到进入效果前的音量。第一轮前，agent 会检查每个声部、先确定由哪些声部负责低频，再按每个声部的角色和风格，从一份目录（`studio.py effects`）里一次决定它的处理：目录写明每个工具的作用，以及该风格的公开资料记载的用法。管弦乐和管风琴可以跳过压缩器，保留完整的强弱对比；电子音乐可以加上侧链闪避、跟随速度的延迟、滤波扫频，以及俱乐部级别的响亮母带。声部可以在立体声场里移动，混音还可以另出一个耳机版本，把每个声部放在头部周围的某个方向。0.14 起，声部的效果链也可以放你自己的 VST3 效果器。
6. **测量**：`analyze` 会测出每个段落的响度、频谱和立体声、主旋律比伴奏响多少，并把母带的音色平衡与已发表的商业录音测量，或同曲风的参考进行比较。这些数字能指出问题所在，但不能代替实际聆听。

改一个音，那个声部会重新合成。一个声部所依赖的一切（包括自己的音符、演奏和混音、实际播放的速度，以及侧链压低所跟随的声部）都没变时，会像 DAW 里冻结的音轨一样，直接使用缓存中处理好的分轨。套用默认演奏的曲子，如果改动移动了全曲共用的速度线（旋律的一个音就可能），其他声部也会重新合成。每次渲染都会用所有声部重新混音，所以共用混响、混响尾巴和母带都会随之改变。每一轮修改用一次 `round`：检查乐谱、渲染草稿（声音相同，只省去交付才需要的文件）、测量，再与上一轮比较，每一步都给出简短摘要。`compare` 会列出两次渲染之间的差异：哪些声部重新合成，以及哪些分轨、总线和混响返回有变化、变在哪里、差多少。

游戏用的项目可以设置循环：渲染时会把混响尾巴折回循环开头，并按 Godot 和 RPG Maker 读取的格式，把循环点写进 WAV 和 Ogg 文件，每个段落也标上提示点。循环还能拆成几层，各层相加就是母带处理前的混音，让音乐随着游戏紧张程度逐层加厚。

想展示作品时，`studio.py video` 会把渲染结果做成滚动的钢琴卷帘视频，音轨就是母带：每个音按实际演奏的样子呈现，每个声部都列在图例里、演奏时会亮起（大编制放不下的名字会合并成“+N more”，只显示数量），默认控制在 10 MB 以内（GitHub 上传视频的上限）。`studio.py still` 则画出其中一个瞬间的图片。

</details>

## 更多内容

<a id="install"></a>

<details>
<summary><b>安装</b></summary>

**在哪里运行。** 通过能在你自己的电脑上执行命令的 agent 使用；已在 Claude Code 中测试过。在 Codex 中可以安装，命令也能运行，但我们在 2026 年 12 月 24 日试过的四个模型都不肯自己写音符，让人改用 OpenAI 的 Sound 插件，所以目前无法在那里做新曲子。我们当天也试过，以下操作在 Codex 中仍然可行：改一首现成曲子的音量和乐器再重新渲染，以及为一段录音混音、做母带。安装时需要联网一次，安装目录会保留下来供之后的会话使用，大小从约 1 GB 到装齐全部音色库的约 15 GB。claude.ai 的对话和 Cowork 尚未测试；离线或每次对话都会重置的沙盒无法保留已安装的环境。

**Claude Code**

```
/plugin marketplace add owoevan-dev/music-skill
/plugin install music-skill@music-skill
```

更新：在 `/plugin` 的 Installed 标签页打开它，选 **Update now**，或在终端运行 `claude plugin update music-skill@music-skill`。第三方 marketplace 默认不会自动更新，需要的话可以在 `/plugin` 的 Marketplaces 标签页开启。

**Codex CLI**

```
codex plugin marketplace add owoevan-dev/music-skill
codex plugin add music-skill@music-skill
```

更新：先运行 `codex plugin marketplace upgrade music-skill`，再运行一次 `codex plugin add music-skill@music-skill`。

**其他 agent**

```
npx skills add owoevan-dev/music-skill
```

更新：`npx skills update`。

也可以直接把 `skills/music-production` 复制到 agent 的 skills 文件夹。

**渲染工具**：每台电脑设置一次，可以交给 agent 代劳。命令里的 `<folder>` 是你自选的文件夹，放在 skill 自己的文件夹之外，安装的内容会留在那里。之后的会话只会在 `~/.music-skill/` 或 `MUSIC_SKILL_CONFIG` 指定的位置寻找配置文件，做法见 [setup.md](skills/music-production/references/setup.md#where-later-sessions-find-the-configuration)。

需要 Python 3.10 及以上版本和 NumPy。在 Linux 和 macOS 上，用虚拟环境把 NumPy 和系统的 Python 分开，下面的命令也就能用 `python`（Debian 和 Ubuntu 要先 `sudo apt install python3-venv`）：

```
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
```

钢琴卷帘的视频和图片另外需要 Pillow，安装流程不会自动安装：`python -m pip install pillow`。

Windows x64 会下载锁定版本的 FluidSynth 和 FFmpeg 便携版，以及 Surge XT 合成器、同一个压缩包里的效果器（Surge XT Effects）和运行它们的插件宿主（约 55 MB）与它的 3,008 个音色（约 217 MB）；加上 `--no-surge-catalog` 就只装其中五十个经测量挑选的基本音色，加上 `--no-surge` 就完全不装 Surge：

```
python skills/music-production/scripts/bootstrap.py --runtime <folder>/.runtime --config <folder>/local-config.json
```

Linux（Ubuntu 24.04、Debian 13 或更新版本）和 macOS 使用系统软件包；Surge XT 和它的音色会像 Windows 一样自动下载（Linux 限 x86-64）：

```
sudo apt install fluidsynth ffmpeg libarchive-tools        # macOS：brew install fluid-synth ffmpeg
python skills/music-production/scripts/bootstrap.py --system --runtime <folder>/.runtime --config <folder>/local-config.json
```

macOS 上 Homebrew 的 `ffmpeg` 无法输出游戏循环的 Ogg 版本（`loop.ogg`）。需要时请运行 `brew install ffmpeg-full`，并在 bootstrap 命令中加上 `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"`。

然后下载音色库（本项目构建好的版本）：全部三十二个下载约 4 GB、安装后约 10 GB；除非加上 `--delete-sources`，下载的文件会留在 runtime 文件夹，所以请预留约 14 GB。`--only orchestra`、`band`、`world` 或 `examples`（示例曲用到的音色库）可以只装一组，也可以直接写音色库名称（`--only vcsl,rusty`）；项目用到尚未安装的音色库时，会停下来并给出安装命令。加上 `--from-source` 则改从各发布者的原始采样自行构建。加上 `--tier lite` 则改装各音色库的精简版：每个采样各自以 Ogg Vorbis 编码存放在 SoundFont 里，三十二个总共下载约 1.7 GB、安装后约 1.2 GB。六个 FreePats 音色库的精简版是在安装时现场转换：用 Windows 安装流程固定的 FFmpeg 会符合锁定的 hash；用 Linux、macOS 系统的 FFmpeg 可能不符，这时就保留完整版，任何精简版不符合锁定 hash 的音色库都一样。精简版是有损的副本，用来节省空间；默认仍是完整版。

```
python skills/music-production/scripts/fetch_soundbanks.py --config <folder>/local-config.json --runtime <folder>/.runtime --output <folder>/local-config.studio.json
```

不需要 GPU、账号或音频模型。安装程序下载的工具和音色库都来自发布者或本项目自己的 release，并用锁定的哈希值校验。

**它运行什么、下载什么、发送什么**：skill 运行的是它的 Python 脚本、FluidSynth、FFmpeg，以及已安装时的 Surge XT，全部在你的电脑上运行，渲染不需要联网；你另外加入的话，还有你在配置文件中指定的 VST3 插件和 `sfizz_render`，以及你允许执行程序的 music-skill 插件（`plugin enable --code`）的程序：它的命令，还有 0.18 起的函数、检查问题、乐器和效果器；这些都以你的权限运行。skill 自己的下载程序只从 github.com 和 GitHub 的下载主机（api.github.com、raw.githubusercontent.com、objects.githubusercontent.com、release-assets.githubusercontent.com，以及插件压缩包所在的 codeload.github.com：skill 会要求 agent 只在你开口时才用 `plugin add` 下载插件、用 `install` 下载可信任清单上的项目）下载工具和音色库，从 PyPI 的文件主机（files.pythonhosted.org）下载 Surge XT 用的 pedalboard wheel；只有从原始录音构建音色库时，才会连到爱荷华大学的 theremin.music.uiowa.edu。它会拒绝重定向到其他主机。唯一的例外是插件的音色库：`plugin fetch` 只在你开口时，从配方指定的主机（作者自己的网站）下载，并接受它通过 HTTPS 转往的主机，每一个都会列出。安装程序会用锁定的大小和 SHA-256 校验 pedalboard 的 wheel，再让 pip 离线安装这个文件；NumPy 通过 pip 下载，除非你给 pip 设置了其他包索引，否则来自 PyPI。它不发送任何东西：没有遥测、没有账号、不上传（[PRIVACY.md](PRIVACY.md)）。

</details>

<details>
<summary><b>使用方法</b></summary>

直接用平常的话告诉 agent：

> 给我的益智游戏标题画面写一首 90 秒的器乐曲，温暖、带点忧伤，用钢琴和弦乐。

> 做一首 TV 尺寸的动漫片头风格曲子，吉他乐队配钢琴主旋律。

> 给我的视觉小说写一段悲伤场景的循环配乐：柔和的钢琴和大提琴，安静到可以边听边读。

> 写两分钟的管弦乐：日出，从安静的圆号独奏到整个乐团。

> 给我的赛车游戏写一段夜间驾驶的 synthwave 配乐：100 BPM，门限混响军鼓，滑音主旋律。

> 给雨天咖啡馆的场景写一首波萨诺瓦：尼龙弦吉他、长笛和轻柔的鼓。

> 这首不要随机抽词，用这几个词：灯塔、渡轮、霜。

> 这首不要联想词。

> 把完成的曲子做成钢琴卷帘视频，放在我的项目页面上。

> 用我放在 ~/samples/kalimba 的采样做成一个乐器（文件名像 kalimba_C4.wav 这样），用来演奏旋律。

> 第 33 小节的副歌旋律太满了，简化一下再重新渲染。

> 跟上一版比，改了哪里？让我听听区别。

> 也把 MIDI 和分轨发给我。

> 主旋律用我装的 VST3 合成器来弹。

> 帮我装这个曲风包，然后用它的曲风写一首：https://github.com/<作者>/<仓库>@<完整的 commit>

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
<summary><b>效果如何</b></summary>

`selfcheck.py` 共有 362 项检查（没有渲染配置时为 278 项），从 MIDI 往返转换、压缩包安全到实际渲染都包含在内。例如：测试曲只改一个音时，只有一个声部重新合成，而 `compare` 只在受影响的文件里、从那个音开始找到差异；旧的单一混响混音能逐位重现之前的版本；响度测量对 BS.1770 的标准测试音读出 −3.01 LUFS。CI 会跑这些检查（包括渲染），环境是 Ubuntu（FluidSynth 2.3、FFmpeg 6.1）、macOS（FluidSynth 2.6、FFmpeg 9.0）和 Windows（固定版本的 FluidSynth 2.6.4、FFmpeg 9.0.2，加上 Surge XT）。

音乐好不好听是另一回事，只有实际聆听才知道。上面这些曲子是这个仓库最好的证据。

</details>

<details>
<summary><b>常见问题</b></summary>

**做出来的音乐可以用在视频、游戏或商业作品里吗？** 如果用的是标准安装提供的工具和音色库，就可以，也不需要为 music-skill 或它安装的音色库署名。你自己加入的录音、乐器或插件，请看它们各自的条款，并附上它们要求的署名。项目里如果有别人的文件或预设，分享之前请先确认可以分享。MS Basic 的 MIT 许可对用它演奏的音乐没有任何要求。FFmpeg、Surge XT 和 Surge XT Effects 的 GPL 许可约束的是程序本身，不是经过它们处理的音乐。至于你对 agent 帮你写的音乐是否享有著作权，取决于你所在地的法律，以及你参与创作的程度。

**哪些 agent 可以用？** 任何能加载 Agent Skills、能运行 Python、也会自己写音符的 agent：Claude Code（作为插件安装），以及其他 agent（用 `npx skills` 安装）。在 Codex CLI 中也能作为插件安装，但它的模型目前不肯写音符（见[在哪里运行](#install)）。

**需要网络或 GPU 吗？** 不需要 GPU。只有安装时，以及你之后要求下载东西（插件、音色库）时需要网络；渲染在 CPU 上离线进行。skill 不会把你的项目文件发给任何人；你的 agent 会把它读到的内容发给它自己的模型。另外，你允许运行代码的插件和你加入的 VST3 插件是独立的程序，可能会自己联网。

**可以用自己的乐器吗？** 可以，而且方法不止一种：SF2 音色库（`studio.py add-soundfont`）、你自己的 VST3 乐器和效果器（`studio.py add-vst3`）、SFZ 音色库（通过 sfizz，`studio.py add-sfz`），或你自己录的采样（`soundbank.py folder` 一条命令就能做成音色库）。自己加的东西保留它原本的许可，发布作品前记得确认。

**我可以做插件分享给别人吗？** 可以，这正是 0.14 想要的。插件放在你自己的仓库，这个项目不审查、不托管，也不推荐任何插件；作者可以在 Discussions 的 [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) 分类自己分享。做法、模板和检查命令（`plugin check`）都在 [plugins.md](skills/music-production/references/plugins.md)。

</details>

<details>
<summary><b>局限</b></summary>

- 不会唱歌，也不写歌词。
- agent 听不到声音。`review` 和 `analyze` 只能找出问题，好不好听要人听；skill 也要求 agent 不能说自己听过。
- VST3 目前只在 Windows 上实测过。agent 不打开插件窗口时，只能一个一个设参数，又听不到结果，所以要做出特定的音色，最好用插件的预设，或由你打开窗口调好。宿主程序不会把速度和小节位置告诉插件，所以跟着速度同步的效果不会跟着曲子的速度。
- sfizz 只有 Windows 版能从可信任清单安装（`studio.py install sfizz`）；Linux 和 macOS 要自己装 `sfizz_render`，再用 `add-tool sfizz` 指定。
- 音色的上限取决于免费音色库：YR 贝斯只有一层力度，弦乐起音偏慢，马林巴、木琴和短笛的采样稀疏，采样吉他的推弦是整段采样变调。
- 还没有钢弦木吉他、合唱，以及二胡和越南筝以外的东亚乐器音色库；这些声部只能用 MS Basic 采样稀疏的 General MIDI 音色，或你自己加的音色。
- Surge XT 的振荡器每次都从随机相位开始，同一个 Surge 声部每次合成都会有一点点差异；部分 Surge XT 效果（例如 Tape）、有些 VST3 插件和有些 music-skill 插件，每次的输出也不同。渲染缓存会保留一次渲染的结果，直到它的输入有改动为止。其他部分在同一台电脑上每次渲染都完全一样。
- 长曲里如果有很多合成器或效果处理的声部，会占用不少内存；可用内存不够时，渲染会自动减少同时处理的声部数，也可以用 `--jobs` 指定。
- Linux 和 macOS 用系统的 FluidSynth 和 FFmpeg，渲染结果可能和 Windows 的锁定版本有细微差异。

</details>

## 文档

| | |
|---|---|
| [SKILL.md](skills/music-production/SKILL.md) | agent 遵循的工作流程，以及主要命令 |
| [plugins.md](skills/music-production/references/plugins.md) | 插件：安装、使用，以及怎么自己做一个 |
| [schema.md](skills/music-production/references/schema.md) | 项目文件：乐谱、演奏与混音 |
| [arrangement.md](skills/music-production/references/arrangement.md) | 曲式、旋律、和声配置与各声部的职责 |
| [performance-and-mix.md](skills/music-production/references/performance-and-mix.md) | 演奏与总线混音 |
| [measuring.md](skills/music-production/references/measuring.md) | 如何解读 `analyze` 与 `compare` |
| [soundbanks.md](skills/music-production/references/soundbanks.md) | 各音色库，以及如何加入自己的音色库；预设、测得的特性与如何制作音色库见其链接的文件 |
| [outputs.md](skills/music-production/references/outputs.md) | 各命令写出的文件，逐个键说明，以及渲染文件夹的格式约定 |
| [曲风指南](skills/music-production/references) | 电子音乐与 techno、嘻哈节拍与 trap、爵士、布鲁斯、波萨诺瓦与放克、摇滚与金属、流行与抒情曲、电影配乐与恐怖、动漫片头、游戏与场景配乐、管弦乐、巴洛克、管风琴、钢琴与室内乐 |
| [setup.md](skills/music-production/references/setup.md) | 在 Windows、Linux 和 macOS 安装渲染工具，以及 VST3、SFZ 和可信任清单 |
| [sources-and-rights.md](skills/music-production/references/sources-and-rights.md) | 使用外部乐谱、MIDI 与采样的注意事项 |

文档本身以英文撰写。

## 参与贡献

欢迎在 [Issues](https://github.com/owoevan-dev/music-skill/issues) 报告错误、提供试听反馈或推荐音色库。使用上的问题和想法请到 [Discussions](https://github.com/owoevan-dev/music-skill/discussions)，也欢迎在那里分享用这个 skill 做的音乐；做好的插件可以发到 [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) 分类。欢迎对文档和翻译提交 Pull Request，目前开放的范围和流程写在 [CONTRIBUTING.md](CONTRIBUTING.md) 里。

## 许可

本项目自己的代码与文档采用 [MIT](LICENSE) 许可（下文列出的三个插件宿主程序除外）；第三方数据、对它们的测量结果和引用的片段保留各自的条款，列在 [THIRD_PARTY.md](THIRD_PARTY.md)。示例的录音与乐曲以 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 贡献到公有领域。第三方工具和音色库保留各自的许可，不包含在这个仓库中：工具从发布者下载，三十二个音色库默认从本项目的 release 下载，其中二十六个用发布者的采样构建，六个是 FreePats 的原文件重新打包。`skills/music-production/scripts/surge_host.py` 和 `surgefx_host.py` 采用 GPL-3.0-or-later，与它们运行的 Surge XT、Surge XT Effects 相同；运行你配置的 VST3 插件的通用宿主 `vst3_host.py` 也是（加载它们的 pedalboard 是 GPL-3.0）。示例的图是程序直接从各自的项目文件画出来的，图中文字用 Noto Sans TC（SIL Open Font License）；logo 的文字是将 Noto Serif TC（SIL Open Font License）转为轮廓。VST 是 Steinberg Media Technologies GmbH 的注册商标。
