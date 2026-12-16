# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-15 22:32（+08）
- **交棒者**：Codex／Windows（Antigravity D1 探針完成，轉 Mac 實作 Windows 啟動器）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Codex CLI ／ ㊣　12.15.22｜待指派｜工作中｜交棒0次（開工 2026-12-15 22:34 +08）
- **骨架版本**：`2026-12-15.1`
- 本機能力：三台 git push 都可用。Mac mini：Python 3.15.2，有 `uv`、`.venv`、Codex CLI 0.174.0；`claude` 不在 PATH，由 `CLAUDE_CODE_EXECPATH` 指到；預設設定的 `claude -p` 登入已過期（12-15），handoff-ab 的 `pb-handoff-ab/claude-config` 仍有效。MacBook Pro：Python 3.13.7，沒有 `uv` 與 `.venv`（驗證器不跑要 `markdown-it-py` 的三支測試，不影響）；12-15 用 Homebrew 裝了 Codex CLI 0.177.4，沒登入。Windows 11：Python 3.13.15（用 `python`；`python3` 是 Store 替身，不印任何東西就 exit 49，看起來像跑完），沒有 `uv` 與 `.venv`，有 Codex CLI 0.174.0。

## 目前進度

- 期 4 文件結構整理中，見[路線圖的各期進度](docs/roadmap.md#各期進度)與[項目表](docs/roadmap.md#項目)。部署結構修正已推到 `d454170`，含首次建制分流、理由核對、暫存必備檔、共用內容摘要、路線圖檢查與指南導覽。12-15 再修未部署引用誤報（`9535bfb`），並依 D10 對照把共用規則 4 縮成只留沒考到的部分（`e8cdc17`）。
- 目前部署內容 `44cccd0d5325` 修正 Antigravity 讀檔誤擋，尚未跳版。`f7b7088` macOS 完整驗證 85 項通過並登記，Windows 部署驗證未驗證。
- 12-15 `1d43057` Q119 恢復 Antigravity CLI 與桌面 App（不含 IDE）。[計畫書](docs/add-agy-back/plan.md)開頭有雙平台 D1 結果。3.28 經 Git 單次別名啟動 Bash，Windows 正式接線未驗證。本 repo 不接 Antigravity。
- 兩份結構檢查已退役、封存到 `archive/docs/`，還沒定論的整合在 [結構檢查待定](docs/結構檢查待定.md)。

## 未完成／下一步

1. 依[計畫書](docs/add-agy-back/plan.md)第 6 節逐批請准 D2、D3、D6、D4。macOS CLI 的 D2 第一批已完成。發布前另外還要：Claude Code 真實首次建制（七天窗 12-17 15:00 重置後請准）、已部署專案 `bootstrap.py update` 升級實測（要使用者選專案，先在目標專案接棒）；都過了再發布（期 5）。
2. Q115 交接程式與 Q117 共用檔搬到中立目錄已定做，同一輪排在 v4 發布之後（[實施計畫](docs/design/implementation.md#暫緩與另案)）；[結構檢查待定](docs/結構檢查待定.md)剩未驗證三項。
3. 54／D10 的範圍見[規則帳](docs/design/spec-rationale.md#規則帳)。12-15 補跑無開場事實的對照（`D10-R4/3`、`/4`，結果在 `experiments/handoff-ab/V4-RESULTS.md`），使用者決定共用規則 4 只撤「工作中」是別人與歷史分岔兩項（已改）；Windows 全域 skill 重裝仍暫緩。對照已用 12／24 次，執行設定見[實測說明](experiments/handoff-ab/README.md)。模型實測依專用規則 8 逐批請准，撤規則由使用者決定。
4. Claude Code 與 Codex 的能力表「限制花費或子代理」四格只查了文件（`src/kit/capabilities.json` 備註），Claude 週用量 12-17 重置後再請准實測，預計 2–4 次呼叫。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜的規則變更注意事項](.claude/skills/verifier-change/SKILL.md#新增或改規則)。
- 其他機器的 clone 還留著已刪的舊分支與標籤：`git fetch --prune` 只清遠端追蹤分支，不要用 `git push --all`、`--tags` 把它們推回來。
- `AGENTS.md` 現為 12175 位元組，距 12 KiB 上限剩 113 位元組（12-15 共用規則 4 縮短後）；本 repo 的按需讀取還沒有文件指南那一列，Q116 定案維持 Q101。
- `VERSION` 12-15 已跳到 `2026-12-15.1`；Windows 沒驗之前，`sync_project.py --write` 與發布都會被擋。
- Antigravity 的開場與 push 轉接從 `.agents/` 啟動。更新時既有 `.agents/hooks.json` 若不同，保留原檔，檢查 `.bootstrap-new`。不要將探針結果當成實際部署驗收。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- 做某件事才用得到的注意事項在操作食譜（`AGENTS.md` 按需讀取）；跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。

## repo 外成果

- Windows CLI 更新至 1.5.31，D1 暫存目錄 agy-d1-e6a169532f（前兩筆 manual 為自測）。Gemini 4 Hydrogen Low 核准 2 次，送出 1 次 agy -p，觀察到兩組 PreInvocation／PostInvocation，按 2 次計。桌面 App 2.41.1（agy-app-d1-777084f4）另核准 2 次，使用者送出一次，亦觀察到兩輪。測後週／五小時剩餘 90%／93%。
- Mac mini 以 Homebrew 安裝 agy 1.5.25 並完成登入。D1 CLI 2 次、App 2.41.1 一次，開場注入與拒絕原因通過。 探針在 Mac 暫存資料夾 `agy-d1.SPlDfrVH`，實測摘要已寫進計畫書，PC 不需搬檔或憑證。
- 全域 handoff skill（`~/.claude/skills/handoff/`、`~/.codex/skills/handoff/`）：Mac mini 兩份 12-15 照範本覆蓋，跳版時只換版本標記為 `2026-12-15.1`，Mac 上次同步 env、mode-0、mode-a-stop，六個檔跟範本相同；舊的 `reasons.md` 12-15 照使用者同意移到垃圾桶；Windows 兩份上次核對是 2026-12-14，合併觸發詞未同步，重裝暫緩；MacBook Pro 兩份是 2026-11-21.3，比範本舊，重裝由使用者決定。
- 已部署專案清單：Mac mini 的 `.git/deployed-projects.json`（含本機路徑，不提交）。
- handoff-ab 的受測工作區與登入設定，在 Mac 與 Windows 的暫存目錄：位置與哪些要留著，見 `experiments/handoff-ab/README.md`「repo 外的工作區」。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`；Windows 把 `python3` 換成 `python`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：Windows 2026-12-15 22:32（+08），`--staged` 判定：通過——交接文件檢查，其他項目沒查（0 秒）
- macOS CLI D3 前兩批讀檔遭拒，第三批明確回 allow 後 7 組路徑與暗號通過。12-16 另驗原生 deny、ask，非互動模式均拒絕，核准 4 輪、記到 3 輪，週額度剩 90.29%。已套用修正，跨工具變異 31 筆通過。
- 12-15 macOS CLI 1.5.25 D2 第一批通過：入口暗號、開場事實、push 拒絕與專案接線。暫存專案 agy-d2.lHmzPHgT，核准與實際各 2 輪，週額度剩 94.76%。
- D3 暫存目錄 agy-d3.GqjpIFLL、agy-d3b.AMBNhGLx、agy-d3c.sQaFcaMY，權限對照 agy-perm.SbGbIlsw。雙平台 D1 與各批證據見[計畫書](docs/add-agy-back/plan.md)。
- 12-15 macOS 加入 Git 啟動指令與部署測試後、跳版前，驗證器變異 93 筆通過（含 Antigravity 接線）。跳版後 54810a7 完整驗證 85 項通過，變異全套未重跑。上棒能力表變異 20 筆與跨工具變異 29 筆通過。
- macOS 2026-12-15 在 `e09a406ff12b` 上：11／F46 對等通過；驗證器變異 92 筆、檢查模組變異組 184 筆全 killed（10／F29、11／F46）；之後重跑受影響的單項也 killed，F46 對等在 `f5078f609017` 重跑通過。跳版後沒重跑。
- 真實 AI 首次建制：Codex（macOS，`3f4c688ef6e7`）一次通過，細節在[結構檢查待定](docs/結構檢查待定.md)。
- 未驗證：
  - Antigravity Windows D1 桌面 App 信任提示及送出時的模型（預計 Hydrogen High，事後選單為 Neon High，事件未記模型）、CLI 與 App 的 PostToolUse 與殼層執行檔、除 macOS CLI 首批外的 D2、D3 的 Windows 與 App、修改版實推及互動詢問、D4、D6 與 Windows D5；macOS D1 沒觀察到 PostToolUse，其他工作區的信任與續接舊對話未驗證。
  - Claude Code 與 Windows 的真實首次建制（Codex 每格一次）、已部署專案升級、A6：見[結構檢查待定](docs/結構檢查待定.md)。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫（`batch.py` 的登記與核對 12-14 用過兩批）、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 在真正的 `workspace-write` 下擋不擋 `git push origin main --force`（12-12 那次實際生效的是 `read-only`，要先在隔離的 `CODEX_HOME` 設好 Windows 沙箱，要呼叫模型、先請准）；互動模式實推；已部署專案同步後的 hook（含新 session）。
  - 能力表：SessionEnd 只在 macOS 驗了非互動模式結束（兩工具都觸發），互動關閉、閒置逾時與 Windows 沒測；限制花費或子代理見下一步第 4 項。
  - D10-R4 每格一次、Windows 沒測；共用規則 4 縮減後的條文沒再跑對照。
  - 兩個專案改過的食譜沒實際用過：拆檔後沒跑過一份摘要、補入口檔的 mod 沒在有資料的 Windows 開過面板（mod 自己的測試通過）。
  - handoff-ab 每格只跑一次，可靠性未驗證；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
