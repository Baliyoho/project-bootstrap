# 設計自檢報告 2026-12-18

> 最後更新：2026-12-18
> 版面照 `.claude/skills/self-check/report.tmpl`，不增刪標題、不改欄位與固定字樣；只把 `<…>` 換成內容，`—` 與「待定」由覆核者與使用者換掉。

## 基準

| 項目 | 值 |
|---|---|
| commit | `238d94a` |
| 部署內容雜湊 | `41e1c23219e7` |
| 骨架版本 | `2026-12-15.1` |
| 提出者 | Antigravity／macOS／Gemini 4 Neon (Medium)／2026-12-18 |
| 覆核 1 | Claude Code／macOS／Opus 5.5／2026-12-18 |
| 覆核 2 | — |

## 總表

| 編號 | 判定 | 類別 | 一句話 | 覆核 1 | 覆核 2 | 使用者決定 |
|---|---|---|---|---|---|---|
| C-01 | 未達成（已壞） | 46／F53 | 文件指南對自檢食譜的步驟編號引用已過時 | 同意 | — | 改（已做） |
| C-02 | 未達成（已壞） | 46／F53 | 部署版 ARCHITECTURE 共用結構短表留有懸空指向 | 部分同意 | — | 改（已於 v2026-12-18 發布結案） |
| C-03 | 未達成（已壞） | 46／F53 | 部署初始交接檔仍寫「兩個 hook」且漏列新必備檔 | 同意 | — | 改（已於 v2026-12-18 發布結案） |
| C-04 | 未達成（已壞） | 46／F53 | 本 repo 架構、理由與範本說明未同步 Antigravity 接線與驗收現況 | 同意 | — | 改（已做） |
| C-05 | 未達成（已壞） | 55／D10 | 規則帳共用規則 4 未同步 Windows 實測結果 | 同意 | — | 改（已做） |
| C-06 | 未達成（已壞） | 58／D16 | 範本說明主標題仍用已退役的單檔檔名 | 同意 | — | 改（已做） |
| C-07 | 未達成（已壞） | 合併拆分 | 範本說明第 4、5 節已成空殼指向，可合併或移入他節 | 同意 | — | 改（已做） |
| C-08 | 未達成（已壞） | 合併拆分 | 範本說明第 0 節與 README 為什麼做重疊且殘留舊詞 | 部分同意 | — | 改（已做） |

通過的需求：8／D3、41／F22、43／F6、44／F7、45／F8、49／F34、50／F36、51／F51、54／D6、56／D12

## 逐項細節

### C-01 文件指南對自檢食譜的步驟編號引用已過時

- 證據：`docs/doc-guide.md:501` 寫「做法見操作食譜 `self-check` 第 6、8 步」，但 `.claude/skills/self-check/SKILL.md:22-56` 已於 2026-12-18 重寫為 A 段（1–7 步）、B 段（1–6 步）、C 段，已無「第 8 步」。
- 為什麼算問題：違反 `docs/design/principles.md` 原則 0（索引可循）與 `docs/design/requirements.md` 46／F53（文件規定與引用正確），指向不存在的步驟編號。
- 建議處理：將 `docs/doc-guide.md:501` 的「第 6、8 步」改為「A 段第 6 步與 B 段」。不會動部署雜湊（屬本 repo「專案文件」區段，標記外）。
- 覆核 1：同意：`docs/doc-guide.md:501` 原文確為「第 6、8 步」，`SKILL.md` 現行只有 A 段 1–7 步、B 段 1–6 步，引用斷掉屬實；建議改法可行，標記外、不動部署雜湊。
- 覆核 2：—
- 使用者決定：改（2026-12-18，使用者決定同意項直接做，已改）

### C-02 部署版 ARCHITECTURE 共用結構短表留有懸空指向

