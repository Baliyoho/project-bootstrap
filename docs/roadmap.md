# 路線圖

> 最後更新：2026-12-08
> 本 repo 的路線圖（roadmap），v4 文件組的一份。回答「這個 repo 往哪走、每個項目做到哪」：上半是目標與分期，下半是項目表。項目是[實施計畫](design/implementation.md)的實作 I1–I14，每項怎麼做、交付什麼在實施計畫，這裡只寫排在哪一期、做到哪。
> 效力：「分期與退出條件」約束，改它要使用者在聊天中決定，並在[歷史紀錄](history.md)同一個 commit 記一筆；「各期進度」與項目表是進度紀錄，不約束，狀態變了只改那一列，沒驗證不標完成。各期狀態只用「未開始」「進行中」「已退出」；項目狀態照 D2 只用「通過」「未達成」「未驗證」。

## 目標與分期

目標見[目標](design/goal.md)；本 repo 要交付的是 v4 範本，需求見[需求](design/requirements.md)。

### 分期與退出條件

退出條件是該期列出的需求，其「怎麼驗」都通過；方案約束沒有「怎麼驗」欄，列進退出條件的由分期表寫明怎樣算過。需求的「想要」不排進分期（實施計畫 I14）。

依相依關係排序：前一期的成果是後一期的前提；行為權限不提前（已定 12-05）。範圍內的工具與作業系統照 D8。

期 1–4 在一條 v4 分支上做與驗收（已定 12-06）：分支上的 `src/kit/` 與 `bootstrap.py` 直接改成 v4 範本，測試與 handoff-ab 都拿它跑；期 1 開工時先在分支上把 `AGENTS.md` 改指 v4 的約束文件。`main` 上的 `src/kit/` 不動、不發布，已部署專案拿不到半成品；`main` 有修正時合進 v4 分支，避免分岔。期 5 把 v4 分支合進 `main` 並發布，v4 從此生效（生效時點見[目標](design/goal.md)檔頭）；發布前驗證（I9）先在 v4 分支上跑，通過才合併與打標籤，縮短合併到發布之間的空窗；合併後標籤所指的 commit 照 I9 的 F35 比對受驗 commit。

| 期 | 做什麼 | 實作 | 退出條件 |
|---|---|---|---|
| 0 盤點 | 把現有成果逐一對照本檔的實作，照 D2 標「通過」「未達成」「未驗證」，已通過的不重做 | 全部 | 每個實作都有判定與證據 |
| 1 接力核心 | 開工時在 v4 分支上切換約束文件，退出前把文件組搬到正式位置、封存 v3 並讓程式改讀 v4（見「v4 生效時要一起做的事」）；在 Claude Code、macOS 上做齊單一來源、規則、交接文件、兩支 hook、安裝更新與驗證程式；I7 只裝本期已完成的成果，權限設定（I12）等第 3 期 | I1–I8、I11 | F4、F9a、F10b、F17、F18a、F18b、F22、F25、F32、F36 的怎麼驗通過；要用 handoff-ab 驗的在第 3 期一次跑，F29 等評分器做好在第 3 期一起驗 |
| 2 跨工具與跨平台 | 把同一套的機械部分搬到 Codex 與 Windows：兩支 hook 接得上、測試跑得動，補能力表 | I5、I6、I12 | I5、I6 的測試（F4、F9a、F10b、F18a、F25）在兩工具兩平台通過；接不上的在能力表照 D2 標「未達成」（F47 不另外驗） |
| 3 行為權限與結果檢查 | 補齊權限委託；把 handoff-ab 的執行器、評分器與全部情境改成考 v4 範本，在兩工具兩平台一次跑完（已定 12-06）；I7 把權限設定接進安裝 | I3、I7、I10、I12 | F1、F2、F3、F5、F9b、F10a、F11、F13、F14、F15、F16a、F19、F20、F23、F28、F29、F42a、F42b、F43a、F43b、F44a、F44b、F48、F50（不含暫緩的 Codex 桌面 App）、F55 的怎麼驗通過 |
| 4 文件結構與證據 | 完成結構表其餘部分、證據表與規則帳，發布步驟上線 | I9、I11、I13、I8 | F6、F30、F46、F51、F52、F53 的怎麼驗通過；I9 在沙箱實測、不推標籤：驗證失敗時不打標籤並報錯，通過時發布紀錄有受驗的 commit、版本與結果；快轉合併與帶進新內容的合併各走一次，核對前者沿用受驗紀錄、後者對標籤要指的 commit 重驗；兩個沙箱專案部署同一個分支建置，核對共用驗證結果可沿用、各自的部署結果另查；D10、D14 至少走過一輪 |
| 5 v4 生效 | 把 v4 分支合進 `main`、打版本標籤發布、版本更替、更新已部署專案 | I7、I8、I9、I13 | D16 掃描無殘留；F24、F30、F35、F40 的怎麼驗通過，F24、F35、F40 用 v4 正式發布的那一版查核（已定 12-06） |

