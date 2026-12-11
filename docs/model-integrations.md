# 외부 모델과 오픈소스 연동 계획

<!-- 20261210_kpopmodder: 첨부 요구사항 6–8·16절에서 기본 분석기와 보조 후보의 역할, 설치·실행 환경과 자원 관리 기준을 정리했다. -->

첫 검증 대상은 **Spotify Basic Pitch의 공식 ONNX 모델을 CPU에서 실행하는 경로**다. 보컬 WAV 전체에서 동시에 들리는 음들의 높이·시작·종료 시각을 추출한 뒤 음표 교정과 성부 연결에 전달한다. 어느 보컬이 어느 음을 이어 불렀는지는 별도로 검증한다.

## 도구별 검토 목적

아래 주소와 용도는 첨부문에 지정된 연동 후보다. 도입 여부는 실제 소스와 모델을 실행해 확인한 결과로 기록한다.

| 도구 | 채보 프로젝트에서 확인할 사항 | 첨부문에 지정된 원본 |
|---|---|---|
| Spotify Basic Pitch | 공식 추론·음표 변환 코드를 재사용해 전곡에서 동시 음정, 음표 경계, 화음 후보를 얻는다. | [소스](https://github.com/spotify/basic-pitch) |
| wav2svp | WAV 채보, MIDI 처리, 모델 연동과 SVP 변환 중 재사용할 부분을 찾는다. 기존 SVP의 가사·트랙·설정을 보존하는 경로를 사용한다. | [소스](https://github.com/SUC-DriverOld/wav2svp) |
| OpenVPI GAME | 단선율 또는 분리된 보컬에서 기존 음표의 음높이를 재추정하고 교정 근거로 쓸 수 있는지 확인한다. | [소스](https://github.com/openvpi/GAME) |
| OpenVPI SOME | 보컬 MIDI 추출 결과를 GAME과 비교하고 wav2svp의 모델 호출 방식을 살핀다. | [소스](https://github.com/openvpi/SOME) |
| PawCT | 동시에 들린 음들을 시간에 따라 같은 성부로 연결해 성부별 MIDI와 트랙으로 나눌 수 있는지 확인한다. | [소스](https://github.com/Multimodal-Music-Research-Lab/Paw_Choral_AMT) · [모델](https://huggingface.co/Hanyu-Meng/PawCT-PagCT) |
| MVSep Mega 53 | 메인 보컬과 백보컬의 겹침 때문에 기본 분석기의 결과가 모호한 구간에서 분리한 음원을 다시 분석한다. | [소스](https://github.com/ZFTurbo/Music-Source-Separation-Training) · [지정 릴리스](https://github.com/ZFTurbo/Music-Source-Separation-Training/releases/tag/v1.0.21) |
| MedleyVox | 서로 겹친 듀엣 보컬을 나누는 전처리가 각 멜로디의 채보에 도움이 되는지 확인한다. | [소스](https://github.com/SUC-DriverOld/MedleyVox-Inference-WebUI) |
| LAION Singing Voice Data Lab | 보컬 분리에서 MIDI 생성까지 ROSVOT·RMVPE 등을 연결하는 과정을 살펴 재사용할 부분을 찾는다. | [소스](https://github.com/LAION-AI/singing-voice-data-lab) |

## 설치와 추론

- 기본 분석기로 WAV 입력부터 새 SVP 저장까지 연결한 후, 누락된 화음이나 잘못 연결된 성부 등 확인된 문제에 맞춰 보조 후보를 평가한다. 공식 Python API를 우선 검토하고 필요하면 CLI 또는 독립 프로세스를 호출한다. 프로젝트 자체의 음표 교정·성부 연결 코드는 외부 원본과 분리한다.
- 설치 스크립트는 필요한 소스와 가중치를 받아 검증하고, 같은 버전이 정상 설치돼 있으면 재사용하도록 설계한다. 곡마다 실행하는 추론은 설치된 파일을 사용한다. 한 후보의 설치에 실패하면 실패 원인을 기록하고 독립적으로 실행 가능한 기본 분석 및 다른 검증을 이어간다.
- Windows 11 Pro에서 한글·공백이 포함된 경로를 지원한다. 첨부문에 적힌 Python 3.10과 PyTorch·torchaudio 2.8.0은 기존 가사 프로젝트의 환경이다. 채보 도구에 필요한 의존성이 충돌하면 별도 가상환경을 사용한다. GPU 모델은 사용 가능한 GPU와 VRAM을 확인한 뒤 필요한 순서대로 로드하고 처리가 끝난 자원을 해제한다.

## 출처와 파일 관리

도구를 실제로 채택하면 소스 주소, 사용 버전과 커밋·릴리스, 코드 라이선스, 재사용 기능, 설치 경로를 기록한다. 사전학습 모델에는 별도로 배포 주소, 버전, **모델 라이선스와 실제 가중치 파일의 SHA-256**을 기록한다. 원본의 LICENSE·NOTICE를 보존하고 대용량 가중치, 모델 캐시, 가상환경과 사용자 음원은 소스 배포에서 제외한다.

첨부문의 배치 예시는 외부 코드 `third_party/score/<도구>/`, 모델 `work/models/score/`, 중간 산출물 `work/score/`, 사용자 결과물 `outputs/`다. 실제 채택 시 확정한 경로와 검증한 모델 정보를 남긴다.

[전체 요구사항과 문서 안내](Codex_SVP_Auto_Transcription.md)