- 證據：暫存目錄 `/tmp/pb-selfcheck-3s0NWe` 實裝 `bootstrap.py --non-interactive` 後（`check_system.py` exit 0），部署出的 `ARCHITECTURE.md:62`（來源 `src/kit/kit.md` 第 2 節經 `tools/build_kit.py` 抽取）寫 `tools/check_system.py` 為「制度檢查：每個專案都一樣的機械檢查，範圍見下」，但下方緊接 `## 專案本體`，並無「驗證程式」說明；同段 `ARCHITECTURE.md:58-59` 亦留有「（通則 4）」「（通則 1）」，而通則定義僅在 `docs/doc-guide.md`。
- 為什麼算問題：違反 `docs/design/principles.md` 原則 0、4 與 `docs/design/requirements.md` 46／F53（部署文件指向不存在的下方段落或他檔未連結的通則）。
- 建議處理：修改 `tools/build_kit.py` 抽取 `ARCHITECTURE.md` 共用結構短表的規則，或在 `src/kit/kit.md` 第 2 節改寫該三列為明確指向 `docs/doc-guide.md`。會動部署雜湊（動 `src/kit/kit.md` 第 2 節或 `tools/build_kit.py` 重生 `ARCHITECTURE.md.tmpl` 與 `bootstrap.py`）。
- 覆核 1：部分同意：在 scratchpad 重新實裝骨架確認，部署版 `ARCHITECTURE.md:62` 的「範圍見下」底下接的是 `## 專案本體`，懸空屬實（同一列在部署版 `docs/doc-guide.md` 裡下方確有制度檢查範圍，抽到 ARCHITECTURE 才斷）。但「（通則 4）」「（通則 1）」不算懸空：通則定義在部署版 `docs/doc-guide.md:72`，部署專案讀得到，同列也點名 `docs/doc-guide.md`，頂多是沒連結，不算已壞。另提醒：改 `src/kit/kit.md` 第 2 節是改約束文件，照專用規則 1 要使用者在聊天中決定並同一個 commit 記歷史，建議處理沒寫到。
- 覆核 2：—
- 使用者決定：改（2026-12-18，選 (a) 只改 `tools/build_kit.py` 抽取規則把「範圍見下」改寫為指向 `docs/doc-guide.md`，不動 `kit.md` 第 2 節，已併 F57 修改並於 `v2026-12-18` 雙平台重驗發布結案）

### C-03 部署初始交接檔仍寫「兩個 hook」且漏列新必備檔

- 證據：暫存目錄 `/tmp/pb-selfcheck-3s0NWe` 實裝寫入 30 個檔（`.claude/hooks/` 有 4 支，含 `codex-hook.cmd` 與 `ag-wrap.sh`，另含 `docs/doc-guide.md`、`docs/rationale.md`、`docs/history.md`、`docs/glossary.md`、`.codex/`、`.agents/`），但 `src/kit/files/HANDOFF.md.tmpl:19`（實裝於 `HANDOFF.md:19`）仍寫「管理骨架（README／AGENTS／ARCHITECTURE／CLAUDE／HANDOFF／roadmap／`handoff` skill／兩個 `.claude` hook／`tools/check_system.py`／`tools/verify_state.py`）已寫入」。
- 為什麼算問題：違反 `docs/design/requirements.md` 46／F53 與 `docs/doc-guide.md` 對 `HANDOFF.md` 寫明當下實況的規定，初始交接檔記載的檔案組成與實際安裝結果不符。
- 建議處理：改寫 `src/kit/files/HANDOFF.md.tmpl:19` 為概括描述（例如「管理骨架與三工具接線（共 30 個檔，完整清單見 `ARCHITECTURE.md` 共用結構）已寫入」，或避免硬編數字改寫「管理骨架、文件與三工具 hook 接線已寫入」）。會動部署雜湊（動 `src/kit/files/HANDOFF.md.tmpl` 與重生 `bootstrap.py`）。
- 覆核 1：同意：scratchpad 實裝 30 檔，`.claude/hooks/` 有 4 支，部署版 `HANDOFF.md:19` 仍寫「兩個 `.claude` hook」且列舉漏了 `docs/` 四份與 `.codex/`、`.agents/` 接線，與實況不符屬實；建議改成不列舉、不寫數字的概括描述較耐久。會動部署雜湊，同意排在期 5 跳版批次。
- 覆核 2：—
- 使用者決定：改（2026-12-18，已併 F57 修改 `HANDOFF.md.tmpl` 並於 `v2026-12-18` 雙平台重驗發布結案）

### C-04 本 repo 架構、理由與範本說明未同步 Antigravity 接線與驗收現況

