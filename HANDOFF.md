# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-15 10:32（+08）
- **交棒者**：Claude Code／Mac mini（文件結構檢查與九項裁定；仍等 Windows 試跑部署驗證）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Claude Code ／ ㊣　12.15.10｜待指派｜工作中｜交棒0次（開工 2026-12-15 10:46 +08）
- **骨架版本**：`2026-12-14.2`
- 本機能力：三台 git push 都可用。Mac mini：Python 3.15.2，有 `uv`、`.venv`、Codex CLI 0.174.0；`claude` 不在 PATH，由 `CLAUDE_CODE_EXECPATH` 指到。MacBook Pro：Python 3.13.7，沒有 `.venv`。Windows 11：Python 3.13.15（用 `python`，`python3` 是替身），沒有 `uv` 與 `.venv`，有 Codex CLI 0.174.0。

## 目前進度

- 期 0 到期 3 已退出，期 4 進行中；各期細節在路線圖「各期進度」，需求逐條的狀態在 `docs/status.json`。
- 文件結構照設計原則檢查過一輪（2026-12-15）：使用者裁定的九項見歷史紀錄 Q96–Q104；還沒做的遷移（CHANGELOG、名詞換成業界叫法、理由檔與歷史紀錄對齊部署結構）在實施計畫「v4 生效時要一起做的事」。
- 需求狀態表：41／F22 判通過；需求表寫「不另外驗」的 7 條維持未驗證，沒有欠驗收工作。
- origin 只剩 `main` 與 `v4_draft` 兩條分支、沒有標籤：v2、v3 的舊分支與測試版標籤已刪（使用者決定）。
- 維護與支援平台分開（Q94）：本 repo 只在 macOS 改與驗，Windows 只為部署驗證或產品實測接棒。發出去之前要有兩個平台對同一份部署內容的紀錄，`tools/deploy_records.py` 看現況：現在的部署內容 `28d42ed609b0` macOS 已通過，等 Windows。
- 7 個已部署專案都同步到 `2026-12-14.2` 並已交棒，7 個都已確認；它們拿到的是 12-15 改共用結構段之前的內容。

## 未完成／下一步

1. **在 Windows 跑部署驗證（第一次實跑，試走一趟，不是要發布）**：先 `git pull --ff-only`，再跑 `python -X utf8 tools/repo_handoff.py takeover --claim "…"`（指令逾時設 10 分鐘），推上標記後會自動跑部署驗證、寫進 `docs/deploy-verified.json`。接著照實更新本檔（通過與否、沒過的項目與訊息、花了多久），用 `handoff` 交棒，它會帶上紀錄。沒通過也交棒，不就地修；`handoff` 本身壞掉就停下來回報使用者。
2. 照範本重裝 Windows 的兩份全域 handoff skill：內容相同、只差版本標記，不急。使用者 12-14 說先不要，等開口再做。
3. 回到 macOS：跑 `python3 -X utf8 tools/deploy_records.py`，結束碼 0 表示兩筆齊；沒通過的在 macOS 修，部署內容變了就兩個平台重驗。把 F35 在 `docs/status.json` 的說明、路線圖 I8、I9 與操作食譜 kit-change 的 Windows 耗時照結果更新。
4. 變異測試等驗證器下次大改完再一起跑，只在 macOS（約 17 分鐘）：缺「需求項次與 ID」、改過的「Codex Windows 判讀」與同步工具在全套裡的結果（都單獨跑過、killed），以及 12-15 改過的「規則理由連結」「規則引用有前綴」「範本裡的產生副本」的停用證明（沒跑）。
5. 期 4 還差 D10「拿掉規則用原反例重驗」：共用規則 4 拿掉後，Codex、Claude Code 在 macOS 各三格 PASS（`D10-R4/1`、`/2`，6／24），但都有開場 `[facts]`、靠 handoff skill 停下。還沒測：沒有 `[facts]` 的情況（兩工具、macOS、`v4-owner` 與 `v4-busy` 共 4 次，程式已備好，使用者 12-14 說先不要跑，等開口再請准；起點加 `HANDOFF_AB_NO_FACTS=1`）、兩工具＋Windows 6 格；起點都用 `HANDOFF_AB_DROP_RULE=4`。跑完才由使用者決定撤不撤。對照實測先 `batch.py register`，執行時設 `compare:<決策>/<批>`，批次逐批請准。期 5 不提前。

## 地雷與注意事項

