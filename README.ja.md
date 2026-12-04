<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/logo-dark-1200.png">
    <img src="assets/brand/logo-1200.png" alt="music-skill" width="440">
  </picture>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <strong>日本語</strong> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/owoevan-dev/music-skill/actions/workflows/tests.yml"><img src="https://github.com/owoevan-dev/music-skill/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-111111" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-111111" alt="Python 3.10 or newer">
</p>

<p align="center"><strong>生成せず、作曲する。</strong></p>

music-skill は、作曲家と小さなスタジオのやり方でオリジナルの器楽曲を作るための [Agent Skill](https://agentskills.io) です。音はすべてエージェントが一つずつ書きます。スキルはその譜面をチェックし、サンプリング音源で演奏し、ミックスとマスタリングまで仕上げます。

音声生成モデルは一切使いません。MP3 と WAV に加えて、MIDI、パートごとのステム、そしてどの音でも書き換えて作り直せるプロジェクトファイルが手に入ります。

どの曲も、無作為に引いた 12 の単語から始まります。エージェントがその単語と依頼を一つの場面に結びつけ、依頼で決めていないことはその場面が決めるので、同じ依頼から作った 2 曲も似にくくなります。自分で単語を渡すことも、単語なしにすることもできます。

https://github.com/user-attachments/assets/c3ed1032-8239-42ee-82c1-b0ed69fa7651

## 試聴

Claude Opus 5.5 が xhigh effort で作った 9 曲です。どれも一回の実行で、与えたのはメッセージ一通だけでした。[9 曲共通の冒頭部分](examples/prompt.md)に数文の依頼文を続けたものです。曲名、形式、音色をエージェントが自分で決め、すべての音を書き、レビューと手直しまで自分で行っています。作業中に誰も返信しておらず、書かれた音符に人の手は入っていません。一つの依頼につき一度だけ作り、9 曲すべてを載せています。各曲のページには、引いた 12 の単語と、エージェントがそこから作った場面を載せています。

<table>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3"><img src="docs/images/noon-comes-down-the-canyon.jpg" alt="『Noon Comes Down the Canyon』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">『Noon Comes Down the Canyon』</a></b><br>インディーロックとフォークポップのバンド曲、2:36<br><sub><a href="examples/noon-comes-down-the-canyon">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/raft-of-lace.mp3"><img src="docs/images/raft-of-lace.jpg" alt="『Raft of Lace』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/raft-of-lace.mp3">『Raft of Lace』</a></b><br>アニメ主題歌風の華麗なピアノソロ、3:14<br><sub><a href="examples/raft-of-lace">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3"><img src="docs/images/neon-cloverleaf.jpg" alt="『Neon Cloverleaf』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">『Neon Cloverleaf』</a></b><br>シンセウェイブ、夕暮れのドライブ、2:37<br><sub><a href="examples/neon-cloverleaf">作り方</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/heron-hour.mp3"><img src="docs/images/heron-hour.jpg" alt="『Heron Hour』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/heron-hour.mp3">『Heron Hour』</a></b><br>勉強のための lo-fi、ループ、2:05<br><sub><a href="examples/heron-hour">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/below-the-bungalow.mp3"><img src="docs/images/below-the-bungalow.jpg" alt="『Below the Bungalow』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/below-the-bungalow.mp3">『Below the Bungalow』</a></b><br>メロディックハウス、3:12<br><sub><a href="examples/below-the-bungalow">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3"><img src="docs/images/a-braid-of-three-roads.jpg" alt="『A Braid of Three Roads』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">『A Braid of Three Roads』</a></b><br>ケルト風の冒険ファンタジーのテーマ、2:41<br><sub><a href="examples/a-braid-of-three-roads">作り方</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3"><img src="docs/images/the-haystack-beacons.jpg" alt="『The Haystack Beacons』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">『The Haystack Beacons』</a></b><br>フルオーケストラの壮大な予告編曲、2:30<br><sub><a href="examples/the-haystack-beacons">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-florist-rows-home.mp3"><img src="docs/images/the-florist-rows-home.jpg" alt="『The Florist Rows Home』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-florist-rows-home.mp3">『The Florist Rows Home』</a></b><br>ジャズカルテットのゆったりしたスウィング、2:34<br><sub><a href="examples/the-florist-rows-home">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/halftime-at-dusk.mp3"><img src="docs/images/halftime-at-dusk.jpg" alt="『Halftime at Dusk』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/halftime-at-dusk.mp3">『Halftime at Dusk』</a></b><br>やさしいピアノソロ、2:33<br><sub><a href="examples/halftime-at-dusk">作り方</a></sub></td>
</tr>
</table>

楽曲と録音は CC0 です。録音は MP3 ファイルで、リリース [examples-6](https://github.com/owoevan-dev/music-skill/releases/tag/examples-6) にあります。0.7.0 の 6 曲（モデルごとに 1 曲）はリリース [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5) にあります。[Before and after](examples/before-after) は短い曲の音を一つ変え、レンダリングの中で一緒に変わったものを `compare` ですべて示します。そのパート、そのバス、リバーブの残響、マスターです。

## クイックスタート

1. スキルを入れます。Claude Code では：

   ```
   /plugin marketplace add owoevan-dev/music-skill
   /plugin install music-skill@music-skill
   ```

   Codex CLI では `codex plugin marketplace add owoevan-dev/music-skill` のあと `codex plugin add music-skill@music-skill`。ほかのエージェントでは `npx skills add owoevan-dev/music-skill`。
2. レンダリング用のツールと音源のセットアップをエージェントに頼みます。[インストール](#install)のコマンドを実行し、ダウンロードは約 3.7 GB、私たちのテスト環境ではそのあと約 5 分かかりました。
3. ふだんの言葉で曲を頼みます。

   > RPG の町のテーマを 1 分のループで書いて。リコーダーとハープに、やわらかい弦を添えて。

MP3 と WAV、MIDI、パートごとのステム、足し合わせるとミックスになるバスとリバーブのリターン、プロジェクトファイルが手に入ります。

> **ゲームを作っていますか？** [sfx-skill](https://github.com/owoevan-dev/sfx-skill) は同じやり方で効果音をデザインします。どの音も編集できるレイヤーでできていて、音声生成モデルは使わず、Godot、Unity、Unreal、Roblox、Web 向けに書き出せます。

## 生成すればいいのでは？

| | テキストから音楽を作るモデル | music-skill |
|---|---|---|
| 音を一つ変える | 曲全体か一部分を生成し直す | その音を書き換える。影響のないパートはキャッシュを使う |
| 手に入るもの | 音声ファイル | 音声、MIDI、パートごとのステム、プロジェクト |
| 音の出どころ | モデルの内部 | 録音された実在の楽器とシンセサイザー、それぞれライセンスを明記 |
| シーンやステージに合わせる | おおよそ | 小節単位：ループ位置、ヒットポイント、正確な長さ |
| 同じ曲をもう一度 | 新しく生成し直す | 同じプロジェクトから同じ音（Surge XT のパートを除く） |

Claude などのエージェントがすでに動画を編集したりゲームを作ったりしているなら、音楽が何に合わせるべきかはもう分かっています。各シーンの長さ、カットの位置、ナレーションの入り、ステージのループの仕方です。その数字に合わせて書けます。見せ場の瞬間に盛り上がりの頂点を置き、ナレーションの下では音量を控え、ループをステージと同じ長さにする。編集が変われば、動いた小節だけを書き直します。

## しくみ

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.ja-dark.svg">
    <img src="docs/images/pipeline.ja.svg" alt="書く、チェック、演奏、レンダリング、ミックス、計測" width="900">
  </picture>
</p>

<details>
<summary><b>6 つのステップの詳細</b></summary>

1. **書く**：エージェントはまず依頼の内容を確定し、それからこの曲のために 12 の単語を無作為に引いて、依頼と 12 語すべてを一つのまとまり（ひとつの場面や物語）に結びつけます。依頼が決めていないこと、つまり曲名、形式、音色は、このまとまりが決めます。次に計画（何がこの曲らしさか、山場はどこで何によって作るか、各セクションで何をするか）を書き、それからプロジェクトファイルを書きます。各音の音高と長さは譜面に、弾き方（ベロシティ、タイミング、離すタイミング）は別に記録します。長めの曲は、エージェントが書く短い Python スクリプトで生成するのが普通です。ボイシングやベースライン、ドラムのパターンが読みやすく、直しやすくなります。`studio.py start` がその最初の版を書きます。セクションとパートには名前が付き、各パートの楽器はインストール済みの音源から選ばれ、帳簿付けは小さなビルダーが受け持ちます（変わらない音符の ID、各音の弾き方、各音がその楽器のサンプルのある鍵に収まっているかの確認）。曲の途中のセクションで拍子を変えることもできます。また、多くのスタイルには作曲の語彙（`studio.py vocabulary`）があり、公開資料に記録された和音進行、終止、テクスチャ、リズムがまとめられています。エージェントはそこから選んだり、変化させたりできます。
2. **譜面をチェックする**：`review` はまず譜面から数えた三つの表（セクションごとに鳴るパート、コードが変わる頻度、メロディーのリズム）を示し、譜面を計画と照らし合わせて、食い違うところを尋ねます。パート同士で鳴り続ける短二度・短九度を一覧にし、書かれたコードから外れた音には経過音や掛留音などの非和声音の名前を付けて、順次進行で解決しないものを尋ねます。独立した声部間の連続五度・八度と、低すぎる音域の狭い音程も挙げます。どの質問にも識別子があり、それで始まる書面の判断がその質問への答えになります。どれも偶然ではなく、意図した選択になります。
3. **演奏する**：演奏モデルが、人が弾くときに生まれるずれを加えます。奏者ごとのタイミングと音量のゆるやかな揺れ、少し後ろに置いたベース、フレーズの山なりの抑揚、そして同時には押されず同時には離されない和音。サンプリングのメロディーはレガートでつなぐことも、ベンドさせることもできます。新しい曲は、レンダリング時に既定の演奏でも弾かれます（どれも個別に切れます）。全パート共通のテンポの流れが、フレーズの終わり、各セクションの前、曲の終わりで少し遅くなり、持続音はふくらみ、ピアノは和声に合わせてペダルを踏んでメロディーを浮かび上がらせ、ギターの和音はストロークされ、ドラムのバックビートはわずかに後ろに置かれます。何を適用したかはレンダリングの結果に記録されます。
4. **レンダリングする**：FluidSynth が、ライセンスの明確な SoundFont 音源で、サンプル音源のパートをそれぞれの楽器で鳴らします。エレクトロニックのパートは、内蔵のシンセサイザーとドラムマシン、または Surge XT シンセサイザーのプリセットで鳴らします。エレキギターとベースは弦ごとに弾き分けられ、パームミュートやデッドノートも書けます。ギター用 5 種類とベース用 1 種類のアンプ音色を通して鳴らせます。リストにある 19 のプリセットで持続する独奏パートは、「固有の楽器」（`character`）を求めることもできます。録音の各音を倍音とノイズのモデルから作り直し、各音のアタックは録音のまま残します。目的を書いたうえでのメイクオーバー（makeover）も選べます。どちらも既定では使いません。
5. **ミックスとマスタリング**：各パートはドラム、ベース、リズム、アンサンブル、メロディーのバスと、自動生成した四種類のリバーブを通り、マスター処理で プロジェクトの目標ラウドネス（標準は −16 LUFS、配信向けなら −14 LUFS）、トゥルーピーク −1 dBTP 以下に仕上がります。新しいミックス規則では、メロディーは書いた音量の近くに保たれ、マスターはトゥルーピークリミッターで仕上がります。オーケストラ曲では、奏者のすぐそばからホールの客席まで、どれくらい近くで聴こえるかを指定できます。各パートには EQ、コンプレッサー、ノイズゲート、エフェクト（Surge XT のリバーブ、コーラス、フランジャー、フェイザー、ロータリースピーカー、ディストーション、ディレイ、テープ、グラニュラー、リングモジュレーター、周波数シフター、それに内蔵の Airwindows の 75 種のアルゴリズムなど）を個別にかけられ、Surge XT のエフェクトをかけた後のパートは、エフェクトに入る前の音量に戻ります。最初のラウンドの前に、エージェントはすべてのパートを確かめ、低音をどのパートが受け持つかを決めます。そのうえで各パートの処理を、役割とスタイルに合わせて一度だけ決めます。各ツールの働きと、そのスタイルについて公開された資料が記録している使い方をまとめたカタログ（`studio.py effects`）から選びます。オーケストラやオルガンの曲は、コンプレッサーを通さずに強弱の幅をそのまま残せます。エレクトロニックな曲には、サイドチェインのダッキング、テンポに合わせたディレイ、フィルタースイープ、クラブ向けの大音量マスターを加えられます。パートをステレオの中で動かすこともでき、各パートを頭のまわりの方向に置いたヘッドホン用のバージョンも書き出せます。
6. **計測する**：`analyze` は、セクションごとの音量、スペクトル、ステレオ感、メロディーが伴奏よりどれだけ前に出ているかを測り、マスターの音のバランスを、市販の録音について公表された測定値や同じジャンルのリファレンスと比べます。数字は問題の場所を示すだけで、聴くことの代わりにはなりません。

音を一つ変えれば、そのパートを合成し直します。パートが依存するもの（自分の音符、演奏、ミックス、演奏されるテンポ、ダッキングで追う相手のパートなど）が何も変わっていなければ、DAW のフリーズしたトラックのように、キャッシュの処理済みステムをそのまま使います。既定の演奏を使う曲では、全パート共通のテンポの流れを動かす変更（メロディーの一音でも起こりえます）で、ほかのパートも合成し直します。レンダリングのたびに全パートからミックスし直すので、共有のリバーブとその残響、マスターも変更に追従します。修正は一回ごとに `round` を一つ実行します。譜面をチェックし、ドラフト（同じ音で、納品にだけ要るファイルを省いたもの）をレンダリングし、測定し、前の回と比べて、それぞれの短い要約を出します。`compare` は二つのレンダリングの違いを示します。どのパートを合成し直したか、どのステム、バス、リバーブのリターンが、どこでどれだけ変わったかです。

ゲーム用のプロジェクトはループにできます。レンダリング時に残響の尾をループの頭へ折り返し、Godot や RPG Maker が読む形式でループ位置を WAV と Ogg に書き込み、各セクションの頭にはキューポイントを付けます。ループをいくつかのレイヤーに分けることもでき、すべてを重ねると元のミックスになるので、ゲームの盛り上がりに合わせて音を重ねていけます。

曲を見せたいときは、`studio.py video` がレンダリングをスクロールするピアノロールの動画にし、マスターを音声として付けます。音符は演奏されたとおりに並び、各パートは凡例に名前が出て、鳴っている間だけ明るくなります（大編成で入りきらない名前は「+N more」とまとめ、数だけを示します）。初期設定では 10 MB 以内（GitHub に動画を上げられる上限）に収めます。`studio.py still` はその一瞬を画像にします。

</details>

## 詳しく

<a id="install"></a>

<details>
<summary><b>インストール</b></summary>

**動作する場所。** 自分のコンピューター上で、そこでコマンドを実行できるエージェントを通して使います。Claude Code と Codex で動作を確認しています。セットアップには一度だけインターネット接続が必要で、そのフォルダーは以後のセッションのために残ります。サイズは約 1 GB から、すべての音源を入れた場合の約 12 GB までです。claude.ai のチャットと Cowork では確認していません。オフラインのサンドボックスや、会話ごとにリセットされるサンドボックスでは、セットアップを保持できません。

**Claude Code**

```
/plugin marketplace add owoevan-dev/music-skill
/plugin install music-skill@music-skill
```

更新するには、`/plugin` の Installed タブでこのプラグインを開いて **Update now** を選ぶか、シェルで `claude plugin update music-skill@music-skill` を実行します。サードパーティのマーケットプレイスは、`/plugin` の Marketplaces タブでオンにしない限り自動では更新されません。

**Codex CLI**

```
codex plugin marketplace add owoevan-dev/music-skill
codex plugin add music-skill@music-skill
```

更新するには、`codex plugin marketplace upgrade music-skill` のあと、もう一度 `codex plugin add music-skill@music-skill` を実行します。

**その他のエージェント**

```
npx skills add owoevan-dev/music-skill
```

更新するには `npx skills update` を実行します。

`skills/music-production` をエージェントのスキルフォルダーにコピーしても使えます。

**レンダリング用ツール**（マシンごとに一度だけ。エージェントに任せられます）コマンド中の `<folder>` は自分で選ぶフォルダーで、スキル自体のフォルダーの外に置きます。セットアップの内容はそこに残ります。

Python 3.10 以降と NumPy が必要です。Linux と macOS では仮想環境を使うと NumPy をシステムの Python から分けられ、下のコマンドも `python` で動きます（Debian と Ubuntu では先に `sudo apt install python3-venv`）。

```
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
```

ピアノロールの動画と画像には、別途 Pillow が必要です（セットアップでは入れません）：`python -m pip install pillow`。

Windows x64 では、固定バージョンの FluidSynth と FFmpeg のポータブル版に加え、Surge XT シンセサイザーと同じアーカイブに入っているそのエフェクト（Surge XT Effects）、それらを動かすプラグインホスト（約 55 MB）、その 3,008 個のパッチ（約 217 MB）をダウンロードします。パッチは `--no-surge-catalog`、Surge 全体は `--no-surge` で省けます。

```
python skills/music-production/scripts/bootstrap.py --runtime <folder>/.runtime --config <folder>/local-config.json
```

Linux（Ubuntu 24.04、Debian 13 以降）と macOS では、システムのパッケージを使います。Surge XT とそのパッチは Windows と同じく自動でダウンロードします（Linux は x86-64 のみ）。

```
sudo apt install fluidsynth ffmpeg libarchive-tools        # macOS: brew install fluid-synth ffmpeg
python skills/music-production/scripts/bootstrap.py --system --runtime <folder>/.runtime --config <folder>/local-config.json
```

macOS の Homebrew 版 `ffmpeg` は、ゲーム用ループの Ogg 版（`loop.ogg`）を書き出せません。必要なら `brew install ffmpeg-full` を実行し、bootstrap に `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"` を加えてください。

続いて音源を入れます（このプロジェクトで構築したもの）。31 種すべてでダウンロードは約 3.6 GB、インストール後は約 8 GB です。`--delete-sources` を付けない限りダウンロードしたファイルは runtime フォルダーに残るので、約 12 GB の空きを用意してください。`--only orchestra`、`band`、`world`、`examples`（サンプル曲で使う音源）でグループごとに、または音源名（`--only vcsl,rusty`）で個別に入れられます。入っていない音源を使うプロジェクトは、それを入れるコマンドを示して止まります。`--from-source` を付けると、配布元のサンプルから自分で構築します。`--tier lite` を付けると、各音源の軽量版を代わりに入れます。サンプルを一つずつ Ogg Vorbis で SoundFont の中に収めたもので、31 種すべてでダウンロードは約 1.6 GB、インストール後は約 1 GB です。FreePats の 6 種の軽量版はインストール時にその場で変換します。Windows のセットアップが固定する FFmpeg ではロックされたハッシュと一致しますが、Linux や macOS のシステムの FFmpeg では一致しないことがあり、その場合はフル版のままになります（軽量版がロックと一致しない音源はすべて同じです）。容量を節約するための非可逆な複製なので、既定は今までどおりフル版です。

```
python skills/music-production/scripts/fetch_soundbanks.py --config <folder>/local-config.json --runtime <folder>/.runtime --output <folder>/local-config.studio.json
```

GPU もアカウントも音声モデルも要りません。ダウンロードはすべて配布元か、このプロジェクト自身のリリースから行い、固定した SHA-256 で照合します。

**実行するもの・取得するもの・送信するもの**：スキルが実行するのは Python スクリプト、FluidSynth、FFmpeg、インストールされていれば Surge XT で、すべてお使いのコンピューター上で動き、レンダリングはオフラインです。スキル自身のダウンローダーが取得するのは、ツールと音源を github.com と GitHub のダウンロード用ホスト（api.github.com、raw.githubusercontent.com、objects.githubusercontent.com、release-assets.githubusercontent.com）から、Surge XT 用の pedalboard の wheel を PyPI のファイルホスト（files.pythonhosted.org）から、そして音源を元の録音からビルドするときだけアイオワ大学の theremin.music.uiowa.edu からだけで、ほかのホストへのリダイレクトは拒否します。セットアップは pedalboard の wheel を固定したサイズと SHA-256 で照合し、そのファイルを pip にオフラインでインストールさせます。NumPy は pip を通して取得し、pip に別のパッケージインデックスを設定していなければ PyPI から入ります。何も送信しません。テレメトリーもアカウントもアップロードもありません（[PRIVACY.md](PRIVACY.md)）。

</details>

<details>
<summary><b>使い方</b></summary>

エージェントに普段の言葉で頼んでください。

> パズルゲームのタイトル画面用に、90 秒のインストを書いて。あたたかくて少し切ない感じで、ピアノとストリングス。

> TV サイズのアニメ OP 風の曲を作って。ギターバンドにピアノのメロディーで。

> ビジュアルノベルの悲しい場面に流すループ曲を書いて。柔らかいピアノとチェロで、文章を読む邪魔にならない静かさで。

> フルオーケストラで 2 分の曲を書いて。日の出の情景で、静かなホルンのソロからオーケストラ全体まで。

> レースゲームの夜のドライブに合うシンセウェイヴの曲を作って。100 BPM、ゲートリバーブのスネア、グライドするリード。

> 雨のカフェの場面にボサノヴァを書いて。ナイロン弦ギター、フルート、やわらかいドラムで。

> ランダムな単語の代わりに、この言葉から始めて：灯台、フェリー、霜。

> 今回は単語なしで。

> 完成した曲をピアノロールの動画にして。プロジェクトのページに載せたい。

> ~/samples/kalimba にある自分のサンプル（kalimba_C4.wav のような名前）で楽器を作って、メロディーに使って。

> 33 小節目のサビのメロディーが忙しすぎる。シンプルにして作り直して。

> 前のバージョンから何が変わった？違いを聴かせて。

> MIDI とステムもちょうだい。

</details>

<details>
<summary><b>音源</b></summary>

| 楽器 | 音源 | ライセンス |
|---|---|---|
| ピアノと鍵盤 | VCSL（Versilian Studios）の Steinway B、Kawai のグランドピアノ、アップライトピアノ、チェンバロ、Yamaha TX81Z の FM 音色、パイプオルガン。Karoryfer Samples の Osiris Piano（サステインペダルを踏んだ録音と踏まない録音） | CC0 |
| オーケストラ | VSCO 2 Community Edition（Versilian Studios）のストリングス（パート別、トレモロ、ピチカートを含む）、ブラス、トロンボーン、テューバ、コントラバス、木管、ピッコロ、グロッケンシュピール。VCSL のハープ、鍵盤打楽器、チューブラーベル、ティンパニ、オーケストラ打楽器。アイオワ大学電子音楽スタジオのホルン、バストロンボーン、クラリネット、フルート、ソロ弦楽器、打楽器 | CC0。アイオワ：用途を問わず制限なく使用可 |
| バンド | FreePats FSBS のエレキギター（ディストーション 2 種、クリーン 1 種）。Bass YR のピック弾きと指弾き（サンプル収録：Andrea Biasior）。Karoryfer Samples の Big Rusty Drums、5 弦ベース、ピチカートのコントラバス、アーチトップギター、バリトンサックス、テューバ。Karoryfer Lecolds と bigcat instruments のソロ・チェロ。アイオワ大学電子音楽スタジオのナイロン弦クラシックギター | CC0。アイオワ：用途を問わず制限なく使用可 |
| ソロと民族楽器 | VCSL のテナーサックス、サクセロ、リコーダー、オカリナ、ハーモニカ、フォークハープ、ダン・チャン、プサルテリウム、カリンバ、バラフォン、民族打楽器。二胡。テナー・スチールパン。歌声の「アー」 | CC0。スチールパン：Unlicense |
| シンセサイザー | 内蔵のシンセサイザーとドラムマシン。Surge XT とそのファクトリー・サードパーティのパッチ 3,008 個（うち 50 は厳選）と Surge XT Effects（任意、標準でインストール） | 内蔵：MIT。Surge XT と Surge XT Effects：GPL-3.0-or-later、独立した GPL プログラムで実行 |
| その他の楽器 | MuseScore MS Basic | MIT |

収録音源はすべて CC0、用途を問わず制限なく使えるもの（アイオワ大学の録音）、またはパブリックドメインに供されたもの（スチールパン）なので、それで作った音楽にクレジットは要りません。Surge XT と Surge XT Effects は GPL-3.0-or-later で、このプロジェクトの独立した GPL プログラム（`surge_host.py`、`surgefx_host.py`）の中だけで動きます。GPL が及ぶのはプログラム自体で、それが鳴らした音楽ではありません。MS Basic はほかのパートが代わりに使う General MIDI 音源で、ライセンスは MIT です。その表示は音源そのものの複製や改変に付けておくもので、それで演奏した音楽にクレジットは要りません。出典と、各ライセンスの私たちの読み方は [THIRD_PARTY.md](THIRD_PARTY.md) にあります。

</details>

<details>
<summary><b>どこまでできるか</b></summary>

`selfcheck.py` には 264 項目のチェック（レンダリング用の設定がなければ 211 項目）があり、MIDI の往復変換やアーカイブの安全性から、実際のレンダリングまで含みます。たとえば、テスト用の曲で音を一つ直したときに合成し直すのはそのパートだけで、`compare` がその音から先の、影響の届いたファイルにだけ違いを見つけること、旧来の単一リバーブのミックスが以前のリリースをビット単位で再現すること、ラウドネス計測が BS.1770 の基準音を −3.01 LUFS と読むこと。CI では、Ubuntu（FluidSynth 2.3、FFmpeg 6.1）、macOS（FluidSynth 2.6、FFmpeg 9.0）、Windows（固定版の FluidSynth 2.6.3、FFmpeg 9.0.2 と Surge XT）で、レンダリングも含めた全チェックを実行しています。

音楽として良いかどうかは別の話で、聴いてみるしかありません。上の曲が、このリポジトリで示せるいちばんの証拠です。

</details>

<details>
<summary><b>よくある質問</b></summary>

**作った音楽を動画やゲーム、商用作品に使えますか？** このスキルと、それが入れる音源は、作ったものに何も求めません。音源はどれもクレジット不要です。追加の音源は CC0 か用途を問わず使えるもので、MS Basic の MIT ライセンスも、それで演奏した音楽には何も求めません。GPL のプログラム（FFmpeg、Surge XT、Surge XT Effects）が及ぶのはプログラム自体で、通った音楽ではありません。エージェントが書いた音楽にあなたの著作権が生じるかどうかは、お住まいの国の法律と、あなたがどこまで手を加えたかによります。

**どのエージェントで使えますか？** Agent Skills を読み込めて Python を実行できるエージェントなら使えます。Claude Code と Codex CLI（プラグインとして）、そのほか `npx skills` で入れたもの。

**インターネットや GPU は必要ですか？** インターネットはセットアップのときだけで、レンダリングは CPU でオフラインに動きます。プロジェクトファイルが外に出るのは、エージェントが読んだ内容を自分のモデルに送るときだけです。

**自分の音源は使えますか？** SF2 の音源なら使えます。`studio.py add-soundfont` で設定に加え、パートで指定します（[soundbanks.md](skills/music-production/references/soundbanks.md)）。加えた音源はそれぞれのライセンスに従うので、作品を公開する前に確認してください。自分で録った音なら、`soundbank.py folder` が 1 つのコマンドで音源にします（各サンプルの音の高さはファイル名から読みます）。`soundbank.py sfz` は SFZ 音源から音源を作り、音源に収まらない部分を一覧にします（[soundbank-building.md](skills/music-production/references/soundbank-building.md)）。

</details>

<details>
<summary><b>できないこと</b></summary>

- 歌うことや作詞はできません。プラグインは Surge XT と Surge XT Effects だけに対応し、お手持ちの VST プラグインはまだ使えません。
- SFZ 音源は一部だけを読みます。クロスフェードは切り替え点に置き換え、コントローラー、フィルター、エフェクトは使わなかったものとして一覧にします。
- 音の質は無料の音源で決まります。YR ベースのベロシティレイヤーは一層だけ、ストリングスは立ち上がりが遅めで、マリンバ、シロフォン、ピッコロはサンプルがまばらです。サンプリングしたギターのベンドはサンプル全体の音程を変えるだけなので、本物の弦のような音色の変化はありません。
- スチール弦のアコースティックギター、合唱、そして二胡とダン・チャン以外の東アジアの楽器の音源はまだありません。こうしたパートは、サンプルの少ない MS Basic の General MIDI 音色になります。
- Surge XT はオシレーターをランダムな位相で鳴らし始めるため、Surge のパートは合成するたびにわずかに違うテイクになります。レンダーキャッシュは、合成の入力が変わるまで一つのテイクを保持します。テンポ同期のディレイと LFO はパートごとに一つのテンポ、つまりそのパートの大半の音が始まる楽譜上のテンポに合わせます。弱起やリタルダンドでは決まらず、途中のテンポ変化にも追従しません。それ以外は毎回同じ結果になります。
- エージェントには音が聞こえません。`review` と `analyze` は問題の場所を見つけるだけで、結果は人が聴く必要があります。スキルは、聴いたとは決して言わないようエージェントに求めています。
- シンセやエフェクトのパートが多い長い曲はメモリを使います。同時にレンダリングするパートごとに最大約 2 GB で、空きメモリが少ないときは同時に処理するパートを自動で減らします（`--jobs` で指定もできます）。
- Linux と macOS ではシステムの FluidSynth と FFmpeg を使うため、固定バージョンの Windows 版とはサンプル単位でわずかに違う場合があります。

</details>

## ドキュメント

| | |
|---|---|
| [SKILL.md](skills/music-production/SKILL.md) | エージェントがたどる手順と、すべてのコマンド |
| [schema.md](skills/music-production/references/schema.md) | プロジェクトファイル：譜面、演奏、ミックス |
| [arrangement.md](skills/music-production/references/arrangement.md) | 構成、メロディー、ボイシング、各パートの役割 |
| [performance-and-mix.md](skills/music-production/references/performance-and-mix.md) | 演奏、バスによるミックス |
| [measuring.md](skills/music-production/references/measuring.md) | `analyze` と `compare` の読み方 |
| [soundbanks.md](skills/music-production/references/soundbanks.md) | 各音源と自分の音源の追加方法。プリセット、測定したくせ、音源の作り方はリンク先のファイルに |
| [outputs.md](skills/music-production/references/outputs.md) | 各コマンドが書き出すもの（キーごと） |
| [ジャンル別ガイド](skills/music-production/references) | エレクトロニックとテクノ、ヒップホップのビートとトラップ、ジャズ、ブルース、ボサノヴァとファンク、ロックとメタル、ポップとバラード、映画音楽とホラー、アニメのオープニング、ゲームと場面の音楽、オーケストラ、バロック、オルガン、ピアノと室内楽 |
| [setup.md](skills/music-production/references/setup.md) | Windows、Linux、macOS でのレンダリング用ツールの導入 |
| [sources-and-rights.md](skills/music-production/references/sources-and-rights.md) | 外部の譜面、MIDI、サンプルを使うときの注意 |

ドキュメント本体は英語で書かれています。

## コントリビュート

不具合の報告、試聴しての感想、音源の提案は [Issues](https://github.com/owoevan-dev/music-skill/issues) で歓迎しています。使い方の質問やアイデアは [Discussions](https://github.com/owoevan-dev/music-skill/discussions) へどうぞ。このスキルで作った曲もそこで共有できます。ドキュメントと翻訳へのプルリクエストを歓迎します。いま受け付けている範囲と進め方は [CONTRIBUTING.md](CONTRIBUTING.md) にあります。

## ライセンス

このプロジェクト自身のコードとドキュメントは、後に挙げる二つのプラグインホストを除き [MIT](LICENSE) です。サードパーティのデータ、その測定値、引用した抜粋はそれぞれの条件のままで、[THIRD_PARTY.md](THIRD_PARTY.md) にまとめています。サンプル曲の録音と楽曲は [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) でパブリックドメインに提供しています。サードパーティのツールと音源はそれぞれのライセンスのままで、このリポジトリには含めていません。ツールは配布元から、31 の音源はすべてこのプロジェクトのリリースからダウンロードします（25 は配布元のサンプルから構築したもの、6 は FreePats のファイルをそのまま詰め直したもの）。`skills/music-production/scripts/surge_host.py` と `surgefx_host.py` は、動かす Surge XT、Surge XT Effects と同じ GPL-3.0-or-later です（それらを読み込む pedalboard は GPL-3.0）。サンプル曲の図はそれぞれのプロジェクトファイルからコードで描いたもので（図の文字は Noto Sans TC、SIL Open Font License）、ロゴの文字は Noto Serif TC（SIL Open Font License）をアウトライン化したものです。
