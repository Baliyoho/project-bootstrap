# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-05 16:30（+08）
- **交棒者**：Claude Code／MacBook Pro（共用檔案結構定案，實施計畫怎麼讀比照需求）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)、[設計原則](v4_draft/new_draft/principles_v4.md)與[需求 v4](v4_draft/new_draft/requirements_v4.md)，完成[實施計畫 implementation_v4](v4_draft/new_draft/implementation_v4.md)；部署專案的共用檔案結構定在[部署目標形狀](v4_draft/target-shape.md#完整結構表草稿待裁定)。v4 整套取代 v3 時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`（已驗證的最新草稿提交 `9db4314`）。
- **工作中**：`MacBook Pro` ／ `Claude Code` ／ `㊣　12.05.16｜待指派｜工作中｜交棒0次`，2026-12-05 16:33 (+08) 開工
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2，沒有 pytest（測試由 `verify_bootstrap.py` 以 unittest 跑）。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- implementation_v4：「怎麼讀」已比照需求的「怎麼讀」改寫；落實手段欄只填「自建程式」「既有機制」，都沒有的寫「無（只靠遵守）」或「無（留痕）」。其餘內容與分期仍是初稿，各期未開始。
- 共用檔案結構（target-shape「完整結構表」）除一項外全部裁定：十份文件與根目錄／`docs/` 的放法與大小寫、`ARCHITECTURE.md` 必備且分五段（共用結構段由程式產生）、部署文件共用內容的四條通則與逐檔做法、機制部分（`.gitignore`／`.gitattributes` 分區、補兩工具權限設定、hook 不搬出 `.claude/`）、驗證程式分制度檢查與專案驗證兩支、索引。每項決定都記在[草稿歷史](v4_draft/new_draft/history.md)。
- [待決事項](v4_draft/new_draft/open-questions.md)已清空。舊的 `roadmap.md` 還沒被取代。

## 未完成／下一步

1. 裁定 push 前 hook 放哪一層：只用工具的指令前 hook，或再加 git 原生 pre-push。這是結構表最後一項，也是 implementation_v4「待使用者決定」第 2 項。
2. 回頭補 implementation_v4，讓它跟已定的結構一致：I11 的交付物要含每份文件的放什麼、不放什麼、寫法、寫入時機與讀取時機，以及檔與檔之間的寫入規則；I4（欄位由更新程式補齊）、I7（產生的區段、按鍵分區）、I8（制度檢查新增項目）、I12（`.codex/config.toml`）跟著改。implementation_v4 只能連三份標準文件，結構表的內容要用自己的話寫，不能連過去。
3. 問使用者：需求 F53 的「怎麼驗」要不要補驗寫入面的 handoff-ab 情境（AI 提議過，使用者還沒決定）。
4. implementation_v4「待使用者決定」其餘兩項：分期順序（行為權限是否提前）、本檔是否取代 `roadmap.md`（取代的話需求檔頭的分期連結要改）。另有一題使用者還沒回答：各實作小表要不要加需求項次（AI 建議不加）。
5. 以上定案後走分期 0：現有程式逐一對照 I1–I14，照 D2 標通過／未達成／未驗證。
6. 使用者排定之後再做、不要主動開始：handoff skill 範本混有搬家經過的敘述；[範本說明](src/kit/kit.md)尚未依「現況與歷史分開、一個事實一個家」整理。

## 地雷與注意事項

- implementation_v4 只能連到 goal_v4、principles_v4、requirements_v4 三份；提到的其他檔名只當交付成果寫，不加連結。改完用程式核對 67 項都還在對照表與實作小表裡。
- target-shape 那節標題仍是「完整結構表（草稿，待裁定）」：歷史紀錄與本檔的錨點連到它，改標題要一併改連結。表內每列的狀態欄才是準的。
- 草稿歷史只增加、不改寫；使用者後來確認的事另補一筆，不回頭改舊筆。
- 編修需求用 `v4_draft/new_draft/requirements_v4.md`，不是舊稿 `requirements.md`。規範變動須有使用者裁定，與草稿歷史同一個 commit。
- 結構表的決定都在 v4 生效時才做；生效前不改 `src/kit/`。已部署專案照 Q60 在 v4 生效時由 `sync_project.py` 改名與搬檔（含 `check_docs.py` 改名 `check_system.py`）。
- 新列與修訂的驗法待規則定案後統一跑 handoff-ab（Q61）。Mac 的全域 handoff skill（`2026-11-20.2`）重裝亦暫緩；MacBook Pro 已裝 `2026-11-21.3`。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。

## 服務查證與期望快照

- 2026-12-05 macOS（MacBook Pro）：`verify_bootstrap.py` 與 `--staged` 均通過 65 項，exit 0；全域 handoff skill 與部署包同版。
- 本輪只改 v4 草稿（implementation_v4、target-shape、草稿歷史、名詞表、待決事項、roadmap）與 `HANDOFF.md`；部署、骨架跳版與 hook 接線驗收不適用。未跑 handoff-ab、Windows 或已部署專案驗收。

## 懸置事項（AI 勿自行處理）

- 無。
