#20261210_kpopmodder: 한 채보 작업의 진행과 취소를 연결하고 검증을 통과한 결과 묶음만 공개한다.
import logging
from pathlib import Path
from uuid import uuid4

from . import svp
from .analysis import analyze
from .preview import render_previews
from .publication import result_directory
from .reporting.run_report import record
from .reporting.review_intervals import audio_reviews
from .voices import arrange


def transcribe(svp_path, wav_path, output_dir, progress=lambda fraction, message: None,
               cancelled=lambda: False):
    def stage(fraction, label):
        if cancelled():
            raise InterruptedError("채보를 취소했습니다.")
        progress(fraction, label)

    source, wav = Path(svp_path).resolve(strict=True), Path(wav_path).resolve(strict=True)
    root = Path(output_dir).resolve()
    run_id = uuid4().hex
    log = logging.getLogger(__name__)
    stage(0.0, "입력 SVP와 시간축 확인")
    document = svp.load(source)
    existing = svp.score_notes(document)
    alignment = svp.audio_alignment(document, wav)
    offset = alignment["seconds"]
    log.info("job=%s start original_notes=%d wav_offset_seconds=%s", run_id, len(existing), offset)
    stage(0.04, "Basic Pitch ONNX 모델 준비")
    notes, audio, model = analyze(wav, lambda x, msg: stage(0.04 + x * 0.60, msg), cancelled)
    stage(0.66, "기존 음표 교정 및 성부 연결")
    candidates = [dict(note, start=note["start"] + offset, end=note["end"] + offset)
                  for note in notes]
    corrections, additions, uncertain, evidence = arrange(existing, candidates, len(document["tracks"]))
    reviews = audio_reviews(uncertain, offset, audio["duration"])
    stage(0.75, "새 SVP 작성 및 원본 음표별 대조")
    updated = svp.render(document, corrections, additions)
    with result_directory(root, run_id) as (staging, final):
        output = staging / f"{source.stem}_다중트랙.svp"
        svp.save(output, updated, template_path=source)
        reloaded = svp.load(output)
        verification = svp.validate(document, reloaded, corrections, additions)
        after = svp.score_notes(reloaded)
        stage(0.83, "수정 전·후와 성부별 음표 미리 듣기 생성")
        previews = render_previews(staging, existing, after, audio["duration"], offset,
                                   cancelled=cancelled)
        stage(0.96, "입력 식별 및 검증 보고서 저장")
        analysis = dict(
            job_id=run_id, model=model, audio=audio, audio_alignment=alignment, wav_project_offset=offset,
            detected_candidates=len(notes), candidates_audio_seconds=notes,
            corrections=corrections, additions_project_seconds=additions,
            review_decisions_project_seconds=uncertain, decisions=evidence,
        )
        result = record(staging, final, output, previews, reviews, verification, source, wav, analysis)
        stage(0.99, "검증된 결과 게시")
    log.info("job=%s complete checked=%s stats=%s", run_id, verification["original_notes_checked"], result["stats"])
    progress(1.0, "완료")
    return result
