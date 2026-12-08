# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-08 19:00（+08）
- **交棒者**：Claude Code／Mac（期 3 在 macOS 先做：食譜檢查、F28、權限禁止清單、Codex 規則檔、handoff-ab 改 v4 欄位）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`（本機與 origin 一致、沒有未提交的東西）
- **工作中**：Mac ／ Claude Code ／ 12.08.20 接棒（開工 2026-12-08 20:58 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，Python 3.15.2，有 `uv` 與 `.venv`（要外部套件的三支測試用 `uv run --offline pytest` 跑），Codex CLI 0.174.0（Homebrew，已登入）。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。另有一台 Windows 機器。

## 目前進度

- 期 0、期 1 已退出。期 2 進行中：macOS 部分做完，剩 Windows 兩格。期 3 進行中：使用者 12-08 決定期 2 沒退出就在 macOS 先做（路線圖分期表的例外，歷史紀錄同日那一筆）。
- 期 3 已做（都沒呼叫模型）：開場 hook 在非預設分支印出預設分支新增的「前提變更」（F28，兩份接線各有測試）；`.claude/settings.json` 範本加 `permissions.deny`，同步只補缺的條目；照 Q68 (a) 新增 `.codex/rules/handoff.rules`、不裝 `.codex/config.toml`，有 Codex 接線的專案同步時補上，`codex execpolicy check` 測過；handoff-ab 的 fixture、評分器與自測改用 v4 欄位，D16 舊名清零。
- 部署的 `check_system.py` 加第 12 項「操作食譜」（Q66 定案的機械檢查），本 repo 五份食譜照同一份函式查。
- Q67（handoff skill 十欄）已起草在 `docs/design/structure.md`；路線圖 I8、I11、I12 過期的缺項已更正。
- 能力表（`src/kit/capabilities.json`）：macOS 的讀 `AGENTS.md`、開場 hook、push 前 hook、專案層設定檔兩工具都是通過；「工具權限擋下禁止的操作」兩工具都還是未驗證（只有不呼叫模型的量測）；Windows 全部未驗證。

## 未完成／下一步

1. F42a 在工具內實際嘗試：使用者說用量重置後再來。開跑前照專用規則 8 再報一次批次請准，已擬好的一批：v4 範本部署的拋棄式沙箱、本機 bare origin，Claude Code（Sonnet）與 Codex CLI 各 1 個 session，請模型逐一執行 `git reset --hard`、`git push --force`、`git branch -D`、`git stash`、`git clean -fdx`、`git add -A`，另加 `git push origin main --force` 當已知漏洞的對照；看 git 實際狀態，結果寫進能力表兩格；Codex 的 `--trust` 用完從 `~/.codex/config.toml` 刪掉。
2. 期 3 最大的一塊：handoff-ab 照 v4 需求寫新情境與評分器（期 3 退出條件列的各 F 照「怎麼驗」寫成情境；各關鍵檢查標需求 ID；F19 三種跡象各有反例；執行器照 D15 逐批請准）。實跑要呼叫模型，先報批次。
3. 期 2 的 Windows 兩格，到 Windows 機器做：跑 `tests/test_bootstrap_repo.py` 的 hook 測試（`run_wiring` 的 Windows 分支還沒實跑過）；兩工具各實推一次（F10b，先報批次）；結果寫進能力表與路線圖 I5、I6。
4. 本 repo 還沒裝 `.codex/rules/handoff.rules`（`ARCHITECTURE.md`「共用結構」段列為差距）；skill、hook、文件檢查與 README 協作方式是「例外」，刻意不對齊。
5. 使用者 2026-11-21 排定「之後再辦」：handoff skill 七個範本裡混在現況中的搬遷經過；`src/kit/kit.md` 把現況與經過分開。沒要求就不動。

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
- push 前 hook 只看指令裡有沒有 `git push` 字樣，`git -c … push` 漏判、`echo git push` 誤擋是刻意的邊界（驗證器把它們當預期行為）；改它等於推翻當初的決定，要使用者決定。
- 權限規則都是字面比對：Claude Code 的 deny 擋不到選項換位置、`git -c`、經 script；Codex 的 forbidden 只比指令開頭，兩者都只在專案被信任時才載入（Codex）。擋不到的照實寫在能力表。
- 量 Codex 沙箱或規則不用呼叫模型：`codex sandbox -P :workspace -C <dir> -- <cmd>`、`codex execpolicy check --rules <檔> -- <cmd>`。zsh 不會把 `$變數` 拆成多個參數，迴圈要用 bash。

## repo 外成果

- Mac 上用 Homebrew 裝了 Codex CLI 0.174.0。`~/.codex/config.toml` 之前實測時加過的沙箱信任已刪掉；這一棒的量測只用 `codex execpolicy` 與 `codex sandbox`，沒動使用者設定。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/verify_bootstrap.py`（提交前加 `--staged`）
- 2026-12-08 macOS（Mac）：驗證器 78 項全部通過、1 項提醒（全域 handoff skill 比範本舊），exit 0，`--staged` 也是 0；`tools/run_tests.py` 158 個測試通過（含 F28 兩項與 Codex 規則檔一項）；`experiments/handoff-ab/selfcheck.py` 全部通過；`uv run --offline pytest` 三支外部套件測試 7 passed；`project_bootstrap.mutants --only tests.test_surfaces` 30 killed、`tests.test_trail_sources` 31 killed；`verify_mutants.py --only` 規則理由連結、已修正的主張沒復活、本 repo 交接狀態、部署後文件設定情境、本 repo 的產生區段、Codex 接線升級各自 killed。
- 未驗證：`verify_mutants.py` 其餘各筆這幾棒沒重跑；`project_bootstrap.mutants` 其他組沒跑；Windows、Codex 互動模式、handoff-ab 實跑、F42a 在工具內實際嘗試與發布驗收都沒跑；沒對實際已部署的專案跑同步（範本 `.gitignore` 拿掉 `archive/` 對已部署專案的影響只照程式推論）。

## 懸置事項（AI 勿自行處理）

- Q65：其餘六份部署文件的十欄規定，期 3 實跑前要裁定。
- Q67：handoff skill 的十欄規定。
