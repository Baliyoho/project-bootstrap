---
name: kit-change
description: 改本 repo 的範本或安裝程式時讀。涵蓋 src/kit/（kit.md、files/*.tmpl、owners.json、capabilities.json）、src/project_bootstrap/installer.py、tools/sync_project.py 的合併函式、handoff skill 範本、兩支 hook 的訊息；跑 tools/build_kit.py 重生 bootstrap.py、新增一份範本、跳 VERSION、重貼 AGENTS.md 共用制度或 repo hook 副本、副本與接線的坑、CLAUDE.md 指標檔、行末。
---

# 改範本與安裝程式

## 什麼時候用

改 `src/kit/` 的任何東西、`src/project_bootstrap/installer.py`、`tools/sync_project.py` 的合併函式，或本 repo 那幾份範本的逐字副本時。規則在 [AGENTS.md](../../../AGENTS.md) 專用規則 4、5、7，這裡只寫做法；把改好的範本送到已部署的專案看 [sync-projects](../sync-projects/SKILL.md)。[為什麼](../../../docs/rationale.md#rule-1)

## 步驟

1. 改來源：範本在 `src/kit/files/<部署路徑>.tmpl`，安裝與更新邏輯在 `installer.py`，`update` 用的合併函式是 `sync_project.py` 裡 `build_kit.SHARED` 列的那些。`bootstrap.py` 是產物，不手改。
2. 跑 `python3 -X utf8 tools/build_kit.py`：重生 `bootstrap.py`、照 `VERSION` 改寫每個範本的 `source:` 標記、重生 ARCHITECTURE 範本的共用結構段、從 `docs/glossary.md` 標有 `<!-- deploy -->` 的條目重生部署共用名詞。來源與產物同一個 commit。
3. 依[副本拓撲](../../../ARCHITECTURE.md#副本拓撲)重貼標為「手貼」的區段或檔案。改了 handoff skill 範本也要覆蓋本機的全域副本。
4. 動到結構（根目錄增刪檔案、增刪一份範本、驗證項增減、副本拓撲改變）就更新 [ARCHITECTURE.md](../../../ARCHITECTURE.md) 和它檔頭的「最後更新」，同一個 commit；增刪範本時同步下方「新增一份範本」列的 `EXPECTED`。
5. 在 [CHANGELOG.md](../../../CHANGELOG.md) 最上面記一條。只改文字的先累積在「未發布」，跟下一次動到程式或接線的改動一起發布，不單獨跳版；文字錯到會讓人做錯事時才單獨發。要跳版時 `VERSION` 跟 `kit.md` 開頭的「版本」行一起改，舊的那一行改寫成「前一版」移到 CHANGELOG 最上面。跳版是為了發出去，提交後接著跑 `python3 -X utf8 tools/deploy_records.py verify`，再照 [sync-projects](../sync-projects/SKILL.md) 第 1 步請 Windows 驗。

[為什麼](../../../docs/rationale.md#rule-2)

## 坑

### 新增一份範本

- `tools/verification/deployed.py` 的 `extract()` 與 `build_kit.py` 用同一套讀法：`### 3.x` 標題行裡的反引號路徑就是產出的檔名；一節裡的 fence 依序對應標題上的檔名，fence 比檔名少就全部沿用第一個；fence 前的散文不進檔案；標題行沒有路徑就不產檔。不要在腳本裡合成範本內容，範本才是權威版。
- 新增一份範本＝在 `kit.md` 新增一節（區塊裡放 `<!-- kit-file: 路徑 -->`）＋新增 `src/kit/files/<路徑>.tmpl`＋把檔名加進 `tools/verification/common.py` 的 `EXPECTED`，再重生。只做前者驗證報「多出」，只做後者報「缺少」。
- 在 `src/kit/owners.json` 登記歸屬；歸 `region`／`key`／`lines`／`wiring` 四種的，先在 `sync_project.py` 寫處理程式並更新 `HANDLED`，否則同步器拒絕啟動。新增產生的區段時 `owners.json` 宣告 `regions`，`REGIONS`／`HANDLED` 跟著動。
- 改跨工具表改 `src/kit/capabilities.json`，不改 `kit.md`。
- 改 `.agents/hooks.json` 範本：把上一個發布版的雜湊加進 `src/kit/retired.json` 的 `replace`，否則升級時會當成專案自己改過、不換（`test_every_released_antigravity_wiring_is_replaceable` 會擋）。
- 搬一份已發布範本的部署路徑：在 `src/kit/retired.json` 加一筆舊位置與它歷來發布版本的雜湊（從 `bootstrap.py` 的 Git 歷史算），升級才會刪掉沒改過的舊檔；接線的命令形狀改了，`sync_project.py` 的 `known_hook_commands` 要新舊都認。
- 新增要搬進 `bootstrap.py` 的同步函式，名字加進 `build_kit.SHARED`；少了重生時報 `sync_project.py has no …`。

[為什麼](../../../docs/rationale.md#rule-1)

### 改 handoff skill 範本

- 改 `src/kit/files/.bootstrap/handoff/*.tmpl`；AGENTS 範本的共用制度標記跟 skill 同版本。
- 「skill 拆分」只守檔案齊全、同版本、字數上限與必備句（`tools/verification/wording.py` 的 `ENTRY_MUST`、`MODE_A_MUST`），擋不到其他內容被刪掉：刪一段之前先看它的理由搬到哪，記在 commit 或歷史紀錄。
- 檔頭 `source: src/kit v…` 的字樣不要改：已部署專案的開場 hook 用這串字面比對版本。

[為什麼](../../../docs/rationale.md#dev-notes)

### 改安裝程式

- `tests/test_installer.py` 直接 import `installer.py`、從 `src/kit/` 讀範本，是變異測試的對象；`tests/test_bootstrap_repo.py` 在暫存資料夾實跑建好的 `bootstrap.py`（空資料夾、已有檔案、更新、CRLF、兩支 hook）。
- 安裝程式只碰本機：不連網、不 commit、不推送、不建 GitHub repo。要加這類動作，先問使用者改需求（v3 Q49）。

[為什麼](../../../docs/rationale.md#rule-1)

### 動副本或接線

拓撲在 [ARCHITECTURE.md](../../../ARCHITECTURE.md)。動之前先讀對應理由段落的完整原文。

- 漏更新的機器會繼續照舊制度做事。按[副本拓撲](../../../ARCHITECTURE.md#副本拓撲)核對同步範圍。[為什麼](../../../docs/rationale.md#copy-1)
- 在 `.codex/` 另放一份 hook 腳本：兩份各自演化，出現 Claude 端會擋、Codex 端不會擋。兩邊掛同樣兩個 `.sh`；Windows 的 `codex-hook.cmd` 只做管線。[為什麼](../../../docs/rationale.md#copy-2)
- Antigravity CLI 與 App 共用接線，IDE 不支援。舊 3.18–3.20 保留不用。改接線前讀四個跨平台約束。[為什麼](../../../docs/rationale.md#copy-3)
- 接線寫絕對路徑，或假設 cwd 是 repo 根目錄：換機器、從子目錄開 session 就靜默失效。路徑一律相對，前面掛 `$(git rev-parse --show-cdup)`。[為什麼](../../../docs/rationale.md#copy-4)
- 在 `.agents/` 放內容，或把指標的 `description` 寫短：內容會分岔，入口會關掉而沒有跡象。`.agents/` 只放指標與接線，指標的 `description` 寫滿觸發詞。[為什麼](../../../docs/rationale.md#copy-5)
- 改了接線沒同步 Codex 啟動器：新依賴在專案裡不存在。用 `sync_project.py --codex-only` 同步；接線改過要重新審核並驗收實際執行。信任逐支 hook 記，沒改到的不受影響；改到 push 那一支時，才一起做[實施計畫「暫緩與另案」](../../../docs/design/implementation.md#暫緩與另案)的篩選。[為什麼](../../../docs/rationale.md#copy-6)
- 本 repo 不能當成已部署專案交給同步器。該手貼哪些副本、哪些接線由本 repo 維護，見[副本拓撲](../../../ARCHITECTURE.md#副本拓撲)。[為什麼](../../../docs/rationale.md#copy-7)

### 改兩支 hook 的訊息、用腳本改檔

- 雙引號裡寫反引號：shell 當成命令替換，訊息變空白再多一行 command not found。欄位名用「」。[為什麼](../../../docs/rationale.md#hook-1)
- `$變數` 緊接中文或全形標點：macOS 的 bash 3.2 把中文字的第一個位元組吃進變數名。寫成 `${變數}`。[為什麼](../../../docs/rationale.md#hook-2)
- 把 patch 從 heredoc 餵進 `python -`：轉義多解一層，換行與 TAB 跑掉。把 patch 寫成檔案再執行，或用 `chr(10)` 組字串。[為什麼](../../../docs/rationale.md#hook-3)
- 用腳本改 `.md` 時手寫 `\u` 轉義：靜默寫出異體字。直接寫字，patch 加「命中數 ≠ 1 就 abort」。[為什麼](../../../docs/rationale.md#hook-4)

### 指標檔與行末

- 本 repo 的 `CLAUDE.md` 只有一行 `@AGENTS.md`，不要改回「去讀 AGENTS.md」的句子；不放 `GEMINI.md`，三個支援的工具都不需要它。[為什麼](../../../docs/rationale.md#pointer)
- `.gitattributes` 強制 `eol=lf`；用 Python 改寫記得 `newline=''`。[為什麼](../../../docs/rationale.md#eol)

## 做完怎麼確認

- 要證明改對了就跑 `python3 -X utf8 tools/verify_bootstrap.py --quiet`，exit 0 才算通過（有 `skip` 是 1）。改了範本或程式，它會自己判斷要跑完整驗證（第一行印 `[mode] 完整驗證`）；只改文件時是快速驗證，沿用本機上次的完整驗證。印「提醒」的項目不影響結束碼，但要轉告使用者；`--quiet` 只隱藏成功的明細。
- 提交用 `python3 -X utf8 tools/repo_handoff.py commit --claim "<開工標記裡的機器 ／ 工具 ／ session 名>" -F - <檔…>`：照專用規則 7，交棒提交與改到約束文件時它自己跑 `--staged`，其他提交不跑、印「沒跑驗證器」；剛跑過全套、之後沒再改就不必加 `--verify` 重跑。沒跑過的照共用規則 12 報未驗證。
- Windows 部署驗證可能超過工具的等待時間。先確認行程是否仍在執行，逾時不能當成驗證結果。Windows 上用 `python`，避免叫到 WindowsApps 的 `python3` 別名。
- 提交指令用 `&&` 綁住驗證的結束碼。macOS 的 zsh 跟 bash 不同的寫法（管線結束碼、`echo =====`、未加引號的 `$變數`）在 handoff skill 的 `env.md`「macOS」一節，本 repo 讀全域那份或 `src/kit/files/.bootstrap/handoff/env.md.tmpl`。

[為什麼](../../../docs/rationale.md#rule-4)
