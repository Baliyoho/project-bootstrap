---
name: sync-projects
description: 把本 repo 改好的範本同步到已部署的專案時讀。涵蓋 tools/sync_project.py 的 --all、--root、--exclude、--inventory、--owner、--write、--codex-only、--allow-dirty、--accept-drift，同步前先用 tools/deploy_records.py 確認 macOS 與 Windows 都驗過同一份部署內容，跨專案寫入前先在目標專案接棒，同步後在目標專案收尾，以及 Codex 的 Windows 接線與 Git Bash 啟動器。
---

# 同步到已部署的專案

## 什麼時候用

範本改好、要送到其他已部署的專案時。改範本本身看 [kit-change](../kit-change/SKILL.md)；全域 skill 副本不在這裡，要另外覆蓋。不要在單一專案就地改 skill 或 hook，改範本後用 `tools/sync_project.py` 覆蓋過去：驗證器看不到其他專案裡就地改的檔。[為什麼](../../../docs/rationale.md#rule-1)

## 步驟

1. 確認部署內容兩個平台都驗過（`AGENTS.md` 專用規則 5）：`python3 -X utf8 tools/deploy_records.py` 結束碼 0 才往下。缺紀錄時照這個順序補：
   - macOS：要發的內容先跳版、重生並提交（[kit-change](../kit-change/SKILL.md)），再跑 `python3 -X utf8 tools/deploy_records.py verify`，把 `docs/deploy-verified.json` 提交；請 Windows 驗之前先跑第 2 步的預演，看到不該有的 `REVIEW` 先修（2027-01-02 驗完才預演，多驗了一輪）；推上分支後，從 Mac 遠端派 Windows 部署驗證（[做法](../verifier-change/SKILL.md#在-windows-上測)），不請使用者去接棒。
   - 使用者自己在 Windows 接棒時：接棒的 `python -X utf8 tools/repo_handoff.py takeover --claim "…"` 會自動跑部署驗證並寫進同一份紀錄（由 hook 接棒時只印指令，要自己跑）；照實更新 `HANDOFF.md` 後用 `handoff` 交棒，沒通過也交棒，不就地修。
   - macOS：提交 Windows 那一筆後重跑第一行確認。沒通過的在 macOS 修好，部署內容變了就兩個平台都重驗。
2. 預演：`python3 -X utf8 tools/sync_project.py --all`（預設只掃 Desktop 下一層；`--root <目錄>` 改掃描根目錄、`--exclude <目錄名>` 排除已完結專案），或用私人清單 `--inventory <清單.json>`。工具列出每個候選的納入／排除原因。
3. 要寫入的專案，先照它的 `AGENTS.md` 共用規則接棒：在目標專案推送本 session 的「工作中」標記。
4. 寫入：只能指定單一專案，加 `--write --owner '<工作中欄位完整值>'`。同步器先核對第 1 步的紀錄，缺一筆就不寫；同步器會 fetch origin、確認 HEAD 與 `origin/<目前分支>` 完全一致，並核對本機與遠端的標記都精確等於 owner；套用前再查一次。
5. 同步後留在該專案完成交棒的最終檔案檢查、發布與清標記；要中途安全點就走中途同步，保留占用。

[為什麼](../../../docs/rationale.md#copy-6)

## 坑

- 紀錄以 `bootstrap.py` 的雜湊認內容，只認已提交的；版本號也算內容，跳版之後要重驗，只改文件或維護工具不用。拿本 repo 的 `bootstrap.py update --write` 直接更新專案、或直接用 git 打標籤與推 `main`，工具擋不到，也要先過第 1 步。
- handoff-ab 過期的格子不在這道核對裡，發布前另外列出來標「未驗證」。
- inventory 內容如 `[{"path":"../project-a","status":"active"},{"path":"../project-b","status":"archived"}]`，相對路徑以清單所在目錄為準；清單不要提交到公開 repo。
- 清單不會自己長：新裝骨架的專案要手動加一列。用清單同步或確認前，先跑一次 `--all --root <放專案的目錄>`，對照有沒有裝了骨架卻不在清單裡的（2026-12-28 查出漏了 3 個）。這只掃得到這台 Mac 的資料夾；只放在 Windows 的專案要另外遠端查（2027-01-02 又查出 5 個）。
- `main` 有還沒發布的範本改動、`VERSION` 又還沒跳時，不要從 `main` 同步或確認：會發出同版號、不同內容的檔，`release.py projects` 也會把每個專案都列成待確認。在暫存 clone 切到發布標籤做；確認前把 `main` 的 `docs/releases.json` 放進那份 clone，否則共用部分會記成未驗證。
- 透過 Git 的 git-dir／common-dir 排除 linked worktree。
- 預演與寫入都檢查 dirty、工作中標記、整份覆蓋檔與 `check_system.py` 共用程式區的客製漂移。看過的 dirty 只能在單一專案加 `--allow-dirty`；不認得的共用內容要人工比對後逐檔加 `--accept-drift <路徑>`；占用不能略過。工具不 stash、不 commit；這些檢查也不是並行鎖（2026-11-02／F13）。
- 離線、沒有 upstream、領先／落後／分岔、別人的標記或本機標記漂移都會拒絕，`--allow-dirty` 不豁免。owner 是呼叫者明確核對的協調證據，不是身分認證或原子鎖，仍要確認同一個工作樹只有一個 writer。空閒標記不能寫入（2026-11-03／R03）。
- Codex 的 Windows 接線與 Git Bash 啟動器可用 `python -X utf8 tools/sync_project.py <專案路徑> --codex-only` 預演；實際寫入照上面的步驟先接棒並加 `--owner`，不改專案的 SKILL 或其他設定。接線變更後要重新審核並驗收實際執行，條件與理由見範本 3.17。
- Codex hook 代審（2027-01-02 兩台做過）：審核是使用者的安全決定，先列出專案與 hook 清單，使用者明確授權才做；改 Windows 的設定，遠端 session 要使用者在它裡面親自回覆。先確認專案已在新版、hook 檔跟發布標籤逐檔相同（舊版審了，更新後要重審），再用 `codex app-server` 的 `hooks/list` 取 `currentHash`，用 `config/batchWrite` 以 `upsert` 寫進 `hooks.state`。專案沒被 Codex 信任時 `hooks/list` 是空的，要先寫 `projects` 的 `trust_level`，這也要授權。先在 `CODEX_HOME` 的複本預演、備份 `config.toml`，寫完重查並比對只多出那幾筆。
- 漂移檢查要比對歷史上發布過的每一版，結果存在本 repo `.git/sync-published-cache.json`，歷史或 `sync_project.py` 一變就自動重算，懷疑它壞了就刪掉。

[為什麼](../../../docs/rationale.md#copy-6)

## 做完怎麼確認

在目標專案跑它自己的 `tools/check_system.py` 與 `HANDOFF.md` 的驗證指令，結果寫進它的交接快照。再跑 `python3 -X utf8 tools/release.py projects <清單.json> --confirm <專案路徑>` 記成已確認；不加 `--confirm` 列出哪些專案還待確認（每個專案會重跑它自己的 `check_system.py`，確認之後才壞掉的也會列出來）。本 repo 這邊照 [kit-change](../kit-change/SKILL.md)「做完怎麼確認」。[為什麼](../../../docs/rationale.md#rule-4)
