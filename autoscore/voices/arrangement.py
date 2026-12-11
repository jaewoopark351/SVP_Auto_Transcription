#20261210_kpopmodder: 후보 정리, 기존 음표 교정, 누락 음표와 성부 배치를 순서대로 연결한다.
import logging

from .candidates import prepare_candidates
from .missing_notes import missing_candidates
from .pitch_decisions import decide_pitches
from .track_assignment import assign_tracks


def arrange(existing, candidates, track_count):
    """모든 시각은 프로젝트상의 초이며 교정 음높이는 실제로 울리는 MIDI 음높이다."""
    candidates, duplicates, sustains, quiet = prepare_candidates(candidates)
    corrections, pitch_reviews, pitch_evidence = decide_pitches(existing, candidates)
    resolved = [{**note, "source_pitch": note["pitch"], "pitch": corrections.get(note["key"], note["pitch"])}
                for note in existing]
    pending, candidate_reviews, filtered = missing_candidates(resolved, candidates, pitch_reviews)
    additions, assignment_evidence, track_reviews = assign_tracks(resolved, pending, track_count)
    reviews = sorted(pitch_reviews + candidate_reviews + track_reviews,
                     key=lambda note: (note["start"], note["end"]))
    evidence = {"existing_decisions": pitch_evidence, "added_decisions": assignment_evidence,
                "candidate_duplicates": duplicates, "sustain_joins": sustains, "low_level_candidates": quiet,
                "candidate_dispositions": filtered}
    logging.getLogger(__name__).info("성부 배치 완료: 후보=%d, 교정=%d, 새 음표=%d, 검토 항목=%d",
                                     len(candidates), len(corrections), len(additions), len(reviews))
    return corrections, additions, reviews, evidence
