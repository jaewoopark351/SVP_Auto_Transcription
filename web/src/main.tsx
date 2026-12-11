//20261210_kpopmodder: 네이티브 채보 창에 로컬 Fluent UI 작업 화면을 마운트한다.
import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";

const container = document.getElementById("root");
if (!container) throw new Error("GUI 표시 영역을 찾을 수 없습니다.");
createRoot(container).render(<App />);
