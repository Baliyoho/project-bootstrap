# ARCHITECTURE — 這個 repo 的結構

> 最後更新：2027-01-01
> 本檔回答「這個 repo 由什麼組成、東西放哪、要找什麼看哪份、哪一份是權威版」，照部署結構的五段排（[範本說明](src/kit/kit.md)第 2 節的 `ARCHITECTURE.md` 一小節）。規則在 [AGENTS.md](AGENTS.md)，做法在 `.claude/skills/` 的操作食譜（入口見下方「找什麼看哪份」），理由在[理由檔](docs/rationale.md)，這一棒的狀態在 [HANDOFF.md](HANDOFF.md)。結構怎麼變成這樣看 Git 歷史；2026-11-17 前的逐次紀錄封存在 `archive/docs/architect-log.md`（冷區，回溯先經使用者同意）。

## 找什麼看哪份

`AGENTS.md` 與 `HANDOFF.md` 每個 session 開工都讀；其他文件碰到那件事才讀。

| 想做的事或想知道的事 | 先讀 |
|---|---|
| 這個 repo 是什麼、怎麼跑、怎麼確認成果 | [README.md](README.md) |
| 碰到不確定的名詞 | [名詞表](docs/glossary.md) |
| 目標、需求、驗收或設計原則 | [目標](docs/design/goal.md)、[需求](docs/design/requirements.md)、[設計原則](docs/design/principles.md)；各份約束到哪見 `AGENTS.md` 專用規則 1 |
| 整理 repo 結構與文件的自檢報告（不查交接） | 目前無進行中的檢查；[2026-12-24 自檢報告](docs/check/checking-261224.md)已結案，還沒封存。使用者說「自檢」時照操作食譜 [self-check](.claude/skills/self-check/SKILL.md) 做，版面照範本 [report.tmpl](.claude/skills/self-check/report.tmpl)，新報告放 `docs/check/`，寫法見[文件指南](docs/doc-guide.md#專案文件)。已封存報告（2026-12-17、2026-12-18、2026-12-23）見[封存索引](archive/docs/README.md) |
| 待決事項 | [待決事項](docs/design/open-questions.md) |
| 新內容該寫進哪份、每份文件怎麼寫 | [文件指南](docs/doc-guide.md)：共用部分由範本說明第 2 節產生，本 repo 自己的 `docs/` 文件在「專案文件」 |
| 部署專案有哪些文件與機制、每份寫什麼怎麼寫 | [範本說明](src/kit/kit.md)第 2 節 |
| 某個需求 ID 做到哪 | [需求狀態表](docs/status.json) |
| 需求狀態表和變異清單有哪些欄位 | [狀態表格式](src/project_bootstrap/status.schema.json)、[檢查模組變異清單格式](src/project_bootstrap/mutants.schema.json) |
| 目前部署內容在哪些平台驗過 | [部署驗證紀錄](docs/deploy-verified.json)，用 [deploy_records.py](tools/deploy_records.py) 依部署內容雜湊核對 |
| 分期、各期做到哪、每個實作項目的狀態、長期未驗證的事 | [路線圖](docs/roadmap.md) |
| 每項需求靠什麼實作、暫緩項目 | [實施計畫](docs/design/implementation.md) |
| 什麼時候誰決定了什麼、v4 文件怎麼變成現在這樣、被取代的理由 | [歷史紀錄](docs/history.md)；熱歷史，碰到就讀，不用先問。v3 時期的決策書、計畫與兩份歷史已封存，見[封存索引](archive/docs/README.md) |
| 改範本或安裝程式、改 hook 訊息、重生 `bootstrap.py` | 操作食譜 [kit-change](.claude/skills/kit-change/SKILL.md) |
| 把範本同步到已部署的專案 | 操作食譜 [sync-projects](.claude/skills/sync-projects/SKILL.md) |
| 改驗證器、檢查模組或測試；新增規則 | 操作食譜 [verifier-change](.claude/skills/verifier-change/SKILL.md) |
| 換版、封存結案文件 | 操作食譜 [version-archive](.claude/skills/version-archive/SKILL.md) |
| 寫本 repo 的交接快照 | 操作食譜 [repo-handoff-snapshot](.claude/skills/repo-handoff-snapshot/SKILL.md) |
| 某條規則為什麼這樣 | [理由檔](docs/rationale.md)；v4 以前被取代的理由已封存（見[封存索引](archive/docs/README.md)） |
| 改本 repo 自己的檢查 | 程式在 `src/project_bootstrap/`、測試在 `tests/`，入口 `tools/run_tests.py`；範本的檢查在 `tools/verification/`，入口 `tools/verify_bootstrap.py` |
| 怎麼發布一版、各專案更新到哪 | [tools/release.py](tools/release.py) 的檔頭 |
| 每條規則有沒有反例與對照、本 repo 的替代保障夠不夠強 | [spec-rationale.md](docs/design/spec-rationale.md)「規則帳」「本 repo 的替代保障跟範本比」 |
| 範本每一版改了什麼 | [CHANGELOG.md](CHANGELOG.md) |
| 有哪些檔、副本在哪 | 本檔「專案本體」的檔案地圖與副本拓撲 |
| handoff-ab 情境對應哪條需求、狀態表何時能標通過 | [status-mapping.md](experiments/handoff-ab/status-mapping.md)；各格最近一次結果在 [cells.json](experiments/handoff-ab/cells.json) |
| 接棒、交棒效率的基準、複測與怎麼量 | [baseline.md](experiments/handoff-efficiency/baseline.md) |
| 新交接流程可不可靠、測了什麼、還沒測什麼 | [reliability.md](experiments/handoff-efficiency/reliability.md) |
| 本 repo 跟部署結構差在哪 | 本檔「共用結構」 |
| 回溯已封存的東西 | [封存索引](archive/docs/README.md)；**平常不讀，要回溯先經使用者同意** |

## 共用結構

部署專案的這一段由安裝與更新程式照範本產生；本 repo 不是部署出去的專案，所以這裡不放副本。共用結構的權威是[範本說明](src/kit/kit.md)第 2 節「檔案結構與文件規定」。本 repo 照它對齊的情形：

| 部署結構的路徑 | 本 repo |
|---|---|
| `AGENTS.md`、`CLAUDE.md`、`HANDOFF.md`、`README.md`、`ARCHITECTURE.md` | 有；`README.md` 照範本的段落排，「協作方式」手寫本 repo 版（例外 3） |
| `AGENTS.md`「按需讀取」的共用列 | 少了 `README.md`、`docs/roadmap.md`、`docs/history.md`、`docs/glossary.md`、`docs/doc-guide.md` 五列，改由本檔「找什麼看哪份」轉接：本 repo `AGENTS.md` 接近 12 KiB 上限，放不下（Q116 維持 Q101）。使用者 2026-12-17 決定記在這裡，不另立例外 |
| `CHANGELOG.md`（條件式：有對外發版） | 有，是範本的逐版紀錄 |
| `docs/rationale.md` | 有；「共用規則的理由」一段只指向範本那一份，不重抄 |
| `docs/history.md` | 有；「決定紀錄」底下另有「退役的約束與需求」「放棄的路線」「整合時移出的內容」三個子節 |
| `docs/decisions.md`（條件式：有符合收錄門檻的決策） | 沒有：本 repo 有效的決策都寫在約束文件與 `AGENTS.md`，各有自己的家 |
| `docs/glossary.md` | 有 |
| `docs/doc-guide.md` | 有；共用區段由 `tools/build_kit.py` 產生，跟部署出去的相同 |
| `docs/roadmap.md` | 有；上半「目標與分期」，下半「項目」是實施計畫的 I1–I14 |
| `.bootstrap/hooks/` 五支、`.claude/settings.json`、`.codex/hooks.json`、`.agents/hooks.json` | 接線有；hook 放在 `.claude/hooks/`，是本 repo 自己的 `repo-*.sh`（例外 1），`codex-hook.cmd` 也在那裡 |
| `.codex/rules/handoff.rules` | 有 |
| `.bootstrap/handoff.py`（交接程式） | 沒有；本 repo 用同源的 `tools/repo_handoff.py`，多了 Windows 限制、發布紀錄與約束文件清單（專用規則 7） |
| `.bootstrap/handoff_turn.py`（接棒與交棒 hook 的程式） | 沒有；本 repo 用同源的 `tools/handoff_turn.py`（例外 5） |
| `.bootstrap/handoff/` 與兩個指標 `.claude/skills/handoff/SKILL.md`、`.agents/skills/handoff/SKILL.md` | 沒有，讀全域副本（例外 2） |
| `.bootstrap/self-check/` 與兩個指標 | 沒有；`.claude/skills/self-check/` 是本 repo 專用的自檢食譜（多查 `docs/design/` 與暫存骨架），與部署版各自獨立 |
| `.claude/skills/<名稱>/`、`.agents/skills/<名稱>/`（條件式：專案操作食譜） | 有六份（見檔案地圖「操作食譜」），各有 `.agents/skills/` 的指標 |
| `tools/check_system.py`、`tools/verify_state.py` | 沒有，由 `tools/verify_bootstrap.py` 做（例外 2、專用規則 7） |
| `.bootstrap/answers.json`（條件式） | 不適用：本 repo 不是用安裝程式裝的 |
| `.gitignore`、`.gitattributes` | 有，區段來源見[副本拓撲](#副本拓撲) |
| CI（不在部署結構裡） | 沒有：驗證是一個指令，什麼時候跑照專用規則 7 |

## 專案本體

唯一的產出物是安裝程式 [bootstrap.py](bootstrap.py)：只用標準函式庫、內嵌所有範本的單一檔，新專案跑它就寫出整套制度。它由 [src/kit/](src/kit/kit.md) 生成，範本的說明與範本都在那裡。其餘每個檔案都是它的來源、說明、指標或測試；例外是 `HANDOFF.md`，它是範本 3.3 的實例，放本 repo 的交接快照與「工作中」標記。

### 檔案地圖

每一列只寫它是什麼；什麼時候改、怎麼改在 `.claude/skills/` 的操作食譜。

#### 產物與制度來源

| 路徑 | 是什麼 |
|---|---|
| [bootstrap.py](bootstrap.py) | **安裝程式**，唯一產出物：安裝時訪談並寫檔，`update` 依 `owners.json` 只換骨架的部分；內嵌全部範本與 `sync_project.py` 的合併函式，由 `tools/build_kit.py` 生成，不手改 |
| [src/kit/](src/kit/kit.md) | **制度的權威來源**：`kit.md` 是範本說明：第 1 節是訪談與安裝程式規格，第 2 節是共用協作文件結構（約束，見 `AGENTS.md` 專用規則 1），第 3 節是各範本；`files/<部署路徑>.tmpl` 是範本；`owners.json` 是每個範本的歸屬，`sync_project.py` 的檔案清單由它算出；`retired.json` 是搬走的共用檔舊位置與歷來發布版本的雜湊，升級時判斷舊檔改過沒有；`capabilities.json` 是能力矩陣，「跨工具與跨平台」兩張表由它生成 |
| [src/project_bootstrap/installer.py](src/project_bootstrap/installer.py) | 安裝程式的安裝與更新邏輯原始碼；測試直接 import 它 |
| [tools/build_kit.py](tools/build_kit.py) | 由 `src/kit/` 生成 `bootstrap.py`；`kit_text()` 在記憶體組出範本全文給驗證器與同步器；`--check` 只比對 |
| [tools/sync_project.py](tools/sync_project.py) | **範本的發佈工具**：把最新內容推到已部署的專案，保留專案自己的設定；`AGENTS.md` 只換共用制度標記之間。寫入前核對兩個平台的驗證紀錄；只改檔案，不 commit |
| [VERSION](VERSION) | 一行版本號，等於範本的版本行；各專案的開場 hook 抓它判斷自己落後沒有 |
| [CHANGELOG.md](CHANGELOG.md) | 範本的逐版變更與已部署專案要做什麼，新的在上面；理由在理由檔與歷史紀錄 |

#### 文件

| 路徑 | 是什麼 |
|---|---|
| [README.md](README.md) | 照範本的段落：為什麼做、快速開始、開發與驗證、協作方式（手寫，例外 3）、授權 |
| [AGENTS.md](AGENTS.md) | 開工時讀的共用制度、專用規則、例外與按需讀取索引 |
| [CLAUDE.md](CLAUDE.md) | Claude Code 用 `@AGENTS.md` import |
| [HANDOFF.md](HANDOFF.md) | **當下交接快照與跨機器工作標記**：範本 3.3 的實例，不是副本；≤80 行、覆寫不累積 |
| 本檔 | 結構 |
| [docs/roadmap.md](docs/roadmap.md) | **路線圖**：目標與分期、各期進度，以及實施計畫 I1–I14 的項目表；分期與退出條件是約束 |
| `.claude/skills/`：[kit-change](.claude/skills/kit-change/SKILL.md)、[sync-projects](.claude/skills/sync-projects/SKILL.md)、[verifier-change](.claude/skills/verifier-change/SKILL.md)、[version-archive](.claude/skills/version-archive/SKILL.md)、[repo-handoff-snapshot](.claude/skills/repo-handoff-snapshot/SKILL.md)、[self-check](.claude/skills/self-check/SKILL.md) | **操作食譜**：改範本與安裝程式、同步到已部署的專案、改驗證器與測試、換版與封存、寫本 repo 的交接快照、設計自檢；每份是非照做不可的步驟、坑與做完怎麼確認 |
| `.agents/skills/<名稱>/SKILL.md` | 給 Codex 與 Antigravity 的指標，指向上一列同名的食譜；description 跟權威版相同 |
| [docs/rationale.md](docs/rationale.md) | **理由檔**：AGENTS 與操作食譜每條規則的現行理由；被取代的理由記進 v4 歷史紀錄 |
| `docs/design/`：[goal.md](docs/design/goal.md)、[principles.md](docs/design/principles.md)、[requirements.md](docs/design/requirements.md)、[implementation.md](docs/design/implementation.md) | **設計文件**（v4 約束文件）：目標、設計原則、需求、實施計畫；現行版本寫在需求檔頭，資料夾與檔名不帶版本號 |
| `docs/design/`：[spec-rationale.md](docs/design/spec-rationale.md)、[open-questions.md](docs/design/open-questions.md) | 設計文件的理由與依據、待決事項；不是約束文件 |
| [docs/glossary.md](docs/glossary.md) | **名詞表**（v4 約束文件）：定義約束全套文件的用語；部署結構每個專案都有，所以不放 `docs/design/` |
| [docs/doc-guide.md](docs/doc-guide.md) | **文件指南**：新內容寫進哪份、每份怎麼寫；共用區段由程式產生（見[副本拓撲](#副本拓撲)），本 repo 自己的文件寫在「專案文件」 |
| [docs/history.md](docs/history.md) | 本 repo 的歷史紀錄；不是約束文件 |
| [docs/status.json](docs/status.json) | **需求狀態表**：逐 ID 的實作狀態與現行證據。`registry.validate`、`schema_check`、`tools/run_tests.py` 與 `test_registry_repo` 讀它 |
| [experiments/handoff-ab/](experiments/handoff-ab/README.md) | 完整版與極簡版骨架的對照實測，v3 的依據 E1；v4 期 3 的驗收情境與評分（`V4-SCENARIOS.md`）；Antigravity 兩平台驗收紀錄（`AGY-RESULTS.md`）；情境對應哪條需求在 `status-mapping.md`；`F50.md` 是 session 命名在互動 session 裡的驗證。原始紀錄沒進 Git |
| [experiments/handoff-efficiency/](experiments/handoff-efficiency/baseline.md) | 接棒、交棒的效率基準與複測、可靠性測試的設計與結果，量測程式 `measure_handoff.py` 和它的測試 |
| [LICENSE](LICENSE) | MIT |

#### 檢查與測試

| 路徑 | 是什麼 |
|---|---|
| [tools/verify_bootstrap.py](tools/verify_bootstrap.py) | **範本的測試**，也守本 repo 的文件與接線；分快速與完整兩層，另有 Windows 用的部署驗證 `--deployed`（專用規則 7）；每一項守什麼、失敗代表什麼列在它的檔頭；檔裡只有入口、`PLAN` 排程與兩層的判斷 |
| [tools/verification/](tools/verification/__init__.py) | **驗證器各項檢查的程式**：`common` 共用工具、`deployed` 重生骨架與部署後情境、`hooks` hook 與接線、`documents` 本 repo 的文件、`wording` 規則與 skill 的文字、`syncing` 同步工具、`development` 開發環境與產物、`reads` 完整驗證的輸入範圍 |
| [tools/verify_mutants.py](tools/verify_mutants.py)、`tools/verify_mutants.json` | **驗證器的停用證明**（F29）：清單每一筆停用驗證器的一項檢查，在 repo 複本上重跑產生那一項的步驟，那一項要變 FAIL；另行執行，驗證器只核對清單沒過期、步驟沒寫錯 |
| [tools/f46_parity.py](tools/f46_parity.py) | **F46 的比較**：同一組反例在本 repo 複本與新裝專案各跑一次，看兩邊擋不擋得下；改了驗證器或 `check_system.py` 範本才手動跑 |
| [tools/repo_handoff.py](tools/repo_handoff.py) | **本 repo 接棒、提交與交棒的機械步驟**：`takeover`、`commit`、`handoff` 三個子指令，各做什麼與在 Windows 的限制在它的檔頭；什麼時候用照 `AGENTS.md` 專用規則 7 |
| [tools/deploy_records.py](tools/deploy_records.py)、`docs/deploy-verified.json` | **部署內容的驗證紀錄**（F35）：在 macOS 跑完整驗證、在 Windows 跑部署驗證，結果連同 `bootstrap.py` 的雜湊寫進紀錄檔；打標籤、同步寫入與推上 `main` 前由它核對兩筆都通過 |
| [tools/release.py](tools/release.py)、`docs/releases.json` | **發布步驟與專案清單**：`verify`、`tag`、`projects` 三個子指令，各做什麼在它的檔頭；正式發布紀錄寫在 `docs/releases.json` |
| [tools/run_tests.py](tools/run_tests.py) | **測試入口**：核對需求狀態表與需求 v4 的 F ID，跑全套 unittest；驗證器每輪背景跑它 |
| [src/project_bootstrap/](src/project_bootstrap/__init__.py) | **本 repo 自己的檢查**：`mdlinks`、`trail`／`trail_sources`、`surfaces`、`resume`、`capabilities`、`contradictions`、`registry`／`schema_check` 與 `mutants.py`／`mutants.json`（變異測試） |
| [tests/](tests/test_layout.py) | 上面那些檢查的測試，加上開發骨架與驗證器自己的測試；讀本 repo 真文件的叫 `*_repo.py`，不放進變異組 |
| [pyproject.toml](pyproject.toml)、[uv.lock](uv.lock) | **開發骨架**：依賴、最低 Python 3.12、pytest 設定與每個套件的授權；不是可安裝的套件 |

#### 本 repo 自己的接線

| 路徑 | 是什麼 |
|---|---|
| `.claude/settings.json`、`.codex/hooks.json`、`.agents/hooks.json` | 本 repo 的 Claude Code、Codex 與 Antigravity 接線，來源關係見[副本拓撲](#副本拓撲) |
| `.claude/hooks/repo-git-check.sh` | 開場時取得 Git 狀態與占用資訊 |
| `.claude/hooks/repo-pre-push.sh` | 推送前核對交接狀態 |
| `.claude/hooks/repo-handoff-turn.sh` | 使用者說「接棒」「交棒」時由 hook 做掉不需要判斷的步驟，邏輯在 [tools/handoff_turn.py](tools/handoff_turn.py)；只接 Claude Code，不是範本副本（`AGENTS.md` 例外 5） |
| `.claude/hooks/repo-ag-wrap.sh` | Antigravity 事件與本 repo 兩支 `repo-*.sh` 的格式轉換（對應範本 3.27） |
| [`.claude/hooks/codex-hook.cmd`](.claude/hooks/codex-hook.cmd) | Codex 在 Windows 呼叫 Git Bash 的啟動器，對照[啟動器範本](src/kit/files/.bootstrap/hooks/codex-hook.cmd.tmpl) |
| `.codex/rules/handoff.rules` | Codex 的執行規則，信任本專案的 `.codex/` 後載入 |
| `.gitignore`、`.gitattributes` | 本機檔案排除與換行設定 |

#### 冷區

| 路徑 | 是什麼 |
|---|---|
| [archive/docs/](archive/docs/README.md) | **封存區**：v2 決策書的凍結原件，與結案或被取代的需求、計畫、查核文件；每份一行說明在它的 `README.md`。程式與測試不得引用。**AI 平常不讀，要回溯先經使用者同意** |
| [archive/v2-barrier/](archive/v2-barrier/README.md)、`archive/v2-channel/`、`archive/v2-prototypes/`、`archive/v2-experiments/` | 退休的 v2 程式、簽章發布通道、原型與實驗說明。不執行，程式與需求狀態表都不引用。**平常不讀，要回溯先經使用者同意** |

### 副本拓撲

同一份內容存在於多個地方的，只有下面這些。改權威的那一份，其餘照箭頭覆蓋；規則見 [AGENTS.md](AGENTS.md) 專用規則 4、5，動副本或接線的坑在操作食譜 kit-change。

```text
src/kit/owners.json 與受管範本
  └─→ tools/build_kit.py → tools/check_system.py.tmpl 內的共用內容摘要 → bootstrap.py

docs/glossary.md 標為 deploy 的共用名詞
  └─→ tools/build_kit.py → src/kit/files/docs/glossary.md.tmpl 的共用名詞段 → bootstrap.py

範本說明第 2 節與 docs/design/principles.md 的原則正文
  └─→ tools/build_kit.py ─→ src/kit/files/docs/doc-guide.md.tmpl 的共用文件規定 → bootstrap.py
                         ├─→ 本 repo docs/doc-guide.md 的共用文件規定  ← 同一支程式產生，不手貼
                         └─→ src/kit/files/ARCHITECTURE.md.tmpl 的共用結構段（只取第 2 節兩張表） → bootstrap.py

handoff skill 目錄（六個檔，同版本，整個目錄一起覆蓋）
  src/kit/files/.bootstrap/handoff/（權威，範本 3.8）
    ├─→ bootstrap.py（內嵌）
    └─→ 各專案 .bootstrap/handoff/
          ├─→ （選用）~/.claude/skills/handoff/   ← 模式 0 建制真正載入的地方；本 repo 沒有專案層 skill，也讀這份
          ├─→ （選用）~/.agents/skills/handoff/   ← Codex 與 Antigravity 共用；舊位置 ~/.codex/skills/、~/.gemini/config/skills/ 要移走
          └─→ .claude/skills/handoff/SKILL.md、.agents/skills/handoff/SKILL.md ← 只放指標，不複製內容；description 與權威版相同

AGENTS.md 共用制度（開始與結束標記之間）
  src/kit/files/AGENTS.md.tmpl（權威，範本 3.1）
    ├─→ 本 repo AGENTS.md          ← 手貼，驗證器逐字比對
    └─→ 各專案 AGENTS.md           ← sync_project.py 只換標記之間

兩支 hook .sh
  範本 3.10／3.11（權威）
    ├─→ 各專案 .bootstrap/hooks/*.sh  ← 只有這一份腳本，三份接線都指向它
    └─→ 本 repo repo-git-check.sh、repo-pre-push.sh  ← 手貼，驗證器逐位元組比對

Codex 的 Windows 啟動器
  範本 .bootstrap/hooks/codex-hook.cmd（權威）
    ├─→ 各專案 .bootstrap/hooks/codex-hook.cmd
    └─→ 本 repo .claude/hooks/codex-hook.cmd  ← 手貼，驗證器「Codex Windows 接線」逐位元組比對

skill 的指標檔（只放連結，description 與權威版相同）
  部署專案 .bootstrap/self-check/（權威在 src/kit/files/ 同名目錄） → .claude/skills/self-check/SKILL.md、.agents/skills/self-check/SKILL.md
  本 repo .claude/skills/<名稱>/SKILL.md（六份操作食譜，權威） → .agents/skills/<名稱>/SKILL.md  ← 驗證器「操作食譜格式」核對

Codex 規則檔
  範本 3.25（權威）
    ├─→ 各專案 .codex/rules/handoff.rules
    └─→ 本 repo .codex/rules/handoff.rules  ← 手貼，驗證器「本 repo Codex 規則檔」逐位元組比對

.gitignore、.gitattributes 的產生區段（開始與結束標記之間）
  src/kit/files/.gitignore.tmpl、.gitattributes.tmpl（權威，範本 3.12、3.13）
    ├─→ 各專案 .gitignore、.gitattributes   ← sync_project.py 只換標記之間
    └─→ 本 repo .gitignore、.gitattributes  ← 手貼，驗證器「本 repo 的產生區段」逐字比對

交接程式
  範本 3.31 .bootstrap/handoff.py（權威）
    ├─→ 各專案 .bootstrap/handoff.py
    └─→ 本 repo tools/repo_handoff.py  ← 不是副本：同一套步驟加本 repo 專屬的限制，兩邊改正常路徑時要一起看
  範本 3.32 .bootstrap/hooks/handoff-turn.sh、.bootstrap/handoff_turn.py（權威）
    ├─→ 各專案同名兩個檔
    └─→ 本 repo .claude/hooks/repo-handoff-turn.sh、tools/handoff_turn.py  ← 不是副本：同一套做法，兩邊要一起看

check_system.py
  範本 3.14（權威，「專案設定」區塊除外）
    └─→ 各專案 tools/check_system.py

Antigravity 接線
  範本 3.28 .agents/hooks.json → Git 單次別名啟動 Bash → 3.27 .bootstrap/hooks/ag-wrap.sh → 3.10／3.11 共用腳本
  本 repo .agents/hooks.json → Git 單次別名啟動 Bash → .claude/hooks/repo-ag-wrap.sh → repo-git-check.sh／repo-pre-push.sh

Claude Code 與 Codex 兩份 hook 接線（JSON）
  範本 3.9／3.17（權威，只管指向骨架腳本的那幾組；專案自己加的設定原樣保留）
    ├─→ 各專案 .claude/settings.json
    └─→ 各專案 .codex/hooks.json

其餘範本與同步器的合併函式
  src/kit/files/*.tmpl、tools/sync_project.py
    └─→ bootstrap.py               ← build_kit.py 生成，驗證器逐位元組比對

版本
  VERSION ＝ src/kit/kit.md 的「版本」行      ← 驗證器擋不一致
  src/kit/files 每個範本的 source: 標記等於 VERSION   ← build_kit.py 寫入，驗證器擋不一致
```

**本 repo 的三份接線不是副本**：路徑跟 3.9／3.17／3.28 同名，掛的卻是本 repo 自己的腳本，沒有同步義務。路徑同名的風險由 `sync_project.py` 拒絕本 repo 擋下。[為什麼](docs/rationale.md#copy-7)

**JSON 放不了 `source:` 標記**：三份接線在落後偵測裡看不見，靠 `sync_project.py` 的同步清單（`.claude/settings.json`、`.codex/hooks.json` 在 `WIRING`，`.agents/hooks.json` 在 `WHOLE`）與驗證器「同步清單涵蓋骨架」守。[為什麼](docs/rationale.md#copy-1)

## 資料流

- **範本到專案**：`src/kit/` 的範本與 `owners.json` →（`tools/build_kit.py`）→ `bootstrap.py` →（安裝或 `update`）→ 各部署專案；已部署專案另可由 `tools/sync_project.py` 推最新內容。
- **需求到判定**：[需求](docs/design/requirements.md)的 F ID → `docs/status.json`（需求狀態表）→ `registry`、`schema_check` 與 `tools/run_tests.py` 讀它核對；`tools/verify_bootstrap.py` 每輪背景跑測試入口。
- **交接**：開場 hook `repo-git-check.sh` fetch 後讀 origin 上 `HANDOFF.md` 的「工作中」；push 前 hook `repo-pre-push.sh` 讀同一行與這次推送的內容。Claude Code 上說「接棒」「交棒」時，`repo-handoff-turn.sh` 呼叫 `tools/handoff_turn.py`，再由 `tools/repo_handoff.py` 寫標記與推送。
- **實驗**：`experiments/handoff-ab/` 的程式把原始資料寫到 repo 外的暫存工作區（`HANDOFF_AB_ROOT`），整理後的結果寫回同目錄的 `.md`。

## 不在 Git 的東西

- `.venv/`：本機的開發環境，照 `pyproject.toml` 與 `uv.lock` 重建。
- `.claude/settings.local.json`：各機器自己的 Claude Code 設定。
- `.claude/.bootstrap-version`：開場 hook 的上游版本快取，hook 自己會重寫。
- 全域 handoff skill（`~/.claude/skills/handoff/`、`~/.agents/skills/handoff/`）：裝在各機器的使用者目錄，不在本 repo；版本可能比範本舊。
- 本機 `.git/` 裡的紀錄，只在那台機器、換機器不跟過去：`verify-bootstrap-full.json`（最近幾次通過的完整驗證，驗證器決定跑哪一層）、`sync-published-cache.json`（同步工具的漂移檢查快取）、`release-verified.json`（`release.py verify` 的受驗紀錄）。壞了怎麼處理在對應的操作食譜。
- 已部署專案清單：`sync_project.py --inventory` 與 `release.py projects` 讀的私人清單，含本機路徑所以不進公開 repo；放在哪台機器、哪個路徑寫在 `HANDOFF.md`「本機能力」或「repo 外成果」。
- handoff-ab 的受測工作區與登入設定：在各機器的系統暫存目錄，哪些要留著見 [handoff-ab 說明](experiments/handoff-ab/README.md)「repo 外的工作區」。
