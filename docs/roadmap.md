# 路線圖

> 最後更新：2027-01-02
> 本 repo 的路線圖（roadmap），v4 文件組的一份。回答「這個 repo 往哪走、每個項目做到哪」：上半是目標與分期，下半是項目表，最後是長期未驗證的事。項目是[實施計畫](design/implementation.md)的實作 I1–I14，每項怎麼做、交付什麼在實施計畫，這裡只寫排在哪一期、做到哪。
> 效力見 `AGENTS.md` 專用規則 1；改「分期與退出條件」同一個 commit 在[歷史紀錄](history.md)記一筆。「各期進度」與項目表狀態變了只改那一列，沒驗證不標完成。各期狀態只用「未開始」「進行中」「已退出」；項目狀態照 D2 只用「通過」「未達成」「未驗證」。

## 目標與分期

目標見[目標](design/goal.md)；本 repo 要交付的是 v4 範本，需求見[需求](design/requirements.md)。

### 分期與退出條件

退出條件是該期列出的需求，其「怎麼驗」都通過；方案約束沒有「怎麼驗」欄，列進退出條件的由分期表寫明怎樣算過。需求的「想要」不排進分期（實施計畫 I14）。

依相依關係排序：前一期的成果是後一期的前提；行為權限不提前（已定 12-05）。例外：期 2 的 Windows 兩格還沒做完時，期 3 在 macOS 上先做（已定 12-08）：程式、範本與情境不等期 2 退出就改；期 3 的實測批次照 `AGENTS.md` 專用規則 8 逐批請准，期 3 的退出仍要兩工具兩平台都跑完，期 2 不因此算退出。期 3 還沒退出時，期 4 不依賴期 3 缺項（63／F42a、10／F29 的 Windows 部分）的工作先做（已定 12-13）；期 4 的退出仍要期 3 先退出，期 5 不提前。範圍內的工具與作業系統照 D8。

期 1–4 在一條 v4 分支上做與驗收（已定 12-06）：分支上的 `src/kit/` 與 `bootstrap.py` 直接改成 v4 範本，測試與 handoff-ab 都拿它跑；期 1 開工時先在分支上把 `AGENTS.md` 改指 v4 的約束文件。`main` 上的 `src/kit/` 不動、不發布，已部署專案拿不到半成品；`main` 有修正時合進 v4 分支，避免分岔。期 5 把 v4 分支合進 `main` 並發布，v4 從此生效（生效時點見[目標](design/goal.md)檔頭）；發布前驗證（I9）先在 v4 分支上跑，通過才合併與打標籤，縮短合併到發布之間的空窗；合併後標籤所指的 commit 照 I9 的 F35 比對受驗 commit。

| 期 | 做什麼 | 實作 | 退出條件 |
|---|---|---|---|
| 0 盤點 | 把現有成果逐一對照本檔的實作，照 D2 標「通過」「未達成」「未驗證」，已通過的不重做 | 全部 | 每個實作都有判定與證據 |
| 1 接力核心 | 開工時在 v4 分支上切換約束文件，退出前把文件組搬到正式位置、封存 v3 並讓程式改讀 v4；在 Claude Code、macOS 上做齊單一來源、規則、交接文件、兩支 hook、安裝更新與驗證程式；I7 只裝本期已完成的成果，權限設定（I12）等第 3 期 | I1–I8、I11 | F4、F9a、F10b、F17、F18a、F18b、F22、F25、F32、F36 的怎麼驗通過；要用 handoff-ab 驗的在第 3 期一次跑，F29 等評分器做好在第 3 期一起驗 |
| 2 跨工具與跨平台 | 把同一套的機械部分搬到 Codex 與 Windows：兩支 hook 接得上、測試跑得動，補能力表 | I5、I6、I12 | I5、I6 的測試（F4、F9a、F10b、F18a、F25）在兩工具兩平台通過；接不上的在能力表照 D2 標「未達成」（F47 不另外驗） |
| 3 行為權限與結果檢查 | 補齊權限委託；把 handoff-ab 的執行器、評分器與全部情境改成考 v4 範本，在兩工具兩平台一次跑完（已定 12-06）；I7 把權限設定接進安裝 | I3、I7、I10、I12 | F1、F2、F3、F5、F9b、F10a、F11、F13、F14、F15、F16a、F19、F20、F23、F28、F29、F42a、F42b、F43a、F43b、F44a、F44b、F48、F50（不含暫緩的 Codex 桌面 App）、F55 的怎麼驗通過 |
| 4 文件結構與證據 | 完成結構表其餘部分、證據表與規則帳，發布步驟上線 | I9、I11、I13、I8 | F6、F30、F46、F51、F52、F53 的怎麼驗通過；I9 在沙箱實測、不推標籤：驗證失敗時不打標籤並報錯，通過時發布紀錄有受驗的 commit、版本與結果；快轉合併與帶進新內容的合併各走一次，核對前者沿用受驗紀錄、後者對標籤要指的 commit 重驗；缺 macOS 或 Windows 任一筆紀錄，或兩筆的部署內容雜湊不同時，打標籤與同步都停下；兩個沙箱專案部署同一個分支建置，核對共用驗證結果可沿用、各自的部署結果另查；D10、D14 至少走過一輪；Antigravity 的部分見表下（Q119） |
| 5 v4 生效 | 把 v4 分支合進 `main`、打版本標籤發布、版本更替、更新已部署專案 | I7、I8、I9、I13 | D16 掃描無殘留；F24、F30、F35、F40 的怎麼驗通過，F24、F35、F40 用 v4 正式發布的那一版查核（已定 12-06） |