- 證據：1) `ARCHITECTURE.md:96` 仍寫 `.agents/skills/<名稱>/SKILL.md` 為「給 Codex 的指標」（未列 Antigravity，對照 `src/kit/kit.md:704` 與部署版 `ARCHITECTURE.md:59` 已改「給 Codex 與 Antigravity 的指標」）；2) `docs/rationale.md:127`（`#copy-1`）仍寫「兩份 hook 接線是 JSON」，`docs/rationale.md:163,165`（`#copy-7`）仍寫「兩支 `repo-*.sh` 與兩份接線」「跟 3.9／3.17 只是長得像」「『本 repo 兩份接線』」（12-17 已增 `.agents/hooks.json` 與 `repo-ag-wrap.sh`，`ARCHITECTURE.md:207` 與 `tools/verify_bootstrap.py:40` 均已改為三份接線）；3) `src/kit/kit.md:28` 全域副本列舉漏了 `~/.gemini/config/skills/handoff/`、`src/kit/kit.md:71` 僅寫「Claude／Codex」、`src/kit/kit.md:851`（3.28）仍寫「Windows 正式接線的讀檔、開場與拒推已通過，放行未驗證」（與 12-18 驗收紀錄 `docs/add-agy-back/results.md` 及能力表不符）。
- 為什麼算問題：違反 `docs/design/principles.md` 原則 6（現況文件只寫現在是什麼）與 `docs/design/requirements.md` 46／F53、13／F47，現況文件與能力表及實際接線不一致。
- 建議處理：同步更新 `ARCHITECTURE.md:96`、`docs/rationale.md:127,163,165` 與 `src/kit/kit.md:28,71,851`。不會動部署雜湊（均不在 `src/kit/kit.md` 第 2 節，也不動 `src/kit/files/*.tmpl`）。
- 覆核 1：同意：三點逐一開檔屬實。`ARCHITECTURE.md:96` 只寫 Codex；`docs/rationale.md:127,163,165` 仍寫兩份接線（`ARCHITECTURE.md:207` 已是三份）；`src/kit/kit.md:28` 漏 `~/.gemini/config/skills/handoff/`（`README.md:56`、`ARCHITECTURE.md:162,223` 都已列）、`:71` 只寫 Claude／Codex；`:851`（3.28）「放行未驗證」與能力表 `src/kit/capabilities.json:122-123`（Windows App 放行前進到 `c0fb351`）及 `HANDOFF.md:24`（Windows CLI 1.5.32 D2 放行通過）不符。這些都在 `kit.md` 第 2 節與 kit-file 區塊外，不動部署雜湊。
- 覆核 2：—
- 使用者決定：改（2026-12-18，使用者決定同意項直接做，已改）

### C-05 規則帳共用規則 4 未同步 Windows 實測結果

- 證據：`docs/design/spec-rationale.md:162` 規則帳「共用規則 4」對照結果欄仍寫「Windows 未驗證」，但 `HANDOFF.md:26,66` 記載 2026-12-18 已完成 Windows Claude Code／Codex 的 D10-R4 6／6 實測（累計 18／24），僅「Windows 沒測無 `[facts]` 變體；共用規則 4 縮減後的條文沒再跑對照」。
- 為什麼算問題：違反 `docs/design/requirements.md` 55／D10（規則帳須反映實際重驗紀錄）與 `docs/design/principles.md` 原則 6，現況紀錄落後於最新實測。
- 建議處理：補登 2026-12-18 Windows D10-R4 6／6 結果至 `docs/design/spec-rationale.md:162`，並精確註明未測範圍為「Windows 無 `[facts]` 變體與縮減後條文」。不會動部署雜湊。
- 覆核 1：同意：`docs/design/spec-rationale.md:162` 仍寫「Windows 未驗證」，`experiments/handoff-ab/V4-RESULTS.md:580` 有 2026-12-18 `D10-R4/5`、`/6` Windows 6 格紀錄，`HANDOFF.md:26` 也記 6／6；規則帳落後屬實。`spec-rationale.md` 是理由文件、不是約束文件，可直接補登。
- 覆核 2：—
- 使用者決定：改（2026-12-18，使用者決定同意項直接做，已改）

### C-06 範本說明主標題仍用已退役的單檔檔名

