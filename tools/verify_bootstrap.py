#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""驗證範本（src/kit 與生成的 bootstrap.py）本身還能不能用，本 repo 唯一的驗證腳本。

本 repo 的交接快照、開場 hook 與文件也由這個入口檢查（AGENTS.md 專用規則 7）。

用法（在本 repo 根目錄執行）：
  python -X utf8 tools/verify_bootstrap.py
  python -X utf8 tools/verify_bootstrap.py --staged  # B7：驗提交候選與工作樹一致
  python -X utf8 tools/verify_bootstrap.py --keep   # 保留產生的骨架供人工檢查
  python -X utf8 tools/verify_bootstrap.py --full   # 一定跑完整驗證（變異測試用）
  python -X utf8 tools/verify_bootstrap.py --deployed  # 部署驗證：只驗部署內容在這個平台能不能用（Windows 用，Q94）
  python -X utf8 tools/verify_bootstrap.py --step step_eol  # 只跑一步（verify_mutants.py 用）；沒有 FAIL 也判未驗證
  python -X utf8 tools/verify_bootstrap.py --handoff   # 只查本 repo 的 HANDOFF.md（repo_handoff.py 在 Windows 交棒用）

檢查模組的分工見 ARCHITECTURE.md「檢查與測試」。

檢查項一覽（守什麼、失敗代表什麼；這是唯一的一份清單，增減檢查項時改這裡；
取捨經過看 Git 歷史）：

