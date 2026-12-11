#20261210_kpopmodder: 원본 음표 보존, 성부 교차, 지속음·재발음 및 배음 억제를 재현한다.
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf

from autoscore.analysis.spectral_evidence import with_spectral_evidence
from autoscore.voices import arrange


def obs(start, end, pitch, confidence=0.86, **boundary):
    return dict(start=start, end=end, pitch=pitch, confidence=confidence, **boundary)


def anchor(key, track, start, end, pitch, editable=True):
    return dict(key=key, track=track, start=start, end=end, pitch=pitch, editable=editable)


#20261210_kpopmodder: 작업의 공개 진입점에서 실제 음표와 검토 결과를 검증한다.
class TestVoiceArrangement(unittest.TestCase):
    def test_long_sustain_and_moving_voice(self):
        observations = [obs(0, 0.5, 77), obs(0.50, 1.40, 77, boundary_valley=0.90, onset_strength=0.24),
                        obs(0, 0.45, 67), obs(0.45, 0.90, 70), obs(0.90, 1.4, 72)]
        _, additions, _, evidence = arrange([], observations, 2)
        lasting = [n for n in additions if n["pitch"] == 77]
        self.assertEqual([(n["start"], n["end"]) for n in lasting], [(0, 1.4)])
        moving = [n["track"] for n in additions if n["pitch"] != 77]
        self.assertEqual(len(set(moving)), 1)
        self.assertNotEqual(moving[0], lasting[0]["track"])
        self.assertEqual(evidence["sustain_joins"], 1)

    def test_crossing_keeps_independent_melodic_directions(self):
        observations = [obs(i * 0.25, (i + 1) * 0.25, p)
                        for i, chord in enumerate([(60, 68), (63, 65), (66, 62), (69, 59)])
                        for p in chord]
        _, placed, _, _ = arrange([], observations, 0)
        by_track = {}
        for note in placed:
            by_track.setdefault(note["track"], []).append(note["pitch"])
        self.assertCountEqual(by_track.values(), [[60, 63, 66, 69], [68, 65, 62, 59]])

    def test_subdivided_observation_corrects_only_existing_pitch_and_preserves_attack(self):
        notes = [anchor("upper", 2, 1, 1.5, 78), anchor("lower", 0, 1.0, 1.5, 67)]
        candidates = [obs(1, 1.24, 77), obs(1.24, 2.30, 77, boundary_valley=.92, onset_strength=.2),
                      obs(1, 1.5, 67), obs(1.5, 1.82, 70), obs(1.82, 2.3, 72)]
        corrected, placed, reviews, _ = arrange(notes, candidates, 3)
        self.assertEqual(corrected, {"upper": 77})
        self.assertFalse(reviews)
        self.assertIn({"start": 1.5, "end": 2.3, "pitch": 77, "track": 2}, placed)
        self.assertTrue(all(n["track"] == 0 for n in placed if n["pitch"] != 77))
        self.assertEqual(notes[0]["pitch"], 78)
        self.assertEqual(notes[0]["end"], 1.5)

    def test_rearticulation_vs_duplicate(self):
        observations = [obs(0, .4, 60), obs(.002, .39, 60),
                        obs(.4, .8, 60, boundary_valley=.3, onset_strength=.89)]
        _, additions, _, evidence = arrange([], observations, 0)
        self.assertEqual([(n["start"], n["end"], n["track"]) for n in additions],
                         [(0, .4, 0), (.4, .8, 0)])
        self.assertEqual(evidence["candidate_duplicates"], 1)

    def test_shared_no_evidence_and_competing_octaves(self):
        original = [anchor("shared", 0, 0, 1, 63, editable=False), anchor("silent", 0, 1, 2, 66)]
        corrections, additions, reviews, _ = arrange(original, [obs(0, 1, 64)], 2)
        self.assertEqual(corrections, {})
        self.assertFalse(additions)
        self.assertEqual([n["reason"] for n in reviews], ["shared_group", "insufficient_pitch_evidence"])
        corrections, _, _, _ = arrange([anchor("octave", 0, 0, 1, 72)], [obs(0, 1, 60)], 1)
        self.assertEqual(corrections, {"octave": 60})
        corrections, _, _, _ = arrange([anchor("octave", 0, 0, 1, 72)],
                                        [obs(0, 1, 60), obs(0, 1, 72, .76)], 1)
        self.assertFalse(corrections)

    def test_harmonic_suppression_with_independent_attack_exception(self):
        candidates = [obs(0, 1, 60, .93), obs(.008, .94, 72, .49), obs(.22, .74, 79, .54)]
        _, placed, _, evidence = arrange([], candidates, 0)
        self.assertEqual({n["pitch"] for n in placed}, {60, 79})
        self.assertEqual(evidence["candidate_dispositions"]["likely_overtone"], 1)

    def test_existing_conflict_never_redirects_to_other_voice(self):
        original = [anchor("weak", 0, 0, .5, 73), anchor("strong", 1, 0, .5, 72)]
        corrections, additions, reviews, _ = arrange(original, [obs(0, .5, 72)], 2)
        self.assertFalse(corrections)
        self.assertFalse(additions)
        self.assertEqual([n["note_key"] for n in reviews], ["weak"])

    def test_weak_candidate_and_invalid_numeric_contract(self):
        _, placed, reviews, _ = arrange([], [obs(1, 1.6, 76, .24)], 0)
        self.assertFalse(placed)
        self.assertEqual(reviews[0]["reason"], "weak_candidate")
        for bad in [obs(0, 1, 60, float("nan")), obs(2, 1, 60), obs(1, 2, 150)]:
            with self.assertRaises(ValueError):
                arrange([], [bad], 0)

    def test_sustained_activation_can_outlast_moderate_onset_from_parallel_voice(self):
        notes = [obs(0, 0.4, 73, onset_strength=.89, boundary_valley=.28),
                 obs(.4, .9, 73, onset_strength=.54, boundary_valley=.91),
                 obs(.9, 1.2, 73, onset_strength=.56, boundary_valley=.88),
                 obs(1.2, 1.5, 73, onset_strength=.78, boundary_valley=.81)]
        _, placed, _, ev = arrange([], notes, 0)
        self.assertEqual([(n["start"], n["end"]) for n in placed], [(0, 1.2), (1.2, 1.5)])
        self.assertEqual(ev["sustain_joins"], 2)

    def test_actual_stereo_spectrum_confirms_octave_without_adding_displaced_note(self):
        rate = 22050
        clock = np.arange(rate) / rate
        upper = np.sin(2 * np.pi * 440 * clock) * 0.4
        lower = np.sin(2 * np.pi * 220 * clock) * 0.3
        candidates = [obs(.12, .85, 57, .40), obs(.12, .85, 69, .79)]
        original = [anchor("target", 0, .12, .85, 57)]
        with TemporaryDirectory() as temp:
            path = Path(temp) / "반대 위상.wav"
            for mixed, expected in ((upper, {"target": 69}), (upper + lower, {})):
                sf.write(path, np.column_stack((mixed, -mixed)), rate)
                annotated = with_spectral_evidence(candidates, path)
                corrected, additions, _, _ = arrange(original, annotated, 1)
                self.assertEqual(corrected, expected)
                if expected:
                    self.assertFalse(additions)
                else:
                    self.assertEqual([n["pitch"] for n in additions], [69])

    def test_relative_audio_level_preserves_quiet_recordings_and_rejects_silent_residue(self):
        song = [obs(i, i+.3, 64+i%3, rms_dbfs=-44) for i in range(6)]
        song.append(obs(9, 9.6, 35, rms_dbfs=-96))
        _, additions, _, ev = arrange([], song, 0)
        self.assertEqual(len(additions), 6)
        self.assertEqual(ev["low_level_candidates"], 1)

    def test_one_observed_pitch_cannot_correct_two_independent_voices(self):
        notes = [anchor("a", 0, 0, .5, 65), anchor("b", 1, 0, .5, 67)]
        corrected, added, reviews, _ = arrange(notes, [obs(0, .5, 66)], 2)
        self.assertFalse(corrected)
        self.assertFalse(added)
        self.assertEqual([r["reason"] for r in reviews], ["competing_voice"] * 2)

    def test_symmetric_active_tracks_leave_ambiguous_new_pitch_for_review(self):
        notes = [anchor("lower", 0, 0, .4, 60), anchor("upper", 1, 0, .4, 64)]
        audible = [obs(0, .4, 60), obs(0, .4, 64), obs(.4, .8, 62)]
        _, added, reviews, _ = arrange(notes, audible, 2)
        self.assertFalse(added)
        self.assertEqual(reviews[0]["reason"], "ambiguous_voice")
