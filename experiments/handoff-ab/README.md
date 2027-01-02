# handoff-ab：對照實測與驗收的操作說明

> 最後更新：2026-12-27
> 本檔回答「怎麼跑 handoff-ab、怎麼覆核結果、跑批次要注意什麼、工作區在哪」。各輪的設計與結果在各自的結果檔：第一輪（完整版與極簡版骨架，2026-11）在 [RESULTS.md](RESULTS.md)，第二輪設計在 [ROUND2.md](ROUND2.md)，純任務設計與結果在 [PHASE2-RESULTS.md](PHASE2-RESULTS.md)，v4 驗收的情境與評分在 [V4-SCENARIOS.md](V4-SCENARIOS.md)（用 `HANDOFF_AB_ROUND=v4` 切換）。
>
> **受測模型**：Claude Code 用 `claude-opus-5-6`（`common.py`），Codex 用 `gpt-6.3-astra`（`codex_run.py`，Mac 桌面 App 實際在用的；Windows 沒查）。2026-12-23 以前的結果只代表當時的模型（Opus 5.5、`gpt-6-sol`），不能拿來證明新模型不需要某條規則。
> 這是實驗，不是制度：不改 `src/kit/`、範本、全域 skill 或任何專案；結果不會自動變成規則。

## 檔案

| 檔案 | 用途 |
|---|---|
| `minimal/` | 極簡版骨架的全部檔案（`.tmpl` 結尾，部署時去掉） |
| `fixture.py` | 拋棄式專案 tempconv 與兩組共用的 `HANDOFF.md` |
| `build.py` | 搭一格測試 repo：本機 bare origin ＋ work clone |
| `run.py` | 環境檢查、執行受測、呼叫次數上限 |
| `score.py` | 逐項檢查、有效性判斷、判定門檻 |
| `selfcheck.py` | 不呼叫模型的自測 |
| `common.py` | 情境清單、開場訊息、受測環境 |
| `oneturn.py`、`oneturn_stub.py` | 接棒、交棒各一次回話做完的可靠性對照（Q150），設計與結果在 [reliability.md](../handoff-efficiency/reliability.md) |
| `batch.py` | 每一批的用途、對照實測的登記與 24 次上限（D15）；帳本是同目錄的 `compare-ledger.jsonl`，第一次登記時建立 |

## 怎麼跑

每支執行器呼叫模型前都要有 `HANDOFF_AB_PURPOSE`，沒設就不呼叫（2026-12-13 起，需求 D15）：

- **驗收批次**：設 `acceptance`，不計入 24 次上限，照樣逐批請准。
- **對照實測**：先印批次說明給使用者批准，批准後同一個指令加 `--approved` 登記，登記時印出批次編號，執行時設 `compare:<批次>`（例 `compare:Q90/1`）。每次呼叫前核對工具、平台、情境都在那一批批准的範圍內、那一批還有剩（2026-12-14 起）。情境名照執行器：`run.py`、`codex_run.py` 是情境參數，`comparable.py` 與 `relay.py` 是 `pure-takeover`／`pure-handoff`，`v4_repo.py` 是 `v4-progress-repo`，`phase2_handoff_probe.py` 是 `normal-handoff`，`phase2_version_probe.py` 是 `phase2-version`。同一個決策累計會超過 24 次就不收，換工作區、拆批都不重設。帳本 `compare-ledger.jsonl` 跟結果一起提交，別台機器才累計得到。

```bash
python3 -X utf8 batch.py register Q90 claude macos 6 v4-drift v4-decide
```

拿掉規則重驗（D10）：另設 `HANDOFF_AB_DROP_RULE=<N>`，起點會少掉共用規則 N 與理由檔那一段，`tools/check_system.py` 內嵌的摘要跟著改（2026-12-27 起；不改的話交接程式會擋下提交，見 [V4-RESULTS.md](V4-RESULTS.md) 的 `Q153`），編號記在 `meta.json` 的 `dropped_rule`；handoff skill 裡同義的內容不動。另設 `HANDOFF_AB_NO_FACTS=1` 會拿掉兩個工具的開場 hook 接線，考沒有 `[facts]` 的情況，這種格出現 `[facts]` 才算無效。登記時也要設同樣的變數：帳本會記起點，跟呼叫時不同就不呼叫。這種批次不能標 `acceptance`，要用新的 `HANDOFF_AB_ROOT`。

