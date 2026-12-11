#20261210_kpopmodder: 파일 읽기, ONNX 추론, 후보 변환을 한 분석 호출로 제공한다.
from .activations import infer
from .audio import load_audio
from .candidates import decode
from .spectral_evidence import with_spectral_evidence


def analyze(wav_path, progress, cancelled):
    from basic_pitch.constants import AUDIO_SAMPLE_RATE

    samples, audio = load_audio(wav_path, AUDIO_SAMPLE_RATE)
    frames, onsets, times, model = infer(samples, progress, cancelled)
    if cancelled():
        raise InterruptedError("채보를 취소했습니다.")
    candidates = decode(frames, onsets, times, audio["duration"])
    progress(1.0, "후보 음높이와 원음의 기본파 대조")
    return with_spectral_evidence(candidates, wav_path), audio, model
