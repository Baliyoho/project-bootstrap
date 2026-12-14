#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""驗證部署包（src/kit 與生成的 bootstrap.py）本身還能不能用，本 repo 唯一的驗證腳本。

改完部署包要重生一次骨架來驗；以前那是一段要人手刻的敘述，常被跳過，所以固化成一個指令
（AGENTS.md 專用規則 7）。本 repo 自己的交接快照、開場 hook 與文件也由它檢查，不另裝 check_system.py。

用法（在本 repo 根目錄執行）：
  python -X utf8 tools/verify_bootstrap.py
  python -X utf8 tools/verify_bootstrap.py --staged  # B7：驗提交候選與工作樹一致
  python -X utf8 tools/verify_bootstrap.py --keep   # 保留產生的骨架供人工檢查
  python -X utf8 tools/verify_bootstrap.py --full   # 一定跑完整驗證（變異測試用）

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
| `VERSION` 檔 | 與部署包版本行一致 | 落後偵測會說謊，落後的專案以為自己最新 |
| 版本落後偵測 | 共用制度版本取自 `AGENTS.md` 開始標記；餵**比本機新**的版本要講落後、餵**比本機舊**的要說「比上游新」、同版與 `BOOTSTRAP_VERSION_CHECK=off` 要閉嘴 | 專案不再自己回報落後（F18 提示） |
| 本 repo 自己的文件 | 用部署後 `check_system.py` 的同一份函式、換上本 repo 的設定查：`.md` 無死連結、`AGENTS.md`／`ARCHITECTURE.md`／`docs/ai-notes/` 有日期標頭、受管檔無已知部署佔位符；`src/kit/`、`bootstrap.py` 另有規則，`archive/docs/` 封存區不讀（v3 Q39）；`AGENTS.md` 的共用制度連到部署後的路徑，讀檔時塗白 | 改檔名或搬段落留下死連結，或把未填的部署欄位帶進公開來源。本 repo 不裝副本卻跑同一份程式，F46 的「保護不低於產物」在文件這一面是構造上成立 |
| 封存原件 | `archive/docs/` 的 v2 決策書 Git blob 不變（只看 index 記的 blob，不開檔）；程式、測試與設定檔不出現它的路徑（`ARCHIVE_READERS` 登記的除外，登記前要使用者同意）；文件檢查不讀封存區但不外溢。引用、改內容、搬走、略過外溢四種反例都要擋，已登記讀取者放行（v3 Q39） | 有程式又開始讀 v2，或封存原件被改、被搬走 |
| 版本更替 | 現行版本取 AGENTS 連到的需求書的檔頭版本行或檔名（兩邊都有時要相同）；`archive/` 以外的檔名、資料夾名與程式識別字不得帶比它舊的版本號，程式不得引用 `archive/` 底下的版本封存資料夾。文件內文的對照與歷史說明、`v2.1.277` 這種工具版本號不算；本檔自己的反例在執行時拼出版本號，換版後不會擋到自己。版本來源 3 種、檔名／識別字／封存引用 4 種反例（v3 Q47） | 新版成為權威後，舊版本名稱的檔案或程式還留在現行區；也就是 v2 的程式留在 main 那種情形（v3 Q46） |
| 版本更替殘留（舊名） | 版本號以外的舊名字（從 `sync_project.py` 的版本更替表與 `RETIRED_NAMES` 讀）不得出現在現行區的檔名、資料夾名、程式字串（註解行不算）與 `source:` 標籤；文件內文點名舊項目、封存區、草稿區、歷史紀錄與 `RESIDUE_HOLDERS` 列的檔放行；路線圖期 5 退出前只列提醒，之後 FAIL；5 種反例、7 種放行、期 5 狀態 3 種 | D16：新版生效時舊名要清掉；只掃版本號會漏掉改名而不帶版本號的檔與欄位（`check_docs.py`、「待續分支」、`PROJECT-BOOTSTRAP.md` 標籤） |
| 範本不引用不部署的東西 | `src/kit/files` 每個範本不得出現需求、實施、決策或查核編號（`F04`、`D12`、`Q27`、`R07`）、「查核報告」「決策書」或範本說明的章節（「見 3.11」「部署包第 5 節」）；shell 變數、版本號與狀態碼放行；5 種反例、2 種放行，停用比對後反例不再報出 | 部署專案讀不到這些編號指向的文件，讀到只會卡住（F53、通則 2；使用者 2026-12-08 決定連 hook 與程式註解一起清） |
| 本 repo push 前 hook | `repo-pre-push.sh` 跟部署包 3.11 逐位元組相同；兩份接線的 PreToolUse 都指向它；接線守門 7 個負向測試（沒接、指向別支、matcher 退回 `Bash`、接回 PostToolUse、SessionStart 指錯、腳本不存在）（v3 F10） | 改了 3.11 卻沒重貼，或接線被改掉，本 repo 推 `main` 時沒寫開工標記也不會被擋 |
| 本 repo Codex 規則檔 | `.codex/rules/handoff.rules` 跟部署包 3.25 逐位元組相同；2 個負向測試（少一條、檔不存在） | 改了 3.25 卻沒重貼，Codex 在本 repo 擋的跟部署專案不一樣；本 repo 不是同步目標，沒人會發現 |
| 本 repo 兩份接線 | `.claude/settings.json` 與 `.codex/hooks.json` 都是合法 JSON、`SessionStart` 都指向 `repo-git-check.sh`、`PreToolUse` 都指向 `repo-pre-push.sh`，其他事件一律拒絕，而且沒被改成指向 `git-freshness.sh`／`pre-push-handoff.sh` | 開場檢查靜默不執行——看起來有防護、實際上沒有。這兩個檔是 JSON、塞不進 `source:` 標記，落後偵測看不到它們，這一項是唯一的守門人 |
| sync 拒絕本 repo | `sync_project.py <本 repo 路徑>` 要印出拒絕，**而且預演輸出裡零 `UPDATE`** | 一次手打路徑就把兩份接線改成指向這裡不存在的腳本。只檢查「有印拒絕」的話，一個印了話卻照樣改檔的版本會通過，比沒有這項更糟 |
| 改名寫進回報模板 | A5／B9 各有必填 `session：` 與無改名工具時的回報選項，附負向測試 | 改名漏做卻在 repo 內沒有任何跡象 |
| 續聊狀態與計數 | `AGENTS.md` 共用制度有「`↗` 時收到新訊息先改回 `㊣`」（v3 第 5 節、Q54）；skill 參考檔保留時間與計數、只讀不寫 Git、改檔重跑 A、成功交棒才累加；附 17 個負向測試 | 已交棒後續聊沒恢復工作中，或計數被重算 |
| 本 repo 的產生區段 | 本 repo `.gitignore`、`.gitattributes` 標記之間跟範本的產生區段逐字相同（用 `sync_project.py` 同一份合併函式算）；區段內改一個字、拿掉標記兩個負向測試 | 改了範本的區段卻沒重貼，本 repo 自己的排除與換行規則跟部署出去的不一樣（2026-12-08） |
| 本 repo 交接狀態 | 必要欄位與章節、≤80 行、骨架版本符合 VERSION、禁止這次已知過期待辦與只改兩欄的入口規則；附負向測試 | 標記清了卻保留已完成待辦，下一棒被迫從聊天重建現況；不保證任意待辦的語意正確，仍需 B6 人工核對 |
| 規則理由連結 | AGENTS.md 與 `.claude/skills/` 的操作食譜每節至少一個、專用規則／副本規則／hook 訊息每條各一個指向 `docs/rationale.md` 的連結（從各自的位置算相對路徑），連結的段落存在且非空；只有表格列的「碰到才讀」索引節免連結，夾帶規則句就照一般章節要求；AGENTS 照「## 大段／### 節」切，只放小節的大段標題不算一節（v3 Q58）；附負向測試 | 理由搬到別的檔之後被悄悄刪掉、新增規則沒有理由、連結指向不存在的段落。只查連結與段落存在，不判斷理由寫得對不對 |
| 規則引用有前綴 | 現行文件、範本與程式註解引用 AGENTS 的規則編號時寫「共用規則 N」或「專用規則 N」（「副本規則 N」是操作食譜自己的清單，放行）；`CHANGELOG.md`、`docs/history.md`、`archive/`、`experiments/` 是經過，不查；3 個負向測試（v3 Q58） | 共用與專用分開編號後，沒有前綴的「規則 N」分不出指哪一份，舊編號也會躲在裡面不被發現 |
| 約束文件歷史配對 | 從 `docs/history.md` 出現起，改了約束文件（路線圖只比「分期與退出條件」、範本說明只比第 2 節）或共用制度的 commit，同一個 commit 要改 `docs/history.md`；訊息寫「純文字校正」的列提醒交人核對，沒寫的 FAIL；只換產生區段標記的版本不算；上線前逐筆核對過的列在 `HISTORY_PAIR_REVIEWED`；6 種反例與停用比對的負向測試 | 規範變更由使用者決定、條文與決定同一個 commit（F51）；分兩次提交之後只看得到規則變了、看不到為什麼（使用者 2026-12-08 選定訊息分流） |
| 本 repo 協作文件 | 部署後 `check_system.py` 第 11、13 項的同一份函式查本 repo：必備文件、段落標題、沒列進 `ARCHITECTURE.md` 的文件、`HANDOFF.md` 提到卻不在路線圖項目表的 ID；另查最近改 `docs/history.md` 的 commit 有沒有動舊筆內容（補狀態標記、改連結路徑放行）；4 個負向測試 | 2026-12-13 拿同一組反例比過：部署專案擋得下孤兒文件與不存在的項目 ID，本 repo 擋不到，保護低於產物（F46） |
| 來源例外可見性（F46 部分） | 每輪印出已宣告減項（handoff skill、check_system.py 兩項）；確認來源缺、產物有，並對漏宣告／來源增項／產物缺項跑負向變異 | 減項從驗證輸出中靜默消失；這只驗可見性 |
| 來源／產物交接快照同組情境（F46 部分） | 同一組 13 種合成快照在來源檢查與部署後 `check_system.py` 各跑一次：有效、整份缺失、占用欄缺失／重複、章節缺失、超行數、機器／工具欄正反例、主題含「無」、已交棒前後有空白均須一致；來源檢查遇整份缺失須明確報錯 | 來源少了整份 `HANDOFF.md` 時只拋例外，或產物與來源對相同缺陷給出矛盾結論；實際接手流程仍待驗 |
| 部署後文件檢查情境 | 部署後 `check_system.py` 跑 20 種正反例：根目錄及巢狀文件的缺檔、死連結、程式碼、角括號加 title、片段、日期（含 `ARCHITECTURE.md`）及佔位符；本 repo 用同一份函式查自己，所以同時守來源 | 部署後的文件檢查漏擋或誤報；本 repo 的文件檢查也跟著壞 |
| 部署後文件設定情境 | 9 種專案設定情境：非 Markdown 已知佔位符、未知樣板、專案自訂過期字串、同列歷史文字與連結／佔位符／過期字串路徑豁免 | 專案改了「專案設定」區塊後檢查失準；任意專案設定與跨工具遵循仍待驗 |
| 來源提交候選一致性（F46 部分） | 來源 `verify_bootstrap.py --staged` 拒絕未暫存或未追蹤檔；完整／部分 stage 與產物 `check_system.py --staged` 跑同組 fixture，並對來源未追蹤檔作負向測試 | 用未提交的工作樹內容證明另一份 staged 內容；只驗提交候選形狀，不代表實際接手流程已驗收 |
| 部署後接手流程情境 | 在部署出去的專案上用本機 bare origin 實跑：遠端占用→陳舊接手阻擋→釋出→A2.5／A5 SHA 變更→本機開工→任務推送→交棒；把 hook 改讀本機快照的負向變異要重現錯誤放行。本 repo 的 hook 是逐字副本，不重跑 | hook 讀錯快照，別台機器的「工作中」被當成已交棒；hook 只提醒，模型遵循未驗 |
| 本 repo 開場 hook | `repo-git-check.sh` 跟部署包 3.10 逐位元組相同；多一行與檔案不存在兩個負向測試 | 改了 3.10 卻沒重貼，本 repo 開場印的跟共用制度說的不一樣，或退回會下指示的判讀版 |
| 同步清單涵蓋骨架 | `sync_project.py` 的四份清單加起來要等於 `EXPECTED` | 新增範本沒歸類＝那個檔沒人同步，而且沒有徵兆。2026-10-30 就是這樣查出兩份 hook 接線從來沒被發下去 |
| 同步安全 | F02：骨架只擁有**指向骨架腳本的 handler**（同組的自訂 hook 要保留，matcher 衝突／重複組／異常分組要拒絕，`commandWindows` 要認得）；HANDOFF 的「## 已完成」改名「## 目前進度」。F03：任一項算不出來就零寫入，失敗與不存在的目標要非零退出、不准宣稱最新版 | 同步靜默刪掉專案設定；或失敗一半卻回 exit 0 並宣稱最新版，而落後的專案以為自己同步過了（F02、F03） |
| 同步升級 mode | 替換前複製既存 mode；複製失敗保留原檔；新依賴仍可建立；移除複製的負向變異必須失敗。POSIX 另驗 0755／0640、開場 hook 直接執行、Git 無 mode diff | 新 inode 預設權限會讓更新後的 POSIX hook 無法執行；Windows 通過不代表 POSIX 實測 |
| 結構摘要一致性 | 本 repo 與生成 ARCHITECTURE 寫明 `CLAUDE.md` 用 import；兩個負向測試 | 權威範本已改，結構表格仍教舊寫法 |
| 接線合併 | 餵一份「舊 matcher ＋ 專案自己加的 permissions 與 hook」進去，要換掉舊值、保住專案設定、已一致時不動 | 同步會洗掉專案設定，或落後的專案根本修不好 |
| 跨工具表保鮮期 | 「跨工具與跨平台」那節的「查證日期」不得超過 90 天（`BOOTSTRAP_FRESHNESS=off` 可跳過） | 對外部工具能力的斷言在無聲中過期。這一項只保證有人看過日期，**不保證有人真的重查**——買到的是「必須有意識地決定」。會做成 fail 而不是警告，是因為上一次的對策就是一句警告，而警告沒擋住第二次（Antigravity 的 hooks、Codex 桌面 App 的 hooks，兩次同一種錯） |
| 跨工具過期敘述 | 部署包正文、本 repo 結構說明、重生的結構範本與 handoff skill，不得復活 CLI／2.0 測試狀態、Antigravity 接線、skill 入口與 IDE 追查決定的已知舊斷言；附回歸負向測試與範圍測試 | 同一份文件的表改對了，散文卻仍教下一棒照舊事實行動。只檢查已知回歸，不做通用語意判讀、不代替外部查證；表頭的歷史變更記錄與 IDE 未解結果仍保留 |
| Codex Windows 接線 | `commandWindows` 經 Git Bash 啟動器，兩個事件與本 repo 都指向原本那支 `.sh`；三個負向測試 | 真部署的已信任 hook 曾選到 WSL 而 exit 1 |
| Codex Windows 結束碼 | 實跑 PowerShell → cmd → Git Bash；保留 exit 2，拿掉明確 exit 時必須重現 exit 1 | 只測原生 cmd 會把工具仍放行的版本誤報成功；此項只在 Windows 執行 |
| Codex 接線升級 | 舊專案補齊啟動器與執行規則、保留專案 hook 與 SKILL、預演零寫入、重跑零變更、不替沒有接線的專案補裝 | 只更新 JSON 卻漏掉新依賴會再度靜默失效 |
| Codex Windows 啟動器 | Windows 原生 cmd 實跑中文／空白路徑、不同 cwd、stdin／stdout／stderr／exit 2 與缺少 Git Bash 的情境 | 轉接層若吞掉 exit 2，pre-push 防呆會消失；此項只在 Windows 執行 |
| verify_state 失敗訊號 | 照三種判定：命令非零退出、HTTP 500、200 但回應內容不對是未達成（exit 2）；連不上、缺憑證、未填檢查項是未驗證（exit 1）；兩者並存回 2 並列出未驗證；祕密要遮罩。每個情境都實跑 | 舊版每一種情況都 return 0，畫面印著 `rc7` 而下游拿 exit 0 當服務驗收（F04） |
| 交接快照檢查 | 超過 80 行、章節重複或欄位重複都要 exit 2（刪檔與缺章節在交接快照同組情境）；`--docs-only` 要真的關得掉，跳過的第 7 項算未驗證（exit 1）；程式碼範例、帶 title 與角括號連結不得誤報，但真的死連結仍要抓到 | 第 6 項只在 HANDOFF 出現在輸入清單時才驗，整份刪掉反而回報乾淨；而連結誤報會教人「這支腳本的 FAIL 可以無視」（F08） |
| 專用規則理由連結 | 部署的 `check_system.py` 第 9 項：每條專用規則都連到 `docs/rationale.md` 裡找得到的錨點（`<a id>` 或標題）；範本原樣、標題錨點、續行放行，拿掉連結、錨點打錯、理由檔缺錨點、新規則沒連結、連結在 code 裡、標題改名都 exit 2；停用這項後同一反例不再報出 | 理由放在另一份檔，連結一斷或沒寫，下一棒就看不到規則為什麼存在而繞過它（F6） |
| 專用規則歷史配對 | 部署的 `check_system.py` 第 10 項：改了 `AGENTS.md` 專用規則或例外的 commit 要同時改 `docs/history.md`；8 個情境在暫存 repo 實際 commit（訊息寫「純文字校正」只列提醒、淺層 clone 算未驗證），停用這項後同一反例不再報出 | 規則改了卻沒留下誰、何時、為什麼決定，下一棒分不出是使用者的決定還是 AI 自己改的（F51、F53） |
| 結構核對 | 部署的 `check_system.py` 第 11 項：必備路徑（等於範本說明結構表標「必備」且範本會裝的檔）、各文件段落標題（等於範本的標題，可寫擇一）、孤兒文件（沒出現在 `ARCHITECTURE.md` 的現行文件；兩層以上的資料夾寫在哪都算，一層的只認查找索引）、專案本體表不存在的路徑；11 個情境，停用後同一反例不再報出 | 找不到的文件跟不存在一樣；寫了卻不存在的路徑會被下一棒照著去找（F53） |
| 操作食譜格式 | 部署的 `check_system.py` 第 12 項：`.claude/skills/` 下 handoff 以外的食譜有 frontmatter 的 `name`、`description`，`name` 等於目錄名、入口不超過 6000 字元、四個段落（入口或同目錄子檔）齊全；`.agents/skills/` 的指標有權威版、`name` 與 `description` 相同、連到權威版、自己不放段落；正反情境，停用後同一反例不再報出；本 repo 的食譜也照同一份函式查 | 食譜長了沒人讀完；指標跟權威版分岔，照指標做的那一棒就走舊步驟（範本說明第 2 節「專案操作食譜」） |
| 協作文件之間 | 部署的 `check_system.py` 第 13 項與第 8 項的 `CLAUDE.md` 一行：`HANDOFF.md` 提到的項目 ID 都在 `docs/roadmap.md` 項目表、`docs/rationale.md` 專案部分的段落都有 `AGENTS.md` 的規則連進來、`docs/history.md` 舊筆只改了狀態、`CLAUDE.md` 恰好 `@AGENTS.md` 一行；正反情境，停用後同一反例不再報出 | Q65 定的十欄規定裡寫得成機械檢查的部分：HANDOFF 指向不存在的項目、撤銷的規則留下理由、改寫歷史、在 `CLAUDE.md` 塞規則，都沒有別的徵兆 |
| Python 版本下限 | 兩支維護工具與安裝程式的 `MIN_PY` 存在、在檔頭擋下舊版，跟 `pyproject.toml` 的 `requires-python` 同號；README 範本寫出同一個下限；4 個負向測試（2026-11-21 使用者選定全部對齊 3.12） | 下限各處說法不一，有人照比較低的那個去裝，跑到用了新 API 的那一行才炸（F14） |
| 已修正的主張沒復活 | 部署包有 skill 入口的工具不得被散文說成沒有 skill、交接 prompt 不得有自己的 A／B 編號且要寫出模式、`verify_state` 不得以憑證為前提、版本標記只有一種定義（一律等於 `VERSION`）、可攜層不得寫成「到哪都成立」；附九個負向測試 | 事實在部署包被改對，範本、操作卡與入口文件裡的舊說法照樣部署出去。綁結構不綁禁句，「」裡的引用不算主張（規則的理由不能刪，要留為什麼）；守不了一整段敘述的準確度（F15） |
| 協作狀態契約／Git 異常提示 | 六狀態與步驟契約、21 個負向測試，含 R07 先 stage 再驗證。Git 異常：部署 hook 實跑領先／分岔／fetch 失敗要照實報出、不得建議 rebase，`AGENTS.md` 共用制度要有停止條件；本 repo hook 照舊要求停止；2 個負向測試 | 程序順序矛盾或工具提示教人自行 rebase |
| 核心與實例優先序 | skill／README 宣告一致、override 範圍明確、7 個負向測試；同步對舊實例列版本與 MIGRATE，不改寫 | 不同步的舊協定會推翻新程序（F10） |
| 接力協調邊界 | A2.5／A5 明列協調訊號非鎖、SHA 比對與禁止自動奪權，4 個文字負向測試 | 不宣稱並行互斥；原子 claim 留待另案（F12） |
| skill 拆分 | 七個 skill 檔齊全、同版本、都在 `WHOLE`；入口＋`mode-a.md` ≤6,000 字元；入口 12 條、`mode-a.md` 12 條必備句；拆分前每一行逐字留存或列入已改寫清單（13 行） | 入口指向不存在的檔、同步只寫一半、濃縮時丟了停止條件或理由。不證明模型會去讀模式檔 |
| AGENTS.md 共用制度 | 開始／結束標記成對、35 條必備條件（v3 第 5 節；每條共用規則至少一條，三個 ### 節與 ## 大段標題都在，v3 Q58）、開始標記的版本等於 `VERSION`；負向測試 | 每個 session 都載入的那一層缺了條件，或版本提示失準。只證明文字在，不證明模型照做 |
| 常態入口預算 | 數字從範本說明第 2 節「常態入口預算」照句型讀出（讀不到就 FAIL、不退回寫死的值）；部署後 `check_system.py` 的預算常數與開場 hook 行數上限等於它；本 repo 與部署成果的共用制度、`AGENTS.md` 全檔、`HANDOFF.md` 量行數與位元組，`CLAUDE.md` 量行數；入口沒有金鑰樣式字串。每種超出（含只超位元組不超行數）、標記不見、檔不見、七種金鑰格式各一個反例，另有一個像金鑰的普通字不得誤報（F22、D12） | 入口越長模型越會略讀；只量行數擋不住一行塞很長；數字在兩處各寫一份會悄悄分岔；祕密寫進每個工具都讀的檔。金鑰只認格式明確的幾種，其餘仍靠共用規則 6 |
| 同步補齊模式檔 | 只有單檔的舊專案會補上五個新檔、入口最後寫、不認得的檔列為 EXTRA；1 個負向測試 | 同步後新入口指向不存在的模式檔 |
| 產生的區段與版本更替 | 標記裡被改過整段換回、標記外不動、已是權威版不寫、兩種插入位置、權威版四種壞法與專案壞標記報錯零寫入、同一檔兩個區段各自換、非 Markdown 用 `#` 註解、真的 `AGENTS.md` 共用制度同一條路；版本更替表搬檔保內容、新舊兩份都在列 MIGRATE 不刪、搬檔先於寫檔；2 個負向測試 | 共用內容手寫進專案擁有的部分就再也更新不到（F36、D6）；改名那一版把專案的舊檔留成孤兒，或搬檔把內容弄丟（D16） |
| 同步共用制度 | `AGENTS.md` 沒有共用制度就插在第一個「## 」前、舊版整段換掉、標記外不動、已是權威版不寫、壞標記 FAIL 不寫、舊交接段落、「## 鐵律」與接在結束標記後的編號清單列 MIGRATE、新版「### 專用規則」不列（v3 Q58）、先於 skill 入口寫；2 個負向測試 | 新 skill 指向舊專案 `AGENTS.md` 裡不存在的共用制度（v3 Q34 前置） |
| 同步範圍與前置檢查 | 真 worktree、含 worktrees 普通目錄、已完結 inventory；fresh fetch／upstream 對齊／明確 owner、dirty／占用／整份檔與 check_system 共用程式區客製漂移拒絕且零寫入；批次僅預演，單專案 A5 writer 才能寫入 | 路徑字串不是 worktree 證據，批次同步不能悄悄擴大範圍（F13） |
| 部署生命週期 | 訪談自訂 ignore、本機檢查→首 commit→local bare push→clone，clone 後開場 hook 印出 `[facts]`；`mode-0.md` 0-5 的驗收、提交、發布順序與不整批 `git add`（v3 Q49）；6 個負向測試 | 圍欄外追加規則及發布後才驗收無法保護首 commit |
| 安裝程式由來源生成 | `bootstrap.py` 與 `src/kit`、`installer.py`、`sync_project.py` 的生成結果逐位元組相同；5 個負向測試（手改、改範本／installer／合併函式沒重生、少一個共用函式）。安裝、衝突、更新、CRLF 與兩支 hook 由 `tests/test_bootstrap_repo.py` 在暫存資料夾實跑 | 手改了安裝程式，或改了來源沒重生（v3 Q49） |
| 範本裡的產生副本 | `ARCHITECTURE.md` 共用結構段等於 kit.md 第 2 節的副本（且沒有需求編號、範本說明章節號與範本自己的檔名）、Codex 指標檔的 description 取自權威版 frontmatter；3 個負向測試 | 手抄的副本抄完就各自演進：指標檔的版本標記曾停在 2026-11-13，結構表一旦有兩個家就會分岔（通則 1、4） |
| 部署包由來源生成 | `src/kit` 組得出部署包全文、每個範本剛好用一次、範本集合等於 `EXPECTED`，而且 `PROJECT-BOOTSTRAP.md` 沒被放回來；7 個負向測試（放回來、多／少範本、指錯、重複、缺結尾換行、範本含收尾圍籬） | 部署包全文是範本的第二份副本；2026-11-18 起不提交（v3 Q50），放回來就又多一份會過期的家 |
| 共用檔版本標記 | `src/kit/files` 每個範本的 `source:` 標記都等於 `VERSION`，制度擁有（core、adapter，JSON 接線除外）的檔與 `AGENTS.md` 都有標記；3 個負向測試（hook 標記落後、制度擁有的檔拿掉標記、專案擁有的檔帶舊標記）與 1 個放行對照（JSON 接線沒有標記） | 標記跟版本號不同時，接棒者報不出依循哪一版（F32），也看不出哪份副本落後；2026-12-07 起由 `tools/build_kit.py` 照 `VERSION` 寫入（專用規則 5） |
| 開發骨架 | pyproject 依賴都在 `uv.lock`、外部套件都有 sha256 與授權、最低 Python 3.12、`package = false`；`tools/` 與 `src/project_bootstrap` 的程式除 `DEV_EXTRAS` 列的模組外不 import 鎖檔裡的套件，也不 import 那些模組；import 它們的測試缺套件時 SkipTest；10 個負向測試。不需要 uv，鎖檔是否最新要另跑 `uv lock --check` | 依賴沒鎖或沒審授權；A4 在沒裝 uv 的機器跑不起來 |
| 全域 handoff skill 跟部署包同版 | 家目錄 `~/.claude/skills/handoff/`、`~/.codex/skills/handoff/` 的七個檔跟 `src/kit` 範本逐字相同（不只比 `source:` 版本號）；不同只印「提醒」、不影響結束碼，兩份都沒裝印 skip；4 個負向測試 | 改了部署包卻忘了重裝全域副本，沒有專案層 skill 的 session 讀到舊程序（2026-11-18 使用者指定） |
| 完整層的輸入範圍 | `PLAN` 標 `tier='full'` 的步驟，跑的時候沒有讀 `FULL_INPUT_EXEMPT` 的文件；只看得到本行程的 Python 讀檔。不在 `QUICK_TESTS` 的測試讀了，那一個測試算錯誤（`run_tests.py`） | 那份文件改了不會重跑它，之後沿用的是過期的結果 |
| F29 停用證明 | 每一項檢查要有停用證明：步驟內自己停用再重跑反例（`PLAN` 那一筆的 `proves`，紀錄要寫到「停用」），或 `tools/verify_mutants.json` 有一筆停用它的 mutant（`tools/verify_mutants.py` 實跑，慢，不在這裡跑）；這裡只核對 mutant 的原文在檔裡恰好一次、指到的項目存在，列出還沒有證明的項目（提醒） | F29：反例被抓到不證明是那項檢查抓的；停用之後抓不到，才證明報告來自它 |
| 行末與雜項 | 全 LF、JSON 合法、腳本可執行 | Windows 寫出 CRLF、設定檔打錯字 |