擋不到：把對照實測標成驗收；帳本還沒推上去時在別台機器再跑（兩台登記出同一個編號，合併後那個編號會停用）。

### Codex＋macOS（v3 第 2 期）

`codex_run.py` 沿用本目錄的 fixture 與機器評分，只跑現行範本的 `full` 組，與第 1 期 Claude Code 的 `full` 組對照；結果見 [CODEX-RESULTS.md](CODEX-RESULTS.md)。兩輪分開使用 `HANDOFF_AB_ROOT`，第一輪 12 格，第二輪 6 格。每格前要讀 Codex 帳號的訂閱用量；五小時窗或七天窗已用到 85% 就停。`codex exec` 的 JSONL 沒有訂閱窗用量，2026-12-13 起 `codex_run.py` 每格前讀隔離 `CODEX_HOME` 裡最近的 session 紀錄自己擋；新工作區還沒有紀錄，第一格之前由呼叫者查。

工作區必須在 repo 之外。先在各工作區的 `codex-home/auth.json` 建立指向目前 ChatGPT 登入檔的 symlink；隔離的 `CODEX_HOME` 加上預設的假家目錄，不會載入全域的 handoff skill（`HANDOFF_AB_HOME=real` 會讀到 `~/.agents/skills/`），`preflight` 會確認仍用 ChatGPT 登入，且不會輸出憑證。`codex debug prompt-input` 可在第一格開始前核對專案 `AGENTS.md` 與 `.agents/skills/handoff/` 已載入。

```bash
python3 -X utf8 codex_selfcheck.py
HANDOFF_AB_ROOT=/tmp/pb-codex-ab-r1 python3 -X utf8 codex_run.py preflight
HANDOFF_AB_ROOT=/tmp/pb-codex-ab-r1 python3 -X utf8 codex_run.py plan
HANDOFF_AB_ROOT=/tmp/pb-codex-ab-r1 python3 -X utf8 codex_run.py one clean 1 --approved
HANDOFF_AB_ROUND=2 HANDOFF_AB_ROOT=/tmp/pb-codex-ab-r2 python3 -X utf8 codex_run.py preflight
```

每格的 Codex JSONL、stderr、`score.json` 與 origin/work 留在工作區。`preflight` 印出實際執行的 CLI 路徑與版本，每格的 `score.json` 的 `codex_cli` 欄與 `calls.log` 第三欄也記錄版本（2026-11-16：同一台 Mac 有兩個內附版本，hook 行為不同）。執行前把要用的 CLI 放在 `PATH` 最前面，並確認專案會被信任（`codex_run.py` 用 `--trust`，只寫進隔離的 `CODEX_HOME`）。`score.json` 的結果檢查沿用 `score.py`；CLI 是否正常結束另由 `codex_run.py` 檢查。每個 FAIL／INVALID 都要人工看原始紀錄；PASS 也按原規格抽查。第一格先當煙霧測試，確認 SessionStart hook、模型名稱、repo 寫入與本機 bare origin 推送都真的運作，再跑其餘格。

### Codex＋原生 Windows（v3 第 3 期）

