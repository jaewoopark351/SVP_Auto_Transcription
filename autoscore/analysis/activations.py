#20261210_kpopmodder: 공식 ONNX 모델의 구간별 출력을 원음의 샘플 위치에 맞춰 한 번만 연결한다.
from hashlib import sha256
from importlib.metadata import distribution, version

import numpy as np
import onnxruntime as ort


MODEL_HASH = "2c3c1d144bfa61ad236e92e169c13535c880469a12a047d4e73451f2c059a0ec"


def infer(samples, progress, cancelled):
    from basic_pitch.constants import AUDIO_N_SAMPLES, AUDIO_SAMPLE_RATE, FFT_HOP
    from basic_pitch.inference import window_audio_file

    model = distribution("basic-pitch").locate_file("basic_pitch/saved_models/icassp_2022/nmp.onnx")
    digest = sha256(model.read_bytes()).hexdigest()
    if digest != MODEL_HASH:
        raise ValueError("Basic Pitch 0.4.0 공식 ONNX 모델 해시가 일치하지 않습니다.")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(model), options, providers=["CPUExecutionProvider"])
    # 공식 추론의 30프레임 겹침과 좌우 자르기를 유지한다. 절대 시각은 정수 FPS의
    # 누적 오차를 피하려고 매 창의 실제 시작 샘플과 FFT hop으로 계산한다.
    trim = 15
    hop = AUDIO_N_SAMPLES - 2 * trim * FFT_HOP
    samples = np.pad(samples, (trim * FFT_HOP, 0))
    notes, onsets, times = [], [], []
    sample_count = len(samples) - trim * FFT_HOP
    for segment, (window, _) in enumerate(window_audio_file(samples, hop)):
        if cancelled():
            raise InterruptedError("채보를 취소했습니다.")
        note, onset = session.run(
            ["StatefulPartitionedCall:1", "StatefulPartitionedCall:2"],
            {"serving_default_input_2:0": window[None, ...]},
        )
        kept = note.shape[1] - 2 * trim
        stamp = segment * hop + np.arange(kept) * FFT_HOP
        valid = stamp < sample_count
        notes.append(note[0, trim:-trim][valid])
        onsets.append(onset[0, trim:-trim][valid])
        times.append(stamp[valid] / AUDIO_SAMPLE_RATE)
        progress(min(1.0, (segment + 1) * hop / sample_count), "보컬 WAV 다중 음정 분석")
    return (np.concatenate(notes), np.concatenate(onsets), np.concatenate(times),
            dict(name="Spotify Basic Pitch", version=version("basic-pitch"), model=str(model),
                 sha256=digest, runtime=ort.__version__, provider=session.get_providers()[0]))
