#20261210_kpopmodder: 원본 WAV의 재생 길이와 모델 입력의 샘플레이트를 각각 보존한다.
import numpy as np
import soundfile as sf
import soxr


def load_audio(path, target_rate):
    with sf.SoundFile(path) as source:
        if source.format not in {"WAV", "WAVEX", "RF64"} or not len(source):
            raise ValueError("비어 있지 않은 WAV 음원을 선택하세요.")
        rate = source.samplerate
        channels = source.channels
        frames = len(source)
        duration = frames / rate
        samples = source.read(dtype="float32", always_2d=True)
    if not np.isfinite(samples).all():
        raise ValueError("WAV에 유효하지 않은 샘플이 있습니다.")
    mono = samples.mean(axis=1, dtype=np.float32)
    # 역상 스테레오에서는 합산으로 보컬이 사라질 수 있어 에너지가 큰 실제 채널을 사용한다.
    energy = np.mean(samples * samples, axis=0, dtype=np.float64)
    mode = "mean"
    if channels > 1 and energy.max() > 0 and np.mean(mono * mono) < energy.max() * 0.01:
        channel = int(energy.argmax())
        mono, mode = samples[:, channel], f"channel-{channel + 1}"
    if rate != target_rate:
        mono = soxr.resample(mono, rate, target_rate, quality="HQ")
    return mono, dict(sample_rate=rate, channels=channels, samples=frames,
                      duration=duration, mono_mix=mode)
