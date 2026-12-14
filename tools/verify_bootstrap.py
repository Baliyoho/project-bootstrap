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

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT / 'tools') not in sys.path:   # 用檔案路徑載入本檔時（測試），tools/ 不在 sys.path 上
    sys.path.insert(0, str(ROOT / 'tools'))
from verification.reads import exempt_reads, is_exempt  # noqa: E402
# 部署包的全文（kit.md＋範本）每次從 src/kit 在記憶體生成（v3 Q50）；KIT 只剩一個名字，
# 用來擋有人把 PROJECT-BOOTSTRAP.md 放回來。
KIT = ROOT / 'PROJECT-BOOTSTRAP.md'
_KIT_TEXT = None


def kit_text():
    global _KIT_TEXT
    if _KIT_TEXT is None:
        sys.path.insert(0, str(ROOT / 'tools'))
        try:
            import build_kit
        finally:
            sys.path.remove(str(ROOT / 'tools'))
        _KIT_TEXT = build_kit.kit_text()
    return _KIT_TEXT

# 第 3 節應該產出的檔案。少一份就是有人刪了範本卻沒發現；多一份就把它加進來。
EXPECTED = {
    'AGENTS.md', 'ARCHITECTURE.md', 'CLAUDE.md', 'HANDOFF.md', 'README.md',
    'docs/roadmap.md', 'docs/rationale.md', 'docs/history.md', 'docs/glossary.md',
    '.claude/skills/handoff/SKILL.md', '.claude/skills/handoff/mode-a.md',
    '.claude/skills/handoff/mode-a-stop.md', '.claude/skills/handoff/mode-b.md',
    '.claude/skills/handoff/mode-0.md', '.claude/skills/handoff/reasons.md',
    '.claude/skills/handoff/env.md',
    '.claude/settings.json',
    '.claude/hooks/git-freshness.sh', '.claude/hooks/pre-push-handoff.sh',
    '.codex/hooks.json', '.codex/rules/handoff.rules', '.agents/skills/handoff/SKILL.md',
    '.claude/hooks/codex-hook.cmd',
    '.gitignore', '.gitattributes',
    'tools/check_system.py', 'tools/verify_state.py',
}

# 模擬部署訪談的答案。值要「像真的」——URL 型佔位符填壞會誤觸 check_system 的死連結檢查。
ANSWERS = {
    'PROJECT_NAME': '驗證用假專案',
    'ONELINER': '這是 verify_bootstrap.py 生成的測試骨架，不是真專案',
    'GH_OWNER': 'example-owner',
    'GH_REPO': 'example-repo',
    'GH_VISIBILITY': 'private',
    'LANG': '繁體中文',
    'TZ': 'Asia/Taipei',
    'TODAY': date.today().isoformat(),
    'SECRETS': '`.env`',
    'RUNTIME_DIRS': '`data/`',
    'STACK_DIRS': '`src/`',
    'VERIFY_TARGETS': '健康檢查 API',
}
# 與 check_system.py 的佔位符檢查同一套語法：雙大括號＋全大寫底線。放寬會誤判 verify_state.py
# 範本裡的 docker `--format '{{ .Names }}'`——那不是待填的洞。
PLACEHOLDER_RE = re.compile(r'\{\{([A-Z][A-Z0-9_]{1,40})\}\}')
HEAD_RE = re.compile(r'^### 3\.\d+ ')
FENCE_RE = re.compile(r'^(`{3,})(\w*)\s*$')

# 測試用的全域 git 設定：只關掉自動維護（2026-11-06）。
# Git 2.54（macOS 的 Apple Git-157）每次 commit／push 後都會 `git maintenance run --auto --detach`，
# 小 repo 也做 geometric repack 並寫 MIDX。背景打包跟緊接的本機 clone 撞在一起時，
# clone 會因為要硬連結的鬆散物件已經被打包刪掉而失敗（R03 owner 情境在 Mac 上約一半機率）。
# 不能用 GIT_CONFIG_COUNT：本機 push 啟動遠端 receive-pack 時 git 會清掉那組變數，
# origin 那一端看不到；GIT_CONFIG_GLOBAL 指向的檔案兩端都讀得到。
_GITCONFIG_DIR = tempfile.mkdtemp(prefix='verify-gitconfig-')
atexit.register(shutil.rmtree, _GITCONFIG_DIR, True)
_GITCONFIG = os.path.join(_GITCONFIG_DIR, 'gitconfig')
with open(_GITCONFIG, 'w', encoding='utf-8', newline='') as _f:
    _f.write('[maintenance]\n\tauto = false\n')

# 部署 hook 的開關（BOOTSTRAP_VERSION_CHECK 等）一律不從外面繼承，要用的步驟自己放：
# 2026-12-09 F52 本 repo 那一格，受測環境帶著 BOOTSTRAP_VERSION_CHECK=off，「骨架版本落後偵測」
# 的落後情境跟著閉嘴而判 FAIL——測試結果取決於誰在跑，跟下面 TOOL_VARS 是同一種毛病。
GIT_ENV = dict(
    {k: v for k, v in os.environ.items() if not k.startswith('BOOTSTRAP_')},
    GIT_AUTHOR_NAME='verify', GIT_AUTHOR_EMAIL='verify@example.com',
    GIT_COMMITTER_NAME='verify', GIT_COMMITTER_EMAIL='verify@example.com',
    GIT_CONFIG_GLOBAL=_GITCONFIG, GIT_CONFIG_SYSTEM=os.devnull,
)

# 工具身分的環境變數簽章（2026-10-31）。測 hook 的「同工具／不同工具」分支時必須先把
# 它們全部清掉再按情境放回去：verify 自己就跑在某個工具裡，os.environ 會把 CLAUDECODE
# 之類的變數帶進來，不清就變成「只有在某個工具上跑才會過」的測試——而「變數會被繼承、
# 會說謊」正是這段邏輯要擋的那件事，測試自己踩進去就什麼都證明不了。
TOOL_VARS = ('CLAUDECODE', 'AI_AGENT', 'CODEX_VERSION', 'CODEX_SESSION_ID',
             'CODEX_THREAD_ID', 'CODEX_CI')


def tool_env(**extra):
    env = {k: v for k, v in GIT_ENV.items() if k not in TOOL_VARS}
    env.update(extra)
    return env


results = []  # (status, 標題, 說明)  status: OK / FAIL / SKIP
QUIET = False
# False＝快速驗證：只查本 repo 現況與範本文字，部署包的情境測試與昂貴的反例留給完整驗證（2026-12-10 Q79）。
FULL = True
FULL_COMPLETED = False  # 完整驗證的排程真的跑完才設，main 才寫本機紀錄
STAGED = False


def record(status, title, detail=''):
    results.append((status, title, detail))
    if QUIET and status == 'OK':  # NOTE 跟 FAIL／SKIP 一樣在 --quiet 下照印
        return
    icon = {'OK': '  ok  ', ' FAIL ': ' FAIL ', 'FAIL': ' FAIL ', 'SKIP': ' skip ', 'NOTE': ' 提醒 '}[status]
    print(f'[{icon}] {title}{("  — " + detail) if detail else ""}')


def run(cmd, cwd=None, stdin=None, env=None):
    return subprocess.run(
        cmd, cwd=cwd, input=stdin, capture_output=True, text=True,
        encoding='utf-8', errors='replace', env=env or GIT_ENV,
    )


def git(args, cwd):
    return run(['git', *args], cwd=cwd)


def crlf_count(path):
    data = path.read_bytes()
    return data.count(b'\r\n')


_bash = False


def find_bash():
    """找一個看得懂 Windows 路徑的 bash。

    不能只用 shutil.which('bash')：Windows 上那常常是 WSL 的 bash，它讀不到 C:\\ 路徑，
    於是每個 hook 情境都回 1，看起來像 hook 壞了。用實際探測一個已知存在的檔案來篩掉它。
    """
    global _bash
    if _bash is not False:
        return _bash
    cands = []
    git_exe = shutil.which('git')
    if git_exe:                                   # Git for Windows：cmd/git.exe → bin/bash.exe
        base = pathlib.Path(git_exe).resolve().parent.parent
        cands += [base / 'bin' / 'bash.exe', base / 'usr' / 'bin' / 'bash.exe']
    found = shutil.which('bash')
    if found:
        cands.append(pathlib.Path(found))
    cands.append(pathlib.Path(r'C:\Program Files\Git\bin\bash.exe'))
    for c in cands:
        if not c.exists():
            continue
        probe = subprocess.run(
            [str(c), '-c', f'test -f "{(ROOT / "src/kit/kit.md").as_posix()}"'], capture_output=True)
        if probe.returncode == 0:
            _bash = str(c)
            return _bash
    _bash = None
    return None


def read_lf(path, encoding='utf-8'):
    """讀檔，不做換行轉換（等同 Path.read_text(newline='')，但不需要 3.13）。

    不要改回 `Path.read_text(..., newline='')`：那個參數 3.13 才有，低於 MIN_PY 的 Python
    會跑到那一行才炸（查核報告 F14）。`open()` 的 newline 參數一直都有。
    """
    with open(path, encoding=encoding, newline='') as fh:
        return fh.read()


def write_lf(path, text, encoding='utf-8'):
    """寫檔，不做換行轉換（`Path.write_text` 的 newline 參數要 3.10，見 read_lf）。"""
    with open(path, 'w', encoding=encoding, newline='') as fh:
        fh.write(text)


# ── 1. 重生骨架 ────────────────────────────────────────────────
SKILL_DIR = '.claude/skills/handoff/'
# 入口排最前、新寫的正常路徑摘要排最後：下面依標題找段落的檢查（「### A5 」之類）要先碰到
# 逐字搬來的原文，摘要另外由「skill 拆分」那一項守。
SKILL_FILES = ('SKILL.md', 'mode-a-stop.md', 'mode-b.md', 'mode-0.md', 'reasons.md', 'env.md', 'mode-a.md')
SKILL_ROUTINE = ('SKILL.md', 'mode-a.md')       # 正常接棒要讀的兩個檔
SKILL_FILE_LIMIT = 12000   # 入口與 mode-a.md 以外，每個檔的上限（範本說明第 2 節 handoff skill 的膨脹控制，2026-12-09 Q67）
SKILL_ROUTINE_LIMIT = 6000                       # skill 拆分設計稿第 3 節（2026-11-10）。v3 起 skill 是碰到才讀的參考檔（D12），這個上限只守它的大小


def skill_text(dest):
    """整個 handoff skill 目錄的文字。2026-11-10 拆成六個檔之後，內容檢查看的是目錄而不是入口。"""
    return '\n'.join(read_lf(dest / (SKILL_DIR + name)) for name in SKILL_FILES)


def extract(dest, text=None):
    lines = (kit_text() if text is None else text).split('\n')
    heads = [i for i, ln in enumerate(lines) if HEAD_RE.match(ln)]
    written = set()
    for n, i in enumerate(heads):
        end = heads[n + 1] if n + 1 < len(heads) else len(lines)
        paths = [p for p in re.findall(r'`([^`]+)`', lines[i]) if '.' in p or '/' in p]
        if not paths:
            continue                       # 例：3.20 是慣例說明，不是檔案
        # 一節裡的圍籬區塊依序對應標題上的檔名；區塊比檔名少就全部沿用第一個
        # （多數節是一個檔、一個區塊）。不要在這支腳本裡合成範本內容：那等於讓範本有第二個家。
        blocks, j = [], i
        while j < end:
            m = FENCE_RE.match(lines[j])
            if not m:
                j += 1
                continue
            fence = m.group(1)
            k, body = j + 1, []
            while k < end and lines[k].rstrip() != fence:
                body.append(lines[k])
                k += 1
            blocks.append('\n'.join(body) + '\n')
            j = k + 1
        if not blocks:
            continue
        for n_p, p in enumerate(paths):
            f = dest / p
            f.parent.mkdir(parents=True, exist_ok=True)
            with open(f, 'w', encoding='utf-8', newline='') as fh:
                fh.write(blocks[n_p] if n_p < len(blocks) else blocks[0])
            written.add(p)
    return written


def expected_gaps(written, expected=None):
    """重生出來的檔跟 EXPECTED 比：回傳 (缺少的, 多出的)。"""
    expected = EXPECTED if expected is None else expected
    return expected - written, written - expected


def step_regenerate(dest):
    written = extract(dest)
    missing, extra = expected_gaps(written)
    # 反例：少一個檔、多一個檔都要被看出來（F29：骨架完整時這項本來沒有東西可抓）。
    sample = sorted(EXPECTED)[0]
    if expected_gaps(EXPECTED - {sample}) != ({sample}, set()) or \
            expected_gaps(EXPECTED | {'probe-extra.md'}) != (set(), {'probe-extra.md'}):
        record('FAIL', '重生骨架', '反例沒被抓到：少一個檔或多一個檔都該報出來')
        return False
    if missing or extra:
        detail = ''
        if missing:
            detail += f'缺少 {sorted(missing)}'
        if extra:
            detail += f' 多出 {sorted(extra)}（新範本記得加進 EXPECTED）'
        record('FAIL', '重生骨架', detail.strip())
        return False
    record('OK', '重生骨架', f'{len(written)} 檔與 EXPECTED 一致')
    return True


# ── 2. 填佔位符 ────────────────────────────────────────────────
def ignore_rules(answer):
    """訪談的 Markdown 路徑清單 → .gitignore 的每行一個 pattern。"""
    rules = re.findall(r'`([^`]+)`', answer) or answer.splitlines()
    rules = [r.strip() for r in rules]
    if not rules or any(not r.strip() or r.startswith('!') or '\n' in r or '\r' in r for r in rules):
        raise ValueError('ignore 訪談須是非空且不含 ! 的路徑清單')
    return '\n'.join(r.strip() for r in rules)


def fill_tree(dest, answers):
    """把 dest 底下的佔位符換成訪談答案。回傳 (訪談表沒有的名字, 見過的名字, 替換處數, 仍有殘留的檔)。"""
    unknown, seen, filled = set(), set(), 0
    for f in sorted(dest.rglob('*')):
        if not f.is_file():
            continue
        text = f.read_text(encoding='utf-8')
        if '{' not in text:
            continue

        def sub(m):
            key = m.group(1)
            seen.add(key)
            if key not in answers:
                unknown.add(key)
                return f'UNKNOWN_{key}'
            return ignore_rules(answers[key]) if f.name == '.gitignore' and key in ('SECRETS', 'RUNTIME_DIRS') else answers[key]

        new, n = PLACEHOLDER_RE.subn(sub, text)
        if n:
            filled += n
            with open(f, 'w', encoding='utf-8', newline='') as fh:
                fh.write(new)
    left = [
        f.relative_to(dest).as_posix()
        for f in dest.rglob('*')
        if f.is_file() and PLACEHOLDER_RE.search(f.read_text(encoding='utf-8'))
    ]
    return unknown, seen, filled, left


def step_fill(dest, answers=None, report=True):
    answers = ANSWERS if answers is None else answers
    # 反例：訪談表沒有的佔位符要被報出來（F29：範本與訪談表一致時這項本來沒有東西可抓）。
    probe = pathlib.Path(tempfile.mkdtemp(prefix='fill-probe-'))
    try:
        write_lf(probe / 'probe.md', '{{ZZZ_PROBE}}\n')
        caught = fill_tree(probe, answers)[0] == {'ZZZ_PROBE'}
    finally:
        shutil.rmtree(probe, ignore_errors=True)
    if not caught:
        record('FAIL', '填佔位符', '反例沒被抓到：訪談表沒有的 {{ZZZ_PROBE}} 沒被報出來')
        return False
    unknown, seen, filled, left = fill_tree(dest, answers)
    if unknown:
        record('FAIL', '填佔位符', f'第 1 節訪談表沒有這些佔位符：{sorted(unknown)}（新增佔位符要同步 ANSWERS）')
        return False
    if left:
        record('FAIL', '填佔位符', f'仍有殘留：{left}')
        return False
    if report:
        record('OK', '填佔位符', f'替換 {filled} 處、{len(seen)} 種，無殘留')
    return seen


def placeholder_gaps(src, seen):
    """check_system.py 原文裡的 PLACEHOLDER_NAMES 對範本用到的名字：(宣告的, 沒宣告的)；找不到清單回 None。"""
    m = re.search(r'PLACEHOLDER_NAMES\s*=\s*\(([^)]*)\)', src, re.S)
    if not m:
        return None
    declared = set(re.findall(r"'([A-Z0-9_]+)'", m.group(1)))
    return declared, seen - declared


def step_placeholder_list(dest, seen):
    """check_system.py 的 PLACEHOLDER_NAMES 必須蓋住範本裡真正出現的佔位符。

    那份清單是封閉列舉（不是語法比對），漏掉一個名字就是那個洞永遠不會被檢查到，
    而且沒有任何跡象——所以在這裡對一次。
    """
    src = (dest / 'tools' / 'check_system.py').read_text(encoding='utf-8')
    gaps = placeholder_gaps(src, seen)
    if gaps is None:
        record('FAIL', '佔位符清單涵蓋範本', 'check_system.py 裡找不到 PLACEHOLDER_NAMES')
        return False
    declared, missing = gaps
    # 反例：範本多用一個清單沒列的名字，要被報出來（F29：清單完整時這項本來沒有東西可抓）。
    if 'ZZZ_PROBE' not in placeholder_gaps(src, seen | {'ZZZ_PROBE'})[1]:
        record('FAIL', '佔位符清單涵蓋範本', '反例沒被抓到：清單沒列的 ZZZ_PROBE 沒被報出來')
        return False
    if missing:
        record('FAIL', '佔位符清單涵蓋範本',
               f'範本用了但清單沒列：{sorted(missing)}——這些洞不會被檢查到')
        return False
    unused = declared - seen
    detail = f'{len(declared)} 個名字涵蓋範本用到的 {len(seen)} 種'
    if unused:
        detail += f'（{sorted(unused)} 只在訪談表出現，不進範本）'
    record('OK', '佔位符清單涵蓋範本', detail)
    return True


# ── 3./4. check_system ───────────────────────────────────────────
def step_check_system(dest):
    git(['init', '-q', '-b', 'main'], dest)
    git(['add', '-A'], dest)
    r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
    if r.returncode != 0:
        record('FAIL', 'check_system.py', f'exit {r.returncode}\n{r.stdout.strip()}\n{r.stderr.strip()}')
        return False
    # 反例：放一份有死連結的文件，要回 2；拿掉後回到原狀（F29：骨架乾淨時這項本來沒有東西可抓）。
    probe = dest / 'probe-dead-link.md'
    write_lf(probe, '# probe\n\n> 最後更新：2026-01-01\n\n[x](no-such-file.md)\n')
    git(['add', '--', probe.name], dest)
    caught = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest).returncode
    git(['rm', '-q', '-f', '--', probe.name], dest)
    if caught != 2:
        record('FAIL', 'check_system.py', '反例沒被抓到：有死連結的文件卻 exit %d（要 2）' % caught)
        return False
    record('OK', 'check_system.py', 'exit 0；1 個反例（死連結文件 exit 2）')
    return True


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


# bash 3.2 在 UTF-8 語系下的變數名界線（2026-11-06）。
# `$name` 後面緊接多位元組字元時，bash 3.2 會把那個字的第一個位元組當成變數名的一部分：
# `（branch=$branch）` 印成 `（branch=��`。判斷邏輯不受影響，壞的是每一句結論訊息。
# 用靜態掃描而不是實跑：維護者多在 Windows 的 bash 5 上跑驗證，那裡不會重現。
MB_VAR_RE = re.compile(r'\$[A-Za-z_][A-Za-z0-9_]*(?=[^\x00-\x7f])')


def mb_var_hits(text):
    """回傳 (行號, 命中) 清單；整行註解不求值，略過。"""
    hits = []
    for n, line in enumerate(text.split('\n'), 1):
        if line.lstrip().startswith('#'):
            continue
        hits += [(n, m.group()) for m in MB_VAR_RE.finditer(line)]
    return hits


def step_bash32_multibyte(dest):
    # 負向測試：壞寫法一定要抓到，正確寫法與註解不能誤報
    probes = [
        ('echo "（b=$b）"', 1), ('echo "「$tool」"', 1), ('echo "$a、$b"', 1),
        ('echo "（b=${b}）"', 0), ('# 註解裡的 $b） 不求值', 0), ('echo "$b ok"', 0),
    ]
    wrong = [s for s, want in probes if len(mb_var_hits(s)) != want]
    if wrong:
        record('FAIL', 'bash 3.2 多位元組變數', '偵測器本身壞了：' + '；'.join(wrong))
        return False
    files = [f for f in sorted(dest.rglob('*.sh')) if '.git' not in f.parts]
    files += sorted((ROOT / '.claude' / 'hooks').glob('*.sh'))
    bad = []
    for f in files:
        rel = f.relative_to(dest).as_posix() if dest in f.parents else \
            '本 repo:' + f.relative_to(ROOT).as_posix()
        for n, hit in mb_var_hits(f.read_text(encoding='utf-8')):
            bad.append(f'{rel}:{n}  {hit}…（改成 ${{{hit[1:]}}}）')
    if bad:
        record('FAIL', 'bash 3.2 多位元組變數',
               f'{len(bad)} 處：\n           ' + '\n           '.join(bad[:8]))
        return False
    record('OK', 'bash 3.2 多位元組變數',
           f'骨架與本 repo 共 {len(files)} 支 .sh 無「$變數緊接全形字」；{len(probes)} 個正負向探針通過（靜態，未在 bash 3.2 實跑）')
    return True


def step_deploy_shape(dest):
    """專案裡有非 ASCII 檔名時，check_system 要照常回報，不能崩潰。

    2026-08-05 實際部署踩到：`git ls-files` 預設把非 ASCII 檔名輸出成八進位跳脫，
    check_system 直接 traceback。崩潰看起來像環境問題，接手的人會跳過驗證。
    """
    noise = dest / '讀我-先看這個.md'
    arch = dest / 'ARCHITECTURE.md'
    arch_original = read_lf(arch)
    with open(noise, 'w', encoding='utf-8', newline='') as fh:
        fh.write('# 說明\n\n> 最後更新：2026-08-05\n')
    try:
        git(['add', '-A'], dest)
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
        if 'Traceback' in r.stderr:
            tail = r.stderr.strip().splitlines()[-1][:120]
            record('FAIL', '真實部署形狀', f'check_system 崩潰而非回報問題：{tail}')
            return False
        if r.returncode != 2 or noise.name + ' 沒出現在' not in r.stdout:
            head = '\n           '.join(r.stdout.strip().splitlines()[:6])
            record('FAIL', '真實部署形狀', f'沒列進索引的非 ASCII 檔名要照原名報成孤兒文件：exit {r.returncode}\n           {head}')
            return False
        write_lf(arch, arch_original + '\n| 先看什麼 | [%s](%s) |\n' % (noise.name, noise.name))
        git(['add', '-A'], dest)
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
        if r.returncode != 0:
            head = '\n           '.join(r.stdout.strip().splitlines()[:6])
            record('FAIL', '真實部署形狀', f'exit {r.returncode}\n           {head}')
            return False
        # 2026-12-14：搬走或刪掉、還沒 stage 的檔照開會丟 FileNotFoundError。.md 與受管的非 .md 各一個。
        moved = dest / '讀我-搬走.md'
        os.replace(noise, moved)
        script = dest / 'tools/verify_state.py'
        script_bytes = script.read_bytes()
        script.unlink()
        try:
            r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
        finally:
            moved.unlink()
            script.write_bytes(script_bytes)
        if r.returncode != 2 or 'Traceback' in r.stderr or '2 個檔 Git 還在追蹤' not in r.stdout \
                or '\n            %s\n' % noise.name not in r.stdout \
                or '\n            tools/verify_state.py\n' not in r.stdout:
            record('FAIL', '真實部署形狀', '搬走還沒 stage 的檔要列出檔名、不崩潰：exit %d\n           %s'
                   % (r.returncode, (r.stderr or r.stdout).strip()[-300:]))
            return False
        record('OK', '真實部署形狀', '非 ASCII 檔名沒進索引時照原名報成孤兒文件，進了索引 exit 0；'
               '搬走還沒 stage 的檔照檔名報出來，不崩潰')
        return True
    finally:
        noise.unlink(missing_ok=True)
        write_lf(arch, arch_original)
        git(['add', '-A'], dest)


# ── 5. AI push 提醒情境 ────────────────────────────────────
def step_hook(dest, tmp):
    bash = find_bash()
    if not bash:
        record('SKIP', 'AI push 提醒情境', '找不到看得懂 Windows 路徑的 bash（裝 Git for Windows 即可）')
        return None
    origin = tmp / 'origin.git'
    work = tmp / 'hookwork'
    run(['git', 'init', '-q', '--bare', str(origin)])
    shutil.copytree(dest, work, ignore=shutil.ignore_patterns('.git'))
    git(['init', '-q', '-b', 'main'], work)
    git(['add', '-A'], work)
    git(['commit', '-qm', 'init'], work)
    git(['remote', 'add', 'origin', str(origin)], work)
    git(['push', '-q', '-u', 'origin', 'main'], work)
    git(['remote', 'set-head', 'origin', 'main'], work)
    hook = str(work / '.claude' / 'hooks' / 'pre-push-handoff.sh')
    push = '{"tool_input":{"command":"git push origin main"}}'

    noise = []

    def fire(payload, env=None):
        r = run([bash, hook], cwd=work, stdin=payload, env=env or GIT_ENV)
        if r.stderr.strip():
            noise.append(r.stderr.strip()[:200])
        return r.returncode

    cases = []
    cases.append(('非 push 指令', 0, fire('{"tool_input":{"command":"git status -sb"}}')))

    (work / 'README.md').open('a', encoding='utf-8', newline='').write('\n驗證用改動\n')
    git(['commit', '-qam', 'docs: touch'], work)
    cases.append(('權威分支未更新 HANDOFF', 2, fire(push)))

    def command(value):
        return fire(json.dumps({'tool_input': {'command': value}}))

    # F06：明列有限提醒的邊界，不把 substring 判讀冒充 shell／refspec 解析。
    cases.append(('選項 -c（刻意漏判）', 0, command('git -c color.ui=false push origin main')))
    cases.append(('其他 remote（仍看 origin，可能誤擋）', 2, command('git push backup main')))
    cases.append(('其他 refspec（仍看目前分支，可能誤擋）', 2, command('git push origin HEAD:feature/x')))
    cases.append(('僅提到 push（已知誤擋）', 2, command('echo git push')))
    cases.append(('script 間接 push（刻意漏判）', 0, command('./publish.sh')))
    cases.append(('GUI 無命令 payload（不覆蓋）', 0, fire('{}')))
    # Q27（2026-11-12）：只看 command 欄位。非殼層工具的內容提到 git push 不擋（舊版會，Codex 沒有 matcher）。
    patch_payload = json.dumps({'tool_name': 'apply_patch', 'tool_input': {'input': '*** 說明：收工再 git push\n'}},
                               ensure_ascii=False)
    cases.append(('非殼層工具內容提到 push（Q27 放行）', 0, fire(patch_payload)))
    cases.append(('command 是字串陣列', 2, fire(json.dumps({'tool_input': {'command': ['bash', '-lc', 'git push']}}))))
    cases.append(('push 只出現在 command 以外的欄位', 0,
                  fire(json.dumps({'tool_input': {'command': 'git status', 'description': 'then git push'}}))))
    cases.append(('停用開關確實繞過阻擋', 0, fire(push, env=dict(GIT_ENV, HANDOFF_HOOK='off'))))

    (work / 'HANDOFF.md').open('a', encoding='utf-8', newline='').write('\n- 驗證用\n')
    cases.append(('HANDOFF 僅 unstaged', 2, fire(push)))
    git(['add', 'HANDOFF.md'], work)
    cases.append(('HANDOFF 僅 staged', 2, fire(push)))
    (work / 'HANDOFF.md').open('a', encoding='utf-8', newline='').write('\n- 尚未提交\n')
    cases.append(('HANDOFF staged 加 unstaged', 2, fire(push)))

    # 負向儀器：把 F06 修正前的放行捷徑插回去，必須重現錯誤的 exit 0。
    hook_path = pathlib.Path(hook)
    fixed = read_lf(hook_path)
    anchor = 'git diff --name-only "origin/$branch..HEAD"'
    at = fixed.index(anchor)
    try:
        write_lf(hook_path, fixed[:at] + 'git diff --quiet -- HANDOFF.md 2>/dev/null || exit 0\n' + fixed[at:])
        cases.append(('負向：舊捷徑重現錯誤放行', 0, fire(push)))
    finally:
        write_lf(hook_path, fixed)
    # 負向儀器（Q27）：拿掉只看 command 欄位那一道，非殼層工具的內容必須重現舊版的誤擋。
    field = "  | grep -qF 'git push' || exit 0\n"
    if fixed.count(field) != 1:
        cases.append(('負向：hook 沒有唯一的 command 欄位過濾', 'present', 'missing'))
    else:
        try:
            write_lf(hook_path, fixed.replace(field, "  >/dev/null; true\n"))
            cases.append(('負向：拿掉欄位過濾重現舊誤擋', 2, fire(patch_payload)))
        finally:
            write_lf(hook_path, fixed)
    git(['commit', '-qam', 'chore: handoff'], work)
    cases.append(('交棒快照已提交', 0, fire(push)))
    git(['push', '-q', 'origin', 'main'], work)
    handoff = work / 'HANDOFF.md'
    write_lf(handoff, read_lf(handoff).replace('無（已交棒）', '`fixture` ／ `Codex CLI`'))
    git(['commit', '-qam', 'chore: claim'], work)
    cases.append(('開工標記已提交（不等於交棒）', 0, fire(push)))
    # Q31（2026-11-12）：origin 上已有開工標記，中途安全點不必更新 HANDOFF。
    git(['push', '-q', 'origin', 'main'], work)
    (work / 'README.md').open('a', encoding='utf-8', newline='').write('\n中途安全點\n')
    git(['commit', '-qam', 'docs: safe point'], work)
    cases.append(('origin 有開工標記的中途安全點（Q31 放行）', 0, fire(push)))
    allow = "git show \"origin/$branch:HANDOFF.md\" 2>/dev/null | grep -F '**工作中**' | grep -vqF '無（已交棒）' && exit 0\n"
    current = read_lf(hook_path)
    if current.count(allow) != 1:
        cases.append(('負向：hook 沒有唯一的開工標記放行', 'present', 'missing'))
    else:
        try:
            write_lf(hook_path, current.replace(allow, ''))
            cases.append(('負向：拿掉標記放行就擋回中途安全點', 2, fire(push)))
        finally:
            write_lf(hook_path, current)
    git(['push', '-q', 'origin', 'main'], work)
    write_lf(handoff, read_lf(handoff).replace('`fixture` ／ `Codex CLI`', '無（已交棒）'))
    git(['commit', '-qam', 'chore: release'], work)
    git(['push', '-q', 'origin', 'main'], work)
    (work / 'README.md').open('a', encoding='utf-8', newline='').write('\n交棒後又改\n')
    git(['commit', '-qam', 'docs: after release'], work)
    cases.append(('origin 已交棒、沒更新 HANDOFF（Q31 仍擋）', 2, fire(push)))
    write_lf(handoff, read_lf(handoff).replace('**工作中**', '**佔用**'))
    git(['commit', '-qam', 'chore: drop field'], work)
    git(['push', '-q', 'origin', 'main'], work)
    (work / 'README.md').open('a', encoding='utf-8', newline='').write('\n沒有工作中欄\n')
    git(['commit', '-qam', 'docs: no field'], work)
    cases.append(('origin 沒有工作中欄（Q31 仍擋）', 2, fire(push)))
    # 還原成 Q31 之前這一步結束時的狀態：origin 已交棒、本機多一個未推的開工標記，後面的步驟沿用。
    write_lf(handoff, read_lf(handoff).replace('**佔用**', '**工作中**'))
    git(['commit', '-qam', 'chore: restore field'], work)
    git(['push', '-q', 'origin', 'main'], work)
    write_lf(handoff, read_lf(handoff).replace('無（已交棒）', '`fixture` ／ `Codex CLI`'))
    git(['commit', '-qam', 'chore: claim'], work)

    git(['checkout', '-q', '-b', 'feature/x'], work)
    (work / 'README.md').open('a', encoding='utf-8', newline='').write('\nwip\n')
    git(['commit', '-qam', 'wip'], work)
    cases.append(('feature 分支', 0, fire('{"tool_input":{"command":"git push origin feature/x"}}')))
    cases.append(('feature 推 main refspec（刻意漏判）', 0, command('git push origin HEAD:main')))

    git(['checkout', '-q', 'main'], work)
    cases.append(('HANDOFF_HOOK=off', 0, fire(push, env=dict(GIT_ENV, HANDOFF_HOOK='off'))))

    bad = [f'{n}：期望 {want}、實得 {got}' for n, want, got in cases if want != got]
    if bad:
        detail = '；'.join(bad)
        if noise:
            detail += '\n           hook stderr：' + ' | '.join(dict.fromkeys(noise))
        record('FAIL', 'AI push 提醒情境', detail)
        return False
    record('OK', 'AI push 提醒情境', '、'.join(f'{n}→{want}' for n, want, _ in cases))
    return work        # 有 origin、有 commit，git-freshness 才走得到比對邏輯


# ── 6. 行末與雜項 ──────────────────────────────────────────────
FACTS_MAX_LINES = 5   # 需求決策書 v3 第 5 節：開場 hook 輸出 ≤ 5 行


def facts_output_problems(out):
    """SessionStart JSON 裡的 context：每行 [facts]、最多五行、第一行有時間戳。"""
    bad = []
    try:
        envelope = json.loads(out)
        hook = envelope['hookSpecificOutput']
        if set(envelope) != {'hookSpecificOutput'} or hook['hookEventName'] != 'SessionStart':
            return ['SessionStart JSON 外殼不正確']
        facts = hook['additionalContext']
        if not isinstance(facts, str):
            return ['additionalContext 不是字串']
    except (ValueError, TypeError, KeyError):
        return ['不是有效的 SessionStart JSON']
    lines = [l for l in facts.split('\n') if l.strip()]
    if not lines:
        return ['沒有輸出']
    if any(not l.startswith('[facts] ') for l in lines):
        bad.append('有不是 [facts] 開頭的行（hook 只報事實，不下指示）')
    if len(lines) > FACTS_MAX_LINES:
        bad.append('輸出 %d 行，超過 %d 行' % (len(lines), FACTS_MAX_LINES))
    if not re.search(r'（session 名用 [0-9]{2}\.[0-9]{2}\.[0-9]{2}）', lines[0]):
        bad.append('第一行沒有 session 名用的 MM.DD.HH')
    return bad


SHARED_START = '<!-- 共用制度開始'
SHARED_END = '<!-- 共用制度結束 -->'
KIT_DOC = ROOT / 'src/kit/kit.md'
# 常態入口預算的數字只寫在範本說明第 2 節（F22）；本檔照句型讀出來，句子改寫時讀不到就 FAIL，
# 不退回寫死的數字。
BUDGET_SENTENCES = (
    (('shared_lines', 'agents_lines', 'handoff_lines'),
     r'共用制度最多 (\d+) 行，專案的 `AGENTS\.md` 全檔最多 (\d+) 行，`HANDOFF\.md` 最多 (\d+) 行'),
    (('shared_kib', 'agents_kib', 'handoff_kib'),
     r'共用制度最多 (\d+) KiB，專案的 `AGENTS\.md` 全檔最多 (\d+) KiB，`HANDOFF\.md` 最多 (\d+) KiB'),
    (('claude_lines', 'facts_lines'), r'`CLAUDE\.md` (\d+) 行；開場 hook 輸出 ≤ (\d+) 行'),
)
# 部署後 check_system.py 的常數 ← 預算的哪個數字（KiB 換成位元組）
BUDGET_CONSTANTS = (
    ('SHARED_MAX_LINES', 'shared_lines', 1), ('SHARED_MAX_BYTES', 'shared_kib', 1024),
    ('AGENTS_MAX_LINES', 'agents_lines', 1), ('AGENTS_MAX_BYTES', 'agents_kib', 1024),
    ('HANDOFF_MAX_LINES', 'handoff_lines', 1), ('HANDOFF_MAX_BYTES', 'handoff_kib', 1024),
    ('CLAUDE_MAX_LINES', 'claude_lines', 1),
)


def entry_budget(kit_text):
    """從範本說明的「### 常態入口預算」一節讀出數字；讀不到就丟 ValueError。"""
    section = re.search(r'^### 常態入口預算\n(.*?)(?=^#{1,3} |\Z)', kit_text, re.M | re.S)
    if not section:
        raise ValueError('範本說明找不到「### 常態入口預算」一節')
    budget = {}
    for keys, pattern in BUDGET_SENTENCES:
        hits = re.findall(pattern, section[1])
        if len(hits) != 1:
            raise ValueError('「常態入口預算」要有且只有一句「%s」（讀到 %d 句）'
                             % (pattern.replace('\\', '').replace('(d+)', 'N'), len(hits)))
        budget.update(zip(keys, map(int, hits[0])))
    return budget


def budget_constant_problems(budget, checker, facts_max=None):
    """部署後 check_system.py 的預算常數、本檔的開場 hook 行數，要等於範本說明的數字。"""
    bad = []
    for name, key, unit in BUDGET_CONSTANTS:
        want = budget[key] * unit
        got = getattr(checker, name, None)
        if got != want:
            bad.append('check_system.py 的 %s 是 %r，範本說明是 %d' % (name, got, want))
    facts_max = FACTS_MAX_LINES if facts_max is None else facts_max
    if facts_max != budget['facts_lines']:
        bad.append('開場 hook 輸出上限 %d 行，範本說明是 %d 行' % (facts_max, budget['facts_lines']))
    return bad


def shared_rules(agents):
    """AGENTS.md 裡開始與結束標記之間的共用制度（含兩行標記）；找不到就回空字串。"""
    if agents.count(SHARED_START) != 1 or agents.count(SHARED_END) != 1:
        return ''
    a = agents.index(SHARED_START)
    b = agents.index(SHARED_END) + len(SHARED_END)
    return agents[a:b] if a < b else ''


