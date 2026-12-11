#20261210_kpopmodder: GUI와 같은 채보 경로를 명령줄에서도 실행할 수 있게 한다.
import argparse
import json
import logging
from pathlib import Path

from .pipeline import transcribe


def main():
    parser = argparse.ArgumentParser(description="기존 SVP와 보컬 WAV의 다중 트랙 자동 채보")
    parser.add_argument("svp", type=Path)
    parser.add_argument("wav", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "outputs")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    result = transcribe(args.svp, args.wav, args.output)
    print(json.dumps({"result": result["svp_path"], "report": result["report_path"],
                      "stats": result["stats"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
