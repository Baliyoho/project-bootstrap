# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-15 13:15（+08）
- **交棒者**：Codex CLI／Mac（檔案結構檢查與裁定紀錄）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Codex CLI ／ ㊣　12.15.13｜待指派｜工作中｜交棒0次（開工 2026-12-15 13:22 +08）
- **骨架版本**：`2026-12-14.2`
- 本機能力：三台 git push 都可用。Mac mini：Python 3.15.2，有 `uv`、`.venv`、Codex CLI 0.174.0；`claude` 不在 PATH，由 `CLAUDE_CODE_EXECPATH` 指到。MacBook Pro：Python 3.13.7，沒有 `.venv`。Windows 11：Python 3.13.15（用 `python`，`python3` 是替身），沒有 `uv` 與 `.venv`，有 Codex CLI 0.174.0。

## 目前進度

- 期 4 文件結構整理中，見[路線圖的各期進度](docs/roadmap.md#各期進度)與[項目表](docs/roadmap.md#項目)。本棒依 Opus 回應整理來源端文件與註解，未變更部署內容。
- 等 Windows 首次試跑部署驗證，兩平台紀錄見 [deploy-verified.json](docs/deploy-verified.json)。此前已同步的專案使用共用結構段調整前的內容，逐案確認查下方私人清單。
- `docs/本 repo 檔案結構檢查.md` 保留檢查當時的行號、Opus 回應和 astra執行欄。37 項中 21 項標「改了」，A13、B12 涉及同步器的註解仍待整理。使用者裁定見[決策紀錄](docs/history.md#決策紀錄) Q105–Q113，九項均已定案、尚未實作。

## 未完成／下一步

1. Windows 接棒試跑部署驗證，按[交接快照食譜](.claude/skills/repo-handoff-snapshot/SKILL.md#坑)核對紀錄與耗時。這次不發布，未達成也如實交棒，回 macOS 修。若交棒工具本身出錯就停下回報。
2. 回 macOS 核對 `python3 -X utf8 tools/deploy_records.py`，依結果更新 7／F35 的說明及 I8、I9 的缺口。部署內容改變後兩平台重驗。
3. Windows 試跑後回 macOS，依 Q105–Q113 處理 B9、C1、C4、C8、A10、B3、B10、C7、C3，並核對報告其餘未標記項目。實作時在同一提交記下對應裁定的落實範圍，保留原決策紀錄。下次驗證器大改完補全套變異測試。
4. 54／D10 的範圍見[規則帳](docs/design/spec-rationale.md#規則帳)。使用者暫緩無開場事實的對照和 Windows 全域 skill 重裝。對照已用 6／24 次，執行設定見[實測說明](experiments/handoff-ab/README.md)。模型實測依專用規則 8 逐批請准，撤規則由使用者決定。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜的規則變更注意事項](.claude/skills/verifier-change/SKILL.md#新增或改規則)。
- 其他機器的 clone 還留著已刪的舊分支與標籤：`git fetch --prune` 只清遠端追蹤分支，不要用 `git push --all`、`--tags` 把它們推回來。
- 部署內容 12-15 變了、`VERSION` 沒跳：要再同步到已部署專案之前先跳版（專用規則 5），否則各專案分不出拿到哪一份。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- 做某件事才用得到的注意事項在操作食譜（`AGENTS.md` 按需讀取）；跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。

## repo 外成果

- 全域 handoff skill（`~/.claude/skills/handoff/`、`~/.codex/skills/handoff/`）：Mac mini 兩份是 2026-12-14.2，跟範本相同；Windows 兩份是 2026-12-14（內容相同、只差版本標記）；MacBook Pro 未驗證。
- 已部署專案清單：Mac mini 的 `.git/deployed-projects.json`（含本機路徑，不提交）。
- handoff-ab 的受測工作區與登入設定，在 Mac 與 Windows 的暫存目錄：位置與哪些要留著，見 `experiments/handoff-ab/README.md`「repo 外的工作區」。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-15 13:15（+08），`--staged` 判定：通過——部署包驗證 85 項全部通過（18 秒）
- macOS 2026-12-15 完整驗證 85 項通過。部署內容 `28d42ed609b0` 未變。C3 暫存專案實測未達成，缺欄位或標題 36 例只補回 4 例，詳見結構檢查報告 C3。
- 未驗證：
  - Windows：部署驗證 `--deployed`、接棒自動驗與交棒帶紀錄，只在 macOS 模擬過，沒在 Windows 跑過。
  - 驗證器變異全套未重跑。「需求項次與 ID」「Codex Windows 判讀」與同步工具只跑過單項，「規則引用有前綴」「範本裡的產生副本」尚缺停用證明。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫（`batch.py` 的登記與核對 12-14 用過兩批）、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 在真正的 `workspace-write` 下擋不擋 `git push origin main --force`（12-12 那次實際生效的是 `read-only`，要先在隔離的 `CODEX_HOME` 設好 Windows 沙箱，要呼叫模型、先請准）；互動模式實推；已部署專案同步後的 hook（含新 session）。
  - 能力表兩列：限制花費或子代理、關掉 session 的事件。
  - 兩個專案改過的食譜沒實際用過：拆檔後沒跑過一份摘要、補入口檔的 mod 沒在有資料的 Windows 開過面板（mod 自己的測試通過）。
  - handoff-ab 每格只跑一次，可靠性未驗證；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