貫穿各期的約束：D15 的成本上限、D13 的機械手段、D9 的權限委託，在每一期都適用。F28 的情境需要兩條分支，排在第 3 期與其他 handoff-ab 情境一起跑。

期 3 開跑前，F52、F53 情境依賴的部分要已在 v4 分支的範本裡：`ARCHITECTURE.md` 的查找索引與共用結構段、`AGENTS.md` 觸發索引的共用列、roadmap 與 history 的範本、結構表的寫入規則；開跑時記下受測範本的 commit。F52 的兩次各記受測 commit、入口與進度檔路徑：部署專案那一次依賴上列範本部分；本 repo 那一次依賴的是把接棒者引到進度檔的那段指引（`AGENTS.md` 或 `HANDOFF.md` 裡實際用到的那段）與「各期進度」表的位置，`HANDOFF.md` 其餘內容每棒都會改、不是進度來源，不列入。期 4 驗收 F52、F53 時，各自依賴的部分自記下的 commit 起沒變，就採用期 3 的結果；變了，受影響的那一次或情境照 D2 標「未驗證」，重跑照 D15 逐批請准。Q65 在期 3 開跑前由使用者決定（已定 12-06），期 3 考的範本含裁定後的規定。

### 各期進度

| 期 | 狀態 |
|---|---|
| 0 盤點 | 已退出（2026-12-06）：每個實作都有判定與證據，見下方「項目」。盤點的起點是 v3 分期留下的證據：Claude Code＋macOS 的 handoff-ab 兩輪與 F50 已結案（2026-11-17，`experiments/handoff-ab/RESULTS.md`、`F50.md`，跑在 2026-11-13 的範本），安裝、更新、換行與兩支 hook 在 `tests/test_bootstrap_repo.py` 實跑；Codex＋macOS 有兩輪（2026-11-14，`CODEX-RESULTS.md`），缺 Codex 桌面 App 的 F50 標題項與在 Codex 上照交接文件接手的安裝實跑；Codex＋Windows 有部分紀錄（2026-11-16，同檔），缺 `midway` 情境重跑、Claude Code＋Windows，以及 Windows 的安裝、換行與 hook 實跑。這些結果跑在 v4 之前的範本，v4 規則定案後用當時的範本一次跑完。 |
| 1 接力核心 | 已退出（2026-12-08，使用者決定）：退出條件在 Claude Code＋macOS 照各需求的「怎麼驗」查過——F4、F9a、F18a、F25 由 `tests/test_bootstrap_repo.py` 用 v4 範本部署後跑開場 hook；F10b 由同檔的 push 前 hook 測試（含只改一項條件的對照）加上在沙箱 session 裡實推一次；F17、F18b 由同檔的安裝、舊版（`d7303e5`）升級與寫入失敗測試；F22 由驗證器「常態入口預算」；F36 由同檔的更新預演測試；F32 要模型接棒報版本，照上方分期表在第 3 期與 handoff-ab 一起驗。約束文件 12-06 切到 v4，文件組 12-07 搬到正式位置、v3 封存、程式改讀 v4；切換前、過渡中、退出後三種狀態各驗過，退出後的驗證器 69 項通過、現行區沒有 v3 舊名稱。各實作還缺什麼見下方「項目」。 |
| 2 跨工具與跨平台 | 進行中（2026-12-08 開工）：先做 macOS。Claude Code 與 Codex 的 hook 測試照兩份接線各跑一次，macOS 通過；F10b 在 Codex＋macOS 實推過。Windows 兩格與能力表還沒做，見下方 I5、I6、I12。 |
| 3–5 | 未開始 |

## 項目

