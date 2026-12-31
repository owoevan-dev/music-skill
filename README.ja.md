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

music-skill を入れると、Claude Code や Codex のような AI エージェントが曲を書いてくれます。[Agent Skill](https://agentskills.io) としてインストールする、機能が一通りそろった音楽制作システムです。エージェントがすべての音を譜面に書き、システムがその譜面をチェックし、サンプル音源とシンセサイザーで演奏し、ミックスとマスタリングまで仕上げます。音声生成モデルは使いません。

手に入るのは、MP3、WAV、FLAC、MIDI、パートごとのステム、そしてプロジェクトファイル一式です。気に入らない音があれば、その音を直してもう一度レンダリングすれば済みます。プラグインを入れたり、自分の VST3 インストゥルメントや SFZ 音源をつないだりして、[拡張](#自分で拡張する)することもできます。

いまのところ作れるのは器楽曲だけで、歌や歌詞には対応していません。エージェントは譜面のチェックやミックスの計測はできますが、音は聞こえません。いい曲かどうかは、ご自分の耳で確かめてください。

https://github.com/user-attachments/assets/a9705e16-6e01-4dbc-8bc5-117e2d6fb41f

## 試聴

6 曲とも Claude Opus 5.6（xhigh または max effort）が作りました。どの曲も依頼は一度だけで、一回の実行で仕上げています。依頼文には、スタイル、楽器、おおまかな構成、メンテナーがこれまでの曲で気に入った点を細かく書き、何度か手直しすることも求めました。曲名や依頼文にない部分はエージェントが決め、すべての音を書き、レビューと手直しも自分で行いました。作曲中に感想や意見を伝えた人はおらず、音符にも人の手は入っていません。録音はあとから 0.18.0 でレンダリングし直したもので、ピアノのパートは Salamander に替えています。

<table>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3"><img src="docs/images/twenty-called-nineteen-answered.jpg" alt="『Twenty Called, Nineteen Answered』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3">『Twenty Called, Nineteen Answered』</a></b><br>フィドル、撥弦楽器、ハンドドラムのバトルフォーク、4:22<br><sub><a href="examples/twenty-called-nineteen-answered">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="『While the Ink Is Still Wet』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">『While the Ink Is Still Wet』</a></b><br>二胡が歌う中国風の無言歌、4:20<br><sub><a href="examples/while-the-ink-is-still-wet">作り方</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/blob/main/README.ja.md#試聴">サビのピアノ版</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3"><img src="docs/images/nettlewing.jpg" alt="『Nettlewing』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3">『Nettlewing』</a></b><br>コンサートピアノと弦楽のドラムンベース、3:52<br><sub><a href="examples/nettlewing">作り方</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3"><img src="docs/images/whale-on-a-pin.jpg" alt="『Whale on a Pin』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3">『Whale on a Pin』</a></b><br>ピアノソロ、両手のために編曲したダークなロック、4:10<br><sub><a href="examples/whale-on-a-pin">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3"><img src="docs/images/homeward-by-squid-light.jpg" alt="『Homeward by Squid-Light』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3">『Homeward by Squid-Light』</a></b><br>ピアノソロ、アニメソングのピアノアレンジ風のゆるやかなバラード、4:56<br><sub><a href="examples/homeward-by-squid-light">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3"><img src="docs/images/the-dandelion-strikes-twelve.jpg" alt="『The Dandelion Strikes Twelve』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3">『The Dandelion Strikes Twelve』</a></b><br>ピアノソロ、変奏つきの演奏会用ワルツ、5:25<br><sub><a href="examples/the-dandelion-strikes-twelve">作り方</a></sub></td>
</tr>
</table>

楽曲と録音は CC0 です。以前の 9 曲（Claude Opus 5.5）はリリース [examples-6](https://github.com/owoevan-dev/music-skill/releases/tag/examples-6) にあります。[Before and after](examples/before-after) では、短い曲の音を一つだけ変えて、レンダリング結果のどこが一緒に変わったかを示しています。

## どのモデルを使うか

音はすべてエージェントが書くので、モデルがとても重要です。Claude Opus か Sonnet をおすすめします。同じ依頼で作った曲を比べたところ、メンテナーは GPT-6.3 Astra（Codex CLI 経由）の曲よりも、Claude のモデルの曲のほうを気に入りました。これは一人の聴き手の判断で、ベンチマークではありません。スキル自体はどのモデルでも同じように動きます。自分で比べたい場合は、リリース [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5) に、0.7.0 で 6 つのモデルが 1 曲ずつ作った例があります。

## クイックスタート

1. スキルを入れます。Claude Code では：

   ```
   /plugin marketplace add owoevan-dev/music-skill
   /plugin install music-skill@music-skill
   ```

   Codex CLI では `codex plugin marketplace add owoevan-dev/music-skill` のあと `codex plugin add music-skill@music-skill`。ほかのエージェントでは `npx skills add owoevan-dev/music-skill`。
2. レンダリング用のツールと音源のセットアップをエージェントに頼みます。[インストール](#install)にあるコマンドを実行してくれます。音源をすべて入れる場合、ダウンロードは約 4 GB で、私たちのテスト環境では、そのあと約 5 分で終わりました。
3. ふだんの言葉で曲を頼みます。

   > RPG の町のテーマを 1 分のループで書いて。リコーダーとハープに、やわらかい弦を添えて。

### どのくらいかかるか

どれだけ手をかけるかは、ふだんの言葉で伝えれば十分です（[それぞれの進め方](skills/music-production/SKILL.md#how-much-work)）：

| 伝え方 | できるもの | 時間の目安（実測） |
|---|---|---|
| 「急ぎで」「数分で」「まずはざっくり聴きたい」 | 短い曲（長さの指定がなければ約 1 分）を一気に書き、チェックしてから一度レンダリングします。やり直すのは不具合があるときだけです | 5～10 分 |
| 特に指定なし | 手順を追って書き、手直しを 1～2 回 | 10～30 分 |
| 「じっくり」「しっかり仕上げて」、または手直しの回数 | 直すところがなくなるまで、または指定の回数だけ手直しします | 手直しの回数と曲の規模しだい。10 回手直しした曲では 83 分かかりました（max effort） |

最初の版はレンダリングが終わりしだい聴けます。急ぎの曲は手直しを省くぶん仕上がりが粗くなりますが、あとから続きを頼めます。表の上 2 行の時間は Claude Opus 5.6（high effort）での実測です。急ぎの曲を一つ、同じ依頼のまま max で試したところ、2.3 倍かかりました。どの時間も、ほかの作業で負荷のかかった PC で測ったものなので、単独で動かせばずっと速く終わるかもしれません。

いつも同じ進め方にしたいときは、「これからは、特に言わなければ急ぎで」のように一度だけ伝えてください。エージェントが毎回読むファイル（Claude Code は `~/.claude/CLAUDE.md`、Codex は `~/.codex/AGENTS.md`）に一行書き足すので、エージェントごとに一度ずつ伝える必要があります。曲ごとに別の指定をすれば、そちらが優先されます。

> **ピアノソロにしたいですか？** [piano-paraphrase](https://github.com/owoevan-dev/piano-paraphrase/blob/main/README.ja.md) は、曲全体を両手のためのピアノ譜に編曲し、指使いも付けます。難しさ、華やかさ、自由度、起伏を、それぞれ 1 から 5 で決められます。まだ実験段階です。

## 楽器を増やす

[instrument-library](https://github.com/owoevan-dev/instrument-library) は、music-skill に追加できる無料（CC0）の楽器ライブラリです。ぜんまい仕掛け、古い木、深海、水晶といった空想の世界の楽器と、スチール弦ギターやウクレレなど実在の楽器を手本にした擬態楽器があり、今も増え続けています。大半の楽器は実在の楽器の測定データを参考にモデリングし直したもので、素材は AI が生成した音から選んでいます。

## しくみ

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.ja-dark.svg">
    <img src="docs/images/pipeline.ja.svg" alt="書く、チェック、演奏、レンダリング、ミックス、計測" width="900">
  </picture>
</p>

1. **書く**：エージェントはまず依頼の内容をはっきりさせます。次に 12 個の単語をランダムに選び、依頼と結びつけて一つの場面や物語にまとめます。依頼にないことはそこから決めるので、同じ依頼で 2 回作っても似た曲になりにくくなります。単語は自分で指定することも、使わないこともできます。そのあと計画を立ててから、音符を書きます。ピアノ、オーケストラ、ロック、ジャズ、エレクトロニック、lo-fi、ゲーム音楽、アニメ音楽の作曲ガイドがあります。1 曲は最長 30 分、最大 64 パートで、途中で拍子やテンポも変えられます。
2. **チェックする**：`review` が譜面を計画と照らし合わせ、各サンプル音源の音域に収まっているかも確かめて、耳障りな音程、平行 5 度・8 度、計画と合わないところを質問します。エージェントは譜面を直すか、残す理由を書いて答えます。答えの出ていない質問があれば、曲を渡すときに伝えます。
3. **演奏する**：奏者ごとにタイミングと強弱がわずかに揺れ、和音の各音も少しずつずれて鳴ります。メロディにはレガート、ギターにはチョーキングが使えて、ピアノは和声に合わせてペダルを踏み替えます。
4. **レンダリングする**：パートを鳴らすのは、32 のサンプル音源（ピアノ、オーケストラ、バンド、世界の楽器……）、内蔵のシンセサイザーとドラムマシン、そして Surge Synth Team が開発する Surge XT と 3,008 のプリセットです。
5. **ミックスとマスタリング**：バス、リバーブ、サイドチェインによるダッキング、テンポ同期ディレイ、フィルタースイープ、Surge XT のエフェクトと、そこに含まれる 75 種類の Airwindows アルゴリズムが使えます。最後に、設定した目標ラウドネスに合わせてマスタリングします。
6. **計測する**：`analyze` がセクションごとのラウドネス、スペクトル、ステレオイメージを測り、`compare` が前の版からどこが変わったかを示します。手直しのたびに、同じようにチェック、レンダリング、計測、比較を行います。

音を一つ変えても、合成し直すのはたいていそのパートだけで、ほかのパートはキャッシュを使います。

ゲーム用の曲はループにできます。ループポイントは Godot と RPG Maker が読める形式で WAV と Ogg に書き込みます。いくつかのレイヤーに分けて、ゲームの緊張感に合わせて音を重ねていくこともできます。リミックス用には、足し合わせると元のミックスになるバスと、リバーブやディレイのリターンがあります。完成した曲はピアノロールの動画にもできます。

同じエージェントが動画の編集やゲーム作りもしているなら、各シーンの長さ、カットの位置、ステージのループの仕方はもう分かっています。それに合わせて曲を書き、編集が変わったら、影響のある小節だけを書き直せます。

## 自分で拡張する

- **プラグイン**：スタイルパック、シンセサイザーや Surge XT のプリセット、音源のダウンロード用レシピ、楽器編成、リズムパターン、処理ツールは、どれもプラグインにできます。自分の GitHub リポジトリに置けば、ほかの人はコマンド一つで入れられます。プラグインはプログラムを実行することもでき、レンダリング結果を動画にしたり、作曲を手伝ったり、譜面のチェック項目を増やしたり、新しい楽器やエフェクトを加えたりできます。作り方は [plugins.md](skills/music-production/references/plugins.md) にあり、[テンプレート](skills/music-production/references/plugin-example/)もあります。完成した例は、デモ用プロジェクトの [chuuni-titles](https://github.com/owoevan-dev/chuuni-titles) を参考にしてください。曲に中二病全開の題名をもうひとつ付けるプラグインです。
- **VST3**（動作確認はいまのところ Windows のみ）：手持ちの VST3 シンセサイザーやエフェクトをつないで試せます。シンセサイザーなら、エージェントはまず、鳴らない音がないか、1 オクターブずれていないか、ピッチベンドの幅が合っているかを測ります。[setup.md](skills/music-production/references/setup.md#vst3-instruments) を参照してください。
- **音源と録音**：無料で公開されている SFZ 形式のピアノやオーケストラ音源の多くは、sfizz でそのまま鳴らせます（[setup.md](skills/music-production/references/setup.md#sfz-instruments-sfizz)）。SF2 音源を加えることも、自分の録音を楽器にすることも、録音や効果音を曲の中に置くこともできます。加えたものは元のライセンスのままなので、作品を公開する前に確認してください。

スキルはエージェントに、あなたの指示があるときだけプラグインを入れたり有効にしたりするよう求めています。バージョンは固定され、各ファイルはハッシュで照合されます。プログラムを実行するプラグインは初期状態でオフになっていて、`--code` を付けて有効にするまで動きません。有効にしたプラグインはあなた自身の権限で動き、サンドボックスはないので、信頼できる作者のプラグインだけを入れてください。このプロジェクトは、ほかの人が作ったプラグインの審査もホスティングもせず、推薦もしません。作者は Discussions の [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) カテゴリーで自由に紹介できます。プラグインを使わない曲は、何をインストールしていても同じようにレンダリングされます。

> **余談**：メンテナーはもともと 0.6〜0.8 あたりで 1.0 にするつもりでしたが、どのバージョンも仕上がる前に新しいアイデアが出てきて、気づけば 0.20 になっていました。自作プラグインに対応したのも同じ理由です。メンテナーにはまだたくさんのアイデアがあり、すべてを music-skill に詰め込むと 0.30 を超えるまで続き、しかも重くなりすぎてしまいます。そこで、あとから別々に作れるよう、拡張の余地を先に用意しました。興味があれば、好きなプラグインをぜひ作ってみてください。music-skill がより安定するにつれて、受け付ける Pull Request の範囲も少しずつ広げていきます（現在の範囲は [CONTRIBUTING.md](CONTRIBUTING.md) にあります）。

## 詳しく

<a id="install"></a>

<details>
<summary><b>インストール</b></summary>

**動作する場所。** 自分のコンピューター上で、コマンドを実行できるエージェントから使います。Claude Code と Codex で動作を確認しています。セットアップには一度だけインターネット接続が必要で、そのフォルダーは以後のセッションのために残ります。サイズは約 1 GB から、すべての音源を入れた場合の約 15 GB までです。claude.ai のチャットと Cowork では確認していません。オフラインのサンドボックスや、会話ごとにリセットされるサンドボックスでは、セットアップを保持できません。

**スキル本体。** 入れるコマンドは[クイックスタート](#クイックスタート)にあります。`skills/music-production` をエージェントのスキルフォルダーにコピーしても使えます。更新の方法：

- Claude Code：`/plugin` の Installed タブで開いて **Update now** を選ぶか、シェルで `claude plugin update music-skill@music-skill` を実行します。サードパーティのマーケットプレイスは、Marketplaces タブでオンにしない限り自動では更新されません。
- Codex CLI：`codex plugin marketplace upgrade music-skill` のあと、もう一度 `codex plugin add music-skill@music-skill` を実行します。
- `npx skills` で入れた場合：`npx skills update`。

**レンダリング用ツール。** マシンごとに一度だけ入れれば済み、エージェントに任せられます。コマンド中の `<folder>` は自分で選ぶフォルダーで、スキルのフォルダーの外に置きます。入れたものはそこに残ります。以後のセッションが設定ファイルを探すのは `~/.music-skill/` と `MUSIC_SKILL_CONFIG` が指す場所だけです。設定方法は [setup.md](skills/music-production/references/setup.md#where-later-sessions-find-the-configuration) にあります。

Python 3.10 以降と NumPy が必要です（Debian と Ubuntu では先に `sudo apt install python3-venv`）。

```
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
```

ピアノロールの動画と画像には、別途 Pillow が必要です：`python -m pip install pillow`。

Windows x64 では、固定バージョンの FluidSynth と FFmpeg のポータブル版、Surge XT とそのエフェクト、それらを動かすプラグインホスト（合わせて約 55 MB）、そして 3,008 のプリセット（約 217 MB）をダウンロードします。`--no-surge-catalog` を付けるとプリセットは 50 個だけになり、`--no-surge` を付けると Surge 全体を省きます。

```
python skills/music-production/scripts/bootstrap.py --runtime <folder>/.runtime --config <folder>/local-config.json
```

Linux（Ubuntu 24.04、Debian 13 以降）と macOS では、システムのパッケージを使います。Surge XT とそのプリセットは Windows と同じく自動でダウンロードします（Linux は x86-64 のみ）。

```
sudo apt install fluidsynth ffmpeg libarchive-tools        # macOS: brew install fluid-synth ffmpeg
python skills/music-production/scripts/bootstrap.py --system --runtime <folder>/.runtime --config <folder>/local-config.json
```

macOS の Homebrew 版 `ffmpeg` は、ゲーム用ループの Ogg 版を書き出せません。必要なら `brew install ffmpeg-full` を実行し、bootstrap に `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"` を加えてください。

続いて音源を入れます。32 種すべてでダウンロードは約 4 GB、インストール後は約 10 GB です。`--delete-sources` を付けない限りダウンロードしたファイルは runtime フォルダーに残るので、約 14 GB の空きを用意してください。一部だけでよければ、`--only orchestra`、`band`、`world`、`examples`（サンプル曲で使う音源）でグループごとに、または音源名（`--only vcsl,rusty`）で個別に入れられます。入っていない音源を使うプロジェクトは、それを入れるコマンドを示して止まります。`--tier lite` を付けると、容量を抑えた非可逆圧縮の軽量版が入り、すべてでダウンロードは約 1.7 GB、インストール後は約 1.2 GB です（Linux と macOS では、6 種が通常版のままになることがあります）。ほかのオプションは [setup.md](skills/music-production/references/setup.md) にあります。

```
python skills/music-production/scripts/fetch_soundbanks.py --config <folder>/local-config.json --runtime <folder>/.runtime --output <folder>/local-config.studio.json
```

セットアップがダウンロードするツールと音源は、すべて配布元またはこのプロジェクトのリリースから取得し、固定したハッシュ値と照合します。

**実行するもの・取得するもの・送信するもの**：スキルが実行するのは Python スクリプト、FluidSynth、FFmpeg、インストールされていれば Surge XT で、すべてお使いのコンピューター上で動き、レンダリングはオフラインです。あなたが追加した場合は、設定ファイルで指定した VST3 プラグインと `sfizz_render`、コードの実行を有効にした music-skill のプラグイン（`plugin enable --code`）のコード（コマンドと、0.18 からは関数、レビューの質問、楽器、エフェクト）も実行し、それらはあなたの権限で動きます。

スキル自身のダウンローダーが取得するのは、ツールと音源を github.com と GitHub のダウンロード用ホスト（api.github.com、raw.githubusercontent.com、objects.githubusercontent.com、release-assets.githubusercontent.com、プラグインのアーカイブがある codeload.github.com。スキルはエージェントに、`plugin add` と、信頼済みリストの項目を取得する `install` を、あなたの指示があるときだけ実行するよう求めています）から、Surge XT 用の pedalboard の wheel を PyPI のファイルホスト（files.pythonhosted.org）から、そして音源を元の録音からビルドするときだけアイオワ大学の theremin.music.uiowa.edu からだけで、ほかのホストへのリダイレクトは拒否します。唯一の例外はプラグインの音源で、`plugin fetch` があなたの指示があるときだけ、レシピが指定するホスト（作者自身のサイト）から取得し、そこから HTTPS で転送された先のホストもそのつど表示したうえで受け付けます。セットアップは pedalboard の wheel を固定したサイズと SHA-256 で照合し、そのファイルを pip にオフラインでインストールさせます。NumPy は pip を通して取得し、pip に別のパッケージインデックスを設定していなければ PyPI から入ります。

何も送信しません。テレメトリーもアカウントもアップロードもありません（[PRIVACY.md](PRIVACY.md)）。

</details>

<details>
<summary><b>使い方</b></summary>

エージェントにふだんの言葉で頼んでください。

> パズルゲームのタイトル画面用に、90 秒のインストを書いて。あたたかくて少し切ない感じで、ピアノとストリングス。

> TV サイズのアニメ OP 風の曲を作って。ギターバンドにピアノのメロディーで。

> ビジュアルノベルの悲しい場面に流すループ曲を書いて。柔らかいピアノとチェロで、文章を読む邪魔にならない静かさで。

> レースゲームの夜のドライブに合うシンセウェイヴの曲を作って。100 BPM、ゲートリバーブのスネア、グライドするリード。

> メロディーは、入れておいた VST3 シンセで弾いて。

> このスタイルパックを入れて、そのスタイルで 1 曲作って：`https://github.com/<作者>/<リポジトリ>@<完全なコミット ID>`

> ランダムな単語の代わりに、この言葉から始めて：灯台、フェリー、霜。

> 33 小節目のサビのメロディーが忙しすぎる。シンプルにして、もう一度レンダリングして。

> 前のバージョンから何が変わった？違いを聴かせて。

> MIDI とステムもちょうだい。

</details>

<details>
<summary><b>音源</b></summary>

| 楽器 | 音源 | ライセンス |
|---|---|---|
| ピアノと鍵盤 | Alexander Holm の [Salamander Grand Piano V3](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/)（16 段階の強さで録音された Yamaha C5。sfzinstruments プロジェクトの [FLAC 版](https://github.com/sfzinstruments/SalamanderGrandPiano) を、本プロジェクトで切り詰め、音量をそろえ、足音や物音が入っていた箇所を修復したもの）。VCSL（Versilian Studios）の Steinway B、Kawai のグランドピアノ、アップライトピアノ、チェンバロ、Yamaha TX81Z の FM 音色、パイプオルガン。Versilian Studios と Karoryfer Samples の Osiris Piano（サステインペダルを踏んだ状態と踏まない状態でそれぞれ録音） | CC0。Salamander：2022 年に作者がパブリックドメインと宣言、それ以前は [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| オーケストラ | VSCO 2 Community Edition（Versilian Studios）のストリングス（パート別、トレモロ、ピチカートを含む）、ブラス、トロンボーン、テューバ、コントラバス、木管、ピッコロ、グロッケンシュピール。VCSL のハープ、鍵盤打楽器、チューブラーベル、ティンパニ、オーケストラ打楽器。アイオワ大学電子音楽スタジオのホルン、バストロンボーン、クラリネット、フルート、ソロ弦楽器、打楽器 | CC0。アイオワ：用途を問わず制限なく使用可 |
| バンド | FreePats FSBS のエレキギター（ディストーション 2 種、クリーン 1 種、ピックアップ直録り 1 種）。Bass YR のピック弾きと指弾き（サンプル収録：Andrea Biasior）。Karoryfer Samples の Big Rusty Drums、5 弦ベース、ピチカートのコントラバス、アーチトップギター、バリトンサックス、テューバ。Karoryfer Lecolds と bigcat instruments のソロ・チェロ。アイオワ大学電子音楽スタジオのナイロン弦クラシックギター | CC0。アイオワ：用途を問わず制限なく使用可 |
| ソロと民族楽器 | VCSL のテナーサックス、サクセロ、リコーダー、オカリナ、ハーモニカ、フォークハープ、ダン・チャン、プサルテリウム、カリンバ、バラフォン、民族打楽器。二胡。テナー・スチールパン。歌声の「アー」 | CC0。スチールパン：Unlicense |
| シンセサイザー | 内蔵のシンセサイザーとドラムマシン。Surge XT とそのファクトリー・サードパーティのパッチ 3,008 個（うち 50 は測定で選んだもの）と Surge XT Effects（任意、標準でインストール） | 内蔵：MIT。Surge XT と Surge XT Effects：GPL-3.0-or-later、独立した GPL プログラムで実行 |
| その他の楽器 | MuseScore MS Basic | MIT |

セットアップで入れられる録音ベースの音源はすべて CC0、用途を問わず制限なく使えるもの（アイオワ大学の録音）、または作者がパブリックドメインとしたもの（Salamander のピアノとスチールパン）なので、それで作った音楽にクレジットは要らないと私たちは解釈しています。Surge XT と Surge XT Effects は GPL-3.0-or-later で、このプロジェクトの独立した GPL プログラムの中だけで動きます。`engine: surge` のパートと `mix.surge_fx` のチェーンでは `surge_host.py` と `surgefx_host.py` の中、VST3 プラグインとして設定した場合は、あなたが設定するすべての VST3 プラグインと同じく汎用ホスト `vst3_host.py` の中です。GPL が及ぶのはプログラム自体で、それが鳴らした音楽ではありません。MS Basic はほかのパートが代わりに使う General MIDI 音源で、ライセンスは MIT です。その表示は音源そのものの複製物や改変版に付けるもので、それで演奏した音楽にクレジットは要りません。出典と、各ライセンスについての私たちの解釈は [THIRD_PARTY.md](THIRD_PARTY.md) にあります。

</details>

<details>
<summary><b>よくある質問</b></summary>

**作った音楽を動画やゲーム、商用作品に使えますか？** 標準のセットアップで作った音楽なら使えます。music-skill にも、セットアップが入れる音源にも、クレジットは要りません。自分で追加した録音、楽器、プラグインについては、それぞれの利用条件を確かめ、求められているクレジットを添えてください。ほかの人のファイルやプリセットが入ったプロジェクトを共有するときは、共有してよいかを先に確かめてください。MS Basic で演奏した音楽に、その MIT ライセンスによる条件は付きません。FFmpeg、Surge XT、Surge XT Effects の GPL が及ぶのはプログラム自体で、それらで処理した音楽ではありません。エージェントが書いた音楽にあなたの著作権が生じるかどうかは、お住まいの国の法律と、あなたがどこまで手を加えたかによります。

**どのエージェントで使えますか？** Agent Skills を読み込めて Python を実行でき、自分で音符を書くエージェントなら使えます。Claude Code と Codex CLI にはプラグインとして、ほかのエージェントには `npx skills` でインストールできます。

**インターネットや GPU は必要ですか？** GPU は要りません。インターネットが要るのは、セットアップのときと、あとからプラグインや音源のダウンロードを頼んだときだけです。レンダリングは CPU を使い、オフラインでできます。スキルがプロジェクトファイルを外に送ることはありません。エージェントは読んだ内容を自分のモデルに送ります。また、コードの実行を有効にしたプラグインや、自分で追加した VST3 プラグインは独立したプログラムなので、自分で通信することがあります。

**どうやってテストしていますか？** `selfcheck.py` には 367 項目のチェック（レンダリング用の設定がなければ 282 項目）があり、MIDI の往復変換やアーカイブの安全性から、実際のレンダリングまで含みます。たとえばテスト用の曲で音を一つ変えると、合成し直すのは一つのパートだけです。`compare` で違いが出るのも、影響を受けたファイルの、その音から先だけです。BS.1770 の基準音を測ると、ラウドネスは −3.01 LUFS になります。CI は、レンダリングも含めたこれらのチェックを Ubuntu、macOS、Windows で実行しています。ここで試しているのはソフトウェアです。音楽の出来については、上の 6 曲がこのリポジトリで示せるいちばんの証拠です。

</details>

<details>
<summary><b>できないこと</b></summary>

- エージェントには音が聞こえません。スキルはエージェントに、聴いたと言わないよう求めています。
- VST3 の動作を確認しているのは、いまのところ Windows だけです。プラグインのウィンドウを開かない場合、エージェントはパラメーターを 1 つずつ設定するしかなく、結果も聞けません。特定の音にしたいときは、プラグインのプリセットを使うか、ご自身でウィンドウを開いて調整してください。プラグインのテンポ同期エフェクトは、曲のテンポには追従しません。
- sfizz を信頼済みリストから入れられるのは Windows 版だけです。Linux と macOS では `sfizz_render` を自分で入れ、`studio.py add-tool sfizz` で指定してください。
- 音の上限は無料の音源で決まります。YR ベースはベロシティが 1 層だけ、弦楽器は立ち上がりが遅め、マリンバ、シロフォン、ピッコロはサンプルがまばらで、サンプリングのギターのチョーキングはサンプル全体の音程を変えるだけです。
- スチール弦のアコースティックギター、合唱、二胡とダン・チャン以外の東アジアの楽器の音源はまだありません。こうしたパートは MS Basic のまばらな General MIDI の音か、自分で加えた音になります。
- Surge XT のオシレーターは毎回ランダムな位相から始まるので、同じ Surge のパートでも合成のたびにわずかに違います。Surge XT の一部のエフェクト（Tape など）や、一部の VST3 プラグインと music-skill プラグインも、毎回違う出力になります。レンダーキャッシュは入力が変わるまで 1 回分の結果を保持します。それ以外は、同じコンピューターなら毎回まったく同じ音にレンダリングされます。
- シンセやエフェクトを多く使う長い曲はメモリを多く使います。メモリが足りないときはレンダラーが同時に処理するパートを自動で減らします。`--jobs` で指定することもできます。
- Linux と macOS ではシステムの FluidSynth と FFmpeg を使うため、Windows の固定版とわずかに違うサンプルになることがあります。

</details>

## ドキュメント

- [SKILL.md](skills/music-production/SKILL.md)：エージェントがたどる手順と、主なコマンド
- [ガイド](skills/music-production/references)：作曲、演奏、ミックスと、ジャンル別のガイド
- [schema.md](skills/music-production/references/schema.md)：プロジェクトファイルの形式
- [plugins.md](skills/music-production/references/plugins.md)：プラグインの入れ方、使い方、作り方
- [setup.md](skills/music-production/references/setup.md)：Windows、Linux、macOS へのインストール、VST3、SFZ、信頼済みリスト
- [sources-and-rights.md](skills/music-production/references/sources-and-rights.md)：外部の譜面、MIDI、サンプルを使うとき
- [CHANGELOG.md](CHANGELOG.md)：バージョンごとの変更点

いずれも英語で書かれています。

## コントリビュート

不具合の報告、試聴しての感想、音源の提案は [Issues](https://github.com/owoevan-dev/music-skill/issues) で歓迎しています。使い方の質問やアイデアは [Discussions](https://github.com/owoevan-dev/music-skill/discussions) へどうぞ。このスキルで作った曲やプラグインもそこで共有できます。ドキュメントと翻訳への Pull Request も歓迎します。いま受け付けている範囲と進め方は [CONTRIBUTING.md](CONTRIBUTING.md) にあります。

## 謝辞

music-skill の音は、多くの人が公開してくれた成果に支えられています。Claes Johanson、Surge Synth Team、Surge XT のプリセットを作ったすべての方々、Salamander ピアノを録音した Alexander Holm とその FLAC 版を作った kinwie、録音を提供している Versilian Studios、Ivy Audio、Karoryfer Samples、FreePats、Andrea Biasior、Jeff Learman、アイオワ大学電子音楽スタジオ、sfzinstruments プロジェクト、Karoryfer x bigcat のチェロ音源を共同制作した bigcat instruments、MS Basic の元になったサウンドフォントを作った Frank Wen、Michael Cowgill、S. Christian Collins、Airwindows を書いた Chris Johnson、そして FluidSynth、FFmpeg、NumPy、pedalboard、MuseScore の開発者の皆さんに感謝します。全体の一覧と出典、ライセンスは [THIRD_PARTY.md](THIRD_PARTY.md) にあります。ここに名前があることは、このプロジェクトへの参加や推奨を意味しません。

## ライセンス

このプロジェクト自身のコードとドキュメントは、後に挙げる三つのプラグインホストを除き [MIT](LICENSE) です。サードパーティのデータ、その測定値、引用した抜粋はそれぞれの条件のままで、[THIRD_PARTY.md](THIRD_PARTY.md) にまとめています。サンプル曲の録音と楽曲は [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) でパブリックドメインに提供しています。サードパーティのツールと音源はそれぞれのライセンスのままで、このリポジトリには含めていません。ツールと標準の音源 MS Basic は配布元から、追加で入れる 32 の音源は通常このプロジェクトのリリースからダウンロードします（26 は配布元のサンプルから構築したもの、6 は FreePats のファイルをそのまま詰め直したもの）。`skills/music-production/scripts/surge_host.py` と `surgefx_host.py` は、動かす Surge XT、Surge XT Effects と同じ GPL-3.0-or-later で、あなたが設定した VST3 プラグインを動かす汎用ホスト `vst3_host.py` も同じです（それらを読み込む pedalboard は GPL-3.0）。サンプル曲の図はそれぞれのプロジェクトファイルからコードで描いたもので（図の文字は Noto Sans TC、SIL Open Font License）、ロゴの文字は Noto Serif TC（SIL Open Font License）をアウトライン化したものです。VST は Steinberg Media Technologies GmbH の登録商標です。
