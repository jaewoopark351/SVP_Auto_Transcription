#20261210_kpopmodder: 원음에서 후보와 그 아래 옥타브의 기본 주파수 강도를 독립적으로 비교한다.
from functools import lru_cache

import numpy as np
import soundfile as sf
from scipy.fft import rfft, rfftfreq


def with_spectral_evidence(candidates, wav_path):
    """WAV 기준 초 단위 후보에 기본파 크기(dB)와 한두 옥타브 아래 기본파를 더한다."""
    result = []
    with sf.SoundFile(wav_path) as audio:
        size = max(256, int(round(audio.samplerate * 0.093)))
        if size % 2:
            size += 1
        fft_size = 1 << (size * 2 - 1).bit_length()
        frequencies = rfftfreq(fft_size, 1.0 / audio.samplerate)
        voice_band = (frequencies >= 40) & (frequencies <= 6000)
        taper = np.hanning(size).astype("float32")[:, None]
        hop = max(1, int(audio.samplerate * 0.015))

        # 프레임은 스테레오 채널별 파워를 합친다. 좌우 위상 상쇄를 음정 부재로
        # 오판하지 않게 하고 메모리에는 최근 분석 프레임만 보관한다.
        @lru_cache(maxsize=96)
        def spectrum(frame_number):
            left = max(0, min(frame_number * hop - size // 2, len(audio) - size))
            audio.seek(left)
            samples = audio.read(size, dtype="float32", always_2d=True)
            if len(samples) < size:
                samples = np.pad(samples, ((0, size - len(samples)), (0, 0)))
            rms_dbfs = 10 * np.log10(max(1e-14, float(np.mean(samples ** 2))))
            power = np.mean(np.abs(rfft(samples * taper, n=fft_size, axis=0)) ** 2, axis=1)
            reference = max(1e-12, float(np.max(power[voice_band])))
            return power, reference, rms_dbfs

        def band_level(power, ref, hz):
            # 반음 간격의 일부만 포함하되 유한 창의 주파수 분해능을 고려한다.
            half_width = max(hz * 0.022, 0.65 * audio.samplerate / size)
            lo, hi = np.searchsorted(frequencies, (hz - half_width, hz + half_width))
            band = power[max(0, lo):hi]
            local = max(1e-12, float(band.max())) if len(band) else 1e-12
            return 10 * np.log10(local / ref)

        for note in candidates:
            hz = 440 * 2 ** ((note["pitch"] - 69) / 12)
            readings = []
            for fraction in (0.24, 0.5, 0.76):
                time = note["start"] + fraction * (note["end"] - note["start"])
                power, reference, rms = spectrum(round(time * audio.samplerate / hop))
                readings.append([band_level(power, reference, hz * ratio)
                                 for ratio in (1, 0.5, 0.25)] + [rms])
            summary = np.median(readings, axis=0)
            keys = ("fundamental_db", "octave_below_db", "two_octaves_below_db", "rms_dbfs")
            result.append({**note, **{key: round(float(db), 2) for key, db in zip(keys, summary)}})
    return result