- 證據：`src/kit/kit.md:1` 仍為 `# PROJECT-BOOTSTRAP.md — AI 協作專案管理骨架（部署包）`。經 grep `tools/`、`src/`、`tests/` 確認，沒有任何程式或測試依賴此標題文字（程式僅擋 `PROJECT-BOOTSTRAP.md` 檔案復現與舊 `source:` 標記）。
- 為什麼算問題：違反 `docs/design/requirements.md` 58／D16（現行區不留已退役舊檔名）與 `AGENTS.md` 專用規則 4，主標題容易誤導讀者以為 `PROJECT-BOOTSTRAP.md` 仍為現行檔案。
- 建議處理：將 `src/kit/kit.md:1` 改為 `# 範本說明 — AI 協作專案管理骨架`（或含英文對照）。不會動部署雜湊（不影響 `kit.md` 第 2 節與 `bootstrap.py`）。
- 覆核 1：同意：`src/kit/kit.md:1` 原文屬實，`tools/build_kit.py` 只用 `PROJECT-BOOTSTRAP.md` 擋檔案復現（`RETIRED`），不讀標題；改標題不動部署雜湊。標題裡的「部署包」屬已知過渡差異的期 5 名詞替換，改標題時可一併處理或留到期 5。
- 覆核 2：—
- 使用者決定：改（2026-12-18，使用者決定同意項直接做，已改）

### C-07 範本說明第 4、5 節已成空殼指向，可合併或移入他節

- 證據：`src/kit/kit.md:857-866` 的 `## 4. 先本機驗收，再首次發布` 與 `## 5. 部署後自檢清單` 各僅 2 句，全部內容都只指向 `3.8` 的 `mode-0.md` 0-5 與 0-6。經 grep 檢查，無程式碼或測試依賴這兩個標題（`docs/rationale.md:31`、`CHANGELOG.md`、`tools/skill_split_baseline.json` 僅為歷史說明；`tests/test_bootstrap_repo.py:153` 為合成反例文字）。
- 為什麼算問題：違反 `docs/design/principles.md` 原則 5、10，保留已搬空之舊單檔章節徒增閱讀雜訊與空洞段落。
- 建議處理：將第 4、5 節的兩句指向併入 `src/kit/kit.md` 第 1 節「安裝與更新程式的規格」或第 6 節開頭，拿掉空殼章節（或保留一節短指向並調整編號）。不會動部署雜湊。
- 覆核 1：同意：`src/kit/kit.md:857-866` 兩節確實只剩指向 3.8 `mode-0.md` 0-5、0-6 的兩句；grep 只見 `CHANGELOG.md` 歷史敘述與 `tools/verify_bootstrap.py:36` 的反例字串「部署包第 5 節」（那是擋範本引用章節的固定字串，不依賴這兩節存在），拿掉不影響程式。判定欄用「未達成（已壞）」對合併拆分候選略重，但不影響處理。
- 覆核 2：—
- 使用者決定：改（2026-12-18，使用者決定同意項直接做，已改）

### C-08 範本說明第 0 節與 README 為什麼做重疊且殘留舊詞

- 證據：`src/kit/kit.md:12,69-85` 的萃取來源說明與 `## 0. 這套骨架在解決什麼問題` 失效模式表，與 `README.md:13-21` 的「為什麼做」高度重疊；且 `src/kit/kit.md:80` 仍寫舊詞「SKIPPED 判準」（現行統一為通過／未達成／未驗證）。經 grep 檢查，無程式碼、測試或文件連結指向 `## 0.`。
- 為什麼算問題：違反 `docs/design/principles.md` 原則 4（每個事實只有一個家，避免兩處各自演化導致過時用語殘留）與原則 7（全套文件用同一名詞）。
- 建議處理：在 `src/kit/kit.md` 移除第 0 節重複的失效模式表與萃取來源，改以一句連結指向 `README.md`「為什麼做」；若保留 `kit.md` 獨有條目（如兩類分支），移入對應說明並將「SKIPPED 判準」改為現行三種判定用語。不會動部署雜湊。
- 覆核 1：部分同意：「SKIPPED 判準」（`src/kit/kit.md:80`）與現行三種判定用語不一致屬實；同節第 1 列寫開場 hook「把落後／分岔警告注入對話」，也跟現行「只印事實」（`README.md` 為什麼做、`kit.md` 交接自動化一節）不符，一樣是殘留。但「高度重疊」偏重：`README.md` 失效模式表只有 3 列，`kit.md` 第 0 節有 8 列，其餘 5 列（文件分工、一個事實一個家、兩類分支、憑證判準、skill）README 沒有；建議改成只刪與 README 重複的 3 列並修舊詞，其餘留在 `kit.md` 或移入對應段落，不必整節換成連結。
- 覆核 2：—
- 使用者決定：改（2026-12-18，選 (a) 刪重複 3 列與萃取來源改連 `README.md`、保留獨有 5 列並修「SKIPPED 判準」為現行三種判定用語，已改）