Python 版本下限：兩支維護工具、安裝程式與開發環境都是 3.12（MIN_PY），在檔頭就檢查、清楚報錯。
「Python 版本下限」那一項只查各處宣告同號，不掃有沒有用到更新的 API。

兩層（2026-12-10 Q79，AGENTS.md 專用規則 7）：快速驗證每次跑上表查本 repo 現況與範本文字的項目；完整驗證另跑
`PLAN` 標 `tier='full'` 的部署包情境、昂貴的反例與全套測試，只在輸入（扣掉 `FULL_INPUT_EXEMPT` 的檔）或環境版本跟本機
上次完整驗證通過時不同、或加 `--full` 時跑。紀錄在 `.git/verify-bootstrap-full.json`，只在本機。

結束碼：0＝全過；1＝有跳過項（缺 bash 之類）但無失敗，或 `--quick` 時完整驗證需要卻沒跑；2＝有失敗。印「提醒」的項目不影響結束碼。
本工具唯讀本 repo，只在系統暫存區寫檔。
"""
import argparse
import atexit
import concurrent.futures
import datetime
import difflib
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import http.server
import importlib.machinery
import importlib.util
import io
import multiprocessing
import platform
import tempfile
import threading
import types
import typing
from contextlib import contextmanager, redirect_stdout, redirect_stderr
from unittest.mock import patch
from datetime import date

# Python 版本下限（查核報告 F14）。在檔頭就擋，訊息要說「版本太舊」：高於下限的 API 不會在
# 啟動時失敗，而是執行到那一行才炸，那種形狀沒人會聯想到版本。跟安裝程式、開發環境同一個下限
# （2026-11-21 使用者選定全部對齊 3.12），由「Python 版本下限」那一項檢查釘住。
MIN_PY = (3, 12)
if sys.version_info < MIN_PY:
    sys.exit('需要 Python %d.%d 以上，本機是 %d.%d——請改用較新的 python'
             % (MIN_PY + sys.version_info[:2]))

if str(pathlib.Path(__file__).resolve().parent) not in sys.path:   # 用檔案路徑載入本檔時（測試），tools/ 不在 sys.path 上
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from verification import deployed, documents, hooks, wording  # noqa: E402
from verification.reads import exempt_reads, is_exempt  # noqa: E402
from verification.common import (  # noqa: E402
    ARCHIVE_DIR, EXPECTED, find_bash, git, GIT_ENV, kit_text, PRODUCT_CHECKER, product_checker, pushd, read_lf,
    record, REPO_SKIP, results, ROOT, RUN, run, SHARED_END, SHARED_START, SKILL_DIR, SKILL_FILES, skill_text,
    tool_env, write_lf,
)
from verification.hooks import (  # noqa: E402
    FACTS_MAX_LINES, facts_output_problems, REPO_PRE_PUSH_HOOK, REPO_START_HOOK, REPO_WIRING,
    repo_wiring_problems,
)
from verification.documents import (  # noqa: E402
    CONSTRAINT_REGIONS, REPO_HANDOFF_HEADINGS, repo_handoff_problems, repo_scanned_files,
)
from verification.deployed import (  # noqa: E402
    ANSWERS, extract, source_staged_problems, step_check_system, step_fill, step_regenerate,
)
# 部署包全文不再是檔案（v3 Q50，見 kit_text）；KIT 只剩一個名字，用來擋有人把 PROJECT-BOOTSTRAP.md 放回來。
KIT = ROOT / 'PROJECT-BOOTSTRAP.md'


def portability_problems(files):
    """files 是 (相對路徑, 內容) 清單；回傳「路徑:行號  問題  原文」清單。"""
    abs_re = re.compile(r'[A-Za-z]:[\\/]Users[\\/]|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/')
    py_re = re.compile(r'(?<![a-zA-Z0-9_./-])python(?!3)(?![a-zA-Z0-9_])')
    bad = []
    for rel, text in files:
        # 判準是「整份檔案有沒有交代退路」，不是每一行都得重述——逐行要求會逼出
        # 一堆複述噪音，而讀者是整份讀的。檔內任何一處提到 python3 就算交代過了。
        told = 'python3' in text
        for n, line in enumerate(text.split('\n'), 1):
            if abs_re.search(line):
                bad.append(f'{rel}:{n}  絕對路徑  {line.strip()[:60]}')
            if not told and py_re.search(line):
                bad.append(f'{rel}:{n}  用了 python 但整份沒交代 python3 退路  {line.strip()[:60]}')
    return bad


def step_portability(dest):
    """跨平台／跨工具的靜默失效防呆。

    這兩類問題的共通點是「在原機器上完全正常，換一台才壞，而且壞得無聲無息」：
      - 絕對路徑：曾經真的發生——某專案的 .codex/hooks.json 寫死了
        C:\\Users\\<某人>\\Desktop\\<專案>\\...，那台機器一切正常，Mac 上 hook 直接不執行。
      - 硬寫 `python`：macOS／Linux 常常只有 python3，`python` 不存在。文件裡寫死
        `python xxx.py` 的那一行，換平台就是一句跑不動的指令。
    """
    files = [(f.relative_to(dest).as_posix(), f.read_text(encoding='utf-8'))
             for f in sorted(dest.rglob('*')) if f.is_file() and '.git' not in f.parts]
    bad = portability_problems(files)
    # 反例：絕對路徑、沒交代退路的 python 都要抓到，交代過 python3 的不算（F29：骨架乾淨時這項本來沒有東西可抓）。
    probes = [('a.md', 'C:\\Users\\someone\\proj\\x'), ('b.md', 'run: python x.py'),
              ('c.md', 'python x.py（沒有就用 python3）')]
    if [p.split(':')[0] for p in portability_problems(probes)] != ['a.md', 'b.md']:
        bad.append('反例沒照預期：絕對路徑與沒交代退路的 python 要抓到，交代過 python3 的不算')
    if bad:
        record('FAIL', '跨平台防呆', f'{len(bad)} 處：\n           ' + '\n           '.join(bad[:8]))
        return False
    record('OK', '跨平台防呆', '無絕對路徑、無缺 python3 退路的 python 呼叫')
    return True


def step_sync_self_guard():
    """`sync_project.py <本 repo 路徑>` 必須拒絕，而且預演輸出裡一個 `UPDATE` 都沒有。

    本 repo 的兩份接線跟 `WIRING` 清單同名、指的卻是自己的 hook；被同步一次就改成指向
    不存在的 `git-freshness.sh`，開場檢查靜默失效（2026-11-01 實測手打路徑會印出兩個 `UPDATE`）。
    只查有印出拒絕不夠：「印了話卻照樣改檔」的版本也會過。
    """
    out = run([sys.executable, '-X', 'utf8', 'tools/sync_project.py', str(ROOT)],
              cwd=ROOT).stdout
    refused, untouched = '不是同步目標' in out, 'UPDATE' not in out
    if not (refused and untouched):
        record('FAIL', 'sync 拒絕本 repo',
               '%s%s' % ('' if refused else '沒印出拒絕；',
                         '' if untouched else '預演仍要改檔（UPDATE）')
               + chr(10) + '           輸出：' + out.strip()[:200])
        return False
    record('OK', 'sync 拒絕本 repo', '手打本 repo 路徑→拒絕，預演零 UPDATE')
    return True


def fixture_origin(project, claim=False):
    """本機 bare remote，讓同步測試遵守真實 A1／A5 前提。"""
    def must(args):
        r = git(args, project)
        if r.returncode:
            raise RuntimeError('fixture origin: ' + r.stderr)
    remote = project.parent / (project.name + '-origin.git')
    must(['init', '--bare', '-q', str(remote)])
    must(['remote', 'add', 'origin', str(remote)])
    must(['push', '-qu', 'origin', 'HEAD'])
    owner = '`fixture-machine` ／ `Codex CLI` ／ `fixture-session`，2026-11-03 開工'
    if claim:
        write_lf(project / 'HANDOFF.md', '- **工作中**：' + owner + '\n')
        must(['add', 'HANDOFF.md'])
        must(['commit', '-qm', 'A5 claim'])
        must(['push', '-q', 'origin', 'HEAD'])
    return owner


def wiring_preservation_problems(sp):
    """R01／R02：保存內容與觸發條件，不能只靠成功退出推定。"""
    own = {'type': 'command', 'command': 'bash .claude/hooks/pre-push-handoff.sh'}
    auth_group = {'matcher': 'Bash|PowerShell', 'hooks': [dict(own, timeout=30)]}
    auth = json.dumps({'hooks': {'PreToolUse': [auth_group]}})
    bad = []
    commands = [
        'python audit_hook.py --watch git-freshness.sh',
        'echo pre-push-handoff.sh',
        'bash project/pre-push-handoff.sh',
        own['command'] + ' && echo project-audit',
    ]
    for field in ('command', 'commandWindows'):
        for command in commands:
            custom = {'type': 'command', field: command}
            group = dict(auth_group, hooks=[own, custom])
            cur = json.dumps({'hooks': {'PreToolUse': [group]}})
            new, _, err = sp.merge_wiring(auth, cur)
            if not err or new is not None or sp.handler_scripts(custom):
                bad.append('R01 未拒絕不明命令：' + field + ' ' + command)
    # 任一命令欄不明，就不能認領整個雙平台 handler。
    mixed = dict(own, commandWindows='echo pre-push-handoff.sh')
    if sp.handler_scripts(mixed):
        bad.append('R01 雙平台命令只認得一欄仍被認領')
    for matcher in (None, '', '*', 'Bash', 'Bash|PowerShell'):
        group = {'hooks': [own, {'type': 'command', 'command': 'echo all-tools-audit'}]}
        if matcher is not None:
            group['matcher'] = matcher
        cur = json.dumps({'hooks': {'PreToolUse': [group]}})
        new, _, err = sp.merge_wiring(auth, cur)
        if matcher != 'Bash|PowerShell':
            if not err or new is not None:
                bad.append('R02 matcher 語意被改：' + repr(matcher))
        elif err or not new or json.loads(new)['hooks']['PreToolUse'][0]['hooks'][-1] != group['hooks'][-1]:
            bad.append('R02 一致 matcher 的自訂 handler 沒保留')
    for side in ('current', 'authority'):
        cur_group = dict(auth_group, hooks=[own, {'type': 'command', 'command': 'echo custom'}])
        ag = dict(auth_group)
        (cur_group if side == 'current' else ag)['extra-setting'] = True
        if not sp.merge_wiring(json.dumps({'hooks': {'PreToolUse': [ag]}}),
                               json.dumps({'hooks': {'PreToolUse': [cur_group]}}))[2]:
            bad.append('R02 組層欄位變動未拒絕：' + side)
    return bad


def step_sync_safety(tmp):
    """同步器的資料保全與失敗訊號（查核報告 F02／F03）。

    F02：骨架擁有的是指向骨架腳本的 handler，不是整組；專案加在同一組的 hook 要保留。
    F03：先算完、驗完才寫；任一檔算不出來就零寫入，任何目標沒完成就非零退出。
    """
    import sync_project as sp
    bad = wiring_preservation_problems(sp)
    # 負向測試恢復兩種舊判準；同一套行為斷言必須能抓到缺口。
    import types
    source = read_lf(ROOT / 'tools/sync_project.py')
    start = source.index('def handler_scripts(')
    end = source.index('\n\ndef scripts_in(', start)
    old_handler = '''def handler_scripts(handler):
    cmd = '%s %s' % (handler.get('command', ''), handler.get('commandWindows', ''))
    return frozenset(s for s in OWNED_SCRIPTS if s in cmd)
'''
    mutants = [source[:start] + old_handler + source[end:],
               source.replace('if meta_now.get(k) != meta_auth.get(k)',
                              'if k in meta_now and k in meta_auth and meta_now[k] != meta_auth[k]')]
    for i, text in enumerate(mutants):
        mutant = types.ModuleType('sync_mutant')
        mutant.__file__ = str(ROOT / 'tools/sync_project.py')
        exec(compile(text, mutant.__file__, 'exec'), mutant.__dict__)
        if not wiring_preservation_problems(mutant):
            bad.append('R01／R02 負向測試沒抓到舊判準 ' + str(i))

    def J(o):
        return json.dumps(o, ensure_ascii=False, indent=2)

    own = {'type': 'command', 'command': 'bash .claude/hooks/pre-push-handoff.sh'}
    mine = {'type': 'command', 'command': 'echo project-own'}
    auth = J({'hooks': {'PreToolUse': [{'matcher': 'Bash|PowerShell',
                                        'hooks': [dict(own, timeout=30)]}]}})

    # ① 同一組裡有專案自己的 handler，而骨架 handler 要更新 → 兩者都要在
    cur = J({'hooks': {'PreToolUse': [{'matcher': 'Bash|PowerShell',
                                       'hooks': [dict(own, timeout=10), mine]}]}})
    new, _, err = sp.merge_wiring(auth, cur)
    if err or new is None:
        bad.append('同組自訂 hook：%s' % (err or '沒認出骨架 handler 要更新'))
    else:
        hs = json.loads(new)['hooks']['PreToolUse'][0]['hooks']
        if not any(h.get('command') == 'echo project-own' for h in hs):
            bad.append('同組自訂 hook 被刪掉了（F02 的原始缺陷）')
        if not any(h.get('timeout') == 30 for h in hs):
            bad.append('同組的骨架 handler 沒更新成權威版')

    # ② 同一組裡有專案 handler，而權威版要改這一組的 matcher → 拒絕並說出新舊值，
    #    不要靜默把專案那個 handler 的觸發條件一起換掉
    stale = J({'hooks': {'PreToolUse': [{'matcher': 'Bash',
                                         'hooks': [dict(own, timeout=30), mine]}]}})
    new, _, err = sp.merge_wiring(auth, stale)
    if not err or new is not None:
        bad.append('matcher 衝突沒被拒絕——專案 handler 的觸發條件會被悄悄換掉')
    elif 'Bash|PowerShell' not in err or 'matcher' not in err:
        bad.append('matcher 衝突的訊息沒說出要改什麼（看不出該怎麼手動處理）')

    # ③ 專案有兩組都指向同一支骨架腳本 → 不敢猜要更新哪一組
    dup = J({'hooks': {'PreToolUse': [{'matcher': 'Bash', 'hooks': [own]},
                                      {'matcher': 'Bash', 'hooks': [own]}]}})
    if sp.merge_wiring(auth, dup)[2] is None:
        bad.append('重複的骨架組沒被拒絕')

    # ④ 分組方式跟權威版不同（兩支腳本擠在一組）→ 拒絕，不要在後面另外補一組，
    #    否則同一支腳本掛兩次：開場印兩遍、防呆跑兩次
    other = {'type': 'command', 'command': 'bash .claude/hooks/git-freshness.sh'}
    lumped = J({'hooks': {'PreToolUse': [{'matcher': 'Bash', 'hooks': [own, other]}]}})
    merged, _, err = sp.merge_wiring(auth, lumped)
    if err is None:
        hs = json.loads(merged)['hooks']['PreToolUse'] if merged else []
        n = sum('pre-push-handoff.sh' in h.get('command', '')
                for g in hs for h in g.get('hooks', []))
        bad.append('分組方式不同卻照樣合併了（骨架腳本出現 %d 次）' % n)

    # ⑤ 只有 commandWindows 的 handler 也要算成骨架的（Codex 的 Windows 接線就是這形狀）
    if 'pre-push-handoff.sh' not in sp.handler_scripts(
            {'type': 'command', 'commandWindows':
             'cmd /d /c "$((git rev-parse --show-cdup) -replace \'/\',\'\\\').claude\\hooks\\codex-hook.cmd" pre-push-handoff.sh; exit $LASTEXITCODE'}):
        bad.append('只有 commandWindows 的 handler 沒被認成骨架的')

    # ⑥ HANDOFF 舊節名「## 已完成」改名「## 目前進度」：註記保留、內文不動、新名不動
    for before, after in (
        ('## 已完成\n\n- 已完成的事\n', '## 目前進度\n\n- 已完成的事\n'),
        ('## 已完成（2026-11-01）\n- x\n', '## 目前進度（2026-11-01）\n- x\n'),
        ('## 目前進度\n\n- 已完成\n', None),
    ):
        if sp.ensure_progress_heading(before) != after:
            bad.append('「## 已完成」改名結果不對：%r' % before[:24])

    # ⑦ v4 交接欄位（2026-12-08 期 1 B-3）：舊欄位名改名、補「驗證指令」與「## repo 外成果」，內容不動
    old = ('## Git 狀態\n\n- Repo：`o/r`；權威分支：`main`。\n- **待續分支**：無。\n- **工作中**：無（已交棒）\n\n'
           '## 地雷與注意事項\n\n- 無。\n\n## 服務查證與期望快照\n\n`python3 tools/verify_state.py --strict`\nok=1\n\n'
           '## 懸置事項（AI 勿自行處理）\n\n- 無。\n')
    got, notes = sp.ensure_handoff_v4(old)
    want = ('## Git 狀態\n\n- Repo：`o/r`；預設分支：`main`。\n- **工作分支**：無。\n- **工作中**：無（已交棒）\n\n'
            '## 地雷與注意事項\n\n- 無。\n\n' + '\n'.join(sp.OUTSIDE_SECTION) + '\n## 專案驗證與期望快照\n\n'
            '- **驗證指令**：`python3 tools/verify_state.py --strict`\n`python3 tools/verify_state.py --strict`\nok=1\n\n'
            '## 懸置事項（AI 勿自行處理）\n\n- 無。\n')
    if got != want or len(notes) != 5:
        bad.append('v4 交接欄位遷移結果不對（%d 則註記）' % len(notes))
    if sp.ensure_handoff_v4(want) != (None, []):
        bad.append('已是 v4 欄位的交接文件又被改了')
    bare, _ = sp.ensure_handoff_v4('## 專案驗證與期望快照\n\n<輸出>\n')
    if sp.VERIFY_FIELD % sp.DEFAULT_VERIFY not in (bare or ''):
        bad.append('那一節沒有指令時沒補上預設的驗證指令')

    # ── F03：拿一個最小假專案跑真的 CLI
    proj = tmp / 'sync-safety' / 'proj'
    (proj / '.claude' / 'skills' / 'handoff').mkdir(parents=True)
    skill = proj / '.claude' / 'skills' / 'handoff' / 'SKILL.md'
    write_lf(skill, 'stale skill')
    wiring = proj / '.claude' / 'settings.json'
    write_lf(wiring, '{ not json')
    write_lf(proj / 'HANDOFF.md', sp.BUSY_FIELD + '\n')
    for args in (['init', '-q', '-b', 'main'], ['add', '.'], ['commit', '-qm', 'fixture']):
        if git(args, proj).returncode:
            raise RuntimeError('同步安全 Git fixture 建立失敗')
    owner = fixture_origin(proj, claim=True)

    def cli(*args):
        extra = ['--owner', owner] if str(proj) in args else []
        return run([sys.executable, '-X', 'utf8', 'tools/sync_project.py'] + list(args) + extra,
                   cwd=ROOT)

    for group in (
        {'matcher': 'Bash|PowerShell', 'hooks': [own, {'type': 'command',
          'command': 'python audit_hook.py --watch git-freshness.sh'}]},
        {'hooks': [own, mine]},
    ):
        text = J({'hooks': {'PreToolUse': [group]}})
        write_lf(wiring, text)
        r = cli(str(proj), '--write', '--allow-dirty', '--accept-drift', '.claude/skills/handoff/SKILL.md')
        if r.returncode == 0 or read_lf(wiring) != text or read_lf(skill) != 'stale skill':
            bad.append('R01／R02 CLI 未拒絕或未維持零寫入')
    write_lf(wiring, '{ not json')

    r = cli(str(proj), '--write', '--allow-dirty', '--accept-drift', '.claude/skills/handoff/SKILL.md')
    if r.returncode == 0:
        bad.append('壞 JSON 的目標竟然 exit 0（F03 的原始缺陷）')
    if skill.read_text(encoding='utf-8') != 'stale skill':
        bad.append('算不出來卻已經寫了別的檔——preflight 沒有擋住部分寫入')
    if '都已經是 v' in r.stdout:
        bad.append('失敗卻宣稱「全部都已經是最新版」')

    r = cli(str(tmp / 'sync-safety' / 'absent'))
    if r.returncode == 0 or '都已經是 v' in r.stdout:
        bad.append('不存在的目標竟然 exit 0 或宣稱最新版')

    # 修好之後要真的寫得進去、而且 exit 0——修法不能嚴到什麼都不敢改
    write_lf(wiring, '{"hooks":{}}')
    r = cli(str(proj), '--write', '--allow-dirty', '--accept-drift', '.claude/skills/handoff/SKILL.md')
    if r.returncode != 0 or skill.read_text(encoding='utf-8') == 'stale skill':
        bad.append('正常的目標沒同步成功（exit %d）' % r.returncode)
    r = cli(str(proj), '--allow-dirty')
    # 這個沙箱專案只放了幾個檔：要說「專案裡有的檔」而不是「全部」，缺的講出個數（2026-12-14）。
    if r.returncode != 0 or '專案裡有的檔都已經是 v' not in r.stdout or '個檔專案裡沒有，沒更新也沒比對' not in r.stdout:
        bad.append('重跑沒有回到「專案裡有的檔都已經是最新版」且 exit 0，或沒講出缺檔')

    if bad:
        record('FAIL', '同步安全', '；'.join(bad))
        return False
    record('OK', '同步安全',
           'handler 層所有權：同組自訂 hook 保留、matcher 衝突與重複／異常分組拒絕、'
           'commandWindows 認得出來；R01／R02 命令所有權與缺省 matcher 組合、兩個負向變異通過；HANDOFF「## 已完成」改名「## 目前進度」；'
           'preflight：壞 JSON 零寫入、失敗非零退出、修好後照樣同步得動')
    return True


def coverage_gaps(declared, expected=None):
    """同步清單對骨架：回傳 (範本有、清單沒歸類的, 清單有、範本沒有的)。"""
    expected = EXPECTED if expected is None else expected
    return expected - declared, declared - expected


def step_sync_coverage(dest):
    """同步清單要涵蓋骨架每一個檔，而且 hook 接線真的會被修好。

    兩份接線是 JSON、放不了 `source:` 標記，曾經不在同步清單裡，matcher 的修正就一直沒發下去、
    沒有徵兆（2026-10-30 查出）。新增範本忘了歸類要 FAIL；接線合併要換掉舊值、保住專案設定。
    """
    sys.path.insert(0, str(ROOT / 'tools'))
    import sync_project as sp

    declared = (set(sp.WHOLE) | {sp.SURGICAL} | set(sp.WIRING)
                | set(sp.PARTIAL) | set(sp.INSTANCE) | set(sp.REGIONS))
    missing, extra = coverage_gaps(declared)
    # 反例：清單少歸類一個範本、多一個不存在的，都要被看出來（F29：清單完整時這項本來沒有東西可抓）。
    sample = sorted(EXPECTED)[0]
    probe_bad = coverage_gaps(declared - {sample})[0] != {sample} or \
        coverage_gaps(declared | {'probe-extra.md'})[1] != {'probe-extra.md'}
    if missing or extra or probe_bad:
        bits = ['反例沒被抓到：少歸類或多列的範本沒被報出來'] if probe_bad else []
        if missing:
            bits.append('範本有、清單沒歸類：%s（這些檔沒人同步，而且不會有徵兆）'
                        % sorted(missing))
        if extra:
            bits.append('清單有、範本沒有：%s' % sorted(extra))
        record('FAIL', '同步清單涵蓋骨架', '；'.join(bits))
        return False
    record('OK', '同步清單涵蓋骨架',
           '%d 個範本全部歸類（整份覆蓋 %d／手術 1／接線 %d＋AG 1／補欄位 %d／產生的區段 %d／專案實例 %d）'
           % (len(EXPECTED), len(sp.WHOLE), len(sp.WIRING), len(sp.PARTIAL),
              len(sp.REGIONS), len(sp.INSTANCE)))

    # 接線合併：拿真的範本當權威，餵一份「舊 matcher ＋ 專案自己加的東西」進去。
    auth = (dest / '.claude' / 'settings.json').read_text(encoding='utf-8')
    stale = json.loads(auth)
    stale['hooks']['PreToolUse'][0]['matcher'] = 'Bash'          # 2026-09-13 之前的舊值
    auth_deny = stale.get('permissions', {}).get('deny', [])
    stale['permissions'] = {'allow': ['Bash(git status)'],       # 專案自己加的
                            'deny': ['Bash(rm -rf build)'] + auth_deny[1:]}   # 專案自己的禁止，範本少一條
    stale['hooks']['SessionStart'].append(                       # 專案自己加的 hook
        {'hooks': [{'type': 'command', 'command': 'bash .claude/hooks/project-own.sh'}]})
    new, _, err = sp.merge_wiring(auth, json.dumps(stale, ensure_ascii=False, indent=2))
    if err or new is None:
        record('FAIL', '接線合併', err or '舊 matcher 沒被認出來——落後的專案不會被修好')
        return False
    got = json.loads(new)
    start = [h for g in got['hooks']['SessionStart'] for h in g.get('hooks', [])]
    checks = {
        '換掉舊 matcher': got['hooks']['PreToolUse'][0].get('matcher') == 'Bash|PowerShell',
        '保留專案的 allow': got.get('permissions', {}).get('allow') == ['Bash(git status)'],
        '保留專案自己的禁止規則': 'Bash(rm -rf build)' in got.get('permissions', {}).get('deny', []),
        '補回範本的禁止規則': bool(auth_deny) and all(r in got.get('permissions', {}).get('deny', []) for r in auth_deny),
        '保留專案自己的 hook': any('project-own.sh' in h.get('command', '') for h in start),
        '骨架 hook 不重複': sum('git-freshness.sh' in h.get('command', '')
                             for h in start) == 1,
    }
    bad = [k for k, v in checks.items() if not v]
    if bad:
        record('FAIL', '接線合併', '沒做到：%s' % '、'.join(bad))
        return False
    # 已經一致就不該回報要改，否則每次同步都製造假變更，雜訊會讓人不再看輸出。
    same, _, err2 = sp.merge_wiring(auth, auth)
    if err2 or same is not None:
        record('FAIL', '接線合併', '內容已一致卻說要改（%s）' % (err2 or '會製造假變更'))
        return False
    # 專案的 permissions 格式壞掉時不猜，整份不動。
    broken = json.loads(auth)
    broken['permissions'] = {'deny': 'Bash(git stash)'}
    if sp.merge_wiring(auth, json.dumps(broken))[2] is None:
        record('FAIL', '接線合併', 'permissions.deny 不是陣列時沒有拒絕')
        return False
    record('OK', '接線合併', '舊 matcher 換新、專案的 allow 與自己的禁止規則保留、範本的禁止規則（%d 條）缺的補回、'
           'permissions 格式不對時拒絕、專案自有 hook 保留、已一致不動' % len(auth_deny))
    return True

# ── Python 版本下限（F14）────────────────────────────────────────────────
PY_FLOOR_SOURCES = ('tools/verify_bootstrap.py', 'tools/sync_project.py', 'src/project_bootstrap/installer.py')


def py_floor_problems(texts, pyproject, readme):
    """texts：{路徑: 原始碼}。回傳 (下限, 問題清單)。"""
    problems, floors = [], {}
    for rel, text in sorted(texts.items()):
        m = re.search(r'^MIN_PY = \((\d+), (\d+)\)$', text, re.M)
        if not m:
            problems.append('%s 沒有 `MIN_PY = (x, y)`' % rel)
            continue
        floors[rel] = (int(m.group(1)), int(m.group(2)))
        if not re.search(r'^\s*if sys\.version_info < MIN_PY:', text, re.M) or '需要 Python' not in text:
            problems.append('%s 宣告了 MIN_PY 卻沒有擋下舊版並清楚報錯' % rel)
    m = re.search(r'^requires-python = ">=(\d+)\.(\d+)"$', pyproject, re.M)
    if not m:
        problems.append('pyproject.toml 沒有 requires-python = ">=x.y"')
    else:
        floors['pyproject.toml'] = (int(m.group(1)), int(m.group(2)))
    if len(set(floors.values())) > 1:
        problems.append('Python 下限各處不同：%s' % '、'.join('%s %d.%d' % ((k,) + v) for k, v in sorted(floors.items())))
    floor = sorted(floors.values())[0] if floors else None
    if floor and '需要 Python %d.%d 以上' % floor not in readme:
        problems.append('README.md 範本沒有寫「需要 Python %d.%d 以上」' % floor)
    return floor, problems


def step_python_floor(dest):
    """Python 版本下限各處同號（查核報告 F14）。

    安裝程式要 3.12，沒有 3.12 的機器裝不起專案，所以維護工具、開發環境與部署後工具都用同一個
    下限。部署後的兩支不加守門（加了就得跳標記、同步每個專案），下限寫在 README 範本。
    只查宣告一致，不保證沒人用了比下限更新的 API。
    """
    texts = {rel: read_lf(ROOT / rel) for rel in PY_FLOOR_SOURCES}
    pyproject, readme = read_lf(ROOT / 'pyproject.toml'), read_lf(dest / 'README.md')
    floor, problems = py_floor_problems(texts, pyproject, readme)
    if not problems:
        first = PY_FLOOR_SOURCES[0]
        cases = (
            ('一支工具的 MIN_PY 不同', dict(texts, **{first: texts[first].replace(
                'MIN_PY = (%d, %d)' % floor, 'MIN_PY = (3, 8)', 1)}), pyproject, readme),
            ('拿掉檔頭守門', dict(texts, **{first: texts[first].replace(
                'if sys.version_info < MIN_PY', 'if False', 1)}), pyproject, readme),
            ('pyproject 下限不同', texts, pyproject.replace('>=%d.%d' % floor, '>=3.11', 1), readme),
            ('README 範本沒寫下限', texts, pyproject, readme.replace('需要 Python', '需要 python', 1)),
        )
        problems = ['負向測試未擋：' + name for name, *args in cases if not py_floor_problems(*args)[1]]
    if problems:
        record('FAIL', 'Python 版本下限', '；'.join(problems))
        return False
    record('OK', 'Python 版本下限', '兩支維護工具、安裝程式與 pyproject 都是 %d.%d，README 範本寫出同一個下限；'
           '%d 個負向測試（只查宣告一致）' % (floor + (len(cases),)))
    return True


def json_problem(text):
    """不是合法 JSON 就回錯誤訊息，合法回空字串。"""
    try:
        json.loads(text)
    except ValueError as e:
        return str(e) or 'JSON 無效'
    return ''


def version_file_problem(version, kit):
    """VERSION 檔內容（None 表示不存在）對部署包開頭「> 版本：**…**」那一行；一致回空字串。"""
    kit_ver = re.search(r'^> 版本：\*\*([^*]+)\*\*', kit, re.M)
    if version is None:
        return '不存在——落後偵測沒有依據'
    if not kit_ver:
        return '部署包找不到「> 版本：**…**」那一行'
    if version.strip() != kit_ver.group(1).strip():
        return 'VERSION=%s 但部署包版本行=%s' % (version.strip(), kit_ver.group(1).strip())
    return ''


def step_misc(dest):
    ok = True
    for label, rel in (('settings.json', '.claude/settings.json'),
                       ('.codex/hooks.json', '.codex/hooks.json')):
        problem = json_problem((dest / rel).read_text(encoding='utf-8'))
        # 反例：壞掉的 JSON 要被報出來（F29：範本合法時這項本來沒有東西可抓）。
        if not json_problem('{ "hooks": '):
            problem = problem or '反例沒被抓到：壞掉的 JSON 被當成合法'
        if problem:
            record('FAIL', f'{label} 合法 JSON', problem)
            ok = False
        else:
            record('OK', f'{label} 合法 JSON', '1 個反例')

    # VERSION 檔是落後偵測的依據：各專案抓它跟自己的 source 標記比。它跟部署包開頭
    # 「版本：**…**」那一行必須一致——不一致的話偵測就會說謊，而那種謊沒有任何徵兆：
    # 落後的專案會以為自己是最新的，正好是這個機制要解決的問題本身。
    vfile = ROOT / 'VERSION'
    kit = kit_text()
    problem = version_file_problem(vfile.read_text(encoding='utf-8') if vfile.exists() else None, kit)
    # 反例：VERSION 跟部署包版本行不同、部署包沒有版本行，都要被報出來（F29：兩者一致時這項本來沒有東西可抓）。
    if not version_file_problem('1999-01-01', kit) or not version_file_problem('1999-01-01', '# 沒有版本行\n'):
        problem = problem or '反例沒被抓到：版本不一致或缺版本行被當成一致'
    if problem:
        record('FAIL', 'VERSION 檔', problem)
        ok = False
    else:
        record('OK', 'VERSION 檔', '與部署包版本行一致（%s）；2 個反例' % vfile.read_text(encoding='utf-8').strip())
    return ok


def sync_owner_cli_problems(cli, folder, gen, scenarios=None):
    """R03：真 local bare origin；成功流程與拒絕情境都檢查檔案內容。"""
    bad = []
    for scenario in (scenarios or ('own', 'other', 'ahead', 'behind', 'diverged', 'offline', 'no-upstream', 'local-marker')):
        work = folder / ('owner-' + scenario)
        shutil.copytree(gen, work, ignore=shutil.ignore_patterns('.git'))
        step_fill(work, report=False)
        wiring = work / '.codex/hooks.json'
        write_lf(wiring, '{"hooks":{}}\n')
        def must(args, cwd=work):
            r = git(args, cwd)
            if r.returncode:
                raise RuntimeError('owner fixture: ' + r.stderr)
            return r
        must(['init', '-q', '-b', 'main'])
        must(['add', '.'])
        must(['commit', '-qm', 'fixture'])
        owner = fixture_origin(work)
        handoff = work / 'HANDOFF.md'
        text = read_lf(handoff).replace('無（已交棒）', owner)
        write_lf(handoff, text)
        must(['commit', '-qam', 'A5 own claim'])
        must(['push', '-q', 'origin', 'HEAD'])
        if scenario in ('behind', 'diverged'):
            peer = folder / ('peer-' + scenario)
            must(['clone', '-q', str(work.parent / (work.name + '-origin.git')), str(peer)])
            # bare HEAD 的預設分支可能不是 main，明確切換。
            must(['checkout', '-q', 'main'], peer)
            write_lf(peer / 'HANDOFF.md', read_lf(peer / 'HANDOFF.md').replace(owner, '`peer` ／ `Codex CLI`'))
            must(['commit', '-qam', 'peer busy'], peer)
            must(['push', '-q', 'origin', 'HEAD'], peer)
        if scenario in ('ahead', 'diverged'):
            write_lf(work / 'local-note', 'local commit\n')
            must(['add', 'local-note'])
            must(['commit', '-qm', 'local ahead'])
        if scenario == 'offline':
            must(['remote', 'set-url', 'origin', str(folder / 'absent-origin.git')])
        if scenario == 'no-upstream':
            must(['branch', '--unset-upstream'])
        if scenario == 'local-marker':
            write_lf(handoff, text.replace(owner, '`peer` ／ `Codex CLI`'))
        before = {str(p.relative_to(work)): p.read_bytes() for p in work.rglob('*')
                  if p.is_file() and '.git' not in p.relative_to(work).parts}
        if scenario == 'own':
            for invalid in ([str(work), '--write'], ['--all', '--root', str(folder), '--write'],
                            [str(work), '--write', '--owner', '無（已交棒）']):
                if run(cli + invalid).returncode == 0 or wiring.read_bytes() != before[str(wiring.relative_to(work))]:
                    bad.append('R03 無 owner／批次／空閒 writer 未拒絕')
        args = [str(work), '--codex-only', '--write', '--owner',
                '`someone-else` ／ `Codex CLI`' if scenario == 'other' else owner, '--allow-dirty']
        r = run(cli + args)
        if scenario != 'own':
            after = {str(p.relative_to(work)): p.read_bytes() for p in work.rglob('*')
                     if p.is_file() and '.git' not in p.relative_to(work).parts}
            if r.returncode == 0 or after != before:
                bad.append('R03 未拒絕或非零寫入：' + scenario)
            continue
        if r.returncode or read_lf(wiring) != read_lf(gen / '.codex/hooks.json'):
            bad.append('R03 自身 A5 claim 無法同步')
            continue
        # B7／B8：驗最終文件，明確 stage，發布清標記快照。
        write_lf(handoff, read_lf(handoff).replace(owner, '無（已交棒）'))
        must(['add', 'HANDOFF.md', '.codex/hooks.json'])
        checked = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=work)
        if checked.returncode:
            bad.append('R03 同步後 B7 文件檢查失敗：' + checked.stdout)
        must(['commit', '-qm', 'B7 final snapshot'])
        must(['fetch', '-q', 'origin'])
        must(['push', '-q', 'origin', 'HEAD'])
        if '無（已交棒）' not in must(['show', 'origin/main:HANDOFF.md']).stdout or must(['status', '--porcelain']).stdout:
            bad.append('R03 B8 未清標記或工作樹不乾淨')
    return bad


def inventory_cli_problems(cli, folder, normal):
    """R05：active 失效不能冒充成功；archived 與重複路徑另驗。"""
    bad = []
    inv = folder / 'active-cases.json'
    active = {'path': str(normal), 'status': 'active'}
    missing = {'path': 'missing-active', 'status': 'active'}
    cases = [([active, missing], False),
             ([active, dict(missing, status='archived')], True),
             ([missing], False), ([active, active], False)]
    for i, (items, success) in enumerate(cases):
        write_lf(inv, json.dumps(items))
        r = run(cli + ['--inventory', str(inv)])
        if (r.returncode == 0) != success or (not success and '都已經是 v' in r.stdout):
            bad.append('R05 inventory CLI 結果錯誤 ' + str(i))
        if i == 0 and ('FAIL' not in r.stdout or '沒有完成' not in r.stdout):
            bad.append('R05 混合 active 失敗未列入彙總')
    return bad


def step_sync_regions(dest, tmp):
    """產生的區段與版本更替表（F36、D6、D16）。

    共用內容在部署文件裡只以一對標記圍住的區段出現：改標記裡的內容，同步要整段換回權威版；
    改標記外的內容，同步一個字都不能動。這一項餵合成的區段與真的 `AGENTS.md` 區段各跑一輪，
    順便釘住舊檔名、舊位置會被搬到新的，而且新舊兩份都在時不搬也不刪。
    """
    import sync_project as syncer

    name, insert = '共用結構', 'before-first-h2'
    rel = 'ARCHITECTURE.md'
    start, end = syncer.region_marks(rel, name)
    block = '%s source: src/kit v2026-01-01 -->\n共用的一段。\n%s' % (start, end)
    auth = '# 權威版\n\n%s\n\n## 其他\n' % block
    head, tail = '# 專案\n\n', '\n## 專案自己的段\n\n專案寫的內容。\n'
    bad = []

    def merge(authority, current, rel=rel, name=name, insert=insert):
        return syncer.merge_region(authority, current, rel, name, insert)

    # ① 標記裡被改過：整段換回，標記外原樣
    changed = head + block.replace('共用的一段。', '專案偷改的一段。') + tail
    new, note, err = merge(auth, changed)
    if err or new != head + block + tail:
        bad.append('標記裡被改過沒有整段換回，或動到標記外（%s）' % (err or note))
    # ② 已是權威版：不寫
    new, _, err = merge(auth, head + block + tail)
    if err or new is not None:
        bad.append('已是權威版還要寫（%s）' % (err or '有新內容'))
    # ③ 沒有標記：insert 兩種位置
    new, _, err = merge(auth, head + '## 第一個段\n\nx\n')
    if err or new != head + block + '\n\n## 第一個段\n\nx\n':
        bad.append('before-first-h2 沒有插在第一個「## 」前（%s）' % (err or new))
    new, _, err = merge(auth, head + '## 第一個段\n\nx\n', insert='end')
    if err or not new.endswith(block + '\n') or '## 第一個段' not in new:
        bad.append('insert=end 沒有接在檔尾（%s）' % (err or new))
    # ④ 權威版壞掉：報錯、不寫
    for why, authority in (('沒有標記', '# 權威版\n\n沒有區段\n'),
                           ('區段裡有佔位符', auth.replace('共用的一段。', '{{' + 'PROJECT_NAME' + '}}')),
                           ('只有開始標記', auth.replace(end, '')),
                           ('兩個開始標記', auth + block.split(chr(10))[0] + '\n')):
        new, _, err = merge(authority, head + block + tail)
        if not err or new is not None:
            bad.append('權威版%s卻沒報錯或照樣寫入' % why)
    # ⑤ 專案那份標記壞掉：報錯、不寫
    new, _, err = merge(auth, head + block.replace(end, '') + tail)
    if not err or new is not None:
        bad.append('專案的標記壞掉卻沒報錯或照樣寫入')
    # ⑥ 非 Markdown 的檔用 # 註解；同一個檔兩個區段各自換，中間的專案內容保留
    gi_start, gi_end = syncer.region_marks('.gitignore', '祕密樣式')
    if gi_start != '# 祕密樣式開始' or gi_end != '# 祕密樣式結束':
        bad.append('非 Markdown 的檔沒有用 # 註解當標記：%s／%s' % (gi_start, gi_end))
    two_auth = auth + '\n%s source: x -->\n第二段。\n%s\n' % syncer.region_marks(rel, '索引')
    two_cur = (head + block.replace('共用的一段。', '舊的') + '\n中間是專案的話。\n'
               + '%s source: x -->\n舊的第二段。\n%s\n' % syncer.region_marks(rel, '索引') + tail)
    text, failed = two_cur, False
    for region in (name, '索引'):
        out, _, err = merge(two_auth, text, name=region)
        if err:
            failed = True
            bad.append('同一個檔的第二個區段換不動：%s' % err)
            break
        if out is not None:
            text = out
    if not failed and ('中間是專案的話。' not in text or '舊的第二段。' in text
                       or '專案寫的內容。' not in text):
        bad.append('同一個檔兩個區段沒有各自換好，或動到區段之間的專案內容')

    # ⑦ 真的 AGENTS.md 共用制度走同一條路
    agents = read_lf(dest / 'AGENTS.md')
    a = agents.index(SHARED_START)
    b = agents.index(SHARED_END) + len(SHARED_END)
    stale = agents[:a] + agents[a:b].replace('### 協作目標', '### 舊目標', 1) + agents[b:]
    new, _, err = syncer.merge_region(agents, stale, 'AGENTS.md', syncer.SHARED_REGION, 'before-first-h2')
    if err or new != agents:
        bad.append('真的 AGENTS.md 共用制度沒有換回權威版（%s）' % (err or '無變更'))

    # ⑧ 版本更替表：舊的搬到新的、兩份都在不搬、都沒有就跳過
    def project(label, files):
        root = tmp / ('moves-' + label)
        for rel_path, body in files.items():
            path = root / rel_path
            path.parent.mkdir(parents=True, exist_ok=True)
            write_lf(path, body)
        return root

    old_rel, new_rel = syncer.MOVES[0]
    moved = project('one', {old_rel: '專案自己的內容\n'})
    plan = syncer.Plan()
    syncer.sync_moves(moved, plan)
    done, err = syncer.apply_plan(plan)
    if err or not (moved / new_rel).is_file() or (moved / old_rel).exists():
        bad.append('%s 沒有搬成 %s（%s）' % (old_rel, new_rel, err))
    elif read_lf(moved / new_rel) != '專案自己的內容\n':
        bad.append('搬檔動到了內容')
    both = project('both', {old_rel: '舊的\n', new_rel: '新的\n'})
    plan = syncer.Plan()
    syncer.sync_moves(both, plan)
    if plan.moves or 'MIGRATE' not in '\n'.join(plan.msgs):
        bad.append('新舊兩份都在卻照樣搬，或沒有列 MIGRATE')
    if not (both / old_rel).exists():
        bad.append('新舊兩份都在時刪掉了舊的')
    plan = syncer.Plan()
    syncer.sync_moves(project('none', {'README.md': 'x\n'}), plan)
    if plan.moves:
        bad.append('兩邊都沒有這個檔還是排了搬檔')
    # 搬檔排在寫檔之前：搬過去那一輪，更新算在新路徑上
    surgical_old, surgical_new = syncer.MOVES[-1]
    one = project('order', {surgical_old: '舊位置的內容\n'})
    plan = syncer.Plan()
    syncer.sync_moves(one, plan)
    if syncer.project_read(one, plan, surgical_new) != '舊位置的內容\n':
        bad.append('還沒套用的搬檔沒有算進新路徑的現況')

    # 負向：拿掉版本更替表的那一列，⑧ 的第一個情境必須看得出沒搬
    with patch.object(syncer, 'MOVES', ()):
        plan = syncer.Plan()
        syncer.sync_moves(project('neg', {old_rel: 'x\n'}), plan)
    if plan.moves:
        bad.append('負向測試未重現：清空版本更替表後仍排了搬檔')
    # 負向：區段比對只看字面，權威版改一個字就要看得出來
    new, _, err = merge(auth.replace('共用的一段。', '權威版改過了。'), head + block + tail)
    if err or new is None or '權威版改過了。' not in new:
        bad.append('負向測試未重現：權威版改了內容卻沒換過去')
    record('FAIL' if bad else 'OK', '產生的區段與版本更替', '；'.join(bad) if bad else
           '標記裡被改過整段換回、標記外不動、已是權威版不寫、兩種插入位置、權威版四種壞法與專案壞標記'
           '都報錯零寫入、同一檔兩個區段各自換、非 Markdown 用 # 註解、真的 AGENTS.md 共用制度同一條路；'
           '版本更替表搬檔保內容、兩份都在列 MIGRATE 不刪、搬檔先於寫檔；2 個負向測試')


def step_sync_scope(dest, tmp):
    import sync_project as sp
    folder = tmp / 'scope'
    folder.mkdir()
    folder = folder.resolve()  # Windows TEMP 可能是 8.3 短路徑；決策輸出已正規化。
    bad = []
    def must(args, cwd=None):
        r = run(['git', *args], cwd=cwd)
        if r.returncode:
            raise RuntimeError('scope fixture: git %s：%s' % (' '.join(args), (r.stderr or r.stdout).strip()))
        return r
    def project(name):
        p = folder / name
        shutil.copytree(dest, p, ignore=shutil.ignore_patterns('.git'))
        must(['init', '-q', '-b', 'main'], p)
        must(['add', '.'], p)
        must(['commit', '-qm', 'fixture'], p)
        return p
    normal = project('normal-worktrees-name')
    archived = project('archived')
    owner = fixture_origin(normal)
    fixture_origin(archived)
    linked = folder / 'arbitrary-checkout'
    must(['worktree', 'add', '-q', '-b', 'peer', str(linked)], normal)
    decisions = dict(sp.discover_decisions([folder], ['archived']))
    if decisions.get(normal, 'missing') is not None:
        bad.append('名字含 worktrees 的普通目錄被排除')
    if 'worktree' not in (decisions.get(linked) or ''):
        bad.append('任意名稱的真 worktree 未排除')
    if decisions.get(archived) != '明確排除':
        bad.append('明確排除未列原因')
    inv = folder / 'inventory.json'
    write_lf(inv, json.dumps([{'path': normal.name, 'status': 'active'},
                             {'path': archived.name, 'status': 'archived'}]))
    if dict(sp.inventory_decisions(inv)).get(archived) != 'inventory 已完結':
        bad.append('已完結專案未排除')
    cli = [sys.executable, '-X', 'utf8', str(ROOT / 'tools/sync_project.py')]
    r = run(cli + ['--inventory', str(inv)])
    if r.returncode or 'INCLUDE' not in r.stdout or 'EXCLUDE' not in r.stdout or '全域' not in r.stdout:
        bad.append('inventory CLI 範圍／排除原因未列出')
    bad.extend(inventory_cli_problems(cli, folder, normal))
    # 負向測試恢復「active 失效當正常排除」，走相同真 CLI 案例。
    mutant = folder / 'sync-mutant.py'
    source = read_lf(ROOT / 'tools/sync_project.py')
    write_lf(mutant, source.replace("reason = 'inventory active 無法處理：' + reason", 'reason = reason'))
    wrapper = ('import sys; sys.path.insert(0, %r); __file__=%r; '
               'exec(compile(open(%r, encoding="utf-8").read(), __file__, "exec"))'
               % (str(ROOT / 'tools'), str(ROOT / 'tools/sync_project.py'), str(mutant)))
    if not inventory_cli_problems([sys.executable, '-X', 'utf8', '-c', wrapper], folder, normal):
        bad.append('R05 負向測試沒抓到 active 失效被排除')
    bad.extend(sync_owner_cli_problems(cli, folder, dest))
    owner_mutant = folder / 'owner-mutant.py'
    first = source.index('def sync_owner_check(')
    last = source.index('\n\ndef preflight(', first)
    write_lf(owner_mutant, source[:first] +
             "def sync_owner_check(project, owner=None, writing=False):\n    return git_output(project, 'rev-parse', 'HEAD')\n" + source[last:])
    owner_wrapper = ('import sys; sys.path.insert(0, %r); __file__=%r; '
                     'exec(compile(open(%r, encoding="utf-8").read(), __file__, "exec"))'
                     % (str(ROOT / 'tools'), str(ROOT / 'tools/sync_project.py'), str(owner_mutant)))
    negative_folder = folder / 'owner-negative'
    negative_folder.mkdir()
    if not sync_owner_cli_problems([sys.executable, '-X', 'utf8', '-c', owner_wrapper], negative_folder, dest, ('other',)):
        bad.append('R03 移除資格檢查的 CLI 負向測試沒抓到錯誤寫入')
    write_lf(normal / 'HANDOFF.md', '- **工作中**：' + owner + '\n')
    must(['commit', '-qam', 'A5 claim'], normal)
    must(['push', '-q', 'origin', 'HEAD'], normal)
    # 真的寫入入口：dirty、占用、客製漂移都必須零寫入、非零退出。
    skill = normal / '.claude/skills/handoff/SKILL.md'
    original = read_lf(skill)
    def rejected(label, extra=()):
        before = skill.read_bytes()
        common = (normal / sp.SURGICAL).read_bytes()
        r = run(cli + [str(normal), '--write', '--owner', owner, *extra])
        if r.returncode == 0 or skill.read_bytes() != before or (normal / sp.SURGICAL).read_bytes() != common or label not in r.stdout:
            bad.append(label + ' preflight 沒擋／已有寫入')
    write_lf(normal / 'note', 'unfinished\n')
    rejected('dirty')
    (normal / 'note').unlink()
    write_lf(normal / 'HANDOFF.md', '- **工作中**：`peer` ／ `Codex CLI`\n')
    must(['commit', '-qam', 'busy'], normal)
    must(['push', '-q', 'origin', 'HEAD'], normal)
    rejected('占用')
    write_lf(normal / 'HANDOFF.md', '- **工作中**：' + owner + '\n')
    write_lf(skill, original + '\nproject custom rule\n')
    must(['commit', '-qam', 'custom'], normal)
    must(['push', '-q', 'origin', 'HEAD'], normal)
    rejected('客製漂移')
    r = run(cli + [str(normal), '--write', '--owner', owner, '--accept-drift', '.claude/skills/handoff/SKILL.md'])
    if r.returncode or 'project custom rule' in read_lf(skill):
        bad.append('明確接受單檔漂移後仍無法同步')
    must(['add', '.'], normal)
    must(['commit', '-qm', 'synced'], normal)
    must(['push', '-q', 'origin', 'HEAD'], normal)
    checker = normal / sp.SURGICAL
    original_checker = read_lf(checker)
    write_lf(checker, original_checker + '\n# project custom implementation\n')
    must(['commit', '-qam', 'custom checker'], normal)
    must(['push', '-q', 'origin', 'HEAD'], normal)
    rejected('客製漂移')
    write_lf(checker, original_checker)
    # 反向測試：把新 preflight 拿掉，客製漂移會真的被覆蓋。
    write_lf(skill, original + '\nproject custom rule\n')
    plan = sp.sync(normal, dest)
    done, error = sp.apply_plan(plan)
    if error or '.claude/skills/handoff/SKILL.md' not in done or 'project custom rule' in read_lf(skill):
        bad.append('移除 preflight 的負向測試未重現覆蓋')
    record('FAIL' if bad else 'OK', '同步範圍與前置檢查', '；'.join(bad) if bad else
           '真 worktree／含 worktrees 普通目錄／已完結 inventory；R03 自身 writer→同步→B7→B8、七種資格拒絕與負向變異；R05 active 失效、archived、重複路徑與 CLI 負向變異；dirty／占用／整份檔與共用程式漂移拒絕且零寫入')


def sync_mode_problems(sp, dest, tmp):
    """同一套斷言用於現行實作及移除 copymode 的負向變異。"""
    from unittest import mock
    import stat
    def must(args, cwd=None):
        result = run(args, cwd=cwd)
        if result.returncode:
            raise RuntimeError('%r: %s' % (args, result.stderr))
        return result
    work = tmp / 'mode-upgrade'
    work.mkdir(parents=True, exist_ok=True)
    wrapper = work / '.claude/hooks/git-freshness.sh'
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    original = read_lf(dest / '.claude/hooks/git-freshness.sh')
    write_lf(wrapper, original + '\n# before upgrade\n')
    wrapper.chmod(0o755)
    must(['git', 'init', '-q', work.as_posix()])
    must(['git', 'config', 'core.filemode', 'true'], work)
    must(['git', 'add', '.'], work)
    must(['git', 'update-index', '--chmod=+x', '.claude/hooks/git-freshness.sh'], work)
    must(['git', 'commit', '-qm', 'before mode upgrade'], work)
    plan = sp.Plan()
    plan.update(wrapper, '.claude/hooks/git-freshness.sh', original + '\n# after upgrade\n')
    bad = []
    copier = sp.shutil.copymode
    with mock.patch.object(sp.shutil, 'copymode', wraps=copier) as copied:
        done, error = sp.apply_plan(plan)
        if copied.call_args_list != [mock.call(wrapper, wrapper.with_name('git-freshness.sh.sync-tmp'))]:
            bad.append('替換前未複製既存 mode')
    if error or done != ['.claude/hooks/git-freshness.sh'] or '# after upgrade' not in read_lf(wrapper):
        bad.append('升級內容未完成')
    if os.name == 'posix':
        if stat.S_IMODE(wrapper.stat().st_mode) != 0o755:
            bad.append('0755 升級後 mode 改變')
        diff = must(['git', 'diff', '--summary'], work).stdout
        if 'mode change' in diff:
            bad.append('Git 出現 mode change')
        try:
            result = run([str(wrapper)], cwd=work, env=tool_env(BOOTSTRAP_VERSION_CHECK='off'))
            if result.returncode or '[facts]' not in result.stdout:
                bad.append('升級後原始 wrapper 無法直接執行')
        except OSError:
            bad.append('升級後原始 wrapper 拒絕執行')
        ordinary = work / 'config.txt'
        write_lf(ordinary, 'before')
        ordinary.chmod(0o640)
        config_plan = sp.Plan()
        config_plan.update(ordinary, 'config.txt', 'after')
        if sp.apply_plan(config_plan)[1] or stat.S_IMODE(ordinary.stat().st_mode) != 0o640:
            bad.append('一般檔案 0640 未保留')
    before = wrapper.read_bytes()
    with mock.patch.object(sp.shutil, 'copymode', side_effect=OSError('fixture denied')):
        done, error = sp.apply_plan(plan)
    if done or not error or wrapper.read_bytes() != before:
        bad.append('權限複製失敗仍替換原檔或回報成功')
    # 新依賴沒有原檔，應照原本的建立流程，不向不存在的路徑複製權限。
    missing = work / 'new.cmd'
    new_plan = sp.Plan()
    new_plan.update(missing, 'new.cmd', 'new')
    with mock.patch.object(sp.shutil, 'copymode', side_effect=OSError('must not copy')):
        if sp.apply_plan(new_plan)[1] or read_lf(missing) != 'new':
            bad.append('新增依賴被既存 mode 流程擋住')
    return bad


def step_sync_mode(dest, tmp):
    """2026-11-03：同步升級要保留 mode；Windows 只驗呼叫與失敗契約。"""
    import sync_project as sp
    import types
    bad = sync_mode_problems(sp, dest, tmp / 'current-mode')
    source = read_lf(ROOT / 'tools/sync_project.py')
    mutant = types.ModuleType('sync_mode_mutant')
    mutant.__file__ = str(ROOT / 'tools/sync_project.py')
    exec(compile(source.replace('shutil.copymode(path, tmp)', 'pass'), mutant.__file__, 'exec'), mutant.__dict__)
    if not sync_mode_problems(mutant, dest, tmp / 'mutant-mode'):
        bad.append('移除 mode 保留的負向變異未失敗')
    record('FAIL' if bad else 'OK', '同步升級 mode', '；'.join(bad) if bad else
           ('POSIX 0755／0640、原始 wrapper 直接執行、Git 無 mode diff；' if os.name == 'posix' else
            'Windows 僅驗 copymode 呼叫契約（非 POSIX 實測）；') +
           '複製失敗保留原檔、新增依賴、移除保留的負向變異')


def tests_report_problem(report):
    """Reject an empty, partial or failed test report (tools/run_tests.py --json)."""
    try:
        tests = report['tests']
        if report['passed'] is not True or report['registry_errors']:
            return '測試或需求狀態表核對沒過'
        if tests['run'] < 1 or any(tests[key] != 0 for key in ('failed', 'errors', 'skipped')):
            return '測試為空、失敗或有未驗證項'
        if not isinstance(tests.get('needs_uv'), list):
            return '報告沒列出 A4 不跑的測試檔'
    except (KeyError, TypeError):
        return '測試報告缺失或無效'
    return ''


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


def step_tests(result=None):
    """測試套件與需求狀態表（2026-11-18，v3 Q46 起取代「v2 P0 原型回歸」）。"""
    if result is None:
        result = run([sys.executable, '-X', 'utf8', str(ROOT / 'tools/run_tests.py'), '--json'], cwd=ROOT)
    try:
        report = json.loads(result.stdout)
        problem = tests_report_problem(report)
        valid = result.returncode == 0 and not problem
        needs_uv = report['tests'].get('needs_uv', [])
        scope = '讀本 repo 文件的' if report['tests'].get('scope') == 'quick' else ''
        detail = problem or ('%s 個%s測試通過、需求狀態表與需求文件一致%s' % (
            report['tests']['run'], scope,
            '（另有 %d 個測試檔要外部套件，A4 不跑、要 uv run pytest：%s）' % (
                len(needs_uv), '、'.join(needs_uv)) if needs_uv else ''))
    except (ValueError, KeyError, TypeError):
        valid, detail = False, '測試報告缺失或無效'
    # 反例：測試失敗、有跳過、測試為空、報告缺欄位，都要被擋（F29：測試全過時這項本來沒有東西可抓）。
    good = {'passed': True, 'registry_errors': [],
            'tests': {'run': 3, 'failed': 0, 'errors': 0, 'skipped': 0, 'needs_uv': []}}
    probes = [dict(good, passed=False), dict(good, registry_errors=['x']),
              dict(good, tests=dict(good['tests'], failed=1)), dict(good, tests=dict(good['tests'], skipped=1)),
              dict(good, tests=dict(good['tests'], run=0)), {'passed': True}]
    missed = [i for i, report in enumerate(probes) if not tests_report_problem(report)]
    if tests_report_problem(good) or missed:
        valid = False
        detail = '反例沒照預期：正常報告要放行、%d 個壞報告都要擋（漏掉第 %s 個）' % (
            len(probes), '、'.join(str(i + 1) for i in missed) or '無')
    elif valid:
        detail += '；%d 個反例' % len(probes)
    if not valid and result.stderr:
        detail += '\n' + result.stderr[-12000:]
    record('OK' if valid else 'FAIL', '測試套件與需求狀態表', detail)


def step_sync_skill_parts(dest, tmp):
    """舊專案只有單檔 SKILL.md：同步要補上五個新檔，而且入口最後才寫（2026-11-10）。

    只看 sync() 算出來的計畫，不寫入、不碰同步資格檢查（那由「同步資格」等項目守）。
    """
    import sync_project as syncer
    parts = [SKILL_DIR + name for name in SKILL_FILES if name != 'SKILL.md']
    entry = SKILL_DIR + 'SKILL.md'

    def planned(project, **kw):
        plan = syncer.sync(project, dest, **kw)
        return [rel for _, _, rel in plan.writes], '\n'.join(plan.msgs)
    old = tmp / 'parts-old'
    (old / SKILL_DIR).mkdir(parents=True)
    write_lf(old / entry, '---\nname: handoff\ndescription: old\n---\n\n單檔舊版\n')
    write_lf(old / (SKILL_DIR + 'notes-local.md'), '專案就地加的檔\n')
    writes, msgs = planned(old)
    bad = []
    if any(rel not in writes for rel in parts):
        bad.append('有入口的舊專案沒有補齊五個新檔')
    if entry not in writes or any(writes.index(rel) > writes.index(entry) for rel in parts if rel in writes):
        bad.append('入口不是 skill 檔裡最後寫的')
    if 'EXTRA' not in msgs or 'notes-local.md' not in msgs:
        bad.append('skill 目錄裡不認得的檔沒有被列出來')
    # 沒有這套 skill 的專案不能被補裝；Codex 限定同步也不能動 skill。
    bare = tmp / 'parts-bare'
    bare.mkdir()
    write_lf(bare / 'README.md', 'x\n')
    writes, _ = planned(bare)
    if any(rel.startswith(SKILL_DIR) for rel in writes):
        bad.append('沒有 handoff skill 的專案被補裝了模式檔')
    writes, _ = planned(old, codex_only=True)
    if any(rel.startswith(SKILL_DIR) for rel in writes):
        bad.append('Codex 限定同步動了 skill 目錄')
    # 負向：WHOLE 裡沒有模式檔時，這項檢查必須看得出「沒補齊」。
    with patch.object(syncer, 'WHOLE', tuple(rel for rel in syncer.WHOLE if rel not in syncer.SKILL_PARTS)):
        writes, _ = planned(old)
    if all(rel in writes for rel in parts):
        bad.append('負向測試未重現：WHOLE 拿掉模式檔後仍顯示補齊')
    record('FAIL' if bad else 'OK', '同步補齊模式檔', '；'.join(bad) if bad else
           '只有單檔的舊專案會補上五個新檔、入口最後寫、不認得的檔列為 EXTRA；沒有 skill 的專案與 Codex 限定同步不動；1 個負向測試')


def step_sync_shared_section(dest, tmp):
    """AGENTS.md 共用制度的同步（2026-11-14，v3 Q34 前置）。

    v3 的必守條件住在 AGENTS.md 標記之間，新 skill 指向那一節；同步器只發 skill 的話，
    舊專案會拿到一個指向空白的 skill，而且沒有徵兆。這裡釘：沒有就插在第一個「## 」前、
    舊版就整段換掉、標記外一個字不動、已是權威版不寫、標記壞掉就 FAIL 不寫、
    舊交接段落列成 MIGRATE、AGENTS.md 排在 skill 入口之前寫。
    """
    import sync_project as syncer
    entry = SKILL_DIR + 'SKILL.md'
    block_src = read_lf(dest / 'AGENTS.md')
    a = block_src.index(SHARED_START)
    b = block_src.index(SHARED_END) + len(SHARED_END)
    block = block_src[a:b]
    head = '# AGENTS.md — 舊專案\n\n> 最後更新：2026-01-01\n\n'
    body = '## 專案是什麼\n\n專案自己的內容。\n\n## 跨模型／跨機器協作規範\n\n舊規則。\n'
    # AGENTS.md 另外還有「按需讀取」那個產生的區段（insert=end）：舊專案沒有，同步會補在檔尾。
    extra = [name for name, _ in syncer.REGIONS['AGENTS.md'] if name != syncer.SHARED_REGION]
    tails = []
    for name in extra:
        start, end = syncer.region_marks('AGENTS.md', name)
        a = block_src.rfind('\n', 0, block_src.index(start)) + 1
        b = block_src.index(end) + len(end)
        tails.append(block_src[a:b])

    def whole(text):
        """同步完該長成什麼：標記外原樣，再補上還沒有的區段。"""
        for tail in tails:
            text = text + '\n' + tail + '\n'
        return text

    def project(name, agents):
        p = tmp / ('shared-' + name)
        (p / SKILL_DIR).mkdir(parents=True)
        write_lf(p / entry, '---\nname: handoff\ndescription: old\n---\n\n舊版\n')
        write_lf(p / 'AGENTS.md', agents)
        return p

    def run(p):
        plan = syncer.sync(p, dest)
        writes = {rel: text for _, text, rel in plan.writes}
        order = [rel for _, _, rel in plan.writes]
        return plan, writes, order, '\n'.join(plan.msgs)

    bad = []
    plan, writes, order, msgs = run(project('fresh', head + body))
    new = writes.get('AGENTS.md')
    if new is None:
        bad.append('沒有共用制度的專案沒有補上')
    else:
        if new != whole(head + block + '\n\n' + body):
            bad.append('補上的位置不在第一個「## 」前，或動到標記外的內容')
        if 'AGENTS.md' in order and entry in order and order.index('AGENTS.md') > order.index(entry):
            bad.append('AGENTS.md 排在 skill 入口之後寫')
    if 'MIGRATE AGENTS.md' not in msgs or '跨模型／跨機器協作規範' not in msgs:
        bad.append('標記外的舊交接段落沒有列成 MIGRATE')

    old_block = block.replace('### 協作目標', '### 舊目標', 1)
    _, writes, _, _ = run(project('stale', head + old_block + '\n\n' + body))
    if writes.get('AGENTS.md') != whole(head + block + '\n\n' + body):
        bad.append('舊版共用制度沒有整段換成權威版，或動到標記外')

    _, writes, _, _ = run(project('same', whole(head + block + '\n\n## 專案是什麼\n\nx\n')))
    if 'AGENTS.md' in writes:
        bad.append('已是權威版還是寫了 AGENTS.md')

    # 2026-11-21（v3 Q58）：專案規則放在「## 專案專用」的「### 專用規則」、從 1 編號；舊專案標記外的
    # 「## 鐵律」與 Q56 版接在結束標記後的編號清單都要列 MIGRATE、不改寫，新版的專用規則不列。
    legacy_rules = whole(head + block + '\n\n## 鐵律（違反會造成實際損害）\n\n1. 舊規則。\n')
    continued = whole(head + block + '\n8. 舊的接續編號規則。\n')
    current = whole(head + block + '\n\n## 專案專用\n\n### 專用規則\n\n1. 新規則。\n')
    for name, text, label in (('legacy-rules', legacy_rules, '## 鐵律'),
                              ('continued-rules', continued, '結束標記後接著共用規則編號的清單')):
        _, writes, _, msgs = run(project(name, text))
        if label not in msgs or 'v3 Q58' not in msgs:
            bad.append('標記外的「%s」沒有列成 MIGRATE（v3 Q58）' % label)
        if 'AGENTS.md' in writes:
            bad.append('標記外有「%s」時改寫了 AGENTS.md' % label)
    _, _, _, msgs = run(project('current-rules', current))
    if 'v3 Q58' in msgs:
        bad.append('新版的「### 專用規則」被誤列成 MIGRATE')
    with patch.object(syncer, 'legacy_rule_sections', lambda text: []):
        _, _, _, msgs = run(project('legacy-rules-neg', legacy_rules))
    if 'v3 Q58' in msgs:
        bad.append('負向測試未重現：拿掉舊規則偵測後仍列了 MIGRATE')

    broken = {
        '只有開始標記': head + block.replace(SHARED_END, '') + body,
        '兩個開始標記': head + block + '\n' + block.split('\n', 1)[0] + '\n' + body,
        '結束標記在前': head + SHARED_END + '\n' + block.replace(SHARED_END, '') + '\n' + body,
    }
    for name, text in broken.items():
        plan, writes, _, _ = run(project('broken-%d' % len(bad) + name, text))
        if 'AGENTS.md' in writes or not any('AGENTS.md' in e for e in plan.errors):
            bad.append('標記壞掉沒有 FAIL 或照樣寫入：' + name)

    # 負向：同步器拿掉共用制度這一步時，上面第一個情境必須看得出「沒補上」。
    with patch.object(syncer, 'sync_shared_section', lambda *a, **k: None):
        _, writes, _, _ = run(project('neg', head + body))
    if 'AGENTS.md' in writes:
        bad.append('負向測試未重現：拿掉共用制度同步後仍寫了 AGENTS.md')
    record('FAIL' if bad else 'OK', '同步共用制度', '；'.join(bad) if bad else
           '沒有就插在第一個「## 」前、舊版整段換掉、標記外不動、已是權威版不寫、'
           '3 種壞標記 FAIL 不寫、舊交接段落、「## 鐵律」與接續編號清單列 MIGRATE、新版專用規則不列、'
           'AGENTS.md 先於 skill 入口；2 個負向測試')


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
                            # （測試跟檢查共用行程池）、'misread' 只在完整層的步驟讀了哪些範圍外的文件
    when: str = None        # 'gate'＝骨架與 check_system 都過才跑、'seen'＝骨架過才跑、None＝一定跑
    group: str = None       # None＝自成一組、'main'＝在主行程回放到那裡時才跑、其他＝同名的在同一個行程依序跑
    tier: str = 'quick'     # 'quick'＝每次都跑、'full'＝只在完整驗證跑。部署包程式的情境模擬放 'full'（2026-12-10 Q79），
                            # 結果只隨部署包與工具的程式或機器環境而變，所以不能讀 FULL_INPUT_EXEMPT 列的文件
    slow: int = None        # 慢的先送出，免得最後才開跑、拖長總時間；數字小的先（2026-12-10 實測秒數排的）
    proves: tuple = ()      # 步驟自己停用檢查、重跑反例的項目名稱（F29），紀錄裡要寫到「停用」


PLAN = (
    Step('step_placeholder_list', ('dest', 'seen'), when='gate'),
    Step('step_deploy_shape', ('dest',), when='gate', tier='full'),
    Step('step_codex_windows', ('dest', 'tmp'), when='gate'),
    Step('step_wiring_cwd', ('dest', 'tmp'), when='gate', tier='full'),
    Step('step_portability', ('dest',), when='gate'),
    Step('step_bash32_multibyte', ('dest',), when='gate'),
    Step('step_hook', ('dest', 'tmp'), when='gate', group='hook', tier='full', slow=2),
    Step('step_busy', ('dest', 'work'), when='gate', group='hook', tier='full'),
    Step('step_repo_busy', ('dest',), when='gate'),
    Step('step_version_check', ('work',), when='gate', group='hook', tier='full'),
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
    Step('step_state_exit', ('dest',), tier='full', slow=10),
    Step('step_snapshot_guard', ('dest',), tier='full', slow=7),
    Step('step_deployed_reason_links', ('dest',), tier='full', proves=('專用規則理由連結',)),
    Step('step_deployed_history_pairs', ('dest',), tier='full', slow=6, proves=('專用規則歷史配對',)),
    Step('step_deployed_structure', ('dest',), tier='full', proves=('結構核對',)),
    Step('step_deployed_recipes', ('dest',), tier='full', slow=9, proves=('操作食譜格式',)),
    Step('step_deployed_documents', ('dest', 'tmp'), tier='full', proves=('協作文件之間',)),
    Step('step_verify_state_unfilled', ('dest',)),
    Step('step_git_freshness', ('dest', 'work'), group='hook', tier='full'),
    Step('step_flow_contract', ('dest', 'tmp'), tier='full'),
    Step('step_core_priority', ('dest', 'tmp')),
    Step('step_coordination', ('dest',)),
    Step('step_skill_split', ('dest',)),
    Step('step_shared_rules', ('dest',)),
    Step('step_entry_budget', ('dest', 'tmp')),
    Step('step_skill_rule_map', ('dest',)),
    Step('step_sync_skill_parts', ('dest', 'tmp')),
    Step('step_sync_shared_section', ('dest', 'tmp')),
    Step('step_sync_regions', ('dest', 'tmp')),
    Step('step_sync_scope', ('pre', 'tmp'), tier='full', slow=1),
    Step('step_sync_mode', ('dest', 'tmp'), tier='full'),
    Step('step_architecture_summary', ('dest',)),
    Step('step_deployment_lifecycle', ('tmp',), tier='full'),
    Step('step_tests', ('collect',), group='main'),
    Step('step_dev_layout', (), tier='full'),
    Step('step_kit_source', ()),
    Step('step_generated_copies', ()),
    Step('step_global_skill', ()),
    Step('step_tier_reads', ('misread',), group='main', tier='full'),
    Step('step_disable_proofs', (), group='main'),
)
# 步驟函式分放在這些模組；PLAN 寫函式名，step_function 去找。
CHECK_MODULES = (hooks, documents, deployed, wording,)


def step_function(name):
    found = [space[name] for space in (globals(), *map(vars, CHECK_MODULES)) if name in space]
    if not found:
        raise LookupError('PLAN 列的步驟找不到：' + name)
    return found[0]


FULL_ONLY = frozenset(step.name for step in PLAN if step.tier == 'full')
FULL_STAMP = 'verify-bootstrap-full.json'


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
        return '部署包或工具的程式跟本機上次完整驗證通過時不同'
    if stamp.get('env') != env:
        changed = sorted(k for k in set(env) | set(stamp.get('env') or {}) if (stamp.get('env') or {}).get(k) != env.get(k))
        return '環境跟上次不同：' + '、'.join(changed)
    return None


def read_stamp(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, AttributeError):
        return None


def run_checks(dest, tmp):
    # 測試套件讀來源 repo、用自己的暫存 fixture；其他步驟只改自己那份骨架，所以可以同時跑。
    _run_checks(dest, tmp, verify_jobs())


def _run_checks(dest, tmp, jobs):
    seen = step_regenerate(dest) and step_fill(dest)
    pre = tmp / 'pre-check-system'
    if dest.exists():
        shutil.copytree(dest, pre, symlinks=True)
    else:
        pre.mkdir()
    gate = bool(seen) and step_check_system(dest)
    allowed = {None: True, 'seen': bool(seen), 'gate': gate}
    steps = [(index, step.group, step.name, step.args) for index, step in enumerate(PLAN)
             if allowed[step.when] and (RUN.full or step.tier == 'quick')]
    groups = {}
    for index, group, name, args in steps:
        if group != 'main':
            groups.setdefault(group or name, []).append((index, name, args))
    pooled = sorted(groups, key=lambda key: min(PLAN[index].slow or len(PLAN) for index, _name, _args in groups[key]))
    import run_tests  # tools/ 在 sys.path 上（本檔就在 tools/）
    paths, needs_uv = run_tests.discover(quick=not RUN.full)
    test_batches = run_tests.batches(paths) if RUN.full else [['tests.' + p.stem for p in paths]]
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
        errors = run_tests.registry_errors()

        def collect():
            parts = [part for future in test_futures for part in future.result()]
            report = run_tests.build_report(parts, errors, needs_uv, quick=not RUN.full)
            return subprocess.CompletedProcess(['run_tests.py'], 0 if report['passed'] else 1,
                                               json.dumps(report, ensure_ascii=False),
                                               '' if report['passed'] else ''.join(p[5] for p in parts))
        replayed, misread = {}, []
        for index, group, name, args in steps:
            if group == 'main':
                given = {'collect': collect, 'misread': lambda: misread}
                step_function(name)(*(given[arg]() for arg in args))
                continue
            if index not in replayed:
                for got in futures[group or name].result():
                    replayed[got[0]] = got
            _index, found, text, read = replayed.pop(index)
            misread += ['%s 讀了 %s' % (name, rel) for rel in read]
            sys.stdout.write(text)
            results.extend(found)
        RUN.full_completed = RUN.full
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


def step_disable_proofs():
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


# 鎖檔裡的套件名 → import 名，名字不一樣的才列
DEV_IMPORT_NAMES = {'attrs': ('attr', 'attrs'), 'markdown-it-py': ('markdown_it',),
                   'pytest': ('pytest', '_pytest'), 'rpds-py': ('rpds',)}
# A4 會跑到的程式：只能用標準函式庫，沒裝 uv 的機器也要能驗
DEV_STDLIB_ONLY = ('tools', 'tools/verification', 'src/project_bootstrap')
# 只有這幾支可以用鎖檔裡的套件。其他程式不能 import 它們（A4 才碰不到），
# import 它們的測試要以 raise unittest.SkipTest('needs …') 開頭：run_tests 憑這個標記不跑它們並在報告列出。
# 要多一支就加在這裡，這是刻意留的關卡。
DEV_EXTRAS = ('src/project_bootstrap/mdlinks.py', 'src/project_bootstrap/schema_check.py')


def p1_imports(text):
    """頂層 import 的完整模組名；相對 import 不算。"""
    ast = __import__('ast')
    names = []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and not node.level:
            module = node.module or ''
            names.append(module)
            names += ['%s.%s' % (module, alias.name) for alias in node.names]
    return names


def dev_layout_problems(pyproject, lock, sources, tests=None, extras=DEV_EXTRAS):
    """開發骨架的鎖定與 A4 免安裝。

    只查：最低版本是 3.12、還不是可安裝的包；pyproject 宣告的每個依賴都在 uv.lock；
    鎖檔每個外部套件都有 sha256 與授權；A4 會跑到的程式不 import 鎖檔裡的套件。
    `extras` 列的模組可以用鎖檔套件，但別的程式不能 import 它們，import 它們的測試要在缺套件時
    SkipTest。授權字串對不對、鎖檔是不是最新（用 uv lock --check）、importlib 動態載入，這裡看不出來。
    """
    import tomllib  # 標準庫，3.11 起有；放這裡，舊版 Python 才看得到檔頭的版本訊息
    try:
        meta, locked = tomllib.loads(pyproject), tomllib.loads(lock)
    except tomllib.TOMLDecodeError as exc:
        return ['pyproject.toml 或 uv.lock 不是合法的 TOML：%s' % exc]
    bad = []
    project = meta.get('project', {})
    if project.get('requires-python') != '>=3.12':
        bad.append('pyproject 的 requires-python 不是 >=3.12')
    if meta.get('tool', {}).get('uv', {}).get('package') is not False:
        bad.append('pyproject 沒寫 [tool.uv] package = false（打包屬 P2）')
    wanted = project.get('dependencies', []) + [d for group in meta.get('dependency-groups', {}).values()
                                                  for d in group]
    declared = {re.match(r'[A-Za-z0-9_.-]+', d).group(0) for d in wanted}
    packages = {p['name']: p for p in locked.get('package', [])}
    if not declared:
        bad.append('pyproject 沒有宣告任何依賴')
    for name in sorted(declared - set(packages)):
        bad.append('依賴沒進 uv.lock：' + name)
    licenses = meta.get('tool', {}).get('project-bootstrap', {}).get('licenses', {})
    external = {name: p for name, p in packages.items() if 'registry' in p.get('source', {})}
    if 'project-bootstrap' not in packages:
        bad.append('uv.lock 沒有本專案自己')
    for name, p in sorted(external.items()):
        artifacts = p.get('wheels', []) + ([p['sdist']] if 'sdist' in p else [])
        if not artifacts or not all(a.get('hash', '').startswith('sha256:') for a in artifacts):
            bad.append('鎖檔套件沒有 sha256：' + name)
        if name not in licenses:
            bad.append('鎖檔套件沒登記授權：' + name)
    for name in sorted(set(licenses) - set(external)):
        bad.append('授權表有鎖檔沒有的套件：' + name)
    forbidden = set()
    for name in packages:
        forbidden.update(DEV_IMPORT_NAMES.get(name, (name.replace('-', '_'),)))
    forbidden.discard('project_bootstrap')
    extra_modules = {path[len('src/'):-len('.py')].replace('/', '.') for path in extras}
    for path in extras:
        if path not in sources:
            bad.append('DEV_EXTRAS 列的模組不存在：' + path)
    for kind, files in (('程式', sources), ('測試', tests or {})):
        for path, text in sorted(files.items()):
            try:
                names = p1_imports(text)
            except SyntaxError:
                bad.append('解析失敗：' + path)
                continue
            reaches = sorted({n for n in names if n in extra_modules or n.rsplit('.', 1)[0] in extra_modules})
            if kind == '程式' and path not in extras:
                for name in names:
                    if name.split('.')[0] in forbidden:
                        bad.append('A4 會跑到的程式 import 了外部套件：%s（%s）' % (path, name))
                if reaches:
                    bad.append('A4 會跑到的程式 import 了用外部套件的模組：%s（%s）' % (path, '、'.join(reaches)))
            if kind == '測試' and reaches and "raise unittest.SkipTest('needs " not in text:
                bad.append('測試 import 用外部套件的模組卻沒有缺套件時 SkipTest：' + path)
    return bad


def step_dev_layout():
    try:
        pyproject = read_lf(ROOT / 'pyproject.toml')
        lock = read_lf(ROOT / 'uv.lock')
    except OSError as exc:
        record('FAIL', '開發骨架', '讀不到 pyproject.toml 或 uv.lock：%s' % exc)
        return
    sources = {}
    for folder in DEV_STDLIB_ONLY:
        for path in sorted((ROOT / folder).glob('*.py')):
            if not path.name.startswith('test_'):
                sources[path.relative_to(ROOT).as_posix()] = read_lf(path)
    tests = {path.relative_to(ROOT).as_posix(): read_lf(path) for path in sorted((ROOT / 'tests').glob('test_*.py'))}
    bad = dev_layout_problems(pyproject, lock, sources, tests)
    cases = []
    if not bad:
        first = sorted(path for path in sources if path not in DEV_EXTRAS)[0]
        skip_test = next(path for path, text in tests.items() if 'project_bootstrap.mdlinks' in text)

        def lock_block(name, change):
            start = lock.index('\n[[package]]\nname = "%s"\n' % name)
            end = lock.find('\n[[package]]\n', start + 1)
            end = len(lock) if end == -1 else end
            return lock[:start] + change(lock[start:end]) + lock[end:]
        cases = [
            ('依賴沒進鎖檔', dev_layout_problems(pyproject, lock_block('jsonschema', lambda b: ''), sources)),
            ('鎖檔少 sha256', dev_layout_problems(pyproject, lock_block(
                'attrs', lambda b: b.replace('sha256:', 'md5:')), sources)),
            ('授權表少一個', dev_layout_problems(pyproject.replace('\npytest = "MIT"\n', '\n', 1), lock, sources)),
            ('最低版本改 3.11', dev_layout_problems(pyproject.replace('">=3.12"', '">=3.11"', 1), lock, sources)),
            ('拿掉 package = false', dev_layout_problems(pyproject.replace('package = false', '', 1), lock, sources)),
            ('驗證器 import jsonschema', dev_layout_problems(pyproject, lock, dict(
                sources, **{first: sources[first] + '\nimport jsonschema\n'}))),
            ('驗證器 from markdown_it import', dev_layout_problems(pyproject, lock, dict(
                sources, **{first: sources[first] + '\nfrom markdown_it.token import Token\n'}))),
            ('一般模組 import 用外部套件的模組', dev_layout_problems(pyproject, lock, dict(
                sources, **{first: sources[first] + '\nfrom project_bootstrap import mdlinks\n'}), tests)),
            ('測試沒有缺套件時 SkipTest', dev_layout_problems(pyproject, lock, sources, dict(
                tests, **{skip_test: tests[skip_test].replace("raise unittest.SkipTest('needs ", "raise unittest.SkipTest('x ")}))),
            ('DEV_EXTRAS 列了不存在的模組', dev_layout_problems(pyproject, lock, sources, tests,
                                                         DEV_EXTRAS + ('src/project_bootstrap/gone.py',))),
        ]
        for name, problems in cases:
            if not problems:
                bad.append('負向測試未擋：' + name)
    record('FAIL' if bad else 'OK', '開發骨架', '；'.join(bad) if bad else
           'pyproject 依賴都在 uv.lock、%d 個外部套件都有 sha256 與授權、最低 Python 3.12；'
           '%d 支程式除 %d 支指定模組外只用標準函式庫，且不 import 那幾支；import 它們的測試缺套件時 SkipTest；'
           '%d 個負向測試（鎖檔是否最新要另跑 uv lock --check，本項不需要 uv）' % (
               len(re.findall(r'source = \{ registry = ', lock)), len(sources), len(DEV_EXTRAS), len(cases)))


def bootstrap_source_problems(build_kit, files, installer, sync, current):
    """bootstrap.py 必須等於 build_kit 的生成結果（v3 Q49）。

    來源有三個：src/kit 的範本與 owners.json、src/project_bootstrap/installer.py、
    tools/sync_project.py 的合併函式。任何一個改了沒重生都要擋，手改產物也要擋。
    """
    owners = json.loads(read_lf(ROOT / 'src/kit/owners.json'))['files']
    try:
        built = build_kit.build_bootstrap(files, installer, sync, owners)
    except (build_kit.KitError, SyntaxError) as exc:
        return ['生不出 bootstrap.py：%s' % exc]
    if built != current:
        return ['bootstrap.py 與來源生成結果不同；改來源後跑 python3 -X utf8 tools/build_kit.py，不要手改 bootstrap.py']
    return []


def kit_source_problems(build_kit, prose, files, retired_exists):
    """src/kit 生得出部署包全文、範本集合等於 EXPECTED，而且 PROJECT-BOOTSTRAP.md 沒被放回來。

    部署包全文只在記憶體生成（kit_text，v3 Q50）；那個檔放回來就多一份會過期的範本副本。
    範本內容對不對由本檔其他各項驗。
    """
    try:
        build_kit.build(prose, files)
    except build_kit.KitError as exc:
        return ['src/kit 生不出部署包：%s' % exc]
    bad = []
    if retired_exists:
        bad.append('PROJECT-BOOTSTRAP.md 已退休（v3 Q50），不要提交回來；說明在 src/kit/kit.md')
    if set(files) != EXPECTED:
        bad.append('src/kit/files 的範本與 EXPECTED 不同：缺 %s 多 %s'
                   % (sorted(EXPECTED - set(files)), sorted(set(files) - EXPECTED)))
    return bad


def step_generated_copies():
    """範本裡的兩份產生副本都還跟來源一致（通則 1、通則 4）。

    `ARCHITECTURE.md` 的共用結構段是 kit.md 第 2 節的副本，Codex 指標檔的 description 是
    權威版 frontmatter 的副本。兩份都曾經是手抄的，抄完就各自演進——指標檔的版本標記
    2026-12-08 盤點時還停在 2026-11-13。這一項釘住「改了來源沒重生」會被看見。
    """
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import build_kit
        prose, files = build_kit.load_raw()
    except Exception as exc:
        record('FAIL', '範本裡的產生副本', '讀不到來源：%s' % exc)
        return
    finally:
        sys.path.remove(str(ROOT / 'tools'))
    bad = []
    if build_kit.stamp_structure(files, prose) != files[build_kit.STRUCTURE_FILE]:
        bad.append('%s 的共用結構段跟 kit.md 第 2 節不一致：跑 tools/build_kit.py' % build_kit.STRUCTURE_FILE)
    if build_kit.stamp_pointer(files) != files[build_kit.POINTER]:
        bad.append('%s 的 description 跟權威版不一致：跑 tools/build_kit.py' % build_kit.POINTER)
    copy = build_kit.structure_copy(prose)
    for token in ('owners.json', '見 3.'):
        if token in copy:
            bad.append('共用結構段還留著部署專案讀不到的「%s」' % token)
    if '### 文件' not in copy or '### 機制' not in copy:
        bad.append('共用結構段少了文件表或機制表')
    # 負向：來源改了而副本沒跟上，兩項都要看得出來
    stale_prose = prose.replace('### 放哪裡、怎麼命名', '### 放哪裡、怎麼命名（改過）', 1)
    if build_kit.stamp_structure(files, stale_prose) == files[build_kit.STRUCTURE_FILE]:
        bad.append('負向測試未重現：kit.md 第 2 節改了，共用結構段卻顯示一致')
    stale = dict(files)
    stale[build_kit.AUTHORITY] = stale[build_kit.AUTHORITY].replace('description: ', 'description: 改過的 ', 1)
    if build_kit.stamp_pointer(stale) == files[build_kit.POINTER]:
        bad.append('負向測試未重現：權威版 description 改了，指標檔卻顯示一致')
    # 負向：第 2 節留著需求編號時，產生副本必須失敗而不是默默發出去
    try:
        build_kit.structure_copy(prose.replace('### 機制', '### 機制 照 F99 做', 1))
        bad.append('負向測試未重現：第 2 節的句子裡多一個需求編號仍生得出副本')
    except Exception:
        pass
    record('FAIL' if bad else 'OK', '範本裡的產生副本', '；'.join(bad) if bad else
           'ARCHITECTURE 共用結構段是 kit.md 第 2 節的副本（%d 行，沒有需求編號、章節號與範本自己的檔名）、'
           'Codex 指標檔的 description 取自權威版 frontmatter；3 個負向測試' % len(copy.split('\n')))


def step_kit_source():
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import build_kit
        prose, files = build_kit.load_source()
    except (ImportError, OSError) as exc:
        record('FAIL', '部署包由來源生成', '讀不到 tools/build_kit.py 或 src/kit：%s' % exc)
        return
    except Exception as exc:  # build_kit.KitError（例如範本少了 .tmpl）
        record('FAIL', '部署包由來源生成', str(exc))
        return
    finally:
        sys.path.remove(str(ROOT / 'tools'))
    retired = KIT.exists()
    bad = kit_source_problems(build_kit, prose, files, retired)
    cases = []
    if not bad:
        name = 'AGENTS.md'
        directive = '<!-- kit-file: %s -->' % name
        cases = [
            ('部署包又被放回來', kit_source_problems(build_kit, prose, files, True)),
            ('多一個沒用到的範本', kit_source_problems(build_kit, prose, dict(files, **{'extra.md': 'x\n'}), retired)),
            ('kit.md 指到不存在的範本', kit_source_problems(build_kit, prose.replace(
                directive, '<!-- kit-file: missing.md -->', 1), files, retired)),
            ('同一個範本用兩次', kit_source_problems(build_kit, prose.replace(
                '<!-- kit-file: CLAUDE.md -->', directive, 1), files, retired)),
            ('範本少了結尾換行', kit_source_problems(build_kit, prose, dict(files, **{name: files[name][:-1]}), retired)),
            ('範本含收尾圍籬', kit_source_problems(build_kit, prose, dict(
                files, **{'.gitattributes': files['.gitattributes'] + '````\n'}), retired)),  # 3.13 用四個反引號圍
            ('範本集合少一個', kit_source_problems(build_kit, prose.replace(
                '<!-- kit-file: .gitattributes -->\n', '', 1),
                {k: v for k, v in files.items() if k != '.gitattributes'}, retired)),
        ]
        for label, problems in cases:
            if not problems:
                bad.append('負向測試未擋：' + label)
    record('FAIL' if bad else 'OK', '部署包由來源生成', '；'.join(bad) if bad else
           'src/kit（kit.md＋%d 個 .tmpl 範本）生得出部署包全文，PROJECT-BOOTSTRAP.md 沒被放回來；'
           '%d 個負向測試（只證明全文生得出來，範本內容由其他各項驗）' % (len(files), len(cases)))
    installer = read_lf(ROOT / 'src/project_bootstrap/installer.py')
    sync = read_lf(ROOT / 'tools/sync_project.py')
    current = read_lf(ROOT / 'bootstrap.py') if (ROOT / 'bootstrap.py').exists() else ''
    bad = bootstrap_source_problems(build_kit, files, installer, sync, current)
    cases = []
    if not bad:
        cases = [
            ('手改 bootstrap.py', bootstrap_source_problems(build_kit, files, installer, sync,
                                                           current.replace('不碰網路', '不碰網際網路', 1))),
            ('改範本沒重生', bootstrap_source_problems(build_kit, dict(files, **{'CLAUDE.md': files['CLAUDE.md'] + 'x\n'}),
                                                    installer, sync, current)),
            ('改 installer.py 沒重生', bootstrap_source_problems(build_kit, files, installer + '\n# x\n', sync, current)),
            ('改 sync_project.py 的合併函式沒重生', bootstrap_source_problems(
                build_kit, files, installer, sync.replace("BUSY_FIELD = '", "BUSY_FIELD = ' ", 1), current)),
            ('sync_project.py 少一個共用函式', bootstrap_source_problems(
                build_kit, files, installer, sync.replace('def ensure_progress_heading(', 'def ensure_progress_heading_x(', 1), current)),
        ]
        bad = ['bootstrap.py 負向測試未擋：' + label for label, problems in cases if not problems]
    record('FAIL' if bad else 'OK', '安裝程式由來源生成', '；'.join(bad) if bad else
           'bootstrap.py 與 src/kit、installer.py、sync_project.py 的生成結果逐位元組相同；%d 個負向測試'
           '（安裝、更新與換行的行為由 tests/test_bootstrap_repo.py 實跑）' % len(cases))
    # 2026-12-07 專用規則 5：每個共用檔的 source 標記都等於 VERSION（I1、F32），由 build_kit 照 VERSION 寫入。
    version = read_lf(ROOT / 'VERSION').strip()
    owners = json.loads(read_lf(ROOT / 'src/kit/owners.json'))['files']
    bad = build_kit.marker_problems(files, owners, version)
    cases = []
    if not bad:
        hook = '.claude/hooks/git-freshness.sh'
        cases = [
            ('hook 標記落後', build_kit.marker_problems(
                dict(files, **{hook: files[hook].replace('v' + version, 'v2000-01-01', 1)}), owners, version)),
            ('制度擁有的檔拿掉標記', build_kit.marker_problems(
                dict(files, **{hook: files[hook].replace('source: src/kit v', 'from v', 1)}), owners, version)),
            ('專案擁有的檔帶了舊標記', build_kit.marker_problems(
                dict(files, **{'README.md': files['README.md'] + '<!-- source: src/kit v2000-01-01 -->\n'}),
                owners, version)),
        ]
        bad = ['負向測試未擋：' + label for label, problems in cases if not problems]
        if build_kit.marker_problems(dict(files, **{'.claude/settings.json': '{}\n'}), owners, version):
            bad.append('誤報：JSON 接線沒有標記也該放行')
    marked = sum(1 for text in files.values() if build_kit.MARKER.search(text))
    record('FAIL' if bad else 'OK', '共用檔版本標記', '；'.join(bad) if bad else
           '%d 個範本的 source 標記都等於 VERSION %s，制度擁有的檔都有標記；%d 個負向測試、1 個放行對照'
           '（只證明標記一致，接棒者會不會報出版本由期 3 的情境驗）' % (marked, version, len(cases)))


GLOBAL_SKILL_DIRS = ('.claude/skills/handoff', '.codex/skills/handoff')


def global_skill_problems(home, templates):
    """家目錄的兩份全域 handoff skill 跟部署包範本比對（2026-11-18 使用者指定）。

    回傳 (已安裝的目錄, 問題)。templates 是 {檔名: 內容}，取自 src/kit 的
    `.claude/skills/handoff/*.tmpl`（這七個範本沒有佔位符，部署出去就是原文）。
    比對整份內容而不只看 `source:` 版本號：同版號但內容不同也算過期。
    """
    installed, problems = [], []
    for rel in GLOBAL_SKILL_DIRS:
        folder = home / rel
        if not folder.is_dir():
            continue
        installed.append('~/' + rel)
        stale = []
        for name, text in sorted(templates.items()):
            try:
                same = (folder / name).read_text(encoding='utf-8') == text
            except (OSError, UnicodeDecodeError):
                same = False
            if not same:
                stale.append(name)
        if stale:
            # 全域副本可能還是 2026-12-08 改名前的標記，兩種都認。
            found = re.search(r'source: (?:src/kit|PROJECT-BOOTSTRAP\.md) v([0-9][0-9.-]*)',
                              (folder / 'SKILL.md').read_text(encoding='utf-8', errors='replace')
                              if (folder / 'SKILL.md').is_file() else '')
            problems.append('~/%s 是 %s，跟部署包不同的檔：%s' % (
                rel, found.group(1) if found else '版本不明', '、'.join(stale)))
    return installed, problems


def step_global_skill():
    """只提醒、不影響結束碼（使用者 2026-11-18 選定）；兩份都沒裝印 skip。"""
    title = '全域 handoff skill 跟部署包同版'
    folder = ROOT / 'src/kit/files/.claude/skills/handoff'
    templates = {p.name[:-len('.tmpl')]: p.read_text(encoding='utf-8')
                 for p in sorted(folder.glob('*.tmpl'))}
    with tempfile.TemporaryDirectory() as raw:
        fake = pathlib.Path(raw)
        good = fake / GLOBAL_SKILL_DIRS[0]
        good.mkdir(parents=True)
        for name, text in templates.items():
            (good / name).write_bytes(text.encode('utf-8'))
        cases = [('同內容被當成過期', global_skill_problems(fake, templates)[1] == [])]
        (good / 'env.md').write_bytes((templates['env.md'] + '\n舊內容\n').encode('utf-8'))
        cases.append(('同版號但內容不同沒抓到', global_skill_problems(fake, templates)[1] != []))
        (good / 'env.md').unlink()
        cases.append(('少一個檔沒抓到', global_skill_problems(fake, templates)[1] != []))
        empty = fake / 'empty'
        empty.mkdir()
        cases.append(('沒裝被當成已裝', global_skill_problems(empty, templates)[0] == []))
    bad = [label for label, ok in cases if not ok]
    if bad:
        record('FAIL', title, '負向測試未擋：' + '、'.join(bad))
        return
    installed, problems = global_skill_problems(pathlib.Path.home(), templates)
    if not installed:
        record('SKIP', title, '本機沒有 ~/%s 也沒有 ~/%s' % GLOBAL_SKILL_DIRS)
    elif problems:
        record('NOTE', title, '；'.join(problems) + '。要重裝：把 src/kit/files/.claude/skills/handoff/ '
               '的七個範本去掉 .tmpl 覆蓋過去（%d 個負向測試）' % len(cases))
    else:
        record('OK', title, '%s 七個檔跟部署包逐字相同；%d 個負向測試' % ('、'.join(installed), len(cases)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--quiet', action='store_true',
                    help='只印摘要及 FAIL／SKIP；仍執行全部檢查，結束碼不變')
    ap.add_argument('--staged', action='store_true',
                    help='B7 提交前拒絕未暫存或未追蹤檔，驗證實際 staged 候選')
    ap.add_argument('--keep', action='store_true', help='保留產生的骨架，印出路徑')
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--full', action='store_true', help='一定跑完整驗證（變異測試用）')
    mode.add_argument('--quick', action='store_true', help='只跑快速驗證；完整驗證需要卻沒跑時判定未驗證')
    args = ap.parse_args()
    RUN.quiet = args.quiet
    RUN.staged = args.staged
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

    RUN.full_completed = False
    inputs, env = full_inputs_digest(), environment_fingerprint()
    stamp_path = full_stamp_path()
    stamp = read_stamp(stamp_path) if stamp_path else None
    reason = '加了 --full' if args.full else why_full(stamp, inputs, env)
    RUN.full = reason is not None and not args.quick
    if RUN.full:
        print('[mode] 完整驗證：%s' % reason)
    elif reason:
        print('[mode] 快速驗證（--quick）；完整驗證需要卻沒跑：%s' % reason)
    else:
        print('[mode] 快速驗證：部署包測試沿用本機 %s 的完整驗證（輸入與環境相同）' % stamp.get('at', '?'))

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
    if not RUN.full and reason:
        print('判定：未驗證——快速驗證 %d 項全部通過，但完整驗證需要卻沒跑（%s）' % (len(results), reason))
        return 1
    if RUN.full:
        if RUN.full_completed and stamp_path and inputs and inputs == full_inputs_digest():
            stamp_path.write_text(json.dumps({'inputs': inputs, 'env': env, 'at': datetime.datetime.now().astimezone()
                                              .strftime('%Y-%m-%d %H:%M %z')}, ensure_ascii=False), encoding='utf-8')
        print('判定：通過——部署包驗證 %d 項全部通過' % len(results))
        return 0
    print('判定：通過——快速驗證 %d 項全部通過；部署包測試沿用本機 %s 的完整驗證（輸入與環境相同）'
          % (len(results), stamp.get('at', '?')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