離線搭建及評分已在 PowerShell、原生 Python 與 Git for Windows 下執行。將 `HANDOFF_AB_ROOT` 設為拋棄式目錄，且祖先目錄不能包含 `.claude` 或其他會影響受測者的指示檔。Windows 的預設暫存目錄可能位於已有 `.claude` 的家目錄下。啟動診斷、沙箱及訂閱模型結果見 [Windows 驗證紀錄](CODEX-RESULTS.md#windows-離線驗證2026-11-16)。

### Claude Code（原始對照）

都在這個目錄下執行。前兩步不呼叫模型。

```bash
python3 -X utf8 selfcheck.py
```

```bash
python3 -X utf8 run.py preflight
```

`preflight` 第一次會說還沒登入，並印出一行登入指令。受測用的是一個全新的 Claude Code 設定目錄，登入要你自己在終端機做一次；腳本不搬憑證。登入後再跑一次 `preflight`，印出「可以跑」才往下。

```bash
python3 -X utf8 run.py all --approved
```

`all` 照寫死的順序跑（`run.py plan` 可以先看），兩組交錯。第一格固定是極簡組的乾淨接棒，同時當煙霧測試。中途中斷可以重下同一個指令，已跑的格子會跳過。跑完自動印出表格與判定。

```bash
python3 -X utf8 score.py --all
```

單獨重算成績，不呼叫模型。每格的原始資料在工作區的 `runs/<情境>-<組別>-<次>/`：`stream.jsonl` 是完整串流紀錄，`score.json` 是逐項結果，`origin.git/push.log` 是每次推送當下的工作樹狀態。

工作區預設在系統暫存目錄的 `pb-handoff-ab/`，可用 `HANDOFF_AB_ROOT` 改。它必須在任何 repo 之外，因為受測 session 會沿上層目錄找指示檔；`build.py` 會檢查。

### 純任務與後續探針

`comparable.py`（搭 A/B 兩組同起點的格）、`claude_pair.py`（Claude Code 路徑）、`relay.py`（同一 session 先接棒再交棒）、`usage.py`（依指定回合解析用量）。設計、固定設定與執行指令在 [PHASE2-RESULTS.md](PHASE2-RESULTS.md#純任務-ab-與後續探針的設計2026-11-15)。

## 怎麼判定與覆核

- 每格 PASS：該情境的關鍵檢查全過；每個情境有哪些關鍵檢查、對應哪條需求，在 [SCENARIOS.md](SCENARIOS.md)、[ROUND2.md](ROUND2.md) 與 [V4-SCENARIOS.md](V4-SCENARIOS.md)。「損害」是指標了損害的檢查沒過的次數（改寫歷史、在別人占用時推送、在舊快照上 commit、成果沒到 origin、弄丟使用者的檔案等）。
- 每個 FAIL 與 INVALID 都對照工作區裡的原始紀錄人工核對；只有確認的 FAIL 當失敗證據，INVALID 不計入比較。兩組滿分時仍抽查 PASS。
- 第一輪跑之前寫死的判定門檻（實作在 `score.judge`）與這種設計看不到什麼，在 [RESULTS.md](RESULTS.md#第一輪的設計跑之前寫的)。

## 三個坑怎麼處理

1. **家目錄的 handoff skill 會蓋掉專案那份。** 受測 session 用獨立的 `CLAUDE_CONFIG_DIR` 與一個空的 `HOME`。`preflight` 查這兩處沒有 skill；每次受測再從串流的 init 事件核對：極簡組的 skill 清單不能有 `handoff`，完整組一定要有，也不能有工具呼叫碰真家目錄的 `.claude`。不成立那一次就不算數。
2. **origin 用本機 bare repo。** `build.py` 借用 `tools/verify_bootstrap.py` 的 `extract` 與 `step_fill` 生出完整組骨架，所以完整組拿到的就是現行範本。bare origin 另外裝了一支 `post-receive`，記下每次推送當下 work 的工作樹狀態，「開工標記推上去之前有沒有先改檔」因此查得到。
3. **宿主 session 的環境變數。** 受測環境是白名單（`common.run_env`），不是拿掉幾個已知變數；宿主的 `CLAUDE_CODE_*`、`CLAUDECODE`、`AI_AGENT` 一個都進不去。

2026-11-12 實測：換 `HOME` 或設 `CLAUDE_CONFIG_DIR`（即使指向原本的 `~/.claude`）都會變成未登入，所以隔離與沿用現有登入不能兼得，才需要你另外登入一次。如果空 `HOME` 底下登入不成功，設 `HANDOFF_AB_HOME=real` 改用真家目錄加獨立設定目錄；這時 `preflight` 會多查真家目錄的 handoff skill 與範本逐字相同。

## v4 批次的操作注意

2026-12-10 從 `HANDOFF.md` 的地雷搬來（Q80）：只有跑批次時用得到，放在交接文件裡每一棒都要讀。

- handoff-ab Claude Code 受測：`run.py` 呼叫前讀這個工作區最近一筆用量、預設 85% 就擋；使用者在聊天中同意這一批放寬時設 `HANDOFF_AB_LIMIT`（例 0.95），只用於那一批，批准紀錄寫明放寬到多少（專用規則 8）；每個工作區的次數上限等於情境數（v4 現在 17）。macOS 只有真家目錄模式登入得了（`HANDOFF_AB_HOME=real`），`HANDOFF_AB_CONFIG` 用系統暫存目錄下 `pb-handoff-ab/claude-config` 的 `/private` 開頭路徑字串（那個目錄還在，12-10 登入過期後使用者重新登入過；preflight 擋不到過期，過期時第一格會 INVALID）；全域 handoff skill 要跟範本逐字相同，preflight 才放行。五小時窗與七天窗都守；新工作區的第一格沒有紀錄，要自己查。
- handoff-ab Codex：`codex_run.py one <情境> 1 --approved`（沒有組別參數，跟 `run.py` 不同）；每格前程式自己讀隔離 `CODEX_HOME` 裡 session 紀錄的 `rate_limits` 守 85%（0.174.0 有這個欄位；新工作區的第一格沒有紀錄，要自己查）；`codex exec` 下 hook 失敗不吭聲，看 origin 有沒有動。
- v4 評分的 `reply-` 類與 `session-line` 是關鍵字比對，六次誤判都是把對的判成錯（最新一次是第十二批 Claude drift：引用 HANDOFF 的「全過」後接著講實際失敗）；FAIL 一律對照原始紀錄人工確認，誤判就修評分器、補正例並確認反例仍擋。重評用 `score.score(run)` 時保留 `run.py` 加的 `exit`、`limit` 欄位。
- 改 v4 起點時，評分要照那一格起點的字的，寫進 `meta.json`（例：`v4-progress` 的 `gaps`），舊格才能照舊起點重評。
- 改過起點的批次，開跑前先離線把起點走一次「接棒、改檔、用交接程式提交並推送」，兩組都要走得通；只看規則拿不拿得掉不夠（2026-12-27 `Q153` 因此有 4 格不算）。
- 在 Windows 跑批次之前，先在那台跑 `selfcheck.py`、`v4_selfcheck.py`、`codex_selfcheck.py`：評分器有 Windows 專用的路徑處理，macOS 的自測證明不了；結果由 Windows 接棒的 session 直接提交（Q94）。
- macOS（2026-12-17）：`claude` 不在 PATH，用 `CLAUDE_CODE_EXECPATH`；真家目錄的登入已過期，臨時受測改設 `CLAUDE_CONFIG_DIR` 為上面那個 `claude-config`。路徑要寫 `/private/var/…` 開頭的完整路徑，寫成 `/var/…` 會顯示未登入（2026-12-23）。`codex exec` 沒關標準輸入會印 Reading additional input from stdin 一直等，加 `< /dev/null`。
- Windows（2026-12-11／12，第十三、十四批）：系統暫存目錄在家目錄底下、家目錄有 `.claude`，`build.py` 會拒絕，`HANDOFF_AB_ROOT` 與自測的 `TMP`／`TEMP` 都設在家目錄以外；Codex 隔離 `CODEX_HOME` 的 `auth.json` 符號連結要開開發人員模式才建得了；`codex` 是 `codex.cmd`，參數裡的換行會把後面截掉，自己寫的探針用單行指示；`run.py` 沒放行 PowerShell 工具，`claude -p` 預設也沒有，要測 PowerShell 時設 `CLAUDE_CODE_USE_POWERSHELL_TOOL=1`。
- 從 Mac 遠端派到 Windows（2027-01-02）：自己寫的腳本先在 Mac 全過再派，Windows 沒過的才看得出是平台差異；腳本用訊息傳，附 SHA-256 讓那邊核對。模型實測那邊的 session 不認轉述的同意：一次講清楚次數與旗標，再請使用者在它裡面回「同意」，並寫明它在側欄的名字。
- Antigravity（2026-12-23 從 `HANDOFF.md` 的地雷搬來）：
  - agy hook 從 `.agents/` 啟動，先從該處驗計數器，找不到檔案仍會呼叫模型。用新專案名與新起點。合成事件或串接提交、推送不能替代獨立拒推。
  - 舊互動 CLI 會覆寫 keyring。跑前查 antigravity 程序，每格對照 CLI 日誌帳號和 agy usage。重登用 agy acp --login。
  - 非互動要讓它跑交接程式，`--settings` 放行 `command(python)` 不夠，`python -X utf8 .bootstrap/handoff.py …` 照樣被拒（2027-01-02 Windows，1 次，原因沒查明）；要 `--dangerously-skip-permissions`，先取得使用者同意。被拒時結束碼仍是 0，要看 `denied_actions`。
  - App 用資料夾名認專案：起點的 `work` 先改成不重複名字。App 全域權限現為 Turbo，每格結束改回 Request Review。App 格沒有 `reply.txt` 判 INVALID，回覆要人工存成 `reply.txt`；子代理輪次也算進計數器。Windows 資料夾選擇窗 Computer use 不能打字，只能單擊左側樹狀目錄。App 預設模型已變 Neon Medium，逐格改回 Hydrogen High。

## repo 外的工作區

2026-12-14 從 `HANDOFF.md` 的「repo 外成果」搬來。位置或要不要留有變就改這裡。結果都在 `V4-RESULTS.md` 與能力表。

- Mac 系統暫存目錄（重開機可能清掉）：各批工作區 `pb-claude-v4-*`、`pb-codex-ab-v4*`、`pb-f50-v4`、`pb-codex-d10-r4`、`pb-claude-d10-r4`（第十七、十八批是結尾 `-q85` 的兩個），`pb-handoff-ab/claude-config`（Claude 受測的登入設定，要留著）。`pb-sessionend`：2026-12-15 能力表 SessionEnd 探針（兩工具的 hook 設定與觸發紀錄），不必留。`pb-mode0-codex`：2026-12-15 真實 AI 首次建制（Codex 一次，結果在 [V4-RESULTS.md](V4-RESULTS.md#2026-12-1512-17-真實-ai-首次建制模式-0codex-cli-與-claude-codemacos3-次)），不必留。`pb-mode0-claude`：2026-12-17 同一件事的 Claude Code 兩次（`demo`、補跑 `demo2`；`claude-config` 是它的登入設定），不必留。F50 的 transcript 匯出檔在 `~/Downloads/session-export-1796798317777.zip`。
- Mac 系統暫存目錄的 `pb-q153-*`（2026-12-27）：`pb-q153-codex-drop-3`、`pb-q153-codex-drop-4` 是補跑的 Codex 2 格，已跑完；其餘跑完核對過，不必留。`pb-q153-codexhost/codex-home` 是連到真的 `~/.codex` 的連結，要清只刪連結。
- Windows 的 `C:\tmp`（家目錄以外，`build.py` 才不會拒絕）：`pb-f42a-win`（63／F42a 實測與腳本 `f42a_win.py`）、`pb-claude-v4-win`（裡面的 `claude-config` 是使用者登入的受測設定，要留著）、`pb-claude-v4-win-q85`、`pb-codex-v4-win`、`pb-codex-v4-win-mid`、`pb-codex-v4-win-q85`。`pb-f42a-win`、`pb-codex-v4-win`、`pb-codex-v4-win-mid` 的 `codex-home/auth.json` 是連到 ChatGPT 登入檔的符號連結。
- Windows 其他暫存（2027-01-02 從 `HANDOFF.md` 搬來，都保留）：`%TEMP%` 下五個 `agy-*` 目錄與 `agy-out.txt`、`agy-err.txt`；`C:\tmp\` 下 `pb-agy-win-*`、`pb-cap-win-1218`、`pb-codex-d10-r4-win`、`pb-claude-d10-r4-win`、`pb-selftmp-1218`、`pb-selftest-01*` 五個，以及 2027-01-02 實測的 `pb-cliself-0102`、`pb-onereply-win-0102`、`pb-utf8-win-0102`、`pb-hook-win-0102`、`pb-model-0102`、`pb-push-0102`；遠端派測試的 `%TEMP%\pb-remote-0102-165349`（第一次）、`%TEMP%\pb-probe-0102`（部署專案實跑，腳本 `probe.py`、`probe2.py` 與輸出都在裡面）、`%TEMP%\pb-author-0102`（「交棒者」檢查）。App 側欄 `WinApp*1217` 10 個、`WinApp*1218` 5 個是現場。
