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

간단히 말해, music-skill은 [Agent Skill](https://agentskills.io) 형태로 설치하지만, 실제로는 AI 에이전트가 움직이는 완전한 음악 제작 시스템입니다. 악보를 쓰고, 검토하고, 연주하고, 렌더링하고, 믹싱과 마스터링까지 끝까지 해냅니다.

모든 음은 에이전트가 직접 쓰고, 오디오 생성 모델은 전혀 쓰지 않습니다. 그래서 받는 것은 MP3 하나가 아닙니다. WAV, MIDI, 파트별 스템, 그리고 프로젝트 파일 전체까지 받습니다. 마음에 들지 않는 음이 있으면 그 음만 고쳐서 다시 렌더링하면 됩니다.

https://github.com/user-attachments/assets/a9705e16-6e01-4dbc-8bc5-117e2d6fb41f

## 이것은 무엇이고, 무엇이 아닌가

| 이것은 | 이것이 아닌 것 |
|---|---|
| 요청부터 마스터까지 이어지는 완전한 제작 과정 | 문장 하나를 넣으면 바로 오디오를 생성하는 도구 |
| 모든 음을 고칠 수 있는 프로젝트 파일과 MIDI, 스템 | 노래하거나 가사를 쓰는 도구(지금은 기악만) |
| 곡마다 하는 악보 검토와 믹스 측정, 소프트웨어 자체의 자동 테스트 350가지 이상 | ‘좋은 곡이에요’라고 말해 주는 것: 좋은지는 사람이 들어 봐야 압니다 |
| 플러그인, VST3, SFZ로 확장할 수 있는 플랫폼 | 내장 음색만 쓸 수 있는 닫힌 도구 |

## 할 수 있는 것

- **작곡**: 피아노, 관현악, 록, 재즈, 일렉트로닉, lo-fi, 게임과 애니메이션 음악마다 작곡 가이드가 있습니다. 최대 30분, 64개 파트까지 쓸 수 있고 박자와 템포도 바꿀 수 있습니다. 모든 곡은 무작위로 뽑은 단어 열두 개에서 시작합니다. 에이전트가 그 단어들과 요청을 하나의 장면으로 엮고, 요청이 정하지 않은 것은 그 장면이 정하므로, 같은 요청으로 만든 두 곡도 덜 비슷해집니다. 단어를 직접 주거나, 단어 없이 만들 수도 있습니다.
- **음색**: 샘플링 음원 32종(피아노, 관현악, 밴드, 세계 악기……), 내장 신시사이저와 드럼 머신, 그리고 Surge Synth Team이 개발하는 Surge XT와 3,008개 프리셋. 0.14부터는 내 VST3 악기와 이펙트, SFZ 음원도 그대로 쓸 수 있고, 0.18부터는 내가 녹음한 소리와 효과음을 곡 안에 넣을 수도 있습니다.
- **연주**: 기계처럼 딱딱한 리듬이 아닙니다. 연주자마다 타이밍과 세기가 조금씩 흔들리고, 화음의 음은 동시에 울리지 않으며, 멜로디는 레가토로, 기타는 벤딩으로 연주할 수 있습니다.
- **믹싱과 마스터링**: 버스, 리버브, 사이드체인, 템포에 맞춘 딜레이, 필터 스윕, Surge XT의 이펙트와 그 안의 75가지 Airwindows 알고리즘을 쓸 수 있고, 마지막에는 정한 목표 음량을 기준으로 마스터링합니다.
- **검사**: `review`는 악보의 문제(귀에 거슬리는 음정, 평행 5도·8도, 계획과 맞지 않는 곳)를 묻고, `analyze`는 음량과 스펙트럼을 재며, `compare`는 두 버전 사이에 무엇이 바뀌었는지 알려 줍니다.
- **출력**: MP3, WAV, FLAC, MIDI, 스템. 게임용 루프(루프 포인트를 파일에 기록). 피아노 롤 영상도 만들 수 있습니다.

## 직접 확장하기(0.14 새 기능)

이번 버전부터 music-skill은 정해진 도구 모음이 아니라, 계속 자랄 수 있는 플랫폼이 되었습니다.

- **플러그인 만들기**: 스타일 팩, 신시사이저와 Surge XT 프리셋, 음원을 내려받는 레시피, 악기 편성, 리듬 패턴, 처리 도구를 모두 플러그인으로 만들어 내 GitHub 저장소에 두면, 다른 사람이 명령 하나로 설치할 수 있습니다. 더 나아가 프로그램을 실행하는 플러그인도 만들 수 있습니다. 렌더링 결과를 영상으로 만드는 명령이 한 예이고, 0.18부터는 음표 쓰기를 돕는 함수, 악보 검토에서 따로 던지는 질문, 악기와 이펙트도 만들 수 있습니다. 만드는 법은 [plugins.md](skills/music-production/references/plugins.md)에, 템플릿은 [plugin-example](skills/music-production/references/plugin-example/)에 있습니다. 완성된 예가 보고 싶다면 시연용 프로젝트 [chuuni-titles](https://github.com/owoevan-dev/chuuni-titles)를 참고하세요. 곡에 중2병 제목을 하나 더 붙여 주는 플러그인입니다.
- **내 VST3 연결하기**(지금까지는 Windows에서만 실제로 시험했습니다): 가지고 있는 신시사이저와 이펙트를 쓸 수 있습니다. 에이전트는 소리를 들을 수 없으므로, 먼저 호환성 검사를 해서 소리가 안 나는 음이 있는지, 한 옥타브 어긋나지 않았는지, 피치 벤드 범위가 맞는지를 잰 다음 `review`에 넘깁니다. [setup.md](skills/music-production/references/setup.md#vst3-instruments)를 보세요.
- **SFZ 음원**: 무료 SFZ 피아노와 관현악 음원이 많이 있고, sfizz로 그대로 연주할 수 있습니다. [setup.md](skills/music-production/references/setup.md#sfz-instruments-sfizz)를 보세요.

안전도 챙겼습니다. 스킬은 에이전트에게 당신이 요청할 때만 플러그인을 설치하거나 켜도록 합니다. 버전은 고정되고, 모든 파일은 해시로 확인합니다. 프로그램을 실행하는 플러그인은 처음에는 꺼져 있고, `--code`로 켜야만 실행됩니다. 켠 플러그인은 당신의 권한으로 실행되고 샌드박스가 없으므로, 믿을 수 있는 작성자의 플러그인만 설치하세요.

플러그인 인터페이스(버전 1)는 스킬과 함께 바뀝니다. 무엇이 바뀌었고 플러그인 작성자가 무엇을 고쳐야 하는지는 그때마다 [변경 기록](CHANGELOG.md)에 적습니다. 플러그인을 쓰지 않는 곡은 어떤 플러그인을 설치해 두었든 똑같이 렌더링됩니다.

> **덧붙이는 이야기**: 메인테이너는 원래 0.6~0.8쯤에서 1.0으로 넘어갈 생각이었지만, 매번 한 버전을 다 끝내기도 전에 새로운 아이디어가 떠올라서 어느새 0.20까지 왔습니다. 직접 만든 플러그인을 지원하게 된 것도 같은 이유입니다. 메인테이너에게는 아이디어가 아직 많이 남아 있는데, 전부 music-skill에 넣으면 0.30을 넘길 때까지 이어질 테고 너무 무거워질 것입니다. 그래서 나중에 따로 만들 수 있도록 확장할 자리를 먼저 마련했습니다. 관심이 있다면 원하는 플러그인을 자유롭게 만들어 보세요. music-skill이 더 안정되면 받아들이는 Pull Request의 범위도 차츰 넓혀 갈 예정입니다(현재 범위는 [CONTRIBUTING.md](CONTRIBUTING.md)에 있습니다).

## 모델이 중요합니다

모든 음을 에이전트가 쓰므로 모델이 매우 중요합니다. Claude Opus나 Sonnet을 권하며, 아래 예시는 모두 Claude Opus 5.6이 만들었습니다. 같은 요청에서 메인테이너는 Codex CLI로 쓴 GPT-6.3 Astra보다 Claude 모델의 곡을 더 좋아했습니다. 한 사람의 판단이며 벤치마크가 아닙니다. 스킬 자체는 어느 모델로도 똑같이 동작합니다. 직접 비교해 보고 싶다면, 릴리스 [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5)에 0.7.0 때 여섯 모델이 한 곡씩 만든 예시가 있어 바로 들어 볼 수 있습니다.

## 들어 보기

Claude Opus 5.6이 xhigh 또는 max effort로, 0.17.0을 써서 만든 열여덟 곡 가운데 메인테이너가 고른 여섯 곡입니다. 각 곡은 요청 하나로 한 번에 만들었습니다. 요청은 스타일과 악기와 대략의 구성(피아노 솔로 세 곡은 각 부분의 내용까지)을 정하고, 메인테이너가 이전 곡들에서 좋아한 점을 알려 주었으며, 여러 차례 고쳐 쓰도록 했습니다. 곡 제목과 요청이 정하지 않은 부분은 에이전트가 스스로 정했고, 모든 음을 직접 썼으며, 검토와 수정도 스스로 했습니다. 작곡하는 동안 음악에 의견을 낸 사람은 없었고, 에이전트가 쓴 음표는 아무도 고치지 않았습니다. 녹음은 0.18.0으로 다시 렌더링했으며, 이전 피아노로 연주하던 파트는 음량을 거의 그대로 두고 Salamander로 바꾸었습니다. 각 곡의 페이지에는 무엇을 요청했는지, 그리고 뽑은 단어 열두 개와 에이전트가 그것으로 엮은 장면이 실려 있습니다.

<table>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3"><img src="docs/images/twenty-called-nineteen-answered.jpg" alt="《Twenty Called, Nineteen Answered》의 피아노 롤 한 장면"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3">《Twenty Called, Nineteen Answered》</a></b><br>피들과 발현악기와 핸드 드럼의 배틀 포크, 4:22<br><sub><a href="examples/twenty-called-nineteen-answered">만든 과정</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="《While the Ink Is Still Wet》의 피아노 롤 한 장면"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">《While the Ink Is Still Wet》</a></b><br>얼후가 이끄는 중국풍 무언가, 4:20<br><sub><a href="examples/while-the-ink-is-still-wet">만든 과정</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3"><img src="docs/images/nettlewing.jpg" alt="《Nettlewing》의 피아노 롤 한 장면"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3">《Nettlewing》</a></b><br>콘서트 피아노와 현악의 드럼 앤 베이스, 3:52<br><sub><a href="examples/nettlewing">만든 과정</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3"><img src="docs/images/whale-on-a-pin.jpg" alt="《Whale on a Pin》의 피아노 롤 한 장면"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3">《Whale on a Pin》</a></b><br>피아노 솔로, 두 손을 위해 편곡한 어두운 록, 4:10<br><sub><a href="examples/whale-on-a-pin">만든 과정</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3"><img src="docs/images/homeward-by-squid-light.jpg" alt="《Homeward by Squid-Light》의 피아노 롤 한 장면"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3">《Homeward by Squid-Light》</a></b><br>피아노 솔로, 애니송 피아노 편곡 방식의 느린 발라드, 4:56<br><sub><a href="examples/homeward-by-squid-light">만든 과정</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3"><img src="docs/images/the-dandelion-strikes-twelve.jpg" alt="《The Dandelion Strikes Twelve》의 피아노 롤 한 장면"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3">《The Dandelion Strikes Twelve》</a></b><br>피아노 솔로, 변주가 있는 연주회용 왈츠, 5:25<br><sub><a href="examples/the-dandelion-strikes-twelve">만든 과정</a></sub></td>
</tr>
</table>

곡과 녹음은 CC0입니다. 녹음은 MP3 파일이며 릴리스 [examples-7](https://github.com/owoevan-dev/music-skill/releases/tag/examples-7)에 있습니다. 0.12.0의 아홉 곡(Claude Opus 5.5)은 [examples-6](https://github.com/owoevan-dev/music-skill/releases/tag/examples-6)에, 0.7.0의 여섯 곡(모델마다 한 곡)은 [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5)에 있습니다. [Before and after](examples/before-after)는 짧은 곡의 음 하나를 바꾸고, 렌더링에서 함께 바뀐 모든 것을 `compare`로 보여 줍니다. 그 파트, 그 버스, 리버브 꼬리, 마스터입니다.

## 빠른 시작

1. 스킬을 설치합니다. Claude Code에서는:

   ```
   /plugin marketplace add owoevan-dev/music-skill
   /plugin install music-skill@music-skill
   ```

   Codex CLI에서는 `codex plugin marketplace add owoevan-dev/music-skill` 다음에 `codex plugin add music-skill@music-skill`. 다른 에이전트에서는 `npx skills add owoevan-dev/music-skill`.
2. 에이전트에게 렌더링 도구와 음원 설치를 부탁합니다. [설치](#install)의 명령을 실행하며, 내려받기는 약 4 GB이고 저희 테스트 컴퓨터에서는 그 뒤로 약 5분 걸렸습니다.
3. 평소 말투로 곡을 부탁합니다.

   > 내 RPG에 쓸 1분짜리 반복되는 마을 테마를 써 줘. 리코더, 하프, 부드러운 현악으로.

MP3와 WAV, MIDI, 파트별 스템, 더하면 믹스가 되는 버스와 리버브 리턴, 프로젝트 파일을 받습니다.

### 얼마나 걸리나

얼마나 공들일지는 평소 말투로 말하면 됩니다([각각의 진행 방식](skills/music-production/SKILL.md#how-much-work)):

| 이렇게 말하면 | 이렇게 나옵니다 | 저희 실측 |
|---|---|---|
| "빨리", "몇 분 안에", "우선 초안부터 들어 보고 싶어" | 짧은 곡(길이를 말하지 않으면 약 1분)을 한 번에 씁니다. 악보를 점검한 뒤 한 번 렌더링하고, 문제가 있을 때만 다시 합니다 | 5~10분 |
| 따로 말하지 않으면 | 단계를 밟아 쓰고, 한두 번 수정합니다 | 10~30분 |
| "공들여서", "다듬어 줘", 또는 수정 횟수 | 더 고칠 곳이 없을 때까지, 또는 말한 횟수만큼 수정합니다 | 몇 시간(예전에 여러 번 다듬은 곡) |

첫 버전은 렌더링되는 대로 들을 수 있습니다. 빨리 만든 곡은 수정을 따로 더 거치지 않아 더 거칠지만, 나중에 이어서 부탁할 수 있습니다. 앞의 두 소요 시간은 Claude Opus 5.6(high effort)을 PC 한 대에서 돌린 결과입니다. effort 설정에 따라 크게 달라져서, 같은 요청도 max에서는 2.3배 걸렸습니다.

늘 같은 방식으로 하고 싶다면 "앞으로 따로 말하지 않으면 빨리 만들어 줘"처럼 한 번만 말하면 됩니다. 에이전트가 매번 읽는 파일(Claude Code는 `~/.claude/CLAUDE.md`, Codex는 `~/.codex/AGENTS.md`)에 한 줄을 적어 두므로, 에이전트마다 한 번씩 말해야 합니다. 곡마다 따로 말하면 그 말이 우선합니다.

> **게임을 만들고 있나요?** [sfx-skill](https://github.com/owoevan-dev/sfx-skill)은 같은 방식으로 효과음을 디자인합니다. 모든 소리는 편집할 수 있는 레이어로 이루어지고, 오디오 생성 모델을 쓰지 않으며, Godot, Unity, Unreal, Roblox, 웹용으로 내보낼 수 있습니다.

## 그냥 생성하면 안 되나요?

| | 텍스트로 음악을 만드는 모델 | music-skill |
|---|---|---|
| 음 하나 바꾸기 | 곡 전체나 일부를 다시 생성 | 그 음을 고치고, 영향 없는 파트는 캐시를 쓸 수 있음 |
| 받는 것 | 오디오 파일 | 오디오, MIDI, 파트별 스템, 프로젝트 |
| 소리의 출처 | 모델 내부 | 녹음된 실제 악기와 신시사이저, 각각 라이선스 명시 |
| 장면이나 스테이지에 맞추기 | 대략 | 마디 단위: 루프 지점, 히트 포인트, 정확한 길이 |
| 같은 곡을 다시 | 새로 생성 | 같은 컴퓨터라면 같은 프로젝트에서 같은 소리 (Surge XT 및 출력이 매번 달라지는 VST3 플러그인·music-skill 플러그인 제외) |

Claude 같은 에이전트가 이미 영상을 편집하거나 게임을 만들고 있다면, 음악이 무엇에 맞춰야 하는지 이미 알고 있습니다. 장면마다의 길이, 컷이 바뀌는 지점, 내레이션이 시작되는 때, 스테이지가 반복되는 방식입니다. 그 숫자에 맞춰 곡을 씁니다. 공개되는 순간에 고조가 정점에 닿게 하고, 내레이션 아래에서는 음악을 낮추고, 루프를 스테이지 길이에 맞춥니다. 편집이 바뀌면 움직인 마디만 다시 씁니다.

## 모델에게 MIDI를 쓰게 하는 것과 무엇이 다른가요?

MIDI 파일에는 음표와 연주 지시가 들어 있지만 소리는 없습니다. 어떻게 들릴지는 재생하는 악기와 설정에 달려 있습니다. music-skill은 음표에서 시작해 완성된 녹음까지 만듭니다.

| | 모델이 쓴 MIDI 파일 | music-skill |
|---|---|---|
| 소리 | 자체 소리가 없음: 재생 환경과 그 설정에 달림 | 녹음된 실제 악기, Surge XT 음색, 신시사이저 가운데 파트마다 골라 오디오로 렌더링 |
| 연주 | 모델이 입력한 타이밍, 벨로시티, 컨트롤러 | 연주자마다의 타이밍, 세기, 스윙, 레가토, 벤딩 |
| 믹싱과 마스터링 | 렌더링된 믹스나 마스터가 없음 | 버스, EQ, 컴프레서, 리버브, 사이드체인, 딜레이. 정한 목표 음량을 기준으로 마스터링 |
| 악기와의 맞춤 | 파일 자체에는 악기 적합성 검사 기능이 없음 | 음표를 샘플 음색에 샘플이 있는 건반과 대조하고, 수치가 있는 신시사이저 음색은 `review`가 느린 어택과 지속음 파트에서 너무 이른 감쇠를 짚어 줄 수 있음 |
| 쓰는 방식 | 파일만으로는 알 수 없음 | 먼저 계획, 그다음 질문에 답함: `review`가 악보를 계획에 비추어 질문하고, 에이전트가 고치거나 판단을 기록 |
| 받는 것 | MIDI 파일 하나 | WAV, FLAC, MP3, 파트별 스템, 프로젝트, MIDI. 반복되는 곡에는 루프 지점을 적고 끝의 잔향을 루프 시작 부분으로 접어 넣은 WAV |
| 음 하나 바꾸기 | 파일을 고침. 어떻게 들릴지는 여전히 재생 환경에 달림 | 다시 렌더링: 입력이 바뀌지 않은 파트는 캐시된 오디오를 다시 쓸 수 있고, `compare`가 무엇이 바뀌었는지 알려 줌 |

## 작동 방식

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.ko-dark.svg">
    <img src="docs/images/pipeline.ko.svg" alt="쓰기, 검토, 연주, 렌더링, 믹스, 측정" width="900">
  </picture>
</p>

<details>
<summary><b>여섯 단계 자세히</b></summary>

1. **쓰기**: 에이전트는 먼저 요청이 무엇을 바라는지 확정한 뒤, 이 곡을 위해 단어 열두 개를 무작위로 뽑고 요청과 열두 단어를 모두 하나의 전체(하나의 장면이나 이야기)로 엮습니다. 요청이 정하지 않은 것, 곧 곡 제목과 형식과 음색은 이 전체가 정합니다. 이어서 계획(무엇이 이 곡을 알아보게 하는지, 절정은 어디에 무엇으로 두는지, 각 섹션에서 무엇을 하는지)을 쓰고, 그다음 프로젝트 파일을 씁니다. 각 음의 음높이와 길이는 악보에, 연주 방식(벨로시티, 타이밍, 떼는 시점)은 따로 기록합니다. 긴 곡은 보통 에이전트가 짧은 Python 스크립트를 써서 만들기 때문에, 보이싱과 베이스 라인, 드럼 패턴을 읽기도 고치기도 쉽습니다. `studio.py start`가 그 첫 버전을 씁니다. 섹션과 파트에 이름이 붙고, 파트마다 악기를 설치된 음원에서 찾아 두며, 장부 정리는 작은 빌더가 맡습니다(바뀌지 않는 음표 ID, 각 음의 연주 방식, 각 음이 그 악기에 샘플이 있는 건반에 있는지 확인). 섹션마다 박자를 바꿀 수 있고, 대부분의 스타일에는 작곡 어휘(`studio.py vocabulary`)가 있어, 공개 자료에 기록된 화성 진행, 종지, 텍스처, 리듬이 모여 있고 에이전트가 골라 쓰거나 변형할 수 있습니다.
2. **악보 검토**: `review`는 먼저 악보에서 센 표 세 개(섹션마다 울리는 파트, 코드가 바뀌는 빈도, 멜로디의 리듬)를 보여 주고, 악보를 계획과 맞대어 어긋나는 곳을 묻습니다. 파트끼리 계속 울리는 단2도·단9도를 목록으로 보여 주고, 적힌 코드에서 벗어난 음에는 경과음·계류음 같은 비화성음의 이름을 붙여 순차 진행으로 해결되지 않는 음을 묻습니다. 독립된 성부 사이의 연속 5도·8도와 너무 낮은 음역의 좁은 음정도 짚어 줍니다. 모든 질문에는 식별자가 있고, 그것으로 시작하는 서면 결정이 그 질문에 대한 답이 됩니다. 끝까지 남은 질문은 결과물을 넘길 때 알려 줍니다.
3. **연주**: 연주 모델이 사람이 연주할 때 생기는 어긋남을 더합니다. 연주자마다 타이밍과 음량이 천천히 흔들리고, 베이스는 살짝 뒤에 붙고, 프레이즈에는 둥근 억양이 생기며, 화음의 음들은 동시에 눌리지도 동시에 떼어지지도 않습니다. 샘플링한 멜로디는 레가토로 잇거나 벤딩할 수 있습니다. 새 곡은 렌더링할 때 기본 연주도 적용됩니다(각각 끌 수 있습니다). 모든 파트가 함께 쓰는 템포 흐름이 프레이즈 끝, 각 섹션 앞, 곡의 끝에서 조금 느려지고, 지속음은 부풀어 오르며, 피아노는 화성에 맞춰 페달을 밟고 멜로디를 도드라지게 하고, 기타 화음은 스트럼으로 치고, 드럼의 백비트는 살짝 뒤에 놓이고, 하이햇과 라이드는 한 타 한 타의 세기가 조금씩 다릅니다. 무엇을 적용했는지는 렌더링 결과에 기록됩니다.
4. **렌더링**: FluidSynth가 라이선스가 분명한 SoundFont 음원으로 샘플 음원 파트를 각자의 악기로 연주합니다. 일렉트로닉 파트는 내장 신시사이저와 드럼 머신, 또는 Surge XT 신시사이저의 프리셋으로 연주합니다. 일렉트릭 기타와 베이스는 줄마다 따로 연주할 수 있고, 팜 뮤트와 데드 노트도 쓸 수 있으며, 기타용 다섯 가지와 베이스용 한 가지 앰프 음색을 거쳐 소리 냅니다. 목록에 있는 19개 프리셋의 지속되는 독주 파트는 고유한 악기(`character`)를 요청할 수도 있습니다. 녹음된 각 음을 배음과 노이즈 모델로 다시 만들되 각 음의 어택은 녹음 그대로 둡니다. 목적을 밝힌 메이크오버(makeover)도 고를 수 있습니다. 둘 다 기본으로는 쓰이지 않습니다. 0.14부터는 내 VST3 악기나 sfizz를 통한 SFZ 음원으로도 연주할 수 있습니다.
5. **믹싱과 마스터링**: 각 파트는 드럼, 베이스, 리듬, 앙상블, 멜로디 버스와 자동으로 만든 네 가지 리버브를 거쳐, 마스터 처리로 프로젝트의 목표 라우드니스(새 곡은 스트리밍에서 흔히 쓰는 −14 LUFS), 트루 피크 −1 dBTP 이하로 마무리됩니다. 새 믹스 규칙에서는 멜로디가 적어 넣은 음량 가까이에 유지됩니다. 관현악곡은 연주자 바로 곁에서 홀의 객석까지 얼마나 가까이 들릴지를 지정할 수 있습니다. 각 파트에는 EQ, 컴프레서, 노이즈 게이트와 이펙트(Surge XT의 리버브, 코러스, 플랜저, 페이저, 로터리 스피커, 디스토션, 딜레이, 테이프, 그래뉼러, 링 모듈레이터, 주파수 시프터, 그리고 그 안에 든 Airwindows 알고리즘 75가지 등)를 따로 걸 수 있고, Surge XT 이펙트를 건 뒤에는 파트가 이펙트에 들어가기 전의 음량으로 돌아옵니다. 첫 렌더링 전에 에이전트가 모든 파트를 점검해 저음을 어느 파트가 맡을지 정하고, 각 파트의 처리를 역할과 스타일에 맞춰 한 번만 정합니다. 각 도구가 하는 일과 그 스타일에 대해 공개된 자료가 기록한 쓰임새를 담은 카탈로그(`studio.py effects`)에서 고릅니다. 관현악과 오르간 음악은 컴프레서를 거치지 않고 셈여림의 폭을 그대로 살릴 수 있습니다. 일렉트로닉 음악에는 사이드체인 더킹, 템포에 맞춘 딜레이, 필터 스윕, 클럽용으로 크게 만든 마스터를 더할 수 있습니다. 파트를 스테레오 안에서 움직일 수 있고, 각 파트를 머리 둘레의 방향에 놓은 헤드폰용 버전도 함께 만들 수 있습니다. 0.14부터는 파트의 이펙트 체인에 내 VST3 이펙트도 넣을 수 있습니다.
6. **측정**: `analyze`는 구간마다 음량, 스펙트럼, 스테레오 이미지, 멜로디가 반주보다 얼마나 앞에 있는지를 재고, 마스터의 음색 균형을 상업 녹음에 대해 공개된 측정값이나 사용자가 고른 녹음과 비교합니다. 숫자는 문제가 있는 곳을 가리킬 뿐, 듣는 일을 대신하지는 못합니다.

음 하나를 바꾸면 그 파트를 다시 합성합니다. 파트가 의존하는 것(자신의 음표, 연주, 믹스, 연주되는 템포, 더킹이 따르는 파트 등)이 하나도 바뀌지 않았으면 DAW의 프리즈한 트랙처럼 캐시에 있는 처리된 스템을 그대로 씁니다. 기본 연주를 쓰는 곡에서는 모든 파트가 함께 쓰는 템포 흐름을 움직이는 수정(멜로디의 음 하나로도 일어날 수 있습니다)이면 다른 파트도 다시 합성합니다. 렌더링할 때마다 모든 파트로 믹스를 다시 하므로, 공유 리버브와 그 꼬리, 마스터도 변경을 따라갑니다. 수정은 한 번마다 `round` 하나로 합니다. 악보를 검사하고, 드래프트(같은 소리에서 납품에만 필요한 파일을 뺀 것)를 렌더링하고, 측정하고, 이전 회차와 비교하며, 단계마다 짧은 요약을 냅니다. `compare`는 두 렌더링의 차이를 보여 줍니다. 어떤 파트를 다시 합성했는지, 어떤 스템·버스·리버브 리턴이 어디서 얼마나 바뀌었는지입니다.

게임용 프로젝트는 루프로 만들 수 있습니다. 렌더링할 때 잔향 꼬리를 루프 시작 부분에 겹쳐 넣고, Godot와 RPG Maker가 읽는 형식으로 루프 지점을 WAV와 Ogg 파일에 기록하고, WAV에는 섹션마다 큐 포인트도 붙입니다. 루프를 여러 레이어로 나눌 수도 있으며, 모든 레이어를 더하면 마스터링 전 믹스가 되므로 게임의 긴장감에 따라 소리를 겹쳐 쌓을 수 있습니다.

곡을 보여 주고 싶을 때는 `studio.py video`가 렌더링을 스크롤되는 피아노 롤 영상으로 만들고, 마스터를 소리로 붙입니다. 음표는 연주된 그대로 놓이고, 파트마다 범례에 이름이 나오며 소리 나는 동안 밝아집니다(대편성에서 다 들어가지 않는 이름은 "+N more"로 묶어 개수만 보여 줍니다). 기본값은 10 MB 이하(GitHub에 영상을 올릴 수 있는 크기)입니다. `studio.py still`은 그 한 순간을 그림으로 그립니다.

</details>

## 더 알아보기

<a id="install"></a>

<details>
<summary><b>설치</b></summary>

**실행되는 곳.** 자신의 컴퓨터에서 명령을 실행할 수 있는 에이전트를 통해 사용합니다. Claude Code와 Codex에서 테스트했습니다. 설정에는 인터넷 연결이 한 번 필요하고, 설치 폴더는 다음 세션에서도 쓸 수 있도록 남습니다. 크기는 약 1 GB부터 모든 음원을 설치했을 때의 약 15 GB까지입니다. claude.ai 채팅과 Cowork에서는 테스트하지 않았습니다. 오프라인이거나 대화마다 초기화되는 샌드박스에서는 설정을 유지할 수 없습니다.

**Claude Code**

```
/plugin marketplace add owoevan-dev/music-skill
/plugin install music-skill@music-skill
```

업데이트: `/plugin`의 Installed 탭에서 이 플러그인을 열어 **Update now**를 고르거나, 셸에서 `claude plugin update music-skill@music-skill`을 실행합니다. 서드파티 마켓플레이스는 `/plugin`의 Marketplaces 탭에서 켜지 않으면 저절로 업데이트되지 않습니다.

**Codex CLI**

```
codex plugin marketplace add owoevan-dev/music-skill
codex plugin add music-skill@music-skill
```

업데이트: `codex plugin marketplace upgrade music-skill` 다음에 `codex plugin add music-skill@music-skill`을 다시 실행합니다.

**그 밖의 에이전트**

```
npx skills add owoevan-dev/music-skill
```

업데이트: `npx skills update`.

`skills/music-production` 폴더를 에이전트의 스킬 폴더에 복사해도 됩니다.

**렌더링 도구**(컴퓨터마다 한 번만, 에이전트에게 맡겨도 됩니다) 명령의 `<folder>`는 직접 고르는 폴더로, 스킬 자체의 폴더 밖에 둡니다. 설정한 내용은 그곳에 남습니다. 이후 세션은 설정 파일을 `~/.music-skill/`과 `MUSIC_SKILL_CONFIG`가 가리키는 곳에서만 찾습니다. 방법은 [setup.md](skills/music-production/references/setup.md#where-later-sessions-find-the-configuration)에 있습니다.

Python 3.10 이상과 NumPy가 필요합니다. Linux와 macOS에서는 가상 환경을 쓰면 NumPy를 시스템 Python과 분리할 수 있고, 아래 명령도 `python`으로 실행됩니다(Debian과 Ubuntu에서는 먼저 `sudo apt install python3-venv`).

```
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
```

피아노 롤 영상과 그림에는 Pillow가 따로 필요합니다(설치 과정에서는 설치하지 않습니다): `python -m pip install pillow`.

Windows x64에서는 고정된 버전의 FluidSynth와 FFmpeg 포터블 빌드, 그리고 Surge XT 신시사이저와 같은 아카이브에 든 이펙트(Surge XT Effects), 이들을 실행하는 플러그인 호스트(약 55 MB), 그리고 Surge의 패치 3,008개(약 217 MB)를 내려받습니다. `--no-surge-catalog`를 붙이면 측정으로 고른 기본 패치 50개만 설치하고, `--no-surge`를 붙이면 Surge 전체를 뺍니다.

```
python skills/music-production/scripts/bootstrap.py --runtime <folder>/.runtime --config <folder>/local-config.json
```

Linux(Ubuntu 24.04, Debian 13 이상)와 macOS에서는 시스템 패키지를 씁니다. Surge XT와 패치는 Windows와 마찬가지로 자동으로 내려받습니다(Linux는 x86-64만).

```
sudo apt install fluidsynth ffmpeg libarchive-tools        # macOS: brew install fluid-synth ffmpeg
python skills/music-production/scripts/bootstrap.py --system --runtime <folder>/.runtime --config <folder>/local-config.json
```

macOS의 Homebrew `ffmpeg`는 게임 루프의 Ogg 파일(`loop.ogg`)을 만들 수 없습니다. 필요하면 `brew install ffmpeg-full`을 실행하고 bootstrap에 `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"`를 추가하세요.

이어서 음원을 받습니다(이 프로젝트에서 구성한 것). 32종 모두 내려받기는 약 4 GB, 설치 후 약 10 GB입니다. `--delete-sources`를 붙이지 않으면 내려받은 파일이 runtime 폴더에 남으므로 약 14 GB의 여유 공간을 확보하세요. `--only orchestra`, `band`, `world`, `examples`(예제 곡에 쓰인 음원)로 묶음별로, 또는 음원 이름(`--only vcsl,rusty`)으로 따로 설치할 수 있습니다. 설치하지 않은 음원을 쓰는 프로젝트는 그 음원을 설치하는 명령을 알려 주고 멈춥니다. `--from-source`를 붙이면 배포처의 원본 샘플로 직접 구성합니다. `--tier lite`를 붙이면 각 음원의 경량판을 대신 설치합니다. 샘플을 하나씩 Ogg Vorbis로 인코딩해 SoundFont 안에 담은 것으로, 32종 모두 내려받기는 약 1.7 GB, 설치 후 약 1.2 GB입니다. FreePats 음원 6종의 경량판은 설치할 때 그 자리에서 변환합니다. Windows 설정이 고정하는 FFmpeg로는 잠긴 해시와 일치하지만, Linux와 macOS 시스템의 FFmpeg로는 일치하지 않을 수 있고, 그때는 전체판을 그대로 씁니다(경량판이 잠긴 해시와 맞지 않는 음원은 모두 마찬가지입니다). 공간을 아끼기 위한 손실 압축 사본이므로 기본값은 그대로 전체판입니다.

```
python skills/music-production/scripts/fetch_soundbanks.py --config <folder>/local-config.json --runtime <folder>/.runtime --output <folder>/local-config.studio.json
```

GPU도, 계정도, 오디오 모델도 필요 없습니다. 설치 과정에서 내려받는 도구와 음원은 모두 배포처나 이 프로젝트의 릴리스에서 가져오며, 고정된 해시로 확인합니다.

**실행하는 것, 가져오는 것, 보내는 것**: 스킬은 Python 스크립트, FluidSynth, FFmpeg와 설치되어 있다면 Surge XT를 실행하며, 모두 사용자의 컴퓨터에서 동작하고 렌더링은 오프라인으로 합니다. 사용자가 추가했다면 설정 파일에 지정한 VST3 플러그인과 `sfizz_render`, 코드 실행을 켠 music-skill 플러그인(`plugin enable --code`)의 코드(명령, 그리고 0.18부터는 함수, 검토 질문, 악기, 이펙트)도 실행하며, 이것들은 사용자의 권한으로 실행됩니다. 스킬 자체의 다운로더는 도구와 음원을 github.com과 GitHub의 다운로드 호스트(api.github.com, raw.githubusercontent.com, objects.githubusercontent.com, release-assets.githubusercontent.com, 그리고 플러그인 압축 파일이 있는 codeload.github.com. 스킬은 에이전트에게 `plugin add`와, 신뢰 목록의 항목을 받는 `install`을 사용자가 요청할 때만 실행하도록 합니다)에서, Surge XT용 pedalboard wheel을 PyPI의 파일 호스트(files.pythonhosted.org)에서, 그리고 음원을 원본 녹음에서 빌드할 때만 아이오와 대학교의 theremin.music.uiowa.edu에서만 받으며, 다른 호스트로의 리디렉션은 거부합니다. 유일한 예외는 플러그인의 음원으로, `plugin fetch`가 사용자가 요청할 때만 레시피가 지정한 호스트(작성자 자신의 사이트)에서 받고, 그 호스트가 HTTPS로 넘겨주는 호스트도 하나하나 표시하며 받아들입니다. 설치 프로그램은 pedalboard wheel을 고정된 크기와 SHA-256으로 확인한 뒤 pip가 그 파일을 오프라인으로 설치하게 합니다. NumPy는 pip로 받으며, pip에 다른 패키지 인덱스를 설정하지 않았다면 PyPI에서 받습니다. 아무것도 보내지 않습니다. 텔레메트리도, 계정도, 업로드도 없습니다([PRIVACY.md](PRIVACY.md)).

</details>

<details>
<summary><b>사용법</b></summary>

에이전트에게 평소 말투로 부탁하면 됩니다.

> 퍼즐 게임 타이틀 화면에 쓸 90초짜리 연주곡을 써 줘. 따뜻하고 조금 아련하게, 피아노와 스트링으로.

> TV 사이즈의 애니메이션 오프닝 풍 곡을 만들어 줘. 기타 밴드에 피아노 멜로디로.

> 비주얼 노벨의 슬픈 장면에 깔 루프 곡을 써 줘. 부드러운 피아노와 첼로로, 글을 읽는 데 방해되지 않게 조용하게.

> 풀 오케스트라로 2분짜리 곡을 써 줘. 해돋이 장면으로, 조용한 호른 솔로에서 오케스트라 전체로.

> 레이싱 게임의 밤 드라이브 장면에 맞는 신스웨이브 곡을 만들어 줘. 100 BPM, 게이트 리버브 스네어, 글라이드하는 리드.

> 비 오는 카페 장면에 보사노바를 써 줘. 나일론 줄 기타, 플루트, 부드러운 드럼으로.

> 무작위 단어 대신 이 단어들로 시작해 줘: 등대, 여객선, 서리.

> 이번 곡은 단어 없이 만들어 줘.

> 완성된 곡을 피아노 롤 영상으로 만들어 줘. 프로젝트 페이지에 올리려고.

> ~/samples/kalimba에 있는 내 샘플(kalimba_C4.wav 같은 이름)로 악기를 만들어서 멜로디에 써 줘.

> 33마디 후렴 멜로디가 너무 바빠. 단순하게 바꿔서 다시 렌더링해 줘.

> 지난 버전에서 뭐가 바뀌었어? 차이를 들려줘.

> MIDI랑 스템도 줘.

> 멜로디는 내가 설치한 VST3 신시사이저로 연주해 줘.

> 이 스타일 팩을 설치하고, 그 스타일로 한 곡 써 줘: https://github.com/<작성자>/<저장소>@<전체 커밋 ID>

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
<summary><b>어디까지 되나요</b></summary>

`selfcheck.py`에는 367가지 검사(렌더링 설정이 없으면 282가지)가 있으며, MIDI 왕복 변환과 압축 파일 안전성부터 실제 렌더링까지 포함합니다. 예를 들어 테스트용 곡에서 음 하나를 고치면 그 파트만 다시 합성되고 `compare`가 그 음부터, 영향이 닿은 파일에서만 차이를 찾는지, 예전의 단일 리버브 믹스가 이전 릴리스를 비트 단위로 재현하는지, 라우드니스 측정이 BS.1770 기준 음을 −3.01 LUFS로 읽는지 확인합니다. CI에서는 Ubuntu(FluidSynth 2.3, FFmpeg 6.1), macOS(FluidSynth 2.6, FFmpeg 9.1), Windows(고정 버전 FluidSynth 2.6.4, FFmpeg 9.0.2와 Surge XT)에서 렌더링을 포함해 이 검사들을 실행합니다.

음악으로서 좋은지는 다른 문제이고, 직접 들어 봐야만 알 수 있습니다. 위의 곡들이 이 저장소가 보여 줄 수 있는 가장 좋은 증거입니다.

</details>

<details>
<summary><b>자주 묻는 질문</b></summary>

**만든 음악을 영상, 게임, 상업 작품에 써도 되나요?** 표준 설치로 만든 음악이라면 됩니다. music-skill이나 스킬이 설치하는 음원의 출처를 표기하지 않아도 됩니다. 직접 추가한 녹음, 악기, 플러그인은 각각의 이용 조건을 확인하고, 요구하는 출처 표기를 함께 실어 주세요. 다른 사람의 파일이나 프리셋이 들어 있는 프로젝트를 공유하기 전에는 공유해도 되는지 확인하세요. MS Basic으로 연주한 음악에는 MIT 라이선스에 따른 의무가 없습니다. FFmpeg, Surge XT, Surge XT Effects의 GPL은 프로그램 자체에 적용될 뿐, 그 프로그램을 거친 음악에는 적용되지 않습니다. 에이전트가 써 준 음악의 저작권을 갖게 되는지는 거주하는 나라의 법과 곡을 만드는 데 얼마나 기여했는지에 달려 있습니다.

**어떤 에이전트에서 쓸 수 있나요?** Agent Skills를 불러오고 Python을 실행할 수 있으며 음표를 직접 쓰는 에이전트라면 됩니다. Claude Code와 Codex CLI에서는 플러그인으로, 다른 에이전트에서는 `npx skills`로 이 스킬을 설치하면 됩니다.

**인터넷이나 GPU가 필요한가요?** GPU는 필요 없습니다. 인터넷은 설치할 때와 나중에 요청한 다운로드(플러그인, 음원)에만 필요하고, 렌더링은 CPU에서 오프라인으로 돌아갑니다. 스킬은 프로젝트 파일을 누구에게도 보내지 않습니다. 에이전트는 읽은 내용을 자기 모델에 보냅니다. 또 코드 실행을 켠 플러그인이나 직접 추가한 VST3 플러그인은 별도의 프로그램이라 스스로 인터넷에 접속할 수 있습니다.

**내 악기를 쓸 수 있나요?** 네, 방법이 여러 가지입니다. SF2 음원(`studio.py add-soundfont`), 내 VST3 악기와 이펙트(`studio.py add-vst3`), sfizz를 통한 SFZ 음원(`studio.py add-sfz`), 직접 녹음한 소리(`soundbank.py folder`가 명령 하나로 음원을 만듭니다). 추가한 것은 각자의 라이선스를 따르니, 작품을 공개하기 전에 확인하세요.

**플러그인을 만들어 공유할 수 있나요?** 네, 그것이 바로 0.14가 노리는 것입니다. 플러그인은 내 저장소에 둡니다. 이 프로젝트는 플러그인을 심사하거나 호스팅하지 않고, 추천하지도 않습니다. 작성자는 Discussions의 [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) 카테고리에서 직접 소개할 수 있습니다. 만드는 법, 템플릿, 검사 명령(`plugin check`)은 [plugins.md](skills/music-production/references/plugins.md)에 있습니다.

</details>

<details>
<summary><b>한계</b></summary>

- 노래를 부르거나 가사를 쓰지는 못합니다.
- 에이전트는 소리를 들을 수 없습니다. `review`와 `analyze`는 문제를 찾을 뿐이고, 좋은지는 사람이 들어 보고 판단합니다. 스킬은 에이전트가 들었다고 말하지 못하게 합니다.
- VST3는 지금까지 Windows에서만 실제로 시험했습니다. 플러그인 창을 열지 않으면 에이전트는 파라미터를 하나씩 설정할 수밖에 없고 결과도 듣지 못하므로, 특정한 음색이 필요하면 플러그인의 프리셋을 쓰거나 직접 창을 열어 맞춰 주세요. 호스트는 템포나 마디 위치를 플러그인에 알려 주지 않으므로, 템포 동기 이펙트는 곡의 템포를 따르지 않습니다.
- sfizz를 신뢰 목록에서 설치할 수 있는 것은 Windows판뿐입니다(`studio.py install sfizz`). Linux와 macOS에서는 `sfizz_render`를 직접 설치하고 `add-tool sfizz`로 지정하세요.
- 음색의 한계는 무료 음원에 달려 있습니다. YR 베이스는 벨로시티가 한 층뿐이고, 현악기는 어택이 느린 편이며, 마림바, 실로폰, 피콜로는 샘플이 드물고, 샘플링 기타의 벤딩은 샘플 전체의 음높이를 바꾸는 방식입니다.
- 스틸 줄 어쿠스틱 기타, 합창, 얼후와 단짠 외의 동아시아 악기 음원은 아직 없습니다. 이런 파트는 MS Basic의 드문드문한 General MIDI 음색이나 직접 추가한 음색을 씁니다.
- Surge XT의 오실레이터는 매번 무작위 위상에서 시작하므로, 같은 Surge 파트도 합성할 때마다 조금씩 다릅니다. Surge XT의 일부 이펙트(Tape 등)와 일부 VST3 플러그인, 일부 music-skill 플러그인도 매번 출력이 달라집니다. 렌더 캐시는 입력이 바뀔 때까지 한 번 렌더링한 결과를 유지합니다. 그 밖의 부분은 같은 컴퓨터에서라면 매번 똑같이 렌더링됩니다.
- 신시사이저나 이펙트 처리 파트가 많은 긴 곡은 메모리를 많이 씁니다. 메모리가 부족하면 렌더러가 동시에 처리하는 파트 수를 자동으로 줄이며, `--jobs`로 지정할 수도 있습니다.
- Linux와 macOS는 시스템의 FluidSynth와 FFmpeg를 쓰므로, Windows의 고정 버전과 샘플이 미세하게 다를 수 있습니다.

</details>

## 문서

| | |
|---|---|
| [SKILL.md](skills/music-production/SKILL.md) | 에이전트가 따르는 작업 순서와 주요 명령 |
| [plugins.md](skills/music-production/references/plugins.md) | 플러그인: 설치, 사용, 직접 만드는 법 |
| [schema.md](skills/music-production/references/schema.md) | 프로젝트 파일: 악보, 연주, 믹스 |
| [arrangement.md](skills/music-production/references/arrangement.md) | 구성, 멜로디, 보이싱, 각 파트의 역할 |
| [performance-and-mix.md](skills/music-production/references/performance-and-mix.md) | 연주, 버스 믹싱 |
| [measuring.md](skills/music-production/references/measuring.md) | `analyze`와 `compare` 읽는 법 |
| [soundbanks.md](skills/music-production/references/soundbanks.md) | 각 음원과 직접 음원을 추가하는 방법. 프리셋, 측정한 버릇, 음원 만들기는 연결된 파일에 |
| [outputs.md](skills/music-production/references/outputs.md) | 각 명령이 쓰는 파일, 키 하나하나와 렌더 폴더 규약 |
| [장르별 가이드](skills/music-production/references) | 일렉트로닉과 테크노, 힙합 비트와 트랩, 재즈, 블루스, 보사노바와 펑크, 록과 메탈, 팝과 발라드, 영화 음악과 호러, 애니메이션 오프닝, 게임과 장면 음악, 오케스트라, 바로크, 오르간, 피아노와 실내악 |
| [setup.md](skills/music-production/references/setup.md) | Windows, Linux, macOS에서 렌더링 도구 설치, VST3, SFZ, 신뢰 목록 |
| [sources-and-rights.md](skills/music-production/references/sources-and-rights.md) | 외부 악보, MIDI, 샘플을 쓸 때 주의할 점 |

문서 본문은 영어로 쓰여 있습니다.

## 기여

버그 보고, 들어 본 소감, 음원 제안은 [Issues](https://github.com/owoevan-dev/music-skill/issues)에서 환영합니다. 사용법 질문과 아이디어는 [Discussions](https://github.com/owoevan-dev/music-skill/discussions)에 남겨 주세요. 이 스킬로 만든 음악도 그곳에서 공유할 수 있습니다. 만든 플러그인은 [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) 카테고리에 올려 주세요. 문서와 번역에 대한 풀 리퀘스트를 환영합니다. 지금 열려 있는 범위와 진행 방식은 [CONTRIBUTING.md](CONTRIBUTING.md)에 있습니다.

## 감사의 말

music-skill의 소리는 많은 분이 공개해 준 작업에 기대고 있습니다. Claes Johanson과 Surge Synth Team, Surge XT의 프리셋을 만든 모든 분, Salamander 피아노를 녹음한 Alexander Holm과 그 FLAC 판을 만든 kinwie, 녹음을 제공한 Versilian Studios, Ivy Audio, Karoryfer Samples, FreePats, Andrea Biasior, Jeff Learman, 아이오와 대학교 전자음악 스튜디오, sfzinstruments 프로젝트, Karoryfer x bigcat 첼로 음원을 함께 만든 bigcat instruments, MS Basic의 바탕이 된 사운드폰트를 만든 Frank Wen, Michael Cowgill, S. Christian Collins, Airwindows를 만든 Chris Johnson, 그리고 FluidSynth, FFmpeg, NumPy, pedalboard, MuseScore의 개발자 여러분께 감사드립니다. 전체 목록과 출처, 라이선스는 [THIRD_PARTY.md](THIRD_PARTY.md)에 있습니다. 이름이 실렸다고 해서 이 프로젝트에 참여했거나 이를 지지한다는 뜻은 아닙니다.

## 라이선스

이 프로젝트 자체의 코드와 문서는 아래에 적은 세 플러그인 호스트를 제외하고 [MIT](LICENSE)입니다. 서드파티 데이터, 그 측정값, 인용한 발췌문은 각자의 조건을 따르며 [THIRD_PARTY.md](THIRD_PARTY.md)에 정리되어 있습니다. 예제 녹음과 곡은 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)으로 퍼블릭 도메인에 공개합니다. 서드파티 도구와 음원은 각자의 라이선스를 따르며 이 저장소에는 포함하지 않습니다. 도구와 기본 음원 MS Basic은 배포처에서, 추가로 설치하는 음원 32종은 기본적으로 이 프로젝트의 릴리스에서 내려받습니다(26종은 배포처의 샘플로 구성, 6종은 FreePats 파일을 그대로 다시 묶은 것). `skills/music-production/scripts/surge_host.py`와 `surgefx_host.py`는 그것들이 실행하는 Surge XT, Surge XT Effects와 같은 GPL-3.0-or-later이며, 사용자가 설정한 VST3 플러그인을 실행하는 범용 호스트 `vst3_host.py`도 같습니다(이들을 불러오는 pedalboard는 GPL-3.0). 예제 그림은 각 프로젝트 파일에서 코드로 그린 것이고(그림의 글자는 Noto Sans TC, SIL Open Font License), 로고의 글자는 Noto Serif TC(SIL Open Font License)를 아웃라인으로 바꾼 것입니다. VST는 Steinberg Media Technologies GmbH의 등록 상표입니다.