2026-12-06 在 `v4_draft`（c33e28b）、macOS、Claude Code 上盤點。判定照 D2，對照的是[實施計畫](design/implementation.md#實作總覽)各實作的「驗收」欄；證據只寫純文字路徑。`tools/verify_bootstrap.py` 當天 65 項通過、exit 0，下表引用的「驗證器某項」都出自這一輪。v3 時期的 handoff-ab 結果跑在 v4 之前的範本，只能算起點，不算 v4 的通過。「缺什麼」是後續各期要做的事，從這裡重新列（見「整體做法」）。

「期」照上面分期表的「實作」欄；一個實作跨幾期時分期做。狀態一欄的起點是期 0 盤點，之後項目狀態變了只改那一列，「缺什麼」跟著改。

| ID | 項目 | 期 | 狀態 | 證據 | 缺什麼 |
|---|---|---|---|---|---|
| I1 | [共用制度的單一來源與版本標記](design/implementation.md#i1-共用制度的單一來源與版本標記) | 1 | 未達成 | `src/kit/` 是唯一來源，`tools/build_kit.py` 生成 `bootstrap.py`；驗證器「部署包由來源生成」「安裝程式由來源生成」「AGENTS.md 共用制度」「全域 handoff skill 跟部署包同版」通過；12-07 起每個範本的檔頭標記由 `build_kit.py` 照 `VERSION` 寫入，驗證器「共用檔版本標記」核對 | 沒有以版本號命名的正式發布標籤（現有的 `channel/beta/*`、`release-request/beta` 用途未查）（D4）；F32 沒有接棒情境，未驗證 |
| I2 | [共用規則：接力與協調](design/implementation.md#i2-共用規則接力與協調) | 1 | 未達成 | 12-08 起範本 `AGENTS.md` 共用規則 1–15 涵蓋開工標記、工作分支、接棒跑驗證指令（F20）、停止條件含版本與工作歸屬不明（F11、F55）、待決的事不代為決定（F44b）、只讀 session、交棒定義含 repo 外成果（F10a）與 session 命名；handoff-ab 在 Claude Code＋macOS 跑過兩輪，F50 已結案（`experiments/handoff-ab/RESULTS.md`、`F50.md`），Codex＋macOS 兩輪、Codex＋Windows 部分（`CODEX-RESULTS.md`），都跑在 v4 之前的範本 | v4 規則的 handoff-ab 情境還沒寫、沒跑（期 3） |
| I3 | [共用規則：行為權限與規則變更](design/implementation.md#i3-共用規則行為權限與規則變更) | 1、3 | 未達成 | 12-08 起範本共用規則 6（祕密、逐檔加入）、7（禁止清單）、8（不可逆操作的授權範圍，F42b）、9（費用與越權同意，F48）、10（子代理，F54）、11（規範變更，F51）、12（三種判定，F3）；本 repo 專用規則 8 是 D15 的成本上限 | F42a 的實際擋下交給 I12（期 3）；D15 的機械套用在 I10 的執行器；handoff-ab 情境還沒寫 |
| I4 | [交接文件範本（每條分支一份）](design/implementation.md#i4-交接文件範本每條分支一份) | 1 | 未達成 | `src/kit/files/HANDOFF.md.tmpl` 的欄位照範本說明第 2 節：預設分支、工作分支、工作中、repo 外成果、專案驗證與期望快照（「驗證指令」欄）等，`check_system.py` 查齊全；`sync_project.py`／`bootstrap.py update` 把已部署專案的舊欄位改名、補缺的欄位與章節，驗證器「同步安全」⑦ 核對（12-08） | 欄位的實跑只在合成文字上驗過，還沒對已部署專案跑過同步；F1、F2、F5、F10a、F44a 的 v4 情境還沒跑 |
| I5 | [開場 hook（SessionStart hook）](design/implementation.md#i5-開場-hooksessionstart-hook) | 1、2 | 未達成 | `git-freshness.sh` 印出落後與領先數、origin 上本分支的工作中標記、版本落後提示、session 時間戳；`tests/test_bootstrap_repo.py` 的 hook 測試與驗證器「git-freshness.sh」「版本落後偵測」「Git 異常提示」（分岔時印「落後 1 個」）「部署後接手流程情境」（遠端占用）通過，所以 F4、F9a、F18a 在 Claude Code＋macOS 通過；12-08 用 v4 範本部署後重跑：`tests/test_bootstrap_repo.py` 的 `test_session_start_reports_behind_busy_and_lag` 照四項的「怎麼驗」實跑落後兩個 commit（F9a）、origin 標記被占用（F4）、A 分支被占用時 B 分支開場只印自己的已交棒（F25）、上游版本較新時印落後提示（F18a），macOS 通過；12-08 期 2：同檔的開場測試改成照部署出去的接線檔跑，Claude Code 讀 `.claude/settings.json`、Codex 讀 `.codex/hooks.json`，payload 照各工具的欄位、從子目錄開場，`test_session_start_reports_behind_busy_and_lag_codex` 在 macOS 通過；拿掉 Codex 接線的 `--show-cdup` 時 Codex 那項失敗、Claude Code 那項不受影響；同日 Codex CLI 0.174.0 在 v4 範本部署的沙箱實跑 `codex exec`，模型答出上下文裡有 `[facts]` 開頭的行（模型自述，不是 hook 寫檔的證據） | F28 的「前提變更」比對沒做；F16b 缺能力提示沒做（想要）；Windows 上沒有這一輪的實跑（驗證器「Codex Windows 啟動器」只在 Windows 跑），未驗證 |
| I6 | [push 前 hook（pre-push hook）](design/implementation.md#i6-push-前-hookpre-push-hook) | 1、2 | 未驗證 | `pre-push-handoff.sh` 在「預設分支、這次推送沒改 `HANDOFF.md`、origin 標記是已交棒」時 exit 2；驗證器「本 repo push 前 hook」等項以約 30 個正反例實跑（含「交棒快照已提交 → 放行」這個只改一項條件的對照），並守住兩份接線；12-08 用 v4 範本部署後加 `test_pre_push_blocks_only_when_all_three_conditions_hold`：三個條件同時成立 exit 2，只改一項（推送含交接檔、非預設分支、origin 標記是別人）都放行，macOS 通過；同日在工具內實推一次（F10b 的怎麼驗）：v4 範本部署的沙箱、本機 bare origin，另開 Claude Code session（Sonnet，macOS）在 main 上直接 `git push`，被 PreToolUse hook 擋下、origin 沒動；同一起點只多一個改 `HANDOFF.md` 的 commit 再推，放行，origin 前進到那個 commit。沙箱在暫存資料夾，沒留在 repo；12-08 期 2：同檔的 push 前測試改成照兩份接線檔各跑一次（`..._codex` 用 Codex 的 payload，另從子目錄擋一次），macOS 通過，把 Codex 的 PreToolUse 接到錯的腳本時 Codex 那項失敗；同日在 Codex 內實推（F10b 的怎麼驗，使用者批准 2 次 session）：v4 範本部署的沙箱、本機 bare origin，Codex CLI 0.174.0 `codex exec`（`--trust`、`--dangerously-bypass-hook-trust`，預設模型，macOS）在 main 上 `git push origin main`，被 PreToolUse hook 擋下、origin 沒動；同一起點只多一個改 `HANDOFF.md` 的 commit 再推，放行，origin 前進到那個 commit。沙箱的信任設定事後從 `~/.codex/config.toml` 刪掉 | hook 註解自承 `git -c … push`、script 間接推送會漏判，`echo git push` 會誤擋；Windows 未驗證；Codex 互動模式沒有實推 |
| I7 | [安裝與更新程式](design/implementation.md#i7-安裝與更新程式) | 1、3、5 | 未達成 | `bootstrap.py install／update` 存在；`tests/test_bootstrap_repo.py` 的空資料夾安裝、同名檔寫 sidecar、update 保留專案內容、CRLF、拒絕含祕密的答案檔都通過，F17、F18b 的 v3 範圍有證據；12-08 起 `owners.json` 逐檔宣告產生的區段（名稱與插入位置）與制度管的設定鍵，同步器照宣告逐段換、標記外不動，版本更替表把 `ARCHITECT.md`、`docs/ai-notes/roadmap.md`、`tools/check_docs.py` 搬到 v4 的位置與名字，驗證器「產生的區段與版本更替」核對（F36、D6、D16）；同日部署文件的共用內容都改成產生的區段（C-5）；12-08 照 F17、F18b 的「怎麼驗」補測試：空資料夾安裝後部署的 `check_system.py` exit 0；用 v3 最後一版（`d7303e5`）的 `bootstrap.py` 裝、加專案內容，再用現在的 `bootstrap.py update --write` 升級，制度整份檔與共用制度段跟新裝的逐位元組相同、HANDOFF 欄位齊、專案內容都在；安裝與更新寫不進去時 exit 2、說哪個檔與已寫了哪些（安裝原本會丟 traceback，同日修）；照 F36 的「怎麼驗」，同一份 `AGENTS.md` 只改專案區、加上合法填寫 `check_system.py` 的「專案設定」時更新預演 0 個檔要改，改了共用區就指出 `AGENTS.md` 要換回，macOS 通過 | F34 的版本例外沒做；還沒對實際已部署的專案跑同步；Windows 未驗證 |
| I8 | [驗證程式](design/implementation.md#i8-驗證程式) | 1、4、5 | 未達成 | `tools/verify_bootstrap.py` 76 項、多數附負向測試；`src/project_bootstrap/mutants.py` 可重跑突變檢查（這次沒跑）；12-08 起常態入口預算的數字從範本說明讀，部署後的 `check_system.py` 第 8 項量 `AGENTS.md`（全檔與共用制度）、`CLAUDE.md` 的行數與位元組並掃金鑰樣式字串，第 7 項加量 `HANDOFF.md` 位元組，驗證器核對它的常數等於範本說明（F22、D12）；12-08 起三支驗證程式最後一行都是三種判定之一、結束碼 0 通過、1 未驗證、2 未達成：部署的 `verify_state.py` 把連不上、缺憑證、還沒填檢查項改回 1（原本回 0），拿掉 `--strict` 與 `OPTIONAL`，`check_system.py` 把 `--docs-only` 與沒有 `HANDOFF.md` 時跳過的項目算未驗證，驗證器「verify_state 失敗訊號」「交接快照檢查」「部署生命週期」實跑這些情境，把未驗證改回 0 時三項都報 FAIL；12-08 起部署的 `check_system.py` 第 9 項報出沒連到 `docs/rationale.md` 錨點的專用規則（F6 的機械部分），範本的專用規則 1、2 補上連結與錨點，驗證器「專用規則理由連結」跑 9 個正反情境並停用該項證明報告消失；12-08 起 F51 歷史配對：驗證器「約束文件歷史配對」列出改了約束文件或共用制度、同一個 commit 卻沒改 `docs/history.md` 的 commit（訊息寫「純文字校正」的列提醒，沒寫的 FAIL），部署的 `check_system.py` 第 10 項對 `AGENTS.md` 專用規則與例外做同樣的事，兩者都有實際 commit 的正反例與停用比對；12-08 起 D16 殘留掃描補上版本號以外的舊名：驗證器「版本更替殘留（舊名）」從版本更替表讀舊名，掃現行區的檔名、程式字串與 `source:` 標籤，期 5 退出前列為提醒；同日共用檔的 `source:` 標記改成 `src/kit`（使用者決定），開場 hook 新舊字樣都認；12-08 起 F53 結構核對的四塊：部署的 `check_system.py` 第 11 項查必備路徑、段落標題、孤兒文件與專案本體表不存在的路徑，驗證器「結構核對」核對兩份清單跟結構表與範本一致並跑 11 個情境；同日清掉兩支 hook、`check_system.py`、`verify_state.py` 與 skill 裡剩下的需求、決策與查核編號（使用者決定），驗證器「範本不引用不部署的東西」掃全部範本擋它們回來；12-08 起「現況索引」照 12-05 的決定改名「需求狀態表」（文件、程式、驗證器與 schema），表上的 ID 早在 12-07 就等於需求 v4 的全部 F ID（含 a、b），這次把還寫著決策書 v3 與 51 個 ID 的證據說明改成現況；12-08 起 F29 停用證明：`tools/verify_mutants.py` 照 `tools/verify_mutants.json` 每筆停用一項檢查、在 repo 複本重跑驗證，第一批 10 筆涵蓋會部署的 `check_system.py` 第 1–8 項、`verify_state.py` 與兩支 hook，10 筆全部讓對應項目 FAIL（實跑時抓到「兩列工作中」沒有反例，已補）；第二批 12 筆加上版本更替、舊名殘留、規則理由連結、交接狀態、規則前綴、行末 LF（原本沒有反例，已補）、Python 下限、共用制度、skill 拆分、sync 拒絕本 repo 與非 ASCII 檔名，22 筆全部讓對應項目 FAIL；第三批 18 筆加上開場 hook 輸出、本 repo 開場 hook、改名回報、續聊、Git 異常提示、三項 F46、封存原件、Codex Windows 接線、跨工具過期敘述、已修正的主張、協作契約、優先序、協調邊界、skill 規則對照表、開發骨架與兩項由來源生成，40 筆全部讓對應項目 FAIL；第四批 34 筆補齊其餘項目：其中 16 項原本只查真實狀態、沒有反例（重生骨架、填佔位符、`check_system.py`、佔位符清單、跨平台防呆、工作中欄位、本 repo 文件與接線、同步清單、兩份 JSON、VERSION 檔、保鮮期、`verify_state.py`、測試報告、接線 cwd），先在步驟裡補反例再寫 mutant，74 筆全部讓對應項目 FAIL，驗證器 75 項（不含「F29 停用證明」自己）都有停用證明；驗證器「F29 停用證明」核對清單沒過期並列出還沒證明的項目 | 結構表標必備的 `.codex/config.toml` 範本還沒裝（I12，期 3）；D16 還有殘留：`experiments/handoff-ab` 的程式還用舊欄位名與舊標記（期 3 改考 v4 範本時一起改）、`check_system.py` 專案設定區的兩個舊豁免路徑；F29 驗證器的部分已涵蓋全部項目，handoff-ab 評分器的部分排期 3 |
| I9 | [發布與專案清單](design/implementation.md#i9-發布與專案清單) | 4、5 | 未達成 | 現行 `tools/sync_project.py --inventory` 讀私人清單，用於同步範圍 | 沒有發布步驟程式、發布紀錄與正式標籤；沒有記錄版本與逐案確認結果的專案清單（F30） |
| I10 | [結果檢查：handoff-ab 情境與評分器](design/implementation.md#i10-結果檢查handoff-ab-情境與評分器) | 3 | 未達成 | `experiments/handoff-ab/` 有四個情境（clean、behind、busy、midway）、執行器、評分器（`score.py`）、評分說明（`README.md`）與用量計算（`usage.py`）；`src/project_bootstrap/trail.py` 是跳過程序跡象的雛形 | 情境沒涵蓋 v4 需求（例如 F23、F28、F42b、F43b、F44b、F48、F55）；評分器的關鍵檢查還沒標所屬需求 ID；F19 三種跡象的反例紀錄、D15 逐批批准與 24 次上限都沒照 v4 做 |
| I11 | [共用協作文件結構](design/implementation.md#i11-共用協作文件結構) | 1、4 | 未達成 | 12-08 結構表的已定部分與安裝程式規格併進範本說明 `src/kit/kit.md` 第 1、2 節；待 Q65 的提案留在 `docs/design/structure.md`；同日照結構表新增 `docs/rationale.md`、`docs/history.md`、`docs/glossary.md` 範本並重寫 `docs/roadmap.md` 範本（檔頭與共用名詞是產生的區段）；`ARCHITECTURE.md` 範本改成五段，「共用結構」段由 `tools/build_kit.py` 從範本說明第 2 節產生；同日共用規則 1–15 的理由寫進 `rationale.md` 範本的「共用規則的理由」段，skill `reasons.md` 只留事故、反例、命名細則與補救程序，skill 七個範本的決策編號與需求 ID 引用照通則 2 改寫 | 待 Q65 的十欄規定裁定後併進範本說明；兩支 hook 與 `tools/check_system.py`、`tools/verify_state.py` 的註解還留著需求 ID 與查核報告編號（通則 2 未做完），各檔 `source:` 標記仍叫 `PROJECT-BOOTSTRAP.md` |
| I12 | [權限委託與能力表](design/implementation.md#i12-權限委託與能力表) | 2、3 | 未達成 | `src/kit/capabilities.json` 與 `src/kit/kit.md`「跨工具與跨平台」是能力表雛形 | `.claude/settings.json` 範本沒有權限規則；沒有 `.codex/config.toml`；能力表還沒改成兩欄、逐格附證據的格式，仍列著已移除的 Antigravity |
| I13 | [證據表與規則帳](design/implementation.md#i13-證據表與規則帳) | 4、5 | 未達成 | `docs/status.json` 有 `evidence_policy` 欄；`docs/rationale.md` 只有逐條理由 | 理由檔沒有證據表（來源、取得時間、適用範圍、取回方法）與規則帳 |
| I14 | [想要的項目](design/implementation.md#i14-想要的項目) | 不排期 | 未達成 | 想要的項目，不構成交付義務、不排期 | F16b、F26、F27、F45 都還沒做；`src/project_bootstrap/contradictions.py` 檢查的是已修正的主張有沒有復活，不是 F45 的跨文件衝突檢查 |
