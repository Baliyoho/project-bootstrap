# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-08 12:10（+08）
- **交棒者**：Claude Code／Mac（v4 期 1 收尾：C-6 常態入口預算、D 段測試、F17／F18b／F36 測試、期 1 標成已退出）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`（本機與 origin 一致、沒有未提交的東西）
- **工作中**：Mac ／ Claude Code ／ 12.08.11 接棒 session（開工 2026-12-08 11:31 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，Python 3.15.2，有 `uv` 與 `.venv`（要外部套件的三支測試可用 `uv run --offline pytest` 跑）。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。

## 目前進度

- 期 0 已退出（2026-12-06）；期 1 已退出（2026-12-08，使用者決定），依據見[路線圖](docs/roadmap.md)「各期進度」期 1 那列；期 2 還沒開工。
- 期 1 退出條件在 Claude Code＋macOS 照各需求的「怎麼驗」查過：F4、F9a、F18a、F25、F10b、F17、F18b、F36 由 `tests/test_bootstrap_repo.py` 用 v4 範本部署後實跑（F10b 另在沙箱 session 裡實推一次：沒改 `HANDOFF.md` 被擋、改了放行）；F22 由驗證器「常態入口預算」；F32 要模型接棒報版本，照分期表在期 3 與 handoff-ab 一起驗。
- 12-08 這一棒：C-6 讓預算數字從範本說明讀、量行數與位元組，部署的 `check_system.py` 加第 8 項「常態入口」（`AGENTS.md` 全檔與共用制度、`CLAUDE.md`、金鑰樣式字串）並在第 7 項加量 `HANDOFF.md` 位元組；`installer.install` 寫不進去時改成 exit 2 並說明（原本丟 traceback）；路線圖 I4、I5、I6、I7、I8 與 `docs/status.json` 的證據跟著更新；刪掉路線圖第 1、16 行誤植的字元。
- 期 1 C-5 以前的成果（設計文件、範本、產生的區段、搬檔改名、共用規則的理由）見路線圖項目表。

## 未完成／下一步

1. 期 2「跨工具與跨平台」：兩支 hook 與測試搬到 Codex 與 Windows，補能力表；退出條件見路線圖「分期與退出條件」。
2. I8 其餘：三種判定與 0、2、1 的結束碼、F53 結構核對、F6 理由連結、F51 歷史配對、D16 殘留掃描、需求狀態表、F29「停用檢查後報告消失」（多數排期 4）。
3. 通則 2 只做了文件：兩支 hook 與 `tools/check_system.py`、`tools/verify_state.py` 的註解還留著需求 ID 與查核報告編號；各檔 `source:` 標記仍叫 `PROJECT-BOOTSTRAP.md`。要不要改由使用者決定。
4. 本 repo 跟部署結構還差的（`ARCHITECTURE.md`「共用結構」段）：README 段落、`CHANGELOG.md` 只寫改了什麼、`.gitignore`／`.gitattributes` 的產生區段、`.codex/config.toml`；skill、hook、文件檢查是「例外」，刻意不對齊。
5. Q65 的六份文件十欄提案須在期 3 開跑前由使用者裁定（[待決事項](docs/design/open-questions.md)）。
6. handoff skill（七檔與 Codex 指標）及專案操作食譜 skill 的十欄提案尚待起草。食譜寫法定了才把 `docs/maintenance.md` 拆成食譜 skill 並退役（使用者 12-07 決定、12-08 重申）；拆之前先問「AGENTS 寫作規範」改放哪裡（實施計畫的約束，改要記歷史），連帶改 `AGENTS.md`／`ARCHITECTURE.md`／`README.md` 的連結、驗證器的理由連結檢查與 `tests/test_trail_repo.py`。
7. 使用者 2026-11-21 排定「之後再辦」的兩項整理：handoff skill 七個範本裡混在現況中的搬遷經過；`src/kit/kit.md` 照設計原則把現況與經過分開。沒要求就不動。

## 地雷與注意事項

- 驗證器從 `AGENTS.md` 連到的路線圖「各期進度」表以「1」開頭的那列判斷期 1 是否退出（12-08 起是「已退出」，v3 舊名稱一律當殘留擋），從需求檔頭「> 版本：N。」讀現行版本；改這兩處時保留格式。
- 常態入口預算的數字只在範本說明第 2 節「常態入口預算」，驗證器照句型讀（「共用制度最多 N 行，專案的 `AGENTS.md` 全檔最多 N 行…」三句），句子改寫就 FAIL；改數字要連 `check_system.py.tmpl` 開頭的常數一起改，驗證器核對兩邊相同。
- `CLAUDE.md` 範本與本 repo 的都只剩一行 `@AGENTS.md`（使用者 12-08 決定，照預算「1 行」）。已部署專案的舊 7 行版，期 5 更新後會被 `check_system.py` 第 8 項報出，發布說明要寫怎麼改。
- push 前 hook 照 session 所在的資料夾判斷 repo，不看指令裡 `cd` 到哪；要在別的 repo 實測，得在那個資料夾另開 session。`tests/test_bootstrap_repo.py` 的 F18b 測試拿 v3 最後一版 `d7303e5` 的 `bootstrap.py` 當舊版，淺層 clone 會 skip。
- 範本的 `AGENTS.md` 還叫「碰到才讀」、還沒有「例外」；驗證器兩個名字都認。本 repo 引用例外寫「例外 N」。
- 改範本後跑 `python3 -X utf8 tools/build_kit.py` 重生 `bootstrap.py`，來源與產物同一個 commit；`source:` 標記不手改。
- 改了 skill 範本裡拆分前就有的句子，`tools/skill_split_baseline.json` 的 `rewritten` 要補一筆（寫日期與去處），否則「skill 拆分」FAIL。要知道是哪幾行：用 `verify_bootstrap.line_key` 對 `git show HEAD:<檔>` 的每一行算，跟 `lines` 比。
- 新增產生的區段時，`owners.json` 要宣告 `regions`，`sync_project.py` 的 `REGIONS`／`HANDLED` 跟著動；只宣告不接線的話更新程式會安靜地不換那一段（12-08 `AGENTS.md` 第二個區段就這樣漏過，用暫存資料夾裝一份再 `update --write` 才看出來）。
- 需求狀態表的判定一律未驗證或不適用：v3 判定不沿用，證據保留為重跑入口，照 D2 另判；`registry` 不接受「通過」。
- 突變檢查（`cd src && python3 -X utf8 -m project_bootstrap.mutants --only <測試模組>`）不在驗證器裡；改 `registry`、`trail_sources`、`contradictions` 後要自己跑，`mutants.json` 的 old 片段要在原檔恰好出現一次。
- v4 文件只互相引用；實施計畫只能連到目標、設計原則、需求三份（提到路線圖只寫純文字路徑），改完用程式核對對照表與細表雙向一致、項次連續。repo 裡的程式、實驗與紀錄只寫純文字路徑、不當依據。
- `docs/history.md` 只往後加，舊筆只能補狀態標記；較早各筆的檔名是當時的寫法，只改連結目標、不改文字。規範變動須有使用者裁定，與 `docs/history.md` 同一個 commit。
- 封存區 `target-shape.md` 的「共用協作文件（F53）」「完整結構表（草稿，待裁定）」「部署文件裡的共用內容」三個標題是 `docs/history.md` 的連結錨點，不改名、不刪。封存區平常不讀；搬進去的檔只改連結、不改內文。
- `main` 上的 `src/kit/` 在 v4 合進前不動、不發布；v4 範本在 `v4_draft` 分支上做。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- 範本說明 `src/kit/kit.md` 第 2 節是約束（專用規則 1），改它要使用者決定並記 `docs/history.md`；`docs/design/structure.md` 只剩待 Q65 的提案，裁定一節就搬一節進第 2 節。
- 全域 handoff skill（`~/.claude/skills/handoff/`，2026-11-20.2）比範本舊，B6 模板還用「待續分支」「服務查證與期望快照」；本 repo 例外 2 讀它，但交棒快照的欄位以本檔現在的格式與範本為準，驗證器會擋舊欄位。要不要補裝由使用者決定。

## repo 外成果

- 無。（12-08 的 F10b 沙箱在暫存資料夾，已用完，不必保留。）

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/verify_bootstrap.py`（提交前加 `--staged`）
- 2026-12-08 macOS（Mac）：驗證器 69 項（68 通過、1 提醒：全域 handoff skill 是 2026-11-20.2，比範本舊），exit 0；每個 commit 前 `--staged` 也 exit 0。`tools/run_tests.py` 163 個測試通過。
- 未驗證：`uv run --offline pytest` 的三支外部套件測試這輪沒跑；突變檢查沒跑（這輪 `src/project_bootstrap/` 只改了 `installer.py`）；handoff-ab、Codex、Windows 與發布驗收都沒跑；沒對實際已部署的專案跑同步。

## 懸置事項（AI 勿自行處理）

- 無。
