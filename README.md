# project-bootstrap — AI 協作專案管理骨架

把「跨 session、跨模型、跨機器協作」需要的制度，打包成**一支安裝程式**：[bootstrap.py](bootstrap.py)。

> 最後更新：2026-12-24

## 為什麼做

同一個專案由不同的 AI session、模型與機器輪流做時，下一棒常常拿到過期的狀態、讀不懂上一棒留下什麼，或跟別人互相覆寫。這個骨架把防止這些事的制度寫成檔案，一次裝進專案。

以下是接手時常見的情況。各條規則的反例和對照證據見[規則帳](docs/design/spec-rationale.md#規則帳)。

| 失效模式 | 對策 |
|---|---|
| AI 對著過期的本機快照工作數小時，最後 commit 造成分岔 | SessionStart hook 自動 fetch，把落後、領先與「工作中」當事實放進 context |
| 文件說 A、實際是 B，AI 照文件做就炸 | 以實況為準＋`verify_state.py`＋`check_system.py` |
| 祕密／運行資料被推上 GitHub | 規則＋`.gitignore`＋提交前固定檢查 staged 清單 |

制度寫成文件，agent 不一定會照做，所以交接靠幾層把漏做的機會壓低（不是保證發生）：開場 hook 自動 fetch、只印事實；`AGENTS.md` 的共用制度寫必守條件；`.bootstrap/handoff/` 是按需讀取的程序參考；push 前 hook 在工具推送之前核對交接狀態，不合就提醒並阻擋（條件見[需求](docs/design/requirements.md) F10b）。另外附一個自檢 skill（`.bootstrap/self-check/`），使用者說「自檢」或「覆核」時才跑，找出結構與文件裡放錯、重複、過時或斷掉的地方，只報告不修。每一層做什麼、怎麼分工、限制在哪，見範本說明 [src/kit/kit.md](src/kit/kit.md) 的「交接自動化怎麼運作」；部署後的專案有哪些檔、各自回答什麼，見同一份的第 2 節。

給誰用：用 AI 工具做、而且不只一個 session 或一台機器在做的專案。制度從兩個實際運行的專案萃取：一個是表單資料庫＋NAS＋custom widget 的案件審核工作流，另一個是文本識別系統，兩個都是多模型、多機器（Windows↔macOS）協作。

刻意不做的：

- 不支援 IDE 版的 AI 工具。[支援範圍](docs/design/requirements.md#範圍)是 Claude Code、Codex CLI 與 Antigravity（CLI，以及桌面 App 的 Turbo 模式）；各工具在 macOS、Windows 上做到哪，見範本說明的「跨工具與跨平台」。
- 安裝程式只碰本機：不連網、不 commit、不推送、不建 GitHub repo。
- hook 只是讓人不必記得，不是制度成立的前提：Codex 要先信任專案、每個專案各審一次，條件不成立時整層靜默跳過；hook 需要 bash（Windows 用 Git for Windows 附的那支，不是 WSL）。「讀得到」也不等於「照做」。

## 快速開始

需要 Python 3.12 以上（`bootstrap.py` 只用標準函式庫，macOS 與 Windows）。

1. 取得 `bootstrap.py`（本 repo 根目錄的單一檔），在終端機跑：

```bash
python3 bootstrap.py --target <新專案資料夾>
```

2. 程式一次問完訪談（專案名、GitHub owner/repo、憑證檔、運行目錄、時區…），把骨架寫進資料夾、逐檔比對雜湊；不在 Git 工作樹裡時 `git init`。**已存在的同名檔一律不覆寫**，新內容寫到旁邊的 `<路徑>.bootstrap-new`。不能互動時用 `--answers <檔案.json>`、`--set KEY=VALUE` 與 `--non-interactive`。
3. 在那個資料夾開 Claude Code、Codex 或 Antigravity，照安裝程式印出的指令繼續首次建制。從模式 0 的 0-4 讀取 `HANDOFF.md`（同名衝突時讀 `HANDOFF.md.bootstrap-new`）：補寫需要理解專案的檔、合併 `.bootstrap-new`、回答留空的題目、先本機驗收再建 GitHub repo 首次推送、跑遠端與工具驗收。做法在 handoff skill 的 `mode-0.md`。

已部署的專案升級：

```bash
python3 bootstrap.py update --target <專案>
```

先預演，加 `--write` 才寫入；只換骨架擁有的部分，專案自己的內容不動；缺 `docs/doc-guide.md` 時會依範本補一份初稿。舊專案留著的交接協定 `handover-protocol.md` 跟 skill 衝突時，**核心優先序：SKILL.md**，升級時須人工遷移；使用者明確指示仍優先。

**讓空白資料夾一句話就能建制**：把 handoff skill 裝成全域的，之後跟 agent 說「幫我把交接機制建起來」，它會從 GitHub 讀取 [發布紀錄](docs/releases.json) 最後一筆，下載對應標籤的 `bootstrap.py`，核對版本和 SHA-256 後安裝，再做第一批工作。只有取得或核對失敗時才問路徑。其他常用說法見[協作方式](#協作方式)。首次安裝或更新全域副本可用以下指令。

```bash
# 從本 repo 根目錄執行
mkdir -p ~/.claude/skills/handoff
for file in src/kit/files/.bootstrap/handoff/*.md.tmpl; do
  cp "$file" ~/.claude/skills/handoff/"$(basename "$file" .tmpl)"
done
```

上面是 Claude Code 的位置。Codex 與 Antigravity 共用 `~/.agents/skills/handoff/`，同樣複製全部程序檔；以前裝在 `~/.codex/skills/handoff/` 或 `~/.gemini/config/skills/handoff/` 的，裝好新位置後移走，否則可能讀到舊版。少複製一個，入口就會指向不存在的檔。沒裝全域副本也可以：自己跑 `bootstrap.py`，再開 session 照安裝輸出繼續首次建制。

## 開發與驗證

`bootstrap.py` 是產物，由 [src/kit/](src/kit/kit.md) 的範本與 `src/project_bootstrap/installer.py` 生成，不手改。改了來源就重生，再跑驗證：

```bash
python3 -X utf8 tools/build_kit.py
python3 -X utf8 tools/verify_bootstrap.py
```

本 repo 只在 macOS 上修改；Windows 只驗部署出去的部分（`tools/verify_bootstrap.py --deployed`）。驗證器最後一行是判定，結束碼 0 才算通過；什麼時候要跑（接棒、交棒提交、改到約束文件的提交）見 `AGENTS.md` 專用規則 7，提交用 `tools/repo_handoff.py commit --claim "<開工標記裡的身分>"`，它照那條自動決定，origin 上的「工作中」不是這個身分就停。它會跑 `tools/run_tests.py` 的測試套件；另有三支要外部套件的測試用 `uv run --offline pytest tests/test_mdlinks.py tests/test_mdlinks_repo.py tests/test_schema_check.py` 跑。改範本、同步到已部署的專案、改驗證器等各件事的步驟與坑，在 `.claude/skills/` 的操作食譜。

## 協作方式

這個 repo 由 AI session 輪流做。開工時跟 AI 說「接棒」，收工時說「交棒」；要先讓舊 session 交棒，新 session 才讀得到最新狀態。這一段是手寫的本 repo 版，不是範本的產生區段（`AGENTS.md` 例外 3）。

常用的說法：

| 跟 AI 說 | 在哪說 | 它會做什麼 |
|---|---|---|
| 建制（或「幫我把交接機制建起來」） | 還沒裝制度的資料夾，要先裝好全域 handoff skill（見[快速開始](#快速開始)） | 跑 `bootstrap.py` 把骨架裝進去，再完成首次建制（模式 0） |
| 接棒 | 已裝制度的專案 | 同步 origin、把「工作中」改成自己、跑驗證，回報現況與下一步 |
| 交棒 | 同上 | 把成果推上 origin、改寫 `HANDOFF.md`、把「工作中」改回「無（已交棒）」 |
| 自檢 | 同上 | 檢查結構與文件，報告寫進 `docs/check/`，只報告不修 |
| 覆核 | 同上 | 由另一位 AI 覆核最新一份自檢報告，只填報告裡預留的位置 |

| 想知道什麼 | 看哪份 |
|---|---|
| 現在做到哪、下一步、這條分支有沒有人在做 | [HANDOFF.md](HANDOFF.md) |
| 在這裡工作要守的規矩 | [AGENTS.md](AGENTS.md)，每條的理由在[理由檔](docs/rationale.md) |
| 這個 repo 由什麼組成、東西放哪、哪一份是權威版 | [ARCHITECTURE.md](ARCHITECTURE.md) |
| 往哪走、每個項目做到哪 | [docs/roadmap.md](docs/roadmap.md) |
| 需求與其他約束文件 | [需求](docs/design/requirements.md)，各份的效力見 `AGENTS.md` 專用規則 1 |
| 範本每一版改了什麼 | [CHANGELOG.md](CHANGELOG.md) |

## 授權

[MIT](LICENSE)
