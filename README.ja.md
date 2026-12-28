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

かんたんに言うと、music-skill は [Agent Skill](https://agentskills.io) として入れるものですが、中身は AI エージェントが動かす一揃いの音楽制作システムです。譜面を書き、チェックし、演奏し、レンダリングし、ミックスとマスタリングまで、最後まで仕上げます。

音はすべてエージェントが書き、音声生成モデルは一切使いません。そのため手に入るのは MP3 だけではありません。WAV、MIDI、パートごとのステム、そしてプロジェクトファイル一式です。気に入らない音があれば、その音だけを直して、もう一度レンダリングすれば済みます。

https://github.com/user-attachments/assets/a9705e16-6e01-4dbc-8bc5-117e2d6fb41f

## これは何で、何ではないか

| これは | これではない |
|---|---|
| 依頼からマスターまでの完全な制作工程 | 一文を入れるとそのまま音声を生成するツール |
| どの音でも直せるプロジェクトファイルと、MIDI、ステム | 歌ったり歌詞を書いたりするツール（いまは器楽のみ） |
| 曲ごとの譜面レビューとミックスの計測、ソフトウェア自体の 350 項目を超える自動テスト | 「いい曲です」と言ってくれるもの：いいかどうかは人が聴いて決めます |
| プラグイン、VST3、SFZ で拡張できるプラットフォーム | 内蔵の音しか使えない閉じたツール |

## できること

- **作曲**：ピアノ、オーケストラ、ロック、ジャズ、エレクトロニック、lo-fi、ゲーム音楽、アニメ音楽のそれぞれに書き方のガイドがあります。最長 30 分、64 パートまで、拍子やテンポの変化にも対応します。どの曲も無作為に引いた 12 の単語から始まり、エージェントがそれを依頼と一つの場面に結びつけ、依頼で決めていないことはその場面が決めます。そのため同じ依頼から作った 2 曲も似にくくなります。自分で単語を渡すことも、単語なしにすることもできます。
- **音色**：32 の音源（ピアノ、オーケストラ、バンド、世界の楽器……）、内蔵のシンセとドラムマシン、そして Surge Synth Team が開発する Surge XT と 3,008 のプリセット。0.14 からは、自分の VST3 インストゥルメントやエフェクト、SFZ 音源もそのまま使えます。0.18 からは、自分の録音や効果音を曲の中に置くこともできます。
- **演奏**：機械のような杓子定規なリズムではありません。奏者ごとにタイミングと音量がゆるやかに揺れ、和音の音は同時には鳴らず、メロディはレガートで、ギターはチョーキングで弾けます。
- **ミックスとマスタリング**：バス、リバーブ、サイドチェイン、テンポに合わせたディレイ、フィルタースイープ、Surge XT のエフェクトとその中の 75 の Airwindows アルゴリズムが使え、最後は設定した目標ラウドネスに向けてマスタリングします。
- **チェック**：`review` は譜面の問題（耳障りな音程、平行 5 度・8 度、計画と合わないところ）を尋ね、`analyze` はラウドネスとスペクトルを測り、`compare` は 2 つの版のどこが変わったかを示します。
- **出力**：MP3、WAV、FLAC、MIDI、ステム。ゲーム用のループ（ループポイントはファイルに書き込みます）。ピアノロールの動画も作れます。

## 自分で拡張する（0.14 の新機能）

このバージョンから、music-skill は決まった道具の集まりではなく、育てていけるプラットフォームになりました。

- **プラグインを作る**：スタイルパック、シンセや Surge XT のプリセット、音源のダウンロード用レシピ、楽器編成、リズムパターン、処理ツールはどれもプラグインにでき、自分の GitHub リポジトリに置けば、ほかの人はコマンド 1 つで入れられます。さらに、プログラムを実行するプラグインも作れます。たとえばレンダリング結果を動画にするコマンドのほか、0.18 からは、音符を書くのを助ける関数、譜面レビューで独自に出す質問、楽器やエフェクトも作れます。作り方は [plugins.md](skills/music-production/references/plugins.md)、テンプレートは [plugin-example](skills/music-production/references/plugin-example/) にあります。完成した例は、デモ用プロジェクトの [chuuni-titles](https://github.com/owoevan-dev/chuuni-titles) を参考にしてください。曲に中二病全開の題名をもうひとつ付けるプラグインです。
- **自分の VST3 をつなぐ**（いまのところ Windows でのみ実地テスト済み）：手持ちのシンセやエフェクトを使えます。エージェントには音が聞こえないので、まず互換性チェックを行い、鳴らない音がないか、1 オクターブずれていないか、ピッチベンドの幅が合っているかを測ってから、`review` に渡します。[setup.md](skills/music-production/references/setup.md#vst3-instruments) を参照してください。
- **SFZ 音源**：無料の SFZ ピアノやオーケストラ音源はたくさんあり、sfizz でそのまま演奏できます。[setup.md](skills/music-production/references/setup.md#sfz-instruments-sfizz) を参照してください。

安全面にも配慮しています。スキルはエージェントに、あなたの指示があるときだけプラグインを入れたり有効にしたりするよう求めています。バージョンは固定され、各ファイルはハッシュで照合されます。プログラムを実行するプラグインは初期状態でオフになっていて、`--code` を付けて有効にするまで動きません。有効にしたプラグインはあなた自身の権限で動き、サンドボックスはないので、信頼できる作者のプラグインだけを入れてください。

プラグインのインターフェース（バージョン 1）はスキルとともに変わります。何が変わり、プラグインの作者が何を直せばよいかは、そのつど[変更履歴](CHANGELOG.md)に書きます。プラグインを使わない曲は、何をインストールしていても同じようにレンダリングされます。

> **余談**：メンテナーはもともと 0.6〜0.8 あたりで 1.0 にするつもりでしたが、どのバージョンも仕上がる前に新しいアイデアが出てきて、気づけば 0.20 になっていました。自作プラグインに対応したのも同じ理由です。メンテナーにはまだたくさんのアイデアがあり、すべてを music-skill に詰め込むと 0.30 を超えるまで続き、しかも重くなりすぎてしまいます。そこで、あとから別々に作れるよう、拡張の余地を先に用意しました。興味があれば、好きなプラグインをぜひ作ってみてください。music-skill がより安定するにつれて、受け付ける Pull Request の範囲も少しずつ広げていきます（現在の範囲は [CONTRIBUTING.md](CONTRIBUTING.md) にあります）。

## モデルが大切です

音はすべてエージェントが書くので、モデルがとても重要です。Claude Opus か Sonnet をおすすめします。下の例はすべて Claude Opus 5.6 が作りました。同じ依頼で比べると、メンテナーは Codex CLI 経由の GPT-6.3 Astra より Claude のモデルの曲を好みました。これは一人の聴き手の判断で、ベンチマークではありません。スキル自体はどのモデルでも同じように動きます。自分で比べたい場合は、リリース [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5) に、0.7.0 で 6 つのモデルが 1 曲ずつ作った例があり、そのまま聴けます。

## 試聴

Claude Opus 5.6 が xhigh または max effort で、0.17.0 を使って作った 18 曲から、メンテナーが選んだ 6 曲です。どれも一つの依頼から一回の実行で作りました。依頼文はスタイル、楽器、おおまかな構成（ピアノソロの 3 曲では各部分の内容まで）を指定し、メンテナーのこれまでの好みも伝え、数回の手直しを求めています。曲名と依頼文が決めていない部分はエージェントが決め、すべての音を書き、レビューと手直しまで自分で行いました。作曲中に音楽について意見した人はおらず、書かれた音符に人の手は入っていません。録音は 0.18.0 でレンダリングし直したもので、以前のピアノで弾いていたパートは、音量をほぼそのままに Salamander に替えています。各曲のページには、依頼の内容、引いた 12 の単語、エージェントがそこから作った場面を載せています。

<table>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3"><img src="docs/images/twenty-called-nineteen-answered.jpg" alt="『Twenty Called, Nineteen Answered』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3">『Twenty Called, Nineteen Answered』</a></b><br>フィドル、撥弦楽器、ハンドドラムのバトルフォーク、4:22<br><sub><a href="examples/twenty-called-nineteen-answered">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="『While the Ink Is Still Wet』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">『While the Ink Is Still Wet』</a></b><br>二胡が歌う中国風の無言歌、4:20<br><sub><a href="examples/while-the-ink-is-still-wet">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3"><img src="docs/images/nettlewing.jpg" alt="『Nettlewing』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3">『Nettlewing』</a></b><br>コンサートピアノと弦楽のドラムンベース、3:52<br><sub><a href="examples/nettlewing">作り方</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3"><img src="docs/images/whale-on-a-pin.jpg" alt="『Whale on a Pin』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3">『Whale on a Pin』</a></b><br>ピアノソロ、両手のために編曲したダークなロック、4:10<br><sub><a href="examples/whale-on-a-pin">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3"><img src="docs/images/homeward-by-squid-light.jpg" alt="『Homeward by Squid-Light』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3">『Homeward by Squid-Light』</a></b><br>ピアノソロ、アニメソングのピアノアレンジ風のゆるやかなバラード、4:56<br><sub><a href="examples/homeward-by-squid-light">作り方</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3"><img src="docs/images/the-dandelion-strikes-twelve.jpg" alt="『The Dandelion Strikes Twelve』のピアノロールの一場面"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3">『The Dandelion Strikes Twelve』</a></b><br>ピアノソロ、変奏つきの演奏会用ワルツ、5:25<br><sub><a href="examples/the-dandelion-strikes-twelve">作り方</a></sub></td>
</tr>
</table>

楽曲と録音は CC0 です。録音は MP3 ファイルで、リリース [examples-7](https://github.com/owoevan-dev/music-skill/releases/tag/examples-7) にあります。0.12.0 の 9 曲（Claude Opus 5.5）は [examples-6](https://github.com/owoevan-dev/music-skill/releases/tag/examples-6)、0.7.0 の 6 曲（モデルごとに 1 曲）は [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5) にあります。[Before and after](examples/before-after) は短い曲の音を一つ変え、レンダリングの中で一緒に変わったものを `compare` ですべて示します。そのパート、そのバス、リバーブの残響、マスターです。

## クイックスタート

1. スキルを入れます。Claude Code では：

   ```
   /plugin marketplace add owoevan-dev/music-skill
   /plugin install music-skill@music-skill
   ```

   Codex CLI では `codex plugin marketplace add owoevan-dev/music-skill` のあと `codex plugin add music-skill@music-skill`。ほかのエージェントでは `npx skills add owoevan-dev/music-skill`。
2. レンダリング用のツールと音源のセットアップをエージェントに頼みます。[インストール](#install)のコマンドを実行し、ダウンロードは約 4 GB、私たちのテスト環境ではそのあと約 5 分かかりました。
3. ふだんの言葉で曲を頼みます。

   > RPG の町のテーマを 1 分のループで書いて。リコーダーとハープに、やわらかい弦を添えて。

MP3 と WAV、MIDI、パートごとのステム、足し合わせるとミックスになるバスとリバーブのリターン、プロジェクトファイルが手に入ります。

### どのくらいかかるか

どれだけ手をかけるかは、ふだんの言葉で伝えれば十分です（[それぞれの進め方](skills/music-production/SKILL.md#how-much-work)）：

| 伝え方 | できるもの | 私たちの実測 |
|---|---|---|
| 「急ぎで」「数分で」「まずはざっくり聴きたい」 | 短い曲（長さの指定がなければ約 1 分）を一気に書きます。楽譜を確認してからレンダリングし、やり直すのは不具合があるときだけです | 5～10 分 |
| 特に指定なし | 手順を追って書き、見直しを 1～2 回 | 10～30 分 |
| 「じっくり」「しっかり仕上げて」、または見直しの回数 | 直すところがなくなるまで、または指定の回数だけ見直します | 数時間（以前、何度も見直した曲） |

最初の版はレンダリングが終わりしだい聴けます。急ぎで作った曲は修正の回を重ねないぶん粗くなりますが、あとから続きを頼めます。上の二つの時間は、Claude Opus 5.6（high effort）を 1 台の PC で動かしたときの実測です。effort の設定で時間は大きく変わり、同じ依頼でも max では 2.3 倍かかりました。

いつも同じ進め方にしたいときは、「これからは、特に言わなければ急ぎで」のように一度だけ伝えてください。エージェントが毎回読むファイル（Claude Code は `~/.claude/CLAUDE.md`、Codex は `~/.codex/AGENTS.md`）に一行書き足すので、エージェントごとに一度ずつ伝える必要があります。曲ごとに別の指定をすれば、そちらが優先されます。

> **ゲームを作っていますか？** [sfx-skill](https://github.com/owoevan-dev/sfx-skill) は同じやり方で効果音をデザインします。どの音も編集できるレイヤーでできていて、音声生成モデルは使わず、Godot、Unity、Unreal、Roblox、Web 向けに書き出せます。

## 生成すればいいのでは？

| | テキストから音楽を作るモデル | music-skill |
|---|---|---|
| 音を一つ変える | 曲全体か一部分を生成し直す | その音を書き換える。影響のないパートはキャッシュを使える |
| 手に入るもの | 音声ファイル | 音声、MIDI、パートごとのステム、プロジェクト |
| 音の出どころ | モデルの内部 | 録音された実在の楽器とシンセサイザー、それぞれライセンスを明記 |
| シーンやステージに合わせる | おおよそ | 小節単位：ループ位置、ヒットポイント、正確な長さ |
| 同じ曲をもう一度 | 新しいテイク | 同じコンピューターなら、同じプロジェクトから同じ音（Surge XT と、出力が毎回変わる VST3 プラグインや music-skill プラグインを除く） |

Claude などのエージェントがすでに動画を編集したりゲームを作ったりしているなら、音楽が何に合わせるべきかはもう分かっています。各シーンの長さ、カットの位置、ナレーションの入り、ステージのループの仕方です。その数字に合わせて書けます。見せ場の瞬間に盛り上がりの頂点を置き、ナレーションの下では音量を控え、ループをステージと同じ長さにする。編集が変われば、動いた小節だけを書き直します。

## モデルに MIDI を書かせるのとは何が違いますか？

MIDI ファイルには音符と演奏の指示が入っていますが、音そのものは入っていません。どう聞こえるかは、再生する楽器と設定しだいです。music-skill は音符から始めて、完成した録音まで仕上げます。

| | モデルが書いた MIDI ファイル | music-skill |
|---|---|---|
| 音 | それ自体には音がない：再生環境とその設定しだい | 録音された実在の楽器、Surge XT の音色、シンセサイザーからパートごとに選び、音声にレンダリング |
| 演奏 | モデルが書き込んだタイミング、ベロシティ、コントローラー | 奏者ごとのタイミング、強弱、スウィング、レガート、ベンド |
| ミックスとマスタリング | レンダリングされたミックスやマスターはない | バス、EQ、コンプレッサー、リバーブ、サイドチェイン、ディレイ。設定した目標ラウドネスに向けてマスタリング |
| 楽器との整合 | ファイルにチェックは付かない | 音符をサンプル音色のサンプルが割り当てられた鍵盤と照らして確認。数値のあるシンセサイザーの音色では、`review` が遅い立ち上がりと、持続音のパートでの早すぎる減衰を指摘できる |
| 書き方 | ファイルだけでは分からない | まず計画、それから質問に答える：`review` が譜面を計画と照らして質問し、エージェントが直すか判断を記録する |
| 手に入るもの | MIDI ファイル一つ | WAV、FLAC、MP3、パートごとのステム、プロジェクト、MIDI。ループする曲には、ループ位置を書き込み、余韻をループの頭に折り返した WAV |
| 音を一つ変える | ファイルを書き換える。聞こえ方は引き続き再生環境による | もう一度レンダリング：入力が変わらないパートはキャッシュの音声を再利用でき、`compare` が何が変わったかを示す |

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
2. **譜面をチェックする**：`review` はまず譜面から数えた三つの表（セクションごとに鳴るパート、コードが変わる頻度、メロディーのリズム）を示し、譜面を計画と照らし合わせて、食い違うところを尋ねます。パート同士で鳴り続ける短二度・短九度を一覧にし、書かれたコードから外れた音には経過音や掛留音などの非和声音の名前を付けて、順次進行で解決しないものを尋ねます。独立した声部間の連続五度・八度と、低すぎる音域の狭い音程も挙げます。どの質問にも識別子があり、それで始まる書面の判断がその質問への答えになります。最後まで残った質問は、納品のときに伝えます。
3. **演奏する**：演奏モデルが、人が弾くときに生まれるずれを加えます。奏者ごとのタイミングと音量のゆるやかな揺れ、少し後ろに置いたベース、フレーズの山なりの抑揚、そして同時には押されず同時には離されない和音。サンプリングのメロディーはレガートでつなぐことも、ベンドさせることもできます。新しい曲は、レンダリング時に既定の演奏でも弾かれます（どれも個別に切れます）。全パート共通のテンポの流れが、フレーズの終わり、各セクションの前、曲の終わりで少し遅くなり、持続音はふくらみ、ピアノは和声に合わせてペダルを踏んでメロディーを浮かび上がらせ、ギターの和音はストロークされ、ドラムのバックビートはわずかに後ろに置かれ、ハイハットとライドは一打ごとの強さが少しずつ変わります。何を適用したかはレンダリングの結果に記録されます。
4. **レンダリングする**：FluidSynth が、ライセンスの明確な SoundFont 音源で、サンプル音源のパートをそれぞれの楽器で鳴らします。エレクトロニックのパートは、内蔵のシンセサイザーとドラムマシン、または Surge XT シンセサイザーのプリセットで鳴らします。エレキギターとベースは弦ごとに弾き分けられ、パームミュートやデッドノートも書けます。ギター用 5 種類とベース用 1 種類のアンプ音色を通して鳴らせます。リストにある 19 のプリセットで持続する独奏パートは、「固有の楽器」（`character`）を求めることもできます。録音の各音を倍音とノイズのモデルから作り直し、各音のアタックは録音のまま残します。目的を書いたうえでのメイクオーバー（makeover）も選べます。どちらも既定では使いません。0.14 からは、自分の VST3 インストゥルメントや、sfizz による SFZ 音源でも演奏できます。
5. **ミックスとマスタリング**：各パートはドラム、ベース、リズム、アンサンブル、メロディーのバスと、自動生成した四種類のリバーブを通り、マスター処理でプロジェクトの目標ラウドネス（新しい曲では、配信でよく使われる −14 LUFS）、トゥルーピーク −1 dBTP 以下に仕上がります。新しいミックス規則では、メロディーは書いた音量の近くに保たれます。オーケストラ曲では、奏者のすぐそばからホールの客席まで、どれくらい近くで聴こえるかを指定できます。各パートには EQ、コンプレッサー、ノイズゲート、エフェクト（Surge XT のリバーブ、コーラス、フランジャー、フェイザー、ロータリースピーカー、ディストーション、ディレイ、テープ、グラニュラー、リングモジュレーター、周波数シフター、それに内蔵の Airwindows の 75 種のアルゴリズムなど）を個別にかけられ、Surge XT のエフェクトをかけた後のパートは、エフェクトに入る前の音量に戻ります。最初のレンダリングの前に、エージェントはすべてのパートを確かめ、低音をどのパートが受け持つかを決めます。そのうえで各パートの処理を、役割とスタイルに合わせて一度だけ決めます。各ツールの働きと、そのスタイルについて公開された資料が記録している使い方をまとめたカタログ（`studio.py effects`）から選びます。オーケストラやオルガンの曲は、コンプレッサーを通さずに強弱の幅をそのまま残せます。エレクトロニックな曲には、サイドチェインのダッキング、テンポに合わせたディレイ、フィルタースイープ、クラブ向けの大音量マスターを加えられます。パートをステレオの中で動かすこともでき、各パートを頭のまわりの方向に置いたヘッドホン用のバージョンも書き出せます。0.14 からは、パートのエフェクトチェーンに自分の VST3 エフェクトも入れられます。
6. **計測する**：`analyze` は、セクションごとの音量、スペクトル、ステレオ感、メロディーが伴奏よりどれだけ前に出ているかを測り、マスターの音のバランスを、市販の録音について公表された測定値や、あなたが選んだ録音と比べます。数字は問題の場所を示すだけで、聴くことの代わりにはなりません。

音を一つ変えれば、そのパートを合成し直します。パートが依存するもの（自分の音符、演奏、ミックス、演奏されるテンポ、ダッキングで追う相手のパートなど）が何も変わっていなければ、DAW のフリーズしたトラックのように、キャッシュの処理済みステムをそのまま使います。既定の演奏を使う曲では、全パート共通のテンポの流れを動かす変更（メロディーの一音でも起こりえます）で、ほかのパートも合成し直します。レンダリングのたびに全パートからミックスし直すので、共有のリバーブとその残響、マスターも変更に追従します。修正は一回ごとに `round` を一つ実行します。譜面をチェックし、ドラフト（同じ音で、納品にだけ要るファイルを省いたもの）をレンダリングし、測定し、前の回と比べて、それぞれの短い要約を出します。`compare` は二つのレンダリングの違いを示します。どのパートを合成し直したか、どのステム、バス、リバーブのリターンが、どこでどれだけ変わったかです。

ゲーム用のプロジェクトはループにできます。レンダリング時に残響の尾をループの頭へ折り返し、Godot や RPG Maker が読む形式でループ位置を WAV と Ogg に書き込み、WAV には各セクションの頭にキューポイントも付けます。ループをいくつかのレイヤーに分けることもでき、すべてを重ねるとマスタリング前のミックスになるので、ゲームの盛り上がりに合わせて音を重ねていけます。

曲を見せたいときは、`studio.py video` がレンダリングをスクロールするピアノロールの動画にし、マスターを音声として付けます。音符は演奏されたとおりに並び、各パートは凡例に名前が出て、鳴っている間だけ明るくなります（大編成で入りきらない名前は「+N more」とまとめ、数だけを示します）。初期設定では 10 MB 以内（GitHub に動画を上げられる上限）に収めます。`studio.py still` はその一瞬を画像にします。

</details>

## 詳しく

<a id="install"></a>

<details>
<summary><b>インストール</b></summary>

**動作する場所。** 自分のコンピューター上でコマンドを実行できるエージェントを通して使います。Claude Code と Codex で動作を確認しています。セットアップには一度だけインターネット接続が必要で、そのフォルダーは以後のセッションのために残ります。サイズは約 1 GB から、すべての音源を入れた場合の約 15 GB までです。claude.ai のチャットと Cowork では確認していません。オフラインのサンドボックスや、会話ごとにリセットされるサンドボックスでは、セットアップを保持できません。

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

**レンダリング用ツール**（マシンごとに一度だけ。エージェントに任せられます）コマンド中の `<folder>` は自分で選ぶフォルダーで、スキル自体のフォルダーの外に置きます。セットアップの内容はそこに残ります。以後のセッションが設定ファイルを探すのは `~/.music-skill/` と `MUSIC_SKILL_CONFIG` が指す場所だけです。設定方法は [setup.md](skills/music-production/references/setup.md#where-later-sessions-find-the-configuration) にあります。

Python 3.10 以降と NumPy が必要です。Linux と macOS では仮想環境を使うと NumPy をシステムの Python から分けられ、下のコマンドも `python` で動きます（Debian と Ubuntu では先に `sudo apt install python3-venv`）。

```
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
```

ピアノロールの動画と画像には、別途 Pillow が必要です（セットアップでは入れません）：`python -m pip install pillow`。

Windows x64 では、固定バージョンの FluidSynth と FFmpeg のポータブル版に加え、Surge XT シンセサイザーと同じアーカイブに入っているそのエフェクト（Surge XT Effects）、それらを動かすプラグインホスト（約 55 MB）、その 3,008 個のパッチ（約 217 MB）をダウンロードします。`--no-surge-catalog` を付けると測定で選んだ基本の 50 個のパッチだけを入れ、`--no-surge` を付けると Surge 全体を省きます。

```
python skills/music-production/scripts/bootstrap.py --runtime <folder>/.runtime --config <folder>/local-config.json
```

Linux（Ubuntu 24.04、Debian 13 以降）と macOS では、システムのパッケージを使います。Surge XT とそのパッチは Windows と同じく自動でダウンロードします（Linux は x86-64 のみ）。

```
sudo apt install fluidsynth ffmpeg libarchive-tools        # macOS: brew install fluid-synth ffmpeg
python skills/music-production/scripts/bootstrap.py --system --runtime <folder>/.runtime --config <folder>/local-config.json
```

macOS の Homebrew 版 `ffmpeg` は、ゲーム用ループの Ogg 版（`loop.ogg`）を書き出せません。必要なら `brew install ffmpeg-full` を実行し、bootstrap に `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"` を加えてください。

続いて音源を入れます（このプロジェクトで構築したもの）。32 種すべてでダウンロードは約 4 GB、インストール後は約 10 GB です。`--delete-sources` を付けない限りダウンロードしたファイルは runtime フォルダーに残るので、約 14 GB の空きを用意してください。`--only orchestra`、`band`、`world`、`examples`（サンプル曲で使う音源）でグループごとに、または音源名（`--only vcsl,rusty`）で個別に入れられます。入っていない音源を使うプロジェクトは、それを入れるコマンドを示して止まります。`--from-source` を付けると、配布元のサンプルから自分で構築します。`--tier lite` を付けると、各音源の軽量版を代わりに入れます。サンプルを一つずつ Ogg Vorbis で SoundFont の中に収めたもので、32 種すべてでダウンロードは約 1.7 GB、インストール後は約 1.2 GB です。FreePats の 6 種の軽量版はインストール時にその場で変換します。Windows のセットアップが固定する FFmpeg ではロックされたハッシュと一致しますが、Linux や macOS のシステムの FFmpeg では一致しないことがあり、その場合はフル版のままになります（軽量版がロックと一致しない音源はすべて同じです）。容量を節約するための非可逆な複製なので、既定は今までどおりフル版です。

```
python skills/music-production/scripts/fetch_soundbanks.py --config <folder>/local-config.json --runtime <folder>/.runtime --output <folder>/local-config.studio.json
```

GPU もアカウントも音声モデルも要りません。セットアップがダウンロードするツールと音源は、すべて配布元またはこのプロジェクトのリリースから取得し、固定したハッシュ値と照合します。

**実行するもの・取得するもの・送信するもの**：スキルが実行するのは Python スクリプト、FluidSynth、FFmpeg、インストールされていれば Surge XT で、すべてお使いのコンピューター上で動き、レンダリングはオフラインです。あなたが追加した場合は、設定ファイルで指定した VST3 プラグインと `sfizz_render`、コードの実行を有効にした music-skill のプラグイン（`plugin enable --code`）のコード（コマンドと、0.18 からは関数、レビューの質問、楽器、エフェクト）も実行し、それらはあなたの権限で動きます。スキル自身のダウンローダーが取得するのは、ツールと音源を github.com と GitHub のダウンロード用ホスト（api.github.com、raw.githubusercontent.com、objects.githubusercontent.com、release-assets.githubusercontent.com、プラグインのアーカイブがある codeload.github.com。スキルはエージェントに、`plugin add` と、信頼済みリストの項目を取得する `install` を、あなたの指示があるときだけ実行するよう求めています）から、Surge XT 用の pedalboard の wheel を PyPI のファイルホスト（files.pythonhosted.org）から、そして音源を元の録音からビルドするときだけアイオワ大学の theremin.music.uiowa.edu からだけで、ほかのホストへのリダイレクトは拒否します。唯一の例外はプラグインの音源で、`plugin fetch` があなたの指示があるときだけ、レシピが指定するホスト（作者自身のサイト）から取得し、そこから HTTPS で転送された先のホストもそのつど表示したうえで受け付けます。セットアップは pedalboard の wheel を固定したサイズと SHA-256 で照合し、そのファイルを pip にオフラインでインストールさせます。NumPy は pip を通して取得し、pip に別のパッケージインデックスを設定していなければ PyPI から入ります。何も送信しません。テレメトリーもアカウントもアップロードもありません（[PRIVACY.md](PRIVACY.md)）。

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

> メロディーは、入れておいた VST3 シンセで弾いて。

> このスタイルパックを入れて、そのスタイルで 1 曲作って：https://github.com/<作者>/<リポジトリ>@<完全なコミット ID>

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
<summary><b>どこまでできるか</b></summary>

`selfcheck.py` には 367 項目のチェック（レンダリング用の設定がなければ 282 項目）があり、MIDI の往復変換やアーカイブの安全性から、実際のレンダリングまで含みます。たとえば、テスト用の曲で音を一つ直したときに合成し直すのはそのパートだけで、`compare` がその音から先の、影響の届いたファイルにだけ違いを見つけること、旧来の単一リバーブのミックスが以前のリリースをビット単位で再現すること、ラウドネス計測が BS.1770 の基準音を −3.01 LUFS と読むこと。CI では、Ubuntu（FluidSynth 2.3、FFmpeg 6.1）、macOS（FluidSynth 2.6、FFmpeg 9.1）、Windows（固定版の FluidSynth 2.6.4、FFmpeg 9.0.2 と Surge XT）で、レンダリングも含めてこれらのチェックを実行しています。

音楽として良いかどうかは別の話で、聴いてみるしかありません。上の曲が、このリポジトリで示せるいちばんの証拠です。

</details>

<details>
<summary><b>よくある質問</b></summary>

**作った音楽を動画やゲーム、商用作品に使えますか？** 標準のセットアップで作った音楽なら使えます。music-skill にも、セットアップが入れる音源にも、クレジットは要りません。自分で追加した録音、楽器、プラグインについては、それぞれの利用条件を確かめ、求められているクレジットを添えてください。ほかの人のファイルやプリセットが入ったプロジェクトを共有するときは、共有してよいかを先に確かめてください。MS Basic で演奏した音楽に、その MIT ライセンスによる条件は付きません。FFmpeg、Surge XT、Surge XT Effects の GPL が及ぶのはプログラム自体で、それらで処理した音楽ではありません。エージェントが書いた音楽にあなたの著作権が生じるかどうかは、お住まいの国の法律と、あなたがどこまで手を加えたかによります。

**どのエージェントで使えますか？** Agent Skills を読み込めて Python を実行でき、自分で音符を書くエージェントなら使えます。Claude Code と Codex CLI にはプラグインとして、ほかのエージェントには `npx skills` でインストールできます。

**インターネットや GPU は必要ですか？** GPU は要りません。インターネットが要るのは、セットアップのときと、あとからプラグインや音源のダウンロードを頼んだときだけです。レンダリングは CPU を使い、オフラインでできます。スキルがプロジェクトファイルを外に送ることはありません。エージェントは読んだ内容を自分のモデルに送ります。また、コードの実行を有効にしたプラグインや、自分で追加した VST3 プラグインは独立したプログラムなので、自分で通信することがあります。

**自分の音源は使えますか？** はい、方法はいくつかあります。SF2 音源（`studio.py add-soundfont`）、自分の VST3 インストゥルメントやエフェクト（`studio.py add-vst3`）、sfizz による SFZ 音源（`studio.py add-sfz`）、自分で録った音（`soundbank.py folder` がコマンド 1 つで音源にします）。加えたものはそれぞれのライセンスに従うので、作品を公開する前に確認してください。

**プラグインを作って配布できますか？** はい、それこそが 0.14 の狙いです。プラグインは自分のリポジトリに置きます。このプロジェクトはプラグインの審査もホスティングもせず、推薦もしません。作者は Discussions の [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) カテゴリーで自由に紹介できます。作り方、テンプレート、チェック用のコマンド（`plugin check`）は [plugins.md](skills/music-production/references/plugins.md) にあります。

</details>

<details>
<summary><b>できないこと</b></summary>

- 歌うことも、歌詞を書くこともできません。
- エージェントには音が聞こえません。`review` と `analyze` は問題を見つけるだけで、いいかどうかは人が聴いて判断します。スキルはエージェントに、聴いたと言わないよう求めています。
- VST3 はいまのところ Windows でのみ実地テスト済みです。プラグインのウィンドウを開かずに音を作る場合、エージェントはパラメーターを 1 つずつ設定するしかなく、結果も聞けません。特定の音にしたいときは、プラグインのプリセットを使うか、ご自身でウィンドウを開いて調整してください。ホストはテンポや小節位置をプラグインに伝えないため、テンポ同期のエフェクトは曲のテンポに合いません。
- sfizz を信頼済みリストから入れられるのは Windows 版だけです（`studio.py install sfizz`）。Linux と macOS では `sfizz_render` を自分で入れ、`add-tool sfizz` で指定してください。
- 音の上限は無料の音源で決まります。YR ベースはベロシティが 1 層だけ、弦楽器は立ち上がりが遅め、マリンバ、シロフォン、ピッコロはサンプルがまばらで、サンプリングのギターのチョーキングはサンプル全体の音程を変えるだけです。
- スチール弦のアコースティックギター、合唱、二胡とダン・チャン以外の東アジアの楽器の音源はまだありません。こうしたパートは MS Basic のまばらな General MIDI の音か、自分で加えた音になります。
- Surge XT のオシレーターは毎回ランダムな位相から始まるので、同じ Surge のパートでも合成のたびにわずかに違います。Surge XT の一部のエフェクト（Tape など）や、一部の VST3 プラグインと music-skill プラグインも、毎回違う出力になります。レンダーキャッシュは入力が変わるまで 1 回分の結果を保持します。それ以外は、同じコンピューターなら毎回まったく同じ音にレンダリングされます。
- シンセやエフェクトを多く使う長い曲はメモリを多く使います。メモリが足りないときはレンダラーが同時に処理するパートを自動で減らします。`--jobs` で指定することもできます。
- Linux と macOS ではシステムの FluidSynth と FFmpeg を使うため、Windows の固定版とわずかに違うサンプルになることがあります。

</details>

## ドキュメント

| | |
|---|---|
| [SKILL.md](skills/music-production/SKILL.md) | エージェントがたどる手順と、主なコマンド |
| [plugins.md](skills/music-production/references/plugins.md) | プラグイン：入れ方、使い方、自分での作り方 |
| [schema.md](skills/music-production/references/schema.md) | プロジェクトファイル：譜面、演奏、ミックス |
| [arrangement.md](skills/music-production/references/arrangement.md) | 構成、メロディー、ボイシング、各パートの役割 |
| [performance-and-mix.md](skills/music-production/references/performance-and-mix.md) | 演奏、バスによるミックス |
| [measuring.md](skills/music-production/references/measuring.md) | `analyze` と `compare` の読み方 |
| [soundbanks.md](skills/music-production/references/soundbanks.md) | 各音源と自分の音源の追加方法。プリセット、測定したくせ、音源の作り方はリンク先のファイルに |
| [outputs.md](skills/music-production/references/outputs.md) | 各コマンドが書き出すもの（キーごと）と、レンダーフォルダーの約束事 |
| [ジャンル別ガイド](skills/music-production/references) | エレクトロニックとテクノ、ヒップホップのビートとトラップ、ジャズ、ブルース、ボサノヴァとファンク、ロックとメタル、ポップとバラード、映画音楽とホラー、アニメのオープニング、ゲームと場面の音楽、オーケストラ、バロック、オルガン、ピアノと室内楽 |
| [setup.md](skills/music-production/references/setup.md) | Windows、Linux、macOS でのレンダリング用ツールのインストール、VST3、SFZ、信頼済みリスト |
| [sources-and-rights.md](skills/music-production/references/sources-and-rights.md) | 外部の譜面、MIDI、サンプルを使うときの注意 |

ドキュメント本体は英語で書かれています。

## コントリビュート

不具合の報告、試聴しての感想、音源の提案は [Issues](https://github.com/owoevan-dev/music-skill/issues) で歓迎しています。使い方の質問やアイデアは [Discussions](https://github.com/owoevan-dev/music-skill/discussions) へどうぞ。このスキルで作った曲もそこで共有できます。作ったプラグインは [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) カテゴリーへどうぞ。ドキュメントと翻訳へのプルリクエストを歓迎します。いま受け付けている範囲と進め方は [CONTRIBUTING.md](CONTRIBUTING.md) にあります。

## 謝辞

music-skill の音は、多くの人が公開してくれた成果に支えられています。Claes Johanson、Surge Synth Team、Surge XT のプリセットを作ったすべての方々、Salamander ピアノを録音した Alexander Holm とその FLAC 版を作った kinwie、録音を提供している Versilian Studios、Ivy Audio、Karoryfer Samples、FreePats、Andrea Biasior、Jeff Learman、アイオワ大学電子音楽スタジオ、sfzinstruments プロジェクト、Karoryfer x bigcat のチェロ音源を共同制作した bigcat instruments、MS Basic の元になったサウンドフォントを作った Frank Wen、Michael Cowgill、S. Christian Collins、Airwindows を書いた Chris Johnson、そして FluidSynth、FFmpeg、NumPy、pedalboard、MuseScore の開発者の皆さんに感謝します。全体の一覧と出典、ライセンスは [THIRD_PARTY.md](THIRD_PARTY.md) にあります。ここに名前があることは、このプロジェクトへの参加や推奨を意味しません。

## ライセンス

このプロジェクト自身のコードとドキュメントは、後に挙げる三つのプラグインホストを除き [MIT](LICENSE) です。サードパーティのデータ、その測定値、引用した抜粋はそれぞれの条件のままで、[THIRD_PARTY.md](THIRD_PARTY.md) にまとめています。サンプル曲の録音と楽曲は [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) でパブリックドメインに提供しています。サードパーティのツールと音源はそれぞれのライセンスのままで、このリポジトリには含めていません。ツールと標準の音源 MS Basic は配布元から、追加で入れる 32 の音源は通常このプロジェクトのリリースからダウンロードします（26 は配布元のサンプルから構築したもの、6 は FreePats のファイルをそのまま詰め直したもの）。`skills/music-production/scripts/surge_host.py` と `surgefx_host.py` は、動かす Surge XT、Surge XT Effects と同じ GPL-3.0-or-later で、あなたが設定した VST3 プラグインを動かす汎用ホスト `vst3_host.py` も同じです（それらを読み込む pedalboard は GPL-3.0）。サンプル曲の図はそれぞれのプロジェクトファイルからコードで描いたもので（図の文字は Noto Sans TC、SIL Open Font License）、ロゴの文字は Noto Serif TC（SIL Open Font License）をアウトライン化したものです。VST は Steinberg Media Technologies GmbH の登録商標です。