## 覆核總評

- 覆核 1：提出者的證據多數附行號、可重現，範圍也守在結構與文件。三點意見：（1）報告多處寫暫存骨架的本機絕對路徑（`/tmp/pb-selfcheck-…`），專用規則 3 不寫本機絕對路徑，雖不含使用者資訊，下次建議只寫「暫存目錄」；（2）建議處理只看部署雜湊，沒標出哪些項目改到約束文件（C-02 動 `kit.md` 第 2 節），那類要照專用規則 1 由使用者決定並記歷史；（3）合併拆分候選（C-07、C-08）判定一律寫「已壞」，與 A 段「已壞＝應已成立卻不成立」不太貼合，可考慮寫「沒做完」。未另提新問題。
- 覆核 2：—

## 未驗證範圍

- 交接程序、hook 實際執行、Git 守門、「工作中」標記與各工具／平台模型遵循行為（範圍外，由 `tools/verify_bootstrap.py`、`HANDOFF.md` 驗證指令與 handoff-ab 管理）。
- 封存區 `archive/` 內容（依 `AGENTS.md` 專用規則 2 為冷區，未開啟檢查）。
- 已部署專案（非全新暫存骨架）的既有文件結構與 `AGENTS.md` 12 KiB 預算（本自檢僅於暫存目錄 `/tmp/pb-selfcheck-3s0NWe` 實裝全新骨架）。
- `experiments/handoff-ab/` 舊版實驗紀錄（`RESULTS.md`、`ROUND2.md`、`SCENARIOS.md`、`CODEX-RESULTS.md`、`PHASE2-RESULTS.md`）是否可於期 5 併封存（仍有 `docs/status.json` 與 `docs/history.md` 引用，未逐筆盤點）。
- 46／F53 寫入面與 31／F52 入口查找之模型實作行為（屬 handoff-ab 範圍外）。

## 已知過渡差異

- 本 repo 的 `CHANGELOG.md`（仍夾少量理由與決策編號）、`docs/rationale.md`（v3 格式，無「共用規則的理由」段）與 `docs/history.md`（含額外四節）：已依 Q103 列於 `docs/design/implementation.md`「v4 生效時要一起做的事」，排在期 5 對齊，非例外亦非已壞。
- 現行文件與範本仍殘留舊名詞「部署包」（30 檔 177 處）、「碰到才讀」（13 檔 27 處，含部署版 `docs/rationale.md` 共用規則 14 標題）：已列於 `docs/design/implementation.md`「v4 生效時要一起做的事」之「名詞換成業界叫法」，排在期 5 統一處理。
- 本 repo `AGENTS.md`「按需讀取」缺少範本 5 列共用列，且未列 `self-check` 食譜：依 2026-12-17 裁定（改由 `ARCHITECTURE.md`「找什麼看哪份」轉接）與 2026-12-18 Q133（不佔列，靠 `description` 觸發）排除。
- 本 repo 之 hook 副本、全域 handoff skill 與驗證入口、手寫 `README.md` 協作方式、覆核不寫「工作中」：已於 `AGENTS.md` 例外 1–4 正式宣告。
- 暫存骨架 `/tmp/pb-selfcheck-3s0NWe` 執行 `tools/check_system.py` 印出 17 處 `<部署後填>` 提醒（exit code 0）：剛部署之預期狀態，不算已壞。
- `docs/add-agy-back/plan.md` 與 `results.md` 雖已結束驗收仍留於現行區：依 2026-12-18 使用者裁定，維持於期 5 v4 發布後一併封存。

## 建議處理順序

1. C-01、C-04、C-05、C-06：均只動本 repo 文件或 `src/kit/kit.md` 第 2 節以外段落，不動部署雜湊，可直接一次修齊以消除過時引用與現況矛盾。
2. C-07、C-08：同為不動部署雜湊的 `src/kit/kit.md` 瘦身與去重，可與上一批一併由使用者決定是否合併移除。
3. C-02、C-03：會改動部署內容與部署雜湊，建議併入期 5 跳版或下一次已排程動部署包的批次（例如部署骨架加入自檢功能或期 5 發布前跳版）一起處理，避免多跑一次雙平台部署驗證。
