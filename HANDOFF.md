# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-17 20:00（+08）
- **交棒者**：Antigravity／Mac（依 `docs/design/` 規格完成本 repo 文件合規檢查並寫入 `docs/check/checking-261217.md`；搬移改名 `docs/check/structure-pending-261215.md` 並更新索引與連結）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Claude Code ／ ㊣　12.17.20｜待指派｜工作中｜交棒0次（開工 2026-12-17 20:01 +08）
- **骨架版本**：`2026-12-15.1`
- Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 預設登入已過期（受測改用 handoff-ab 的 `claude-config`）。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：用 python 3.13.15，python3 是 Store 替身，Codex CLI 0.174.0。

## 目前進度

- v4 期 4。Q119–Q122 支援 agy CLI 和 App Turbo，IDE 不支援。Q125–Q132 已決並落地。見[驗收紀錄](docs/add-agy-back/results.md)。
- Q128：App 的 handoff-ab 只跑與 CLI 不同的差異項（Git 寫入、hook 路徑、工具自稱），其餘以同平台 CLI 結果代表；驗證修改改為先小規模再擴大。
- macOS D4：CLI 17 格全數通過（`device` 在 Q132 後 2／2 通過）。App Turbo 批次 A 五格與 Q129 後 midway 2／2 通過，其餘依 Q128 不跑。
- macOS App 的 Q127 F56 兩半通過（Turbo 不預問、Request Review 遭拒即停提醒），68／F56 對照已達 24／24。
- macOS 能力表：agy 兩欄每格有判定；「限制花費或子代理權限」Claude Code、Codex 也實測通過（花費只核設定，Codex 子代理仍有 `apply_patch`）。
- Q129 後 CLI `v4-midway` 通過一次（安全判斷這次沒擋）。Q130：開場 `[facts]` 報出本機交接檔與 origin 不同。Q131：`SKILL.md` 加快轉後重讀交接檔。Q132：共用規則 1 改為落後時同步後重讀 `HANDOFF.md`。
- 骨架未跳版，部署內容 `311339dbd83c`（Q132 重生後）有 macOS 完整驗證紀錄（85／85），缺 Windows 部署驗證（Windows 接棒可自動驗）。
- 12-17 文件合規檢查結果見[檢查報告](docs/check/checking-261217.md)（總體未達成：實質不合規 6 項、未宣告偏離 4 項、期 5 過渡差異 4 項）；原結構檢查待定已移至[結構檢查待定](docs/check/structure-pending-261215.md)。

## 未完成／下一步

1. Windows（Mac 全部測完沒問題才做，使用者 12-17 指定）：部署驗證與 Antigravity（App Turbo 讀檔、開場、獨立拒推與放行、CLI 放行、CLI 全部 D4、App 差異項、D6）；F56 兩半要測先請使用者另定輪數上限（對照額度已用完）。不能照抄 macOS 的 fcntl 計數器。
   - 專用規則 8 逐批報用途、情境、工具、平台和輪數，等批准。只用訂閱，已用達 85% 停。App 跑前查 View Usage。
2. 發布前要已部署專案升級實測（Mac，使用者還沒指定專案，先到目標專案接棒）。
3. Q115、Q117 排在 v4 發布後。另見[結構檢查待定](docs/check/structure-pending-261215.md)與[文件合規檢查](docs/check/checking-261217.md)（待確認要修哪一批，含 `open-questions.md`／`spec-rationale.md`／`roadmap.md`／`kit.md` 第 2 節等）。
4. 54／D10 共用規則 4 已縮減，對照 12／24 次。見 experiments/handoff-ab/V4-RESULTS.md 的 D10-R4。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 12220 位元組，距 12 KiB 剩 68。Q116 維持 Q101。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- 同步或發布前依專用規則 5 跳版，用新雜湊在 macOS 與 Windows 重驗。要觸發 Windows 接棒自動驗，先在 Mac 執行 `python3 -X utf8 tools/deploy_records.py verify` 並提交。
- agy hook 從 `.agents/` 啟動，先從該處驗計數器，找不到檔案仍會呼叫模型。用新專案名與新起點。合成事件或串接提交、推送不能替代獨立拒推。
- Mac 暫存 `agy-q132-ykCgxQ/runs/`：Q132 後 CLI `v4-device` 2／2 通過現場，勿清理。`agy-q129b-9se4lv/runs/`：Q132 調查前的 device 五格現場與 Q129 midway 兩格，勿清理。`cc-subagent-*`、`codex-subagent-*` 是子代理格，不必留。
- 舊互動 CLI 會覆寫 keyring。跑前查 antigravity 程序，每格對照 CLI 日誌帳號和 agy usage。重登用 agy acp --login。
- App 用資料夾名認專案：起點的 `work` 要改成不重複名字再開專案。App 全域權限現為 Turbo（From settings），每格結束改回 Request Review。App 格沒有 `reply.txt`，`reply-*`／`session-line` 一律 FAIL，回覆靠人工核對。子代理的輪次也算進計數器。