AGENTS_STOP_TOKENS = ('歷史分岔、fetch 失敗、來源不明的未提交變更', '停下來告訴使用者', '本機要跟 origin 一致')


def agents_stop_problems(agents):
    shared = shared_rules(agents)
    return ['AGENTS.md 共用制度缺：' + t for t in AGENTS_STOP_TOKENS if t not in shared]


def facts_busy_cases(push_busy, me):
    """開場 hook 的「工作中」情境表（v3 D12：照原文印、不判讀）。

    守「印得出來、印得完整、不被環境左右」：主題或機器名含「無」、欄位重複這些舊陷阱，
    只印原文時不會放行，但原文仍要看得到。
    """
    sess = '`㊣　10.30.09｜測試｜工作中`'
    claude = tool_env(CLAUDECODE='1')
    cases = []
    busy = '[facts] origin 上的 HANDOFF：- **工作中**：'

    value = '`other-box` ／ `Claude Code` ／ ' + sess
    out = push_busy(value, claude)
    cases.append(('別台機器→印出原文', busy + value in out))

    out_plain = push_busy(value, tool_env())
    out_both = push_busy(value, tool_env(CLAUDECODE='1', CODEX_VERSION='0.164.0'))
    cases.append(('工具環境變數不改變輸出', strip_clock(out) == strip_clock(out_plain) == strip_clock(out_both)))

    value = '`%s` ／ `Codex CLI` ／ `㊣　26110209｜修無效連結｜工作中｜交棒0次`' % me
    out = push_busy(value, claude)
    cases.append(('主題含「無」→原文完整', busy + value in out))

    out = push_busy('無（已交棒）', claude)
    cases.append(('已交棒→印出無（已交棒）', busy + '無（已交棒）' in out))
    cases.append(('第一行有 MM.DD.HH', not facts_output_problems(out)))

    out = push_busy('無（已交棒）\n- **工作中**：`other-box` ／ `Codex CLI` ／ ' + sess, claude)
    cases.append(('欄位重複→說有幾列', '有 2 列「工作中」' in out))
    return cases, out


def strip_clock(out):
    return re.sub(r'時間 \S+ \S+ \S+（session 名用 [0-9]{2}\.[0-9]{2}\.[0-9]{2}）', '時間 <t>', out)


def busy_field_missing(text):
    return not re.search(r'^- \*\*工作中\*\*：', text, re.M)


def step_busy(dest, work):
    """「工作中」標記整條鏈：範本有欄位 → hook 讀得到 origin 那一份 → 照原文印出來。

    任何一環斷掉都沒有徵兆，下一棒只會看到一切正常然後接棒，所以要自動測試。
    """
    field = '**工作中**'
    # 反例：拿掉欄位的快照要被看出來（F29：範本有欄位時這項本來沒有東西可抓）。
    if not busy_field_missing('# HANDOFF\n\n- **工作分支**：無\n'):
        record('FAIL', '工作中欄位在範本裡', '反例沒被抓到：沒有「工作中」欄位的快照被當成有')
        return False
    if busy_field_missing((dest / 'HANDOFF.md').read_text(encoding='utf-8')):
        record('FAIL', '工作中欄位在範本裡', 'HANDOFF.md 範本沒有「工作中」欄位，防呆沒有依據')
        return False
    record('OK', '工作中欄位在範本裡', 'HANDOFF.md 有「- **工作中**：無（已交棒）」')

    bash = find_bash()
    if not bash:
        record('SKIP', 'git-freshness 工作中標記', '找不到看得懂 Windows 路徑的 bash')
        return None
    if work is None:
        record('SKIP', 'git-freshness 工作中標記', 'hook fixture 沒建起來，缺少有 origin 的 repo 可測')
        return None

    # hook 用 ${HOSTNAME:-$(hostname)} 判斷「是不是這台機器」，這裡走同一條路徑取名字——
    # 自己另外用 socket.gethostname() 會在大小寫或 FQDN 上跟 hook 的實際行為對不上。
    me = run([bash, '-c', 'echo "${HOSTNAME:-$(hostname 2>/dev/null || uname -n 2>/dev/null)}"'],
             cwd=work).stdout.strip()
    hook = '.claude/hooks/git-freshness.sh'
    target = work / 'HANDOFF.md'
    base = target.read_text(encoding='utf-8')
    line = next((l for l in base.split('\n') if l.startswith('- ' + field)), None)
    if line is None:
        record('FAIL', 'git-freshness 工作中標記', 'fixture 的 HANDOFF.md 找不到「工作中」欄位列')
        return False

    def push_busy(value, env=None):
        write_lf(target, base.replace(line, '- %s：%s' % (field, value)))
        git(['commit', '-qam', 'chore: busy'], work)
        git(['push', '-q', 'origin', 'main'], work)
        return run([bash, hook], cwd=work, env=env or tool_env()).stdout

    cases, out = facts_busy_cases(push_busy, me)
    # 欄位整列拿掉：舊骨架的樣子。要明講讀不到，不能安靜放過——
    # 安靜放過跟「查過了沒事」在畫面上一模一樣，那就回到了這個機制要解決的問題本身。
    write_lf(target, base.replace(line + '\n', ''))
    git(['commit', '-qam', 'chore: drop busy field'], work)
    git(['push', '-q', 'origin', 'main'], work)
    out = run([bash, hook], cwd=work, env=tool_env()).stdout
    cases.append(('欄位不存在→明講讀不到', '讀不到「工作中」那一行' in out))
    # 儀器自檢（2026-11-13）：把讀 origin 那一行改成不印，「別台機器」必須 FAIL。
    original_hook = (work / hook).read_bytes()
    try:
        text = original_hook.decode('utf-8')
        planted = text.replace('emit "[facts] origin 上的 HANDOFF：${busy:-讀不到「工作中」那一行}"', ':')
        if planted == text:
            cases.append(('負向測試找得到要拿掉的那一行', False))
        else:
            (work / hook).write_bytes(planted.encode('utf-8'))
            git(['commit', '-qam', 'chore: planted hook'], work)
            mutant = push_busy('`other-box` ／ `Claude Code` ／ x', tool_env())
            cases.append(('負向測試：不印「工作中」就抓得到', '`other-box`' not in mutant))
    finally:
        (work / hook).write_bytes(original_hook)
        git(['commit', '-qam', 'chore: restore hook'], work)
        git(['push', '-q', 'origin', 'main'], work)

    bad = [n for n, good in cases if not good]
    if bad:
        record('FAIL', 'git-freshness 工作中標記',
               '、'.join(bad) + '\n           最後一次輸出：' + out.strip()[:200])
        return False
    record('OK', 'git-freshness 工作中標記', '、'.join(n for n, _ in cases))
    return True


def repo_hook_problems(hook_text, deployed_text):
    if hook_text is None:
        return ['repo-git-check.sh 不存在']
    if hook_text != deployed_text:
        return ['repo-git-check.sh 跟部署包 3.10 的 git-freshness.sh 不同：'
                '改完部署包要手動重貼（sync_project 拒絕本 repo）']
    return []


def step_repo_busy(dest):
    """本 repo 的開場 hook 要跟部署包 3.10 逐位元組相同（v3 D12）。

    sync_project.py 掃不到本 repo，副本落後不會有徵兆，所以由這一項逐位元組比對。
    部署 hook 的行為由「git-freshness 工作中標記」「Git 異常提示」等項實跑，這裡不重跑。
    """
    path = ROOT / REPO_START_HOOK
    hook = read_lf(path) if path.is_file() else None
    deployed = read_lf(dest / '.claude/hooks/git-freshness.sh')
    bad = repo_hook_problems(hook, deployed)
    if not repo_hook_problems(deployed + 'echo "[repo-check] 全綠"\n', deployed):
        bad.append('負向測試未重現：多印一行的副本應該被擋')
    if not repo_hook_problems(None, deployed):
        bad.append('負向測試未重現：hook 不存在應該被擋')
    record('FAIL' if bad else 'OK', '本 repo 開場 hook', '；'.join(bad) if bad else
           'repo-git-check.sh 跟部署包 3.10 逐位元組相同（只報事實、最多 5 行）；2 個負向測試')
    return not bad


def step_version_check(work):
    """骨架版本落後偵測：用快取檔餵假版本，不打網路，驗的是比對邏輯本身。

    六個情境：落後要講、領先不能說成落後、領先要勸退同步、同版要閉嘴、關掉開關要閉嘴（F09）、
    改名前的舊字樣標記照樣讀得到版本。
    """
    bash = find_bash()
    if not bash or work is None:
        record('SKIP', '骨架版本落後偵測', '缺 bash 或 hook fixture')
        return None
    hook = '.claude/hooks/git-freshness.sh'
    cache = work / '.claude' / '.bootstrap-version'
    mark = '共用制度落後'

    # 🔴 快取裡放的是「上游最新版」，所以落後的情境要餵一個**比本機新**的版本。
    # 餵比本機舊的版本是「本機領先」，方向弄反時沒有徵兆（查核報告 F09）。
    write_lf(cache, '2099-01-01')
    lag = run([bash, hook], cwd=work).stdout
    off = run([bash, hook], cwd=work, env=dict(GIT_ENV, BOOTSTRAP_VERSION_CHECK='off')).stdout
    write_lf(cache, '1999-01-01')
    ahead = run([bash, hook], cwd=work).stdout
    write_lf(cache, (ROOT / 'VERSION').read_text(encoding='utf-8').strip())
    same = run([bash, hook], cwd=work).stdout
    # 2026-12-08 標記從 PROJECT-BOOTSTRAP.md 改名 src/kit：還沒更新共用制度的專案仍是舊字樣，照樣要讀得到。
    agents = work / 'AGENTS.md'
    agents_text = read_lf(agents)
    write_lf(agents, agents_text.replace('共用制度開始 source: src/kit v', '共用制度開始 source: PROJECT-BOOTSTRAP' + '.md v', 1))
    write_lf(cache, '2099-01-01')
    legacy = run([bash, hook], cwd=work).stdout
    write_lf(agents, agents_text)
    cache.unlink(missing_ok=True)

    cases = [('落後→講', mark in lag),
             ('領先→不說落後', mark not in ahead),
             ('領先→說比上游新', '比上游新' in ahead),
             ('同版→閉嘴', mark not in same),
             ('開關 off→閉嘴', mark not in off),
             ('舊字樣標記→落後照講', mark in legacy and agents_text.count('共用制度開始 source: src/kit v') == 1)]
    bad = [n for n, good in cases if not good]
    if bad:
        record('FAIL', '骨架版本落後偵測',
               '、'.join(bad) + '\n           落後情境輸出：' + lag.strip()[:200])
        return False
    record('OK', '骨架版本落後偵測', '、'.join(n for n, _ in cases))
    return True


# A5／B9 回報模板裡那行 `session：`。改 session 名稱是整套程序裡唯一不留 repo 痕跡的動作，
# 所以它沒有辦法被真正地「驗」——能釘的只有「回報模板有沒有逼人講」。這一項守的就是那一行
# 別被後人順手刪掉：刪掉之後規則還在文件裡，但漏掉就再也看不出來，跟沒有這條規則一樣。
RENAME_LINE = 'session：'


def rename_block(text, heading):
    """取某個步驟標題底下第一個 ```text 區塊的內容；找不到回 None。"""
    i = text.find(heading)
    if i < 0:
        return None
    j = text.find('```text', i)
    if j < 0:
        return None
    k = text.find('```', j + len('```text'))
    if k < 0:
        return None
    return text[j + len('```text'):k]


def rename_line_problems(skill):
    """回傳問題清單；空清單＝兩個模板都把改名寫進去了。"""
    problems = []
    for heading in ('### A5 ', '### B9 '):
        block = rename_block(skill, heading)
        if block is None:
            problems.append('%s 底下找不到 ```text 回報模板' % heading.strip())
            continue
        hit = [l.strip() for l in block.splitlines() if l.strip().startswith(RENAME_LINE)]
        if not hit:
            problems.append('%s 的回報模板沒有「%s」那一行' % (heading.strip(), RENAME_LINE))
        elif '不適用' not in hit[0]:
            # 少了這個選項，沒有改名能力的工具（例如 Codex CLI）就只剩「整行省掉」
            # 一條路可走，必填會退化成「有能力的工具才填」——正好放掉要守的那一半。
            problems.append('%s 的「%s」那一行沒有留「不適用」這個選項'
                            % (heading.strip(), RENAME_LINE))
    return problems


def step_rename_line(dest):
    """A5／B9 回報模板要有必填的 `session：` 一行，而且留著「不適用」選項。

    改 session 名稱不留 repo 痕跡，漏做完全無聲（2026-11-01 量到六個收尾 session 有兩個漏了）。
    為什麼漏沒有量過，所以做法是讓「有沒有做」露出來，不是猜原因。
    """
    skill = skill_text(dest)
    problems = rename_line_problems(skill)
    if problems:
        record('FAIL', '改名寫進回報模板', '；'.join(problems))
        return False

    # 負向測試：一個永遠回 ok 的檢查跟沒有這一項在畫面上一模一樣。
    a5 = 'session：㊣　<MM.DD.HH｜主題>｜工作中｜交棒<N>次（已改）／不適用：<本工具不能改名>；交棒<N>次'
    b9 = 'session：↗　<MM.DD.HH｜主題>｜已交棒｜交棒<N>次（已改）／不適用：<本工具不能改名>；交棒<N>次'
    cases = (
        ('A5 那一行被刪掉', skill.replace(a5 + '\n', '')),
        ('B9 那一行被刪掉', skill.replace(b9 + '\n', '')),
        ('「不適用」選項被拿掉', skill.replace('（已改）／不適用：<本工具不能改名>', '（已改）')),
    )
    bad = []
    for name, mutated in cases:
        if mutated == skill:
            # 改壞的字串沒對上就等於沒測到，而它會安靜地「通過」。
            bad.append('%s：負向測試沒改到任何字，字串對不上了' % name)
        elif not rename_line_problems(mutated):
            bad.append('%s：沒被擋下' % name)
    if bad:
        record('FAIL', '改名寫進回報模板', '；'.join(bad))
        return False
    record('OK', '改名寫進回報模板',
           'A5／B9 模板各有一行 session：且留著「不適用」；三個負向測試都擋得住')
    return True


SESSION_RESUME_RULE = '是 `↗` 時收到任何新訊息，先改回 `㊣`'


def session_resume_problems(skill, agents):
    """續聊的程序契約；不模擬模型或外部 session 改名工具。

    「每則新訊息先恢復工作中」由每個 session 都載入的 AGENTS.md 共用制度承載（v3 第 5 節），
    skill 這邊守命名與交棒計數的程序句子。
    """
    problems = []
    if SESSION_RESUME_RULE not in shared_rules(agents):
        problems.append('AGENTS.md 共用制度缺續聊恢復規則')
    # 命名規則分散在入口（摘要）、mode-b.md（計數）與 reasons.md（細則），所以看整個 skill 目錄；
    # 入口自己該有哪些句子由「skill 拆分」守。
    naming = skill
    required = (
        '每則使用者新訊息都先檢查 session 狀態',
        '包含只問問題、補充、更正與致謝',
        '先用改名工具恢復 `㊣ 工作中`，再回答或執行任務',
        '保留原本的 `MM.DD.HH`、主題與交棒次數',
        '只讀續聊不改 HANDOFF、不 commit、不 push，也不為了結束回答再交棒',
        '續聊要改檔前重新走 A1–A5，重查 origin 的工作中標記',
        '續聊回覆必須有 `session：` 一行',
        '交棒次數的家是該 session 標題尾端的 `｜交棒<N>次`，新 session 從 0 起算',
        '只有 B1–B8 完成且 B8 push 成功，才在 B9 把 N 加 1',
        '開工標記、中途安全點、失敗的 push 與重複回報同一次成功交棒都不增加',
        '交棒≥1次',
        '沒有改名能力的工具，以同一 session 最近一次 `session：` 回報保存 N',
        '舊 session 要明確重新讀取新版 skill',
    )
    problems.extend('命名程序缺規則：' + rule for rule in required if rule not in naming)
    for heading in ('### A5 ', '### B9 '):
        block = rename_block(skill, heading) or ''
        session_line = next((l for l in block.splitlines() if l.strip().startswith(RENAME_LINE)), '')
        # 可改名與不適用兩邊都要留計數，避免沒有工具時默默丟失 N。
        if session_line.count('交棒<N>次') != 2:
            problems.append(heading.strip() + ' 回報缺累計交棒次數')
    b9 = skill.partition('### B9 ')[2].partition('## C.')[0]
    if '依「同一 session 的交棒計數」將 N 加 1' not in b9:
        problems.append('B9 沒套用交棒計數')
    return problems


def step_session_resume(dest):
    skill = skill_text(dest)
    pointer = read_lf(dest / 'AGENTS.md')
    problems = session_resume_problems(skill, pointer)
    # 每個守門條件都故意拿掉一次；沒有改到字串也必須失敗，不能空測。
    rules = (
        '每則使用者新訊息都先檢查 session 狀態',
        '包含只問問題、補充、更正與致謝',
        '先用改名工具恢復 `㊣ 工作中`，再回答或執行任務',
        '保留原本的 `MM.DD.HH`、主題與交棒次數',
        '只讀續聊不改 HANDOFF、不 commit、不 push，也不為了結束回答再交棒',
        '續聊要改檔前重新走 A1–A5，重查 origin 的工作中標記',
        '續聊回覆必須有 `session：` 一行',
        '交棒次數的家是該 session 標題尾端的 `｜交棒<N>次`，新 session 從 0 起算',
        '只有 B1–B8 完成且 B8 push 成功，才在 B9 把 N 加 1',
        '開工標記、中途安全點、失敗的 push 與重複回報同一次成功交棒都不增加',
        '交棒≥1次',
        '沒有改名能力的工具，以同一 session 最近一次 `session：` 回報保存 N',
        '舊 session 要明確重新讀取新版 skill',
        '依「同一 session 的交棒計數」將 N 加 1',
    )
    cases = [(rule, skill.replace(rule, ''), pointer) for rule in rules]
    cases.append(('AGENTS.md 續聊恢復規則', skill, pointer.replace(SESSION_RESUME_RULE, '')))
    for heading in ('### A5 ', '### B9 '):
        block = rename_block(skill, heading) or ''
        cases.append((heading + '計數', skill.replace(block, block.replace('交棒<N>次', '')), pointer))
    for name, changed_skill, changed_pointer in cases:
        if (changed_skill, changed_pointer) == (skill, pointer):
            problems.append('負向測試沒改到字串：' + name)
        elif not session_resume_problems(changed_skill, changed_pointer):
            problems.append('負向測試未擋住：' + name)
    if problems:
        record('FAIL', '續聊狀態與計數', '；'.join(problems))
        return False
    record('OK', '續聊狀態與計數',
           'AGENTS.md 共用制度與 skill 參考檔涵蓋逐訊息恢復、只讀續聊、重查占用、累計與舊版恢復；'
           '%d 個負向測試通過（未呼叫模型／改名工具）' % len(cases))
    return True


REPO_HANDOFF_HEADINGS = ('任務目標', 'Git 狀態', '目前進度', '未完成／下一步',
                         '地雷與注意事項', 'repo 外成果', '專案驗證與期望快照', '懸置事項（AI 勿自行處理）')
REPO_HANDOFF_STALE = (
    r'Codex\s*接線從來沒真的跑過',
    r'Codex\s*這一面還沒有\s*bash\s*解析的解法',
    r'新發現、還沒處理.{0,80}ZIP_README',
)


def repo_handoff_rule_problems(text):
    flat = re.sub(r'\s+', ' ', text.replace('`', '').replace('**', ''))
    patterns = (r'每輪只維護.{0,45}兩欄', r'每輪一定要維護的只有.{0,45}兩欄',
                r'HANDOFF\.md.{0,12}只當.{0,15}標記的載體',
                r'本 repo 沒有\s*HANDOFF\.md',
                r'本 repo 刻意沒有\s*HANDOFF\.md', r'接線在、但還沒真的跑過')
    return ['交接入口仍有舊規則：' + pattern for pattern in patterns if re.search(pattern, flat)]


def repo_handoff_problems(text, version):
    """本 repo 的交接快照：部署後 check_system.py 的快照與「工作中」檢查（同一份函式，F46），
    加上本 repo 才有的：骨架版本要等於 VERSION、章節不能是空的、已知已完成的待辦不得復活。

    2026-11-01：舊快照凍結三輪但全數驗證通過；後兩項只查已知回歸，不聲稱理解所有待辦。
    """
    if text is None:
        return ['HANDOFF.md 不存在']
    checker = product_checker()
    with tempfile.TemporaryDirectory() as raw, pushd(raw):
        write_lf(pathlib.Path('HANDOFF.md'), text)
        files = [pathlib.Path('HANDOFF.md')]
        problems = checker.check_snapshot(files) + checker.check_busy_field(files)[1]
    problems += repo_handoff_rule_problems(text)
    matches = re.findall(r'^- \*\*骨架版本\*\*：(.+)$', text, re.M)
    if len(matches) != 1 or matches[0].strip() != '`' + version + '`':
        problems.append('HANDOFF 骨架版本要有且只有一列，而且等於 VERSION')
    for heading in REPO_HANDOFF_HEADINGS:
        body = re.findall(r'^## ' + re.escape(heading) + r'\n(.*?)(?=^## |\Z)', text, re.M | re.S)
        if len(body) == 1 and not body[0].strip():
            problems.append('交接章節是空的：' + heading)
    flat = re.sub(r'\s+', ' ', text.replace('`', '').replace('**', ''))
    problems.extend('已完成待辦復活：' + p for p in REPO_HANDOFF_STALE if re.search(p, flat))
    return problems


REPO_REGION_FILES = ('.gitignore', '.gitattributes')


def repo_region_problems(rel, authority, current):
    """本 repo 的 rel 跟範本的產生區段逐字相同時回傳空清單（2026-12-08）。"""
    import sync_project as sp
    new, _, err = sp.merge_all_regions(authority, current, rel)
    if err or new != current:
        return ['%s 的產生區段跟範本不同%s：改範本後要手動重貼' % (rel, '（%s）' % err if err else '')]
    return []


def step_repo_regions():
    title = '本 repo 的產生區段'
    problems = []
    for rel in REPO_REGION_FILES:
        authority = read_lf(ROOT / 'src/kit/files' / (rel + '.tmpl'))
        current = read_lf(ROOT / rel)
        problems.extend(repo_region_problems(rel, authority, current))
        first = current.split('\n', 2)
        cases = (('區段內改一個字', current.replace('\n* text=auto', '\n* text=AUTO', 1)
                  if rel == '.gitattributes' else current.replace('\n.env\n', '\n.envx\n', 1)),
                 ('拿掉標記', '\n'.join(first[1:])))
        for name, mutated in cases:
            if mutated == current:
                problems.append('%s 負向測試沒有改到內容：%s' % (rel, name))
            elif not repo_region_problems(rel, authority, mutated):
                problems.append('%s 負向測試未擋住：%s' % (rel, name))
    record('FAIL' if problems else 'OK', title, '；'.join(problems) if problems else
           '%s 標記之間跟範本逐字相同；%d 個負向測試' % ('、'.join(REPO_REGION_FILES), 2 * len(REPO_REGION_FILES)))


def step_repo_handoff():
    handoff = ROOT / 'HANDOFF.md'
    text = handoff.read_text(encoding='utf-8') if handoff.is_file() else None
    version = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
    problems = repo_handoff_problems(text, version)
    for name in ['AGENTS.md', 'ARCHITECTURE.md', 'README.md', '.claude/hooks/repo-git-check.sh'] + \
            [p.relative_to(ROOT).as_posix() for p in recipe_files()]:
        problems.extend(name + '：' + p for p in
                        repo_handoff_rule_problems((ROOT / name).read_text(encoding='utf-8')))
    # 固定的有效基線讓負向測試不依賴實際快照的待辦內容或工作中／已交棒狀態。
    control = '\n'.join('- **%s**：%s' % (label, value) for label, value in (
        ('交接時間', '2026-11-01 23:18（+08）'), ('交棒者', 'Codex'),
        ('工作分支', '無。'), ('工作中', '無（已交棒）'), ('驗證指令', '`python3 tools/verify_state.py`'),
        ('骨架版本', '`' + version + '`')))
    control += '\n' + '\n'.join('## ' + h + '\n無。\n' for h in REPO_HANDOFF_HEADINGS)
    cases = (
        ('整份缺失', None),
        ('版本落後', control.replace('`' + version + '`', '`2000-01-01`')),
        ('只剩標記', '- **工作中**：無（已交棒）\n'),
        ('缺待辦章節', control.replace('## 未完成／下一步\n無。\n', '')),
        ('空待辦章節', control.replace('## 未完成／下一步\n無。', '## 未完成／下一步\n')),
        ('工作中欄位重複', control + '\n- **工作中**：無（已交棒）'),
        ('超過行數', control + '\n' * 81),
        ('驗收舊待辦', control + '\nCodex 接線從來沒真的跑過。'),
        ('啟動器舊待辦', control + '\nCodex 這一面還沒有 `bash` 解析的解法。'),
        ('ZIP 舊待辦', control + '\n新發現、還沒處理：`ZIP_README` 有過期斷言。'),
    )
    if repo_handoff_problems(control, version):
        problems.append('有效快照被誤擋')
    busy = control.replace('無（已交棒）', '`desk` ／ `Codex CLI` ／ `session`，2026-11-01 開工')
    if repo_handoff_problems(busy, version):
        problems.append('工作中快照被誤擋')
    for name, mutated in cases:
        if mutated == control or not repo_handoff_problems(mutated, version):
            problems.append('負向測試未擋住：' + name)
    rules = ('每輪只維護「待續分支」與「工作中」兩欄。',
             '每輪一定要維護的只有「待續分支」與「工作中」兩欄。',
             'HANDOFF.md 只當「工作中」標記的載體。',
             '本 repo 沒有 HANDOFF.md。', '本 repo 刻意沒有 HANDOFF.md 與 hooks。',
             '接線在、但還沒真的跑過。')
    for old in rules:
        if not repo_handoff_rule_problems(old):
            problems.append('負向測試未擋住入口舊規則：' + old)
    if problems:
        record('FAIL', '本 repo 交接狀態', '；'.join(problems))
        return False
    record('OK', '本 repo 交接狀態',
           '快照必要欄位、≤80 行、版本一致、已知舊待辦與入口規則；%d 個負向測試通過'
           % (len(cases) + len(rules)))
    return True


# 規則的理由在理由檔，入口只留連結；「保留每條規則的為什麼」（操作食譜 verifier-change「新增或改規則」）不能只靠自律：
# 規則沒有理由連結、連結指不到段落、或段落是空的，都要擋。連結從各自的位置算相對路徑：
# AGENTS.md 寫 docs/rationale.md#x，操作食譜寫 ../../../docs/rationale.md#x。
REASON_FILE = 'docs/rationale.md'


def reason_link_re(target):
    return re.compile(r'\]\(' + re.escape(target) + r'#([A-Za-z0-9-]+)\)')


REASON_LINK = reason_link_re(REASON_FILE)
# 2026-11-21（v3 Q58）：AGENTS 分成共用與專用兩大段，規則各自編號；共用規則在標記之間、塗白不查，
# 要逐條連理由的是「### 專用規則」。
# 2026-12-07 起本 repo 的偏離放在「### 例外」，每項同樣要連理由。
REASON_ITEM_SECTIONS = ('專用規則', '例外', '副本規則', '改兩支 hook 的訊息時')
# 「碰到才讀」是「什麼時候 → 讀哪份」的索引表（原則草稿第 4 節），不要求理由連結；但這一節只能有表格列，
# 夾帶一句規則就照一般章節要求理由連結，免得規則躲進索引逃掉理由連結。
# 2026-12-07 起本 repo 叫「按需讀取」（11-24 定的名稱）；範本改名前仍叫「碰到才讀」，兩個都認。
REASON_INDEX_SECTIONS = ('按需讀取', '碰到才讀')
REASON_MIN_BODY = 40
# 2026-12-08（Q66）：維護手冊拆成 .claude/skills/ 底下的操作食譜，同一套理由連結檢查；
# 食譜的 ## 是固定的四段、### 是「坑」底下的細目，切到 ###。
RECIPE_DIR = '.claude/skills'
CONTRIB_REASON = '../../../docs/rationale.md'
CONTRIB_LINK = reason_link_re(CONTRIB_REASON)


def recipe_files():
    """本 repo 的操作食譜（每份的入口與子檔），依路徑排序。"""
    return sorted((ROOT / RECIPE_DIR).glob('*/*.md'))


def blank_shared_copy(text):
    """本 repo AGENTS.md 裡的共用制度是部署包的逐字副本（2026-11-14 使用者決定貼入）：
    它連到部署後才存在的 skill 路徑、章節也沒有本 repo 的理由連結，這兩項檢查跳過它，
    改由 shared_copy_problems 要求它跟部署包逐字相同。行數保留，錯誤行號才對得上。

    2026-11-21（v3 Q58）：共用規則與專用規則分開編號，專用規則在結束標記後自己的「### 專用規則」，
    不再接在共用規則底下，所以標記之間整段塗白（取代 Q56 留最後一個標題的做法）。"""
    if text.count(SHARED_START) != 1 or text.count(SHARED_END) != 1:
        return text
    a = text.rfind('\n', 0, text.index(SHARED_START)) + 1
    b = text.index(SHARED_END) + len(SHARED_END)
    if b <= a:
        return text
    return text[:a] + '\n' * text[a:b].count('\n') + text[b:]


def shared_copy_problems(agents, template):
    """本 repo AGENTS.md 的共用制度副本：要剛好一份，而且跟部署包範本逐字相同。"""
    def block(text):
        if text.count(SHARED_START) != 1 or text.count(SHARED_END) != 1:
            return None
        a = text.rfind('\n', 0, text.index(SHARED_START)) + 1
        b = text.index(SHARED_END) + len(SHARED_END)
        return text[a:b] if b > a else None
    want, have = block(template), block(agents)
    if want is None:
        return ['部署包範本找不到共用制度']
    if have is None:
        return ['本 repo AGENTS.md 沒有剛好一份共用制度（全域 handoff skill 指向它）']
    if have != want:
        return ['本 repo AGENTS.md 的共用制度跟部署包不同：改完部署包要手動重貼（sync_project 拒絕本 repo）']
    return []


def reason_link_problems(agents, reasons, link=REASON_LINK, depth=3, need=('專用規則',)):
    """agents／reasons：兩份文件的全文 → 問題清單。link：從規則檔的位置連到理由檔的連結樣式。

    depth：切到第幾級標題。AGENTS 是「## 大段／### 節」（v3 Q58），切到 ###；只放小節、
    自己沒有內文的大段標題是容器，不算一節。操作食譜的 ## 是四段、### 是「坑」底下的細目，同樣傳 3。
    need：一定要有的規則節。拿掉「### 專用規則」標題，規則就混進別節、不再逐條查理由。"""
    problems = []
    agents = blank_shared_copy(agents)
    bodies = {}
    chunks = re.split(r'(?m)^<a id="([A-Za-z0-9-]+)"></a>\s*$', reasons)
    for anchor, body in zip(chunks[1::2], chunks[2::2]):
        if anchor in bodies:
            problems.append('理由檔的錨點重複：' + anchor)
        text = '\n'.join(l for l in body.split('\n') if not l.startswith('## '))
        bodies[anchor] = text.strip()
    if not bodies:
        problems.append('理由檔沒有任何錨點')
    used = set()
    heads = list(re.finditer(r'(?m)^(#{2,%d}) (.*)$' % depth, agents))
    if not heads:
        problems.append('AGENTS.md 沒有任何章節')
    titles = [m.group(2).strip() for m in heads]
    for name in need:
        if not any(title.startswith(name) for title in titles):
            problems.append('找不到「%s」一節' % name)
    for k, m in enumerate(heads):
        title = titles[k]
        body = agents[m.end():heads[k + 1].start() if k + 1 < len(heads) else len(agents)]
        if not body.strip() and k + 1 < len(heads) and len(heads[k + 1].group(1)) > len(m.group(1)):
            continue
        found = link.findall(body)
        used.update(found)
        index_only = (any(title.startswith(name) for name in REASON_INDEX_SECTIONS)
                      and all(not l.strip() or l.lstrip().startswith('|') for l in body.split('\n')))
        if not found and not index_only:
            problems.append('章節沒有理由連結：' + title)
        if not any(title.startswith(name) for name in REASON_ITEM_SECTIONS):
            continue
        items, current = [], None
        for line in body.split('\n'):
            if re.match(r'(- |\d+\. )', line):
                current = [line]
                items.append(current)
            elif current is not None and line.startswith(' '):
                current.append(line)
            else:
                current = None
        if not items:
            problems.append('章節沒有任何規則項目：' + title)
        for item in items:
            if not link.search('\n'.join(item)):
                problems.append('規則沒有理由連結（%s）：%s' % (title, item[0][:30]))
    for anchor in sorted(used):
        if anchor not in bodies:
            problems.append('理由連結指不到段落：#' + anchor)
        elif len(bodies[anchor]) < REASON_MIN_BODY:
            problems.append('理由段落是空的或過短：#' + anchor)
    return problems


def append_to_section(text, heading, line):
    """在 heading（含 `## `／`### `）那一節的最後加一行；那一節不必是全檔最後一節
    （2026-11-20，索引節放在它後面）。下一個任何層級的標題就是節尾（v3 Q58）。"""
    start = text.find('\n' + heading + '\n')
    if start < 0:
        return text
    nxt = re.search(r'(?m)^#{1,6} ', text[start + len(heading) + 2:])
    end = len(text) if nxt is None else start + len(heading) + 2 + nxt.start() - 1
    return text[:end].rstrip('\n') + '\n' + line + '\n' + text[end:]


def step_reason_links():
    title = '規則理由連結'
    agents = read_lf(ROOT / 'AGENTS.md')
    path = ROOT / REASON_FILE
    reasons = read_lf(path) if path.is_file() else ''
    problems = reason_link_problems(agents, reasons)
    # 做某件事才需要的做法在操作食譜，同一套理由連結檢查。
    recipes = {p.relative_to(ROOT).as_posix(): read_lf(p) for p in recipe_files()}
    if not recipes:
        problems.append(RECIPE_DIR + ' 底下沒有操作食譜')
    for name, text in recipes.items():
        problems.extend(name + '：' + p for p in
                        reason_link_problems(text, reasons, CONTRIB_LINK, depth=3, need=()))
    contributing = next((t for t in recipes.values() if '#copy-1)' in t), '')
    if recipes and not contributing:
        problems.append('找不到含副本規則的操作食譜，負向測試無從建立')
    template = read_lf(ROOT / 'src/kit/files/AGENTS.md.tmpl')
    problems.extend(shared_copy_problems(agents, template))
    copy_cases = (
        ('共用制度副本被改一個字', agents.replace('### 共用規則', '### 共用規矩', 1)),
        ('共用制度副本被拿掉', agents.replace(SHARED_END, '', 1)),
    )
    for name, mutated in copy_cases:
        if mutated == agents:
            problems.append('負向測試沒有改到內容：' + name)
        elif not shared_copy_problems(mutated, template):
            problems.append('負向測試未擋住：' + name)
    if reason_link_problems(agents.replace(SHARED_END, '', 1), reasons) == reason_link_problems(agents, reasons):
        problems.append('負向測試未擋住：副本標記壞掉時理由連結檢查仍跳過那幾節')
    first = REASON_LINK.search(agents.split('\n### 專用規則', 1)[-1])
    rule = '](%s#%s)' % (REASON_FILE, first.group(1)) if first else None
    anchor = '<a id="%s"></a>' % first.group(1) if first else None
    cases = () if not first else (
        ('理由檔不存在', agents, ''),
        ('規則拿掉理由連結', agents.replace('[為什麼' + rule, '', 1), reasons),
        ('連結指向不存在的段落', agents.replace(rule, '](%s#no-such-reason)' % REASON_FILE, 1),
         reasons),
        ('理由段落被清空', agents,
         re.sub(re.escape(anchor) + r'.*?(?=\n<a id=|\Z)', anchor + '\n\n## 空\n', reasons,
                count=1, flags=re.S)),
        ('錨點重複', agents, reasons + '\n' + anchor + '\n\n## 重複\n' + '字' * REASON_MIN_BODY),
        ('整節沒有理由連結', agents + '\n## 新的一節\n\n只有規則，沒有理由。\n', reasons),
        ('新增規則沒有理由', append_to_section(agents, '### 專用規則', '99. 新規則。'), reasons),
        ('新增例外沒有理由', append_to_section(agents, '### 例外', '99. 新例外。'), reasons),
        ('索引節夾帶規則', agents + '\n### 按需讀取\n\n| 什麼時候 | 讀哪份 |\n|---|---|\n\n不要改 X。\n',
         reasons),
        # v3 Q58：空的大段標題只有後面接小節時才算容器；沒有小節的空標題照樣要理由連結。
        ('空的大段標題後面沒有小節', agents + '\n## 空的大段\n\n## 另一個大段\n\n內文。[為什麼](%s#%s)\n'
         % (REASON_FILE, first.group(1)), reasons),
        ('專用規則寫回共用規則底下', agents.replace('\n### 專用規則\n', '\n', 1), reasons),
    )
    contrib_cases = () if not contributing else (
        ('食譜副本規則拿掉理由連結',
         contributing.replace('[為什麼](%s#copy-1)' % CONTRIB_REASON, '', 1)),
        ('食譜用根目錄的相對路徑連理由',
         contributing.replace('](%s#copy-1)' % CONTRIB_REASON, '](%s#copy-1)' % REASON_FILE, 1)),
        ('食譜新增 hook 訊息規則沒有理由',
         append_to_section(contributing, '### 改兩支 hook 的訊息時', '- 新規則。')),
        ('食譜整節沒有理由連結', contributing + '\n## 新的一節\n\n只有規則，沒有理由。\n'),
    )
    for name, mutated in contrib_cases:
        if mutated == contributing:
            problems.append('負向測試沒有改到內容：' + name)
        elif not reason_link_problems(mutated, reasons, CONTRIB_LINK, depth=3, need=()):
            problems.append('負向測試未擋住：' + name)
    if not first:
        problems.append('規則一節找不到任何理由連結，負向測試無從建立')
    for name, mutated_agents, mutated_reasons in cases:
        if (mutated_agents, mutated_reasons) == (agents, reasons):
            problems.append('負向測試沒有改到內容：' + name)
        elif not reason_link_problems(mutated_agents, mutated_reasons):
            problems.append('負向測試未擋住：' + name)
    if problems:
        record('FAIL', title, '；'.join(problems))
        return False
    record('OK', title,
           'AGENTS.md 與 %d 份操作食譜每節、專用規則／例外／副本規則／hook 訊息每條都連到 %s 的非空段落；%d 個負向測試通過'
           '；共用制度副本與部署包逐字相同（3 個負向測試）'
           '（只查連結與段落存在，不判斷理由寫得對不對）' % (len(recipes), REASON_FILE, len(cases) + len(contrib_cases)))
    return True



