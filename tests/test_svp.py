#20261210_kpopmodder: 실제 보존 경계인 음표 단위, 참조·템포 이동, 파일 재열기를 검증한다.
from copy import deepcopy
import codecs
import json
from pathlib import Path
import tempfile
import unittest

from autoscore.svp import audio_alignment, load, save, render, validate, score_notes, audio_offset
from autoscore.svp.tempo_map import BLICK_PER_QUARTER as Q


def project():
    note = dict(uuid="n1", onset=0, duration=Q, pitch=61, detune=7, lyrics="봄", phonemes="p om",
                future={"keep": [False, ""]})
    clip = dict(uuid="r1", groupID="g", blickOffset=Q, pitchOffset=2,
                blickAbsoluteBegin=Q, blickAbsoluteEnd=5 * Q)
    return {
        "version": 204, "futureProjectData": {"enabled": False},
        "time": {"startTimeSeconds": 1., "tempo": [{"position": 0, "bpm": 120.},
                                                    {"position": 2*Q, "bpm": 60.}]},
        "library": [{"uuid": "g", "notes": [note]}],
        "tracks": [
            {"mainGroup": {"uuid": "m", "notes": []}, "mainRef": {"groupID": "m"}, "groups": [clip]},
            {"mainRef": {"isInstrumental": True, "blickOffset": 3*Q, "audio": {"filename": "E:/노래/원곡.wav"}}}
        ]
    }


class SvpTests(unittest.TestCase):
    def test_time_mapping_and_field_by_field_roundtrip(self):
        doc = project()
        note, = score_notes(doc)
        self.assertEqual((note["start"], note["end"], note["pitch"]), (1.5, 2., 63))
        self.assertEqual(audio_offset(doc, "E:/노래/원곡.wav"), 3.)
        changes = {note["key"]: 62}
        adds = [dict(track=0, start=2., end=3., pitch=65), dict(track=2, start=1.5, end=2.5, pitch=66)]
        updated = render(doc, changes, adds)
        self.assertEqual(doc["library"][0]["notes"][0]["pitch"], 61)
        original_copy = deepcopy(doc["library"][0]["notes"][0])
        original_copy["pitch"] = 60
        self.assertEqual(updated["library"][0]["notes"][0], original_copy)
        self.assertEqual(updated["library"][0]["notes"][1]["pitch"], 63)
        self.assertEqual(validate(doc, updated, changes, adds)["original_notes_checked"], 1)
        edited = deepcopy(updated)
        edited["library"][0]["notes"][0]["future"]["keep"][0] = 0
        with self.assertRaises(ValueError):
            validate(doc, edited, changes, adds)
        edited = deepcopy(updated)
        edited["tracks"][2]["mainGroup"]["notes"][0]["onset"] += 4
        with self.assertRaises(ValueError):
            validate(doc, edited, changes, adds)

    def test_single_persistent_note_shared_placements_and_clip(self):
        doc = project()
        duplicate = deepcopy(doc["tracks"][0]["groups"][0])
        duplicate.update(uuid="r2", blickOffset=3*Q)
        doc["tracks"][0]["groups"].append(duplicate)
        rows = score_notes(doc)
        self.assertEqual(len(rows), 2)
        self.assertFalse(any(row["editable"] for row in rows))
        with self.assertRaises(ValueError):
            render(doc, {rows[0]["key"]: 65}, [])
        doc = project()
        doc["tracks"][0]["groups"][0]["blickAbsoluteBegin"] += Q//2
        row, = score_notes(doc)
        self.assertFalse(row["editable"])
        self.assertEqual((row["start"], row["end"]), (1.75, 2.))

    def test_overlapping_new_notes_and_duplicate_audio_detection(self):
        doc = project()
        additions = [dict(track=0, start=1.6, end=1.8, pitch=60)]
        with self.assertRaisesRegex(ValueError, "겹칩니다"):
            validate(doc, render(doc, {}, additions), {}, additions)
        duplicate = deepcopy(doc["tracks"][1]["mainRef"])
        duplicate["blickOffset"] = 0
        doc["tracks"][1]["groups"] = [duplicate]
        with self.assertRaises(ValueError):
            audio_offset(doc, "E:/노래/원곡.wav")

    def test_encoding_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src, dest = root / "원본.svp", root / "결과.svp"
            blob = codecs.BOM_UTF8 + json.dumps(project()).encode() + b"\0\0"
            src.write_bytes(blob)
            doc = load(src)
            save(dest, render(doc, {}, []), template_path=src)
            self.assertEqual(doc, load(dest))
            self.assertTrue(dest.read_bytes().startswith(codecs.BOM_UTF8))
            self.assertTrue(dest.read_bytes().endswith(b"\0\0"))
            with self.assertRaises(FileExistsError):
                save(src, doc)
            self.assertEqual(src.read_bytes(), blob)

    def test_audio_reference_identity_and_shared_stem_origin(self):
        doc = project()
        first = doc["tracks"][1]["mainRef"]
        second = deepcopy(first)
        second["audio"]["filename"] = "E:/노래/반주.wav"
        doc["tracks"][1]["groups"] = [second]
        original = deepcopy(doc)
        self.assertEqual(audio_alignment(doc, "e:/노래/원곡.wav")["basis"], "exact_path")
        self.assertEqual(audio_alignment(doc, "Z:/복사/원곡.wav"),
                         dict(seconds=3.0, basis="filename", stored_paths=["E:/노래/원곡.wav"]))
        self.assertEqual(audio_alignment(doc, "보컬만.wav"),
                         dict(seconds=3.0, basis="common_audio_origin",
                              stored_paths=["E:/노래/원곡.wav", "E:/노래/반주.wav"]))
        self.assertEqual(original, doc)
        second["blickOffset"] = Q
        self.assertEqual(audio_alignment(doc, "E:/노래/원곡.wav")["seconds"], 3.0)
        with self.assertRaisesRegex(ValueError, "배치가 다릅니다"):
            audio_alignment(doc, "보컬만.wav")
        del doc["tracks"][1:]
        self.assertEqual(audio_alignment(doc, "보컬만.wav"),
                         dict(seconds=1.0, basis="project_origin", stored_paths=[]))