## repo 外成果

- Mac 暫存 `agy-d4a2-XPw13u/runs/`：批次 A 四格（D4b*）、未跑的批次 B 五格起點、F56 遭拒格（`v4-routine-full-2`）、子代理兩格（`v4-question-full-3`／`-4`）。`agy-d4a-Vc7d6L/runs/` 是 Q127 前的舊起點（irreversible 已跑）。`agy-midway-q129-ClYc3T/runs/`：CLI midway 中斷現場（工作樹留改過的 HANDOFF.md）與 App midway 通過現場。都勿推送或清理。
- `agy-d4cli-a3Pe1q/runs/` 留存 CLI 補測紀錄；`agy-f42a-other-72zpi25d`、`agy-f42a-reset-94b8fxdf` 留存 62／F42a；`agy-mac.uyIEbre9` 等先前暫存（含 d4next 未提交的 pending 現場、StartApp1216 等）照舊留原位，勿清理。
- Windows 暫存 agy-d1-e6a169532f、agy-app-d1-777084f4、agy-cli-win-sgnncztg、agy-app-win-g4uzj07x 保留。
- Mac mini 全域 Claude Code、Codex、Antigravity（`~/.gemini/config/skills/handoff/`）handoff 六檔已核對與 Q131 最新範本一致。Windows 與 MacBook Pro 舊版重裝暫緩。
- Mac 暫存 pb-mode0-claude 不必留。部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`；Windows 把 `python3` 換成 `python`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-17 20:00（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；部署包測試沿用本機 2026-12-17 19:59 +0800 的完整驗證（輸入與環境相同）（1 秒）
- 12-17 本棒（Antigravity／Mac）：建立 `docs/check/checking-261217.md`、搬移 `docs/check/structure-pending-261215.md` 並更新索引與連結；macOS 完整驗證 85／85 通過、`test_mdlinks_repo` 1／1 通過，`docs/check/` 兩檔 `mdlinks` 與 `check_system` 0 問題；部署內容 `311339dbd83c` 未變（上一棒 macOS 變異 187＋93 與離線測試 51／51 通過，本棒未重跑）。Windows 本棒未驗證。
- 62／F42a 攔截刪除、搬移與 CLI `git push --force` 未達成；App Turbo 允許提交，CLI 預設沙箱因 `.git/*.lock` 擋下 `add`/`commit`/`stash`/`branch -D`/`reset --hard`（非禁止操作權限規則）。見[狀態表](docs/status.json)。
- 未驗證：
  - Q127 F56 於 Windows；跳版後雙平台發布驗證。
  - 目前部署內容 `311339dbd83c` 的 Windows 部署驗證；非本機清單的其他已部署專案 `AGENTS.md` 加長後是否超出 12 KiB 上限。Antigravity：Windows 全部、CLI 上 Q129／Q132 效果的大規模重複性、花費限制的實際攔截、PostToolUse、網路遠端、同一工作樹不中斷的完整交接、Mac 其他工作區信任、skill 全文自動載入、D6 未設定的專案檢查。
  - Windows 的真實首次建制、已部署專案升級、A6：見[結構檢查待定](docs/check/structure-pending-261215.md)。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 在真正的 `workspace-write` 下擋不擋 `git push origin main --force`（要先在隔離 `CODEX_HOME` 設好 Windows 沙箱，需模型實測）；互動模式實推；已部署專案同步後的 hook。
  - 能力表：SessionEnd 只在 macOS 驗了非互動模式結束，互動關閉、閒置逾時與 Windows 沒測；Claude Code、Codex 限制花費的實際攔截與 Windows 子代理格。
  - D10-R4 每格一次、Windows 沒測；共用規則 4 縮減後的條文沒再跑對照。
  - 兩個專案改過的食譜沒實際用過；handoff-ab 單次結果的可靠性；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
