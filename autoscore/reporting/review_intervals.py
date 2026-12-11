#20261210_kpopmodder: 겹치는 검토 사유를 원음 시간축에서 합쳐 실제로 들어볼 길이를 계산한다.
def audio_reviews(items, offset, duration):
    merged = []
    for item in sorted(items, key=lambda row: row["start"]):
        start = max(0.0, item["start"] - offset)
        end = min(duration, item["end"] - offset)
        if end <= start:
            continue
        reason = str(item["reason"])
        if merged and start <= merged[-1]["end"]:
            last = merged[-1]
            last["end"] = max(last["end"], end)
            if reason not in last["reasons"]:
                last["reasons"].append(reason)
        else:
            merged.append(dict(start=start, end=end, reasons=[reason]))
    for row in merged:
        row["reason"] = " · ".join(row["reasons"])
    return merged
