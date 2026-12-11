# Synthesizer V 다중 트랙 자동 채보

<!-- 20261210_kpopmodder: 프로젝트를 처음 접하는 사용자를 위해 채보 목표, 입출력, 원본 보존 기준과 현재 개발 상태를 정리했다. -->

보컬 WAV를 기존 Synthesizer V 프로젝트와 대조해 잘못된 음높이를 교정하고, 겹쳐 부른 멜로디와 화음을 별도 트랙에 옮기는 것이 목표입니다. 한 보컬이 긴 음을 유지하는 동안 다른 보컬이 여러 음을 부르면, 긴 음은 한 트랙에 이어 두고 움직이는 멜로디는 다른 트랙에 배치합니다.

<!-- 20261210_kpopmodder: 실행 가능한 Windows GUI와 검증된 CPU 모델의 설치·결과 확인 경로를 추가했다. -->
**Windows 실행** · 프로젝트 폴더에서 `Start_GUI.cmd`를 더블클릭하세요. 기존 SVP와 보컬 WAV를 선택하고 **전곡 자동 채보**를 누르면 됩니다. 보컬 분리나 가사 TXT 준비 단계는 없습니다. 입력 WAV는 보컬 스템을 기준으로 합니다.

## 설치와 실행

- 준비물은 Windows 64비트, 기본 Tk를 포함한 Python 3.10 x64와 Microsoft Edge WebView2 Runtime입니다. 처음 설치하는 PC에서는 `Install.cmd`가 프로젝트의 `.venv`에 채보 모델과 GUI 패키지를 설치합니다. Python 위치를 지정하려면 CMD에서 `Install.cmd -Python "C:\경로\python.exe"`를 실행하세요. 설치 후에는 인터넷 연결 없이 채보와 미리 듣기를 사용할 수 있습니다.
- 지정한 결과 폴더의 `transcription-…` 하위 폴더에 새 SVP, `report.json`, 전후 비교용 `before.wav`·`after.wav`와 성부별 WAV를 저장합니다. 미리 듣기는 음의 높이와 길이를 비교하는 가이드 톤입니다. 실제 가수 음색은 Synthesizer V에서 해당 보컬을 지정해 확인하세요.
- 원본이 상대경로로 오디오를 참조한 경우 GUI에서 **SVP를 다른 이름으로 저장**하여 원본 SVP와 같은 폴더에 두면 상대경로가 유지됩니다.
- CLI도 같은 처리 경로를 사용합니다. 프로젝트 폴더에서 `.venv\Scripts\python.exe -m autoscore "원본.svp" "보컬.wav" --output "outputs"`를 실행하세요.

## 입력과 출력

어두운 작업 창에서는 검토 목록의 한 행을 누르면 보컬 파형에 해당 구간이 표시됩니다. 원곡·교정 전·교정 후·개별 트랙 중 하나를 골라 같은 구간을 반복해서 들어보세요. 완료한 작업을 다시 열려면 `Start_GUI.cmd --svp "원본.svp" --wav "보컬.wav" --report "결과 폴더\report.json"`을 실행하세요.

| 구분 | 파일 | 역할 |
|---|---|---|
| 입력 | 기존 Synthesizer V 프로젝트 (`.svp`) | 교정할 음표와 보존할 가사·트랙·템포 정보를 제공합니다. |
| 입력 | 같은 곡의 보컬 음원 (`.wav`) | 실제로 부른 음높이와 동시에 들리는 성부를 판별하는 기준입니다. |
| 출력 | 새 다중 트랙 프로젝트 (`.svp`) | 교정된 음표와 추가 성부를 담아 Synthesizer V에서 편집할 수 있도록 합니다. |

## 작업 흐름

1. 기존 SVP와 보컬 WAV를 선택하고 전곡 자동 채보를 시작합니다.
2. WAV에서 검출한 음을 기존 음표와 비교해 반음·옥타브 오류를 교정합니다. 동시에 들리는 음은 앞뒤 멜로디의 흐름을 따라 성부별로 연결합니다.
3. 각 성부에 맞는 기존 트랙을 우선 사용하고, 필요한 트랙과 누락된 음표를 추가합니다. 판단이 어려운 구간은 검토할 위치로 표시합니다.
4. 원곡과 트랙별 결과를 미리 듣고 새 SVP로 저장합니다.

## 원본 보존 기준

원본 SVP와 WAV는 읽기 전용으로 사용합니다. 기존 음표에서 자동 교정하는 항목은 기본적으로 음높이(`pitch`)입니다. 가사, 발음, 시작 위치, 길이, 기존 트랙 설정, 템포와 오디오 경로는 보존합니다. 새로 추가하는 음표의 기본 가사는 `la`입니다.

가사 번역과 타이밍 조정은 별도 프로젝트인 `SVP_Lyric_Translation_and_Timing`에서 담당합니다. 두 프로젝트는 SVP 파일을 주고받도록 설계합니다.

## 개발 문서

데스크톱 화면은 Microsoft Fluent UI React v9의 다크 테마와 TypeScript로 작성했고, pywebview로 Python 채보 엔진에 연결합니다. 일반 실행에는 빌드된 화면이 포함됩니다. 화면을 수정한 개발자는 Node.js 22 이상에서 `web` 폴더로 이동해 `npm ci`, `npm run build`를 순서대로 실행하세요. 빌드 결과와 라이선스 고지는 `autoscore/desktop/assets`에 생성됩니다. [Microsoft Fluent UI](https://github.com/microsoft/fluentui) · [pywebview](https://github.com/r0x0r/pywebview)

코드 구조, 한국어 주석, 오류 처리, 모델 관리와 결과 검증 기준은 [프로젝트 작업 지침](AGENTS.md)에서 확인할 수 있습니다.

전체 기능 명세와 모델 연동 계획, Twinkle Magic 검증 기준은 [다중 트랙 자동 채보 요구사항](docs/Codex_SVP_Auto_Transcription.md)에 정리했습니다.

## 분석 방식

공식 Basic Pitch 0.4.0 ONNX 모델을 CPU에서 실행해 전곡의 음높이·어택 후보를 얻습니다. WAV에서 후보 기본파와 아래 옥타브의 에너지를 대조하고, 기존 음표의 시간·음높이와 주변 성부를 근거로 교정합니다. 같은 시점의 후보들을 함께 배치해 성부 교차와 지속음을 처리합니다. 검토 목록은 남은 불확실성을 표시하며, 표시되지 않은 구간에도 잘못된 연결이나 누락이 있을 수 있습니다.

사용한 모델은 `.venv/Lib/site-packages/basic_pitch/saved_models/icassp_2022/nmp.onnx`에 있습니다. 실행한 공식 Python 소스도 같은 패키지에 설치됩니다. 코드와 동봉 모델은 Basic Pitch 0.4.0 배포물의 Apache-2.0 라이선스와 NOTICE를 따릅니다. 배포물에 별도의 모델 전용 라이선스는 표시되어 있지 않습니다. 모델 SHA-256은 `2c3c1d144bfa61ad236e92e169c13535c880469a12a047d4e73451f2c059a0ec`이며 실행 시 대조합니다. [Spotify Basic Pitch](https://github.com/spotify/basic-pitch) · [라이선스](third_party/basic_pitch/LICENSE) · [NOTICE](third_party/basic_pitch/NOTICE)
