#20261210_kpopmodder: 일반 실행과 지정한 입력·보고서로 작업 창을 다시 여는 진입점이다.
import argparse
from pathlib import Path

import webview

from .window import create_window


def main():
    parser = argparse.ArgumentParser(description="Synthesizer V 다중 트랙 자동 채보")
    parser.add_argument("--svp", type=Path, help="기존 Synthesizer V 프로젝트")
    parser.add_argument("--wav", type=Path, help="원곡 보컬 WAV")
    parser.add_argument("--report", type=Path, help="같은 입력으로 생성한 report.json")
    args = parser.parse_args()
    create_window(Path(__file__).resolve().parents[2], args.svp, args.wav, args.report)
    webview.start(gui="edgechromium")


if __name__ == "__main__":
    main()
