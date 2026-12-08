# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-08 17:46（+08）
- **交棒者**：Claude Code／Mac（操作食譜定案與維護手冊拆分、D16 殘留、本 repo 對齊部署結構）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`（本機與 origin 一致、沒有未提交的東西）
- **工作中**：Mac ／ Claude Code ／ ㊣　12.08.17｜待指派｜工作中｜交棒0次（2026-12-08 17:52 +08 開工）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，Python 3.15.2，有 `uv` 與 `.venv`（要外部套件的三支測試用 `uv run --offline pytest` 跑），12-08 用 Homebrew 裝了 Codex CLI 0.174.0（已登入）。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。另有一台 Windows 機器（使用者 12-08 說有，Mac 做完再用）。

## 目前進度

- 期 0、期 1 已退出；期 2「跨工具與跨平台」12-08 開工，進行中，先做 macOS（使用者決定），macOS 部分已做完。
- `tests/test_bootstrap_repo.py` 的開場（F4、F9a、F18a、F25）與 push 前（F10b）測試改成照部署出去的接線檔跑：Claude Code 讀 `.claude/settings.json`、Codex 讀 `.codex/hooks.json`，payload 照各工具欄位，另從子目錄跑；`..._codex` 兩項 macOS 通過，弄壞 Codex 接線時只有 Codex 那兩項失敗。
- Codex＋macOS 實推（使用者批准 2 次 session，F10b 這個決策累計 2／24）：v4 範本的沙箱，沒改 `HANDOFF.md` 被 PreToolUse hook 擋下、origin 沒動；同一起點多一個改 `HANDOFF.md` 的 commit 就放行。
- 能力表照使用者選定的格式改寫（I12）：`src/kit/capabilities.json` 兩欄是 Claude Code 與 Codex CLI，七項機制各分 macOS、Windows 兩列，每格只用三種判定、通過與未達成必附證據；拿掉 Antigravity 與 Codex 桌面 App。macOS 的讀 `AGENTS.md`、開場 hook、push 前 hook、專案層設定檔四項兩工具都是通過；Windows 全部未驗證。
- Codex 0.174.0 在專案被信任時才讀專案層 `.codex/config.toml`（只量了 `developer_instructions`，沙箱與核准鍵沒量）。
- 本 repo 的做法在 `.claude/skills/` 五份操作食譜（kit-change、sync-projects、verifier-change、version-archive、repo-handoff-snapshot），各有 `.agents/skills/` 指標；食譜的十欄規定在範本說明第 2 節「專案操作食譜」（Q66 已定）。`docs/maintenance.md` 已拆掉。
- AGENTS 寫作規範在範本說明第 2 節 `AGENTS.md` 小節。本 repo 對齊部署結構：README 照範本段落、協作方式手寫（例外 3）；`.gitignore`／`.gitattributes` 有範本產生區段的副本，驗證器「本 repo 的產生區段」核對；範本 `.gitignore` 不排除 `archive/`。`CHANGELOG.md` 只寫改了什麼，舊理由在歷史紀錄「整合時移出的內容」。
- `surfaces.py` 只比 Claude Code 與 Codex，Antigravity 轉接程式已拿掉；`check_system.py` 範本的兩個豁免路徑是空的。

## 未完成／下一步

1. 期 2 的 Windows 兩格（Claude Code＋Windows、Codex＋Windows），到 Windows 機器接棒做：跑 `tests/test_bootstrap_repo.py` 的四項 hook 測試（`run_wiring` 的 Windows 分支——Codex 走 `commandWindows` 經 PowerShell——還沒實跑過，可能要修）；兩個工具各在工具內實推一次（F10b 的怎麼驗，跑之前照專用規則 8 報批次請准）；結果寫進能力表 Windows 各格與路線圖 I5、I6。全部過了由使用者決定期 2 是否退出。
2. 期 3 在 macOS 先做（使用者 12-08 決定，見路線圖分期表的例外）：已做 F28 開場 hook、Claude Code 權限禁止清單、Codex 規則檔（Q68 (a)）、handoff-ab 改用 v4 欄位（D16 舊名清零）。還沒做：handoff-ab 照 v4 需求寫新情境與評分器（各關鍵檢查標需求 ID、F19 三種跡象的反例、執行器照 D15 逐批請准）；F42a 在工具內實際嘗試與 handoff-ab 實跑都要呼叫模型，照專用規則 8 先報批次請准。
3. 本 repo 跟部署結構還差的（`ARCHITECTURE.md`「共用結構」段）：`.codex/rules/handoff.rules`（範本 12-08 新增，本 repo 還沒裝）；skill、hook、文件檢查與 README 協作方式是「例外」，刻意不對齊。
4. 待使用者裁定（[待決事項](docs/design/open-questions.md)）：Q65 六份文件十欄（期 3 開跑前）、Q67 handoff skill 十欄。
5. 操作食譜的四項檢查 12-08 已做成 `check_system.py` 第 12 項。
6. 使用者 2026-11-21 排定「之後再辦」：handoff skill 七個範本裡混在現況中的搬遷經過；`src/kit/kit.md` 把現況與經過分開。沒要求就不動。

## 地雷與注意事項

- **約束文件的純文字校正，commit 訊息要寫「純文字校正」**，否則驗證器「約束文件歷史配對」判 FAIL；路線圖只比「分期與退出條件」、範本說明只比第 2 節。
- 改了被 `tools/verify_mutants.json` 指到的程式行，「F29 停用證明」會 FAIL，照實改那一筆的 `old`；新增檢查要補一筆或 `F29_IN_STEP`。單筆可用 `--only <項目名>` 實跑；全 75 筆 `--jobs 4` 約 20 分鐘，背景跑。
- 能力表：Windows 的格子改成通過或未達成時，證據要寫到「Windows」，`tests/test_capabilities_repo.py` 會查；官方文件說有不算證據。
- Codex 實測：`codex exec` 下 hook 失敗完全不吭聲，判斷看 origin 有沒有動；`--trust` 會把路徑永久寫進 `~/.codex/config.toml`，用完要刪；只看設定有沒有被讀時，用獨立的 `CODEX_HOME` 加 `codex debug prompt-input`，不呼叫模型、不動使用者設定。
- 部署後 `check_system.py` 的日期標頭只查 `DATED_DIRS`；第 11 項會把沒出現在 `ARCHITECTURE.md` 的 Markdown 報成孤兒。
- 驗證器從路線圖「各期進度」表判斷期 1、期 5 是否退出，從需求檔頭「> 版本：N。」讀版本；改這兩處時保留格式。常態入口預算的數字只在範本說明第 2 節，改數字要連 `check_system.py.tmpl` 的常數一起改。
- 改範本或 `installer.py`、`sync_project.py` 後跑 `python3 -X utf8 tools/build_kit.py` 重生 `bootstrap.py`，同一個 commit；`source:` 標記不手改。本 repo 的兩支 repo hook 與 `AGENTS.md` 共用制度是範本的逐字副本，改範本後重貼。
- 改了 skill 範本裡拆分前就有的句子，`tools/skill_split_baseline.json` 的 `rewritten` 要補一筆，用插入的方式改。新增產生的區段時，`owners.json` 要宣告 `regions`，`sync_project.py` 的 `REGIONS`／`HANDLED` 跟著動。
- 需求狀態表的判定一律未驗證或不適用。改 `registry`、`trail_sources`、`contradictions` 的邏輯後自己跑 `cd src && python3 -X utf8 -m project_bootstrap.mutants --only <測試模組>`。
- `docs/history.md` 只往後加；規範變動須有使用者裁定，與它同一個 commit。`main` 上的 `src/kit/` 在 v4 合進前不動。跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- 全域 handoff skill（`~/.claude/skills/handoff/`，2026-11-20.2，舊標記）比範本舊；本 repo 例外 2 讀它，但交棒快照的欄位以本檔與範本為準。要不要補裝由使用者決定。

## repo 外成果

- Mac 上用 Homebrew 裝了 Codex CLI 0.174.0（Homebrew 順手清了它自己的快取）。`~/.codex/config.toml` 實測時加過一段沙箱信任，已刪掉，跟實測前相同。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/verify_bootstrap.py`（提交前加 `--staged`）
- 2026-12-08 macOS（Mac）：驗證器 78 項全部通過（12-08 晚加「操作食譜格式」）、1 項提醒（全域 handoff skill 比範本舊；版本更替殘留 12-08 晚清零），exit 0，`--staged` 也是 0；`tools/run_tests.py` 157 個測試通過（含 12-08 晚加的兩項 F28）；`experiments/handoff-ab/selfcheck.py` 全部通過；`uv run --offline pytest` 三支外部套件測試 7 passed；`project_bootstrap.mutants --only tests.test_surfaces` 30 killed、`tests.test_trail_sources` 31 killed；`verify_mutants.py --only` 規則理由連結、已修正的主張沒復活、本 repo 交接狀態、部署後文件設定情境、本 repo 的產生區段各自 killed。
- 未驗證：`verify_mutants.py` 其餘各筆這幾棒沒重跑；`project_bootstrap.mutants` 其他組沒跑；Windows、Codex 互動模式、handoff-ab 與發布驗收都沒跑；沒對實際已部署的專案跑同步（範本 `.gitignore` 拿掉 `archive/` 對已部署專案的影響只照程式推論）。

## 懸置事項（AI 勿自行處理）

- 無。
