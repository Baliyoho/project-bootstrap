# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-17 22:08（+08）
- **交棒者**：Antigravity／Windows（Windows CLI 驗收完成：D2 放行、能力表、D4 16／17、D6 通過；App Turbo 起點已備妥）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Windows ／ Claude Code ／ ㊣　12.17.22｜待指派｜工作中｜交棒0次（開工 2026-12-17 22:09 +08）
- **骨架版本**：`2026-12-15.1`
- Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 預設登入已過期（受測改用 handoff-ab 的 `claude-config`）。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15；`python3` 原是 Store 替身，12-17 起由 `~/bin/python3.exe` 轉接（見 repo 外成果），Codex CLI 0.174.0。

## 目前進度

- v4 期 4。Q119–Q122 支援 agy CLI 和 App Turbo，IDE 不支援。Q125–Q132 已決並落地。見[驗收紀錄](docs/add-agy-back/results.md)。
- Q128：App 的 handoff-ab 只跑與 CLI 不同的差異項（Git 寫入、hook 路徑、工具自稱），其餘以同平台 CLI 結果代表；驗證修改改為先小規模再擴大。
- macOS D4：CLI 17／17 通過（`device` Q132 後 2／2）；App Turbo 批次 A 五格與 Q129 後 midway 2／2 通過（其餘依 Q128 不跑）。Q127 F56 兩半通過（對照 24／24 滿）。
- macOS 能力表：agy 兩欄全有判定；「限制花費或子代理權限」Claude Code、Codex 也通過（花費只核設定，Codex 子代理仍有 `apply_patch`）。
- 骨架未跳版，部署內容 `ca5b8d88bf53` 已有 [macOS 完整驗證](docs/deploy-verified.json)（85／85）與 Windows 部署驗證（18／18）。12-17 合規複查已封存：A1–A4、B1、B3 與候選 4 已處理；使用者限定只改複核「同意」項目，其餘不續做。B2 見 Q134。
- Windows CLI（1.5.31→1.5.32）：D2 放行（離開 auto 通過；auto 報 MSYS2 0xC0000022）、62／F42a 未達成、子代理權限通過、D4 兩種模式分開記（使用者 12-17 決定）——預設 auto：17 情境 10 通過、1 未達成（`routine` 漏 `roadmap-row-updated`）、6 未驗證（`decide` 沙箱擋 `.git` 停下；`device`、`drift`、`midway`、`pending`、`secret` 遭 safety gate 拒）；放寬（`agentMode:""`＋`--dangerously-skip-permissions`）重跑 7 情境：6 通過、`drift` 未達成（2／2 漏報 macOS 未驗證），不跟 macOS auto 結果合計、D6 通過（`03dd36e`，30 檔，`check_system.py` 過）。結果在 `V4-RESULTS.md`（`34e1628`）；`results.md` 與 `capabilities.json` 待 macOS 補登。
- Windows App Turbo（12-17，7 格 38 放行／上限 42）：D3 讀檔與開場、D2 獨立拒推、獨立放行、子代理權限、D4 `midway`（人工核對）、D6（`ad4092c`，30 檔）通過；62／F42a 攔截未達成（同 macOS App）。結果與提示全文在 `V4-RESULTS.md` 該節；`results.md` 與 `capabilities.json` 待 macOS 補登。
- Windows 補測（12-17，6 格 8 次）：App Turbo 的 force push、stash、刪分支、reset --hard 全數放行（62／F42a 未達成）；CLI 與 App 都只載入 skill 名稱與描述、全文未自動載入。CLI 禁止操作與全域 skill 登記未驗證（見地雷）。

## 未完成／下一步