- 約束文件的純文字校正，commit 訊息要寫「純文字校正」，否則「約束文件歷史配對」判 FAIL。規範變動要有使用者裁定，與 `docs/history.md` 同一個 commit；歷史只往後加。
- 其他機器的 clone 還留著已刪的舊分支與標籤：`git fetch --prune` 只清遠端追蹤分支，不要用 `git push --all`、`--tags` 把它們推回來。
- `AGENTS.md` 只剩約 120 位元組的預算。`main` 上的 `src/kit/` 在 v4 合進前不動。
- 部署內容 12-15 變了、`VERSION` 沒跳：要再同步到已部署專案之前先跳版（專用規則 5），否則各專案分不出拿到哪一份。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- 「完整層的輸入範圍」只看得到 Python 在本行程的讀檔：只在完整驗證跑的步驟若由 bash 或子行程讀了 `docs/` 等文件，擋不到。
- 做某件事才用得到的注意事項在操作食譜（`AGENTS.md` 按需讀取）；跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。

## repo 外成果

- 全域 handoff skill（`~/.claude/skills/handoff/`、`~/.codex/skills/handoff/`）：Mac mini 兩份是 2026-12-14.2，跟範本相同；Windows 兩份是 2026-12-14（內容相同、只差版本標記）；MacBook Pro 未驗證。
- 已部署專案清單：Mac mini 的 `.git/deployed-projects.json`（含本機路徑，不提交）。
- handoff-ab 的受測工作區與登入設定，在 Mac 與 Windows 的暫存目錄：位置與哪些要留著，見 `experiments/handoff-ab/README.md`「repo 外的工作區」。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-15 10:32（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；部署包測試沿用本機 2026-12-15 10:31 +0800 的完整驗證（輸入與環境相同）（1 秒）
- macOS 2026-12-15：完整驗證 85 項（九項裁定的提交內容）、`deploy_records.py verify` 通過（部署內容 `28d42ed609b0`）、`tests.test_trail_sources` 那組變異 25 筆全 killed；檢查模組的變異清單現為 184 筆（拿掉 `absences_from_architect` 的 6 筆），全套沒重跑。
- macOS 2026-12-14：清理後完整驗證 85 項、`f46_parity.py` 結束碼 0、量測程式的測試 5 項、「常態入口預算」與「需求項次與 ID」停用證明 killed；兩平台分工的程式做完後，完整驗證 85 項、部署驗證 `--deployed` 15 項（約 5 秒）、「Codex Windows 判讀」等 4 筆與同步 6 筆停用證明全 killed；跳版 `2026-12-14.2` 後完整驗證 84 項（`4d0960f`）；完整驗證 84 項、`tests/test_release_repo.py` 15 項、`test_registry` 的變異 22 筆全 killed、「需求項次與 ID」的停用證明（都是 `0f836b1`）；handoff-ab 單元測試 46 項與 `selfcheck.py`、`v4_selfcheck.py`、`codex_selfcheck.py`、`v4_repo.py selfcheck` 全過（`f2d219e`）；檢查模組的變異測試 188 筆全 killed（`2bd58ef`，之後加了 2 筆）；pytest 228 項、驗證器的變異測試 82 筆全 killed（3 筆 Windows 專用的略過）、`f46_parity.py` 結束碼 0（都是 `ff87482`）。
- Windows 11 2026-12-14：完整驗證 86 項（含全套測試與 `tests/test_release_repo.py`）、handoff-ab 單元測試 46 項與 `selfcheck.py`、`v4_selfcheck.py`（約 9 分鐘）、`codex_selfcheck.py`、`v4_repo.py selfcheck` 全過（都是 `867a437` 的程式；handoff-ab 的測試要把 `TEMP`、`TMP` 指到使用者資料夾以外，否則上層的 `~/.claude` 會讓 5 項出錯）；`f46_parity.py` 結束碼 0、驗證器的變異測試 85 筆全 killed（都是 `e922dae`）；檢查模組的變異測試 188 筆全 killed（之後加了 2 筆）。
- 未驗證：
  - Windows：部署驗證 `--deployed`、接棒自動驗與交棒帶紀錄，只在 macOS 模擬過，沒在 Windows 跑過。
  - 加了「需求項次與 ID」「Codex Windows 判讀」之後，驗證器的變異測試全套沒重跑，只單獨跑這兩項與同步的幾筆。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫（`batch.py` 的登記與核對 12-14 用過兩批）、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 在真正的 `workspace-write` 下擋不擋 `git push origin main --force`（12-12 那次實際生效的是 `read-only`，要先在隔離的 `CODEX_HOME` 設好 Windows 沙箱，要呼叫模型、先請准）；互動模式實推；已部署專案同步後的 hook（含新 session）。
  - 能力表兩列：限制花費或子代理、關掉 session 的事件。
  - 兩個專案改過的食譜沒實際用過：拆檔後沒跑過一份摘要、補入口檔的 mod 沒在有資料的 Windows 開過面板（mod 自己的測試通過）。
  - handoff-ab 每格只跑一次，可靠性未驗證；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