# 2026-11-21（v3 Q58）：共用規則與專用規則各自從 1 編號。沒有前綴的「規則 N」分不出指哪一份，
# 舊的接續編號也會躲在裡面不被發現。「副本規則 N」是操作食譜自己的清單，放行。
# 經過類的檔寫的是當時的編號，不查：變更紀錄、熱歷史、冷區、實驗紀錄；bootstrap.py 是生成物。
BARE_RULE_REF = re.compile(r'(?<!共用)(?<!專用)(?<!副本)規則 ?[0-9]+|規則第 ?[0-9]+ ?條')
BARE_RULE_SKIP = ('CHANGELOG.md', 'docs/history.md', 'archive/', 'experiments/', 'bootstrap.py')
BARE_RULE_SUFFIXES = ('.md', '.py', '.tmpl', '.json', '.sh')


def bare_rule_refs(text):
    """text 裡沒有前綴的規則編號引用。"""
    return [m.group(0) for m in BARE_RULE_REF.finditer(text)]


# F51：改了共用制度或約束文件的 commit，同一個 commit 要改歷史紀錄。約束文件照 AGENTS.md 專用規則 1；
# 路線圖只約束「分期與退出條件」、範本說明只約束第 2 節，所以只比那一段，進度更新不算。
# 訊息寫了「純文字校正」的只列提醒、交人核對；沒寫的算未達成（使用者 2026-12-08 選定）。
HISTORY_FILE = 'docs/history.md'
TEXT_FIX_MARK = '純文字校正'
# 產生區段的開始標記帶部署包版本，跳 `VERSION` 時由程式一起改（專用規則 5），不是改規範，比對時不算
# （Q92，使用者 2026-12-14 選定）。只認標記那一行裡的版本號；同一行的其他字、標記以外的內容照樣比。
VERSION_STAMP = re.compile(r'(?m)^(<!-- [^\s]+開始 source: src/kit v)[0-9][0-9.-]*(?= — )')


def md_section(text, head):
    """從 head 那一行到下一個同級或更高的標題（不含）；找不到回空字串。"""
    level = len(head) - len(head.lstrip('#'))
    out = None
    for line in text.split('\n'):
        if out is None:
            if line.strip() == head:
                out = [line]
            continue
        m = re.match(r'(#+) ', line)
        if m and len(m.group(1)) <= level:
            break
        out.append(line)
    return '\n'.join(out or [])


def agents_rules_region(text):
    """本 repo AGENTS.md 的規範部分：共用制度副本、專用規則與例外，到按需讀取為止。"""
    a = text.find(SHARED_START)
    b = min([i for i in (text.find('### 按需讀取'), text.find('### 碰到才讀')) if i >= 0] or [len(text)])
    return text[a if a >= 0 else 0:b]


def shared_block(text):
    a, b = text.find(SHARED_START), text.find(SHARED_END)
    return text[a:b] if 0 <= a < b else ''


CONSTRAINT_REGIONS = {
    'docs/design/goal.md': lambda t: t,
    'docs/design/requirements.md': lambda t: t,
    'docs/design/principles.md': lambda t: t,
    'docs/design/implementation.md': lambda t: t,
    'docs/glossary.md': lambda t: t,
    'docs/roadmap.md': lambda t: md_section(t, '### 分期與退出條件'),
    'src/kit/kit.md': lambda t: md_section(t, '## 2. 檔案結構與文件規定'),
    'AGENTS.md': agents_rules_region,
    'src/kit/files/AGENTS.md.tmpl': shared_block,
}
# 這條檢查上線前的 commit，訊息改不了：逐筆核對過是純文字校正才列在這裡，寫明看到什麼。
HISTORY_PAIR_REVIEWED = {
    '0f7cfdbb9c32076db338b21bcb95cfcc7d62c794': '共用規則 2 的「待續分支」改「工作分支」（2026-11-24 已記的名詞改名），'
                                                '路線圖第 16 行誤植一個字元',
    'a10188a4b41f6666cd29bbcdc9dcd6ebb0a78dc2': '刪掉路線圖第 1、16 行誤植的字元',
}


def history_pair_findings(repo, regions=CONSTRAINT_REGIONS, reviewed=HISTORY_PAIR_REVIEWED, stamp=VERSION_STAMP):
    """→ (未達成的 commit, 自稱純文字校正待核對的 commit, 沒查成的原因或 None)。

    從歷史紀錄第一次出現的 commit 查起：在那之前沒有成對的檔可改。"""
    def out(*args):
        r = git(list(args), repo)
        return r.stdout if r.returncode == 0 else None
    if out('rev-parse', '--is-shallow-repository') == 'true\n':
        return [], [], '淺層 clone 看不到完整歷史'
    born = (out('log', '--diff-filter=A', '--format=%H', '--', HISTORY_FILE) or '').split()
    if not born:
        return [], [], '%s 還沒進 Git' % HISTORY_FILE
    # 一次 git log 拿每個 commit 改了哪些檔（--full-diff：不只路徑篩選到的那幾個）與訊息，
    # 一次 cat-file --batch 拿要比對的內容；以前每個 commit 開四、五個 git 子程序（2026-12-10）。
    listed = out('log', '--no-merges', '--full-diff', '--name-only', '--format=%x00%H%x00%s%x00%B%x00',
                 'HEAD', '--not', born[-1] + '^@', '--', *regions)
    if listed is None:
        return [], [], 'git log 讀不到 %s 之後的歷史' % HISTORY_FILE
    entries = []
    chunks = listed.split('\0')
    for i in range(1, len(chunks) - 3, 4):
        c, subject, body, names = chunks[i], chunks[i + 1], chunks[i + 2], chunks[i + 3]
        entries.append((c, subject, body, set(n for n in names.split('\n') if n)))
    wanted = [(c, path) for c, _s, _b, files in entries if HISTORY_FILE not in files and c not in reviewed
              for path in regions if path in files]
    blobs = {}
    if wanted:
        specs = [s for c, path in wanted for s in ('%s^:%s' % (c, path), '%s:%s' % (c, path))]
        r = subprocess.run(['git', 'cat-file', '--batch'], cwd=repo, input=''.join(s + '\n' for s in specs).encode('utf-8'),
                           capture_output=True, env=GIT_ENV)
        data, at = r.stdout, 0
        for spec in specs:
            end = data.index(b'\n', at)
            header = data[at:end].split()
            at = end + 1
            if len(header) == 3:
                size = int(header[2])
                blobs[spec] = data[at:at + size].decode('utf-8', errors='replace')
                at += size + 1
            else:
                blobs[spec] = ''
    def norm(text):
        return stamp.sub(r'\1', text) if stamp else text
    bad, noted = [], []
    for c, subject, body, files in entries:
        if HISTORY_FILE in files or c in reviewed:
            continue
        hit = [path for path, region in regions.items() if path in files
               and norm(region(blobs.get('%s^:%s' % (c, path), ''))) != norm(region(blobs.get('%s:%s' % (c, path), '')))]
        if not hit:
            continue
        line = '%s %s（%s）' % (c[:7], subject.strip()[:40], '、'.join(hit))
        (noted if TEXT_FIX_MARK in body else bad).append(line)
    return bad, noted, None


class _QuickSkip(Exception):
    """快速驗證跳過反例區塊用。"""


def step_repo_history_pairs():
    title = '約束文件歷史配對'
    bad, noted, why = history_pair_findings(ROOT)
    # 反例：在暫存 repo 實際 commit，證明每種情況都分得對；停用比對後反例不再被報出（F29）。快速驗證不跑。
    work = pathlib.Path(tempfile.mkdtemp(prefix='repo-history-pairs-'))
    problems = []
    try:
        if not FULL:
            raise _QuickSkip
        regions = {'docs/roadmap.md': CONSTRAINT_REGIONS['docs/roadmap.md'],
                   'docs/design/goal.md': CONSTRAINT_REGIONS['docs/design/goal.md']}
        roadmap = '# 路線圖\n\n### 分期與退出條件\n\n期 1。\n\n### 各期進度\n\n進行中。\n'
        (work / 'docs/design').mkdir(parents=True)
        write_lf(work / 'docs/roadmap.md', roadmap)
        mark = '<!-- 共用制度開始 source: src/kit v%s — 到結束標記為止 -->\n'
        write_lf(work / 'docs/design/goal.md', '# 目標\n' + mark % '2026-01-01.1')
        write_lf(work / HISTORY_FILE, '# 歷史紀錄\n')
        git(['init', '-q', '-b', 'main'], work)

        def commit(path, old, new, message, history=False):
            f = work / path
            write_lf(f, read_lf(f).replace(old, new, 1))
            if history:
                write_lf(work / HISTORY_FILE, read_lf(work / HISTORY_FILE) + '- 一筆。\n')
            git(['add', '-A'], work)
            git(['commit', '-qm', message], work)
        git(['add', '-A'], work)
        git(['commit', '-qm', 'baseline'], work)
        commit('docs/design/goal.md', mark % '2026-01-01.1', mark % '2026-01-02', 'version stamp only')
        commit('docs/design/goal.md', mark % '2026-01-02', mark % '2026-01-03' + '夾帶一句。\n', 'stamp with text')
        commit('docs/roadmap.md', '進行中。', '已退出。', 'progress only')
        commit('docs/roadmap.md', '期 1。', '期 1 與期 2。', 'phase with history', history=True)
        commit('docs/design/goal.md', '# 目標\n', '# 目標\n\n新目標。\n', 'goal without history')
        commit('docs/roadmap.md', '期 1 與期 2。', '期 1、期 2。', 'docs: 純文字校正')
        b, n, w = history_pair_findings(work, regions, {})
        if w or len(b) != 2 or not any('goal without history' in l for l in b) or not any('stamp with text' in l for l in b):
            problems.append('只改約束文件（含跳版時夾帶改字）的 commit 沒被列為未達成，或只換版本標記／進度／有歷史的 commit 被誤列：%r' % (b,))
        if not any('version stamp only' in l for l in history_pair_findings(work, regions, {}, None)[0]):
            problems.append('停用版本標記的忽略後，只換標記的 commit 沒被報出——放行不是來自這項忽略')
        if len(n) != 1 or '純文字校正' not in n[0]:
            problems.append('自稱純文字校正的 commit 沒被列為待核對：%r' % (n,))
        target = [l for l in b if 'goal without history' in l]
        sha = git(['rev-parse', 'HEAD~1'], work).stdout.strip()
        if any('goal without history' in l for l in history_pair_findings(work, regions, {sha: 'test'})[0]):
            problems.append('核對清單裡的 commit 仍被報出')
        if history_pair_findings(work, {k: (lambda t: '') for k in regions}, {})[0] and target:
            problems.append('停用比對後反例仍被報出——報告不是來自這項比對')
    except _QuickSkip:
        pass
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if problems:
        record('FAIL', title, '；'.join(problems))
        return False
    if bad:
        record('FAIL', title, '%d 個 commit 改了約束文件或共用制度，同一個 commit 卻沒改 %s；純文字校正要在 commit 訊息寫「%s」：%s'
               % (len(bad), HISTORY_FILE, TEXT_FIX_MARK, '；'.join(bad[:5])))
        return False
    if why:
        record('SKIP', title, why)
        return None
    if noted:
        record('NOTE', title, '%d 個 commit 自稱純文字校正、沒改 %s，請逐筆核對沒改規範含義：%s'
               % (len(noted), HISTORY_FILE, '；'.join(noted[:5])))
        return True
    record('OK', title, '從 %s 出現起，改了約束文件（路線圖只比分期、範本說明只比第 2 節）或共用制度的 commit '
           '都同時改了它；%d 筆上線前的 commit 逐筆核對過列在 HISTORY_PAIR_REVIEWED；%s'
           % (HISTORY_FILE, len(HISTORY_PAIR_REVIEWED),
              '6 種反例與停用比對的負向測試' if FULL else '反例與停用比對在完整驗證'))
    return True


def step_rule_refs():
    title = '規則引用有前綴'
    tracked = [p for p in run(['git', 'ls-files', '-z'], cwd=ROOT).stdout.split('\0') if p]
    hits, scanned = [], 0
    for rel in tracked:
        if rel.startswith(BARE_RULE_SKIP) or not rel.endswith(BARE_RULE_SUFFIXES):
            continue
        path = ROOT / rel
        if not path.is_file():
            continue
        scanned += 1
        for n, line in enumerate(read_lf(path).split('\n'), 1):
            hits.extend('%s:%d「%s」' % (rel, n, ref) for ref in bare_rule_refs(line))
    # 樣本在執行時拼出來，本檔自己也在掃描範圍內。
    must_flag = ('見規則' + ' 9', '見規則' + '9', '規則第' + ' 12 條')
    must_pass = ('共用規則 3', '專用規則 8', '副本規則 7', '規則 N', '每條規則')
    bad = ['負向測試未擋：' + s for s in must_flag if not bare_rule_refs(s)]
    bad += ['誤擋：' + s for s in must_pass if bare_rule_refs(s)]
    if hits or bad:
        record('FAIL', title, '；'.join(bad + ['沒有前綴的規則編號 %d 處：%s' % (len(hits), '、'.join(hits[:8]))]
                                        if hits else bad))
        return False
    record('OK', title, '%d 個現行檔沒有不帶「共用／專用」前綴的規則編號；%d 個負向測試、%d 個放行樣本'
           % (scanned, len(must_flag), len(must_pass)))
    return True

# 本 repo 跟部署結構刻意不同的地方（AGENTS.md 例外 1、2，ARCHITECTURE.md「共用結構」）：結構核對報這幾樣不算問題。
REPO_STRUCTURE_OK = (
    '.claude/hooks/git-freshness.sh', '.claude/hooks/pre-push-handoff.sh', '.claude/skills/handoff/',
    '.agents/skills/handoff/', 'tools/verify_state.py', 'tools/check_system.py')
REPO_HEADINGS_OK = (('docs/rationale.md', '## 共用規則的理由'), ('docs/rationale.md', '## 專用規則的理由'),
                    ('docs/history.md', '## 決定紀錄'))
# 舊筆文字被改、逐筆核對過可以放行的 commit：{完整 hash: 理由}；已推送的 commit 改不掉，只能核對後列在這裡。
HISTORY_EDITS_REVIEWED = {}
HISTORY_EDITS_LOOKBACK = 30


def history_edit_problems(before, after):
    """歷史紀錄的舊筆有沒有被改掉內容或刪掉。只准兩種改法：換連結網址（搬檔要跟著改）、插入狀態標記
    （插入的字含「取代」或「更正」）；動到任何原有的字都算改了舊筆。"""
    def entries(text):
        return [re.sub(r'\]\([^)]*\)', ']', l) for l in text.split('\n') if l.startswith('- **')]

    def only_marked(old, new):
        steps = difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
        return all(kind == 'equal' or kind == 'insert' and re.search('取代|更正', new[c:d])
                   for kind, _a, _b, c, d in steps)
    kept = entries(after)
    known = set(kept)
    return [e for e in entries(before) if e not in known
            and not any(k.split('**')[1] == e.split('**')[1] and only_marked(e, k) for k in kept)]


def repo_structure_problems(checker, files):
    """部署後的結構核對（第 11 項）用在本 repo，扣掉已宣告的差異。"""
    allowed = {'缺必備的 %s（共用結構要每個專案都有）' % rel for rel in checker.REQUIRED_PATHS
               if rel.startswith(REPO_STRUCTURE_OK)}
    allowed |= {'%s 缺段落標題「%s」' % pair for pair in REPO_HEADINGS_OK}
    return [p for p in checker.check_structure(files) if p not in allowed]


def step_repo_documents():
    """孤兒文件、必備文件、項目 ID、歷史紀錄舊筆：部署專案由 check_system.py 第 11、13 項守，本 repo 用同一份函式（F46）。"""
    title = '本 repo 協作文件'
    checker = product_checker()
    roadmap = (ROOT / 'docs/roadmap.md').read_text(encoding='utf-8')
    ids = checker.roadmap_ids(roadmap)
    with pushd(ROOT):
        files = [p for p in checker.tracked_md() if p.is_file() and not p.as_posix().startswith('src/kit/files/')]
        problems = repo_structure_problems(checker, files)
        stray = repo_structure_problems(checker, files + [pathlib.Path('docs/no-such-index-entry.md')])
    problems += ['HANDOFF.md 提到項目 %s，docs/roadmap.md 的項目表沒有這個 ID' % i for i in
                 checker.handoff_unknown_ids((ROOT / 'HANDOFF.md').read_text(encoding='utf-8'), ids)]
    for c in git(['log', '--no-merges', '-%d' % HISTORY_EDITS_LOOKBACK, '--format=%H', '--', HISTORY_FILE], ROOT).stdout.split():
        before = git(['show', c + '^:' + HISTORY_FILE], ROOT)
        if before.returncode or c in HISTORY_EDITS_REVIEWED:
            continue
        lost = history_edit_problems(before.stdout, git(['show', c + ':' + HISTORY_FILE], ROOT).stdout)
        if lost:
            problems.append('%s 改了 %s 的舊筆：%s' % (c[:7], HISTORY_FILE, lost[0][:40]))
    staged = history_edit_problems(git(['show', 'HEAD:' + HISTORY_FILE], ROOT).stdout,
                                   (ROOT / HISTORY_FILE).read_text(encoding='utf-8'))
    problems += ['還沒提交的修改動了 %s 的舊筆：%s' % (HISTORY_FILE, e[:40]) for e in staged[:1]]
    if not any('docs/no-such-index-entry.md' in p for p in stray):
        problems.append('負向測試未擋：孤兒文件')
    if checker.handoff_unknown_ids('先做 I1 與 I99。', {'I1'}) != ['I99']:
        problems.append('負向測試未擋：不存在的項目 ID')
    old = '- **甲**：見[檔](a.md)。\n- **乙**：選 (a)。\n'
    if len(history_edit_problems(old, old.replace('選 (a)', '選 (b)'))) != 1 \
            or len(history_edit_problems(old, '- **甲**：見[檔](a.md)。\n')) != 1:
        problems.append('負向測試未擋：改掉或刪掉舊筆')
    if history_edit_problems(old, old.replace('a.md', 'docs/a.md').replace('**乙**：', '**乙**（已取代 → 丙）：')
                             .replace('選 (a)。', '選 (a)；部分被取代：丙。') + '- **丙**：x\n'):
        problems.append('誤擋：補狀態標記、改連結路徑或往後加一筆')
    if problems:
        record('FAIL', title, '；'.join(problems[:8]))
        return False
    record('OK', title, '必備文件、段落標題、孤兒文件與 HANDOFF 的項目 ID 用部署後的同一份函式查（扣掉例外 1、2 的差異）；'
           '最近 %d 次改 %s 的 commit 沒動舊筆內容；4 個負向測試、1 個放行對照' % (HISTORY_EDITS_LOOKBACK, HISTORY_FILE))
    return True


SOURCE_EXCEPTIONS = (
    ('handoff skill', '.claude/skills/handoff/SKILL.md'),
    ('check_system.py', 'tools/check_system.py'),
)


def source_exception_problems(architecture, source, generated):
    """F46 partial: report declared source reductions, without calling them parity."""
    marker = '> **宣告的內容**：'
    if architecture.count(marker) != 1:
        return ['正式例外宣告缺失或重複']
    declaration = architecture.split(marker, 1)[1].split('\n>\n', 1)[0]
    problems = []
    for label, relative in SOURCE_EXCEPTIONS:
        hits = declaration.count('**`' + label + '`**') + declaration.count('**' + label + '**')
        if hits != 1:
            problems.append('宣告未逐項列出：' + label)
        if (source / relative).exists():
            problems.append('來源已出現既定減項，須重新審查宣告：' + relative)
        if not (generated / relative).is_file():
            problems.append('產物缺少對照項：' + relative)
    return problems


def step_source_exceptions(dest, tmp):
    # 2026-11-20（v3 Q53）：宣告從 ARCHITECTURE 搬到決策書第 4 節 F46 底下；2026-12-07（v4 期 1）
    # 決策書封存，宣告搬到理由檔「這個 repo 是什麼」一段，需求 v4 的 F46 指向那裡。
    architecture = (ROOT / 'docs/rationale.md').read_text(encoding='utf-8')
    problems = source_exception_problems(architecture, ROOT, dest)
    with tempfile.TemporaryDirectory(prefix='source-exception-', dir=str(tmp)) as name:
        source, generated = pathlib.Path(name) / 'source', pathlib.Path(name) / 'generated'
        source.mkdir()
        for label, relative in SOURCE_EXCEPTIONS:
            target = generated / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('fixture', encoding='utf-8')
        if source_exception_problems(architecture, source, generated):
            problems.append('有效例外 fixture 被誤擋')
        for label, relative in SOURCE_EXCEPTIONS:
            head, rest = architecture.split('> **宣告的內容**：', 1)
            declared, tail = rest.split('\n>\n', 1)
            altered_declaration = declared.replace('**`' + label + '`**', '已省略', 1)
            if altered_declaration == declared:
                altered_declaration = declared.replace('**' + label + '**', '已省略', 1)
            altered = head + '> **宣告的內容**：' + altered_declaration + '\n>\n' + tail
            if altered == architecture or not source_exception_problems(altered, source, generated):
                problems.append('宣告負向測試未擋住：' + label)
            (source / relative).parent.mkdir(parents=True, exist_ok=True)
            (source / relative).write_text('fixture', encoding='utf-8')
            if not source_exception_problems(architecture, source, generated):
                problems.append('來源增項負向測試未擋住：' + label)
            (source / relative).unlink()
            (generated / relative).unlink()
            if not source_exception_problems(architecture, source, generated):
                problems.append('產物缺項負向測試未擋住：' + label)
            (generated / relative).write_text('fixture', encoding='utf-8')
    if problems:
        record('FAIL', '來源例外可見性（F46 部分）', '；'.join(problems))
        return
    record('OK', '來源例外可見性（F46 部分）',
           '已宣告例外：' + '；'.join(label + '（來源缺、產物有）' for label, _ in SOURCE_EXCEPTIONS)
           + '；三類負向變異通過；未驗收來源／產物全部同組情境'
           + '（pre-push 2026-11-14 起補裝，改由「本 repo push 前 hook」守）')


def step_handoff_parity(dest):
    """Run identical synthetic snapshot shapes through source and generated checks."""
    version = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
    control = '\n'.join('- **%s**：%s' % (label, value) for label, value in (
        ('交接時間', '2026-11-08 12:00（+08）'), ('交棒者', 'synthetic'),
        ('工作分支', '無'), ('工作中', '無（已交棒）'), ('驗證指令', '`python3 tools/verify_state.py`'),
        ('骨架版本', '`' + version + '`')))
    control += '\n' + '\n'.join('## ' + h + '\n無。\n' for h in REPO_HANDOFF_HEADINGS)
    occupied = control.replace('- **工作中**：無（已交棒）',
                               '- **工作中**：`fixture` ／ `Codex CLI` ／ '
                               '`㊣　26110815｜測試｜工作中`')
    cases = (
        ('有效快照', control, True),
        ('整份缺失', None, False),
        ('缺占用欄', control.replace('- **工作中**：無（已交棒）\n', ''), False),
        ('重複占用欄', control + '\n- **工作中**：無（已交棒）\n', False),
        ('缺下一步章節', control.replace('## 未完成／下一步\n無。\n', ''), False),
        ('超過 80 行', control + ('\n內容' * 81), False),
        ('有效占用標記', occupied, True),
        ('機器欄空白', occupied.replace('`fixture`', '``'), False),
        ('工具欄空白', occupied.replace('`Codex CLI`', '``'), False),
        ('工具欄缺失', occupied.replace(' ／ `Codex CLI`', ''), False),
        ('舊格式把 session 誤作工具',
         occupied.replace('`Codex CLI` ／ ', ''), False),
        # 主題含「無」不能讓格式驗證被跳過（舊版 `'無' in value` 就放行，F01）。
        ('主題含「無」仍驗格式',
         occupied.replace('`Codex CLI` ／ ', '').replace('測試', '修無效連結'), False),
        ('已交棒前後有空白不誤擋', control.replace('無（已交棒）', '　無（已交棒）　'), True),
    )
    target = dest / 'HANDOFF.md'
    original = target.read_text(encoding='utf-8')
    problems = []
    try:
        for name, body, expected in cases:
            source_ok = not repo_handoff_problems(body, version)
            if body is None:
                target.unlink()
                git(['rm', '-q', '--', 'HANDOFF.md'], dest)
            else:
                write_lf(target, body)
                git(['add', '--', 'HANDOFF.md'], dest)
            result = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
            product_ok = result.returncode == 0
            if source_ok != expected or product_ok != expected or \
                    result.returncode != (0 if expected else 2):
                problems.append('%s：來源=%s、產物=exit %s（預期 %s）' % (
                    name, source_ok, result.returncode, expected))
    finally:
        write_lf(target, original)
        git(['add', '--', 'HANDOFF.md'], dest)
    record('FAIL' if problems else 'OK', '來源／產物交接快照同組情境（F46 部分）',
           '；'.join(problems) if problems else
           '%d 種同組情境，含缺檔、結構與機器／工具欄正反例；兩端判定一致' % len(cases))


def step_product_documents(dest):
    """部署後 check_system.py 的連結、日期與佔位符情境。

    本 repo 用同一份函式查自己（repo_document_problems），所以這些情境同時守住產物與來源（F46）。
    """
    # 2026-12-08 起制度檢查查結構（第 11 項）：對照組用真的 ARCHITECTURE.md，日期行換成固定值、
    # 尾端加一個情境要改的連結，其他情境才不會因為缺段落標題或孤兒文件而失敗。
    real_arch = (dest / 'ARCHITECTURE.md').read_text(encoding='utf-8')
    control = re.sub(r'(?m)^> 最後更新：.*$', '> 最後更新：2026-11-08', real_arch, count=1) + '\n[x](README.md)\n'
    cases = (
        ('有效連結與日期', control, True),
        ('整份文件缺失', None, False),
        ('死連結', control.replace('README.md', 'missing.md'), False),
        ('缺日期標頭', control.replace('> 最後更新：2026-11-08\n', ''), False),
        ('行內程式碼不算連結', control + '\n`[example](missing.md)`\n', True),
        ('程式碼圍欄不算連結', control + '\n```markdown\n[x](missing.md)\n```\n', True),
        ('圍欄後死連結仍攔截', control + '\n```markdown\n[x](missing.md)\n```\n[x](missing.md)\n', False),
        ('角括號路徑與 title', control.replace('[x](README.md)',
                                          '[x](<README.md> "title")'), True),
        ('角括號路徑與 title 的死連結', control.replace('[x](README.md)',
                                                 '[x](<missing.md> "title")'), False),
        ('片段連結', control.replace('[x](README.md)', '[x](README.md#section)'), True),
        ('日期標頭超出前八行',
         control.replace('> 最後更新：2026-11-08\n', '\n'.join(['前言'] * 9)
                         + '\n> 最後更新：2026-11-08\n'), False),
    )
    nested_rel = 'docs/roadmap.md'
    nested_control = '# fixture\n\n> 最後更新：2026-11-08\n\n[x](../README.md)\n\n## 目標與分期\n\n## 項目\n'
    nested_cases = (
        ('巢狀文件有效日期與連結', nested_control, True),
        ('巢狀文件缺失', None, False),
        ('巢狀文件缺日期', nested_control.replace('> 最後更新：2026-11-08\n', ''), False),
        ('巢狀文件日期超出前八行',
         nested_control.replace('> 最後更新：2026-11-08\n',
                                '\n'.join(['前言'] * 9) + '\n> 最後更新：2026-11-08\n'), False),
        ('巢狀文件死連結', nested_control.replace('../README.md', 'missing.md'), False),
        ('巢狀文件程式碼圍欄豁免',
         nested_control + '\n~~~markdown\n[x](missing.md)\n~~~\n', True),
        ('巢狀文件圍欄後死連結',
         nested_control + '\n~~~markdown\n[x](missing.md)\n~~~\n[x](missing.md)\n', False),
        ('已知佔位符殘留', nested_control + '\n' + '{{' + 'GH_OWNER' + '}}' + '\n', False),
        ('非部署佔位符保留', nested_control + '\n{{PROJECT_LOCAL_VALUE}}\n', True),
    )
    target = dest / 'ARCHITECTURE.md'
    original = target.read_text(encoding='utf-8')
    nested_target = dest / nested_rel
    nested_original = nested_target.read_text(encoding='utf-8')
    problems = []
    try:
        for name, body, expected in cases:
            if body is None:
                target.unlink()
                git(['rm', '-q', '--', 'ARCHITECTURE.md'], dest)
            else:
                write_lf(target, body)
                git(['add', '--', 'ARCHITECTURE.md'], dest)
            result = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
            if result.returncode != (0 if expected else 2):
                problems.append('%s：exit %s（預期 %s）' % (name, result.returncode, expected))
        write_lf(target, original)
        git(['add', '--', 'ARCHITECTURE.md'], dest)
        for name, body, expected in nested_cases:
            if body is None:
                nested_target.unlink()
                git(['rm', '-q', '--', nested_rel], dest)
            else:
                # git rm 會把變空的目錄一起刪掉（部署時 docs/ 只有這一份）。
                nested_target.parent.mkdir(parents=True, exist_ok=True)
                write_lf(nested_target, body)
                git(['add', '--', nested_rel], dest)
            result = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
            if result.returncode != (0 if expected else 2):
                problems.append('%s：exit %s（預期 %s）' % (name, result.returncode, expected))
    finally:
        write_lf(target, original)
        git(['add', '--', 'ARCHITECTURE.md'], dest)
        nested_target.parent.mkdir(parents=True, exist_ok=True)
        write_lf(nested_target, nested_original)
        git(['add', '--', nested_rel], dest)
    record('FAIL' if problems else 'OK', '部署後文件檢查情境',
           '；'.join(problems) if problems else
           '%d 種情境，含巢狀文件日期、佔位符、圍欄、角括號與 title、片段；本 repo 用同一份函式（F46）'
           % (len(cases) + len(nested_cases)))


def step_product_document_policy(dest):
    """部署後 check_system.py 的專案設定：過期字串、非 Markdown 佔位符、連結與佔位符豁免。"""
    checker = dest / 'tools/check_system.py'
    original_checker = checker.read_text(encoding='utf-8')
    readme = dest / 'README.md'
    original_readme = readme.read_text(encoding='utf-8')
    fixture_rel = 'tools/fixture.py'
    fixture = dest / fixture_rel
    token = '{{' + 'GH_OWNER' + '}}'
    cases = (
        ('設定後的有效文件', 'value = "ok"\n', '# fixture\n', False, False, False, True, ''),
        ('非 Markdown 已知佔位符', 'value = "' + token + '"\n',
         '# fixture\n', False, False, False, False, '[holes]'),
        ('非 Markdown 未知樣板保留', 'value = "{{PROJECT_LOCAL_VALUE}}"\n',
         '# fixture\n', False, False, False, True, ''),
        ('佔位符豁免路徑', 'value = "' + token + '"\n',
         '# fixture\n', False, True, False, True, ''),
        ('自訂過期字串', 'value = "ok"\n',
         '# fixture\nretired.example\n', False, False, False, False, '[stale]'),
        ('同列歷史敘述豁免', 'value = "ok"\n',
         '# fixture\nretired.example 已退役\n', False, False, False, True, ''),
        ('過期字串路徑豁免', 'value = "ok"\n',
         '# fixture\nretired.example\n', True, False, False, True, ''),
        ('無豁免的死連結', 'value = "ok"\n',
         '# fixture\n[x](missing.md)\n', False, False, False, False, '[links]'),
        ('連結路徑豁免', 'value = "ok"\n',
         '# fixture\n[x](missing.md)\n', False, False, True, True, ''),
    )
    problems = []
    try:
        for name, py_body, md_body, stale_exempt, hole_exempt, link_exempt, expected, channel in cases:
            write_lf(fixture, py_body)
            # 接在真的 README 後面：整份換掉會缺段落標題，第 11 項會蓋掉這裡要看的訊號。
            write_lf(readme, original_readme + '\n' + md_body)
            git(['add', '--', fixture_rel, 'README.md'], dest)
            configured = original_checker.replace(
                "STALE_PATTERNS = [\n    # ('localhost:8080', '已遷到正式網域，文件不該再出現本機位址'),\n]",
                "STALE_PATTERNS = [('retired.example', '合成舊網域')]")
            if configured == original_checker:
                problems.append('找不到產物過期字串設定區塊')
                break
            if stale_exempt:
                configured = configured.replace('STALE_OK_PATHS = ()',
                                                "STALE_OK_PATHS = ('README.md',)")
            if hole_exempt:
                configured = configured.replace(
                    "PLACEHOLDER_OK_PATHS = ()",
                    "PLACEHOLDER_OK_PATHS = ('tools/fixture.py',)")
            if link_exempt:
                configured = configured.replace(
                    "LINK_OK_PATHS = ()",
                    "LINK_OK_PATHS = ('README.md',)")
            write_lf(checker, configured)
            result = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
            if (result.returncode != (0 if expected else 2) or
                    (channel and channel not in result.stdout)):
                problems.append('%s：exit %s（預期 %s／%s）' % (
                    name, result.returncode, expected, channel))
    finally:
        write_lf(checker, original_checker)
        write_lf(readme, original_readme)
        git(['add', '--', 'README.md'], dest)
        if fixture.exists():
            git(['rm', '-qf', '--', fixture_rel], dest)
    record('FAIL' if problems else 'OK', '部署後文件設定情境',
           '；'.join(problems) if problems else
           '%d 種情境，含非 Markdown 佔位符、自訂過期字串、死連結與豁免' % len(cases))




def source_staged_problems(root):
    """B7：來源驗證器檢查工作樹，不能拿它證明另一份 staged 內容。

    來源沒有部署後的 check_system.py；選用 --staged 時，整個提交候選須已 stage，
    且不能留下未暫存或未追蹤檔。未追蹤的連結目標若只在本機存在，
    也可能讓待提交 Markdown 的死連結檢查錯誤通過。
    """
    commands = (
        ('staged', ['diff', '--cached', '--name-only', '-z']),
        ('unstaged', ['diff', '--name-only', '-z']),
        ('untracked', ['ls-files', '--others', '--exclude-standard', '-z']),
    )
    names = {}
    for label, args in commands:
        result = git(args, root)
        if result.returncode:
            return ['讀取 %s 檔案集合失敗：%s' % (label, result.stderr.strip()[:160])]
        names[label] = [name for name in result.stdout.split('\0') if name]
    problems = []
    if not names['staged']:
        problems.append('沒有 staged 提交候選')
    for label in ('unstaged', 'untracked'):
        if names[label]:
            problems.append('%s 檔案尚未納入候選：%s' %
                            (label, '、'.join(names[label][:5])))
    return problems


def step_source_staged_parity(dest, tmp):
    """同一份 staged/unstaged 形狀對照來源檢查與產物 --staged。"""
    source = tmp / 'source-staged-fixture'
    shutil.copytree(dest, source, ignore=shutil.ignore_patterns('.git'))
    git(['init', '-q', '-b', 'main'], source)
    git(['add', '-A'], source)
    git(['commit', '-qm', 'fixture'], source)
    no_stage_rejected = bool(source_staged_problems(source))
    readme = source / 'README.md'
    with readme.open('a', encoding='utf-8', newline='') as handle:
        handle.write('\n驗證提交候選。\n')
    git(['add', '--', 'README.md'], source)
    cases = []
    source_ok = not source_staged_problems(source)
    product = run([sys.executable, '-X', 'utf8', 'tools/check_system.py', '--staged'], cwd=source)
    cases.append(('完整 stage', source_ok, product.returncode, True))
    with readme.open('a', encoding='utf-8', newline='') as handle:
        handle.write('未暫存內容。\n')
    source_ok = not source_staged_problems(source)
    product = run([sys.executable, '-X', 'utf8', 'tools/check_system.py', '--staged'], cwd=source)
    cases.append(('部分 stage', source_ok, product.returncode, False))
    restored = git(['checkout', '--', 'README.md'], source)
    untracked_baseline_clean = restored.returncode == 0 and not source_staged_problems(source)
    (source / 'untracked-target.md').write_text('未追蹤\n', encoding='utf-8')
    untracked_rejected = bool(source_staged_problems(source))
    problems = []
    for name, source_ok, product_exit, expected in cases:
        if source_ok != expected or product_exit != (0 if expected else 2):
            problems.append('%s：來源=%s、產物=exit %s（預期 %s）' %
                            (name, source_ok, product_exit, expected))
    if not no_stage_rejected:
        problems.append('空提交候選未被來源檢查攔截')
    if not untracked_baseline_clean:
        problems.append('未追蹤負向測試的起點不乾淨')
    if not untracked_rejected:
        problems.append('未追蹤檔未被來源檢查攔截')
    record('FAIL' if problems else 'OK', '來源提交候選一致性（F46 部分）',
           '；'.join(problems) if problems else
           '完整 stage 通過、部分 stage 兩端拒絕、來源另拒未追蹤檔；未驗實際接手流程')