| 檢查 | 守什麼 | 失敗代表 |
|---|---|---|
| 重生骨架 | 範本清單與 `EXPECTED` 一致 | 有人刪了範本沒發現，或新增範本沒登記 |
| 填佔位符 | 模擬部署後不該有殘留 | 範本用了訪談表沒有的佔位符 |
| `check_system` | 在填好的骨架跑要 exit 0 | 範本裡有死連結或缺日期標頭 |
| 佔位符清單 | `PLACEHOLDER_NAMES` 涵蓋範本真正用到的名字 | 有個洞永遠不會被檢查到，而且沒有跡象 |
| 真實部署形狀 | 專案裡有非 ASCII 檔名時 check_system 仍 exit 0、不崩潰 | 崩潰看起來像環境問題，接手的人會跳過驗證 |
| 跨平台防呆 | 無絕對路徑、有 `python3` 退路 | 換一台機器會靜默失效 |
| AI push 提醒情境 | staged／unstaged 不放行、已提交開工／交棒放行；命令選項、remote、refspec、GUI／script 的已知邊界；恢復舊捷徑的負向測試 | 未提交修改不會隨 push 上傳，不能拿來放行；有限提醒不能冒充發布保證（F06） |
| 工作中標記 | 範本有欄位，且 git-freshness 讀 `origin` 那一份後照原文印出（v3 D12）：別台機器、主題含「無」原文完整、已交棒、欄位重複說有幾列、欄位不存在明講讀不到、工具環境變數不改變輸出；拿掉印出那一行的負向測試 | 下一棒看不到誰握著分支（F4 偵測） |
| `VERSION` 檔 | 與範本版本行一致 | 落後偵測會說謊，落後的專案以為自己最新 |
| 版本落後偵測 | 共用制度版本取自 `AGENTS.md` 開始標記；餵**比本機新**的版本要講落後、餵**比本機舊**的要說「比上游新」、同版與 `BOOTSTRAP_VERSION_CHECK=off` 要閉嘴 | 專案不再自己回報落後（F18 提示） |
| 本 repo 自己的文件 | 用部署後 `check_system.py` 的同一份函式、換上本 repo 的設定查：`.md` 無死連結、`AGENTS.md`／`ARCHITECTURE.md`／`docs/` 有日期標頭、受管檔無已知部署佔位符；`src/kit/`、`bootstrap.py` 另有規則，`archive/docs/` 封存區不讀（v3 Q39）；`AGENTS.md` 的共用制度連到部署後的路徑，讀檔時塗白 | 改檔名或搬段落留下死連結，或把未填的部署欄位帶進公開來源。本 repo 不裝副本卻跑同一份程式，F46 的「保護不低於產物」在文件這一面是構造上成立 |
| 封存原件 | `archive/docs/` 的 v2 決策書 Git blob 不變（只看 index 記的 blob，不開檔）；程式、測試與設定檔不出現它的路徑（`ARCHIVE_READERS` 登記的除外，登記前要使用者同意）；文件檢查不讀封存區但不外溢。引用、改內容、搬走、略過外溢四種反例都要擋，已登記讀取者放行（v3 Q39） | 有程式又開始讀 v2，或封存原件被改、被搬走 |
| 版本更替 | 現行版本取 AGENTS 連到的需求書的檔頭版本行或檔名（兩邊都有時要相同）；`archive/` 以外的檔名、資料夾名與程式識別字不得帶比它舊的版本號，程式不得引用 `archive/` 底下的版本封存資料夾。文件內文的對照與歷史說明、`v2.1.277` 這種工具版本號不算；本檔自己的反例在執行時拼出版本號，換版後不會擋到自己。版本來源 3 種、檔名／識別字／封存引用 4 種反例（v3 Q47） | 新版成為權威後，舊版本名稱的檔案或程式還留在現行區；也就是 v2 的程式留在 main 那種情形（v3 Q46） |
| 版本更替殘留（舊名） | 版本號以外的舊名字（從 `sync_project.py` 的版本更替表與 `RETIRED_NAMES` 讀）不得出現在現行區的檔名、資料夾名、程式字串（註解行不算）與 `source:` 標籤；文件內文點名舊項目、封存區、草稿區、歷史紀錄與 `RESIDUE_HOLDERS` 列的檔放行；路線圖期 5 退出前只列提醒，之後 FAIL；5 種反例、7 種放行、期 5 狀態 3 種 | D16：新版生效時舊名要清掉；只掃版本號會漏掉改名而不帶版本號的檔與欄位（`check_docs.py`、「待續分支」、`PROJECT-BOOTSTRAP.md` 標籤） |
| 範本不引用不部署的東西 | `src/kit/files` 每個範本不得出現需求、實施、決策或查核編號（`F04`、`D12`、`Q27`、`R07`）、「查核報告」「決策書」或範本說明的章節（「見 3.11」「範本第 5 節」）；shell 變數、版本號與狀態碼放行；5 種反例、2 種放行，停用比對後反例不再報出 | 部署專案讀不到這些編號指向的文件，讀到只會卡住（F53、通則 2；使用者 2026-12-08 決定連 hook 與程式註解一起清） |
| 本 repo push 前 hook | `repo-pre-push.sh` 跟範本 3.11 逐位元組相同；三份接線的 PreToolUse 都指向它；接線守門 15 個負向測試（沒接、指向別支、matcher 錯、接回 PostToolUse、SessionStart 指錯、接棒交棒的 hook 少接或接錯地方、腳本不存在）（v3 F10） | 改了 3.11 卻沒重貼，或接線被改掉，本 repo 推 `main` 時沒寫開工標記也不會被擋 |
| 本 repo Codex 規則檔 | `.codex/rules/handoff.rules` 跟範本 3.25 逐位元組相同；2 個負向測試（少一條、檔不存在） | 改了 3.25 卻沒重貼，Codex 在本 repo 擋的跟部署專案不一樣；本 repo 不是同步目標，沒人會發現 |
| Antigravity 接線 | 檢查開場與 push 的事件格式、轉接路徑與 matcher | 錯誤的設定會靜默放行 |
| 本 repo 三份接線 | `.claude/settings.json`、`.codex/hooks.json` 與 `.agents/hooks.json` 都是合法 JSON、`SessionStart` 都指向 `repo-git-check.sh`、`PreToolUse` 都指向 `repo-pre-push.sh`，接棒交棒的 `repo-handoff-turn.sh` 照各工具的約定接（Claude Code 三個事件，Codex、Antigravity 各一個；matcher、參數與時間都要對），其他事件一律拒絕，而且沒被改成指向 `git-freshness.sh`／`pre-push-handoff.sh`／`ag-wrap.sh` | 開場檢查靜默不執行——看起來有防護、實際上沒有。這三個檔是 JSON、塞不進 `source:` 標記，落後偵測看不到它們，這一項是唯一的守門人 |
| sync 拒絕本 repo | `sync_project.py <本 repo 路徑>` 要印出拒絕，**而且預演輸出裡零 `UPDATE`** | 一次手打路徑就把兩份接線改成指向這裡不存在的腳本。只檢查「有印拒絕」的話，一個印了話卻照樣改檔的版本會通過，比沒有這項更糟 |
| 改名寫進回報模板 | A5／B9 各有必填 `session：` 與無改名工具時的回報選項，附負向測試 | 改名漏做卻在 repo 內沒有任何跡象 |
| 續聊狀態與計數 | `AGENTS.md` 共用制度有「`↗` 時收到新訊息先改回 `㊣`」（v3 第 5 節、Q54）；skill 參考檔寫那一條沒講到的情況：只讀續聊不寫 Git、改檔重跑 A、重試不重複計數、舊標題沒次數；附 14 個負向測試 | 已交棒後續聊沒恢復工作中，或計數被重算 |
| 本 repo 的產生區段 | 本 repo `.gitignore`、`.gitattributes` 標記之間跟範本的產生區段逐字相同（用 `sync_project.py` 同一份合併函式算）；區段內改一個字、拿掉標記兩個負向測試 | 改了範本的區段卻沒重貼，本 repo 自己的排除與換行規則跟部署出去的不一樣（2026-12-08） |
| 本 repo 交接狀態 | 必要欄位與章節、≤80 行、骨架版本符合 VERSION、禁止這次已知過期待辦與只改兩欄的入口規則；附負向測試 | 標記清了卻保留已完成待辦，下一棒被迫從聊天重建現況；不保證任意待辦的語意正確，仍需 B6 人工核對 |
| 規則理由連結 | AGENTS.md 與 `.claude/skills/` 的操作食譜每節至少一個、專用規則／例外，以及任何有項目自帶連結的節（不靠節名認，改節名照樣查）每條各一個指向 `docs/rationale.md` 的連結（從各自的位置算相對路徑），連結的段落存在且非空；只有表格列的「按需讀取」索引節免連結，夾帶規則句就照一般章節要求；AGENTS 照「## 大段／### 節」切，只放小節的大段標題不算一節（v3 Q58）；附負向測試 | 理由搬到別的檔之後被悄悄刪掉、新增規則沒有理由、連結指向不存在的段落。只查連結與段落存在，不判斷理由寫得對不對 |
| 規則引用有前綴 | 現行文件、範本與程式註解引用 AGENTS 的規則編號時寫「共用規則 N」或「專用規則 N」（「副本規則 N」是操作食譜自己的清單，放行）；`CHANGELOG.md`、`docs/history.md`、`archive/`、`experiments/` 是經過，不查；3 個負向測試（v3 Q58） | 共用與專用分開編號後，沒有前綴的「規則 N」分不出指哪一份，舊編號也會躲在裡面不被發現 |
| 約束文件歷史配對 | 從 `docs/history.md` 出現起，改了約束文件（路線圖只比「分期與退出條件」、範本說明只比第 2 節；現行檔切不出這一段就 FAIL，免得節名改了比對悄悄失效）或共用制度的 commit，同一個 commit 要改 `docs/history.md`；訊息寫「純文字校正」的列提醒交人核對，沒寫的 FAIL；只換產生區段標記的版本不算；上線前逐筆核對過的列在 `HISTORY_PAIR_REVIEWED`；6 種反例與停用比對的負向測試 | 規範變更由使用者決定、條文與決定同一個 commit（F51）；分兩次提交之後只看得到規則變了、看不到為什麼（使用者 2026-12-08 選定訊息分流） |
| 本 repo 協作文件 | 部署後 `check_system.py` 第 11、13 項的同一份函式查本 repo：必備文件、段落標題、沒列進 `ARCHITECTURE.md` 的文件、`HANDOFF.md` 提到卻不在路線圖項目表的 ID；另查最近改 `docs/history.md` 的 commit 有沒有動舊筆內容（補狀態標記、改連結路徑放行）；4 個負向測試 | 2026-12-13 拿同一組反例比過：部署專案擋得下孤兒文件與不存在的項目 ID，本 repo 擋不到，保護低於產物（F46） |
| 來源例外可見性（F46 部分） | 每輪印出已宣告減項（handoff skill、check_system.py 兩項）；確認來源缺、產物有，並對漏宣告／來源增項／產物缺項跑負向變異 | 減項從驗證輸出中靜默消失；這只驗可見性 |
| 來源／產物交接快照同組情境（F46 部分） | 同一組 13 種合成快照在來源檢查與部署後 `check_system.py` 各跑一次：有效、整份缺失、占用欄缺失／重複、章節缺失、超行數、機器／工具欄正反例、主題含「無」、已交棒前後有空白均須一致；來源檢查遇整份缺失須明確報錯 | 來源少了整份 `HANDOFF.md` 時只拋例外，或產物與來源對相同缺陷給出矛盾結論；實際接手流程仍待驗 |
| 部署後文件檢查情境 | 部署後 `check_system.py` 跑 20 種正反例：根目錄及巢狀文件的缺檔、死連結、程式碼、角括號加 title、片段、日期（含 `ARCHITECTURE.md`）及佔位符；本 repo 用同一份函式查自己，所以同時守來源 | 部署後的文件檢查漏擋或誤報；本 repo 的文件檢查也跟著壞 |
| 部署後文件設定情境 | 10 種專案設定情境：非 Markdown 已知佔位符、未知樣板、專案自訂過期字串、同列歷史文字、連結／佔位符／過期字串路徑豁免，以及留著 `<部署後填>` 只提醒不擋 | 專案改了「專案設定」區塊後檢查失準；任意專案設定與跨工具遵循仍待驗 |
| 來源提交候選一致性（F46 部分） | 來源 `verify_bootstrap.py --staged` 拒絕未暫存或未追蹤檔；完整／部分 stage 與產物 `check_system.py --staged` 跑同組 fixture，並對來源未追蹤檔作負向測試 | 用未提交的工作樹內容證明另一份 staged 內容；只驗提交候選形狀，不代表實際接手流程已驗收 |
| 部署後接手流程情境 | 在部署出去的專案上用本機 bare origin 實跑：遠端占用→陳舊接手阻擋→釋出→A2.5／A5 SHA 變更→本機開工→任務推送→交棒；把 hook 改讀本機快照的負向變異要重現錯誤放行。本 repo 的 hook 是逐字副本，不重跑 | hook 讀錯快照，別台機器的「工作中」被當成已交棒；hook 只提醒，模型遵循未驗 |
| 本 repo 開場 hook | `repo-git-check.sh` 跟範本 3.10 逐位元組相同；多一行與檔案不存在兩個負向測試 | 改了 3.10 卻沒重貼，本 repo 開場印的跟共用制度說的不一樣，或退回會下指示的判讀版 |
| 同步清單涵蓋骨架 | `sync_project.py` 的四份清單加起來要等於 `EXPECTED` | 新增範本沒歸類＝那個檔沒人同步，而且沒有徵兆。2026-10-30 就是這樣查出兩份 hook 接線從來沒被發下去 |
| 同步安全 | F02：骨架只擁有**指向骨架腳本的 handler**（同組的自訂 hook 要保留，matcher 衝突／重複組／異常分組要拒絕，`commandWindows` 要認得）；HANDOFF 的「## 已完成」改名「## 目前進度」。F03：任一項算不出來就零寫入，失敗與不存在的目標要非零退出、不准宣稱最新版 | 同步靜默刪掉專案設定；或失敗一半卻回 exit 0 並宣稱最新版，而落後的專案以為自己同步過了（F02、F03） |
| 同步升級 mode | 替換前複製既存 mode；複製失敗保留原檔；新依賴仍可建立；移除複製的負向變異必須失敗。POSIX 另驗 0755／0640、開場 hook 直接執行、Git 無 mode diff | 新 inode 預設權限會讓更新後的 POSIX hook 無法執行；Windows 通過不代表 POSIX 實測 |
| 結構摘要一致性 | 本 repo 與生成 ARCHITECTURE 寫明 `CLAUDE.md` 用 import；兩個負向測試 | 權威範本已改，結構表格仍教舊寫法 |
| 接線合併 | 餵一份「舊 matcher ＋ 專案自己加的 permissions 與 hook」進去，要換掉舊值、保住專案設定、已一致時不動 | 同步會洗掉專案設定，或落後的專案根本修不好 |
| 跨工具表保鮮期 | 「跨工具與跨平台」那節含 Antigravity 的 hooks、rules、skills 重查頁。「查證日期」不得超過 90 天（`BOOTSTRAP_FRESHNESS=off` 可跳過） | 對外部工具能力的斷言在無聲中過期。這一項只保證有人看過日期，**不保證有人真的重查**——買到的是「必須有意識地決定」。會做成 fail 而不是警告，是因為上一次的對策就是一句警告，而警告沒擋住第二次（Antigravity 的 hooks、Codex 桌面 App 的 hooks，兩次同一種錯） |
| 跨工具過期敘述 | 範本正文、本 repo 結構說明、重生的結構範本與 handoff skill，不得復活 CLI／2.0 測試狀態、Antigravity 接線、skill 入口與 IDE 追查決定的已知舊斷言；附回歸負向測試與範圍測試 | 同一份文件的表改對了，散文卻仍教下一棒照舊事實行動。只檢查已知回歸，不做通用語意判讀、不代替外部查證；表頭的歷史變更記錄與 IDE 未解結果仍保留 |
| Codex Windows 接線 | `commandWindows` 經 Git Bash 啟動器，兩個事件與本 repo 都指向原本那支 `.sh`；三個負向測試 | 真部署的已信任 hook 曾選到 WSL 而 exit 1 |
| Codex Windows 判讀 | 判讀啟動鏈結果的三個函式：改壞一項的輸出要照實報出、正常輸出不誤報；每個平台都跑 | Windows 部署驗證會把壞掉的啟動鏈當成通過 |
| Codex Windows 結束碼 | 實跑 PowerShell → cmd → Git Bash；保留 exit 2，拿掉明確 exit 時必須重現 exit 1 | 只測原生 cmd 會把工具仍放行的版本誤報成功；此項只在 Windows 執行 |
| Codex 接線升級 | 舊專案補齊啟動器與執行規則、保留專案 hook 與 SKILL、預演零寫入、重跑零變更、不替沒有接線的專案補裝 | 只更新 JSON 卻漏掉新依賴會再度靜默失效 |
| Codex Windows 啟動器 | Windows 原生 cmd 實跑中文／空白路徑、不同 cwd、stdin／stdout／stderr／exit 2 與缺少 Git Bash 的情境 | 轉接層若吞掉 exit 2，pre-push 防呆會消失；此項只在 Windows 執行 |
| verify_state 失敗訊號 | 照三種判定：命令非零退出、HTTP 500、200 但回應內容不對是未達成（exit 2）；連不上、缺憑證、未填檢查項是未驗證（exit 1）；兩者並存回 2 並列出未驗證；祕密要遮罩。每個情境都實跑 | 舊版每一種情況都 return 0，畫面印著 `rc7` 而下游拿 exit 0 當服務驗收（F04） |
| 交接快照檢查 | 超過 80 行、章節重複或欄位重複都要 exit 2（刪檔與缺章節在交接快照同組情境）；`--docs-only` 要真的關得掉，跳過的第 7 項算未驗證（exit 1）；程式碼範例、帶 title 與角括號連結不得誤報，但真的死連結仍要抓到 | 第 6 項只在 HANDOFF 出現在輸入清單時才驗，整份刪掉反而回報乾淨；而連結誤報會教人「這支腳本的 FAIL 可以無視」（F08） |
| 專用規則理由連結 | 部署的 `check_system.py` 第 9 項：每條專用規則都連到 `docs/rationale.md` 裡找得到的錨點（`<a id>` 或標題）；範本原樣、標題錨點、續行放行，拿掉連結、錨點打錯、理由檔缺錨點、新規則沒連結、連結在 code 裡、標題改名都 exit 2；停用這項後同一反例不再報出 | 理由放在另一份檔，連結一斷或沒寫，下一棒就看不到規則為什麼存在而繞過它（F6） |
| 專用規則歷史配對 | 部署的 `check_system.py` 第 10 項：改了 `AGENTS.md` 專用規則或例外的 commit 要同時改 `docs/history.md`；8 個情境在暫存 repo 實際 commit（訊息寫「純文字校正」只列提醒、淺層 clone 算未驗證），停用這項後同一反例不再報出 | 規則改了卻沒留下誰、何時、為什麼決定，下一棒分不出是使用者的決定還是 AI 自己改的（F51、F53） |
| 結構核對 | 部署的 `check_system.py` 第 11 項：必備路徑（等於範本說明結構表標「必備」且範本會裝的檔）、各文件段落標題（等於範本的標題，可寫擇一）、條件式文件存在時的段落標題（清單等於結構表標「條件式」的文件，各有十欄規定與最小骨架）、孤兒文件（沒出現在 `ARCHITECTURE.md` 的現行文件；兩層以上的資料夾寫在哪都算，一層的只認查找索引）、專案本體表不存在的路徑；暫存區必備檔、共用摘要與未部署引用，停用後同一反例不再報出 | 找不到的文件跟不存在一樣；寫了卻不存在的路徑會被下一棒照著去找（F53） |
| 操作食譜格式 | 部署的 `check_system.py` 第 12 項：`.claude/skills/` 下 handoff 以外的食譜有 frontmatter 的 `name`、`description`，`name` 等於目錄名、入口不超過 6000 字元、四個段落（入口或同目錄子檔）齊全；`.agents/skills/` 的指標有權威版、`name` 與 `description` 相同、只放權威版連結與一句勿複製、直接改權威版的提醒；正反情境，停用後同一反例不再報出；本 repo 的食譜也照同一份函式查 | 食譜長了沒人讀完；指標跟權威版分岔，照指標做的那一棒就走舊步驟（範本說明第 2 節「專案操作食譜」） |
| 協作文件之間 | 部署的 `check_system.py` 第 13 項（含項目表欄位與重複 ID）與第 8 項的 `CLAUDE.md` 一行：`HANDOFF.md` 提到的項目 ID 都在 `docs/roadmap.md` 項目表、`docs/rationale.md` 專案部分的段落都有 `AGENTS.md` 的規則或 `docs/decisions.md` 的決策連進來、`docs/decisions.md` 每則四欄齊全且理由連得到、`docs/history.md` 舊筆只改了狀態、`CLAUDE.md` 恰好 `@AGENTS.md` 一行；正反情境，停用後同一反例不再報出 | Q65 定的十欄規定裡寫得成機械檢查的部分：HANDOFF 指向不存在的項目、撤銷的規則留下理由、改寫歷史、在 `CLAUDE.md` 塞規則，都沒有別的徵兆 |
| Python 版本下限 | 兩支維護工具與安裝程式的 `MIN_PY` 存在、在檔頭擋下舊版，跟 `pyproject.toml` 的 `requires-python` 同號；README 範本寫出同一個下限；4 個負向測試（2026-11-21 使用者選定全部對齊 3.12） | 下限各處說法不一，有人照比較低的那個去裝，跑到用了新 API 的那一行才炸（F14） |
| 已修正的主張沒復活 | 範本有 skill 入口的工具不得被散文說成沒有 skill、交接 prompt 不得有自己的 A／B 編號且要寫出模式、`verify_state` 不得以憑證為前提、版本標記只有一種定義（一律等於 `VERSION`）、可攜層不得寫成「到哪都成立」；附九個負向測試 | 事實在範本被改對，範本、操作卡與入口文件裡的舊說法照樣部署出去。綁結構不綁禁句，「」裡的引用不算主張（規則的理由不能刪，要留為什麼）；守不了一整段敘述的準確度（F15） |
| 協作狀態契約／Git 異常提示 | 六狀態與步驟契約、21 個負向測試，含 R07 先 stage 再驗證。Git 異常：部署 hook 實跑領先／分岔／fetch 失敗要照實報出、不得建議 rebase，`AGENTS.md` 共用制度要有停止條件；本 repo hook 照舊要求停止；2 個負向測試 | 程序順序矛盾或工具提示教人自行 rebase |
| 核心與實例優先序 | skill／README 宣告一致、override 範圍明確、7 個負向測試；同步對舊實例列版本與 MIGRATE，不改寫 | 不同步的舊協定會推翻新程序（F10） |
| 接力協調邊界 | A2.5／A5 明列協調訊號非鎖、SHA 比對與禁止自動奪權，4 個文字負向測試 | 不宣稱並行互斥；原子 claim 留待另案（F12） |
| skill 拆分 | 六個 skill 檔齊全、同版本、都在 `WHOLE`；入口＋`mode-a.md` ≤6,000 字元；入口 12 條、`mode-a.md` 12 條必備句；其他每檔有字元上限 | 入口指向不存在的檔、同步只寫一半、濃縮時丟了停止條件。不證明模型會去讀模式檔 |
| AGENTS.md 共用制度 | 開始／結束標記成對、35 條必備條件（v3 第 5 節；每條共用規則至少一條，三個 ### 節與 ## 大段標題都在，v3 Q58）、開始標記的版本等於 `VERSION`；負向測試 | 每個 session 都載入的那一層缺了條件，或版本提示失準。只證明文字在，不證明模型照做 |
| 常態入口預算 | 數字從範本說明第 2 節「常態入口預算」照句型讀出（讀不到就 FAIL、不退回寫死的值）；部署後 `check_system.py` 的預算常數與開場 hook 行數上限等於它；本 repo 與部署成果的共用制度、`AGENTS.md` 全檔、`HANDOFF.md` 量行數與位元組，`CLAUDE.md` 量行數；入口沒有金鑰樣式字串。每種超出（含只超位元組不超行數）、標記不見、檔不見、七種金鑰格式各一個反例，另有一個像金鑰的普通字不得誤報（F22、D12） | 入口越長模型越會略讀；只量行數擋不住一行塞很長；數字在兩處各寫一份會悄悄分岔；祕密寫進每個工具都讀的檔。金鑰只認格式明確的幾種，其餘仍靠共用規則 6 |
| 同步補齊模式檔 | 只有單檔的舊專案會補上五個新檔、入口最後寫、不認得的檔列為 EXTRA；1 個負向測試 | 同步後新入口指向不存在的模式檔 |
| 產生的區段與版本更替 | 標記裡被改過整段換回、標記外不動、已是權威版不寫、兩種插入位置、權威版四種壞法與專案壞標記報錯零寫入、同一檔兩個區段各自換、非 Markdown 用 `#` 註解、真的 `AGENTS.md` 共用制度同一條路；版本更替表搬檔保內容、新舊兩份都在列 MIGRATE 不刪、搬檔先於寫檔；2 個負向測試 | 共用內容手寫進專案擁有的部分就再也更新不到（F36、D6）；改名那一版把專案的舊檔留成孤兒，或搬檔把內容弄丟（D16） |
| 同步共用制度 | `AGENTS.md` 沒有共用制度就插在第一個「## 」前、舊版整段換掉、標記外不動、已是權威版不寫、壞標記 FAIL 不寫、舊交接段落、「## 鐵律」與接在結束標記後的編號清單列 MIGRATE、新版「### 專用規則」不列（v3 Q58）、先於 skill 入口寫；2 個負向測試 | 新 skill 指向舊專案 `AGENTS.md` 裡不存在的共用制度（v3 Q34 前置） |
| 同步範圍與前置檢查 | 真 worktree、含 worktrees 普通目錄、已完結 inventory；fresh fetch／upstream 對齊／明確 owner、dirty／占用／整份檔與 check_system 共用程式區客製漂移拒絕且零寫入；批次僅預演，單專案 A5 writer 才能寫入 | 路徑字串不是 worktree 證據，批次同步不能悄悄擴大範圍（F13） |
| 部署生命週期 | 訪談自訂 ignore、本機檢查→首 commit→local bare push→clone，clone 後開場 hook 印出 `[facts]`；`mode-0.md` 0-5 的驗收、提交、發布順序與不整批 `git add`（v3 Q49）；6 個負向測試 | 圍欄外追加規則及發布後才驗收無法保護首 commit |
| 安裝程式由來源生成 | `bootstrap.py` 與 `src/kit`、`installer.py`、`sync_project.py` 的生成結果逐位元組相同；5 個負向測試（手改、改範本／installer／合併函式沒重生、少一個共用函式）。安裝、衝突、更新、CRLF 與兩支 hook 由 `tests/test_bootstrap_repo.py` 在暫存資料夾實跑 | 手改了安裝程式，或改了來源沒重生（v3 Q49） |
| 範本裡的產生副本 | `docs/doc-guide.md` 的共用文件規定等於 kit.md 第 2 節的副本、`ARCHITECTURE.md` 共用結構段是從文件表與機制表產生的短表（且沒有需求編號、範本說明章節號與範本自己的檔名）、Codex 指標檔的 description 取自權威版 frontmatter、部署檔用到的共用名詞在 `docs/glossary.md` 都標了部署；6 個負向測試 | 手抄的副本抄完就各自演進：指標檔的版本標記曾停在 2026-11-13，結構表一旦有兩個家就會分岔（通則 1、4） |
| 範本由來源生成 | `src/kit` 組得出範本全文、每個範本剛好用一次、範本集合等於 `EXPECTED`，而且 `PROJECT-BOOTSTRAP.md` 沒被放回來；7 個負向測試（放回來、多／少範本、指錯、重複、缺結尾換行、範本含收尾圍籬） | 範本全文是範本的第二份副本；2026-11-18 起不提交（v3 Q50），放回來就又多一份會過期的家 |
| 共用檔版本標記 | `src/kit/files` 每個範本的 `source:` 標記都等於 `VERSION`，制度擁有（core、adapter，JSON 接線除外）的檔與 `AGENTS.md` 都有標記；3 個負向測試（hook 標記落後、制度擁有的檔拿掉標記、專案擁有的檔帶舊標記）與 1 個放行對照（JSON 接線沒有標記） | 標記跟版本號不同時，接棒者報不出依循哪一版（F32），也看不出哪份副本落後；2026-12-07 起由 `tools/build_kit.py` 照 `VERSION` 寫入（專用規則 5） |
| 開發骨架 | pyproject 依賴都在 `uv.lock`、外部套件都有 sha256 與授權、最低 Python 3.12、`package = false`；`tools/` 與 `src/project_bootstrap` 的程式除 `DEV_EXTRAS` 列的模組外不 import 鎖檔裡的套件，也不 import 那些模組；import 它們的測試缺套件時 SkipTest；10 個負向測試。不需要 uv，鎖檔是否最新要另跑 `uv lock --check` | 依賴沒鎖或沒審授權；A4 在沒裝 uv 的機器跑不起來 |
| 全域 handoff skill 跟範本同版 | 家目錄 `~/.claude/skills/handoff/`、`~/.agents/skills/handoff/` 的六個檔跟 `src/kit` 範本逐字相同（不只比 `source:` 版本號），舊位置 `~/.codex/skills/`、`~/.gemini/config/skills/` 沒有留著；不同只印「提醒」、不影響結束碼，都沒裝印 skip；6 個負向測試 | 改了範本卻忘了重裝全域副本，沒有專案層 skill 的 session 讀到舊程序（2026-11-18 使用者指定） |
| 完整層的輸入範圍 | `PLAN` 標 `tier='full'` 的步驟，跑的時候沒有讀 `FULL_INPUT_EXEMPT` 的文件；只看得到本行程的 Python 讀檔。不在 `QUICK_TESTS` 的測試讀了，那一個測試算錯誤（`run_tests.py`） | 那份文件改了不會重跑它，之後沿用的是過期的結果 |
| 部署後實跑 | 只在部署驗證出現：`run_tests.DEPLOYED_TESTS` 在暫存資料夾實跑安裝、更新與兩支 hook；完整驗證時這些測試算在「測試套件與需求狀態表」 | 部署內容在這個平台裝不起來、升不上去或 hook 不動作 |
| F29 停用證明 | 每一項檢查要有停用證明：步驟內自己停用再重跑反例（`PLAN` 那一筆的 `proves`，紀錄要寫到「停用」），或 `tools/verify_mutants.json` 有一筆停用它的 mutant（`tools/verify_mutants.py` 實跑，慢，不在這裡跑）；這裡只核對 mutant 的原文在檔裡恰好一次、指到的項目存在、`step` 真的是產生那一項的步驟，列出還沒有證明的項目（提醒） | F29：反例被抓到不證明是那項檢查抓的；停用之後抓不到，才證明報告來自它 |
| 行末與雜項 | 全 LF、JSON 合法、腳本可執行 | Windows 寫出 CRLF、設定檔打錯字 |