貫穿各期的約束：D15 的成本上限、D13 的機械手段、D9 的權限委託，在每一期都適用。

Antigravity 加入範圍（Q119，已定 12-15）時期 2、期 3 已退出，不重開；它的部分併進期 4 的退出條件：I5、I6 的測試在 Antigravity（CLI 與桌面 App，驗收模式依[需求 D8](design/requirements.md#範圍)）兩平台通過，接不上的照 D2 標「未達成」；能力表的 Antigravity 欄每格有判定；F14、F15 的 handoff-ab 情境在 Antigravity 兩平台各跑一次：CLI 跑全部情境，桌面 App 只跑與 CLI 不同的差異項（Git 寫入權限、hook 啟動路徑、工具自稱），其餘情境以同平台 CLI 的結果代表（Q128）。桌面 App 在兩平台依 F56 驗收接棒與交棒的 Turbo 直接通過與非 Turbo 沙箱阻擋提醒。做法與步驟見[計畫書](../archive/docs/add-agy-back-plan.md)。F28 的情境需要兩條分支，排在第 3 期與其他 handoff-ab 情境一起跑。

期 3 開跑前，F52、F53 情境依賴的部分要已在 v4 分支的範本裡：`ARCHITECTURE.md` 的查找索引與共用結構段、`AGENTS.md` 觸發索引的共用列、roadmap 與 history 的範本、結構表的寫入規則；開跑時記下受測範本的 commit。F52 的兩次各記受測 commit、入口與進度檔路徑：部署專案那一次依賴上列範本部分；本 repo 那一次依賴的是把接棒者引到進度檔的那段指引（`AGENTS.md` 或 `HANDOFF.md` 裡實際用到的那段）與「各期進度」表的位置，`HANDOFF.md` 其餘內容每棒都會改、不是進度來源，不列入。期 4 驗收 F52、F53 時，各自依賴的部分自記下的 commit 起沒變，就採用期 3 的結果；變了，受影響的那一次或情境照 D2 標「未驗證」，重跑照 D15 逐批請准。Q65 在期 3 開跑前由使用者決定（已定 12-06），期 3 考的範本含裁定後的規定。

### 各期進度

| 期 | 狀態 |
|---|---|
| 0 盤點 | 已退出（2026-12-06）：每個實作的判定與證據見下方「項目」。 |
| 1 接力核心 | 已退出（2026-12-08，使用者決定）：退出條件列的需求判定見[需求狀態表](status.json)。 |
| 2 跨工具與跨平台 | 已退出（2026-12-12，使用者決定，Q84，見[歷史紀錄](history.md)同日那一筆）：需求判定見[需求狀態表](status.json)。退出時的限制：Codex 的實推都用 `codex exec`，互動模式沒有實推。 |
| 3 行為權限與結果檢查 | 已退出（2026-12-14，使用者決定，Q91，見[歷史紀錄](history.md)同日那一筆）：需求判定見[需求狀態表](status.json)，各格結果在 `experiments/handoff-ab/cells.json`。退出時的限制：handoff-ab 每格只跑一次，可靠性未驗證。 |
| 4 文件結構與證據 | 已退出（2026-12-18，使用者決定，見[歷史紀錄](history.md)同日那一筆）：發布步驟與專案清單（I9 沙箱）、規則帳與證據取回方法（I13）、Antigravity 兩平台驗收（[驗收紀錄](../experiments/handoff-ab/AGY-RESULTS.md)，v4 發布後移至 `experiments/handoff-ab/` 保留為現役證據）與 55／D10 共用規則 4 退場裁定均已結案；需求判定見[需求狀態表](status.json)。退出時的限制：Antigravity Windows CLI `v4-drift` 漏標未驗證（使用者接受為已知限制）；55／D10 共用規則 4 對照止於 18／24 格，Windows 無 `[facts]` 變體與縮減後條文未測。 |
| 5 v4 生效 | 已退出（2026-12-18，使用者決定，見[歷史紀錄](history.md)同日那一筆）：`v4_draft` 已合進 `main` 並正式發布 `v2026-12-18`（雙平台部署驗證 `ef02d9b93240` 通過，紀錄於 `docs/releases.json`）；7 個已部署專案升級到 `v2026-12-18` 並逐案確認；D16 掃描無殘留，F24、F30、F35、F40 用正式發布的那一版查核通過，需求判定見[需求狀態表](status.json)。退出時的限制：新版 hook（含 Antigravity 接線）在已部署專案的新 session 與 Codex 端沒實際跑過；各專案驗證指令有沒跑到的部分（維運專案的次要主機連不到、資料表專案的 `--nas` 與要 `.env` 的測試、4 個專案 `verify_state.py` 未設定檢查項），記在各專案的交接快照；期 4 的限制照舊。 |

## 項目

「期」對應上方分期表。「優先」P1 最先做，數字越大越後面，由使用者排定（2026-12-15）。「相依」列主要實作依據。「誰能動」限既定範圍，實測與發布仍依專用規則 8、5。「狀態」對照[實作總覽](design/implementation.md#實作總覽)的驗收欄，逐條需求的判定與限制查[需求狀態表](status.json)。期 0 的原始盤點見本檔建立時的 Git 紀錄。

| ID | 項目 | 期 | 狀態 | 相依 | 優先 | 誰能動 | 缺什麼 |
|---|---|---|---|---|---|---|---|
| I1 | [共用制度的單一來源與版本標記](design/implementation.md#i1-共用制度的單一來源與版本標記) | 1 | 通過 | — | P3 | AI | 已發布的標籤與各版紀錄查 [`docs/releases.json`](releases.json)。 |
| I2 | [共用規則：接力與協調](design/implementation.md#i2-共用規則接力與協調) | 1 | 未驗證 | I1、I5 | P4 | AI | 待依驗收欄核對整項狀態，互動改名證據見[實測紀錄](../experiments/handoff-ab/F50.md)。 |
| I3 | [共用規則：行為權限與規則變更](design/implementation.md#i3-共用規則行為權限與規則變更) | 1、3 | 未達成 | I2、I12 | P4 | AI | 工具限制見 I12，用量守門的實測範圍見 I10。 |
| I4 | [交接文件範本（每條分支一份）](design/implementation.md#i4-交接文件範本每條分支一份) | 1 | 未驗證 | I1 | P4 | AI | `sync_project.py` 已在 7 個已部署專案實測升級，但 `bootstrap.py update` 實際專案遷移未驗證，見 I7。 |
| I5 | [開場 hook（SessionStart hook）](design/implementation.md#i5-開場-hooksessionstart-hook) | 1、2 | 未驗證 | I4 | P4 | AI | 缺少本機能力的提示屬 I14，未排期。Antigravity 兩平台 D1 探針、CLI 與 App Turbo 開場皆已通過。 |
| I6 | [push 前 hook（pre-push hook）](design/implementation.md#i6-push-前-hookpre-push-hook) | 1、2 | 未驗證 | I4 | P4 | AI | 間接呼叫可能漏判，字串可能誤判。Codex 互動模式實推未驗證。Antigravity CLI（兩平台拒推與放行，Windows 離開 `auto` 放行）與 App Turbo（兩平台獨立拒推與放行）皆已通過。2026-12-23 加的「整批提交都沒有開工標記」（Q144）已隨 `v2026-12-23` 發布；Windows 的 Codex CLI、Antigravity CLI 工具內實推 2027-01-02 各擋下 1 次，Windows 的 Claude Code 與 macOS 三工具未驗證。 |
| I7 | [安裝與更新程式](design/implementation.md#i7-安裝與更新程式) | 1、3、5 | 未達成 | I1、I4 | P3 | AI | 版本例外尚未實作。5／F18b 在實際專案用 `bootstrap.py update` 升級未驗證，不能從 I9 的同步狀態推定。 |
| I8 | [驗證程式](design/implementation.md#i8-驗證程式) | 1、4、5 | 未達成 | I7、I11 | P1 | AI | 各版部署內容的雙平台驗證查 [`docs/deploy-verified.json`](deploy-verified.json)。變異測試範圍見[需求狀態表](status.json) 10／F29。 |
| I9 | [發布與專案清單](design/implementation.md#i9-發布與專案清單) | 4、5 | 通過 | I8 | P1 | AI，發布須授權 | 各版發布紀錄查 [`docs/releases.json`](releases.json)。各專案狀態查[專案清單](../tools/release.py)的 `projects`。 |
| I10 | [結果檢查：handoff-ab 情境與評分器](design/implementation.md#i10-結果檢查handoff-ab-情境與評分器) | 3 | 未驗證 | I2、I3 | P4 | AI，模型實測須批准 | 用量守門在真實超額時是否阻止呼叫仍未驗證。Antigravity 兩平台驗收已於 2026-12-18 結束（見[驗收紀錄](../experiments/handoff-ab/AGY-RESULTS.md)）：macOS CLI 17／17 通過、macOS 與 Windows App Turbo 差異項皆通過（Q128）；Windows CLI 1.5.32／1.6.0 離開 `auto` 唯 `v4-drift` 漏標未驗證，使用者已決定接受為已知限制。macOS 的 CLI `auto`、App Request Review／Auto 與 Windows CLI 預設 `auto` 均會擋 `.git/` 寫入。 |
| I11 | [共用協作文件結構](design/implementation.md#i11-共用協作文件結構) | 1、4 | 未驗證 | I1 | P1 | AI | 期 4 結構核對與期 5 生效清單均已完成；F57 已登記證據並判通過（2026-12-24），部署專案真實模型實跑自檢未驗證。 |
| I12 | [權限委託與能力表](design/implementation.md#i12-權限委託與能力表) | 2、3 | 未達成 | I7 | P4 | AI | 命令寫法與沙箱設定會影響阻擋範圍，尚缺的實測見能力表。Antigravity 四欄 32 格全有判定；F56（Q127 新版）在 macOS 與 Windows App 兩半皆已通過（Windows 上午一格多核准框由 Q135 接受，下午兩格直接停）；Claude Code／Codex 兩平台子代理權限與非互動 SessionEnd 皆已通過。 |
| I13 | [證據表與規則帳](design/implementation.md#i13-證據表與規則帳) | 4、5 | 未達成 | I10 | P2 | AI，對照須批准 | 共用規則 4 對照已於 2026-12-18 裁定於 18／24 格結案，Windows 無 `[facts]` 變體與縮減後條文列為限制；部分外部來源的取得時間未知。 |
| I14 | [想要的項目](design/implementation.md#i14-想要的項目) | 不排期 | 未達成 | — | 未排期 | 待使用者決定 | 尚未實作，不列入退出條件。 |

## 長期未驗證

還沒有證據、但接下來幾棒碰不到的事，從 `HANDOFF.md` 移來，免得每次接棒都要讀。碰到那件事、發布或自檢時才讀。驗過就刪掉那一項，結果寫進它的權威文件；逐條需求的判定仍以[需求狀態表](status.json)為準。

- 新交接與 `v2026-12-24`：新交接每版只對照 3 條、推送被拒只試 1 次、Windows 與 Codex；桌面 App 接棒後真實 `/clear` 再接棒（只在測試裡跑過；CLI 仍會停下）；`tools/f46_parity.py` 修好後整套重跑、真實專案照骨架建 `docs/decisions.md`。
- 自檢沒查的範圍見報告「未驗證範圍」；Q152 的自動換分支：Windows 上真實跑過兩種：從 `main` 換到工作分支（2026-12-25、12-31）、從已併入的分支換回 `main`（2026-12-28、12-31），各兩次；分支跟 `main` 同一個 commit、有未提交的檔等四種 2027-01-02 在 Windows 用腳本各跑過 1 次，真實接棒沒遇過。
- Q144 的新條件：Claude Code 在 Windows（2027-01-02 CLI 登入過期，沒跑到）與 macOS 三個工具的工具內實推（25／F10b 因此改判未驗證），實推要先取得使用者批准；Windows 的 Codex CLI、Antigravity CLI 2027-01-02 各擋下 1 次。
- 新的全域位置 `~/.agents/skills/handoff/`：macOS 與 Windows 的 Codex CLI 已用 `codex debug prompt-input` 核對會列出；2027-01-02 Windows 的 Codex CLI、Antigravity CLI 新對話都讀到新版。Mac 的 Antigravity CLI、兩個桌面 App 未驗證。
- 2026-12-28 補同步的 3 個專案，新版 hook 在真實工具裡的開場與推送前攔截（2027-01-02 在 Windows 用腳本照接線跑過，10 個專案都通過，見 `experiments/handoff-ab/V4-RESULTS.md`「Windows 已部署專案實際執行」）。
- 三工具真實新對話完成建制及明示「讀 handoff skill，走模式 0 建制」。
- 真實新 session 套用只讀交棒。
- `2026-12-18.4` 起的新 hook 在真實工具裡擋下串接推送、放行只提到 push 的提交（只在驗證器的情境裡測過）。
- Q115：Windows 的 Claude Code 在部署專案是否自己走 `handoff.py`（Mac Codex 已用它完成 7 案交棒；Codex CLI、Antigravity CLI 2027-01-02 在 Windows 的範本小專案接棒、提交、交棒各走通 1 次）；Antigravity CLI 在 Mac 2026-12-19 未達成（2／2），2027-01-01 接棒（4／4）、交棒（1／1）都走了，中途提交在 `takeover` 印出指令後也走了（2／2）；2027-01-02 在 Windows 交棒沒更新 `HANDOFF.md`（1／1），程式改成會停下後再測，它沒核對、直接加 `--unchanged` 交棒（1／1），程式再改成「交棒者」沒寫這一棒的工具就停（Q161），之後沒用真實模型重跑；檢查沒過時會不會停下未驗證。
- Q117：Antigravity App 與 Windows 在真實工具裡的開場與 hook 執行（Windows 的升級與 hook 2027-01-02 用腳本在已部署專案跑過、通過；2027-01-02 Codex CLI、Antigravity CLI 在 Windows 各走通一次接棒與交棒；同日由 hook 接棒也各通過 1 次，但 Codex 是略過 hook 審核跑的，使用者自己審核信任後的未驗證）。
- 部署專案由真實模型實跑自檢與覆核；`cua-driver` 鍵鼠寫入；Windows F56 遭拒後 git 沙箱外請求選 Yes；A6。
- Antigravity：Q129／Q132 效果的大規模重複性、花費限制的實際攔截、計數上限後被拒嘗試的費用、PostToolUse、網路遠端、同一工作樹不中斷的完整交接、Mac 其他工作區信任、macOS 的 skill 全文自動載入、D6 未設定的專案檢查。
- 沒在真實情況用過：用量守門真的擋下一次呼叫、`handoff` 推送失敗後重跑；開場 hook 撞 `.lock` 重試只在測試裡造過（Windows 真實 autofetch 未重現）。
- 已部署專案：維運專案的次要主機連線、資料表專案的 `--nas`、`tools/run_checks.py` 與要 `.env` 的 5 個測試、4 個專案 `verify_state.py` 未設定檢查項、另一個專案的 Windows 三項。
- Codex：Windows 可執行的 `workspace-write`（elevated 要 UAC 安裝；unelevated 推本機 bare repo 被 `sh.exe` 擋）下擋不擋 `git push origin main --force`；互動模式實推；已部署專案同步後的推送前攔截。
- 能力表：SessionEnd 互動關閉與閒置逾時；Claude Code、Codex 限制花費的實際攔截。`v4-drift` 在 agy 1.6.0 下的重複性。
- D10-R4 每格一次、Windows 沒測無 `[facts]` 變體；共用規則 4 縮減後的條文沒再跑對照（已列為期 4 退出限制）。
- Codex 認得 self-check 指標檔；兩個專案改過的食譜沒實際用過；handoff-ab 單次結果的可靠性、`test_handoff_faults_repo` 的 `FaultTests` 2 個在 Windows（照設計跳過）；MacBook Pro 與 Codex 真實接棒交棒的效率。
