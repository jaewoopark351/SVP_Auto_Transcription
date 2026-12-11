//20261210_kpopmodder: 실제 검토 구간을 키보드나 마우스로 선택해 원음 시간축에 전달한다.
import { useRef, type KeyboardEvent } from "react";
import { Search20Regular, ChevronRight16Regular } from "@fluentui/react-icons";
import type { Review } from "../types";
import { describeReview, timecode } from "./reasons";

interface Props {
  reviews: Review[];
  completed: boolean;
  selected: number | null;
  pick: (index: number) => void;
}

export default function ReviewPanel({ reviews, completed, selected, pick }: Props) {
  const list = useRef<HTMLDivElement>(null);
  const navigate = (event: KeyboardEvent<HTMLButtonElement>, i: number) => {
    let next = i;
    if (event.key === "ArrowDown") next = Math.min(i + 1, reviews.length - 1);
    else if (event.key === "ArrowUp") next = Math.max(i - 1, 0);
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = reviews.length - 1;
    else return;
    event.preventDefault();
    pick(next);
    list.current?.querySelector<HTMLButtonElement>(`[data-index="${next}"]`)?.focus();
  };
  return <section className="panel review-panel" aria-labelledby="review-heading">
    <div className="panel-heading"><h2 id="review-heading">검토할 구간</h2>
      {completed && <span className="count-chip">{reviews.length.toLocaleString("ko-KR")}개</span>}
    </div>
    {reviews.length ? <>
      <div className="review-columns" aria-hidden="true"><span>원곡 구간</span><span>검토 사유</span><span /></div>
      <div ref={list} className="review-scroll" id="review-list" role="listbox" aria-labelledby="review-heading">
        {reviews.map((row, i) => {
          const reason = describeReview(row);
          return <button className="review-row" key={`${row.start}-${row.end}-${i}`}
            data-index={i} type="button" role="option" aria-selected={selected === i}
            tabIndex={(selected ?? 0) === i ? 0 : -1}
            onKeyDown={event => navigate(event, i)} onClick={() => pick(i)}>
            <span className="interval">{timecode(row.start)} <span className="time-dash">–</span> {timecode(row.end)}</span>
            <span className="reason">{reason}</span><ChevronRight16Regular className="review-arrow" />
          </button>;
        })}
      </div>
    </> : <div className="empty-box"><Search20Regular /><p>{completed ? "검토가 필요한 구간이 없습니다." : "채보가 끝나면 검토할 구간이 표시됩니다."}</p></div>}
  </section>;
}