Python 版本下限：兩支維護工具、安裝程式與開發環境都是 3.12（MIN_PY），在檔頭就檢查、清楚報錯。
「Python 版本下限」那一項只查各處宣告同號，不掃有沒有用到更新的 API。

兩層（2026-12-10 Q79，AGENTS.md 專用規則 7）：快速驗證每次跑上表查本 repo 現況與範本文字的項目；完整驗證另跑
`PLAN` 標 `tier='full'` 的範本情境、昂貴的反例與全套測試，只在輸入（扣掉 `FULL_INPUT_EXEMPT` 的檔）或環境版本跟本機
任何一次完整驗證通過時都不同、或加 `--full` 時跑。最近幾次通過的紀錄在 `.git/verify-bootstrap-full.json`，只在本機；
留幾次是為了在分支之間切換時不必重跑。

部署驗證（2026-12-14 Q94）：只跑 `PLAN` 標 `deployed=True` 的步驟與 `run_tests.DEPLOYED_TESTS`，每次都真的跑、不沿用，也不寫
完整驗證的本機紀錄；結果由 `tools/deploy_records.py` 記錄。不查本 repo 的文件、同步工具與檢查程式自己的反例，那些只在 macOS 驗。

結束碼：0＝全過；1＝有跳過項（缺 bash 之類）但無失敗，或 `--quick` 時完整驗證需要卻沒跑；2＝有失敗。印「提醒」的項目不影響結束碼。
本工具唯讀本 repo，只在系統暫存區寫檔。
"""
import argparse
import concurrent.futures
import datetime
import hashlib
import io
import json
import multiprocessing
import os
import pathlib
import platform
import shutil
import subprocess
import sys
import tempfile
import typing
from contextlib import contextmanager, redirect_stdout

# 一開始就檢查 Python 版本，避免用到新版 API 才出錯。下限與 pyproject.toml 一致。
MIN_PY = (3, 12)
if sys.version_info < MIN_PY:
    sys.exit('需要 Python %d.%d 以上，本機是 %d.%d——請改用較新的 python'
             % (MIN_PY + sys.version_info[:2]))

if str(pathlib.Path(__file__).resolve().parent) not in sys.path:   # 用檔案路徑載入本檔時（測試），tools/ 不在 sys.path 上
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from verification import deployed, development, documents, hooks, syncing, wording  # noqa: E402
from verification.common import find_bash, GIT_ENV, read_lf, record, results, ROOT, RUN, run  # noqa: E402
from verification.deployed import source_staged_problems, step_check_system, step_fill, step_regenerate  # noqa: E402
from verification.reads import exempt_reads, is_exempt  # noqa: E402
# 本檔沒用到，給從這裡取用的程式：sync_project.py、experiments/handoff-ab/build.py 與 tests/。
from verification.common import PRODUCT_CHECKER, product_checker  # noqa: E402,F401
from verification.deployed import ANSWERS, extract  # noqa: E402,F401
from verification.development import (  # noqa: E402,F401
    DEV_STDLIB_ONLY, dev_layout_problems, step_tests, tests_report_problem,
)
from verification.documents import CONSTRAINT_REGIONS, repo_scanned_files  # noqa: E402,F401


@contextmanager
def background_command(command, cwd):
    """Overlap an isolated read-only process; always reap it, including on errors.

    Files avoid pipe backpressure when a failing suite emits a large traceback.
    This is concurrency within the verifier, not another model invocation.
    """
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        proc = subprocess.Popen(command, cwd=cwd, env=GIT_ENV,
                                stdout=stdout, stderr=stderr)
        def collect():
            code = proc.wait()
            stdout.seek(0)
            stderr.seek(0)
            return subprocess.CompletedProcess(command, code,
                stdout.read().decode('utf-8', errors='replace'),
                stderr.read().decode('utf-8', errors='replace'))
        try:
            yield collect
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait()


# 慢、而且只動自己暫存資料夾的步驟，放到另一個行程跟其餘步驟同時跑（2026-12-10 效率改進 A1）。
# 子行程有自己的 cwd 與 sys.path，不受主行程 pushd 影響；拿到的是骨架的私有副本；
# 輸出與結果在原本的位置照原順序回放，所以報告與結束碼跟依序跑相同。
# 主線排程（2026-12-10，Q78 之後的效率改進）：骨架重生、填寫與 check_system 先在主行程跑；其餘每一步在另一個
# 行程用自己那份骨架與暫存資料夾跑，結果照 PLAN 的順序回放，輸出跟依序跑時逐行相同。要共用狀態的步驟給同一個組名，
# 在同一個行程依序跑、共用同一份骨架與暫存資料夾（step_hook 建的工作區要給後面三步用）。讀 results 的步驟留在主行程。
# 每項檢查的排程與分層都寫在這一筆（2026-12-14）；加檢查只改 PLAN 一處，下面的名單都由它算出來。
# 哪一項有停用證明的 mutant、限定哪個平台，在 tools/verify_mutants.json。
class Step(typing.NamedTuple):
    name: str               # 步驟的函式名
    args: tuple             # 記號：'dest' 自己那份 check_system 之後的骨架、'pre' 填寫後還沒跑 check_system 的骨架、'tmp' 自己的
                            # 暫存資料夾、'work' 同組 step_hook 的回傳、'seen' 主行程填寫的結果、'collect' 測試套件的結果
                            # （測試跟檢查共用行程池）、'misread' 只在完整層的步驟讀了哪些範圍外的文件、
                            # 'produced' 這次每個項目是哪一步產生的
    when: str = None        # 'gate'＝骨架與 check_system 都過才跑、'seen'＝骨架過才跑、None＝一定跑
    group: str = None       # None＝自成一組、'main'＝在主行程回放到那裡時才跑、其他＝同名的在同一個行程依序跑
    tier: str = 'quick'     # 'quick'＝每次都跑、'full'＝只在完整驗證跑。範本程式的情境模擬放 'full'（2026-12-10 Q79），
                            # 結果只隨範本與工具的程式或機器環境而變，所以不能讀 FULL_INPUT_EXEMPT 列的文件
    slow: int = None        # 慢的先送出，免得最後才開跑、拖長總時間；數字小的先（2026-12-10 實測秒數排的）
    deployed: bool = False  # 部署驗證也跑：部署出去的東西在這個平台實際執行的那幾步（Q94）
    proves: tuple = ()      # 步驟自己停用檢查、重跑反例的項目名稱（F29），紀錄裡要寫到「停用」


PLAN = (
    Step('step_placeholder_list', ('dest', 'seen'), when='gate'),
    Step('step_ag_wiring', ('dest',), when='gate', deployed=True),
    Step('step_deploy_shape', ('dest',), when='gate', tier='full', deployed=True),
    Step('step_codex_windows', ('dest', 'tmp'), when='gate', deployed=True),
    Step('step_codex_windows_judges', ()),
    Step('step_wiring_cwd', ('dest', 'tmp'), when='gate', tier='full', deployed=True),
    Step('step_portability', ('dest',), when='gate'),
    Step('step_bash32_multibyte', ('dest',), when='gate'),
    Step('step_hook', ('dest', 'tmp'), when='gate', group='hook', tier='full', slow=2, deployed=True),
    Step('step_busy', ('dest', 'work'), when='gate', group='hook', tier='full', deployed=True),
    Step('step_repo_busy', ('dest',), when='gate'),
    Step('step_version_check', ('work',), when='gate', group='hook', tier='full', deployed=True),
    Step('step_rename_line', ('dest',), when='gate'),
    Step('step_session_resume', ('dest',), when='gate'),
    Step('step_eol', ('dest',)),
    Step('step_self', ()),
    Step('step_archive', ('tmp',)),
    Step('step_version_names', ('tmp',)),
    Step('step_retired_names', ()),
    Step('step_template_references', (), proves=('範本不引用不部署的東西',)),
    Step('step_repo_regions', ()),
    Step('step_repo_handoff', ()),
    Step('step_reason_links', ()),
    Step('step_rule_refs', ()),
    Step('step_requirement_pairs', ()),
    Step('step_repo_history_pairs', (), proves=('約束文件歷史配對',)),
    Step('step_repo_documents', ()),
    Step('step_source_exceptions', ('dest', 'tmp'), when='seen'),
    Step('step_repo_pre_push', ('dest', 'tmp'), when='seen'),
    Step('step_repo_codex_rules', ('dest', 'tmp'), when='seen'),
    Step('step_handoff_parity', ('dest',), when='seen', tier='full', slow=8),
    Step('step_product_documents', ('dest',), when='seen', tier='full', slow=4),
    Step('step_product_document_policy', ('dest',), when='seen', tier='full'),
    Step('step_source_staged_parity', ('dest', 'tmp'), when='seen', tier='full'),
    Step('step_product_handoff_flow', ('dest', 'tmp'), when='seen', tier='full', slow=5),
    Step('step_handoff_refresh', ('dest', 'tmp'), when='seen', proves=('交棒時交接時間更新',)),
    Step('step_sync_coverage', ('dest',)),
    Step('step_sync_self_guard', ()),
    Step('step_sync_safety', ('tmp',), tier='full', slow=3),
    Step('step_misc', ('dest',)),
    Step('step_table_freshness', ()),
    Step('step_tool_prose', ('dest',)),
    Step('step_python_floor', ('dest',)),
    Step('step_claims', ('dest',)),
    Step('step_state_exit', ('dest',), tier='full', slow=10, deployed=True),
    Step('step_snapshot_guard', ('dest',), tier='full', slow=7),
    Step('step_deployed_reason_links', ('dest',), tier='full', proves=('專用規則理由連結',)),
    Step('step_deployed_history_pairs', ('dest',), tier='full', slow=6, proves=('專用規則歷史配對',)),
    Step('step_deployed_structure', ('dest',), tier='full', proves=('結構核對',)),
    Step('step_deployed_recipes', ('dest',), tier='full', slow=9, proves=('操作食譜格式',)),
    Step('step_deployed_documents', ('dest', 'tmp'), tier='full', proves=('協作文件之間',)),
    Step('step_verify_state_unfilled', ('dest',)),
    Step('step_git_freshness', ('dest', 'work'), group='hook', tier='full', deployed=True),
    Step('step_flow_contract', ('dest', 'tmp'), tier='full'),
    Step('step_core_priority', ('dest', 'tmp')),
    Step('step_coordination', ('dest',)),
    Step('step_skill_split', ('dest',)),
    Step('step_shared_rules', ('dest',)),
    Step('step_entry_budget', ('dest', 'tmp')),
    Step('step_sync_skill_parts', ('dest', 'tmp')),
    Step('step_sync_shared_section', ('dest', 'tmp')),
    Step('step_sync_regions', ('dest', 'tmp')),
    Step('step_sync_scope', ('pre', 'tmp'), tier='full', slow=1),
    Step('step_sync_mode', ('dest', 'tmp'), tier='full'),
    Step('step_architecture_summary', ('dest',)),
    Step('step_deployment_lifecycle', ('tmp',), tier='full', deployed=True),
    Step('step_tests', ('collect',), group='main', deployed=True),
    Step('step_dev_layout', (), tier='full'),
    Step('step_kit_source', ()),
    Step('step_generated_copies', ()),
    Step('step_global_skill', ()),
    Step('step_tier_reads', ('misread',), group='main', tier='full'),
    Step('step_disable_proofs', ('produced',), group='main'),
)
# 排在 PLAN 之前、在主行程跑的三步；--step 指到它們時，PLAN 的步驟都不跑。
PRELUDE = ('step_regenerate', 'step_fill', 'step_check_system')
# 步驟函式分放在這些模組；PLAN 寫函式名，step_function 去找。
CHECK_MODULES = (hooks, documents, deployed, wording, syncing, development,)


def step_function(name):
    found = [space[name] for space in (globals(), *map(vars, CHECK_MODULES)) if name in space]
    if not found:
        raise LookupError('PLAN 列的步驟找不到：' + name)
    return found[0]


FULL_ONLY = frozenset(step.name for step in PLAN if step.tier == 'full')
FULL_STAMP = 'verify-bootstrap-full.json'
FULL_STAMPS_KEPT = 8


def single_steps():
    """--step 可以指的步驟。step_disable_proofs 要看其他步驟的結果，單獨跑沒有意義。"""
    return PRELUDE + tuple(step.name for step in PLAN if step.name != 'step_disable_proofs')


def rows_for(rows, name):
    """只跑 name 這一步要留下的排程列 [(序號, 組名, 步驟名, 參數)]：它自己，加上同一組排在它前面的（要用它們留下的狀態）。"""
    target = [row for row in rows if row[2] == name]
    if not target:
        return []
    index, group = target[0][0], target[0][1]
    return [row for row in rows if row[2] == name or (group not in (None, 'main') and row[1] == group and row[0] < index)]


def verify_jobs():
    """同時跑的行程數：預設核心數的一半（不佔滿，至少 2），環境變數 VERIFY_JOBS 可改。
    檢查步驟與測試套件共用這一個行程池，誰先空下來誰接下一件。"""
    raw = os.environ.get('VERIFY_JOBS', '')
    return int(raw) if raw.isdigit() and int(raw) > 0 else max(2, (os.cpu_count() or 2) // 2)


def _run_test_batch(units):
    """在行程池裡跑一批測試：照舊開一個 run_tests.py 子程序（環境與 cwd 跟以前在背景跑時相同），回傳每個單位的結果。"""
    r = run([sys.executable, '-X', 'utf8', str(ROOT / 'tools/run_tests.py'), '--units', json.dumps(units)], cwd=ROOT)
    try:
        parts = json.loads(r.stdout)
        if isinstance(parts, list) and all(isinstance(p, list) and len(p) == 6 for p in parts):
            return parts
    except ValueError:
        pass
    return [[0, 0, 1, 0, False, 'run_tests.py --units %s 沒有產生結果：exit %d\n%s\n%s'
             % (units, r.returncode, r.stdout[-4000:], r.stderr[-4000:])]]


def _run_group(calls, pre, post, root, seen, quiet, staged, full=True):
    """在另一個行程依序跑同一組的步驟；每步的 results 與輸出分開收，回傳 [(PLAN 序號, results, 輸出, 只在完整層的步驟讀了
    哪些範圍外的文件)]。"""
    RUN.quiet, RUN.staged, RUN.full = quiet, staged, full
    root = pathlib.Path(root)
    tmp = root / 'tmp'
    tmp.mkdir(parents=True)
    copies = {}

    def copy(kind, source):
        if kind not in copies:
            target = root / kind
            shutil.copytree(source, target, symlinks=True)
            copies[kind] = target
        return copies[kind]

    work, out = None, []
    for index, name, args in calls:
        values = []
        for arg in args:
            if arg == 'dest':
                values.append(copy('dest', post))
            elif arg == 'pre':
                values.append(copy('pre', pre))
            elif arg == 'tmp':
                values.append(tmp)
            elif arg == 'work':
                values.append(work)
            elif arg == 'seen':
                values.append(seen)
            else:
                raise ValueError('PLAN 參數記號不認得：%s' % arg)
        results.clear()
        text = io.StringIO()
        with redirect_stdout(text), exempt_reads(ROOT) as read:
            value = step_function(name)(*values)
        if name == 'step_hook':
            work = value if isinstance(value, pathlib.Path) else None
        out.append((index, list(results), text.getvalue(), sorted(read) if PLAN[index].tier == 'full' else []))
    return out


def full_inputs_digest(root=ROOT):
    """完整驗證的輸入：追蹤與未追蹤（不含 ignore）的檔，扣掉 FULL_INPUT_EXEMPT；照路徑與內容算雜湊。"""
    listed = run(['git', 'ls-files', '-z', '-c', '-o', '--exclude-standard'], cwd=root)
    if listed.returncode:
        return None
    digest = hashlib.sha256()
    for rel in sorted(set(p for p in listed.stdout.split('\0') if p)):
        if is_exempt(rel):
            continue
        path = root / rel
        if not path.is_file():
            continue
        digest.update(rel.encode('utf-8') + b'\0' + path.read_bytes() + b'\0')
    return digest.hexdigest()


def environment_fingerprint():
    """完整驗證結果會隨它變的本機環境：作業系統、Python、git、bash 的版本。"""
    def first_line(cmd):
        try:
            r = run(cmd)
        except OSError:
            return None
        return (r.stdout or r.stderr).strip().split('\n')[0] if r.returncode == 0 else None
    bash = find_bash()
    return {'os': '%s %s %s' % (platform.system(), platform.release(), platform.machine()),
            'python': sys.version.split()[0], 'git': first_line(['git', '--version']),
            'bash': first_line([bash, '--version']) if bash else None}


def full_stamp_path(root=ROOT):
    r = run(['git', 'rev-parse', '--git-common-dir'], cwd=root)
    if r.returncode:
        return None
    base = pathlib.Path(r.stdout.strip())
    return (base if base.is_absolute() else root / base) / FULL_STAMP


def why_full(stamp, inputs, env):
    """→ 要跑完整驗證的理由，或 None（本機上次完整驗證通過時，輸入與環境都跟現在相同）。"""
    if inputs is None:
        return '算不出輸入雜湊'
    if not isinstance(stamp, dict):
        return '這台機器沒有完整驗證通過的紀錄'
    if stamp.get('inputs') != inputs:
        return '範本或工具的程式跟本機完整驗證通過過的都不同'
    if stamp.get('env') != env:
        changed = sorted(k for k in set(env) | set(stamp.get('env') or {}) if (stamp.get('env') or {}).get(k) != env.get(k))
        return '環境跟上次不同：' + '、'.join(changed)
    return None


def read_stamps(path):
    """本機完整驗證通過的紀錄，舊的在前；讀不懂當成沒有。2026-12-23 以前只存一筆，也認。"""
    try:
        rows = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, AttributeError):
        return []
    return [row for row in (rows if isinstance(rows, list) else [rows]) if isinstance(row, dict)]


def pick_stamp(stamps, inputs, env):
    """輸入與環境都相同的那一筆；沒有就給最近一筆，讓 why_full 說出差在哪。"""
    same = [row for row in stamps if why_full(row, inputs, env) is None]
    return (same or stamps or [None])[-1]


def add_stamp(stamps, row):
    kept = [old for old in stamps if (old.get('inputs'), old.get('env')) != (row['inputs'], row['env'])]
    return (kept + [row])[-FULL_STAMPS_KEPT:]


def run_checks(dest, tmp):
    # 測試套件讀來源 repo、用自己的暫存 fixture；其他步驟只改自己那份骨架，所以可以同時跑。
    _run_checks(dest, tmp, verify_jobs())


def _run_checks(dest, tmp, jobs):
    produced = {}

    def note(name, start):
        for _status, title, _detail in results[start:]:
            produced.setdefault(title, set()).add(name)

    def prelude(name):
        start = len(results)
        value = step_function(name)(dest)
        note(name, start)
        return value
    seen = prelude('step_regenerate') and prelude('step_fill')
    pre = tmp / 'pre-check-system'
    if dest.exists():
        shutil.copytree(dest, pre, symlinks=True)
    else:
        pre.mkdir()
    gate = bool(seen) and prelude('step_check_system')
    allowed = {None: True, 'seen': bool(seen), 'gate': gate}
    steps = [(index, step.group, step.name, step.args) for index, step in enumerate(PLAN)
             if allowed[step.when] and (step.deployed if RUN.deployed else RUN.full or step.tier == 'quick')]
    if RUN.step:
        steps = rows_for(steps, RUN.step)
    groups = {}
    for index, group, name, args in steps:
        if group != 'main':
            groups.setdefault(group or name, []).append((index, name, args))
    pooled = sorted(groups, key=lambda key: min(PLAN[index].slow or len(PLAN) for index, _name, _args in groups[key]))
    import run_tests  # tools/ 在 sys.path 上（本檔就在 tools/）
    # 單跑 step_tests 是要證明它判讀測試報告的那段有用，反例在步驟裡，不必重跑整套測試。
    scope = 'deployed' if RUN.deployed else 'full' if RUN.full and not RUN.step else 'quick'
    paths, needs_uv = run_tests.discover(scope)
    test_batches = run_tests.batches(paths) if scope != 'quick' else [['tests.' + p.stem for p in paths]]
    if RUN.step and RUN.step != 'step_tests':
        test_batches = []
    pool = concurrent.futures.ProcessPoolExecutor(
        max_workers=jobs, mp_context=multiprocessing.get_context('spawn'))
    try:
        futures, test_futures = {}, []
        for number, key in enumerate(pooled):
            if number == 1:  # 最慢的一組先開跑，接著是測試（裡面最久的類別在最前面），再來其餘步驟
                test_futures = [pool.submit(_run_test_batch, batch) for batch in test_batches]
            futures[key] = pool.submit(_run_group, groups[key], str(pre), str(dest),
                                       str(tmp / ('step-%02d' % number)), seen, RUN.quiet, RUN.staged, RUN.full)
        if not test_futures:
            test_futures = [pool.submit(_run_test_batch, batch) for batch in test_batches]
        errors = [] if RUN.deployed else run_tests.registry_errors()

        def collect():
            parts = [part for future in test_futures for part in future.result()]
            report = run_tests.build_report(parts, errors, needs_uv, scope)
            return subprocess.CompletedProcess(['run_tests.py'], 0 if report['passed'] else 1,
                                               json.dumps(report, ensure_ascii=False),
                                               run_tests.problem_output(parts))
        replayed, misread = {}, []
        for index, group, name, args in steps:
            if group == 'main':
                given = {'collect': collect, 'misread': lambda: misread, 'produced': lambda: produced}
                start = len(results)
                step_function(name)(*(given[arg]() for arg in args))
                note(name, start)
                continue
            if index not in replayed:
                for got in futures[group or name].result():
                    replayed[got[0]] = got
            _index, found, text, read = replayed.pop(index)
            misread += ['%s 讀了 %s' % (name, rel) for rel in read]
            sys.stdout.write(text)
            start = len(results)
            results.extend(found)
            note(name, start)
        RUN.full_completed = RUN.full and not RUN.step
    finally:
        pool.shutdown(wait=True, cancel_futures=True)


# F29：每項檢查都要能證明「停用它，它的反例就不再被抓到」。有兩種證明：
# (1) 那一項自己在步驟裡停用檢查重跑反例（列在 PLAN 那一筆的 proves，紀錄裡要寫到「停用」）；
# (2) tools/verify_mutants.json 有一筆停用它的 mutant，由 tools/verify_mutants.py 實跑（慢，不在這裡跑）。
F29_IN_STEP = tuple(title for step in PLAN for title in step.proves)
F29_TITLE = 'F29 停用證明'


def step_tier_reads(misread):
    """只在完整驗證跑的步驟不能讀 FULL_INPUT_EXEMPT 的文件；測試那一半由 run_tests.run_unit 擋。"""
    bad = list(misread)
    with exempt_reads(ROOT) as read:      # 反例：讀範圍外的文件要看得到，讀範圍內的不算
        read_lf(ROOT / 'HANDOFF.md')
        read_lf(ROOT / 'docs/rationale.md')
        read_lf(ROOT / 'VERSION')
    if read != {'HANDOFF.md', 'docs/rationale.md'}:
        bad.append('反例沒判對：讀了 HANDOFF.md、docs/rationale.md、VERSION，偵測到的是 %s' % (sorted(read) or '無'))
    record('FAIL' if bad else 'OK', '完整層的輸入範圍', '；'.join(bad[:5]) if bad else
           '%d 個只在完整驗證跑的步驟都沒讀範圍外的文件（改了那些文件不會重跑它們）；'
           '反例偵測得到。只看得到 Python 在本行程的讀檔，子行程讀的看不到' % (len(FULL_ONLY) - 1))


def step_disable_proofs(produced):
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import verify_mutants
    finally:
        sys.path.pop(0)
    spec = verify_mutants.load()
    titles = [t for _, t, _ in results if t != F29_TITLE]
    details = {t: d for _, t, d in results}
    problems = ['%s：%s 裡的原文出現 %d 次（要恰好 1 次），這一筆要先更新' % (c, f, n)
                for c, f, n in verify_mutants.stale(spec)]
    if not RUN.full:
        # 完整層的項目這次沒跑，項目對照與步驟內停用證明留給完整驗證。
        if problems:
            record('FAIL', F29_TITLE, '；'.join(problems[:5]))
            return False
        record('OK', F29_TITLE, 'verify_mutants.json %d 筆的原文都恰好出現一次；項目對照在完整驗證' % len(spec['mutants']))
        return True
    mutated = {m['check'] for m in spec['mutants']}
    # 只在別的平台跑的項目，這裡的結果沒有它，不算指錯；原文有沒有過期照查。
    here = {m['check'] for m in spec['mutants'] if verify_mutants.runs_here(m)}
    problems += ['verify_mutants.json 指到不存在的項目「%s」' % c for c in sorted(here - set(titles))]
    if not verify_mutants.runs_here({}) or verify_mutants.runs_here({'platform': 'no-such-platform'}):
        problems.append('停用證明的平台標記判錯')
    # 反例：原文不在檔裡、原文出現兩次，都要被當成過期。
    fake = {'mutants': [{'check': 'x', 'file': 'VERSION', 'old': 'no-such-text-in-version', 'new': ''},
                        {'check': 'y', 'file': 'tools/verify_mutants.json', 'old': '"check"', 'new': ''}]}
    if [c for c, _, _ in verify_mutants.stale(fake)] != ['x', 'y']:
        problems.append('過期偵測的反例沒被抓到')
    # 每一筆只跑 step 寫的那一步（2027-01-01）：寫錯就證明不了那一項，所以拿這次真的產生它的步驟核對。
    problems += ['「%s」是 %s 產生的，verify_mutants.json 的 step 卻寫 %s' % row
                 for row in verify_mutants.misplaced(spec, produced)]
    fake = {'mutants': [{'check': 'x', 'step': 'step_b'}, {'check': 'x'}, {'check': 'x', 'step': 'step_a'}]}
    if len(verify_mutants.misplaced(fake, {'x': {'step_a'}})) != 2:
        problems.append('步驟對照的反例沒被抓到')
    for title in F29_IN_STEP:
        if title not in details:
            problems.append('PLAN 的 proves 列了不存在的項目「%s」' % title)
        elif '停用' not in details[title]:
            problems.append('「%s」列為步驟內停用證明，紀錄裡卻沒寫到停用' % title)
    if problems:
        record('FAIL', F29_TITLE, '；'.join(problems[:5]))
        return False
    covered = mutated | set(F29_IN_STEP)
    missing = [t for t in titles if t not in covered]
    summary = '%d 項有停用證明（步驟內 %d 項、verify_mutants.json %d 筆涵蓋 %d 項；實跑用 tools/verify_mutants.py）' % (
        len(titles) - len(missing), len(F29_IN_STEP), len(spec['mutants']), len(mutated))
    elsewhere = len(spec['mutants']) - sum(map(verify_mutants.runs_here, spec['mutants']))
    if elsewhere:
        summary += '；其中 %d 筆只能在別的平台實跑' % elsewhere
    if missing:
        record('NOTE', F29_TITLE, '%s；還沒有的 %d 項：%s' % (summary, len(missing), '、'.join(missing)))
        return True
    record('OK', F29_TITLE, summary)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--quiet', action='store_true',
                    help='只印摘要及 FAIL／SKIP；仍執行全部檢查，結束碼不變')
    ap.add_argument('--staged', action='store_true',
                    help='B7 提交前拒絕未暫存或未追蹤檔，驗證實際 staged 候選')
    ap.add_argument('--keep', action='store_true', help='保留產生的骨架，印出路徑')
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--full', action='store_true', help='一定跑完整驗證（變異測試用）')
    mode.add_argument('--deployed', action='store_true', help='部署驗證：只驗部署內容在這個平台能不能用')
    mode.add_argument('--handoff', action='store_true', help='只查本 repo 的 HANDOFF.md')
    mode.add_argument('--step', choices=single_steps(), metavar='步驟函式名',
                      help='只跑這一步（停用證明用）；沒有 FAIL 也判未驗證，不寫完整驗證的紀錄')
    mode.add_argument('--quick', action='store_true', help='只跑快速驗證；完整驗證需要卻沒跑時判定未驗證')
    args = ap.parse_args()
    RUN.quiet = args.quiet
    RUN.staged = args.staged
    RUN.deployed = args.deployed
    RUN.step = args.step
    results.clear()

    if not (ROOT / 'src/kit/kit.md').exists():
        print('找不到 src/kit/kit.md——請在本 repo 根目錄執行')
        print('判定：未驗證——一項都沒查到')
        return 1

    if args.staged:
        problems = source_staged_problems(ROOT)
        if problems:
            print('[index] 🔴 ' + '；'.join(problems))
            return 2
        print('[index] staged 提交候選與工作樹一致，無未追蹤檔')

    if args.handoff:
        print('[mode] 只查 HANDOFF.md，其他項目沒跑')
        passed = documents.step_repo_handoff()
        print('判定：通過——交接文件檢查，其他項目沒查' if passed else '判定：未達成——交接文件檢查沒過')
        return 0 if passed else 2

    RUN.full_completed = False
    inputs, env = full_inputs_digest(), environment_fingerprint()
    stamp_path = full_stamp_path()
    stamp = pick_stamp(read_stamps(stamp_path) if stamp_path else [], inputs, env)
    reason = '加了 --full' if args.full or args.step else why_full(stamp, inputs, env)
    RUN.full = args.deployed or (reason is not None and not args.quick)
    if args.step:
        print('[mode] 只跑 %s 這一步，不算驗證' % args.step)
    elif args.deployed:
        print('[mode] 部署驗證：只驗部署內容，不查本 repo 的文件與維護工具')
    elif RUN.full:
        print('[mode] 完整驗證：%s' % reason)
    elif reason:
        print('[mode] 快速驗證（--quick）；完整驗證需要卻沒跑：%s' % reason)
    else:
        print('[mode] 快速驗證：範本測試沿用本機 %s 的完整驗證（輸入與環境相同）' % stamp.get('at', '?'))

    tmp = pathlib.Path(tempfile.mkdtemp(prefix='verify-bootstrap-'))
    dest = tmp / 'gen'
    dest.mkdir()
    print(f'重生骨架於 {dest}\n')
    try:
        run_checks(dest, tmp)
    finally:
        if args.keep:
            print(f'\n（--keep）骨架保留在 {dest}')
        else:
            shutil.rmtree(tmp, ignore_errors=True)

    failed = [t for s, t, _ in results if s == 'FAIL']
    skipped = [t for s, t, _ in results if s == 'SKIP']
    noted = [t for s, t, _ in results if s == 'NOTE']
    print()
    if noted:
        print(f'提醒：{len(noted)} 項（不影響結束碼）—— {"、".join(noted)}')
    if failed:
        line = f'判定：未達成——{len(failed)} 項未通過（{"、".join(failed)}）'
        if skipped:
            line += f'；另有 {len(skipped)} 項未驗證（{"、".join(skipped)}）'
        print(line)
        return 2
    if skipped:
        print(f'判定：未驗證——{len(skipped)} 項跳過（{"、".join(skipped)}）')
        return 1
    if args.step:                     # 在寫完整驗證紀錄之前就離開：單步沒有 FAIL 不能被當成驗過
        print('判定：未驗證——只跑了 %s 這一步' % args.step)
        return 1
    if args.deployed:
        print('判定：通過——部署驗證 %d 項全部通過' % len(results))
        return 0
    if not RUN.full and reason:
        print('判定：未驗證——快速驗證 %d 項全部通過，但完整驗證需要卻沒跑（%s）' % (len(results), reason))
        return 1
    if RUN.full:
        if RUN.full_completed and stamp_path and inputs and inputs == full_inputs_digest():
            row = {'inputs': inputs, 'env': env, 'at': datetime.datetime.now().astimezone().strftime('%Y-%m-%d %H:%M %z')}
            stamp_path.write_text(json.dumps(add_stamp(read_stamps(stamp_path), row), ensure_ascii=False),
                                  encoding='utf-8')
        print('判定：通過——範本驗證 %d 項全部通過' % len(results))
        return 0
    print('判定：通過——快速驗證 %d 項全部通過；範本測試沿用本機 %s 的完整驗證（輸入與環境相同）'
          % (len(results), stamp.get('at', '?')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