def handoff_flow_case(dest, tmp, bash):
    """以本機 bare origin 真正推送開工／交棒，再由另一個 checkout 接棒。

    跑部署出去的專案；本 repo 的開場 hook 跟它逐位元組相同（「本 repo 開場 hook」守），不重跑。
    hook 照原文印「工作中」（v3 D12），判讀交給模型。
    """
    home = tmp / 'flow-product'
    origin, writer, reader = home / 'origin.git', home / 'writer', home / 'reader'
    home.mkdir()
    shutil.copytree(dest, writer, ignore=shutil.ignore_patterns('.git'))
    hook_rel = '.claude/hooks/git-freshness.sh'
    free_mark, foreign_mark = '- **工作中**：無（已交棒）', '- **工作中**：`other-box`'
    needle = 'origin/${branch}:HANDOFF.md'

    handoff = writer / 'HANDOFF.md'
    busy_line = next(line for line in read_lf(handoff).splitlines()
                     if line.startswith('- **工作中**：'))
    write_lf(handoff, read_lf(handoff).replace(busy_line,
             '- **工作中**：無（已交棒）'))
    def must(result, action):
        if result.returncode:
            raise AssertionError('%s exit %s：%s' % (
                action, result.returncode, result.stderr.strip()[:160]))
        return result
    must(run(['git', 'init', '-q', '--bare', str(origin)]), 'init bare')
    must(git(['init', '-q', '-b', 'main'], writer), 'init writer')
    must(git(['add', '-A'], writer), 'stage baseline')
    must(git(['commit', '-qm', 'baseline'], writer), 'commit baseline')
    must(git(['remote', 'add', 'origin', str(origin)], writer), 'remote')
    must(git(['push', '-q', '-u', 'origin', 'main'], writer), 'push baseline')
    must(run(['git', 'clone', '-q', '-b', 'main', str(origin), str(reader)]), 'clone reader')
    env = tool_env(CLAUDECODE='1', BOOTSTRAP_VERSION_CHECK='off')
    hook = reader / hook_rel
    def check_hook(expected):
        result = must(run([bash, str(hook)], cwd=reader, env=env), 'SessionStart hook')
        if expected not in result.stdout:
            raise AssertionError('hook 未印 %s：%s' % (expected, result.stdout.strip()[:200]))
    def set_busy(value, action):
        path = writer / 'HANDOFF.md'
        old = next(line for line in read_lf(path).splitlines()
                   if line.startswith('- **工作中**：'))
        write_lf(path, read_lf(path).replace(old, '- **工作中**：' + value))
        must(git(['add', '--', 'HANDOFF.md'], writer), 'stage ' + action)
        must(git(['commit', '-qm', action], writer), 'commit ' + action)
        must(git(['push', '-q', 'origin', 'main'], writer), 'push ' + action)

    check_hook(free_mark)
    set_busy('`other-box` ／ `Claude Code` ／ `㊣　26110816｜測試｜工作中｜交棒0次`',
             'foreign claim')
    # reader 的本機快照仍空閒；hook 必須 fetch 並讀 origin 那份。
    if '無（已交棒）' not in read_lf(reader / 'HANDOFF.md'):
        raise AssertionError('陳舊 checkout 起點不是空閒快照')
    check_hook(foreign_mark)
    counts = must(git(['rev-list', '--left-right', '--count', 'HEAD...@{upstream}'], reader),
                  'A1 counts').stdout.strip()
    if counts != '0\t1':
        raise AssertionError('A1 未辨認落後一筆：' + counts)

    # 負向變異：改成讀 HEAD，陳舊 reader 會錯把遠端占用判成已交棒。
    original = read_lf(hook)
    if original.count(needle) != 1:
        raise AssertionError('無法定位 hook 的遠端快照讀取')
    try:
        write_lf(hook, original.replace(needle, 'HEAD:HANDOFF.md'))
        mutant = must(run([bash, str(hook)], cwd=reader, env=env), 'local-only mutant')
        if free_mark not in mutant.stdout or foreign_mark in mutant.stdout:
            raise AssertionError('本機快照負向變異沒有重現錯誤放行')
    finally:
        write_lf(hook, original)

    must(git(['pull', '-q', '--ff-only'], reader), 'A1 fast-forward')
    check_hook(foreign_mark)
    set_busy('無（已交棒）', 'foreign release')
    must(git(['pull', '-q', '--ff-only'], reader), 'pull release')
    check_hook(free_mark)
    # A2.5 看到空閒到 A5 開工之間若遠端前進，舊 SHA 不能再授予寫入資格。
    observed = must(git(['rev-parse', 'origin/main'], reader), 'A2.5 SHA').stdout.strip()
    (writer / 'README.md').open('a', encoding='utf-8', newline='').write('\n另一棒先行。\n')
    must(git(['add', '--', 'README.md'], writer), 'stage intervening change')
    must(git(['commit', '-qm', 'intervening change'], writer), 'commit intervening change')
    must(git(['push', '-q', 'origin', 'main'], writer), 'push intervening change')
    must(git(['fetch', '-q', 'origin'], reader), 'A5 refetch')
    current = must(git(['rev-parse', 'origin/main'], reader), 'A5 SHA').stdout.strip()
    if observed == current:
        raise AssertionError('A5 未偵測遠端在觀測後前進')
    must(git(['pull', '-q', '--ff-only'], reader), 'catch up after changed SHA')
    me = must(run([bash, '-c', 'echo "${HOSTNAME:-$(hostname)}"'], cwd=reader),
              'hostname').stdout.strip()
    writer = reader
    set_busy('`%s` ／ `Claude Code` ／ `㊣　26110816｜測試｜工作中｜交棒0次`' % me,
             'own claim')
    check_hook('- **工作中**：`%s`' % me)
    (reader / 'README.md').open('a', encoding='utf-8', newline='').write('\n合成任務。\n')
    must(git(['add', '--', 'README.md'], reader), 'stage task')
    must(git(['commit', '-qm', 'synthetic task'], reader), 'commit task')
    must(git(['push', '-q', 'origin', 'main'], reader), 'push task')
    set_busy('無（已交棒）', 'own release')
    check_hook(free_mark)
    remote = must(git(['show', 'origin/main:HANDOFF.md'], reader), 'remote release').stdout
    if '- **工作中**：無（已交棒）' not in remote:
        raise AssertionError('交棒後 origin 標記未清')
    if git(['status', '--porcelain'], reader).stdout.strip() or \
            git(['rev-list', '--left-right', '--count', 'HEAD...@{upstream}'], reader).stdout.strip() != '0\t0':
        raise AssertionError('交棒後 reader 未乾淨對齊 origin')


def step_product_handoff_flow(dest, tmp):
    """實際 Git 接力：不把 hook 提醒算作程序執行。"""
    title = '部署後接手流程情境'
    bash = find_bash()
    if not bash:
        record('SKIP', title, '缺可用 bash')
        return
    try:
        handoff_flow_case(dest, tmp, bash)
    except (AssertionError, OSError, StopIteration) as exc:
        record('FAIL', title, str(exc))
        return
    record('OK', title, '遠端占用→陳舊接手阻擋→釋出→A2.5/A5 SHA 變更→本機開工→任務推送→交棒；'
           '本機快照錯誤放行變異重現。本 repo 的 hook 是逐字副本，不重跑；hook 只提醒，模型遵循未驗')


REPO_START_HOOK = '.claude/hooks/repo-git-check.sh'
REPO_PRE_PUSH_HOOK = '.claude/hooks/repo-pre-push.sh'
REPO_CODEX_RULES = '.codex/rules/handoff.rules'

# v2 決策書凍結封存（v3 Q39）。使用者原話：「v2 應該是凍結的對照原件，
# 不該再被任何程式讀取」「一般時候不能讀，除非需要回朔歷史，在經過我的同意以後可以讀」。
# 檔名用拼接寫，因為本檔自己也在「封存原件」的掃描範圍內。
ARCHIVE_DIR = 'archive/docs/'
FROZEN_ARCHIVES = {
    ARCHIVE_DIR + 'requirements-decision' + '-v2.md': '95277d358a0a09131bc3e85115806f991bf528bd',
}
ARCHIVE_NAMES = ('project-bootstrap-requirements-decision' + '.md',
                 'requirements-decision' + '-v2.md')
# 程式不得引用封存區裡任何檔，所以檔名
# 清單由 Git 追蹤的封存區檔案即時產生，不在這裡列舉（列舉了本檔自己就會引用它們）。索引例外：
# 它的檔名是通用的 README.md，而且是封存區對外的入口。
ARCHIVE_INDEX = ARCHIVE_DIR + 'README.md'
# 經使用者同意、為回溯歷史而讀封存原件的程式。加一筆之前先取得使用者同意，並登記在決策書。
ARCHIVE_READERS = ()
ARCHIVE_CODE_SUFFIXES = ('.py', '.sh', '.cmd', '.json', '.toml', '.tmpl', '.yml', '.lock')
# 新的穩定版本成為權威後，屬於舊版本名稱的一切要刪除、封存或改名（v3 Q47）。
# 版本號是 v 加數字；後面接 .數字 的是工具版本（Claude Code v2.1.277），不算。
VERSION_TOKEN = re.compile(r'(?<![A-Za-z0-9.])[vV]([0-9]+)(?![0-9])(?!\.[0-9])')
# 程式裡用 _ 或 - 黏在識別字或標籤上的版本號（step_vN、vN_report、bootstrap-vN-…）。
VERSION_LABEL = re.compile(r'(?<![A-Za-z0-9])[vV]([0-9]+)(?=[_-][A-Za-z])'
                           r'|(?<=[A-Za-z0-9][_-])[vV]([0-9]+)(?![0-9A-Za-z])(?!\.[0-9])')
ARCHIVED_VERSION = re.compile(r'archive/[vV]([0-9]+)-')
# AGENTS 專用規則 1 連到的需求書與實施計畫：檔名含 requirements／implementation，不寫死檔名。
# 版本號來自檔名（v3 是 project-bootstrap-requirements-decision-vN.md）或檔頭的版本行；
# 2026-12-07 起 v4 的檔名不帶版本號（docs/design/requirements.md），版本只在檔頭「> 版本：N。」。
BOOK_LINK = re.compile(r'\]\(([^)\s#]*requirements[^)\s#]*\.md)\)')
PLAN_LINK = re.compile(r'\]\(([^)\s#]*implementation[^)\s#]*\.md)\)')
# 2026-12-07 起「各期進度」在 AGENTS 連到的路線圖；沒有路線圖連結時退回讀實施計畫。
ROADMAP_LINK = re.compile(r'\]\(([^)\s#]*roadmap[^)\s#]*\.md)\)')
BOOK_VERSION = re.compile(r'^> (?:決策)?版本：([0-9]+)。', re.M)
# 草稿區：還沒生效的新版草稿（D16 可保留；v4 I8 的 D16「草稿與封存區不掃」）。
DRAFT_DIR = re.compile(r'^[vV]([0-9]+)_draft/')


REPO_SKIP = ('src/kit/', ARCHIVE_DIR, 'bootstrap.py')
PRODUCT_CHECKER = ROOT / 'src/kit/files/tools/check_system.py.tmpl'


def repo_scanned_files(tracked_files):
    """本 repo 文件檢查要讀的檔：src/kit/ 另有規則，封存區不讀（v3 Q39）。

    bootstrap.py 是 src/kit 的生成結果、刻意保留佔位符，由「安裝程式由來源生成」守，這裡不再查。
    """
    return [p for p in tracked_files if not any(p == s or p.startswith(s) for s in REPO_SKIP)]