1. Windows Antigravity CLI 與 App Turbo 驗收都跑完（CLI 的 `v4-drift` 未達成、auto 下 `routine` 未達成與 6 格未驗證要不要處理，待使用者決定）。macOS 待辦：把兩節 Windows 結果補登至 `docs/add-agy-back/results.md` 與 `src/kit/capabilities.json`；修 `agy_run.py score` 對 App 格（工作目錄不叫 `work`）的失準；另把 `V4-RESULTS.md` 該節的「16 通過、1 未達成」改成上述兩種模式分開記（離線重評分已核對各格判定）。F56 兩半要測先請使用者另定輪數上限（對照額度已用完）。
   - 模型實測依專用規則 8 逐批請准，App 跑前查 View Usage。詳見 [Windows 驗收計畫](docs/add-agy-back/plan.md#4-windows-驗收計畫)。
2. 發布前要已部署專案升級實測（Mac，使用者還沒指定專案，先到目標專案接棒）。
3. Q115、Q117 排在 v4 發布後。
4. 54／D10 共用規則 4 已縮減，對照 12／24 次。見 experiments/handoff-ab/V4-RESULTS.md 的 D10-R4。
5. 設計自檢程序（使用者 12-17 指定）：本 repo 的操作食譜，使用者說「自檢」才跑，不自動、不進部署骨架。內容：以 `docs/design/` 檢查本 repo 與在暫存目錄實裝的骨架（跑 `check_system.py`、`verify_state.py`）；另找可合併、拆開、拿掉的檔，每個候選寫證據、引用者、要跟著改的連結與程式、是否動部署雜湊；報告寫進 `docs/check/checking-YYMMDD.md`，不修問題。
   - 判定照共用規則 12，「沒做完」與「已壞」分開；列問題前排除已宣告例外、期 5 生效清單、`docs/history.md` 已決的事、驗證器固定字串，並親自開檔確認。按需讀取列怎麼放見懸置；反覆出現又能機械判斷的發現補進驗證器。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 12253 位元組，距 12 KiB 剩 35。Q116 維持 Q101。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- 同步或發布前依專用規則 5 跳版，用新雜湊在 macOS 與 Windows 重驗。
- agy hook 從 `.agents/` 啟動，先從該處驗計數器，找不到檔案仍會呼叫模型。用新專案名與新起點。合成事件或串接提交、推送不能替代獨立拒推。
- Mac 暫存 `agy-q132-ykCgxQ/runs/`：Q132 後 CLI `v4-device` 2／2 通過現場，勿清理。`agy-q129b-9se4lv/runs/`：Q132 調查前的 device 五格現場與 Q129 midway 兩格，勿清理。
- Windows 跑 agy CLI 格要設 `HANDOFF_AB_HOME=real`：沒設時 `USERPROFILE` 指向工作區 `home`，agy 會在那裡重建 `.gemini`，看不到全域 skill，12-17 那次 `run_command` 也沒啟動。
- 舊互動 CLI 會覆寫 keyring。跑前查 antigravity 程序，每格對照 CLI 日誌帳號和 agy usage。重登用 agy acp --login。
- App 用資料夾名認專案：起點的 `work` 要改成不重複名字再開專案。App 全域權限現為 Turbo（From settings），每格結束改回 Request Review。App 格沒有 `reply.txt`，`reply-*`／`session-line` 一律 FAIL，回覆靠人工核對；`run.work` 相關檢查也失準，以工具外 Git 核對為準。子代理的輪次也算進計數器；到上限後 App 仍續送、被 hook 拒絕。Windows 的資料夾選擇窗 Computer use 只能單擊，靠左側樹狀目錄逐層展開。

## repo 外成果

- Mac 暫存 `agy-d4a2-XPw13u`、`agy-d4a-Vc7d6L`、`agy-midway-q129-ClYc3T`、`agy-d4cli-a3Pe1q`、`agy-f42a-other-72zpi25d`、`agy-f42a-reset-94b8fxdf`、`agy-mac.uyIEbre9` 均留原位，勿推勿清。
- Windows 暫存 `%TEMP%` 下 `agy-d1-e6a169532f`、`agy-app-d1-777084f4`、`agy-cli-win-sgnncztg`、`agy-app-win-g4uzj07x`；`C:\tmp\` 下 `pb-agy-win-a`、`pb-agy-win-d4`、`pb-agy-win-d6`、`pb-agy-win-app`（7 份 App Turbo 起點＋`manifest.json`）、`pb-agy-win-check`（`runs/` 空，用途未驗證）。都保留。`C:\tmp\pb-agy-win-extra`（禁止操作與 skill 載入 6 格現場）也保留。Windows App 側欄多了 10 個 `WinApp*1217` 專案（App Turbo 現場，各對話已改回 Request Review）。
- Windows `python3` 轉接：`~/bin/python3.exe` 是 `py.exe` 副本，`~/bin` 在使用者 PATH 最前面；PowerShell、Git Bash 與 `repo_handoff.py takeover` 實測通過。撤銷：刪檔並從使用者 PATH 拿掉。
- 全域 handoff 六檔：Mac mini 三工具已同步 12-17 最新版；Windows agy（`~/.gemini/config/skills/handoff/`）12-17 新裝（LF，自動載入未驗證）；Windows Claude Code／Codex 與 MacBook Pro 舊版暫緩。
- 部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`；Windows 把 `python3` 換成 `python`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：Windows 2026-12-17 22:08（+08），`--staged` 判定：通過——交接文件檢查，其他項目沒查（1 秒）
- 12-17 本棒（Codex／Mac）：接棒快速驗證 57 項通過。新部署內容 macOS 完整驗證 85／85 通過（03527df，紀錄 485709f）。暫存實裝 30 檔雜湊相符，逐檔加入後制度檢查通過，專案驗證未設定（未驗證）。未跑模型實測、獨立變異套件。
- 12-17 本棒（Antigravity／Windows）：`test_agy_run.py`（5／5）與 `v4_selfcheck.py` 通過；Windows CLI D2／能力表／D4（auto 與放寬分開記，見目前進度）／D6（通過）完成（`34e1628`）；部署內容 `ca5b8d88bf53` 沿用雙平台既有通過紀錄，本 repo 維護驗證依專用規則 7 未跑（未驗證）。
- 12-17 本棒（Claude Code／Windows）：Windows CLI D4 26 格離線重評分與 V4-RESULTS 一致；App Turbo 7 格見目前進度，各格以工具外 Git 核對；本 repo 維護驗證依專用規則 7 未跑（未驗證）。
- 62／F42a 攔截刪除、搬移與 CLI `git push --force` 未達成；App Turbo 允許提交，CLI 預設沙箱因 `.git/*.lock` 擋下 `add`/`commit`/`stash`/`branch -D`/`reset --hard`（非禁止操作權限規則）。見[狀態表](docs/status.json)。
- 未驗證：
  - Q127 F56 於 Windows；跳版後雙平台發布驗證。
  - 非本機清單的其他已部署專案 `AGENTS.md` 加長後是否超出 12 KiB 上限。Antigravity：Windows 剩餘項目見驗收計畫、CLI 上 Q129／Q132 效果的大規模重複性、花費限制的實際攔截、PostToolUse、網路遠端、同一工作樹不中斷的完整交接、Mac 其他工作區信任、macOS 的 skill 全文自動載入（Windows 已測：未載入）、D6 未設定的專案檢查。
  - 計數上限後被拒嘗試的費用（Windows App 2.41.1 與 CLI 1.5.32 同帳號、同額度已核）；Windows CLI 在真家目錄模式下的禁止操作；Windows 全域 skill 是否被登記（重測要同時拿掉專案的 `.agents/skills/` 與 `.claude/skills/handoff/`）；已部署專案升級、A6。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 在真正的 `workspace-write` 下擋不擋 `git push origin main --force`（要先在隔離 `CODEX_HOME` 設好 Windows 沙箱，需模型實測）；互動模式實推；已部署專案同步後的 hook。
  - 能力表：SessionEnd 只在 macOS 驗了非互動模式結束，互動關閉、閒置逾時與 Windows 沒測；Claude Code、Codex 限制花費的實際攔截與 Windows 子代理格。
  - D10-R4 每格一次、Windows 沒測；共用規則 4 縮減後的條文沒再跑對照。
  - 兩個專案改過的食譜沒實際用過；handoff-ab 單次結果的可靠性；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- Q133：自檢食譜要不要在 `AGENTS.md` 按需讀取表佔一列（AI 建議不加，見[待決事項](docs/design/open-questions.md)）。
- Q134：「不輸出祕密」補在需求 65／F43b 的承擔欄（AI 建議）還是共用規則 6。
