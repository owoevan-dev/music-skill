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
  <a href="README.ja.md">日本語</a> ·
  <strong>한국어</strong>
</p>

<p align="center">
  <a href="https://github.com/owoevan-dev/music-skill/actions/workflows/tests.yml"><img src="https://github.com/owoevan-dev/music-skill/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-111111" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-111111" alt="Python 3.10 or newer">
</p>

<p align="center"><strong>생성하지 말고, 작곡하세요.</strong></p>

music-skill을 설치하면 Claude Code나 Codex 같은 AI 에이전트가 곡을 써 줍니다. [Agent Skill](https://agentskills.io) 형태로 설치하며, 그 안에 완전한 음악 제작 시스템이 들어 있습니다. 에이전트가 모든 음을 악보에 쓰면, 시스템이 악보를 검사하고 샘플 악기와 신시사이저로 연주한 다음 믹싱과 마스터링까지 합니다. 오디오 생성 모델은 쓰지 않습니다.

완성된 곡은 MP3, WAV, FLAC으로 받고, MIDI와 파트별 스템, 프로젝트 파일 전체도 함께 받습니다. 마음에 들지 않는 음이 있으면 그 음만 고쳐서 다시 렌더링하면 됩니다. 플러그인을 설치하거나 내 VST3 악기와 SFZ 음원을 연결해 [확장](#직접-확장하기)할 수도 있습니다.

지금은 기악곡만 만들며, 노래와 가사는 지원하지 않습니다. 에이전트는 악보를 검사하고 믹스를 측정할 수 있지만 소리를 듣지는 못합니다. 곡이 좋은지는 직접 들어 보고 판단해 주세요.

https://github.com/user-attachments/assets/a9705e16-6e01-4dbc-8bc5-117e2d6fb41f

## 들어 보기

여섯 곡 모두 Claude Opus 5.6(xhigh 또는 max effort)이 만들었습니다. 곡마다 요청은 한 번뿐이었고, 에이전트가 한 번의 실행으로 작곡과 수정까지 마쳤습니다. 요청에는 스타일과 악기, 대략적인 구성, 메인테이너가 이전 곡에서 좋아했던 점을 자세히 적고, 여러 번 다듬어 달라고도 했습니다. 제목과 따로 지정하지 않은 부분은 에이전트가 정했고, 모든 음을 직접 썼으며, 검토와 수정도 스스로 했습니다. 작곡하는 동안 의견을 낸 사람은 없었고, 음표를 고친 사람도 없었습니다. 녹음은 나중에 0.18.0으로 다시 렌더링한 것으로, 피아노 파트는 Salamander로 바꾸었습니다.

<table>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3"><img src="docs/images/twenty-called-nineteen-answered.jpg" alt="《Twenty Called, Nineteen Answered》의 피아노 롤 한 장면"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3">《Twenty Called, Nineteen Answered》</a></b><br>피들과 발현악기와 핸드 드럼의 배틀 포크, 4:22<br><sub><a href="examples/twenty-called-nineteen-answered">만든 과정</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="《While the Ink Is Still Wet》의 피아노 롤 한 장면"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">《While the Ink Is Still Wet》</a></b><br>얼후가 이끄는 중국풍 무언가, 4:20<br><sub><a href="examples/while-the-ink-is-still-wet">만든 과정</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/blob/main/README.ko.md#들어-보기">후렴의 피아노 버전</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3"><img src="docs/images/nettlewing.jpg" alt="《Nettlewing》의 피아노 롤 한 장면"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3">《Nettlewing》</a></b><br>콘서트 피아노와 현악의 드럼 앤 베이스, 3:52<br><sub><a href="examples/nettlewing">만든 과정</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3"><img src="docs/images/whale-on-a-pin.jpg" alt="《Whale on a Pin》의 피아노 롤 한 장면"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3">《Whale on a Pin》</a></b><br>피아노 솔로, 두 손을 위해 편곡한 어두운 록, 4:10<br><sub><a href="examples/whale-on-a-pin">만든 과정</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3"><img src="docs/images/homeward-by-squid-light.jpg" alt="《Homeward by Squid-Light》의 피아노 롤 한 장면"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3">《Homeward by Squid-Light》</a></b><br>피아노 솔로, 애니송 피아노 편곡 방식의 느린 발라드, 4:56<br><sub><a href="examples/homeward-by-squid-light">만든 과정</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3"><img src="docs/images/the-dandelion-strikes-twelve.jpg" alt="《The Dandelion Strikes Twelve》의 피아노 롤 한 장면"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3">《The Dandelion Strikes Twelve》</a></b><br>피아노 솔로, 변주가 있는 연주회용 왈츠, 5:25<br><sub><a href="examples/the-dandelion-strikes-twelve">만든 과정</a></sub></td>
</tr>
</table>

곡과 녹음은 CC0입니다. 이전 예시 아홉 곡(Claude Opus 5.5)은 릴리스 [examples-6](https://github.com/owoevan-dev/music-skill/releases/tag/examples-6)에 있습니다. [Before and after](examples/before-after)는 짧은 곡의 음 하나만 바꾸고, 렌더링 결과에서 함께 바뀐 곳을 보여 줍니다.

## 어떤 모델을 쓸까

모든 음을 에이전트가 쓰므로 모델이 매우 중요합니다. Claude Opus나 Sonnet을 권합니다. 같은 요청으로 만든 곡을 비교했을 때, 메인테이너는 GPT-6.3 Astra(Codex CLI)의 곡보다 Claude 모델의 곡을 더 좋아했습니다. 한 사람의 판단이며 벤치마크가 아닙니다. 스킬 자체는 어느 모델로도 똑같이 동작합니다. 직접 비교해 보고 싶다면, 릴리스 [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5)에 0.7.0 때 여섯 모델이 한 곡씩 만든 예시가 있습니다.

## 빠른 시작

1. 스킬을 설치합니다. Claude Code에서는:

   ```
   /plugin marketplace add owoevan-dev/music-skill
   /plugin install music-skill@music-skill
   ```

   Codex CLI에서는 `codex plugin marketplace add owoevan-dev/music-skill` 다음에 `codex plugin add music-skill@music-skill`. 다른 에이전트에서는 `npx skills add owoevan-dev/music-skill`.
2. 에이전트에게 렌더링 도구와 음원 설치를 부탁합니다. 에이전트가 [설치](#install)에 있는 명령을 실행합니다. 음원을 모두 설치하면 약 4 GB를 내려받고, 저희 테스트 컴퓨터에서는 그 뒤로 약 5분이 걸렸습니다.
3. 평소 말투로 곡을 부탁합니다.

   > 내 RPG에 쓸 마을 테마를 1분짜리 루프로 써 줘. 리코더와 하프, 부드러운 현악으로.

### 얼마나 걸리나

얼마나 공들일지는 평소 쓰는 말로 알려 주면 됩니다([각각의 진행 방식](skills/music-production/SKILL.md#how-much-work)):

| 이렇게 말하면 | 이렇게 나옵니다 | 대략 걸린 시간(실측) |
|---|---|---|
| "빨리", "몇 분 안에", "우선 초안부터 들어 보고 싶어" | 짧은 곡(길이를 말하지 않으면 약 1분)을 한 번에 쓰고, 검사한 뒤 한 번 렌더링합니다. 문제가 있을 때만 다시 합니다 | 5~10분 |
| 따로 말하지 않으면 | 단계를 밟아 쓰고, 한두 번 수정합니다 | 10~30분 |
| "공들여서", "다듬어 줘", 또는 수정 횟수 | 더 고칠 곳이 없을 때까지, 또는 말한 횟수만큼 수정합니다 | 수정 횟수와 곡의 규모에 따라 다릅니다. 열 번 수정한 한 곡은 83분 걸렸습니다(max effort) |

첫 버전은 렌더링되는 대로 들을 수 있습니다. 빨리 만든 곡은 따로 다듬지 않으므로 완성도가 떨어질 수 있지만, 나중에 이어서 부탁할 수 있습니다. 표의 첫 두 줄은 Claude Opus 5.6(high effort)으로 잰 시간입니다. 빨리 만드는 곡 하나를 같은 요청 그대로 max로 돌려 보니 2.3배 걸렸습니다. 모두 PC가 다른 작업으로 바쁠 때 잰 시간이라, 이 작업만 돌리면 훨씬 빠를 수 있습니다.

늘 같은 방식으로 하고 싶다면 "앞으로 따로 말하지 않으면 빨리 만들어 줘"처럼 한 번만 말하면 됩니다. 에이전트가 매번 읽는 파일(Claude Code는 `~/.claude/CLAUDE.md`, Codex는 `~/.codex/AGENTS.md`)에 한 줄을 적어 두므로, 에이전트마다 한 번씩 말해야 합니다. 곡마다 따로 말하면 그 말이 우선합니다.

> **피아노 독주로 바꾸고 싶나요?** [piano-paraphrase](https://github.com/owoevan-dev/piano-paraphrase/blob/main/README.ko.md)는 곡 전체를 두 손으로 치는 피아노 악보로 편곡하고 손가락 번호도 붙입니다. 난이도, 화려함, 자유도, 기복을 각각 1에서 5까지 정할 수 있습니다. 아직 실험 단계입니다.

## 더 많은 악기

[instrument-library](https://github.com/owoevan-dev/instrument-library)는 music-skill에 추가할 수 있는 무료(CC0) 악기 라이브러리입니다. 태엽 장치, 오래된 나무, 깊은 바다, 수정 같은 상상 속 세계의 악기와, 스틸 스트링 기타와 우쿨렐레처럼 실제 악기를 본뜬 의태 악기가 있고, 계속 늘어나고 있습니다. 대부분의 악기는 실제 악기의 측정 데이터를 참고해 다시 모델링했으며, 재료는 AI가 생성한 소리에서 고른 것입니다.

## 작동 방식

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.ko-dark.svg">
    <img src="docs/images/pipeline.ko.svg" alt="쓰기, 검토, 연주, 렌더링, 믹스, 측정" width="900">
  </picture>
</p>

1. **쓰기**: 에이전트는 먼저 어떤 곡을 원하는지 확인한 뒤, 단어 열두 개를 무작위로 뽑아 요청과 함께 하나의 장면이나 이야기로 엮습니다. 요청에 없는 부분은 여기서 정하므로, 같은 요청으로 두 번 만들어도 곡이 덜 비슷합니다. 단어를 직접 주거나, 단어 없이 만들 수도 있습니다. 그다음 계획을 세우고 음표를 씁니다. 피아노, 관현악, 록, 재즈, 일렉트로닉, lo-fi, 게임 음악, 애니메이션 음악의 작곡 가이드가 있습니다. 한 곡에 최대 30분, 64개 파트까지 쓸 수 있고, 중간에 박자와 템포도 바꿀 수 있습니다.
2. **검토**: `review`는 악보를 계획과 대조하고, 샘플 악기마다 샘플이 있는 음역인지도 확인해, 귀에 거슬리는 음정과 병행 5도·8도, 계획과 맞지 않는 곳을 묻습니다. 에이전트는 악보를 고치거나 그대로 두는 이유를 적어 답하고, 남은 질문은 곡을 건넬 때 알려 줍니다.
3. **연주**: 연주자마다 타이밍과 강약이 조금씩 흔들리고, 화음을 이루는 음도 조금씩 어긋나게 울립니다. 멜로디에는 레가토, 기타에는 벤딩을 쓸 수 있고, 피아노는 화성에 맞춰 페달을 밟습니다.
4. **렌더링**: 파트는 샘플링 음원 32종(피아노, 관현악, 밴드, 세계 악기……), 내장 신시사이저와 드럼 머신, 그리고 Surge Synth Team이 개발하는 Surge XT와 3,008개 프리셋으로 연주합니다.
5. **믹싱과 마스터링**: 버스, 리버브, 사이드체인 더킹, 템포 싱크 딜레이, 필터 스윕, Surge XT의 이펙트와 그 안의 75가지 Airwindows 알고리즘을 쓸 수 있습니다. 마지막에는 설정한 목표 라우드니스에 맞춰 마스터링합니다.
6. **측정**: `analyze`는 섹션마다 라우드니스, 스펙트럼, 스테레오 이미지를 재고, `compare`는 지난 버전에서 무엇이 바뀌었는지 보여 줍니다. 수정할 때마다 같은 방식으로 검토하고, 렌더링하고, 측정하고, 비교합니다.

음 하나를 바꾸면 보통 그 파트만 다시 합성하고, 나머지 파트는 캐시를 씁니다.

게임용 곡은 루프로 만들 수 있습니다. 루프 지점은 Godot와 RPG Maker가 읽는 형식으로 WAV와 Ogg에 기록하고, 게임의 긴장감에 따라 소리가 겹겹이 쌓이도록 여러 레이어로 나눌 수도 있습니다. 리믹스할 때는, 모두 더하면 원래 믹스가 되는 버스와 리버브·딜레이 리턴을 쓸 수 있습니다. 완성된 곡은 피아노 롤 영상으로도 만들 수 있습니다.

같은 에이전트가 영상을 편집하거나 게임을 만들고 있다면, 장면의 길이와 컷이 바뀌는 지점, 스테이지의 반복 방식을 이미 알고 있습니다. 거기에 맞춰 곡을 쓰고, 편집이 바뀌면 영향을 받는 마디만 다시 쓸 수 있습니다.

## 직접 확장하기

- **플러그인**: 스타일 팩, 신시사이저 프리셋과 Surge XT 패치, 음원 다운로드 레시피, 악기 편성, 리듬 패턴, 처리 도구를 모두 플러그인으로 만들어 내 GitHub 저장소에 두면, 다른 사람이 명령 하나로 설치할 수 있습니다. 플러그인은 프로그램도 실행할 수 있어서, 렌더링 결과를 영상으로 만들거나, 작곡을 돕거나, 악보 검토 항목을 늘리거나, 새 악기와 이펙트를 더할 수 있습니다. 만드는 법은 [plugins.md](skills/music-production/references/plugins.md)에 있고, [템플릿](skills/music-production/references/plugin-example/)도 있습니다. 완성된 예는 시연용 프로젝트 [chuuni-titles](https://github.com/owoevan-dev/chuuni-titles)를 참고하세요. 곡에 중2병 제목을 하나 더 붙여 주는 플러그인입니다.
- **VST3**(지금까지는 Windows에서만 테스트): 가지고 있는 VST3 신시사이저와 이펙트를 연결해 써 볼 수 있습니다. 신시사이저라면 에이전트가 먼저 소리가 안 나는 음이 있는지, 한 옥타브 어긋나지 않았는지, 피치 벤드 범위가 맞는지를 측정합니다. [setup.md](skills/music-production/references/setup.md#vst3-instruments)를 보세요.
- **음원과 녹음**: 무료로 공개된 SFZ 피아노와 관현악 음원 상당수를 sfizz로 바로 연주할 수 있습니다([setup.md](skills/music-production/references/setup.md#sfz-instruments-sfizz)). SF2 음원을 추가하거나, 직접 녹음한 소리로 악기를 만들거나, 녹음과 효과음을 곡 안에 넣을 수도 있습니다. 추가한 것은 원래 라이선스를 그대로 따르니, 작품을 공개하기 전에 확인하세요.

스킬은 에이전트에게, 사용자가 요청할 때만 플러그인을 설치하거나 켜도록 지시합니다. 버전은 고정되고, 모든 파일은 해시로 확인합니다. 프로그램을 실행하는 플러그인은 처음에는 꺼져 있고, `--code`로 켜야만 실행됩니다. 이렇게 켠 플러그인은 사용자 권한으로 실행되고 샌드박스가 없으므로, 믿을 수 있는 작성자의 플러그인만 설치하세요. 이 프로젝트는 다른 사람이 만든 플러그인을 심사하거나 호스팅하지 않고, 추천하지도 않습니다. 작성자는 Discussions의 [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) 카테고리에서 직접 소개할 수 있습니다. 플러그인을 쓰지 않는 곡은 어떤 플러그인을 설치해 두었든 똑같이 렌더링됩니다.

> **덧붙이는 이야기**: 메인테이너는 원래 0.6~0.8쯤에서 1.0으로 넘어갈 생각이었지만, 매번 한 버전을 다 끝내기도 전에 새로운 아이디어가 떠올라서 어느새 0.20까지 왔습니다. 직접 만든 플러그인을 지원하게 된 것도 같은 이유입니다. 메인테이너에게는 아이디어가 아직 많이 남아 있는데, 전부 music-skill에 넣으면 0.30을 넘길 때까지 이어질 테고 너무 무거워질 것입니다. 그래서 나중에 따로 만들 수 있도록 확장할 자리를 먼저 마련했습니다. 관심이 있다면 원하는 플러그인을 자유롭게 만들어 보세요. music-skill이 더 안정되면 받아들이는 Pull Request의 범위도 차츰 넓혀 갈 예정입니다(현재 범위는 [CONTRIBUTING.md](CONTRIBUTING.md)에 있습니다).

## 더 알아보기

<a id="install"></a>

<details>
<summary><b>설치</b></summary>

**실행되는 곳.** 자신의 컴퓨터에서, 명령을 실행할 수 있는 에이전트를 통해 사용합니다. Claude Code와 Codex에서 테스트했습니다. 설정에는 인터넷 연결이 한 번 필요하고, 설치 폴더는 다음 세션에서도 쓸 수 있도록 남습니다. 크기는 약 1 GB부터 모든 음원을 설치했을 때의 약 15 GB까지입니다. claude.ai 채팅과 Cowork에서는 테스트하지 않았습니다. 오프라인이거나 대화마다 초기화되는 샌드박스에서는 설정을 유지할 수 없습니다.

**스킬 자체.** 설치 명령은 [빠른 시작](#빠른-시작)에 있습니다. `skills/music-production` 폴더를 에이전트의 스킬 폴더에 복사해도 됩니다. 업데이트하는 방법:

- Claude Code: `/plugin`의 Installed 탭에서 열어 **Update now**를 고르거나, 셸에서 `claude plugin update music-skill@music-skill`을 실행합니다. 서드파티 마켓플레이스는 기본적으로 자동 업데이트가 꺼져 있으며, Marketplaces 탭에서 켤 수 있습니다.
- Codex CLI: `codex plugin marketplace upgrade music-skill` 다음에 `codex plugin add music-skill@music-skill`을 다시 실행합니다.
- `npx skills`로 설치한 경우: `npx skills update`.

**렌더링 도구.** 컴퓨터마다 한 번만 설치하면 되고, 에이전트에게 맡겨도 됩니다. 명령의 `<folder>`는 직접 고르는 폴더로, 스킬 폴더 밖에 둡니다. 설치한 내용은 그곳에 남습니다. 이후 세션은 설정 파일을 `~/.music-skill/`과 `MUSIC_SKILL_CONFIG`가 가리키는 곳에서만 찾습니다. 방법은 [setup.md](skills/music-production/references/setup.md#where-later-sessions-find-the-configuration)에 있습니다.

Python 3.10 이상과 NumPy가 필요합니다(Debian과 Ubuntu에서는 먼저 `sudo apt install python3-venv`).

```
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
```

피아노 롤 영상과 그림에는 Pillow가 따로 필요합니다: `python -m pip install pillow`.

Windows x64에서는 고정된 버전의 FluidSynth와 FFmpeg 포터블 빌드, Surge XT와 그 이펙트, 이들을 실행하는 플러그인 호스트(합쳐서 약 55 MB), 그리고 프리셋 3,008개(약 217 MB)를 내려받습니다. `--no-surge-catalog`를 붙이면 프리셋을 50개만 설치하고, `--no-surge`를 붙이면 Surge 전체를 뺍니다.

```
python skills/music-production/scripts/bootstrap.py --runtime <folder>/.runtime --config <folder>/local-config.json
```

Linux(Ubuntu 24.04, Debian 13 이상)와 macOS에서는 시스템 패키지를 씁니다. Surge XT와 프리셋은 Windows와 마찬가지로 자동으로 내려받습니다(Linux는 x86-64만).

```
sudo apt install fluidsynth ffmpeg libarchive-tools        # macOS: brew install fluid-synth ffmpeg
python skills/music-production/scripts/bootstrap.py --system --runtime <folder>/.runtime --config <folder>/local-config.json
```

macOS의 Homebrew `ffmpeg`는 게임 루프의 Ogg 파일을 만들 수 없습니다. 필요하면 `brew install ffmpeg-full`을 실행하고 bootstrap에 `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"`를 추가하세요.

이어서 음원을 받습니다. 32종을 모두 받으면 다운로드는 약 4 GB, 설치 후 용량은 약 10 GB입니다. `--delete-sources`를 붙이지 않으면 내려받은 파일이 runtime 폴더에 남으므로 약 14 GB의 여유 공간을 확보하세요. 일부만 설치하려면 `--only orchestra`, `band`, `world`, `examples`(예제 곡에 쓰인 음원)로 묶음별로, 또는 음원 이름(`--only vcsl,rusty`)으로 따로 설치할 수 있습니다. 설치하지 않은 음원을 쓰는 프로젝트는 그 음원을 설치하는 명령을 알려 주고 멈춥니다. `--tier lite`를 붙이면 공간을 아끼는 손실 압축 경량판을 설치하며, 모두 받으면 다운로드는 약 1.7 GB, 설치 후 용량은 약 1.2 GB입니다(Linux와 macOS에서는 6종이 원본 크기로 남을 수 있습니다). 다른 옵션은 [setup.md](skills/music-production/references/setup.md)에 있습니다.

```
python skills/music-production/scripts/fetch_soundbanks.py --config <folder>/local-config.json --runtime <folder>/.runtime --output <folder>/local-config.studio.json
```

설치 과정에서 내려받는 도구와 음원은 모두 배포처나 이 프로젝트의 릴리스에서 가져오며, 고정된 해시로 확인합니다.

**실행하는 것, 가져오는 것, 보내는 것**: 스킬은 Python 스크립트, FluidSynth, FFmpeg와 설치되어 있다면 Surge XT를 실행하며, 모두 사용자의 컴퓨터에서 동작하고 렌더링은 오프라인으로 합니다. 사용자가 추가했다면 설정 파일에 지정한 VST3 플러그인과 `sfizz_render`, 코드 실행을 켠 music-skill 플러그인(`plugin enable --code`)의 코드(명령, 그리고 0.18부터는 함수, 검토 질문, 악기, 이펙트)도 실행하며, 이것들은 사용자의 권한으로 실행됩니다.

스킬 자체의 다운로더는 도구와 음원을 github.com과 GitHub의 다운로드 호스트(api.github.com, raw.githubusercontent.com, objects.githubusercontent.com, release-assets.githubusercontent.com, 그리고 플러그인 압축 파일이 있는 codeload.github.com. 스킬은 에이전트에게 `plugin add`와, 신뢰 목록의 항목을 받는 `install`을 사용자가 요청할 때만 실행하도록 합니다)에서, Surge XT용 pedalboard wheel을 PyPI의 파일 호스트(files.pythonhosted.org)에서, 그리고 음원을 원본 녹음에서 빌드할 때만 아이오와 대학교의 theremin.music.uiowa.edu에서만 받으며, 다른 호스트로의 리디렉션은 거부합니다. 유일한 예외는 플러그인의 음원으로, `plugin fetch`가 사용자가 요청할 때만 레시피가 지정한 호스트(작성자 자신의 사이트)에서 받고, 그 호스트가 HTTPS로 넘겨주는 호스트도 하나하나 표시하며 받아들입니다. 설치 프로그램은 pedalboard wheel을 고정된 크기와 SHA-256으로 확인한 뒤 pip가 그 파일을 오프라인으로 설치하게 합니다. NumPy는 pip로 받으며, pip에 다른 패키지 인덱스를 설정하지 않았다면 PyPI에서 받습니다.

아무것도 보내지 않습니다. 텔레메트리도, 계정도, 업로드도 없습니다([PRIVACY.md](PRIVACY.md)).

</details>

<details>
<summary><b>사용법</b></summary>

에이전트에게 평소 말투로 부탁하면 됩니다.

> 퍼즐 게임 타이틀 화면에 쓸 90초짜리 연주곡을 써 줘. 따뜻하고 조금 아련하게, 피아노와 스트링으로.

> 애니메이션 오프닝 느낌의 곡을 TV 사이즈로 만들어 줘. 기타 밴드에 피아노 멜로디로.

> 비주얼 노벨의 슬픈 장면에 깔 루프 곡을 써 줘. 부드러운 피아노와 첼로로, 글을 읽는 데 방해되지 않게 조용하게.

> 레이싱 게임의 밤 드라이브 장면에 맞는 신스웨이브 곡을 만들어 줘. 100 BPM, 게이트 리버브 스네어, 글라이드하는 리드.

> 멜로디는 내가 설치한 VST3 신시사이저로 연주해 줘.

> 이 스타일 팩을 설치하고, 그 스타일로 한 곡 써 줘: `https://github.com/<작성자>/<저장소>@<전체 커밋 ID>`

> 무작위 단어 대신 이 단어들로 시작해 줘: 등대, 여객선, 서리.

> 33번째 마디 후렴 멜로디에 음이 너무 많아. 단순하게 바꿔서 다시 렌더링해 줘.

> 지난 버전에서 뭐가 바뀌었어? 차이를 들려줘.

> MIDI랑 스템도 줘.

</details>

<details>
<summary><b>음원</b></summary>

| 악기 | 음원 | 라이선스 |
|---|---|---|
| 피아노와 건반 | Alexander Holm의 [Salamander Grand Piano V3](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/)(16단계 세기로 녹음한 Yamaha C5. sfzinstruments 프로젝트의 [FLAC 판](https://github.com/sfzinstruments/SalamanderGrandPiano)을 이 프로젝트에서 다듬고 음량을 맞추고, 발소리나 부딪히는 소리가 섞인 부분을 손질한 것); VCSL(Versilian Studios)의 Steinway B, Kawai 그랜드 피아노, 업라이트 피아노, 하프시코드, Yamaha TX81Z FM 음색, 파이프 오르간; Versilian Studios와 Karoryfer Samples의 Osiris Piano(서스테인 페달을 밟고 녹음한 것과 밟지 않고 녹음한 것) | CC0; Salamander: 만든 사람이 2022년에 퍼블릭 도메인으로 선언, 그전에는 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| 오케스트라 | VSCO 2 Community Edition(Versilian Studios)의 스트링(파트별, 트레몰로, 피치카토 포함), 브라스, 트롬본, 튜바, 더블베이스, 목관, 피콜로, 글로켄슈필; VCSL의 하프, 건반 타악기, 튜블러 벨, 팀파니, 관현악 타악기; 아이오와 대학교 전자음악 스튜디오의 호른, 베이스 트롬본, 클라리넷, 플루트, 솔로 현악기, 타악기 | CC0; 아이오와: 용도에 제한 없이 자유롭게 사용 가능 |
| 밴드 | FreePats FSBS 일렉트릭 기타(디스토션 2종, 클린 1종, 픽업 직접 녹음 1종); Bass YR 피크와 핑거(샘플 녹음: Andrea Biasior); Karoryfer Samples의 Big Rusty Drums, 5현 베이스, 피치카토 더블베이스, 아치톱 기타, 바리톤 색소폰, 튜바; Karoryfer Lecolds와 bigcat instruments의 솔로 첼로; 아이오와 대학교 전자음악 스튜디오의 나일론 줄 클래식 기타 | CC0; 아이오와: 용도에 제한 없이 자유롭게 사용 가능 |
| 솔로와 세계 악기 | VCSL의 테너 색소폰, 색셀로, 리코더, 오카리나, 하모니카, 포크 하프, 베트남 쟁(đàn tranh), 프살테리, 칼림바, 발라폰, 세계 타악기; 얼후; 테너 스틸 팬; 노래하는 "아" | CC0; 스틸 팬: Unlicense |
| 신시사이저 | 내장 신시사이저와 드럼 머신; Surge XT와 팩토리·서드파티 패치 3,008개(그중 50개는 측정으로 고른 것), Surge XT Effects(선택 사항, 기본 설치) | 내장: MIT; Surge XT와 Surge XT Effects: GPL-3.0-or-later, 별도의 GPL 프로그램으로 실행 |
| 그 밖의 악기 | MuseScore MS Basic | MIT |

설치 프로그램으로 설치할 수 있는 녹음 음원은 모두 CC0이거나, 용도에 제한 없이 자유롭게 쓸 수 있거나(아이오와 대학교 녹음), 만든 사람이 퍼블릭 도메인으로 선언한 것(Salamander 피아노와 스틸 팬)이라서, 이 음원으로 만든 음악에는 출처 표기가 필요 없다고 저희는 해석합니다. Surge XT와 Surge XT Effects는 GPL-3.0-or-later이며, 이 프로젝트의 별도 GPL 프로그램 안에서만 실행됩니다. `engine: surge` 파트와 `mix.surge_fx` 체인에서는 `surge_host.py`와 `surgefx_host.py` 안에서, VST3 플러그인으로 설정했을 때는 사용자가 설정하는 모든 VST3 플러그인과 마찬가지로 범용 호스트 `vst3_host.py` 안에서 실행됩니다. GPL이 적용되는 것은 프로그램 자체이지, 그것이 연주한 음악이 아닙니다. MS Basic은 다른 파트가 대신 쓰는 General MIDI 음원이며, MIT 라이선스입니다. 그 고지는 음원 자체의 복제본이나 개작본에 함께 넣어야 하며, 그것으로 연주한 음악에는 출처 표기가 필요 없습니다. 출처와 각 라이선스에 대한 저희의 해석은 [THIRD_PARTY.md](THIRD_PARTY.md)에 있습니다.

</details>

<details>
<summary><b>자주 묻는 질문</b></summary>

**만든 음악을 영상, 게임, 상업 작품에 써도 되나요?** 표준 설치로 만든 음악이라면 됩니다. music-skill이나 스킬이 설치하는 음원의 출처를 표기하지 않아도 됩니다. 직접 추가한 녹음, 악기, 플러그인은 각각의 이용 조건을 확인하고, 요구하는 출처 표기를 함께 실어 주세요. 다른 사람의 파일이나 프리셋이 들어 있는 프로젝트를 공유하기 전에는 공유해도 되는지 확인하세요. MS Basic으로 연주한 음악에는 MIT 라이선스에 따른 의무가 없습니다. FFmpeg, Surge XT, Surge XT Effects의 GPL은 프로그램 자체에 적용될 뿐, 그 프로그램을 거친 음악에는 적용되지 않습니다. 에이전트가 써 준 음악의 저작권을 갖게 되는지는 거주하는 나라의 법과 곡을 만드는 데 얼마나 기여했는지에 달려 있습니다.

**어떤 에이전트에서 쓸 수 있나요?** Agent Skills를 불러오고 Python을 실행할 수 있으며 음표를 직접 쓰는 에이전트라면 됩니다. Claude Code와 Codex CLI에서는 플러그인으로, 다른 에이전트에서는 `npx skills`로 이 스킬을 설치하면 됩니다.

**인터넷이나 GPU가 필요한가요?** GPU는 필요 없습니다. 인터넷은 설치할 때와 나중에 요청한 다운로드(플러그인, 음원)에만 필요하고, 렌더링은 CPU에서 오프라인으로 돌아갑니다. 스킬은 프로젝트 파일을 누구에게도 보내지 않습니다. 에이전트는 읽은 내용을 자기 모델에 보냅니다. 또 코드 실행을 켠 플러그인이나 직접 추가한 VST3 플러그인은 별도의 프로그램이라 스스로 인터넷에 접속할 수 있습니다.

**어떻게 테스트하나요?** `selfcheck.py`에는 367가지 검사(렌더링 설정이 없으면 282가지)가 있으며, MIDI 왕복 변환과 압축 파일 안전성부터 실제 렌더링까지 포함합니다. 예를 들어 테스트용 곡에서 음 하나를 바꾸면 한 파트만 다시 합성됩니다. 영향을 받은 파일은 모두 그 음부터 달라지고, 나머지 파일에서는 `compare`가 아무 차이도 찾지 못합니다. BS.1770 기준 음의 라우드니스는 −3.01 LUFS로 측정됩니다. CI는 렌더링을 포함한 이 검사들을 Ubuntu, macOS, Windows에서 실행합니다. 이 검사가 확인하는 것은 소프트웨어입니다. 음악에 대해서는 위의 여섯 곡이 이 저장소의 가장 좋은 증거입니다.

</details>

<details>
<summary><b>한계</b></summary>

- 에이전트는 소리를 들을 수 없고, 스킬은 에이전트에게 들었다고 말하지 말라고 지시합니다.
- VST3는 지금까지 Windows에서만 테스트했습니다. 플러그인 창을 열지 않으면 에이전트는 파라미터를 하나씩 설정할 수밖에 없고 결과도 듣지 못하므로, 특정한 음색이 필요하면 플러그인의 프리셋을 쓰거나 직접 창을 열어 맞춰 주세요. 플러그인의 템포 동기 이펙트는 곡의 템포를 따르지 않습니다.
- sfizz를 신뢰 목록에서 설치할 수 있는 것은 Windows판뿐입니다. Linux와 macOS에서는 `sfizz_render`를 직접 설치하고 `studio.py add-tool sfizz`로 지정하세요.
- 음색의 한계는 무료 음원에 달려 있습니다. YR 베이스는 벨로시티가 한 층뿐이고, 현악기는 어택이 느린 편이며, 마림바, 실로폰, 피콜로는 샘플이 드물고, 샘플링 기타의 벤딩은 샘플 전체의 음높이를 바꾸는 방식입니다.
- 스틸 줄 어쿠스틱 기타, 합창, 얼후와 단짠 외의 동아시아 악기 음원은 아직 없습니다. 이런 파트는 MS Basic의 드문드문한 General MIDI 음색이나 직접 추가한 음색을 씁니다.
- Surge XT의 오실레이터는 매번 무작위 위상에서 시작하므로, 같은 Surge 파트도 합성할 때마다 조금씩 다릅니다. Surge XT의 일부 이펙트(Tape 등)와 일부 VST3 플러그인, 일부 music-skill 플러그인도 매번 출력이 달라집니다. 렌더 캐시는 입력이 바뀔 때까지 한 번 렌더링한 결과를 유지합니다. 그 밖의 부분은 같은 컴퓨터에서라면 매번 똑같이 렌더링됩니다.
- 신시사이저나 이펙트 처리 파트가 많은 긴 곡은 메모리를 많이 씁니다. 메모리가 부족하면 렌더러가 동시에 처리하는 파트 수를 자동으로 줄이며, `--jobs`로 지정할 수도 있습니다.
- Linux와 macOS는 시스템의 FluidSynth와 FFmpeg를 쓰므로, Windows의 고정 버전과 샘플이 미세하게 다를 수 있습니다.

</details>

## 문서

- [SKILL.md](skills/music-production/SKILL.md): 에이전트가 따르는 작업 순서와 주요 명령
- [가이드](skills/music-production/references): 작곡, 연주, 믹싱, 그리고 장르별 가이드
- [schema.md](skills/music-production/references/schema.md): 프로젝트 파일의 형식
- [plugins.md](skills/music-production/references/plugins.md): 플러그인 설치와 사용, 제작 방법
- [setup.md](skills/music-production/references/setup.md): Windows, Linux, macOS에서 설치하는 방법, VST3, SFZ, 신뢰 목록
- [sources-and-rights.md](skills/music-production/references/sources-and-rights.md): 외부 악보, MIDI, 샘플을 쓸 때
- [CHANGELOG.md](CHANGELOG.md): 버전마다 바뀐 점

모두 영어로 쓰여 있습니다.

## 기여

버그 보고, 들어 본 소감, 음원 제안은 [Issues](https://github.com/owoevan-dev/music-skill/issues)에서 환영합니다. 사용법 질문과 아이디어는 [Discussions](https://github.com/owoevan-dev/music-skill/discussions)에 남겨 주세요. 이 스킬로 만든 음악과 플러그인도 그곳에서 공유할 수 있습니다. 문서와 번역에 대한 Pull Request도 환영합니다. 지금 받고 있는 범위와 진행 방식은 [CONTRIBUTING.md](CONTRIBUTING.md)에 있습니다.

## 감사의 말

music-skill의 소리는 많은 분이 공개해 준 작업에 기대고 있습니다. Claes Johanson과 Surge Synth Team, Surge XT의 프리셋을 만든 모든 분, Salamander 피아노를 녹음한 Alexander Holm과 그 FLAC 판을 만든 kinwie, 녹음을 제공한 Versilian Studios, Ivy Audio, Karoryfer Samples, FreePats, Andrea Biasior, Jeff Learman, 아이오와 대학교 전자음악 스튜디오, sfzinstruments 프로젝트, Karoryfer x bigcat 첼로 음원을 함께 만든 bigcat instruments, MS Basic의 바탕이 된 사운드폰트를 만든 Frank Wen, Michael Cowgill, S. Christian Collins, Airwindows를 만든 Chris Johnson, 그리고 FluidSynth, FFmpeg, NumPy, pedalboard, MuseScore의 개발자 여러분께 감사드립니다. 전체 목록과 출처, 라이선스는 [THIRD_PARTY.md](THIRD_PARTY.md)에 있습니다. 이름이 실렸다고 해서 이 프로젝트에 참여했거나 이를 지지한다는 뜻은 아닙니다.

## 라이선스

이 프로젝트 자체의 코드와 문서는 아래에 적은 세 플러그인 호스트를 제외하고 [MIT](LICENSE)입니다. 서드파티 데이터, 그 측정값, 인용한 발췌문은 각자의 조건을 따르며 [THIRD_PARTY.md](THIRD_PARTY.md)에 정리되어 있습니다. 예제 녹음과 곡은 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)으로 퍼블릭 도메인에 공개합니다. 서드파티 도구와 음원은 각자의 라이선스를 따르며 이 저장소에는 포함하지 않습니다. 도구와 기본 음원 MS Basic은 배포처에서, 추가로 설치하는 음원 32종은 기본적으로 이 프로젝트의 릴리스에서 내려받습니다(26종은 배포처의 샘플로 구성, 6종은 FreePats 파일을 그대로 다시 묶은 것). `skills/music-production/scripts/surge_host.py`와 `surgefx_host.py`는 그것들이 실행하는 Surge XT, Surge XT Effects와 같은 GPL-3.0-or-later이며, 사용자가 설정한 VST3 플러그인을 실행하는 범용 호스트 `vst3_host.py`도 같습니다(이들을 불러오는 pedalboard는 GPL-3.0). 예제 그림은 각 프로젝트 파일에서 코드로 그린 것이고(그림의 글자는 Noto Sans TC, SIL Open Font License), 로고의 글자는 Noto Serif TC(SIL Open Font License)를 아웃라인으로 바꾼 것입니다. VST는 Steinberg Media Technologies GmbH의 등록 상표입니다.