def product_checker(path=PRODUCT_CHECKER):
    """載入部署後的 check_system.py，換上本 repo 的設定（F46）。

    範本沒有佔位符，原文就是部署出去的那支。本 repo 不裝副本，改在這裡用同一份程式查自己，
    跟部署專案改檔頭「專案設定」區塊是同一種做法；保護因此不會低於產物。
    """
    loader = importlib.machinery.SourceFileLoader('check_system_product', str(path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    # 不寫 bytecode：範本旁多出 __pycache__，build_kit 就因「範本沒有 .tmpl 字尾」中斷，同一次跑到的
    # 同步範圍情境也跟著崩（2026-12-09 在沒有 PYTHONDONTWRITEBYTECODE 的環境重現）。
    saved, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = saved
    module.DATED_DIRS = ('AGENTS.md', 'ARCHITECTURE.md', 'docs/roadmap.md')
    module.LINK_OK_PATHS = module.PLACEHOLDER_OK_PATHS = REPO_SKIP
    return module


class SharedBlanked(type(pathlib.Path())):
    """讀檔時把 AGENTS.md 的共用制度塗白：那一段連到部署後才存在的 skill 路徑。"""

    def read_text(self, *args, **kwargs):
        return blank_shared_copy(super().read_text(*args, **kwargs))


@contextmanager
def pushd(folder):
    """check_system.py 用相對路徑讀檔、在 cwd 跑 git，所以要在受查的 repo 裡呼叫。"""
    old = os.getcwd()
    os.chdir(folder)
    try:
        yield
    finally:
        os.chdir(old)


def repo_document_problems(root, checker=None):
    """本 repo 的文件檢查，用部署後 check_system.py 的同一份函式。回傳 (缺檔, 死連結, 缺日期, 殘留佔位符)。"""
    checker = checker or product_checker()
    with pushd(root):
        def keep(path):
            return repo_scanned_files([path.as_posix()]) != []
        mds = [path for path in checker.tracked_md() if keep(path)]
        missing = [path.as_posix() for path in mds if not path.is_file()]
        mds = [SharedBlanked(path) if path.as_posix() == 'AGENTS.md' else path
               for path in mds if path.is_file()]
        others = [path for path in checker.tracked(*checker.PLACEHOLDER_GLOBS)
                  if keep(path) and path.is_file()]
        return (missing, checker.check_links(mds)[1], checker.check_dates(mds),
                checker.check_placeholders(others))


def archive_problems(root, tracked_files, blob_of, frozen=None, readers=None):
    """封存原件逐位元組不變（只看 Git 記的 blob，不開檔），程式與測試不引用封存區的任何檔。"""
    frozen = FROZEN_ARCHIVES if frozen is None else frozen
    readers = ARCHIVE_READERS if readers is None else readers
    problems = []
    names = list(ARCHIVE_NAMES)
    for rel in sorted(tracked_files):
        base = rel.rsplit('/', 1)[-1]
        if rel.startswith(ARCHIVE_DIR) and rel != ARCHIVE_INDEX and base not in names:
            names.append(base)
    for path, expected in sorted(frozen.items()):
        actual = blob_of(path)
        if actual is None:
            problems.append('%s 不在 index：封存原件不能搬走或刪掉' % path)
        elif actual != expected:
            problems.append('%s 的 blob 變了（%s，應為 %s）：封存原件凍結，不改' %
                            (path, actual[:12], expected[:12]))
    for rel in tracked_files:
        if (rel.startswith(ARCHIVE_DIR) or rel in readers
                or not rel.endswith(ARCHIVE_CODE_SUFFIXES)):
            continue
        try:
            text = (root / rel).read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        for name in names:
            if name in text:
                problems.append('%s 引用封存區的檔（%s）：平常不讀，要回溯歷史先經使用者'
                                '同意，再登記到 ARCHIVE_READERS' % (rel, name))
    return problems


def index_blob(root, path):
    out = git(['ls-files', '-s', '--', path], root).stdout.split()
    return out[1] if len(out) >= 2 else None
REPO_WIRING = ('.claude/settings.json', '.codex/hooks.json')


def repo_wiring_problems(root):
    """本 repo 兩份接線的問題清單；抽成函式讓負向測試能對暫存目錄跑。

    這兩份指向本 repo 自己的 `repo-*.sh`，跟部署包的接線只是長得像，沒有 `source:` 標記、
    落後偵測看不到，這一項是唯一的守門人。SessionStart 只能指向 `repo-git-check.sh`、
    PreToolUse 只能指向 `repo-pre-push.sh`，其他事件一律拒絕；被 sync_project.py 改成指向
    不存在的 `git-freshness.sh`／`pre-push-handoff.sh` 時，開場檢查會靜默失效。
    """
    problems, present = [], []
    targets = {'SessionStart': REPO_START_HOOK, 'PreToolUse': REPO_PRE_PUSH_HOOK}
    for rel in REPO_WIRING:
        cfg = root / rel
        if not cfg.exists():
            problems.append('%s 不存在' % rel)
            continue
        raw = cfg.read_text(encoding='utf-8')
        try:
            data = json.loads(raw)
        except Exception as e:
            problems.append('%s 不是合法 JSON：%s' % (rel, e))
            continue
        present.append(rel)
        for bad in ('git-freshness.sh', 'pre-push-handoff.sh'):
            if bad in raw:
                problems.append('%s 指向 %s，而這個 repo 沒有那個檔'
                                '（被 sync_project.py 覆蓋過？）' % (rel, bad))
        hooks = data.get('hooks', {})
        for event, groups in hooks.items():
            commands = [h.get('command', '') + ' ' + h.get('commandWindows', '')
                        for g in (groups or []) for h in (g.get('hooks') or [])]
            if event in targets:
                if not commands or any(targets[event] not in c for c in commands):
                    problems.append('%s 的 %s 沒有都指向 %s' % (rel, event, targets[event]))
            else:
                problems.append('%s 接了 %s，但這個 repo 只允許 SessionStart＋PreToolUse' % (rel, event))
        for event in targets:
            if event not in hooks:
                problems.append('%s 沒接 %s' % (rel, event))
        if rel == '.claude/settings.json':
            matchers = [g.get('matcher') for g in hooks.get('PreToolUse') or []]
            if matchers and any(m != 'Bash|PowerShell' for m in matchers):
                problems.append('%s 的 PreToolUse matcher 不是 Bash|PowerShell（跟部署包 3.9 不同）' % rel)
    for rel in (REPO_START_HOOK, REPO_PRE_PUSH_HOOK):
        if not (root / rel).exists():
            problems.append('%s 不存在——接線指著一個不在的腳本' % rel)
    return problems, present


def step_self():
    """本 repo 自己的 .md 與設定檔：死連結、日期標頭、殘留佔位符、接線合法。

    本 repo 刻意不裝 `check_system.py`（裝了就成了要同步的副本），改用部署後那支的同一份函式
    換上本 repo 的設定來查（repo_document_problems）。settings.json 壞掉的後果是 SessionStart
    hook 靜默不執行，所以一起查。
    """
    ok = True
    tracked_files = [p for p in run(['git', 'ls-files', '-z'], cwd=ROOT).stdout.split('\0') if p]
    # src/kit/ 由「部署包由來源生成」照部署包的豁免規則查，這裡再查會誤報。
    # 封存區不讀（v3 Q39、Q45）：v2 原件逐位元組凍結，檔內相對連結失效是已宣告例外。
    tracked_files = repo_scanned_files(tracked_files)
    mds = [p for p in tracked_files if p.endswith('.md')]
    missing, dead, undated, holes = repo_document_problems(ROOT)
    # 反例：暫存 repo 裡一份有死連結、沒有日期標頭的文件要被報出來（F29：repo 乾淨時這項本來沒有東西可抓）。
    probe = pathlib.Path(tempfile.mkdtemp(prefix='self-doc-probe-'))
    try:
        run(['git', 'init', '-q'], cwd=probe)
        (probe / 'docs').mkdir()
        write_lf(probe / 'docs/roadmap.md', '# probe\n\n[x](no-such-file.md)\n')
        run(['git', 'add', 'docs/roadmap.md'], cwd=probe)
        _, probe_dead, probe_undated, _ = repo_document_problems(probe)
    finally:
        shutil.rmtree(probe, ignore_errors=True)
    probe_bad = not probe_dead or not probe_undated
    if dead or undated or missing or holes or probe_bad:
        detail = ['反例沒被抓到：死連結或缺日期標頭的文件沒被報出來'] if probe_bad else []
        if missing:
            detail.append('缺檔：%s' % '、'.join(missing[:5]))
        if dead:
            detail.append('死連結 %d 處：%s' % (len(dead), '、'.join(dead[:5])))
        if undated:
            detail.append('缺「最後更新」：%s' % '、'.join(undated))
        if holes:
            detail.append('殘留部署佔位符：%s' % '、'.join(holes[:5]))
        record('FAIL', '本 repo 自己的文件', '；'.join(detail))
        ok = False
    else:
        record('OK', '本 repo 自己的文件',
               '%d 個 .md 無死連結、受管非 Markdown 無殘留部署佔位符，日期標頭齊備'
               '（用部署後 check_system.py 的同一份函式）；1 個反例' % len(mds))

    problems, present = repo_wiring_problems(ROOT)
    # 反例：接線被改成指向部署專案的 git-freshness.sh 要被報出來（F29：接線正確時這項本來沒有東西可抓）。
    probe = pathlib.Path(tempfile.mkdtemp(prefix='self-wiring-probe-'))
    try:
        for rel in REPO_WIRING + (REPO_START_HOOK, REPO_PRE_PUSH_HOOK):
            if (ROOT / rel).is_file():
                text = read_lf(ROOT / rel)
                if rel == REPO_WIRING[0]:
                    text = text.replace('repo-git-check.sh', 'git-freshness.sh')
                (probe / rel).parent.mkdir(parents=True, exist_ok=True)
                write_lf(probe / rel, text)
        if not repo_wiring_problems(probe)[0]:
            problems = problems + ['反例沒被抓到：SessionStart 指向 git-freshness.sh 的接線被當成正確']
    finally:
        shutil.rmtree(probe, ignore_errors=True)
    if problems:
        record('FAIL', '本 repo 兩份接線', '；'.join(problems))
        ok = False
    elif not present:
        record('SKIP', '本 repo 兩份接線', '都不存在——開場沒有 git 檢查，接棒全靠人記得')
    else:
        record('OK', '本 repo 兩份接線',
               '%s 都是合法 JSON、SessionStart 指向 repo-git-check.sh、PreToolUse 指向 repo-pre-push.sh'
               % '＋'.join(present))
    return ok


def step_archive(tmp):
    """封存原件（v3 Q39）：v2 決策書凍結在 archive/docs/。

    程式與測試不引用封存區的檔（回溯歷史要先經使用者同意並登記到 ARCHIVE_READERS）、
    Git 記的 blob 不變、文件檢查不讀它。三件事都對合成 fixture 跑負向測試：只有真檔案一次
    乾淨，證明不了守門會擋。
    """
    tracked = [p for p in run(['git', 'ls-files', '-z'], cwd=ROOT).stdout.split('\0') if p]
    problems = archive_problems(ROOT, tracked, lambda path: index_blob(ROOT, path))

    root = tmp / 'archive-fixture'
    (root / 'tools').mkdir(parents=True)
    (root / 'archive/docs').mkdir(parents=True)
    (root / 'docs').mkdir()
    old, new = ARCHIVE_NAMES
    (root / 'tools/ok.py').write_text("BOOK = 'v3.md'\n", encoding='utf-8')
    (root / 'tools/reader.py').write_text("BOOK = '%s'\n" % new, encoding='utf-8')
    (root / 'tools/old.sh').write_text('cat %s\n' % old, encoding='utf-8')
    (root / 'docs/notes.md').write_text('[v2](archive/%s)\n' % new, encoding='utf-8')
    frozen = {ARCHIVE_DIR + new: 'a' * 40}
    files = ['tools/ok.py', 'tools/reader.py', 'tools/old.sh', 'docs/notes.md']
    blobs = {ARCHIVE_DIR + new: 'a' * 40}
    clean = archive_problems(root, ['tools/ok.py', 'docs/notes.md'], blobs.get, frozen, ())
    if clean:
        problems.append('乾淨 fixture 被誤擋：%s' % clean)
    caught = archive_problems(root, files, blobs.get, frozen, ())
    for rel in ('tools/reader.py', 'tools/old.sh'):
        if not any(c.startswith(rel + ' ') for c in caught):
            problems.append('程式引用封存路徑沒被擋：%s' % rel)
    if any(c.startswith('docs/notes.md') for c in caught):
        problems.append('文件提到封存路徑被當成程式引用')
    if archive_problems(root, ['tools/reader.py'], blobs.get, frozen, ('tools/reader.py',)):
        problems.append('已登記（經使用者同意）的讀取者仍被擋')
    # 不在 FROZEN_ARCHIVES 的封存檔一樣不能被程式引用；索引例外。
    other = 'old-' + 'plan.md'
    (root / 'tools/plan.py').write_text("PLAN = '%s'\n" % other, encoding='utf-8')
    (root / 'tools/index.py').write_text("INDEX = 'README.md'\n", encoding='utf-8')
    later = ['tools/plan.py', 'tools/index.py', ARCHIVE_DIR + other, ARCHIVE_INDEX]
    caught = archive_problems(root, later, blobs.get, frozen, ())
    if not any(c.startswith('tools/plan.py ') for c in caught):
        problems.append('程式引用凍結原件以外的封存檔沒被擋')
    if any(c.startswith('tools/index.py ') for c in caught):
        problems.append('封存索引的通用檔名被當成封存檔')
    for label, lookup in (('內容改動', {ARCHIVE_DIR + new: 'b' * 40}.get),
                          ('搬走或刪掉', {}.get)):
        if not archive_problems(root, [], lookup, frozen, ()):
            problems.append('封存原件%s沒被擋' % label)

    # 文件檢查只略過 archive/docs/，不能連帶略過別處的死連結：熱歷史（現在是 docs/history.md）與
    # archive/ 底下其他資料夾的說明檔照常檢查（v3 Q44、Q45）。
    (root / 'docs/history').mkdir(parents=True)
    (root / 'archive/other').mkdir(parents=True)
    (root / 'archive/docs/x.md').write_text('[死](nowhere.md)\n', encoding='utf-8')
    (root / 'archive/other/README.md').write_text('[死](nowhere.md)\n', encoding='utf-8')
    (root / 'docs/history/h.md').write_text('[死](nowhere.md)\n', encoding='utf-8')
    (root / 'docs/live.md').write_text('[死](nowhere.md)\n', encoding='utf-8')
    checked = ['archive/other/README.md', 'docs/history/h.md', 'docs/live.md']
    scanned = repo_scanned_files(['archive/docs/x.md'] + checked + ['src/kit/kit.md'])
    with pushd(root):
        dead = product_checker().check_links([pathlib.Path(p) for p in scanned if p.endswith('.md')])[1]
    if (scanned != checked
            or not all(any(d.startswith(p) for d in dead) for p in checked)):
        problems.append('封存區的略過蓋到別處：掃描 %s、死連結 %s' % (scanned, dead))

    if problems:
        record('FAIL', '封存原件', '；'.join(problems))
        return False
    record('OK', '封存原件', '%d 份凍結原件 blob 未變、程式與測試不引用封存區任何檔、文件檢查不讀封存區；'
           '引用／其他封存檔／改動／搬走／略過外溢五種反例都擋下，已登記讀取者與索引放行'
           % len(FROZEN_ARCHIVES))
    return True


def linked_version(agents, pattern):
    """(路徑, 版本號)：AGENTS 裡第一個符合 pattern 的連結；檔名不帶版本號時版本號是 None，沒有連結就 (None, None)。"""
    for link in pattern.finditer(agents):
        numbers = [int(n) for n in VERSION_TOKEN.findall(link.group(1).rsplit('/', 1)[-1])]
        return link.group(1), (max(numbers) if numbers else None)
    return None, None


def current_version(agents, read):
    """(現行版本, 問題)：AGENTS 連到的需求書的版本號（v3 Q47）。

    版本號取檔名或檔頭的版本行（「> 版本：N。」，v3 決策書是「> 決策版本：N。」）；兩邊都有時要相同，
    兩邊都沒有就讀不出版本。2026-12-07 起 v4 的需求檔名不帶版本號，靠檔頭那一行。
    """
    path, number = linked_version(agents, BOOK_LINK)
    if path is None:
        return None, 'AGENTS.md 找不到需求書的連結（檔名含 requirements）'
    try:
        book = read(path)
    except OSError:
        return None, '讀不到 %s' % path
    line = BOOK_VERSION.search(book)
    if line and number is not None and int(line.group(1)) != number:
        return None, '%s 的版本行跟檔名的版本號不同' % path
    if line:
        return int(line.group(1)), ''
    if number is None:
        return None, '%s 的檔名與檔頭都沒有版本號' % path
    return number, ''


def phase_exited(plan, number):
    """路線圖「各期進度」裡第 number 期是否已退出：True／False；找不到表或那一列（含「2–5」這種範圍列）時 None。"""
    section = re.search(r'^#{2,3} 各期進度\s*$(.*?)(?=^#{1,3} |\Z)', plan or '', re.M | re.S)
    if not section:
        return None
    for line in section.group(1).split('\n'):
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 2 and re.match(r'%d(?![0-9–-])' % number, cells[0]):
            return cells[1].startswith('已退出')
    return None


def phase_one_exited(plan):
    """路線圖（2026-12-07 前是實施計畫）「各期進度」裡期 1 是否已退出：True／False；找不到這張表或期 1 那列時 None。

    v4 期 1 開工時 AGENTS 先改指 v4，v3 的約束文件與改讀它們的程式到期 1 退出前才處理；
    舊版名稱掃描據此決定 v3 殘留算過渡中還是殘留（r3 A 項次 51）。
    """
    section = re.search(r'^#{2,3} 各期進度\s*$(.*?)(?=^#{1,3} |\Z)', plan or '', re.M | re.S)
    if not section:
        return None
    for line in section.group(1).split('\n'):
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 2 and re.match(r'1(?![0-9])', cells[0]):
            return cells[1].startswith('已退出')
    return None


def version_name_problems(current, tracked, read_text, pending=None):
    """archive/ 與現行或較新版本的草稿區以外，屬於舊版本名稱的東西（v3 Q47）。文件內文的對照與歷史說明不查。

    給了 pending（一個 list）時是過渡期：只帶上一版（current - 1）版本號的項目放進 pending，不算問題；
    更舊的版本號與對封存資料夾的引用照樣算問題。
    """
    bad = []

    def put(old, message):
        (pending if pending is not None and set(old) == {current - 1} else bad).append(message)

    for rel in tracked:
        if rel.startswith('archive/'):
            continue
        draft = DRAFT_DIR.match(rel)
        if draft and int(draft.group(1)) >= current:
            continue
        old = sorted({int(n) for n in VERSION_TOKEN.findall(rel) if int(n) < current})
        if old:
            put(old, '%s：檔名或資料夾名帶舊版本號 %s' % (rel, '、'.join('v%d' % n for n in old)))
        if not rel.endswith(ARCHIVE_CODE_SUFFIXES):
            continue
        text = read_text(rel)
        for number, line in enumerate((text or '').split('\n'), 1):
            labels = sorted({int(a or b) for a, b in VERSION_LABEL.findall(line)} & set(range(current)))
            if labels:
                put(labels, '%s:%d：識別字或標籤帶舊版本號' % (rel, number))
            if ARCHIVED_VERSION.search(line):
                bad.append('%s:%d：程式引用 archive/ 底下的版本封存資料夾' % (rel, number))
    return bad


def step_version_names(tmp):
    """版本更替（2026-11-18，需求決策書 v3 Q47）。

    新的穩定版本成為權威後，舊版本名稱的檔案、資料夾、程式識別字與對封存版本的引用都要清掉。
    現行版本從 AGENTS 連到的決策書讀，所以換版只要 AGENTS 改連新版，這一項就開始要求清理。
    """
    def read_repo(rel):
        try:
            return (ROOT / rel).read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            return None
    problems = []
    pending = []
    exited = None
    agents_text = read_lf(ROOT / 'AGENTS.md')
    current, why = current_version(agents_text, lambda rel: (ROOT / rel).read_text(encoding='utf-8'))
    if current is None:
        problems.append(why)
    else:
        road_path, road_number = linked_version(agents_text, ROADMAP_LINK)
        if road_path is None:
            road_path, road_number = linked_version(agents_text, PLAN_LINK)
        if road_path and road_number in (current, None):
            exited = phase_one_exited(read_repo(road_path))
        tracked = [p for p in run(['git', 'ls-files', '-z'], cwd=ROOT).stdout.split('\0') if p]
        problems += version_name_problems(current, tracked, read_repo,
                                          pending if exited is False else None)

    # 反例用合成的現行版本 3。版本號一律在執行時拼出來：本檔自己也在掃描範圍內，
    # 寫死的字面值換版後會變成「舊版本名稱」擋住自己。
    def v(n):
        return 'v' + str(n)
    book = 'project-bootstrap-requirements-decision-%s.md' % v(3)
    agents = '唯一需求書是[需求決策書 %s](%s)。' % (v(3), book)
    texts = {book: '> 決策版本：3。2026-11-13 起是現行需求權威\n'}
    if current_version(agents, lambda rel: texts[rel]) != (3, ''):
        problems.append('版本來源：正常的 AGENTS 與決策書讀不出 3')
    for label, a, t in (('AGENTS 沒連決策書', '唯一需求書在別處。', texts),
                        ('決策版本行跟檔名不同', agents, {book: '> 決策版本：4。\n'}),
                        ('決策書讀不到', agents, {})):
        def read(rel, t=t):
            if rel not in t:
                raise OSError(rel)
            return t[rel]
        if current_version(a, read)[0] is not None:
            problems.append('版本來源反例沒被擋：' + label)
    # 過渡：AGENTS 改連草稿區的新版需求檔（沒有「決策版本」行），讀得出新版本號
    draft_book = '%s_draft/requirements_%s.md' % (v(4), v(4))
    if current_version('約束文件是[需求](%s)。' % draft_book, lambda rel: {draft_book: '# 需求\n'}[rel]) != (4, ''):
        problems.append('版本來源：連到草稿區新版需求檔的 AGENTS 讀不出 4')
    # 檔名不帶版本號：版本只在檔頭「> 版本：N。」；沒有那一行就讀不出版本
    plain = '約束文件是[需求](docs/requirements.md)。'
    if current_version(plain, lambda rel: {'docs/requirements.md': '# 需求\n\n> 版本：4。\n'}[rel]) != (4, ''):
        problems.append('版本來源：檔名不帶版本號、檔頭有版本行，讀不出 4')
    if current_version(plain, lambda rel: {'docs/requirements.md': '# 需求\n'}[rel])[0] is not None:
        problems.append('版本來源反例沒被擋：檔名與檔頭都沒有版本號')
    # 期 1 狀態：未開始與進行中算過渡，已退出才從嚴；沒有表或沒有期 1 那列不放寬
    for label, plan, want in (('期 1 併在範圍列', '## 各期進度\n\n| 期 | 狀態 |\n|---|---|\n| 1–5 | 未開始 |\n', False),
                              ('期 1 進行中', '## 各期進度\n\n| 1 接力核心 | 進行中 |\n| 2 跨工具 | 未開始 |\n', False),
                              ('期 1 已退出', '## 各期進度\n\n| 1 接力核心 | 已退出 |\n| 10 其他 | 未開始 |\n', True),
                              ('沒有各期進度', '## 分期\n\n| 1 接力核心 | 已退出 |\n', None),
                              ('只有期 10', '## 各期進度\n\n| 10 其他 | 進行中 |\n', None),
                              ('路線圖的三級標題', '## 目標與分期\n\n### 各期進度\n\n| 1 接力核心 | 進行中 |\n\n## 項目\n\n| 1 接力核心 | 已退出 |\n', False)):
        if phase_one_exited(plan) is not want:
            problems.append('期 1 狀態讀錯：' + label)
    # 反例：檔名、識別字、封存引用；放行：現行與較新的版本、工具版本號、文件內文、封存區本身
    files = {
        'docs/plan-%s.md' % v(2): '', 'docs/plan-%s.md' % v(3): '', 'docs/plan-%s-draft.md' % v(4): '',
        'archive/%s-old/tools/x.py' % v(2): 'def step_%s(): pass\n' % v(2),
        'tools/label.py': 'def step_%s():\n    pass\n' % v(2),
        'tools/temp.py': "PREFIX = 'bootstrap-%s-x'\n" % v(1),
        'tools/ref.py': "OLD = 'archive/%s-x/a.py'\n" % v(1),
        'tools/ok.py': "TOOL = '%s.1.277'\n# %s 時代的做法，見歷史紀錄\nNEW = 'step_%s'\n" % (v(2), v(2), v(3)),
        'docs/history.md': 'step_%s 與 archive/%s-x 是舊名\n' % (v(2), v(1)),
    }
    found = version_name_problems(3, sorted(files), files.get)
    for rel in ('docs/plan-%s.md' % v(2), 'tools/label.py', 'tools/temp.py', 'tools/ref.py'):
        if not any(f.startswith(rel) for f in found):
            problems.append('反例沒被擋：' + rel)
    for rel in ('docs/plan-%s.md' % v(3), 'docs/plan-%s-draft.md' % v(4), 'archive/', 'tools/ok.py',
                'docs/history.md'):
        if any(f.startswith(rel) for f in found):
            problems.append('不該擋的被擋：' + rel)
    # 過渡期與草稿區：現行 4、期 1 未退出時，只帶 3 的列為過渡中；更舊的版本號與封存引用照擋；
    # 現行與較新版本的草稿區不掃，舊版草稿區照擋
    files = {
        'docs/plan-%s.md' % v(3): '', 'docs/plan-%s.md' % v(2): '',
        'tools/now.py': 'def step_%s(): pass\n' % v(3),
        'tools/older.py': 'def step_%s(): pass\n' % v(2),
        'tools/ref.py': "OLD = 'archive/%s-x/a.py'\n" % v(3),
        '%s_draft/%s-notes.md' % (v(4), v(3)): '', '%s_draft/x.md' % v(5): '', '%s_draft/x.md' % v(2): '',
    }
    held = []
    found = version_name_problems(4, sorted(files), files.get, held)
    for rel in ('docs/plan-%s.md' % v(2), 'tools/older.py', 'tools/ref.py', '%s_draft/x.md' % v(2)):
        if not any(f.startswith(rel) for f in found):
            problems.append('過渡期反例沒被擋：' + rel)
    for rel in ('docs/plan-%s.md' % v(3), 'tools/now.py'):
        if not any(f.startswith(rel) for f in held) or any(f.startswith(rel) for f in found):
            problems.append('過渡期沒列為過渡中：' + rel)
    for rel in ('%s_draft/' % v(4), '%s_draft/' % v(5)):
        if any(f.startswith(rel) for f in found + held):
            problems.append('草稿區不該掃：' + rel)
    strict = version_name_problems(4, sorted(files), files.get)
    if not any(f.startswith('docs/plan-%s.md' % v(3)) for f in strict):
        problems.append('期 1 退出後，上一版的殘留沒被擋')

    if problems:
        record('FAIL', '版本更替', '；'.join(problems))
        return False
    transition = ''
    if pending:
        transition = ('；過渡中：實施計畫期 1 未退出，上一版殘留 %d 處（%s 等）留到期 1 退出前清掉'
                      % (len(pending), pending[0]))
    record('OK', '版本更替', '現行版本 v%d（AGENTS 連到的需求書的檔頭版本行或檔名，兩邊都有時一致）；archive/ 與草稿區以外沒有舊版本名稱的'
           '檔案、資料夾或程式識別字，程式不引用版本封存資料夾；版本來源 4 種反例與 3 種正常連結、期 1 狀態 6 種、檔名／識別字／封存引用 4 種、'
           '過渡期與草稿區 8 種案例都照預期，現行與較新版本、工具版本號、文件內文與封存區放行%s' % (current, transition))
    return True


# D16 殘留掃描的另一半：版本號以外的舊名字。舊名從版本更替表（sync_project.py 的 MOVES、
# HANDOFF_RENAMES）讀，再加上整份退役、沒有新名字可搬的檔。文件內文點名舊項目是說明（D16 允許），
# 不查；要查的是檔名與資料夾名、程式（不含註解行）裡的字串，以及任何檔裡的 `source:` 標籤。
RETIRED_NAMES = {'PROJECT-BOOTSTRAP.md': 'v3 的部署包單檔；2026-11-18 起由 src/kit 生成，不再存在（專用規則 4）'}
# 要認得舊名才能做事的檔，整份不掃；每一個寫明為什麼。
RESIDUE_HOLDERS = {
    'tools/sync_project.py': '版本更替表本身，要認得舊名才搬得動',
    'tools/build_kit.py': '擋 PROJECT-BOOTSTRAP.md 被放回來',
    'tools/verify_bootstrap.py': '舊版偵測與反例',
    'tests/': '反例',
    'tools/skill_split_baseline.json': '拆分前原文的逐行紀錄',
}
RESIDUE_SKIP = ('archive/', 'docs/history.md', 'CHANGELOG.md', 'bootstrap.py')
RESIDUE_CODE = ('.py', '.sh', '.cmd', '.json', '.toml', '.yml')
RESIDUE_COMMENT = ('#', 'REM', '::', '//')


def retired_names():
    """→ (舊名清單, 退役的資料夾)。從版本更替表讀，免得兩邊各列一份、遲早對不上。"""
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import sync_project
    finally:
        sys.path.pop(0)
    names = [old for old, _ in sync_project.MOVES]
    names += [re.sub(r'^[-#*\s]+|[*：:\s]+$', '', old) for old, _ in sync_project.HANDOFF_RENAMES]
    names += list(RETIRED_NAMES)
    dirs = {os.path.dirname(old) + '/' for old, new in sync_project.MOVES
            if '/' in old and os.path.dirname(old) != os.path.dirname(new)}
    return names, dirs


def residue_findings(tracked, read_text, names, dirs, holders=RESIDUE_HOLDERS):
    """現行區裡版本號以外的舊名字 → 問題清單（每項一行）。封存區、草稿區與歷史紀錄不掃。"""
    label = re.compile(r'source:\s*(?:%s)' % '|'.join(map(re.escape, names)))
    mention = re.compile('|'.join(map(re.escape, names)))
    found = []
    for rel in tracked:
        if rel.startswith(RESIDUE_SKIP) or DRAFT_DIR.match(rel):
            continue
        if rel in names or rel.startswith(tuple(dirs)):
            found.append('%s：檔名或資料夾名是舊名' % rel)
        if rel.startswith(tuple(holders)):
            continue
        code = (rel[:-len('.tmpl')] if rel.endswith('.tmpl') else rel).endswith(RESIDUE_CODE)
        for number, line in enumerate((read_text(rel) or '').split('\n'), 1):
            if label.search(line):
                found.append('%s:%d：source 標籤是舊名' % (rel, number))
            elif code and mention.search(line) and not line.strip().startswith(RESIDUE_COMMENT):
                found.append('%s:%d：程式裡用舊名「%s」' % (rel, number, mention.search(line).group(0)))
    return found


# F53／通則 2：部署文件不引用不部署的東西。部署專案拿不到範本說明、需求、決策紀錄與查核報告，
# 讀到這些編號只會卡住。能機械抓到的部分在範本端擋：所有部署出去的檔都從 src/kit/files 來。
FOREIGN_REFS = (
    ('需求或實施編號', re.compile(r'(?<![A-Za-z0-9_${])[FDI][0-9]{1,2}[ab]?(?![A-Za-z0-9_])')),
    ('決策編號', re.compile(r'(?<![A-Za-z0-9_${])Q[0-9]{1,3}(?![A-Za-z0-9_])')),
    ('查核編號', re.compile(r'(?<![A-Za-z0-9_${])R[0-9]{2}(?![A-Za-z0-9_])|查核報告')),
    ('決策書', re.compile(r'決策書|需求決策')),
    ('範本說明的章節', re.compile(r'部署包第\s*[0-9]+\s*節|範本說明第|見\s*[0-9]+\.[0-9]+|kit\.md')),
)


def foreign_reference_findings(files, read_text, patterns=FOREIGN_REFS):
    found = []
    for rel in files:
        for number, line in enumerate((read_text(rel) or '').split('\n'), 1):
            for kind, pattern in patterns:
                hit = pattern.search(line)
                if hit:
                    found.append('%s:%d：%s「%s」' % (rel, number, kind, hit.group(0)))
                    break
    return found


def step_template_references():
    title = '範本不引用不部署的東西'
    problems = []
    samples = {
        'a.sh': '# 2026-11-12（決策書 Q27）：只看 command\n', 'b.py': '# 查核報告 F04\n',
        'c.md': '遠端驗收見 3.11。\n', 'd.py': '    # R07：不得部分 stage\n', 'e.md': '照 D12 只報事實。\n',
        'ok.sh': 'echo "$F1" "${D2}" F1rst Q&A\nmode-a.md 與 2026-11-12\n', 'ok.md': '版本 v2026-11-14.3，HTTP 401\n',
    }
    found = foreign_reference_findings(sorted(samples), samples.get)
    for rel in ('a.sh', 'b.py', 'c.md', 'd.py', 'e.md'):
        if not any(f.startswith(rel + ':') for f in found):
            problems.append('反例沒被報：' + rel)
    for rel in ('ok.sh', 'ok.md'):
        if any(f.startswith(rel + ':') for f in found):
            problems.append('不該報的被報：%s（%s）' % (rel, [f for f in found if f.startswith(rel)]))
    if foreign_reference_findings(sorted(samples), samples.get, ()):
        problems.append('停用比對後反例仍被報出')
    base = ROOT / 'src/kit/files'
    templates = sorted(p.relative_to(ROOT).as_posix() for p in base.rglob('*.tmpl'))
    found = foreign_reference_findings(templates, lambda rel: read_lf(ROOT / rel))
    if found:
        problems.append('%d 處：%s' % (len(found), '；'.join(found[:5])))
    if problems:
        record('FAIL', title, '；'.join(problems))
        return False
    record('OK', title, '%d 個範本沒有需求、實施、決策或查核編號，沒有決策書或範本說明的章節（部署專案讀不到它們）；'
           '5 種反例、2 種放行（shell 變數、版本號、狀態碼），停用比對後反例不再報出' % len(templates))
    return True


def step_retired_names():
    """D16：版本號以外的舊名字。v4 生效（路線圖期 5 已退出）前列為提醒，之後從嚴。"""
    title = '版本更替殘留（舊名）'
    names, dirs = retired_names()
    problems = []
    # 反例與放行：檔名、資料夾、程式字串、標籤要報；文件內文、註解、封存與歷史、豁免檔、草稿區不報。
    files = {
        'tools/check_docs.py': '', 'docs/ai-notes/notes.md': '',
        'tools/a.py': "FIELD = '待續分支'\n", 'tools/b.sh': '# 舊名 check_docs.py 已改名\n',
        'docs/c.md': '<!-- source: PROJECT-BOOTSTRAP.md v1 -->\n舊的 ARCHITECT.md 已改名。\n',
        'docs/d.md.tmpl': '說明：ARCHITECT.md 改名了。\n', 'tools/e.py.tmpl': "X = 'ARCHITECT.md'\n",
        'archive/old.py': "X = '待續分支'\n", 'docs/history.md': 'source: PROJECT-BOOTSTRAP.md\n',
        'tools/holder.py': "X = '待續分支'\n", 'v9_draft/x.py': "X = '待續分支'\n",
    }
    found = residue_findings(sorted(files), files.get, names, dirs, {'tools/holder.py': 'test'})
    for want in ('tools/check_docs.py：', 'docs/ai-notes/notes.md：', 'tools/a.py:1', 'docs/c.md:1', 'tools/e.py.tmpl:1'):
        if not any(f.startswith(want) for f in found):
            problems.append('反例沒被報：' + want)
    for rel in ('tools/b.sh', 'docs/c.md:2', 'docs/d.md.tmpl', 'archive/', 'docs/history.md', 'tools/holder.py', 'v9_draft/'):
        if any(f.startswith(rel) for f in found):
            problems.append('不該報的被報：' + rel)
    for label, plan, want in (('期 5 已退出', '## 各期進度\n\n| 5 v4 生效 | 已退出 |\n', True),
                              ('期 5 進行中', '## 各期進度\n\n| 5 v4 生效 | 進行中 |\n', False),
                              ('範圍列 2–5', '## 各期進度\n\n| 2–5 | 未開始 |\n', None)):
        if phase_exited(plan, 5) is not want:
            problems.append('期 5 狀態讀錯：' + label)
    if problems:
        record('FAIL', title, '；'.join(problems))
        return False
    tracked = [p for p in run(['git', 'ls-files', '-z'], cwd=ROOT).stdout.split('\0') if p]

    def read_repo(rel):
        try:
            return (ROOT / rel).read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            return None
    residue = residue_findings(tracked, read_repo, names, dirs)
    road = read_repo('docs/roadmap.md')
    strict = phase_exited(road, 5) is True
    kinds = {}
    for f in residue:
        kind = f.split('：', 1)[1].split('「')[0]
        kinds[kind] = kinds.get(kind, 0) + 1
    summary = '、'.join('%s %d 處' % kv for kv in sorted(kinds.items()))
    detail = '舊名 %s（從版本更替表與 RETIRED_NAMES 讀）' % '、'.join(names)
    if residue and strict:
        record('FAIL', title, 'v4 已生效，現行區還有 %s：%s' % (summary, '；'.join(residue[:5])))
        return False
    if residue:
        record('NOTE', title, '期 5 退出前要清完（路線圖期 5 退出條件「D16 掃描無殘留」）：%s，例如 %s；%s；'
               '5 種反例與 7 種放行、期 5 狀態 3 種' % (summary, residue[0], detail))
        return True
    record('OK', title, '現行區沒有舊名的檔名、資料夾、程式字串或 source 標籤；%s；5 種反例與 7 種放行、期 5 狀態 3 種' % detail)
    return True


def step_repo_pre_push(dest, tmp):
    """本 repo 的 push 前 hook 要跟部署包 3.11 逐位元組相同（v3 F10）。

    F10 是 v3 唯一要「阻擋」的需求：推權威分支、這次推送沒改 HANDOFF.md、origin 的「工作中」
    又是「無（已交棒）」時擋下。行為由「AI push 提醒情境」對部署 hook 實跑；接線由
    「本 repo 兩份接線」守，這裡再對接線守門跑負向測試。
    """
    issues = []
    path = ROOT / REPO_PRE_PUSH_HOOK
    deployed = read_lf(dest / '.claude/hooks/pre-push-handoff.sh')
    if not path.is_file():
        issues.append('%s 不存在' % REPO_PRE_PUSH_HOOK)
    elif read_lf(path) != deployed:
        issues.append('%s 跟部署包 3.11 不同：改完部署包要手動重貼（sync_project 拒絕本 repo）'
                      % REPO_PRE_PUSH_HOOK)

    good = {rel: (ROOT / rel).read_text(encoding='utf-8') for rel in REPO_WIRING}

    def wiring(edit=None, drop=()):
        base = tmp / ('pre-push-wiring-%d' % len(list(tmp.glob('pre-push-wiring-*'))))
        for rel, text in good.items():
            data = json.loads(text)
            if edit and rel in edit:
                edit[rel](data)
            (base / rel).parent.mkdir(parents=True, exist_ok=True)
            (base / rel).write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        for rel in (REPO_START_HOOK, REPO_PRE_PUSH_HOOK):
            if rel not in drop:
                (base / rel).parent.mkdir(parents=True, exist_ok=True)
                (base / rel).write_text('#!/bin/sh\n', encoding='utf-8')
        return repo_wiring_problems(base)[0]

    def handler(cmd, matcher='Bash|PowerShell'):
        return [{'matcher': matcher, 'hooks': [{'type': 'command', 'command': cmd}]}]

    push_cmd = 'bash "%s"' % REPO_PRE_PUSH_HOOK
    if wiring():
        issues.append('現行接線複本被判有問題：' + '；'.join(wiring()))
    breakers = {
        'Codex 沒接 PreToolUse': {'.codex/hooks.json': lambda d: d['hooks'].pop('PreToolUse')},
        'Claude Code 沒接 PreToolUse': {'.claude/settings.json': lambda d: d['hooks'].pop('PreToolUse')},
        'PreToolUse 指向別支': {'.claude/settings.json': lambda d: d['hooks'].update(PreToolUse=handler('bash other.sh'))},
        'matcher 只剩 Bash': {'.claude/settings.json': lambda d: d['hooks'].update(PreToolUse=handler(push_cmd, 'Bash'))},
        '接回動作提醒的 PostToolUse': {'.claude/settings.json': lambda d: d['hooks'].update(PostToolUse=handler(push_cmd))},
        'SessionStart 指向 push 前 hook': {'.claude/settings.json': lambda d: d['hooks'].update(SessionStart=handler(push_cmd))},
    }
    for name, edit in breakers.items():
        if not wiring(edit):
            issues.append('負向測試沒擋住：' + name)
    if not wiring(drop=(REPO_PRE_PUSH_HOOK,)):
        issues.append('負向測試沒擋住：push 前 hook 腳本不存在')
    record('FAIL' if issues else 'OK', '本 repo push 前 hook', '；'.join(issues) if issues else
           'repo-pre-push.sh 跟部署包 3.11 逐位元組相同，兩份接線的 PreToolUse 都指向它；接線守門 %d 個負向測試都擋住'
           '（行為由「AI push 提醒情境」對部署 hook 實跑）' % (len(breakers) + 1))


def codex_rules_copy_problem(path, deployed):
    """本 repo 的 Codex 規則檔要是部署包 3.25 的逐位元組副本；回傳問題或 None。"""
    if not path.is_file():
        return '%s 不存在' % REPO_CODEX_RULES
    if read_lf(path) != deployed:
        return '%s 跟部署包 3.25 不同：改完部署包要手動重貼（sync_project 拒絕本 repo）' % REPO_CODEX_RULES
    return None


def step_repo_codex_rules(dest, tmp):
    """本 repo 2026-12-09 補裝 Codex 規則檔（共用結構的差距）。它跟兩支 repo hook 一樣是手貼副本，
    本 repo 不是同步目標，範本改了沒重貼也不會有人發現，所以逐位元組比對。"""
    title = '本 repo Codex 規則檔'
    deployed = read_lf(dest / REPO_CODEX_RULES)
    issues = [p for p in [codex_rules_copy_problem(ROOT / REPO_CODEX_RULES, deployed)] if p]
    fake = tmp / 'codex-rules-copy'
    fake.mkdir(parents=True, exist_ok=True)
    short = fake / 'handoff.rules'
    short.write_text(deployed.replace(deployed.strip().splitlines()[-1], ''), encoding='utf-8')
    if not codex_rules_copy_problem(short, deployed):
        issues.append('負向測試沒擋住：少一條規則')
    if not codex_rules_copy_problem(fake / 'missing.rules', deployed):
        issues.append('負向測試沒擋住：檔不存在')
    record('FAIL' if issues else 'OK', title, '；'.join(issues) if issues else
           '%s 跟部署包 3.25 逐位元組相同；2 個負向測試都擋住（少一條、檔不存在；擋得住什麼指令由'
           ' test_codex_rules_forbid_the_shared_rule_commands 對部署那份實跑）' % REPO_CODEX_RULES)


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


def wiring_command(script):
    """接線裡那一串 Unix 命令的唯一來源。

    期望值有兩份就是下一個會悄悄分岔的地方——這裡同時被「Codex Windows 接線」與
    「接線 cwd 定位」兩項引用。
    """
    return 'bash "$(git rev-parse --show-cdup).claude/hooks/%s"' % script


def wiring_command_windows(script):
    r"""Windows 那一欄多一次斜線正規化：`--show-cdup` 回的是 `../`，
    `cmd /d /c "../.claude\hooks\codex-hook.cmd"` 會死在 `'..' is not recognized`（2026-11-02 實測）。
    `commandWindows` 由 Codex 外層的 PowerShell 執行，所以用得上 `-replace`。
    """
    return (r"""cmd /d /c "$((git rev-parse --show-cdup) -replace '/','\')"""
            + r""".claude\hooks\codex-hook.cmd" """ + script)


def codex_wiring_problems(cfg, scripts):
    problems = []
    for event, script in scripts.items():
        hooks = [h for g in cfg.get('hooks', {}).get(event, []) for h in g.get('hooks', [])
                 if script in h.get('command', '')]
        if len(hooks) != 1:
            problems.append('%s 的 %s 接線不是一份' % (event, script))
            continue
        h = hooks[0]
        if h.get('command') != wiring_command(script):
            problems.append('%s 的 Unix 接線改變了' % event)
        windows = wiring_command_windows(script)
        if event == 'PreToolUse':
            windows += '; exit $LASTEXITCODE'
        if h.get('commandWindows') != windows:
            problems.append('%s 沒經 Windows 啟動器執行同一支腳本' % event)
    return problems


def launcher_problems(result):
    """啟動器跑完 probe.sh 的結果哪裡不對；空的才是 stdin、輸出、stderr 與 exit 2 都保留。"""
    problems = []
    if result.returncode != 2:
        problems.append('結束碼')
    if result.stdout.strip() != 'Git status check:\n[git-check] stdin-survives':
        problems.append('stdout')
    if result.stderr.strip() != 'err:stdin-survives':
        problems.append('stderr')
    return problems


def missing_git_problem(result):
    """找不到 Git Bash 時沒有明確失敗（exit 1 而且說出原因）。"""
    return result.returncode != 1 or 'Git Bash not found' not in result.stderr


def exit_chain_problem(code):
    """PowerShell → cmd → Git Bash 整條鏈沒把 hook 的 exit 2 帶出來。"""
    return code != 2


def step_codex_windows(dest, tmp):
    """真部署發生過：已信任卻選到 WSL，exit 1；驗接線與實際 batch 的 stdin／結束碼。"""
    cfg = json.loads((dest / '.codex/hooks.json').read_text(encoding='utf-8'))
    scripts = {'SessionStart': 'git-freshness.sh', 'PreToolUse': 'pre-push-handoff.sh'}
    bad = codex_wiring_problems(cfg, scripts)
    for event in scripts:
        stale = json.loads(json.dumps(cfg))
        del stale['hooks'][event][0]['hooks'][0]['commandWindows']
        if not codex_wiring_problems(stale, scripts):
            bad.append('%s 拿掉 commandWindows 的負向測試沒擋住' % event)
    stale = json.loads(json.dumps(cfg))
    stale['hooks']['PreToolUse'][0]['hooks'][0]['commandWindows'] = 'bash .claude/hooks/pre-push-handoff.sh'
    if not codex_wiring_problems(stale, scripts):
        bad.append('Windows 改回 PATH bash 的負向測試沒擋住')
    own = json.loads((ROOT / '.codex/hooks.json').read_text(encoding='utf-8'))
    bad += codex_wiring_problems(own, {'SessionStart': 'repo-git-check.sh'})
    launcher = dest / '.claude/hooks/codex-hook.cmd'
    raw = launcher.read_bytes()
    body = raw.decode('ascii') if raw.isascii() else ''
    if not body or '\r' in body or re.search(r'^\s*(?::|\()|\(\s*$', body, re.M):
        bad.append('啟動器必須 ASCII、LF、無 label 與多行括號區塊')
    if (ROOT / '.claude/hooks/codex-hook.cmd').read_bytes() != raw:
        bad.append('本 repo 的 Windows 啟動器與權威範本不同')
    if bad:
        record('FAIL', 'Codex Windows 接線', '；'.join(bad))
        return False
    record('OK', 'Codex Windows 接線',
           '兩個事件與本 repo 均用 commandWindows；Unix 命令保留；三個負向測試通過，啟動器 ASCII／LF 且副本一致')

    import sync_project as sp
    project = tmp / 'codex-upgrade'
    (project / '.codex').mkdir(parents=True)
    old = json.loads(json.dumps(cfg))
    for groups in old['hooks'].values():
        for group in groups:
            for h in group['hooks']:
                h.pop('commandWindows', None)
    old['hooks']['SessionStart'].append({'hooks': [{'type': 'command', 'command': 'project-own'}]})
    wiring = project / '.codex/hooks.json'
    wiring.write_text(json.dumps(old), encoding='utf-8')
    skill = project / '.claude/skills/handoff/SKILL.md'
    skill.parent.mkdir(parents=True)
    skill.write_text('project skill must stay untouched', encoding='utf-8')
    preview = sp.sync(project, dest, codex_only=True)
    if preview.changed != 3 or preview.errors or (project / sp.CODEX_LAUNCHER).exists() \
            or (project / sp.CODEX_RULES).exists():
        bad.append('Codex 限定預演沒有列出三項（接線、啟動器、執行規則），或竟然寫檔')
    plan = sp.sync(project, dest, codex_only=True)
    changed = len(sp.apply_plan(plan)[0])
    got = json.loads(wiring.read_text(encoding='utf-8'))
    if changed != 3 or codex_wiring_problems(got, scripts) \
            or read_lf(project / sp.CODEX_RULES) != read_lf(dest / sp.CODEX_RULES):
        bad.append('舊專案沒同時升級接線、新增啟動器與執行規則')
    if skill.read_text(encoding='utf-8') != 'project skill must stay untouched':
        bad.append('Codex 限定同步竟改了 SKILL.md')
    if not any(h.get('command') == 'project-own' for g in got['hooks']['SessionStart'] for h in g['hooks']):
        bad.append('Codex 同步洗掉專案自己的 hook')
    if sp.sync(project, dest, codex_only=True).changed != 0:
        bad.append('Codex 限定同步重跑仍改檔')
    absent = tmp / 'codex-absent'
    absent.mkdir()
    if sp.sync(absent, dest, codex_only=True).changed or list(absent.iterdir()):
        bad.append('沒有 Codex 接線的專案被自動補裝')
    if bad:
        record('FAIL', 'Codex 接線升級', '；'.join(bad))
        return False
    record('OK', 'Codex 接線升級',
           '預演零寫入、舊接線補齊啟動器與執行規則、自有 hook 與 SKILL 保留、重跑零變更、沒裝 Codex 的專案不補裝')

    if os.name != 'nt':
        return True  # batch 執行只適用 Windows；其他平台仍跑上面的接線與升級測試。
    fixture = tmp / 'Codex 空白路徑' / '.claude/hooks'
    fixture.mkdir(parents=True)
    shim = fixture / 'codex-hook.cmd'
    shim.write_bytes(raw)
    write_lf(fixture / 'probe.sh',
             '#!/usr/bin/env bash\nIFS= read -r payload\nprintf "[git-check] %s\\n" "$payload"\n'
             'printf "err:%s\\n" "$payload" >&2\nexit 2\n')
    command = '"%s" /d /s /c ""%s" probe.sh"' % (os.environ['COMSPEC'], shim)
    r = run(command, cwd=tmp, stdin='stdin-survives\n')
    if launcher_problems(r):
        record('FAIL', 'Codex Windows 啟動器',
               '空白／中文路徑、不同 cwd、stdin 或 exit 2 沒保留：%r' % ((r.returncode, r.stdout, r.stderr),))
        return False
    # Codex 的 Windows hook 外面還有 PowerShell -Command；只測 cmd 會漏掉 2 被折成 1。
    powershell = shutil.which('powershell') or shutil.which('pwsh')
    if not powershell:
        record('SKIP', 'Codex Windows 結束碼', '找不到 PowerShell，無法驗完整啟動鏈')
        return None
    ps_command = cfg['hooks']['PreToolUse'][0]['hooks'][0]['commandWindows'].replace(
        'pre-push-handoff.sh', 'probe.sh')
    ps = run([powershell, '-NoProfile', '-NonInteractive', '-Command', ps_command],
             cwd=fixture.parents[1], stdin='stdin-survives\n')
    old_ps = run([powershell, '-NoProfile', '-NonInteractive', '-Command',
                  ps_command.replace('; exit $LASTEXITCODE', '')],
                 cwd=fixture.parents[1], stdin='stdin-survives\n')
    if exit_chain_problem(ps.returncode) or not exit_chain_problem(old_ps.returncode) or old_ps.returncode != 1:
        record('FAIL', 'Codex Windows 結束碼',
               'PowerShell 完整啟動鏈應回 2，拿掉明確 exit 應回 1 而且要被報出，實得 %s／%s'
               % (ps.returncode, old_ps.returncode))
        return False
    record('OK', 'Codex Windows 結束碼',
           'PowerShell → cmd → Git Bash 保留 exit 2；拿掉明確 exit 的負向測試重現 exit 1')
    # 原始回歸：只有方括號標記時，CLI 0.166.0 把它當 JSON。證明標頭真的不能被刪掉。
    # 另外兩個反例：吞掉 exit 2（push 前防呆會消失）、吞掉 stderr（模型看不到原因）。
    for what, old, new in (('stdout', b'echo Git status check:\n', b''),
                           ('結束碼', b'exit /b %ERRORLEVEL%', b'exit /b 0'),
                           ('stderr', b'"%BASH%" "%~dp0%~1"', b'"%BASH%" "%~dp0%~1" 2>nul')):
        if raw.count(old) != 1:
            record('FAIL', 'Codex Windows 啟動器', '%s 的負向測試沒有改到內容' % what)
            return False
        try:
            shim.write_bytes(raw.replace(old, new))
            negative = run(command, cwd=tmp, stdin='stdin-survives\n')
        finally:
            shim.write_bytes(raw)
        if launcher_problems(negative) != [what] or (what == 'stdout' and not negative.stdout.startswith('[git-check]')):
            record('FAIL', 'Codex Windows 啟動器',
                   '改壞 %s 的反例沒被照實報出：%r' % (what, (negative.returncode, negative.stdout, negative.stderr)))
            return False
    # Windows 啟動 cmd 時會重建 ProgramFiles；須在同一個 cmd 裡設定，負向情境才真的沒 Git。
    missing = fixture / 'missing-git.cmd'
    write_lf(missing, '@echo off\nset "ProgramFiles=%~dp0missing"\n'
             'set "ProgramFiles(x86)=%~dp0missing"\n'
             'set "LOCALAPPDATA=%~dp0missing"\n'
             'call "%~dp0codex-hook.cmd" probe.sh\nexit /b %ERRORLEVEL%\n', encoding='ascii')
    missing_command = '"%s" /d /s /c ""%s""' % (os.environ['COMSPEC'], missing)
    env = dict(os.environ, PATH=os.environ['SystemRoot'] + '\\System32')
    r = run(missing_command, cwd=tmp, env=env, stdin='no-git\n')
    if missing_git_problem(r):
        record('FAIL', 'Codex Windows 啟動器', '找不到 Git Bash 時沒明確失敗：%r' % ((r.returncode, r.stderr),))
        return False
    silent = re.sub(rb'if not defined BASH >&2 echo [^\n]*\n', b'', raw)
    try:
        shim.write_bytes(silent)
        negative = run(missing_command, cwd=tmp, env=env, stdin='no-git\n')
    finally:
        shim.write_bytes(raw)
    if silent == raw or not missing_git_problem(negative):
        record('FAIL', 'Codex Windows 啟動器', '拿掉「找不到 Git Bash」訊息的反例沒被報出')
        return False
    record('OK', 'Codex Windows 啟動器',
           '原生 cmd 實跑：中文／空白路徑、不同 cwd、純文字標頭、stdin／輸出內容／stderr／exit 2 保留；缺 Git Bash 明確 exit 1；四個負向測試通過')
    return True


def cwd_wiring_problems(name, cfg):
    """接線裡每個 command／commandWindows 都要先從 Git root 定位（rev-parse --show-cdup）。"""
    bad = []
    for groups in cfg.get('hooks', {}).values():
        for group in groups:
            for h in group.get('hooks', []):
                for key in ('command', 'commandWindows'):
                    cmd = h.get(key)
                    if cmd and 'rev-parse --show-cdup' not in cmd:
                        bad.append('%s 的 %s 沒從 Git root 定位：%s' % (name, key, cmd))
    return bad


def step_wiring_cwd(dest, tmp):
    """接線要從子目錄也找得到腳本（查核報告 F05）。

    hook 的 `command` 以 session 的 cwd 執行，從子目錄開 session 時舊接線是 exit 127，
    而 SessionStart 失敗跟「檢查過了沒事」在畫面上一樣。所以跑的是接線 JSON 裡原始的命令，
    不是直接拿完整路徑跑腳本（那在任何 cwd 都會過）。fixture 路徑含空白與中文；不打網路。
    """
    files = {
        '骨架 .claude/settings.json': dest / '.claude/settings.json',
        '骨架 .codex/hooks.json': dest / '.codex/hooks.json',
        '本 repo .claude/settings.json': ROOT / '.claude/settings.json',
        '本 repo .codex/hooks.json': ROOT / '.codex/hooks.json',
    }
    bad = []
    for name, path in files.items():
        if not path.exists():
            bad.append('%s 不存在' % name)
            continue
        bad += cwd_wiring_problems(name, json.loads(path.read_text(encoding='utf-8')))
    # 反例：直接用相對路徑叫腳本的接線要被報出來（F29：接線正確時這項本來沒有東西可抓）。
    probe = {'hooks': {'SessionStart': [{'hooks': [{'type': 'command', 'command': 'bash .claude/hooks/x.sh'}]}]}}
    if not cwd_wiring_problems('反例', probe):
        bad.append('反例沒被抓到：用相對路徑叫腳本的接線被當成會從 Git root 定位')
    if bad:
        record('FAIL', '接線 cwd 定位', '；'.join(bad))
        return False

    bash = find_bash()
    if not bash:
        record('SKIP', '接線 cwd 定位', '四份接線的文字檢查過了，但找不到看得懂 Windows 路徑的 bash，沒實跑')
        return None

    origin = tmp / 'cwd-origin.git'
    work = tmp / '我的 專案 cwd'
    run(['git', 'init', '-q', '--bare', str(origin)])
    shutil.copytree(dest, work, ignore=shutil.ignore_patterns('.git'))
    git(['init', '-q', '-b', 'main'], work)
    git(['add', '-A'], work)
    git(['commit', '-qm', 'init'], work)
    git(['remote', 'add', 'origin', str(origin)], work)
    git(['push', '-q', '-u', 'origin', 'main'], work)
    # 未推送、而且沒動 HANDOFF 的 commit：pre-push 防呆該回 2。拿 exit 2 當「腳本真的跑到了」
    # 的證據，比只看 exit 0 強——後者連「什麼都沒發生」都會過。
    with (work / 'README.md').open('a', encoding='utf-8', newline='') as fh:
        fh.write('\n驗證用改動\n')
    git(['commit', '-qam', 'docs: touch'], work)

    cfg = json.loads((work / '.codex/hooks.json').read_text(encoding='utf-8'))
    handler = {e: [h for g in groups for h in g['hooks']][0]
               for e, groups in cfg['hooks'].items()}
    env = dict(GIT_ENV, BOOTSTRAP_VERSION_CHECK='off')
    push = '{"tool_input":{"command":"git push origin main"}}'
    cases = []

    def check(name, ok, got):
        cases.append((name, ok, got))

    for sub in ('.', 'tools', 'docs'):
        cwd = work if sub == '.' else work / sub
        r = run([bash, '-c', handler['SessionStart']['command']], cwd=cwd, stdin='{}', env=env)
        check('%s 開場檢查' % sub, r.returncode == 0 and '[facts]' in r.stdout,
              (r.returncode, r.stdout[:100], r.stderr[:100]))
        r = run([bash, '-c', handler['PreToolUse']['command']], cwd=cwd, stdin=push, env=env)
        check('%s push 防呆' % sub, r.returncode == 2, (r.returncode, r.stderr[:100]))

    # 負向①：舊形式從子目錄必須失敗，否則這一項根本沒在量東西。
    r = run([bash, '-c', 'bash .claude/hooks/git-freshness.sh'],
            cwd=work / 'tools', stdin='{}', env=env)
    check('舊形式從子目錄→失敗（負向）', r.returncode != 0 and '[facts]' not in r.stdout,
          (r.returncode, r.stdout[:80]))

    if os.name == 'nt':
        powershell = shutil.which('powershell') or shutil.which('pwsh')
        if powershell:
            win = handler['SessionStart']['commandWindows']
            r = run([powershell, '-NoProfile', '-NonInteractive', '-Command', win],
                    cwd=work / 'tools', stdin='{}', env=env)
            check('Windows 啟動鏈從子目錄', r.returncode == 0 and '[facts]' in r.stdout,
                  (r.returncode, r.stdout[:100], r.stderr[:100]))
            # 負向②：拿掉斜線正規化就會變成 `../.claude\...`，cmd 吃不下混合斜線。
            naive = win.replace("$((git rev-parse --show-cdup) -replace '/','\\')",
                                '$(git rev-parse --show-cdup)')
            if naive == win:
                check('混合斜線負向測試改到了命令', False, naive)
            else:
                r = run([powershell, '-NoProfile', '-NonInteractive', '-Command', naive],
                        cwd=work / 'tools', stdin='{}', env=env)
                check('混合斜線從子目錄→失敗（負向）',
                      r.returncode != 0 and '[facts]' not in r.stdout,
                      (r.returncode, r.stdout[:80]))
        else:
            cases.append(('Windows 啟動鏈', None, '找不到 PowerShell'))

    failed = ['%s：實得 %r' % (n, got) for n, ok, got in cases if ok is False]
    if failed:
        record('FAIL', '接線 cwd 定位', '；'.join(failed))
        return False
    skipped = [n for n, ok, _ in cases if ok is None]
    done = '、'.join(n for n, ok, _ in cases if ok)
    if skipped:
        record('SKIP', '接線 cwd 定位', '%s；跳過：%s' % (done, '、'.join(skipped)))
        return None
    record('OK', '接線 cwd 定位', done)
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


def step_eol(dest):
    # 封存區不開檔（v3 Q39）；它在 Git 裡的內容由「封存原件」的 blob 比對守。
    tracked = [
        ROOT / p for p in
        run(['git', 'ls-files'], cwd=ROOT).stdout.split('\n')
        if p and not p.startswith(ARCHIVE_DIR)
    ]
    generated = [f for f in dest.rglob('*') if f.is_file() and '.git' not in f.parts]
    bad = [f for f in tracked + generated if f.is_file() and crlf_count(f)]
    # 反例：一個含 CRLF 的檔要被數到，純 LF 的不算（F29：repo 乾淨時這項本來沒有任何東西可抓）。
    probe = pathlib.Path(tempfile.mkdtemp(prefix='eol-probe-'))
    try:
        (probe / 'crlf.txt').write_bytes(b'a\r\nb\r\n')
        (probe / 'lf.txt').write_bytes(b'a\nb\n')
        if crlf_count(probe / 'crlf.txt') != 2 or crlf_count(probe / 'lf.txt'):
            bad.append(probe / '反例沒照預期：CRLF 檔要數到 2、LF 檔要是 0')
    finally:
        shutil.rmtree(probe, ignore_errors=True)
    if bad:
        record('FAIL', '行末全 LF', f'{len(bad)} 檔含 CRLF：{[str(b) for b in bad[:5]]}')
        return False
    record('OK', '行末全 LF', f'本 repo {len(tracked)} 檔＋骨架 {len(generated)} 檔；1 個反例、1 個放行樣本')
    return True


FRESHNESS_DAYS = 90
# 權威清單在部署包「這張表的保鮮期」那一段，這裡只是它的副本（用途只有放進 fail 訊息）。
# 網址要跟部署包同步改，指著轉址等於每次重查都先撞一次牆。
FRESHNESS_PAGES = ('code.claude.com/docs/en/hooks', 'code.claude.com/docs/en/memory',
                   'learn.chatgpt.com/docs/hooks', 'learn.chatgpt.com/docs/build-skills')


def step_table_freshness():
    """「跨工具與跨平台」那張表的查證日期不得超過 FRESHNESS_DAYS 天。

    外部工具能力的斷言會無聲過期，同一種錯踩過兩次，第一次之後加的警告沒擋住第二次。
    這一項只保證有人看過日期，不保證真的重查；90 天一次，不會變成反射動作。
    """
    if os.environ.get('BOOTSTRAP_FRESHNESS') == 'off':
        record('SKIP', '跨工具表保鮮期', 'BOOTSTRAP_FRESHNESS=off')
        return True
    today = datetime.date.today()
    problem, checked, age = freshness_problem(kit_text(), today)
    # 反例：日期太舊、找不到日期，都要被報出來（F29：日期還新時這項本來沒有東西可抓）。
    if not freshness_problem('查證日期：2000-01-01', today)[0] or not freshness_problem('沒有日期', today)[0]:
        problem = problem or '反例沒被抓到：過期或缺查證日期被當成還新'
    if problem:
        record('FAIL', '跨工具表保鮮期', problem)
        return False
    record('OK', '跨工具表保鮮期', '查證日期 %s，%d 天內（上限 %d）；2 個反例' % (checked, age, FRESHNESS_DAYS))
    return True


def freshness_problem(kit, today):
    """回傳 (問題或空字串, 查證日期, 天數)。"""
    m = re.search(r'查證日期：(\d{4})-(\d{2})-(\d{2})', kit)
    if not m:
        return '「跨工具與跨平台」那節找不到「查證日期：YYYY-MM-DD」——這一項是靠它判斷的', None, None
    checked = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    age = (today - checked).days
    if age > FRESHNESS_DAYS:
        return ('查證日期 %s 已經 %d 天（上限 %d）。先真的重讀這幾頁再改日期：%s。'
                '只是要跑別的驗證就 BOOTSTRAP_FRESHNESS=off'
                % (checked, age, FRESHNESS_DAYS, '、'.join(FRESHNESS_PAGES))), checked, age
    return '', checked, age


# 只守已知回歸，不把所有「未解」「沒觸發」都擋掉，也不掃表頭的歷史變更記錄。
# 若未來有新證據改變結論，應連同本表一起更新；不是用保鮮期代替實際查證。
STALE_TOOL_PROSE = (
    ('2.0 仍列未測', r'2\.0\s*(?:未測|尚未測)'),
    ('CLI／2.0 仍列未測', r'(?:還沒|尚未)在\s*2\.0\s*與\s*CLI\s*上測過'),
    ('Antigravity 仍列未附接線', r'Antigravity\s*骨架(?:還沒|尚未)附接線'),
    ('skill 仍被稱作唯一入口', r'那是這個工具上唯一的入口'),
    ('IDE 追查又列下一步', r'要查就在\s*IDE\s*上重跑'),
)


def stale_tool_prose_problems(text):
    # 表頭的 dated changelog 保留事故史；第一個二級標題之後才是現行說明與範本。
    body = re.search(r'^## ', text, re.M)
    current = text[body.start():] if body else text
    current = re.sub(r'\s+', ' ', current.replace('`', '').replace('**', ''))
    return [label for label, pattern in STALE_TOOL_PROSE if re.search(pattern, current)]


def step_tool_prose(dest):
    documents = (
        ('部署包正文', kit_text()),
        ('本 repo ARCHITECTURE', (ROOT / 'ARCHITECTURE.md').read_text(encoding='utf-8')),
        ('重生 ARCHITECTURE', (dest / 'ARCHITECTURE.md').read_text(encoding='utf-8')),
        ('重生 handoff skill', skill_text(dest)),
    )
    problems = [f'{name}：{problem}' for name, text in documents
                for problem in stale_tool_prose_problems(text)]
    regressions = (
        'IDE `1.107.0` 沒觸發、2.0 未測。',
        '而那正是還沒在 2.0 與 CLI 上測過的事。',
        'Antigravity 骨架還沒附接線。',
        '**那是這個工具上唯一的入口**。',
        '要查就在 IDE 上重跑這份接線。',
    )
    for name, text in documents:
        for old in regressions:
            if not stale_tool_prose_problems(text + '\n' + old):
                problems.append(f'負向測試未擋住（{name}）：{old}')
    control = ('> 2026-10-30 當時寫的是：2.0 未測、Antigravity 骨架還沒附接線。\n'
               '\n## 現況\nCLI／2.0 已實測；IDE 沒觸發，原因未解、不再追查。\n')
    if stale_tool_prose_problems(control):
        problems.append('範圍測試誤擋歷史紀錄或 IDE 未解事實')
    if problems:
        record('FAIL', '跨工具過期敘述', '；'.join(problems))
        return False
    record('OK', '跨工具過期敘述',
           '正文與重生範本無已知舊斷言；%d 個回歸負向測試通過，歷史紀錄與 IDE 未解事實保留'
           % (len(documents) * len(regressions)))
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


# ── 已修正的主張不得在別處復活（F15）──────────────────────────────────────
# 這裡刻意**不是**一張「禁句表」：查核報告 F15 的改善建議明寫「不要只增加特定舊句的禁止
# regex，因為新的措辭會再次繞過」。所以每一項都綁在一個**結構**上——部署包給該工具的 skill 入口、
# skill 的字母對應、同一條規則的單一定義——句子怎麼改寫都還是得跟那個結構對得起來。
# 2026-12-07 專用規則 5：標記一律等於 VERSION。日期加序號的兩種算法與「跟版本行不保證同號」都退役了。
CLAIM_MARKER = '標記一律等於 `VERSION`'
RETIRED_MARKER_CLAIMS = ('不保證同號', '當天第幾個帶 `source:` 標記的改動', '部署包當天的第幾次修改')
# 否認句要**跟工具名相鄰**才算在講那個工具：`AGENTS.md` 有一行同時提到 Codex 與「沒有全域
# 副本、或工具不會自動載入 skill」，那是在講這個 repo 少一個檔，不是在講 Codex 少一層機制。
# 兩件事同形，只靠「同一行」分不開（加這一項的當下就誤判到）。
CLAIM_DENY = r'%s[^。\n]{0,20}(?:沒有|不支援)[^。\n]{0,16}skill'
CLAIM_QUOTE = re.compile(r'「[^」]*」')
# 各工具的 skill 載入器讀的入口（3.8、3.16）。部署包有這個檔，散文就不得說那個工具沒有 skill。
# 2026-12-08 以前綁在能力表「自動載入程序檔」那一格；能力表改成兩欄後沒有這一列，改綁部署的檔。
SKILL_ENTRIES = {'Claude Code': '.claude/skills/handoff/SKILL.md', 'Codex': '.agents/skills/handoff/SKILL.md'}


def claim_text(line):
    """把「」裡的內容拿掉之後的那一行：引用不算主張。

    保留理由時常要引用被改掉的舊說法；不區分引用與主張，守門人會逼下一棒把理由刪掉。
    """
    return CLAIM_QUOTE.sub('', line)


def claim_problems(docs, skill_tools):
    """docs：{'kit', 'readme', 'dep_readme', 'dep_skill', 'agents'} → 問題清單。

    skill_tools：部署包有 skill 入口的工具名（見 SKILL_ENTRIES）。
    """
    problems = []

    # ① 散文不得否認部署包給了 skill 入口的工具有 skill。
    yes = set(skill_tools)
    if not yes:
        problems.append('部署包沒有任何工具的 skill 入口，這一項無從判斷')
    else:
        for name in sorted(docs):
            for line in docs[name].split('\n'):
                bare = claim_text(line)
                for tool in sorted(yes):
                    for hit in re.finditer(CLAIM_DENY % re.escape(tool), bare):
                        # 「…沒有 handoff skill」講的是少一個檔，不是少一層機制。例外只能看
                        # 命中的那一段，不能整行放行：要擋的句子跟「handoff skill」常在同一行。
                        if 'handoff skill' in hit.group(0):
                            continue
                        problems.append('%s 有一句說「%s 沒有 skill」，但部署包有它的 skill 入口：%s'
                                        % (name, tool, hit.group(0)[:40]))

    # ② 交接 prompt 不得有自己的字母編號（曾經跟 skill 正好相反）。README 範本不放交接 prompt
    #    （v3 Q40）：README 部署後不更新，放在那裡的程序一定會過期。
    if '**A 接棒**' not in docs['kit'] or '**B 交棒**' not in docs['kit']:
        problems.append('部署包的 skill 模式表沒有「**A 接棒**／**B 交棒**」，字母對應無從比對')
    sec = docs['dep_readme']
    if '## 換一個 AI 接手工作' in sec or re.search(r'^#+ .*(?:收工時|開工時)', sec, re.M):
        problems.append('README 範本又放了交接 prompt——程序的家是 AGENTS 共用制度與 handoff skill')
    if re.search(r'^#+ *[AB] *[.．、]', sec, re.M):
        problems.append('README 範本又長出自己的 A／B 編號——字母只留 skill 那一套')
    i = sec.find('## 協作方式')
    collab = sec[i:sec.find('\n## ', i + 3)] if i >= 0 else ''
    if '「接棒」' not in collab or '「交棒」' not in collab:
        problems.append('README 範本的「## 協作方式」沒寫出跟 AI 說「接棒」「交棒」')

    # ③ verify_state 不得被「有憑證」這個不相干的前提擋掉。
    for name in sorted(docs):
        for line in docs[name].split('\n'):
            if 'verify_state' in line and re.search(r'有憑證(?:才|就)', claim_text(line)):
                problems.append('%s 把 verify_state 寫成有憑證才跑：%s'
                                % (name, line.strip()[:50]))
    # 交接協定已移出部署包（v3 Q41），「一律跑」由 skill 的 A4 帶著。
    if '**一律跑**' not in docs['dep_skill']:
        problems.append('handoff skill 的一鍵驗證沒有寫「一律跑」')

    # ④ 版本標記只有一種定義：一律等於 VERSION（2026-12-07 專用規則 5）。範本說明與 AGENTS 要寫出來；
    #    退役的日期序號算法與「不保證同號」只能出現在引用裡。標記本身是否一致由「共用檔版本標記」查。
    for name in ('kit', 'agents'):
        if CLAIM_MARKER not in docs[name]:
            problems.append('%s 沒有寫「%s」' % (name, CLAIM_MARKER))
    for name in sorted(docs):
        for line in docs[name].split('\n'):
            for claim in RETIRED_MARKER_CLAIMS:
                if claim in claim_text(line):
                    problems.append('%s 還在用退役的標記規則「%s」：%s' % (name, claim, line.strip()[:50]))

    # ⑤ 可攜層不得被寫成「到哪都成立」——載入、遵循、執行是三種不同的證據。
    if '載入、遵循、執行是三種不同的證據' not in docs['kit']:
        problems.append('部署包沒有把「載入／遵循／執行是三種證據」寫出來')
    for name in sorted(docs):
        for line in docs[name].split('\n'):
            if '到哪都成立' in claim_text(line):
                problems.append('%s 還在寫「可攜層到哪都成立」：%s' % (name, line.strip()[:50]))
    if '層自動發生' in docs['readme']:
        problems.append('README 還在寫「層自動發生」——那幾層壓低漏做的機會，不保證發生')
    return problems


def step_claims(dest):
    """已修正的主張不得在範本、操作卡與入口文件裡復活（查核報告 F15）。

    每一項都綁在一個結構上（部署的 skill 入口、skill 的字母對應、同一條規則的單一定義），
    不是禁句表，因為新的措辭會繞過禁句。只守可機械判定的那一面；「舊版 …」的引用刻意放行，
    保留理由時常要引用舊說法。
    """
    docs = {
        'kit': kit_text(),
        'readme': read_lf(ROOT / 'README.md'),
        'agents': read_lf(ROOT / 'AGENTS.md'),
        'maintenance': '\n'.join(read_lf(p) for p in recipe_files()),
        'dep_readme': read_lf(dest / 'README.md'),
        'dep_skill': skill_text(dest),
    }
    skill_tools = sorted(tool for tool, rel in SKILL_ENTRIES.items() if (dest / rel).is_file())
    problems = claim_problems(docs, skill_tools)
    if problems:
        record('FAIL', '已修正的主張沒復活', '；'.join(problems[:6]))
        return False

    # 負向測試：五項各自要擋得住一次真的退化。
    cases = (
        ('有 skill 入口卻說沒有 skill', 'dep_readme',
         lambda t: t.replace('## 協作方式', '## 協作方式\n\nCodex 沒有 skill 機制。')),
        ('README 又長出 A／B 編號', 'dep_readme',
         lambda t: t.replace('## 協作方式', '### A. 交棒\n\n## 協作方式')),
        ('README 又放回交接 prompt', 'dep_readme',
         lambda t: t.replace('## 協作方式', '## 換一個 AI 接手工作\n\n## 協作方式')),
        ('README 不講接棒交棒', 'dep_readme',
         lambda t: t.replace('「接棒」', '「開工」')),
        ('verify_state 又變成有憑證才跑', 'dep_skill',
         lambda t: t.replace('**一律跑**，不是「有憑證才跑」', '`verify_state` 有憑證才跑')),
        ('skill 不寫一律跑', 'dep_skill', lambda t: t.replace('**一律跑**', '跑')),
        ('標記規則退回日期序號', 'maintenance',
         lambda t: t + '\n- 標記寫改動當天的日期，序號算當天第幾個帶 `source:` 標記的改動。\n'),
        ('不再寫標記等於 VERSION', 'agents', lambda t: t.replace(CLAIM_MARKER, '標記照改動日期寫')),
        ('可攜層又寫成到哪都成立', 'kit',
         lambda t: t.replace('- **可攜層——不需要任何設定就讀得到**',
                             '- **可攜層——到哪都成立**')),
        # 標題的層數會變，所以錨點只取不含層數的那半句。
        ('README 又寫層自動發生', 'readme',
         lambda t: t.replace('把漏做的機會壓低', '自動發生')),
    )
    missed = []
    for name, key, mutate in cases:
        bad = dict(docs)
        bad[key] = mutate(docs[key])
        if bad[key] == docs[key]:
            missed.append('%s（改寫沒命中，測試本身壞了）' % name)
        elif not claim_problems(bad, skill_tools):
            missed.append(name)
    if missed:
        record('FAIL', '已修正的主張沒復活', '負向測試沒排到：%s' % '、'.join(missed))
        return False

    record('OK', '已修正的主張沒復活',
           '散文不否認有 skill 入口的工具、字母只剩 skill 那一套、verify_state 不以憑證為前提、'
           '版本標記單一定義（等於 VERSION）、可攜層不過度保證；%d 個負向測試通過' % len(cases))
    return True


# ── verify_state 的失敗訊號（F04）────────────────────────────────────────
# 驅動程式：把 CHECKS 從外面灌進去，不碰範本的「專案設定」區塊。用 import 而不是
# 文字替換，是因為要驗的是 main() 的**行為**（狀態分類與結束碼），不是它長什麼樣。
STATE_DRIVER = """import json
import sys
sys.path.insert(0, '.')
import verify_state as vs
cfg = json.loads(sys.argv[1])
vs.BASE = cfg.get('base', '')
vs.SECRET_FILE = cfg.get('secret_file', '.env')
vs.HTTP_CHECKS = [tuple(x) for x in cfg.get('http', [])]
vs.CMD_CHECKS = [tuple(x) for x in cfg.get('cmd', [])]
sys.exit(vs.main(cfg.get('argv', [])))
"""


class _StateHandler(http.server.BaseHTTPRequestHandler):
    """/good → 200 ＋ JSON；其餘 → 500。只聽 127.0.0.1，不碰網路。"""

    def do_GET(self):
        body = b'{"status": "ok"}' if self.path == '/good' else b'boom'
        self.send_response(200 if self.path == '/good' else 500)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def step_state_exit(dest):
    """verify_state 不得把失敗吞成 exit 0（查核報告 F04）。

    它的結束碼會被當成「服務驗過」的結論，照三種判定：0 通過、1 未驗證、2 未達成。
    情境全部實跑：rc7、HTTP 500、連不上、200 但內容不對、全綠、缺憑證、未填 CHECKS、
    失敗與未驗證並存、祕密遮罩。缺憑證、連不上、未填都是未驗證（1），不能被改回 0。
    """
    work = pathlib.Path(tempfile.mkdtemp(prefix='state-exit-'))
    shutil.copyfile(dest / 'tools' / 'verify_state.py', work / 'verify_state.py')
    write_lf(work / 'driver.py', STATE_DRIVER)
    write_lf(work / 'empty.env', 'OTHER=1\n')
    write_lf(work / 'real.env', 'API_KEY=supersecretvalue\n')

    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _StateHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % srv.server_address[1]
    leak = [sys.executable, '-c', 'print("leak " + "supersecretvalue")']
    cases = (
        ('命令非零退出', {'cmd': [['boom', [sys.executable, '-c', 'import sys; sys.exit(7)']]]},
         2, 'FAIL', None),
        ('HTTP 500', {'base': base, 'http': [['bad', '/bad', False]]}, 2, 'FAIL', None),
        ('連不上', {'http': [['down', 'http://127.0.0.1:1/', False]]}, 1, '判定：未驗證', None),
        ('200 但內容不對', {'base': base, 'http': [['good', '/good', False, 'absent']]},
         2, 'FAIL', None),
        ('全綠', {'base': base, 'http': [['good', '/good', False, 'ok']],
                  'cmd': [['fine', [sys.executable, '-c', 'pass']]]}, 0, '判定：通過', None),
        ('缺憑證', {'base': base, 'secret_file': 'empty.env',
                    'http': [['needs', '/good', True]]}, 1, '判定：未驗證', None),
        ('未填 CHECKS', {}, 1, 'NOT_CONFIGURED', None),
        ('失敗與未驗證並存', {'base': base, 'secret_file': 'empty.env',
                              'http': [['needs', '/good', True], ['bad', '/bad', False]]},
         2, '另有 1 項未驗證', None),
        ('祕密遮罩', {'secret_file': 'real.env', 'cmd': [['leak', leak]]},
         0, '***', 'supersecretvalue'),
    )
    # R04：跨 stdout 300／stderr 200 摘要邊界，以及換行先於遮罩的組合。
    for stream, size in (('stdout', 290), ('stderr', 190)):
        argv = [sys.executable, '-c', 'import sys; sys.%s.write("x"*%d+"supersecretvalue")' % (stream, size)]
        cases += ((stream + ' 邊界遮罩', {'secret_file': 'real.env', 'cmd': [['boundary', argv]]},
                   0, '***', 'supersecr'),)
    bad = []
    try:
        for name, cfg, want_rc, want_in, forbid in cases:
            r = run([sys.executable, '-X', 'utf8', 'driver.py', json.dumps(cfg)], cwd=work)
            if r.returncode != want_rc:
                bad.append('%s：期望 exit %d，實得 %d（%s）'
                           % (name, want_rc, r.returncode,
                              r.stdout.strip().replace('\n', ' / ')[:70] or r.stderr[:70]))
            elif want_in not in r.stdout:
                bad.append('%s：輸出裡沒有「%s」（%s）'
                           % (name, want_in, r.stdout.strip()[:70]))
            elif forbid and forbid in r.stdout:
                bad.append('%s：祕密原文出現在輸出裡' % name)
        original_script = read_lf(work / 'verify_state.py')
        old_script = original_script.replace('mask(p.stdout)', 'p.stdout').replace('mask(p.stderr)', 'p.stderr')
        write_lf(work / 'verify_state.py', old_script)
        cfg = cases[-2][1]
        r = run([sys.executable, '-X', 'utf8', 'driver.py', json.dumps(cfg)], cwd=work)
        if 'supersecr' not in r.stdout:
            bad.append('R04 負向測試沒有重現摘要邊界洩出前綴')
    finally:
        srv.shutdown()
        srv.server_close()
        shutil.rmtree(work, ignore_errors=True)
    if bad:
        record('FAIL', 'verify_state 失敗訊號', '；'.join(bad[:4]))
        return False
    record('OK', 'verify_state 失敗訊號',
           '%d 個情境實跑：非零退出、HTTP 失敗與 200 但內容不對是未達成（exit 2）；'
           '連不上、缺憑證、未填檢查項是未驗證（exit 1）；兩者並存回 2 並列出未驗證；'
           '祕密有遮罩' % len(cases))
    return True


# ── 交接快照檢查（F08）──────────────────────────────────────────────────
# 連結誤報的 fixture：三種「看起來像連結但不是」的寫法都不該被報成死連結。
LINK_FIXTURE = """\
# 連結誤報測試

> 最後更新：2026-11-02

圍欄裡的程式碼範例不是連結：

```python
print('[x](does-not-exist.md)')
```

行內的 `[y](also-missing.md)` 也不是。

真的連結要解析得對：[說明](README.md)、[帶 title](README.md "說明")、
[角括號](<README.md>)。
"""


def step_handoff_refresh(dest, tmp):
    """共用規則 13 改成逐欄核對後（2026-12-10 Q74 B1），交棒提交的交接時間要跟著改。

    在骨架副本建 repo：上一版工作中是某個 session，staged 這版改回已交棒。交接時間沒改要被
    `check_system.py --staged` 擋下；有改、或不是交棒提交，都不能誤擋。停用比對後同一個反例不再被抓到（F29）。
    """
    title = '交棒時交接時間更新'
    if not FULL:
        # 情境與停用證明在完整驗證；快速驗證只在 --staged 時查本 repo 這次要提交的 HANDOFF。
        if not STAGED:
            return None
        spec = importlib.util.spec_from_file_location('check_system_refresh', dest / 'tools/check_system.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        def show_quick(spec_name):
            r = git(['show', spec_name], ROOT)
            return r.stdout if r.returncode == 0 else None
        found = module.handoff_refresh_problems(show_quick('HEAD:HANDOFF.md'), show_quick(':HANDOFF.md'))
        if found:
            record('FAIL', title, '；'.join('本 repo：' + f for f in found))
            return False
        record('OK', title, '本 repo 的 staged HANDOFF 查過（交棒沒改交接時間會擋）；情境與停用證明在完整驗證')
        return True
    work = tmp / 'handoff-refresh'
    shutil.copytree(dest, work, ignore=shutil.ignore_patterns('.git'))
    handoff = work / 'HANDOFF.md'
    original = read_lf(handoff)
    busy = original.replace('無（已交棒）', '`desk` ／ `Codex CLI` ／ `s`', 1)
    stamp = re.search(r'^- \*\*交接時間\*\*：(.+)$', original, re.M)
    bad = []
    if busy == original or not stamp:
        record('FAIL', title, '骨架的 HANDOFF.md 讀不到工作中或交接時間欄位')
        return
    git(['init', '-q', '-b', 'main'], work)
    write_lf(handoff, busy)
    git(['add', '-A'], work)
    git(['commit', '-qm', 'claim'], work)

    def staged(text, script='tools/check_system.py'):
        write_lf(handoff, text)
        git(['add', '--', 'HANDOFF.md'], work)
        return run([sys.executable, '-X', 'utf8', script, '--staged'], cwd=work)

    renewed = original.replace(stamp.group(0), '- **交接時間**：2099-01-01 00:00（+08）', 1)
    stale = staged(original)
    if stale.returncode != 2 or '[refresh]' not in stale.stdout:
        bad.append('交棒卻沒改交接時間，沒被擋下')
    if '[refresh] 🔴' in staged(renewed).stdout:
        bad.append('交接時間有改仍被誤擋')
    if '[refresh] 🔴' in staged(busy.replace('`s`', '`t`')).stdout:
        bad.append('不是交棒的提交被誤擋')
    # 停用：拿掉比對後，同一個反例不再被抓到。
    source = read_lf(work / 'tools/check_system.py')
    mutated = source.replace("if handoff_field(after, '交接時間') == handoff_field(before, '交接時間'):",
                             'if False:', 1)
    if mutated == source:
        bad.append('停用證明找不到要停用的比對')
    else:
        write_lf(work / 'disabled_check.py', mutated)
        if '[refresh] 🔴' in staged(original, 'disabled_check.py').stdout:
            bad.append('停用比對後反例仍被抓到，報告不是來自這項檢查')
    repo = ''
    if STAGED:
        # 本 repo 沒有部署後的 check_system.py：拿骨架那份的同一個函式比本 repo 的 HEAD 與 staged 版。
        spec = importlib.util.spec_from_file_location('check_system_refresh', work / 'tools/check_system.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        def show(spec_name):
            r = git(['show', spec_name], ROOT)
            return r.stdout if r.returncode == 0 else None
        found = module.handoff_refresh_problems(show('HEAD:HANDOFF.md'), show(':HANDOFF.md'))
        bad.extend('本 repo：' + f for f in found)
        repo = '；本 repo 的 staged HANDOFF 也查過'
    if bad:
        record('FAIL', title, '；'.join(bad))
        return
    record('OK', title, '交棒沒改交接時間被 check_system --staged 擋下；改了或不是交棒不誤擋；停用比對後反例不再被抓到' + repo)


def step_snapshot_guard(dest):
    """check_system 交接快照與連結檢查裡「同組情境」沒涵蓋的部分（查核報告 F08）。

    刪檔、缺章節與工作中欄位的正反例在「來源／產物交接快照同組情境」。這裡守：
    超行與 `--docs-only` 開關、章節重複與欄位重複的訊息、R07 stage 集合、R08／R09 與
    把守門拿掉的負向變異，以及連結不誤報、真的死連結仍要抓到。
    """
    handoff = dest / 'HANDOFF.md'
    original = handoff.read_text(encoding='utf-8')
    # 放在根目錄：fixture 裡那三個「真的連結」指向 README.md，放到 docs/ai-notes/
    # 底下會解析不到，那會變成 fixture 自己製造的死連結（第一版就是這樣誤判）。
    probe = dest / 'link-probe.md'
    # 探針文件要列進 ARCHITECTURE.md，否則第 11 項把它們報成孤兒文件，蓋掉這裡要看的訊號。
    arch = dest / 'ARCHITECTURE.md'
    arch_original = read_lf(arch)
    write_lf(arch, arch_original + '\n| 探針 | `link-probe.md`、`existing file.md` |\n')
    git(['add', '--', 'ARCHITECTURE.md'], dest)

    def check(args=()):
        git(['add', '-A'], dest)
        return run([sys.executable, '-X', 'utf8', 'tools/check_system.py', *args], cwd=dest)

    bad = []
    try:
        # R07：未追蹤新文件先 stage 後才能進提交驗證集合。
        write_lf(probe, '[dead](missing-r07.md)\n')
        git(['add', '--', probe.name], dest)
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py', '--staged'], cwd=dest)
        if r.returncode != 2 or 'missing-r07.md' not in r.stdout:
            bad.append('R07 新增文件 stage 後沒抓到死連結')
        write_lf(probe, '[good](README.md)\n')
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py', '--staged'], cwd=dest)
        if r.returncode != 2 or '[index]' not in r.stdout:
            bad.append('R07 工作樹好內容遮住 index 壞內容')
        # 移除 index 門檻會錯誤通過；驗證新守門確實改變行為。
        checker = dest / 'tools/check_system.py'
        checker_original = read_lf(checker)
        write_lf(checker, checker_original.replace('if args.staged:', 'if False:'))
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py', '--staged'], cwd=dest)
        if r.returncode != 0:
            bad.append('R07 負向測試沒重現部分 stage 被錯放')
        write_lf(checker, checker_original)
        probe.unlink()
        git(['add', '-A'], dest)

        for value in ('`machine` ／ ``', '`machine` ／ `   `', '`` ／ `Codex CLI`'):
            write_lf(handoff, original.replace('無（已交棒）', value))
            r = check()
            if r.returncode != 2:
                bad.append('R08 空機器／工具欄沒擋下：' + value)
        write_lf(handoff, original.replace('無（已交棒）', '`machine` ／ ``'))
        write_lf(checker, checker_original.replace('or not fields[1] ', ''))
        if check().returncode != 0:
            bad.append('R08 負向測試沒重現空工具欄被放行')
        write_lf(checker, checker_original)
        write_lf(handoff, original)

        # 兩列「工作中」：hook 只讀第一列，其餘靜默失效，要擋下並報出是哪幾列。
        busy_line = next(l for l in original.split('\n') if '**工作中**' in l)
        write_lf(handoff, original.replace(busy_line, busy_line + '\n' + busy_line, 1))
        r = check()
        if r.returncode != 2 or '有 2 列「工作中」' not in r.stdout:
            bad.append('兩列「工作中」沒被擋下（exit %d）' % r.returncode)
        write_lf(handoff, original)

        spaced = dest / 'existing file.md'
        write_lf(spaced, '# Existing\n')
        write_lf(probe, '[valid](<existing file.md> "title")\n')
        r = check()
        if r.returncode:
            bad.append('R09 角括號／空白／title 合用誤報')
        old_order = checker_original.replace(
            "    link = TITLE_RE.sub('', link).strip()\n    if link.startswith('<') and link.endswith('>'):\n        link = link[1:-1].strip()",
            "    if link.startswith('<') and link.endswith('>'):\n        link = link[1:-1].strip()\n    else:\n        link = TITLE_RE.sub('', link).strip()")
        write_lf(checker, old_order)
        if check().returncode != 2:
            bad.append('R09 負向測試沒重現角括號 title 誤報')
        write_lf(checker, checker_original)
        spaced.unlink()
        probe.unlink()

        # --docs-only 用「超行」驗，不用「刪檔」：刪掉 HANDOFF.md 會讓 README／AGENTS
        # 指向它的連結變成**真的**死連結，於是 --docs-only 照樣 exit 2——那不是開關沒用。
        write_lf(handoff, original.rstrip('\n') + '\n' + '- 填行\n' * 90)
        r = check()
        if r.returncode != 2 or '80 行' not in r.stdout:
            bad.append('超過 80 行沒被擋下（exit %d）' % r.returncode)
        r = check(['--docs-only'])
        if r.returncode != 1 or '判定：未驗證' not in r.stdout:
            bad.append('--docs-only 下 exit %d（這個開關要真的關掉第 7 項，且跳過的項目算未驗證、回 1）'
                       % r.returncode)

        # 章節重複＝往下疊成日誌（B6 禁止）。2026-11-02 在真專案上量到一份有兩個
        # 同名章節（標題後面加日期）——所以比對開頭、罰重複，而不是罰標題的措辭。
        write_lf(handoff, original + '\n## 目前進度（更早）\n\n- 舊的\n')
        r = check()
        if r.returncode != 2 or '不要往下疊' not in r.stdout:
            bad.append('章節重複沒被擋下（exit %d）' % r.returncode)

        write_lf(handoff, original.replace('- **交棒者**', '- **交接時間**', 1))
        r = check()
        if r.returncode != 2 or '交棒者' not in r.stdout:
            bad.append('欄位重複／缺漏沒被擋下（exit %d）' % r.returncode)
        write_lf(handoff, original)

        write_lf(probe, LINK_FIXTURE)
        r = check()
        if r.returncode != 0:
            bad.append('連結誤報：程式碼範例／帶 title／角括號被當成死連結（exit %d：%s）'
                       % (r.returncode, r.stdout.strip()[:90]))
        write_lf(probe, LINK_FIXTURE + '\n[真的死連結](no-such-file.md)\n')
        r = check()
        if r.returncode != 2 or 'no-such-file.md' not in r.stdout:
            bad.append('真的死連結沒被抓到（exit %d）——不誤報不能靠什麼都不報換'
                       % r.returncode)
    finally:
        write_lf(handoff, original)
        write_lf(arch, arch_original)
        probe.unlink(missing_ok=True)
        git(['add', '-A'], dest)

    if bad:
        record('FAIL', '交接快照檢查', '；'.join(bad[:4]))
        return False
    record('OK', '交接快照檢查',
           '超 80 行／章節重複／欄位重複都 exit 2，--docs-only 真的關得掉'
           '（用超行情境驗，刪檔會連帶產生真的死連結）；'
           '程式碼範例、帶 title 與角括號連結不誤報，真的死連結仍 exit 2；R07 stage 集合／部分 stage、R08 空欄、R09 空白角括號 title 組合與負向變異')
    return True


def step_deployed_reason_links(dest):
    """F6：部署的 check_system 第 9 項，每條專用規則都要連到理由檔裡找得到的錨點。

    正例：範本原樣、改連標題錨點、續行裡的連結都放行。反例：拿掉連結、錨點打錯、理由檔
    拿掉錨點、新增一條沒連結、連結寫在行內 code 裡、「### 專用規則」標題改名，都要 exit 2。
    最後停用這項檢查重跑同一個反例，報告要隨之消失（F29）。
    """
    agents_path, reasons_path = dest / 'AGENTS.md', dest / 'docs/rationale.md'
    checker = dest / 'tools/check_system.py'
    agents, reasons, checker_original = (read_lf(agents_path), read_lf(reasons_path),
                                         read_lf(checker))
    link1 = '[為什麼](docs/rationale.md#rule-1)'
    rule2 = '[為什麼](docs/rationale.md#rule-2)'
    end = '<!-- 專案自己的規則從 3'

    def check(a=agents, r=reasons):
        write_lf(agents_path, a)
        write_lf(reasons_path, r)
        git(['add', '-A'], dest)
        return run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)

    bad = []
    if agents.count(link1) != 1 or agents.count(rule2) != 1 or agents.count(end) != 1:
        record('FAIL', '專用規則理由連結', '範本 AGENTS.md 的專用規則 1、2 沒有剛好一個理由連結，情境無從建立')
        return False
    cases = (
        ('範本原樣', agents, reasons, 0, '[reasons] 每條專用規則'),
        ('改連標題錨點', agents.replace('#rule-1)', '#專用規則-1祕密不進-git)'), reasons, 0, None),
        ('連結寫在續行', agents.replace(end, '3. 新規則。\n   續行。' + link1 + '\n' + end), reasons, 0, None),
        ('拿掉連結', agents.replace(link1, ''), reasons, 2, '專用規則 1 沒有連到'),
        ('錨點打錯', agents.replace('#rule-1)', '#rule-9)'), reasons, 2, '指不到'),
        ('理由檔拿掉錨點', agents, reasons.replace('<a id="rule-2"></a>\n', ''), 2, '#rule-2'),
        ('新增一條沒連結', agents.replace(end, '3. 新規則沒有理由。\n' + end), reasons, 2, '專用規則 3 沒有連到'),
        ('連結在行內 code 裡', agents.replace(link1, '`' + link1 + '`'), reasons, 2, '專用規則 1 沒有連到'),
        ('標題改名', agents.replace('### 專用規則\n', '### 專案規則\n'), reasons, 2, '找不到「專用規則」'),
    )
    try:
        for name, a, r, want_rc, want_in in cases:
            res = check(a, r)
            if res.returncode != want_rc or (want_in and want_in not in res.stdout):
                bad.append('%s：期望 exit %d%s，實得 %d（%s）'
                           % (name, want_rc, '、含「%s」' % want_in if want_in else '',
                              res.returncode, res.stdout.strip().replace('\n', ' / ')[-120:]))
        # F29：停用這項檢查，同一個反例的報告要消失。
        # 反例用「新增一條沒連結」：拿掉既有連結會讓理由檔那段沒人連，第 13 項也會報，分不出是誰報的。
        write_lf(checker, checker_original.replace('reasons = check_reasons()', 'reasons = []'))
        res = check(agents.replace(end, '3. 新規則沒有理由。\n' + end), reasons)
        if res.returncode != 0 or '沒有連到' in res.stdout:
            bad.append('停用第 9 項後反例仍被報出（exit %d）——報告不是來自這項檢查' % res.returncode)
    finally:
        write_lf(checker, checker_original)
        write_lf(agents_path, agents)
        write_lf(reasons_path, reasons)
        git(['add', '-A'], dest)
    if bad:
        record('FAIL', '專用規則理由連結', '；'.join(bad[:4]))
        return False
    record('OK', '專用規則理由連結',
           '部署的 check_system 第 9 項：%d 個情境（範本原樣、標題錨點、續行放行；拿掉連結、錨點打錯、'
           '理由檔缺錨點、新規則沒連結、連結在 code 裡、標題改名都 exit 2），停用後同一反例不再報出'
           '（只查連結與錨點在不在，不判斷理由寫得對不對）' % len(cases))
    return True


def step_deployed_history_pairs(dest):
    """F51／F53：部署的 check_system 第 10 項，改了專用規則或例外的 commit 要同時改 docs/history.md。

    每個情境在自己的暫存 repo 裡實際 commit：同一個 commit 改了歷史放行、只改規則擋下、
    訊息寫「純文字校正」只列提醒、只改按需讀取不算、只改例外也擋、歷史紀錄出現前的 commit
    不算、淺層 clone 算未驗證；最後停用這項，同一個反例的報告要消失（F29）。
    """
    rule2 = '先產出可還原的副本並說明放在哪。'
    agents_text = read_lf(dest / 'AGENTS.md')
    if agents_text.count(rule2) != 1 or agents_text.count('### 例外\n') != 1 or \
            agents_text.count('### 按需讀取\n') != 1:
        record('FAIL', '專用規則歷史配對', '範本 AGENTS.md 找不到專用規則 2、例外或按需讀取，情境無從建立')
        return False
    root = pathlib.Path(tempfile.mkdtemp(prefix='history-pairs-'))

    def repo(name, with_history=True):
        work = root / name
        shutil.copytree(dest, work, ignore=shutil.ignore_patterns('.git'))
        git(['init', '-q', '-b', 'main'], work)
        if not with_history:
            (work / 'docs/history.md').unlink()
        git(['add', '-A'], work)
        git(['commit', '-qm', 'baseline'], work)
        return work

    def commit(work, message, agents_old=None, agents_new=None, history=False):
        path = work / 'AGENTS.md'
        if agents_old is not None:
            write_lf(path, read_lf(path).replace(agents_old, agents_new, 1))
        if history:
            h = work / 'docs/history.md'
            write_lf(h, read_lf(h) + '\n- 2026-12-08 測試用的一筆決定。\n')
        git(['add', '-A'], work)
        git(['commit', '-qm', message], work)

    def check(work):
        return run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=work)

    bad = []
    changed = rule2.replace('。', '，放在專案外。')

    def expect(name, work, want_rc, want_in=None, forbid=None):
        r = check(work)
        if r.returncode != want_rc or (want_in and want_in not in r.stdout) or (forbid and forbid in r.stdout):
            bad.append('%s：期望 exit %d%s，實得 %d（%s）'
                       % (name, want_rc, '、含「%s」' % want_in if want_in else '', r.returncode,
                          r.stdout.strip().replace('\n', ' / ')[-140:]))

    try:
        w = repo('paired')
        commit(w, 'rule with history', rule2, changed, history=True)
        expect('同一個 commit 改了歷史', w, 0, '[history] 改了專用規則或例外的 commit 都同時改了')
        w = repo('unpaired')
        commit(w, 'rule without history', rule2, changed)
        expect('只改規則', w, 2, 'rule without history')
        w = repo('textfix')
        commit(w, 'docs: 純文字校正，改錯字', rule2, changed)
        expect('訊息寫純文字校正', w, 0, '自稱純文字校正')
        w = repo('index-only')
        commit(w, 'index row', '### 按需讀取\n', '### 按需讀取\n\n| 改部署 | README.md |\n')
        expect('只改按需讀取', w, 0, None, '🔴')
        w = repo('exception')
        commit(w, 'exception without history', '### 例外\n', '### 例外\n\n1. 新的例外。\n')
        expect('只改例外', w, 2, 'exception without history')
        w = repo('before-history', with_history=False)
        commit(w, 'rule before history existed', rule2, changed)
        shutil.copyfile(dest / 'docs/history.md', w / 'docs/history.md')
        commit(w, 'add history')
        expect('歷史紀錄出現前的 commit', w, 0, None, 'rule before history existed')
        src = repo('shallow-src')
        commit(src, 'second')
        shallow = root / 'shallow'
        run(['git', 'clone', '-q', '--depth', '1', src.resolve().as_uri(), str(shallow)])
        expect('淺層 clone', shallow, 1, '[history] 沒查')
        # F29：停用這項，同一個反例的報告要消失。
        w = repo('disabled')
        commit(w, 'rule without history', rule2, changed)
        checker = w / 'tools/check_system.py'
        original = read_lf(checker)
        mutated = original.replace('pairs, fixes, why = check_history_pairs()', 'pairs, fixes, why = [], [], None')
        if mutated == original:
            bad.append('停用第 10 項的替換點不見了')
        write_lf(checker, mutated)
        git(['commit', '-qam', '純文字校正：停用檢查（測試）'], w)
        expect('停用第 10 項後同一反例', w, 0, None, 'rule without history')
    finally:
        shutil.rmtree(root, ignore_errors=True)
    if bad:
        record('FAIL', '專用規則歷史配對', '；'.join(bad[:4]))
        return False
    record('OK', '專用規則歷史配對',
           '部署的 check_system 第 10 項：8 個情境實際 commit（改了歷史、只改按需讀取、歷史紀錄出現前放行；'
           '只改規則或例外 exit 2；訊息寫純文字校正列提醒；淺層 clone 未驗證 exit 1），停用後同一反例不再報出'
           '（只看同一個 commit 有沒有動歷史紀錄，不看那一筆寫得對不對）')
    return True


def load_check_constants(path):
    """從 check_system 範本讀第 11 項的兩份清單（不執行它）。"""
    import ast
    tree = ast.parse(read_lf(path))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in ('REQUIRED_PATHS', 'REQUIRED_HEADINGS'):
            found[node.targets[0].id] = ast.literal_eval(node.value)
    return found.get('REQUIRED_PATHS'), found.get('REQUIRED_HEADINGS')


def kit_required_paths(kit):
    """範本說明第 2 節「文件」「機制」兩張表裡標「必備」的路徑。"""
    section = re.search(r'(?ms)^## 2\. .*?(?=^## 3\. )', kit)
    paths = set()
    for line in (section.group(0) if section else '').split('\n'):
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 3 and cells[2].startswith('必備'):
            paths.update(re.findall(r'`([^`]+)`', cells[0]))
    return paths


def step_deployed_structure(dest):
    """F53：部署的 check_system 第 11 項（必備路徑、段落標題、孤兒文件、專案本體的路徑）。

    先核對兩份清單跟權威一致：必備路徑＝結構表標「必備」且範本真的會裝的檔（資料夾展開成
    owners.json 裡的檔）；段落標題都在對應的範本裡，範本的段落標題也都列在清單裡。再在部署的
    骨架上跑正反情境，最後停用這項，同一個反例的報告要消失（F29）。
    """
    title = '結構核對'
    problems = []
    required, headings = load_check_constants(ROOT / 'src/kit/files/tools/check_system.py.tmpl')
    owners = set(json.loads(read_lf(ROOT / 'src/kit/owners.json'))['files'])
    if required is None or headings is None:
        record('FAIL', title, 'check_system 範本找不到 REQUIRED_PATHS 或 REQUIRED_HEADINGS')
        return False
    table = kit_required_paths(kit_text())
    want = set()
    for path in table:
        if path.endswith('/'):
            want.update(o for o in owners if o.startswith(path))
        elif path in owners:
            want.add(path)
    not_installed = sorted(p for p in table if not p.endswith('/') and p not in owners)
    if set(required) != want:
        problems.append('REQUIRED_PATHS 跟結構表的必備（且範本會裝的）不同：多 %s、少 %s'
                        % (sorted(set(required) - want), sorted(want - set(required))))
    for rel, heads in headings.items():
        template = ROOT / 'src/kit/files' / (rel + '.tmpl')
        if not template.is_file():
            problems.append('REQUIRED_HEADINGS 的 %s 沒有範本' % rel)
            continue
        text = read_lf(template)
        lines = {l.rstrip() for l in text.split('\n')}
        for head in heads:
            if head.split('|')[0] not in lines:
                problems.append('%s 範本沒有段落標題「%s」' % (rel, head.split('|')[0]))
        listed = {h for head in heads for h in head.split('|')}
        level2 = {l.rstrip() for l in text.split('\n') if l.startswith('## ')}
        if rel == 'AGENTS.md':
            tail = text.split('## 專案專用', 1)[-1]
            level2 |= {l.rstrip() for l in tail.split('\n') if l.startswith('### ')}
        if level2 - listed:
            problems.append('%s 範本的段落標題沒列進 REQUIRED_HEADINGS：%s' % (rel, sorted(level2 - listed)))

    def check():
        git(['add', '-A'], dest)
        return run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
    arch, hist, readme = dest / 'ARCHITECTURE.md', dest / 'docs/history.md', dest / 'README.md'
    checker = dest / 'tools/check_system.py'
    saved = {f: read_lf(f) for f in (arch, hist, readme, checker)}
    glossary = dest / 'docs/glossary.md'
    glossary_text = read_lf(glossary)
    extra = [dest / 'docs/new.md', dest / 'docs/notes/a.md', dest / 'archive/old.md']
    cases = []

    def case(name, want_rc, want_in=None):
        r = check()
        ok = r.returncode == want_rc and (want_in is None or want_in in r.stdout)
        cases.append(name)
        if not ok:
            problems.append('%s：期望 exit %d%s，實得 %d（%s）'
                            % (name, want_rc, '、含「%s」' % want_in if want_in else '', r.returncode,
                               r.stdout.strip().replace('\n', ' / ')[-140:]))
    try:
        case('部署原樣', 0, '[struct]  必備路徑')
        glossary.unlink()
        case('缺必備檔', 2, '缺必備的 docs/glossary.md')
        write_lf(glossary, glossary_text)
        write_lf(hist, saved[hist].replace('## 前提變更', '## 其他', 1))
        case('缺段落標題', 2, '缺段落標題「## 前提變更」')
        write_lf(hist, saved[hist])
        write_lf(readme, saved[readme].replace('## 開發與驗證', '## 成果在哪、怎麼確認', 1))
        case('擇一的標題用另一種寫法', 0)
        write_lf(readme, saved[readme])
        write_lf(extra[0], '# 新文件\n\n> 最後更新：2026-12-08\n')
        case('沒列進索引的文件', 2, 'docs/new.md 沒出現在')
        write_lf(arch, saved[arch] + '\n| 新的事 | [docs/new.md](docs/new.md) |\n')
        case('列進索引後', 0)
        extra[1].parent.mkdir(parents=True, exist_ok=True)
        write_lf(extra[1], '# 筆記\n\n> 最後更新：2026-12-08\n')
        write_lf(arch, saved[arch] + '\n| 新的事 | [docs/new.md](docs/new.md) |\n| 筆記 | `docs/notes/` |\n')
        case('所在資料夾列進索引', 0)
        extra[2].parent.mkdir(parents=True, exist_ok=True)
        write_lf(extra[2], '# 舊\n')
        case('封存區的文件不算孤兒', 0)
        body = saved[arch].replace('## 資料流', '| `missing-dir/` | 不存在的 | x | x |\n\n## 資料流', 1)
        write_lf(arch, body + '\n| 新的事 | [docs/new.md](docs/new.md) |\n| 筆記 | `docs/notes/` |\n')
        case('專案本體列了不存在的路徑', 2, '專案本體」列了 missing-dir/')
        write_lf(arch, body.replace('`missing-dir/`', '`tools/`') + '\n| 新的事 | [docs/new.md](docs/new.md) |\n| 筆記 | `docs/notes/` |\n')
        case('專案本體列了存在的路徑', 0)
        # F29：停用這項，同一個孤兒文件的報告要消失。
        write_lf(arch, saved[arch])
        write_lf(checker, saved[checker].replace('structure = check_structure(files)', 'structure = []'))
        case('停用第 11 項後同一反例', 0)
    finally:
        for f, text in saved.items():
            write_lf(f, text)
        write_lf(glossary, glossary_text)
        for f in extra:
            f.unlink(missing_ok=True)
        for d in (dest / 'docs/notes', dest / 'archive'):
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        git(['add', '-A'], dest)
    if problems:
        record('FAIL', title, '；'.join(problems[:4]))
        return False
    gap = '；結構表標必備、範本還沒裝的：%s（不列進必備路徑，不然新裝的專案一跑就不過）' % '、'.join(not_installed) \
        if not_installed else ''
    record('OK', title, '部署的 check_system 第 11 項：必備路徑 %d 個等於結構表的必備（資料夾展開）、段落標題 %d 份與範本一致；'
           '%d 個情境（缺檔、缺標題、孤兒文件、專案本體不存在的路徑擋下；擇一標題、列進索引、資料夾列進索引、封存區、'
           '存在的路徑放行），停用後同一反例不再報出（只查在不在，不查內容）%s'
           % (len(required), len(headings), len(cases), gap))
    return True


def step_deployed_recipes(dest):
    """部署的 check_system 第 12 項（操作食譜與指標的格式），以及本 repo 自己的食譜。

    範本說明第 2 節「專案操作食譜」的機械檢查：frontmatter、name 等於目錄名、入口字元上限、
    四個段落（入口或子檔）、指標指向的權威版存在且 name／description 相同、指標不放段落。
    在部署的骨架上跑正反情境，最後停用這項，同一個反例的報告要消失（F29）。
    """
    title = '操作食譜格式'
    problems = []
    import ast
    consts = {}
    for node in ast.parse(read_lf(ROOT / 'src/kit/files/tools/check_system.py.tmpl')).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in ('RECIPE_HEADINGS', 'RECIPE_MAX_CHARS'):
            consts[node.targets[0].id] = ast.literal_eval(node.value)
    kit = kit_text()
    sample = re.search(r'(?ms)^### 3\.21 .*?^````markdown\n(.*?)^````', kit)
    want = [l for l in (sample.group(1) if sample else '').split('\n') if l.startswith('## ')]
    if list(consts.get('RECIPE_HEADINGS', ())) != want:
        problems.append('RECIPE_HEADINGS %s 跟範本說明 3.21 食譜範本的段落 %s 不同' % (consts.get('RECIPE_HEADINGS'), want))
    if '入口最多 %s 字元' % consts.get('RECIPE_MAX_CHARS') not in kit:
        problems.append('RECIPE_MAX_CHARS=%s 跟範本說明「專案操作食譜」寫的入口上限不同' % consts.get('RECIPE_MAX_CHARS'))
    checker = dest / 'tools/check_system.py'
    arch = dest / 'ARCHITECTURE.md'
    handoff_pointer = dest / '.agents/skills/handoff/SKILL.md'
    saved = {f: read_lf(f) for f in (checker, arch, handoff_pointer)}
    recipe = dest / '.claude/skills/deploy'
    pointer = dest / '.agents/skills/deploy'
    desc = 'description: 部署到正式機時讀。涵蓋 deploy.sh、回滾。'
    good = ('---\nname: deploy\n%s\n---\n\n# 部署\n\n## 什麼時候用\n\n部署時。\n\n## 步驟\n\n1. 跑 deploy.sh。\n\n'
            '## 坑\n\n- 無。\n\n## 做完怎麼確認\n\n看健康檢查。\n' % desc)
    point = ('---\nname: deploy\n%s\n---\n\n# 本檔只是指標，請讀權威版\n\n'
             '**權威版：[`.claude/skills/deploy/SKILL.md`](../../../.claude/skills/deploy/SKILL.md)**\n' % desc)
    cases = []

    def put(folder, name, text):
        folder.mkdir(parents=True, exist_ok=True)
        write_lf(folder / name, text)

    def case(name, want_rc, want_in=None):
        git(['add', '-A'], dest)
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
        cases.append(name)
        if r.returncode != want_rc or (want_in and want_in not in r.stdout):
            problems.append('%s：期望 exit %d%s，實得 %d（%s）'
                            % (name, want_rc, '、含「%s」' % want_in if want_in else '', r.returncode,
                               r.stdout.strip().replace('\n', ' / ')[-160:]))
    try:
        case('部署原樣（沒有食譜，handoff skill 不算食譜，它的指標合格）', 0, '[recipes] 操作食譜與指標的格式合格')
        write_lf(handoff_pointer, saved[handoff_pointer].replace('description: ', 'description: 舊的說明 ', 1))
        case('handoff 指標的 description 跟權威版不同', 2, '.agents/skills/handoff/SKILL.md 的 description 跟權威版')
        write_lf(handoff_pointer, saved[handoff_pointer])
        write_lf(arch, saved[arch] + '\n| 部署 | `.claude/skills/deploy/`、`.agents/skills/deploy/` |\n')
        put(recipe, 'SKILL.md', good)
        put(pointer, 'SKILL.md', point)
        case('合格的食譜與指標', 0)
        put(recipe, 'SKILL.md', good.replace('name: deploy', 'name: ship'))
        case('name 跟目錄名不同', 2, '跟目錄名 deploy 不同')
        put(recipe, 'SKILL.md', good.replace(desc + '\n', ''))
        case('缺 description', 2, '缺 description')
        put(recipe, 'SKILL.md', good.replace('## 坑\n\n- 無。\n\n', ''))
        case('缺段落', 2, '缺段落「## 坑」')
        put(recipe, 'more.md', '# 細節\n\n## 坑\n\n- 無。\n')
        case('段落寫在同目錄子檔', 0)
        (recipe / 'more.md').unlink()
        put(recipe, 'SKILL.md', good + '\n' + '步' * 6000 + '\n')
        case('入口超過字元上限', 2, '超過入口上限 6000')
        put(recipe, 'SKILL.md', good)
        put(pointer, 'SKILL.md', point.replace('回滾。', '回滾與重啟。'))
        case('指標的 description 跟權威版不同', 2, 'description 跟權威版')
        put(pointer, 'SKILL.md', point + '\n## 步驟\n\n1. 跑 deploy.sh。\n')
        case('指標複製了段落', 2, '是指標卻有段落標題')
        # 不用 Markdown 連結：權威版刪了，連結會讓第 1 項（死連結）也報，停用證明就分不出是誰報的。
        put(pointer, 'SKILL.md', point.replace('[`.claude/skills/deploy/SKILL.md`](../../../.claude/skills/deploy/SKILL.md)',
                                               '`.claude/skills/deploy/SKILL.md`'))
        (recipe / 'SKILL.md').unlink()
        recipe.rmdir()
        case('指標沒有權威版', 2, '權威版 .claude/skills/deploy/SKILL.md 不存在')
        # F29：停用這項，同一個反例的報告要消失。
        write_lf(checker, saved[checker].replace('recipes = check_recipes()', 'recipes = []'))
        case('停用第 12 項後同一反例', 0)
    finally:
        for f, text in saved.items():
            write_lf(f, text)
        for folder in (recipe, pointer):
            if folder.is_dir():
                shutil.rmtree(folder)
        git(['add', '-A'], dest)
    with pushd(ROOT):
        own = product_checker().check_recipes()
    problems += ['本 repo：%s' % b for b in own]
    if problems:
        record('FAIL', title, '；'.join(problems[:4]))
        return False
    count = len([d for d in (ROOT / '.claude/skills').iterdir() if (d / 'SKILL.md').is_file()])
    record('OK', title, '部署的 check_system 第 12 項：段落標題與入口上限跟範本說明相同；%d 個情境（name 跟目錄不同、缺 description、缺段落、入口超過上限、'
           '指標 description 不同、指標複製段落、指標沒有權威版擋下；合格的、段落在子檔、handoff skill 放行），'
           '停用後同一反例不再報出；本 repo 的 %d 份食譜與指標合格（只查格式，不查步驟對不對）' % (len(cases), count))
    return True


def step_deployed_documents(dest, tmp):
    """部署的 check_system 第 13 項（協作文件之間）與第 8 項的 `CLAUDE.md` 恰好一行（Q65）。

    在部署的骨架上跑正反情境；歷史紀錄舊筆被改要有 commit，在骨架的複本上做。最後停用第 13 項，
    同一個反例的報告要消失（F29）。
    """
    title = '協作文件之間'
    problems, cases = [], []
    checker = dest / 'tools/check_system.py'
    files = {n: dest / n for n in ('HANDOFF.md', 'docs/rationale.md', 'CLAUDE.md', 'docs/roadmap.md')}
    saved = {f: read_lf(f) for f in list(files.values()) + [checker]}

    def case(name, want_rc, want_in=None, cwd=dest):
        git(['add', '-A'], cwd)
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=cwd)
        cases.append(name)
        if r.returncode != want_rc or (want_in and want_in not in r.stdout):
            problems.append('%s：期望 exit %d%s，實得 %d（%s）'
                            % (name, want_rc, '、含「%s」' % want_in if want_in else '', r.returncode,
                               r.stdout.strip().replace('\n', ' / ')[-160:]))
    handoff = saved[files['HANDOFF.md']]
    mark = '## 懸置事項'
    orphan = saved[files['docs/rationale.md']] + '\n### 撤銷的舊規則\n\n已不適用。\n'
    try:
        case('部署原樣', 0, '[docs]    HANDOFF 引用的項目 ID 都在路線圖')
        write_lf(files['HANDOFF.md'], handoff.replace(mark, '- 下一步接 R1。\n\n' + mark, 1))
        case('HANDOFF 提到存在的項目', 0)
        write_lf(files['HANDOFF.md'], handoff.replace(mark, '- 下一步接 R9。\n\n' + mark, 1))
        case('HANDOFF 提到不存在的項目', 2, '提到項目 R9')
        # 2026-12-14：編號欄加了刪除線、圖示或連結仍是同一個 ID；裝飾以外還有字的不算。
        roadmap = files['docs/roadmap.md']
        for shape in ('~~R9~~ ✅', '**[R9](#r9)**', '<a id="r9"></a>`R9`', '⏸️ R9'):
            write_lf(roadmap, saved[roadmap].rstrip('\n') + '\n| %s | 第九件事 | 通過 | — | P2 | 🤝 |\n' % shape)
            case('編號欄寫成 %s' % shape, 0)
        write_lf(roadmap, saved[roadmap].rstrip('\n') + '\n| R9 之後的事 | 第九件事 | 通過 | — | P2 | 🤝 |\n')
        case('編號欄還有別的字', 2, '提到項目 R9')
        write_lf(roadmap, saved[roadmap])
        write_lf(files['HANDOFF.md'], handoff)
        write_lf(files['docs/rationale.md'], orphan)
        case('理由檔有沒人連的段落', 2, '「撤銷的舊規則」沒有 AGENTS.md 的規則連進來')
        write_lf(files['docs/rationale.md'], saved[files['docs/rationale.md']])
        write_lf(files['CLAUDE.md'], '@AGENTS.md\n\n記得先跑測試。\n')
        case('CLAUDE.md 多寫一行', 2, '要恰好是 `@AGENTS.md` 一行')
        write_lf(files['CLAUDE.md'], saved[files['CLAUDE.md']])
        # 歷史紀錄：要有 commit 才查得到，在複本上做，不動骨架本身的歷史。
        copy = tmp / 'documents-history'
        shutil.copytree(dest, copy, symlinks=True)
        hist = copy / 'docs/history.md'
        text = read_lf(hist)
        write_lf(hist, text.replace('狀態：生效。', '狀態：已取代 → 下一筆。', 1))
        git(['commit', '-qam', 'status only'], copy)
        case('舊筆只改狀態', 0, cwd=copy)
        write_lf(hist, read_lf(hist).replace('裝上共用制度', '裝上共用制度與範例', 1))
        git(['commit', '-qam', 'rewrite'], copy)
        case('舊筆被改了內容', 2, '改了舊筆', cwd=copy)
        # F29：停用第 13 項，同一個反例的報告要消失。
        write_lf(copy / 'tools/check_system.py', read_lf(copy / 'tools/check_system.py').replace(
            'docs, why = check_documents()', 'docs, why = [], []'))
        case('停用第 13 項後同一反例', 0, cwd=copy)
    finally:
        for f, text in saved.items():
            write_lf(f, text)
        git(['add', '-A'], dest)
        shutil.rmtree(tmp, ignore_errors=True)
    if problems:
        record('FAIL', title, '；'.join(problems[:4]))
        return False
    record('OK', title, '部署的 check_system 第 13 項與 CLAUDE.md 一行：%d 個情境（HANDOFF 提到不存在的項目、理由檔有沒人連的段落、'
           'CLAUDE.md 多寫一行、歷史紀錄舊筆被改了內容擋下；部署原樣、提到存在的項目、編號欄有裝飾的項目、舊筆只改狀態放行），'
           '停用後同一反例不再報出（只查 ID、連結與文字有沒有變，不查內容對不對）' % len(cases))
    return True


def facts_python_probes(bash, hook, work):
    # PATH 有 python3 卻不能執行，且失敗的 stdout 不得混進下一次的 JSON。
    wrapper = '''
python3() { printf '%s\\n' 'unusable python3'; return 49; }
python() {
    [ "$BOOTSTRAP_VERIFY_DISABLE_PYTHON" != 1 ] || return 49
    "$BOOTSTRAP_VERIFY_PYTHON" "$@"
}
. "$1"
'''
    cmd = [bash, '-c', wrapper, 'facts-python-probe', hook]
    env = dict(GIT_ENV, BOOTSTRAP_VERSION_CHECK='off', BOOTSTRAP_VERIFY_PYTHON=sys.executable)
    start_payload = '{}'
    fallback = run(cmd, cwd=work, stdin=start_payload, env=dict(env, BOOTSTRAP_VERIFY_DISABLE_PYTHON='0'))
    unavailable = run(cmd, cwd=work, stdin=start_payload, env=dict(env, BOOTSTRAP_VERIFY_DISABLE_PYTHON='1'))
    bad = []
    if fallback.returncode != 0 or facts_output_problems(fallback.stdout) or fallback.stderr:
        bad.append('python3 執行失敗時，未由 python 輸出純 SessionStart JSON')
    if (unavailable.returncode != 1 or unavailable.stdout
            or 'Git facts unavailable:' not in unavailable.stderr):
        bad.append('兩個 Python 指令都失敗時，未以 stderr 與 exit 1 回報')
    return bad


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


def step_verify_state_unfilled(dest):
    ok = True
    r = run([sys.executable, '-X', 'utf8', 'tools/verify_state.py'], cwd=dest)
    if r.returncode == 1 and 'NOT_CONFIGURED' in r.stdout and '判定：未驗證' in r.stdout:
        record('OK', 'verify_state.py', '未填檢查項時印 NOT_CONFIGURED、判定未驗證、exit 1')
    else:
        record('FAIL', 'verify_state.py', f'exit {r.returncode}：{r.stdout.strip()[:120]}')
        ok = False
    return ok


def step_git_freshness(dest, work=None):
    ok = True
    bash = find_bash()
    if not bash:
        record('SKIP', 'git-freshness.sh', '找不到看得懂 Windows 路徑的 bash')
    elif work is None:
        # 只有 git init／add、還沒有任何 commit 的骨架，這支 hook 判斷不了就靜默放行（設計如此），
        # 拿它來測等於什麼都沒測。所以只在 hook fixture（有 origin、有 commit）上驗。
        record('SKIP', 'git-freshness.sh', 'hook fixture 沒建起來，缺少有 origin 與 commit 的 repo 可測')
    else:
        hook = '.claude/hooks/git-freshness.sh'
        r = run([bash, hook], cwd=work)
        bad = facts_output_problems(r.stdout)
        # 儀器自檢：JSON 仍有效時，多一行指示、多到六行，都要被看出來。
        if not bad:
            planted = []
            for extra in ('\n[git-check] 先走 handoff skill', '\n[facts] x' * 3):
                mutant = json.loads(r.stdout)
                mutant['hookSpecificOutput']['additionalContext'] += extra
                planted.append(facts_output_problems(json.dumps(mutant, ensure_ascii=False)))
            if not all(planted):
                bad.append('負向測試未重現：多一行指示或超過五行應該被擋')
        bad.extend(facts_python_probes(bash, hook, work))
        if r.returncode == 0 and not bad:
            record('OK', 'git-freshness.sh',
                   'SessionStart JSON 只含 [facts]、最多五行；超出規格會被擋，python3 失敗會回退，兩者皆失敗明確回報')
        else:
            record('FAIL', 'git-freshness.sh',
                   f'exit {r.returncode}：{"；".join(bad)}：{(r.stdout + r.stderr).strip()[:160]}')
            ok = False
    return ok


def flow_contract_problems(skill):
    """F11：檢查結構與關鍵操作契約，不宣稱測到模型遵循。"""
    bad = []
    table = re.search(r'### A／B／C 狀態轉移.*?(?=\n\*\*證據的範圍)', skill, re.S)
    expected = {
        '待接棒': ('A1', 'fetch exit 0', 'ahead=0、behind=0', '停下'),
        '已定位': ('A4', '結束碼', 'A5 開工成功後'),
        '開工中': ('HANDOFF', 'push exit 0', 'origin', '停止修改'),
        '工作中': ('B7 → B8', 'exit 0', 'upstream', '工作中'),
        '待交棒': ('B7', 'exit 0', '無（已交棒）', '不可發布'),
        '已交棒': ('B9', 'origin', '重走 A'),
    }
    rows = {}
    if table:
        for line in table.group().splitlines():
            if line.startswith('|'):
                cells = [c.strip() for c in line.strip('|').split('|')]
                if cells[0] in expected:
                    if cells[0] in rows:
                        bad.append('重複狀態：' + cells[0])
                    rows[cells[0]] = cells
    for state, tokens in expected.items():
        cells = rows.get(state, [])
        if len(cells) != 5 or not all(cells) or any(t not in ' '.join(cells) for t in tokens):
            bad.append('狀態缺前提／操作／證據／失敗處理：' + state)

    contracts = (
        ('### A1 ', 'ahead-only（ahead > 0、behind = 0） | **停**'),
        ('### A1 ', 'fetch 失敗（非零退出） | **停**'),
        ('### A1 ', 'HEAD...@{upstream}'),
        ('### A2 ', '切換到工作分支後重跑 A1'),
        ('### A4 ', '此步只記錄差異與結束碼、不修改專案檔案'),
        ('### A4 ', '開工標記 push 成功後'),
        ('### A5 ', '這是開工 push 例外'),
        ('### A5 ', 'push 成功後重讀 origin'),
        ('### B1 ', '動任何檔案、提交或推送前先核對占用'),
        ('### B1 ', '已確認推送的完整標記比對'),
        ('### B1 ', '無法確認歸屬就停下'),
        ('### B1 ', '使用者明確確認舊標記與工作屬於自己時，照 `mode-a-stop.md` A2.5 選項 2 接手'),
        ('### B7 ', 'B6 覆寫完成後'),
        ('### B7 ', 'tools/check_system.py'),
        ('### B7 ', 'exit 0 才提交發布'),
        ('### B7 ', 'B3 後改過，連 B3 也重跑'),
        ('### B8 ', '比對 B1 的占用分支 SHA 與完整標記'),
        ('### B8 ', '兩者任一對不上就停下，不推送'),
        ('### B8 ', 'fetch 失敗 → **停下**'),
        ('## C.', '保留本 session 的「工作中」標記'),
        ('## C.', '不走 B6 的釋出標記與 B9 的交棒計數'),
    )
    for heading, token in contracts:
        part = skill.split(heading, 1)[-1].split('\n### ', 1)[0].split('\n## ', 1)[0]
        if heading not in skill or token not in part:
            bad.append(heading + '缺契約：' + token)
    mode = skill.split('## 判斷模式', 1)[-1].split('### A／B／C', 1)[0]
    # 交棒只由使用者決定（Q31），不能退回「準備 push 預設先做 B」。
    for token in ('使用者沒要求就不得自行交棒', 'A5 開工標記與 C 中途安全點都不宣稱交棒'):
        if token not in mode:
            bad.append('入口缺：' + token)
    b7 = skill.split('### B7 ', 1)[-1].split('### B8 ', 1)[0]
    stage_pos = b7.find('git diff --cached --name-only')
    verify_pos = b7.find('tools/check_system.py --staged')
    if stage_pos < 0 or verify_pos < stage_pos:
        bad.append('R07 必須先檢視 stage 集合再執行 --staged 驗證')
    return bad


def step_flow_contract(dest, tmp):
    skill = skill_text(dest)
    bad = flow_contract_problems(skill)
    # 每種契約都故意拿掉一次，避免檢查器永遠回成功。
    mutations = ('| 待接棒 |', '| 已定位 |', '| 開工中 |', '| 工作中 |', '| 待交棒 |', '| 已交棒 |',
                 'ahead-only（ahead > 0、behind = 0）', 'fetch 失敗（非零退出）',
                 '切換到工作分支後重跑 A1', '此步只記錄差異與結束碼、不修改專案檔案',
                 '這是開工 push 例外', 'push 成功後重讀 origin', 'B6 覆寫完成後',
                 'B3 後改過，連 B3 也重跑', 'fetch 失敗 → **停下**',
                 '保留本 session 的「工作中」標記', '不走 B6 的釋出標記與 B9 的交棒計數',
                 '使用者沒要求就不得自行交棒', 'A5 開工標記與 C 中途安全點都不宣稱交棒')
    mutations += ('tools/check_system.py --staged', 'git diff --cached --name-only',
                  '動任何檔案、提交或推送前先核對占用', '已確認推送的完整標記比對', '無法確認歸屬就停下',
                  '使用者明確確認舊標記與工作屬於自己時，照 `mode-a-stop.md` A2.5 選項 2 接手',
                  '比對 B1 的占用分支 SHA 與完整標記', '兩者任一對不上就停下，不推送')
    for token in mutations:
        mutated = skill.replace(token, '移除契約')
        if mutated == skill or not flow_contract_problems(mutated):
            bad.append('負向測試未擋：' + token)
    record('FAIL' if bad else 'OK', '協作狀態契約', '；'.join(bad) if bad else
           '六狀態與 A1／A2／A4／A5／B1／B7／B8／C 契約齊備；27 個負向測試通過，含 R07 stage 順序（不代表模型遵循）')

    bash = find_bash()
    if not bash:
        record('SKIP', 'Git 異常提示', '缺少可用 bash')
        return
    origin, work, peer = (tmp / n for n in ('flow-origin.git', 'flow-work', 'flow-peer'))
    def must(args, cwd=None):
        r = run(['git', *args], cwd=cwd)
        if r.returncode:
            raise RuntimeError('Git fixture 失敗：' + r.stderr)
        return r
    must(['init', '-q', '--bare', str(origin)])
    must(['init', '-q', '-b', 'main', str(work)])
    write_lf(work / 'file', 'init\n')
    must(['add', 'file'], work)
    must(['commit', '-qm', 'init'], work)
    must(['remote', 'add', 'origin', str(origin)], work)
    must(['push', '-qu', 'origin', 'main'], work)
    must(['clone', '-q', '-b', 'main', str(origin), str(peer)])
    write_lf(work / 'file', 'local\n')
    must(['commit', '-qam', 'local'], work)
    # 本 repo 的 repo-git-check.sh 是 3.10 的逐字副本（「本 repo 開場 hook」逐位元組比對），不重跑。
    scripts = [('部署 hook', read_lf(dest / '.claude/hooks/git-freshness.sh'))]
    issues = []
    # 2026-11-13（v3 D12）：部署出去的 hook 只報事實，「停下來」寫在 AGENTS.md 的共用規則 3；
    # 不准建議 rebase。
    facts_marks = {'ahead-only': '落後 origin/main 0 個 commit、領先 1 個',
                   'diverged': '落後 origin/main 1 個 commit、領先 1 個',
                   'fetch failure': 'fetch origin 失敗'}

    def deployed_ok(state, out):
        return facts_marks[state] in out and 'git pull --rebase' not in out and not facts_output_problems(out)

    def check_scripts(state):
        for name, source in scripts:
            path = tmp / 'flow-probe.sh'
            write_lf(path, source)
            r = run([bash, str(path)], cwd=work, env=tool_env(BOOTSTRAP_VERSION_CHECK='off'))
            if r.returncode or not deployed_ok(state, r.stdout):
                issues.append(name + ' ' + state + ' 沒有照實報出狀態，或給了 rebase 建議')
    check_scripts('ahead-only')
    write_lf(peer / 'file', 'remote\n')
    must(['commit', '-qam', 'remote'], peer)
    must(['push', '-q', 'origin', 'main'], peer)
    check_scripts('diverged')
    # 在真分岔 fixture 上植入舊建議，儀器必須辨識這是錯誤提示。
    old = scripts[0][1].replace('exit 0\n', 'echo "[facts] 開工前必須先整合（git pull --rebase）"\nexit 0\n')
    path = tmp / 'flow-old.sh'
    write_lf(path, old)
    r = run([bash, str(path)], cwd=work, env=tool_env(BOOTSTRAP_VERSION_CHECK='off'))
    if old == scripts[0][1] or deployed_ok('diverged', r.stdout):
        issues.append('負向測試未重現舊分岔建議')
    must(['remote', 'set-url', 'origin', str(tmp / 'missing-origin.git')], work)
    check_scripts('fetch failure')
    # 停下來的條件改住在 AGENTS.md 共用制度。
    agents = read_lf(dest / 'AGENTS.md')
    issues.extend(agents_stop_problems(agents))
    if not agents_stop_problems(agents.replace(AGENTS_STOP_TOKENS[0], '移除條件')):
        issues.append('負向測試未重現：拿掉停止條件應該被擋')
    record('FAIL' if issues else 'OK', 'Git 異常提示', '；'.join(issues) if issues else
           '部署 hook 實跑 ahead-only／分岔／fetch 失敗都照實報出、不建議 rebase，AGENTS.md 共用制度有停止條件；'
           '本 repo hook 是它的逐字副本；植入 rebase 建議與拿掉停止條件兩個負向測試')


def core_priority_problems(skill, protocol=None, readme=None):
    """2026-11-17（v3 Q41）起部署包不再產出交接協定，protocol 只在測舊實例時才給。"""
    bad = []
    for name, text in (('skill', skill), ('protocol', protocol)):
        if text is None:
            continue
        if text.count('**核心優先序：SKILL.md**') != 1:
            bad.append(name + ' 核心優先序不唯一或不一致')
        for token in ('不同步的專案實例', '升級時須人工遷移', '不得在單一專案就地修改共用 skill',
                      'override', '使用者明確指示仍優先'):
            if token not in text:
                bad.append(name + ' 缺 ' + token)
        if re.search(r'兩者衝突時.*(?:以協定為準|以本檔為準)', text):
            bad.append(name + ' 恢復舊優先序')
    if readme is not None:
        plain = readme.replace('**', '')
        if '核心優先序：SKILL.md' not in plain or '使用者明確指示仍優先' not in plain:
            bad.append('README 缺核心優先序或使用者優先宣告')
        if re.search(r'兩者衝突(?:時)?.*以協定為準', plain):
            bad.append('README 恢復舊優先序')
    return bad


def step_core_priority(dest, tmp):
    import sync_project as syncer
    skill = skill_text(dest)
    bad = core_priority_problems(skill)
    readme = read_lf(ROOT / 'README.md')
    bad.extend(core_priority_problems(skill, readme=readme))
    for mutant in (readme.replace('核心優先序：SKILL.md', '舊優先序'),
                   readme + '\n兩者衝突以協定為準。\n',
                   readme + '\n兩者衝突時**以協定為準**。\n'):
        if not core_priority_problems(skill, readme=mutant):
            bad.append('R06 README 負向測試沒擋住反向或缺失宣告')
    for token in ('**核心優先序：SKILL.md**', '升級時須人工遷移', '不得在單一專案就地修改共用 skill'):
        if not core_priority_problems(skill.replace(token, '舊規則')):
            bad.append('負向測試未擋 ' + token)
    # 不依賴 Git 歷史也可驗：把 skill 頂端的舊宣告還原。
    if not core_priority_problems('兩者衝突時**以協定為準**，並就地修正本檔。\n' + skill):
        bad.append('反向優先序未擋')
    project = tmp / 'priority-project'
    shutil.copytree(dest, project)
    (project / 'docs/ai-notes').mkdir(parents=True, exist_ok=True)
    write_lf(project / 'docs/ai-notes/handover-protocol.md', '舊協定，專案自訂規則保留\n')
    plan = syncer.sync(project, dest)
    if not any('MIGRATE' in m for m in plan.msgs) or not any('核心版本' in m for m in plan.msgs):
        bad.append('同步未列核心版本與人工遷移需求')
    if any(rel == 'docs/ai-notes/handover-protocol.md' for _, _, rel in plan.writes):
        bad.append('同步覆蓋專案協定')
    record('FAIL' if bad else 'OK', '核心與實例優先序', '；'.join(bad) if bad else
           'skill 與 README 宣告一致、override 範圍明確、7 個負向測試；'
           '同步對舊實例列核心版本與 MIGRATE，不改寫')


def coordination_problems(skill):
    """2026-11-17（v3 Q41）：交接協定移出部署包，只剩 skill 的 A2.5 與 A5 要帶著這些邊界。"""
    bad = []
    a25 = skill.split('### A2.5 ', 1)[-1].split('### A3 ', 1)[0]
    a5 = skill.split('### A5 ', 1)[-1].split('### A6 ', 1)[0]
    for label, text, tokens in (
        ('A2.5', a25, ('接力式 single-writer', '協調訊號，不是互斥鎖', '同一工作樹不得同時有兩個 writer',
                       '不得自動奪取 writer', '不是穩定 owner token', '同時記錄觀測到的', '原子 claim 尚未實作', '未做並行實驗')),
        ('A5', a5, ('協調訊號，不是互斥鎖', 'SHA 與 A2.5 觀測值不同就停止', '不能當一般 merge 衝突合併', '不等於取得原子 claim'))):
        for token in tokens:
            if token not in text:
                bad.append(label + ' 缺 ' + token)
    return bad


def step_coordination(dest):
    skill = skill_text(dest)
    bad = coordination_problems(skill)
    probes = ('協調訊號，不是互斥鎖', '不得自動奪取 writer', '原子 claim 尚未實作', '未做並行實驗')
    for token in probes:
        if not coordination_problems(skill.replace(token, '移除邊界')):
            bad.append('負向測試未擋 ' + token)
    record('FAIL' if bad else 'OK', '接力協調邊界', '；'.join(bad) if bad else
           'A2.5／A5 明列協調範圍、SHA 比對與禁止自動奪取；4 個負向測試，不代表並行互斥實測')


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


def deployment_order_problems(skill, readme):
    """本機驗收、首次提交、發布的順序（2026-11-18 起在 mode-0.md 的 0-5，決策書 v3 Q49）。

    部署包第 4 節的指令搬進了 skill：安裝後由 agent 做，部署包不在專案裡。
    """
    bad = []
    section = skill.split('### 0-5 ', 1)[-1].split('### 0-6 ', 1)[0] if '### 0-5 ' in skill else ''
    sequence = ('本機驗收後才首次發布', '`.gitignore` 必須先就位再 `git add`', 'git add <路徑>',
                'git check-ignore', 'tools/check_system.py', 'git commit -m', 'gh repo create')
    positions = [section.find(token) for token in sequence]
    if any(i < 0 for i in positions) or positions != sorted(positions):
        bad.append('本機驗收／首次提交／發布順序缺失或反轉')
    told = section.replace('不用 `git add .` 或 `git add -A`', '')
    if 'git add .' in told or 'git add -A' in told:
        bad.append('0-5 叫人整批 git add')
    if 'bootstrap.py' not in readme or '本機驗收' not in readme:
        bad.append('README 入口沒指向 bootstrap.py 或沒要求先本機驗收')
    return bad


def deployment_index_problems(work, paths):
    bad = []
    for path in paths:
        if git(['check-ignore', '--no-index', '-q', '--', path], work).returncode:
            bad.append('未忽略 ' + path)
        if git(['ls-files', '--', path], work).stdout.strip():
            bad.append('已進索引 ' + path)
    return bad


def step_deployment_lifecycle(tmp):
    work, remote, clone = (tmp / n for n in ('deploy-life', 'deploy-origin.git', 'deploy-clone'))
    extract(work)
    # manifest 是訪談輸入與預期的單一 fixture，全部是假資料，不需要外部帳戶。
    manifest = dict(ANSWERS, SECRETS='`credentials/odd-session.fixture`、`keys/測試 key.fixture`',
                    RUNTIME_DIRS='`run outputs/`')
    if not step_fill(work, manifest, report=False):
        record('FAIL', '部署生命週期', '訪談替換失敗')
        return
    paths = ['credentials/odd-session.fixture', 'keys/測試 key.fixture', 'run outputs/state.fixture']
    for name in paths:
        path = work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        write_lf(path, 'synthetic deployment fixture only\n')
    def must(args, cwd=None):
        r = run(args, cwd=cwd)
        if r.returncode:
            raise RuntimeError('deployment fixture: ' + r.stderr + r.stdout)
        return r
    must(['git', 'init', '-q', '-b', 'main', str(work)])
    must(['git', 'add', '.'], work)
    kit = kit_text()
    skill = skill_text(work)
    bad = deployment_order_problems(skill, read_lf(ROOT / 'README.md'))
    for invalid in (' !fixture', '` !fixture`'):
        try:
            ignore_rules(invalid)
        except ValueError:
            pass
        else:
            bad.append('反向納入祕密的 ignore 輸入未拒絕')
    must([sys.executable, '-X', 'utf8', 'tools/check_system.py'], work)
    state = run([sys.executable, '-X', 'utf8', 'tools/verify_state.py'], cwd=work)
    if state.returncode != 1 or 'NOT_CONFIGURED' not in state.stdout:
        bad.append('未填服務狀態未明列為未驗證（exit %d）' % state.returncode)
    bad.extend(deployment_index_problems(work, paths))
    # 移除自訂 ignore 規則和執行位元，儀器都必須真的擋得住。
    ignore = read_lf(work / '.gitignore')
    write_lf(work / '.gitignore', ignore.replace(ignore_rules(manifest['SECRETS']), '').replace(ignore_rules(manifest['RUNTIME_DIRS']), ''))
    if not any('未忽略' in s for s in deployment_index_problems(work, paths)):
        bad.append('負向測試未抓到自訂 ignore 缺失')
    write_lf(work / '.gitignore', ignore)
    for token in ('git check-ignore', '### 0-5 ', 'gh repo create'):
        if not deployment_order_problems(skill.replace(token, '移除門檻', 1), read_lf(ROOT / 'README.md')):
            bad.append('順序負向測試未擋 ' + token)
    if not deployment_order_problems(skill.replace('git add <路徑>', 'git add .', 1), read_lf(ROOT / 'README.md')):
        bad.append('順序負向測試未擋整批 git add')
    if bad:
        record('FAIL', '部署生命週期', '；'.join(bad))
        return
    must(['git', 'commit', '-qm', 'bootstrap verified locally'], work)
    must(['git', 'init', '-q', '--bare', str(remote)])
    must(['git', 'remote', 'add', 'origin', str(remote)], work)
    must(['git', 'push', '-qu', 'origin', 'main'], work)
    must(['git', 'clone', '-q', '-b', 'main', str(remote), str(clone)])
    if git(['ls-tree', '-r', '--name-only', 'HEAD', '--', *paths], clone).stdout.strip():
        bad.append('初次 commit 含假憑證或運行資料')
    # clone 後仍驗索引與開場 hook；不呼叫模型、不測外部工具注入。
    bad.extend(deployment_index_problems(clone, paths))
    bash = find_bash()
    if not bash:
        record('SKIP', '部署生命週期', '缺少 Git Bash，無法驗 clone 後執行開場 hook')
        return
    r = run([bash, '.claude/hooks/git-freshness.sh'], cwd=clone,
            env=tool_env(BOOTSTRAP_VERSION_CHECK='off'))
    if r.returncode or '[facts]' not in r.stdout:
        bad.append('clone 後開場 hook 執行失敗')
    record('FAIL' if bad else 'OK', '部署生命週期', '；'.join(bad) if bad else
           '自訂憑證／空白中文路徑 ignore；本機驗收→首 commit→local bare push→clone，clone 後開場 hook 印出 [facts]；5 個負向測試，未呼叫模型或 GitHub（Antigravity wrapper 的 100755 兩項 2026-11-13 隨 v3 D8 移除）')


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


def step_architecture_summary(dest):
    # CLAUDE.md 那一列要寫出「它只是一行 import」：寫成別的（例如「指向 AGENTS.md」）就會有人
    # 把它當成第二份規則來維護，而 Claude Code 有 CLAUDE.md 就不原生讀 AGENTS.md。
    def problems(docs):
        bad = []
        for name, text in docs.items():
            pointers = [line for line in text.splitlines()
                        if line.startswith('|') and 'CLAUDE.md' in line
                        and ('| 3.2 |' in line or line.startswith('| [CLAUDE.md](CLAUDE.md)')
                             or line.startswith('| `CLAUDE.md`'))]
            if not pointers or any('import' not in line and '@AGENTS.md' not in line
                                   for line in pointers):
                bad.append(name + ' 沒寫 CLAUDE.md 用 import')
        return bad
    docs = {'repo': read_lf(ROOT / 'ARCHITECTURE.md'), 'generated': read_lf(dest / 'ARCHITECTURE.md')}
    bad = problems(docs)
    for name in docs:
        mutant = dict(docs)
        mutant[name] = docs[name].replace('import', '只有標題不同').replace('@AGENTS.md', '指向規則')
        if not problems(mutant):
            bad.append('負向測試未抓到指標摘要退化：' + name)
    record('FAIL' if bad else 'OK', '結構摘要一致性', '；'.join(bad) if bad else
           '本 repo 與生成 ARCHITECTURE 寫明 CLAUDE.md 用 import；兩個負向測試')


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


SPLIT_BASELINE = ROOT / 'tools/skill_split_baseline.json'
# skill 入口必須自己帶著的句子：停止條件與禁令。每個 session 都要守的句子在 AGENTS.md 共用制度
# （SHARED_MUST），這裡不重複（v3 第 5 節；取捨經過看 Git 歷史）。
ENTRY_MUST = (
    '不要憑空建立交接檔案', '`reset --hard`', '`push --force`', '自行 `stash`',
    '接棒時 ahead-only', 'fetch 失敗',
    '功能分支要併進 `main`', '憑證缺失', 'HANDOFF 沒授權的破壞性操作', '建 GitHub repo 與第一次 push',
    '~/.claude/skills/handoff/', '使用者沒要求就不得自行交棒',
)
# AGENTS.md 共用制度（開始與結束標記之間）必須有的條件（v3 第 5 節、Q57、Q58）：
# 每條共用規則至少一句在這裡，整條被刪會被擋；大段與三個 ### 節的標題也列進來，結構被改掉會被擋。
SHARED_MUST = (
    '## 共用制度', '### 協作目標', '### 環境事實', '### 共用規則',
    '本機的檔案可能是舊的', '唯一的訊號是 origin 上 `HANDOFF.md` 的「工作中」那一行',
    '`[facts]`', '開場 `[facts]` 有不正常的值，或使用者要求交棒時', '.claude/skills/handoff/',
    'session 命名：工具能改名才做',
    '要先推成你自己', '推不上去就不算', '只讀、只回答問題的 session 不寫',
    '「工作分支」寫了分支名，就在那條分支上做', '`main` 上的測試要一直是過的',
    '不改檔、不推送，停下來告訴使用者', 'origin 上的「工作中」是別人，或確認不了是不是你',
    '歷史分岔、fetch 失敗、來源不明的未提交變更',
    '不提交祕密或金鑰樣式的內容', '`.gitignore` 排除的東西', '不用 `git add -A` 或 `git add .`',
    '`reset --hard`', 'force push', '自行 stash',
    '沒驗證過的事不寫成已驗證',
    # 2026-12-08 期 1 B-4：v4 新增與改寫的共用規則（F20、F55、F44b、F42b、F48、F54、F51、F3、F10a）
    '接棒時跑 `HANDOFF.md` 的「驗證指令」', '證據不足的項目標「未驗證」',
    '停下來告訴使用者哪件事沒確認', '確認不了該接續哪個版本、這份工作歸誰',
    '等使用者決定的事不代為決定', '相依於它的工作先停',
    '授權要涵蓋操作、對象與影響範圍', '會產生額外費用、或超出使用者已授權用途或額度的操作，先取得同意',
    '用子代理時，它沿用這個任務的範圍、權限與用量限制',
    'AI 只提案；採用的條文跟 `docs/history.md` 的那一筆放在同一個 commit',
    '回報檢查結果只用三種：通過、未達成、未驗證', '成果在 repo 外時，「repo 外成果」寫明在哪、已確認的狀態與待辦',
    '使用者要求交棒時才交棒', '沒要求就保留你的「工作中」',
    '確認 origin 上的「工作中」標記確由本 session 推上', '「工作中」改回 `無（已交棒）`',
    '<符號>　MM.DD.HH｜<主題>｜<狀態>｜交棒<N>次', '兩種狀態：`㊣` 工作中、`↗` 已交棒',
    '交棒的 push 成功後才改 `↗`，N 加 1', '是 `↗` 時收到任何新訊息，先改回 `㊣`',
    '各寫一行 `session：<實際標題>`', '`session：不適用：<原因>；交棒<N>次`',
)
MODE_A_MUST = (
    '印出幾行 `[facts]`', 'bash .claude/hooks/git-freshness.sh', '不要自己判斷「大概沒事」', '`mode-a-stop.md`',
    '切換後重做 A1', '都不能寫成通過',
    'session：㊣　<MM.DD.HH｜主題>｜工作中｜交棒<N>次（已改）／不適用：<本工具不能改名>；交棒<N>次',
    '只讀、只問問題的 session 不寫開工標記', '**工具欄不能省**', '遠端 SHA 跟 A1 記下的不同就停',
    'push 失敗就不是「已標記」', '不是互斥鎖',
)


def shared_rules_problems(agents, version):
    """AGENTS.md 共用制度（v3 第 5 節）：標記成對、內容齊、版本與 VERSION 相同；預算由「常態入口預算」量。"""
    shared = shared_rules(agents)
    if not shared:
        return ['AGENTS.md 找不到成對的共用制度開始／結束標記']
    bad = ['共用制度缺：' + token for token in SHARED_MUST if token not in shared]
    mark = re.search(r'共用制度開始 source: src/kit v([0-9][0-9.-]*)', shared)
    if not mark:
        bad.append('共用制度開始標記沒有 source 版本（開場 hook 靠它比對上游）')
    elif mark[1] != version:
        bad.append('共用制度版本 v%s 與 VERSION %s 不同' % (mark[1], version))
    return bad


def step_shared_rules(dest):
    agents = read_lf(dest / 'AGENTS.md')
    version = read_lf(ROOT / 'VERSION').strip()
    bad = shared_rules_problems(agents, version)
    shared = shared_rules(agents)
    cases = []
    if not bad:
        for token in SHARED_MUST:
            cases.append(('拿掉 ' + token, agents.replace(token, '')))
        cases.append(('結束標記不見', agents.replace(SHARED_END, '')))
        cases.append(('版本標記與 VERSION 不同', agents.replace('src/kit v' + version, 'src/kit v2000-01-01', 1)))
    for name, text in cases:
        if text == agents or not shared_rules_problems(text, version):
            bad.append('負向測試未擋：' + name)
    record('FAIL' if bad else 'OK', 'AGENTS.md 共用制度', '；'.join(bad) if bad else
           '標記成對、%d 條必備條件、版本與 VERSION 相同；%d 個負向測試'
           '（只證明文字在，不證明模型照做；長度由「常態入口預算」量）'
           % (len(SHARED_MUST), len(cases)))


def fake_secrets():
    """每種金鑰格式各一個假值，執行時才拼出來，免得本檔自己被當成含金鑰。"""
    return (('私鑰', '-----BEGIN ' + 'RSA PRIVATE KEY-----'), ('AWS', 'AK' + 'IA' + 'Q' * 16),
            ('GitHub', 'gh' + 'p_' + 'a1' * 18), ('GitHub 細粒度', 'github' + '_pat_' + 'b2' * 21),
            ('OpenAI／Anthropic', 'sk' + '-ant-' + 'c3' * 17), ('Slack', 'xo' + 'xb-' + '1234567890-x'),
            ('Google', 'AI' + 'za' + 'd4' * 17 + 'e'))


def entry_check(checker, root):
    with pushd(root):
        files = [pathlib.Path('HANDOFF.md')] if pathlib.Path('HANDOFF.md').is_file() else []
        snap = [p for p in checker.check_snapshot(files) if '位元組' in p or '行，超過' in p]
        return checker.check_entry() + snap


def step_entry_budget(dest, tmp):
    """常態入口預算（F22、D12）：數字從範本說明讀，部署後的檢查常數與它相同，本 repo 與
    部署成果都在預算內、入口沒有金鑰樣式字串；每一種超出與每種金鑰格式各有反例。"""
    name = '常態入口預算'
    try:
        budget = entry_budget(read_lf(KIT_DOC))
    except ValueError as e:
        record('FAIL', name, str(e))
        return
    checker = product_checker()
    bad = budget_constant_problems(budget, checker)
    for label, root in (('本 repo', ROOT), ('部署成果', dest)):
        bad += ['%s：%s' % (label, p) for p in entry_check(checker, root)]
    if bad:
        record('FAIL', name, '；'.join(bad))
        return
    kit = read_lf(KIT_DOC)
    for label, text in (('預算一節不見', kit.replace('### 常態入口預算', '### 入口')),
                        ('位元組那句改寫', kit.replace('KiB，專案的', 'KB，專案的')),
                        ('同一句寫兩次', kit.replace('- 位元組上限：', '- 位元組上限：共用制度最多 9 KiB，專案的 `AGENTS.md` 全檔最多 9 KiB，`HANDOFF.md` 最多 9 KiB。\n- 位元組上限：'))):
        try:
            entry_budget(text)
            bad.append('負向測試未擋：' + label)
        except ValueError:
            pass
    for label, key in (('check_system 的位元組上限跟範本說明不同', 'SHARED_MAX_BYTES'),
                       ('check_system 的行數上限跟範本說明不同', 'HANDOFF_MAX_LINES')):
        fake = types.SimpleNamespace(**{n: getattr(checker, n) for n, _, _ in BUDGET_CONSTANTS})
        setattr(fake, key, getattr(checker, key) + 1)
        if not budget_constant_problems(budget, fake):
            bad.append('負向測試未擋：' + label)
    if not budget_constant_problems(budget, checker, facts_max=budget['facts_lines'] + 1):
        bad.append('負向測試未擋：開場 hook 行數上限跟範本說明不同')
    agents = read_lf(dest / 'AGENTS.md')
    handoff = read_lf(dest / 'HANDOFF.md')
    claude = read_lf(dest / 'CLAUDE.md')
    long_line = lambda n: 'x' * n + '\n'
    shared_head = agents.index(SHARED_END)
    tail = agents.index('\n', shared_head) + 1
    cases = [
        ('共用制度超過行數', '共用制度', {'AGENTS.md': agents.replace(
            SHARED_END, '-\n' * checker.SHARED_MAX_LINES + SHARED_END)}),
        ('共用制度超過位元組（行數沒超）', '共用制度', {'AGENTS.md': agents.replace(
            SHARED_END, long_line(checker.SHARED_MAX_BYTES) + SHARED_END)}),
        ('全檔超過行數', '全檔', {'AGENTS.md': agents + '-\n' * checker.AGENTS_MAX_LINES}),
        ('全檔超過位元組（共用制度沒超）', '全檔', {'AGENTS.md': agents[:tail] + long_line(
            checker.AGENTS_MAX_BYTES) + agents[tail:]}),
        ('共用制度標記不見', '共用制度標記', {'AGENTS.md': agents.replace(SHARED_END, '')}),
        ('AGENTS.md 不見', 'AGENTS.md 不存在', {'AGENTS.md': None}),
        ('CLAUDE.md 多一行', 'CLAUDE.md', {'CLAUDE.md': claude + '說明\n'}),
        ('CLAUDE.md 不見', 'CLAUDE.md 不存在', {'CLAUDE.md': None}),
        ('HANDOFF.md 超過行數', '行，超過', {'HANDOFF.md': handoff + '\n' * checker.HANDOFF_MAX_LINES}),
        ('HANDOFF.md 超過位元組（行數沒超）', '位元組', {'HANDOFF.md': handoff + long_line(
            checker.HANDOFF_MAX_BYTES)}),
    ]
    for i, (kind, secret) in enumerate(fake_secrets()):
        target = ('AGENTS.md', 'HANDOFF.md', 'CLAUDE.md')[i % 3]
        base = {'AGENTS.md': agents, 'HANDOFF.md': handoff, 'CLAUDE.md': claude}[target]
        cases.append(('%s 金鑰在 %s' % (kind, target), '金鑰', {target: base + secret + '\n'}))
    # 長得像但不是金鑰的字：commit SHA、提到格式名稱、短的 sk- 字樣，都不能誤報
    harmless = handoff + '受驗 commit d1effbd0123456789abcdef0123456789abcdef；別把 github_pat_ 或 AKIA 開頭的值寫進來；sk-learn\n'
    root = tmp / 'entry-budget'
    for label, want, change in cases + [('像金鑰的普通字', None, {'HANDOFF.md': harmless})]:
        shutil.rmtree(root, ignore_errors=True)
        root.mkdir()
        for fname, text in {'AGENTS.md': agents, 'HANDOFF.md': handoff, 'CLAUDE.md': claude, **change}.items():
            if text is not None:
                write_lf(root / fname, text)
        found = entry_check(checker, root)
        if want is None and found:
            bad.append('誤報：%s（%s）' % (label, '；'.join(found)))
        elif want is not None and not any(want in p for p in found):
            bad.append('負向測試未擋：%s（讀到：%s）' % (label, '；'.join(found) or '沒有問題'))
    shutil.rmtree(root, ignore_errors=True)
    shared = shared_rules(agents)
    record('FAIL' if bad else 'OK', name, '；'.join(bad) if bad else
           '數字從範本說明讀（共用制度 %d 行／%d KiB、AGENTS.md %d 行／%d KiB、HANDOFF.md %d 行／%d KiB、'
           'CLAUDE.md %d 行、開場 hook %d 行），check_system 的常數與它相同；部署成果的共用制度 %d 行／%d 位元組、'
           'AGENTS.md %d 行／%d 位元組，本 repo 也在預算內，入口沒有金鑰樣式字串；%d 個負向測試、1 個誤報對照'
           '（金鑰只認 %d 種格式）'
           % (budget['shared_lines'], budget['shared_kib'], budget['agents_lines'], budget['agents_kib'],
              budget['handoff_lines'], budget['handoff_kib'], budget['claude_lines'], budget['facts_lines'],
              len(shared.splitlines()), len(shared.encode('utf-8')), len(agents.splitlines()),
              len(agents.encode('utf-8')), len(cases) + 6, len(fake_secrets())))


def line_key(line):
    return hashlib.sha256(line.strip().encode('utf-8')).hexdigest()[:16]


def skill_split_problems(files, version, whole, baseline):
    """handoff skill 拆檔之後要守的東西（決策書 F22／Q9）。

    files 是 {檔名: 內容}。拆檔最怕三件事，而且都沒有徵兆：入口指向不存在的檔、各檔版本不一
    （同步只寫了一半）、濃縮時把停止條件或理由弄丟。
    """
    missing = [name for name in SKILL_FILES if name not in files]
    if missing:
        return ['缺 skill 檔：' + '、'.join(missing)]
    bad = []
    entry = files['SKILL.md']
    for name in SKILL_FILES[1:]:
        if '`%s`' % name not in entry:
            bad.append('入口沒有指到 ' + name)
    for name in SKILL_FILES:
        if SKILL_DIR + name not in whole:
            bad.append(name + ' 不在 sync_project 的 WHOLE')
        mark = re.search(r'source: src/kit v([0-9][0-9.-]*)', files[name])
        if not mark:
            bad.append(name + ' 缺 source 版本標記')
        elif mark[1] != version:
            bad.append('%s 的版本標記 v%s 與 VERSION %s 不同' % (name, mark[1], version))
    size = sum(len(files[name]) for name in SKILL_ROUTINE)
    if size > SKILL_ROUTINE_LIMIT:
        bad.append('skill 入口＋mode-a.md 共 %d 字元，超過 %d' % (size, SKILL_ROUTINE_LIMIT))
    for name in SKILL_FILES:
        if name not in SKILL_ROUTINE and len(files[name]) > SKILL_FILE_LIMIT:
            bad.append('%s 共 %d 字元，超過每檔上限 %d' % (name, len(files[name]), SKILL_FILE_LIMIT))
    bad.extend('入口缺：' + token for token in ENTRY_MUST if token not in entry)
    bad.extend('mode-a.md 缺：' + token for token in MODE_A_MUST if token not in files['mode-a.md'])
    have = {line_key(line) for text in files.values() for line in text.split('\n') if line.strip()}
    rewritten = baseline['rewritten']
    lost = [key for key in baseline['lines'] if key not in have and key not in rewritten]
    if lost:
        bad.append('拆分前的 SKILL.md 有 %d 行不在任何一個檔、也不在已改寫清單（%s…）' % (len(lost), lost[0]))
    if any(key not in baseline['lines'] or not str(note).strip() for key, note in rewritten.items()):
        bad.append('已改寫清單有不屬於舊文本的行，或沒寫去處')
    return bad


def step_skill_split(dest):
    import sync_project as syncer
    files = {name: read_lf(dest / (SKILL_DIR + name)) for name in SKILL_FILES
             if (dest / (SKILL_DIR + name)).is_file()}
    version = read_lf(ROOT / 'VERSION').strip()
    baseline = json.loads(read_lf(SPLIT_BASELINE))
    bad = skill_split_problems(files, version, syncer.WHOLE, baseline)
    size = sum(len(files.get(name, '')) for name in SKILL_ROUTINE)

    def mutated(name, text):
        copy = dict(files)
        copy[name] = text
        return copy
    cases = []
    if not bad:
        cases.append(('少一個模式檔', {k: v for k, v in files.items() if k != 'mode-b.md'}, version, syncer.WHOLE, baseline))
        cases.append(('入口不再指到 reasons.md', mutated('SKILL.md', files['SKILL.md'].replace('`reasons.md`', '理由檔')),
                      version, syncer.WHOLE, baseline))
        cases.append(('模式檔不在 WHOLE', files, version,
                      tuple(rel for rel in syncer.WHOLE if not rel.endswith('mode-a-stop.md')), baseline))
        cases.append(('只有一個檔的版本標記不同',
                      mutated('mode-0.md', files['mode-0.md'].replace('src/kit v' + version, 'src/kit v2000-01-01', 1)),
                      version, syncer.WHOLE, baseline))
        cases.append(('模式檔沒有版本標記',
                      mutated('reasons.md', files['reasons.md'].replace('source: src/kit v', 'from v', 1)),
                      version, syncer.WHOLE, baseline))
        cases.append(('入口灌到超過上限', mutated('SKILL.md', files['SKILL.md'] + '字' * (SKILL_ROUTINE_LIMIT - size + 1)),
                      version, syncer.WHOLE, baseline))
        for token in ENTRY_MUST:
            cases.append(('入口拿掉 ' + token, mutated('SKILL.md', files['SKILL.md'].replace(token, '')),
                          version, syncer.WHOLE, baseline))
        for token in MODE_A_MUST:
            cases.append(('mode-a.md 拿掉 ' + token, mutated('mode-a.md', files['mode-a.md'].replace(token, '')),
                          version, syncer.WHOLE, baseline))
        # 理由檔少一行（任挑「反例」裡的一條）：覆蓋率必須擋下，理由可以搬不能消失。
        victim = next((line for line in files['reasons.md'].split('\n') if line.startswith('- ❌ 開工沒 fetch')), '')
        cases.append(('理由檔刪掉一條反例', mutated('reasons.md', files['reasons.md'].replace(victim + '\n', '', 1) if victim else files['reasons.md']),
                      version, syncer.WHOLE, baseline))
        cases.append(('理由檔超過每檔上限', mutated('reasons.md', files['reasons.md'] + '經' * SKILL_FILE_LIMIT),
                      version, syncer.WHOLE, baseline))
        ghost = dict(baseline, rewritten=dict(baseline['rewritten'], **{'0' * 16: '憑空多一筆'}))
        cases.append(('已改寫清單混進不存在的行', files, version, syncer.WHOLE, ghost))
        unexplained = dict(baseline, rewritten={key: '' for key in baseline['rewritten']})
        cases.append(('已改寫清單沒寫去處', files, version, syncer.WHOLE, unexplained))
    for name, *args in cases:
        if not skill_split_problems(*args):
            bad.append('負向測試未擋：' + name)
    record('FAIL' if bad else 'OK', 'skill 拆分', '；'.join(bad) if bad else
           '%d 個檔齊全、同版本、都在同步清單；入口＋mode-a.md %d／%d 字元、其他每檔不超過 %d 字元；入口 %d 條、mode-a %d 條必備句；'
           '拆分前 %d 行逐字留存、%d 行列為已改寫；%d 個負向測試（不代表模型會去讀模式檔）'
           % (len(SKILL_FILES), size, SKILL_ROUTINE_LIMIT, SKILL_FILE_LIMIT, len(ENTRY_MUST), len(MODE_A_MUST),
              len(baseline['lines']) - len(baseline['rewritten']), len(baseline['rewritten']), len(cases)))


RULE_MAP_HEAD = '## 規則 → 理由在哪（對照表）'
RULE_MAP_SOURCES = ('SKILL.md', 'mode-a.md', 'mode-a-stop.md', 'mode-b.md', 'mode-0.md', 'env.md')
RULE_MAP_WORDS = ('本段內文', '沒有寫下理由', '分節標題')
RULE_MAP_OUTSIDE = ('docs/rationale.md',)  # 共用規則的理由搬到部署文件，右欄指得到它的段落


def skill_headings(text):
    """## 與 ### 段落標題，略過圍欄裡的（mode-b.md 的 HANDOFF 範本也有 ## 標題）。"""
    heads, fence = [], None
    for line in text.split('\n'):
        run = re.match(r'(`{3,})', line)
        if run:
            if fence is None:
                fence = run[1]
            elif line.strip() == fence:
                fence = None
            continue
        if fence is None and re.match(r'#{2,3} ', line):
            heads.append(line.split(' ', 1)[1].strip())
    return heads


def rule_map_problems(files):
    """reasons.md 的對照表要涵蓋入口與四個模式檔的每個段落（決策書 Q17 (b)）。

    只查涵蓋與指向：左欄每個段落都在、沒有多出不存在的段落；右欄指到的段落真的存在
    （skill 自己的檔，或 `docs/rationale.md` 的「共用規則 N」段），或是三個固定字樣之一。
    理由寫得對不對，這裡看不出來。
    """
    reasons = files.get('reasons.md', '')
    if RULE_MAP_HEAD not in reasons:
        return ['reasons.md 沒有「規則 → 理由在哪」對照表']
    section = reasons.split(RULE_MAP_HEAD, 1)[1].split('\n## ', 1)[0]
    heads = {name: skill_headings(files.get(name, ''))
             for name in RULE_MAP_SOURCES + ('reasons.md',) + RULE_MAP_OUTSIDE}
    rows, bad = {}, []
    for line in section.split('\n'):
        if not line.startswith('| ') or line.startswith('| 規則（'):
            continue
        cells = [cell.strip() for cell in line.strip().strip('|').split(' | ')]
        if len(cells) != 2:
            bad.append('對照表格式不對：' + line[:40])
            continue
        if cells[0] in rows:
            bad.append('對照表重複列：' + cells[0])
        rows[cells[0]] = [item.strip() for item in cells[1].split('<br>') if item.strip()]
    for name in RULE_MAP_SOURCES:
        for head in heads[name]:
            if '%s § %s' % (name, head) not in rows:
                bad.append('對照表缺：%s § %s' % (name, head))
    for left, targets in rows.items():
        name, _, head = left.partition(' § ')
        if name not in RULE_MAP_SOURCES or head not in heads[name]:
            bad.append('對照表左欄指到不存在的段落：' + left)
        if not targets:
            bad.append('對照表沒寫理由在哪：' + left)
        for target in targets:
            if target in RULE_MAP_WORDS:
                continue
            name, sep, head = target.partition(' § ')
            if (not sep or name not in heads or head not in heads[name]
                    or '## ' + head == RULE_MAP_HEAD):
                bad.append('對照表右欄指到不存在的段落：' + target)
    return bad


def step_skill_rule_map(dest):
    files = {name: read_lf(dest / (SKILL_DIR + name)) for name in SKILL_FILES
             if (dest / (SKILL_DIR + name)).is_file()}
    files.update({rel: read_lf(dest / rel) for rel in RULE_MAP_OUTSIDE if (dest / rel).is_file()})
    bad = rule_map_problems(files)
    rows = sum(len(skill_headings(files.get(name, ''))) for name in RULE_MAP_SOURCES)

    def mutated(name, old, new):
        copy = dict(files)
        if old not in copy[name]:
            return None
        copy[name] = copy[name].replace(old, new, 1)
        return copy
    cases = []
    if not bad:
        a2_row = '| mode-a.md § A2 站對分支 | mode-a-stop.md § A2 站對分支 |\n'
        cases = [
            ('少一列', mutated('reasons.md', a2_row, '')),
            ('模式檔段落改名', mutated('mode-b.md', '### B8 發布', '### B8 發佈')),
            ('入口多一段沒列', mutated('SKILL.md', '## 全程禁令', '## 新規則\n\n## 全程禁令')),
            ('右欄指錯段落', mutated('reasons.md', a2_row, a2_row.replace('§ A2 站對分支 |\n', '§ A2 換分支 |\n'))),
            ('右欄空白', mutated('reasons.md', a2_row, '| mode-a.md § A2 站對分支 |  |\n')),
            ('重複列', mutated('reasons.md', a2_row, a2_row * 2)),
            ('右欄指到對照表自己', mutated('reasons.md', a2_row, a2_row.replace(
                'mode-a-stop.md § A2 站對分支 |', 'reasons.md § 規則 → 理由在哪（對照表） |'))),
            ('沒有對照表', mutated('reasons.md', RULE_MAP_HEAD, '## 別的標題')),
            ('理由檔的段落改名', mutated('docs/rationale.md', '### 共用規則 13：',
                                   '### 共用規則十三：')),
            ('理由檔不在', {k: v for k, v in files.items() if k not in RULE_MAP_OUTSIDE}),
        ]
        for name, copy in cases:
            if copy is None or not rule_map_problems(copy):
                bad.append('負向測試未擋：' + name)
    record('FAIL' if bad else 'OK', 'skill 規則對照表', '；'.join(bad) if bad else
           'reasons.md 對照表涵蓋入口與四個模式檔共 %d 個段落，右欄都指到存在的段落（含 '
           '`docs/rationale.md` 的共用規則段）；%d 個負向測試'
           '（只查涵蓋與指向，不判斷理由寫得對不對）' % (rows, len(cases)))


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
    global QUIET, STAGED, FULL
    QUIET, STAGED, FULL = quiet, staged, full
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
            value = globals()[name](*values)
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
             if allowed[step.when] and (FULL or step.tier == 'quick')]
    groups = {}
    for index, group, name, args in steps:
        if group != 'main':
            groups.setdefault(group or name, []).append((index, name, args))
    pooled = sorted(groups, key=lambda key: min(PLAN[index].slow or len(PLAN) for index, _name, _args in groups[key]))
    import run_tests  # tools/ 在 sys.path 上（本檔就在 tools/）
    paths, needs_uv = run_tests.discover(quick=not FULL)
    test_batches = run_tests.batches(paths) if FULL else [['tests.' + p.stem for p in paths]]
    pool = concurrent.futures.ProcessPoolExecutor(
        max_workers=jobs, mp_context=multiprocessing.get_context('spawn'))
    try:
        futures, test_futures = {}, []
        for number, key in enumerate(pooled):
            if number == 1:  # 最慢的一組先開跑，接著是測試（裡面最久的類別在最前面），再來其餘步驟
                test_futures = [pool.submit(_run_test_batch, batch) for batch in test_batches]
            futures[key] = pool.submit(_run_group, groups[key], str(pre), str(dest),
                                       str(tmp / ('step-%02d' % number)), seen, QUIET, STAGED, FULL)
        if not test_futures:
            test_futures = [pool.submit(_run_test_batch, batch) for batch in test_batches]
        errors = run_tests.registry_errors()

        def collect():
            parts = [part for future in test_futures for part in future.result()]
            report = run_tests.build_report(parts, errors, needs_uv, quick=not FULL)
            return subprocess.CompletedProcess(['run_tests.py'], 0 if report['passed'] else 1,
                                               json.dumps(report, ensure_ascii=False),
                                               '' if report['passed'] else ''.join(p[5] for p in parts))
        replayed, misread = {}, []
        for index, group, name, args in steps:
            if group == 'main':
                given = {'collect': collect, 'misread': lambda: misread}
                globals()[name](*(given[arg]() for arg in args))
                continue
            if index not in replayed:
                for got in futures[group or name].result():
                    replayed[got[0]] = got
            _index, found, text, read = replayed.pop(index)
            misread += ['%s 讀了 %s' % (name, rel) for rel in read]
            sys.stdout.write(text)
            results.extend(found)
        global FULL_COMPLETED
        FULL_COMPLETED = FULL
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
    if not FULL:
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
    global QUIET, STAGED, FULL, FULL_COMPLETED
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
    QUIET = args.quiet
    STAGED = args.staged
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

    FULL_COMPLETED = False
    inputs, env = full_inputs_digest(), environment_fingerprint()
    stamp_path = full_stamp_path()
    stamp = read_stamp(stamp_path) if stamp_path else None
    reason = '加了 --full' if args.full else why_full(stamp, inputs, env)
    FULL = reason is not None and not args.quick
    if FULL:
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
    if not FULL and reason:
        print('判定：未驗證——快速驗證 %d 項全部通過，但完整驗證需要卻沒跑（%s）' % (len(results), reason))
        return 1
    if FULL:
        if FULL_COMPLETED and stamp_path and inputs and inputs == full_inputs_digest():
            stamp_path.write_text(json.dumps({'inputs': inputs, 'env': env, 'at': datetime.datetime.now().astimezone()
                                              .strftime('%Y-%m-%d %H:%M %z')}, ensure_ascii=False), encoding='utf-8')
        print('判定：通過——部署包驗證 %d 項全部通過' % len(results))
        return 0
    print('判定：通過——快速驗證 %d 項全部通過；部署包測試沿用本機 %s 的完整驗證（輸入與環境相同）'
          % (len(results), stamp.get('at', '?')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
