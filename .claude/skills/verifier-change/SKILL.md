---
name: verifier-change
description: 改本 repo 的驗證器、檢查模組或測試，或要在 Windows 上測東西時讀。涵蓋從 Mac 遠端派測試到 Windows、tools/verify_bootstrap.py、tools/verification/、tools/verify_mutants.py 與 verify_mutants.json（F29 停用證明）、src/project_bootstrap/ 的檢查模組與 mutants.json、src/kit/files/tools/check_system.py.tmpl、tests/ 與 *_repo.py、python -m project_bootstrap.mutants --only、PYTHONPATH=src、pyproject.toml 與 uv.lock、新增規則與理由連結。
---

# 改驗證器與測試

## 什麼時候用

改 `tools/verify_bootstrap.py`、`tools/verification/`、`src/project_bootstrap/` 的檢查、`check_system.py.tmpl` 或任何測試時。驗證入口與結束碼的規則在 [AGENTS.md](../../../AGENTS.md) 專用規則 7。[為什麼](../../../docs/rationale.md#rule-4)

## 步驟

1. 改了 `src/project_bootstrap/` 的檢查，同時更新 `mutants.json` 對應的變異組，並實跑 `cd src && python3 -X utf8 -m project_bootstrap.mutants --only tests.test_x`（給測試模組名）。
2. 改了被 `tools/verify_mutants.json` 指到的程式行，照實改那一筆的 `old`；新增檢查要補一筆（`step` 寫產生那一項的步驟函式，寫錯完整驗證會擋），或在 `PLAN` 那一筆寫 `proves`（步驟內自己停用重跑反例的項目名稱）。單筆用 `python3 -X utf8 tools/verify_mutants.py --only <項目名>` 實跑；全部約 1 分鐘；只在 macOS 跑（專用規則 7）。只有 Windows 跑得到的檢查，把判讀結果的部分拆成函式，在每個平台都跑的步驟裡餵改壞的輸出來證明（例：`step_codex_windows_judges`），不要留到 Windows 才證明。修改驗證器、檢查模組、`sync_project.py` 或 `check_system.py` 範本時跑受影響的單項。累積改動告一段落或發布跳版前，跑全套 `python3 -X utf8 tools/verify_mutants.py`。印 `baseline` 的那幾筆，是沒停用時單獨跑那一步就沒過，先修好再跑。
3. 新增守門要附負向測試。
4. 一批改動全部做完，才跑一輪完整測試、提交一次；中途最多跑受影響的那一支（2026-12-14 使用者決定：每次小改都全測太沒效率）。

[為什麼](../../../docs/rationale.md#dev-notes)

## 坑

### 測試的寫法

- 讀 `tools/` 或本 repo 真文件的測試不能放進 mutation 群組，所以拆成 `*_repo.py`。
- 從 repo 根目錄跑模組要 `PYTHONPATH=src`；測試裡用 `-c` 起、要 import 本套件的子程序，`cwd` 要給 `src`。
- `test_contradictions_repo`、`test_trail_repo` 讀本 repo 真文件。解析器按節名找節、不看節號（待決事項的 Q 標題、歷史紀錄的「決定紀錄」「放棄的路線」、需求表），改節名會讓它們讀不到東西，測試會失敗。測試不要寫死文件目前的內容（例如 `HANDOFF.md` 懸置事項是「無」）。
- Windows 上不要把空的 heredoc 餵給 `python -`，會卡成背景 REPL。
- 只用合成的暫存 fixture；原檔、票據、金鑰與合成 Git object 不進本 repo。

[為什麼](../../../docs/rationale.md#dev-notes)

### 檢查放在哪個模組

- 步驟函式照主題放在 `tools/verification/` 的模組，分工見[檢查與測試](../../../ARCHITECTURE.md#檢查與測試)。新增模組要加進入口檔的 `CHECK_MODULES`，否則 `PLAN` 找不到步驟。
- 這一次怎麼跑（`--quiet`、`--staged`、快速或完整）一律讀 `common.RUN` 的欄位，不要把值 `import` 出來存成自己的旗標；`results` 只能就地改，不能換成另一個清單。各模組拿到的是同一個物件，換掉它別的模組看不到。
- 模組之間只能往一個方向 import：`common` ← `hooks` ← `documents` ← `deployed`，其他模組也只從這幾個拿，避免互相 import。
- 搬動檢查或改排程後，用非 `--quiet` 的完整輸出跟改前逐行比對；被 `tools/verify_mutants.json` 指到的，連 `file` 一起改。

[為什麼](../../../docs/rationale.md#dev-notes)

### 並行的步驟

- `tools/verify_bootstrap.py` 的步驟照 `PLAN` 排程：骨架重生、填寫與 `check_system` 在主行程跑，其餘每一步在另一個行程用自己那份骨架與暫存資料夾跑，結果照 `PLAN` 的順序回放。要共用狀態的步驟（例如 `step_hook` 建的工作區）給同一個組名；讀 `results` 的步驟組名寫 `main`。新增步驟就在 `PLAN` 對的位置加一筆 `Step`（排程、分層、先後、停用證明都寫在這一筆），不要直接在 `_run_checks` 裡叫。改了排程用非 `--quiet` 的完整輸出跟改前逐行比對。同時跑的行程數預設核心數的一半（`VERIFY_JOBS` 可改），檢查步驟與測試套件共用這一個行程池：測試按 `run_tests.batches()` 分批，每批照舊開一個 `run_tests.py --units` 子程序（環境與 cwd 跟以前相同）；`SPLIT_MODULES` 只影響快慢，新增很慢的測試檔可以加進去。

[為什麼](../../../docs/rationale.md#dev-notes)

### 快速與完整兩層

- 新增步驟先判斷它查的是什麼：查本 repo 現況或範本文字、又便宜的，留在快速層；範本程式的情境模擬或要建臨時 repo 的，那一筆寫 `tier='full'`。只在完整層的步驟不能讀 `FULL_INPUT_EXEMPT` 列的文件，讀了就要拆出快速路徑（照 `step_handoff_refresh`、`step_repo_history_pairs` 用 `FULL` 判斷），或把那份文件從 `FULL_INPUT_EXEMPT`（`tools/verification/reads.py`）拿掉；讀了會被「完整層的輸入範圍」擋，但子行程（bash、git、另開的 python）讀的擋不到，要自己看。
- 新增讀本 repo 真文件的測試，加進 `tools/run_tests.py` 的 `QUICK_TESTS`；漏加的，完整驗證會判那個測試錯誤。
- 本機紀錄 `.git/verify-bootstrap-full.json`（最近 8 次通過的輸入與環境，切回驗過的分支不必重跑）、`.git/sync-published-cache.json` 壞了就刪。
- 變異測試（`verify_mutants.py`）用 `--step` 只跑那一步（兩層的都跑得到）。`--step` 沒有 FAIL 也判「未驗證」、不寫完整驗證的紀錄，不能拿來代替驗證。要確定某項在完整層跑過，自己加 `--full`。

[為什麼](../../../docs/rationale.md#rule-4)

### 部署驗證

- `--deployed` 只跑 `PLAN` 標 `deployed=True` 的步驟與 `run_tests.DEPLOYED_TESTS`，是 Windows 唯一跑的驗證。新增步驟或測試時判斷：驗的是部署出去的東西在這個平台實際執行的結果（hook、安裝更新、啟動器、檢查程式），就加進去；查文字、查本 repo 或檢查程式自己的反例，不加。
- 改了這一組，已有的 Windows 紀錄不會失效（只認部署內容的雜湊）；新加的步驟要 Windows 也驗過才算數時，在 Windows 跑 `python -X utf8 tools/deploy_records.py verify --force`。

[為什麼](../../../docs/rationale.md#rule-4)

### 在 Windows 上測

從 Mac 的 session 遠端派，不請使用者到 Windows 接棒（2027-01-02 使用者決定）。目標是 Mac 改、Windows 測、結果回到 Mac，沒過就在 Mac 修好再派，直到通過。

- **怎麼連**：Windows 的 Claude 桌面 App 開著 Remote Control 時，claude-code-remote 的 `list_environments` 會列出那台的 `project-bootstrap`（`kind` 是 `bridge`），用 `create_session` 指定它開 session；之後的測試用 `send_message` 派給同一個，不每次新開（光開場就讀約 12 萬 token）。不需要 SSH。
- **派工要寫明**：測哪個分支與 commit（先推上 origin）；在 `%TEMP%` 的新目錄 clone 來測，不碰原本的資料夾；不提交、不推送、不動「工作中」；能不能用模型額度；做完用訊息傳回判定原文與結束碼。「不要用額度」不要寫成「不要呼叫 codex」：部署驗證有一項用 `codex execpolicy` 在本機判讀規則，拿掉就不會通過。
- **部署驗證紀錄**：在那份 clone 跑 `python -X utf8 tools/deploy_records.py verify`，把 `docs/deploy-verified.json` 新增的那一筆原文傳回，在 Mac 照原文加入並提交。
- **仍要問使用者**：拿模型實測（專用規則 8）、改那台的系統設定。審核與信任（見 sync-projects）。在暫存目錄以外寫檔（例如更新全域 skill），那個 session 可能不認轉述的同意、要使用者在它裡面親自回覆：把連結給使用者，從 Mac 就能回，不必到 Windows；不換別的途徑代做。
- **連不上**（清單沒有、session 一直是 `PENDING`）：請使用者確認那台開機、沒睡眠、桌面 App 開著；不重複開 session，也不改成請使用者去接棒。結果沒回來前標「未驗證」。

[為什麼](../../../docs/rationale.md#rule-4)

### 本 repo 的文件檢查就是部署後的那一份

- 本 repo 的文件與交接快照檢查跑的是部署後 `check_system.py` 的同一份函式：改 `src/kit/files/tools/check_system.py.tmpl` 等於同時改本 repo 的檢查。讀 `AGENTS.md` 時共用段靠 `SharedBlanked`（`Path` 子類別）塗白，要 Python 3.12。
- 常態入口預算的數字只在範本說明第 2 節，改數字要連 `check_system.py.tmpl` 的常數一起改。

[為什麼](../../../docs/rationale.md#dev-notes)

### 依賴

- 加減依賴時 `pyproject.toml` 與 `uv.lock` 一起改（`uv lock`），新套件同時登記授權。要外部套件的三支測試用 `uv run --offline pytest` 跑。

[為什麼](../../../docs/rationale.md#dev-notes)

### 新增或改規則

- 約束文件只改文字時，commit 訊息寫「純文字校正」，以便「約束文件歷史配對」辨認。規範變更照 [AGENTS.md](../../../AGENTS.md) 共用規則 11。
- 規則還在改的期間，不逐次提議跑 handoff-ab，回報寫「handoff-ab 未重跑」；使用者說定案了再一次跑（2026-11-21 使用者決定：每批最多 24 次呼叫，改一次跑一次太浪費）。

- 每個 session 都要守的寫進 `AGENTS.md`（要使用者決定）；只有做某件事時才用得到的做法寫進對應的操作食譜（`.claude/skills/<名稱>/`）。兩邊的「為什麼」都連到 `docs/rationale.md` 的錨點。
- 理由改了就改寫理由檔那一節，舊理由記進 `docs/history.md`，寫明是理由檔哪個錨點。「為什麼」可以搬，不能刪；驗證器擋規則沒有理由連結、連結指不到段落、段落是空的，擋不到理由本身寫錯或過期。

[為什麼](../../../docs/rationale.md#rule-3)

## 做完怎麼確認

照 [kit-change](../kit-change/SKILL.md)「做完怎麼確認」跑驗證器；另外跑步驟 1、2 提到的變異測試，結果只寫「通過」（killed）、「未達成」或「未驗證」（沒跑）。[為什麼](../../../docs/rationale.md#rule-4)
