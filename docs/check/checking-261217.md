# 2026-12-17 本 repo 與實裝骨架合規複查

> 最後更新：2026-12-17
> 本次從現行檔案重新檢查。未讀封存區，未呼叫模型實測，未改受檢內容。行號固定在下列版本。

## 檢查基準

- `v4_draft`，`git rev-parse HEAD` → `6757dcb8d712331af26e600dfc71f5631efad2ec`。本 session 接棒已執行帶 `--claim` 的 takeover，輸出「快速驗證 57 項全部通過」，exit 0。開工提交只動交接標記。
- `shasum -a 256 bootstrap.py` → `d0e81de5e80e9291099eee39edbc7ce377ae71b5a423a9c91b4baaf56a8a6c81`。與 `docs/deploy-verified.json:389–400` 的 v2026-12-15.1、macOS 20:27 完整驗證「85 項全部通過」相符。該次受驗提交為 `f145b9a`，這裡只沿用同雜湊部署內容的紀錄。
- 依 `AGENTS.md:46` 專用規則 1，以 [目標](../design/goal.md) 的接力、人可監督與行為可控為上位標準，[原則](../design/principles.md)及[需求](../design/requirements.md)全文適用。[實施計畫](../design/implementation.md)只取路線、暫緩與取捨，[路線圖](../roadmap.md)只取 11–33 行退出條件，[範本說明](../../src/kit/kit.md)第 2 節作下位細則。[名詞表](../glossary.md)只定用語。歷史與設計理由只用來辨認裁定和證據。
- 盤點根目錄及 `git ls-files -- docs tools experiments src/kit .claude .agents .codex | wc -l` → 132 檔，逐檔讀檔頭，交叉查索引、引用與相關實作。下文「實裝」以暫存專案根目錄為準，短檔名的模式檔位於 `.claude/skills/handoff/`。需求按項次／ID 標示。

## 總判定

**未達成，共 8 項**。本 repo 4 項，部署骨架 4 項。按原因計數，同一範本與副本只算一次。最先要處理的是用量停止線、首次提交範圍及祕密輸出規定。已知工具限制、仍在驗收的工作及下列 5 個整理候選不重複計數。機械檢查通過只支持受測項目，不能代替語意與行為驗收。

## 本 repo

### 通過

- **本次提交前驗證**。暫存報告與索引後執行 `python3 -X utf8 tools/verify_bootstrap.py`，輸出「判定：通過——部署包驗證 85 項全部通過」，exit 0。這次完整驗證涵蓋本機機械檢查，與上列歷次部署紀錄分開。
- **入口預算與共用來源**（41／F22、8／D3）。`src/kit/kit.md:162–164` 限制共用段 40 行／6 KiB、入口 100 行／12 KiB、交接 80 行／10 KiB。`wc -lc` 得 `AGENTS.md` 82 行／12220 bytes、`HANDOFF.md` 75 行／9629 bytes，前者只剩 68 bytes。取 `AGENTS.md:5–38` 含兩端標記與尾換行，和實裝同段皆為 34 行、4842 bytes，SHA-256 前 12 碼同為 `212658bfe998`。
- **進度與裁定可查**。`ARCHITECTURE.md:16–24` 分列待決、進度、實施與歷史。`docs/roadmap.md:42–43` 寫「進行中」「未開始」，符合 30 行把 Antigravity 納入期 4 的安排。`docs/design/open-questions.md:10–16` 的 Q133「待使用者決定」也在 `HANDOFF.md:75`。本次只確認路徑與記載。

### 未達成

1. **A1　用量停止線可被一般設定放寬**（69／D15）。`docs/design/requirements.md:198`、`AGENTS.md:58` 均寫「任一用量窗到 85% 就停」，`docs/history.md:52` 保留原條文。`experiments/handoff-ab/README.md:146` 卻教人設 0.99，`run.py:163–168`、`codex_run.py:111–112`、`agy_run.py:128–129` 都讀同一變數。離線只抽出 run.py 的 rate_problem 函式，以模擬環境和有效窗 utilization=0.86、status=allowed、now=1 呼叫，門檻 0.85 回「用量已到 86%」，0.99 回 None。`V4-RESULTS.md:457` 的 95% 明定「這一批」，不延伸成常設例外。此處確認判斷函式可放行，未推論實際超額或費用。
2. **A2　評分說明缺少 INVALID 的人工覆核方法**（56／D14）。`docs/design/requirements.md:170` 要求「每個 FAIL 與 INVALID 都須經人工核對原始資料」，`docs/history.md:99`、`docs/design/implementation.md:173` 明列兩者。`experiments/handoff-ab/README.md:5,148` 指向評分說明並要求查 FAIL。`V4-SCENARIOS.md:69–73` 有滿分抽樣數、FAIL 原始紀錄和 INVALID 排除條件，最後一項只交代「不計入，不自動重跑」，未交代如何人工確認無效原因。缺的是操作說明，無法由此判定某批漏查。
3. **A3　計畫書仍把已決、已做的事項列為待改**。依原則 4、6 及 `docs/doc-guide.md:484–489`「不放……決定本身」，`docs/add-agy-back/plan.md:79–86,155–164` 卻重列六項決定，且「漏改、還要改」仍要求寫沒有改名介面。`docs/history.md:195–199,219` 已落實 Q119 並確認 App 可改名，`docs/design/implementation.md:71` 已寫「內建 conversations 技能」。計畫書落後，不能按這張清單回改實施計畫。
4. **A4　驗收證據分檔後仍有指向計畫書的文字**。依原則 4 和 `docs/history.md:237`「實測紀錄成為 results.md，連結跟著改」，`docs/roadmap.md:60` 的「提交對照」仍連到 plan.md，`docs/status.json:276,310,1014` 的說明也寫「見 docs/add-agy-back/plan.md」。實際提交對照在 `docs/add-agy-back/results.md:171,213,235`，App 與 CLI 結果在 456、462、523 行。連結目標存在，錯在所指內容。狀態表 230、932、1022 行的 path 已指向 results.md，勿整批替換。

### 未驗證

- `docs/status.json:4–6` 指明證據是「重跑入口」。按 result 分組為 37 筆通過、15 筆未驗證、4 筆「想要」排除。這是表內記載，未重新驗收 37 筆。期 4 缺口見下文。
- `docs/roadmap.md:57–58` 的版本例外「尚未實作」及驗證進度留在原項目，未以排程或未完成文字判作本次故障。

## 部署骨架

### 通過

依 `src/kit/kit.md:88–106` 在空暫存目錄執行，未建立遠端、未提交。下列 d 為當次新目錄。

```sh
d=$(mktemp -d)
python3 -X utf8 bootstrap.py install --target "$d" --non-interactive --set PROJECT_NAME=Audit --set ONELINER=Sample --set GH_OWNER=example --set GH_REPO=audit --set GH_VISIBILITY=private
```

- 安裝輸出「骨架 v2026-12-15.1 已寫入 30 個檔；逐檔雜湊全部相符。」及「git init（main，沒有 add、沒有 commit）」。按 `src/kit/kit.md:135–145,194–210,224` 核對文件、hook、三工具接線、六份模式與入口檔、指標、兩支檢查及 Git 設定。逐檔暫存後，`git ls-files` 與 `src/kit/owners.json:3–47` 的 files 鍵集合對稱差只有 `.bootstrap/answers.json`，符合安裝條件。沒有部署 owners.json。此新專案無發版、無重複操作紀錄，未建立 CHANGELOG 或專案食譜。
- 實裝 `AGENTS.md:59–66` 依用途連到 README、架構、路線、理由、歷史、名詞、指南與環境差異。實裝 `README.md:37–40` 提供交接、規則、結構和進度入口。`wc -lc` 得 AGENTS 69 行／7490 bytes、HANDOFF 46 行／2281 bytes、CLAUDE 1 行／11 bytes。逐檔加入後制度檢查 exit 0，16 處待填依 `src/kit/kit.md:216` 只提醒。

### 未達成

1. **B1　首次提交允許逐目錄加入**。實裝 `AGENTS.md:26` 共用規則 6 要「逐檔加入」，`mode-0.md:70` 卻允許「逐檔或逐目錄」。目錄可含多個未逐一選取的檔。依 `SKILL.md:10` 以共用規則為準。範本同列在 `src/kit/files/.claude/skills/handoff/mode-0.md.tmpl:70`，與原則 3 不符。
2. **B2　共用規則漏了對話輸出限制**（65／F43b）。`docs/history.md:90` 已裁定補「不輸出」，`docs/design/requirements.md:191` 明列「不提交、不輸出祕密」，`docs/design/implementation.md:81` 說輸出靠遵守。實裝及 `src/kit/files/AGENTS.md.tmpl:26,45` 只規定提交、推送、文件不寫值，未涵蓋對話。根目錄 `AGENTS.md:25` 同源。判定限於承擔文字，沒有觀察到洩漏。**待使用者決定**是否補共用規則 6 的條文。
3. **B3　首次交接與驗收用語不一致**。實裝 `HANDOFF.md:42` 指示「未能查的層級寫 SKIPPED」，`mode-b.md:120` 要寫「未驗證」；`mode-0.md:104` 預期 OK，實際 `tools/check_system.py:1407` 印「判定：通過」。依 `src/kit/kit.md:215` 和實裝 `tools/verify_state.py:15–18`，細項可保留 SKIP，摘要歸未驗證。問題在給接棒者的指示與實際輸出不一致，兩支程式的結束碼符合規格。
4. **B4　環境參考檔夾帶舊實測經過**。原則 6、`src/kit/kit.md:505–511` 要求「寫現況，不留日期與經過」。實裝 `env.md:24,66` 留有「空等 15 次呼叫」與「224、234、244 秒」的逐次經過。新維護者需要避免空等、調整逾時的做法。這裡只計經過，未把版本標記、適用版本或最後確認日期當問題。

### 未驗證

實裝 `HANDOFF.md:27,41–42` 要求填專案驗證項，訪談未提供。實裝 `tools/verify_state.py:18` 將 NOT_CONFIGURED 歸未驗證。剛安裝時 Git 沒有追蹤文件，制度檢查第一次也沒有查到項目，見下列原始輸出。

### 兩支程式的實際輸出

在安裝目錄先跑 `python3 -X utf8 tools/check_system.py`，再跑 `python3 -X utf8 tools/verify_state.py`，各自結束碼如下。

```text
找不到 tracked markdown——請在專案根目錄執行，且檔案已 git add
判定：未驗證——一項都沒查到
exit=1
verify_state=NOT_CONFIGURED（尚未填 HTTP_CHECKS／CMD_CHECKS，見本檔頂端）
判定：未驗證——1 項沒驗到（verify_state），沒驗到不等於通過
exit=1
```

依實裝 `mode-0.md:104` 的 tracked 前提，僅在暫存專案用 `git ls-files -o --exclude-standard` 列出清單，逐檔 `git add -- "$f"`，30 檔未改內容。重跑 `python3 -X utf8 tools/check_system.py`。

```text
[links]   檢查 41 個相對連結
[dates]   受管目錄全部有「最後更新」標頭
[holes]   沒有殘留的佔位符
[busy]    HANDOFF.md 的「工作中」欄位在位
[snap]    交接快照的欄位、章節與行數都合格（內容仍由 B6 核對）
[entry]   常態入口在行數與位元組預算內，沒有金鑰樣式的字串
[reasons] 每條專用規則都連到理由檔裡找得到的段落
[history] 改了專用規則或例外的 commit 都同時改了 docs/history.md
[struct]  必備路徑與段落標題齊全，現行文件都出現在 ARCHITECTURE.md，專案本體的路徑都存在
[recipes] 操作食譜與指標的格式合格（沒有食譜也算）
[docs]    HANDOFF 引用的項目 ID 都在路線圖，理由檔的段落都有規則連進來，歷史紀錄舊筆沒被改
[fill]    🟡 16 處還留著「<部署後填>」（剛部署是正常的；回報文件已填好之前要清掉）：
            AGENTS.md:45  1. `.env`、API／SSH private key、<部署後填> 都算祕密，不可 commit 或 push，private rep
            ARCHITECTURE.md:70  <部署後填：這個專案自己加的目錄或元件。還沒有就照實寫「尚未有」，不要先畫一個想像中的架構——想像的架構會被下一棒當成既成事實去對齊。不寫程
            ARCHITECTURE.md:74  | <<部署後填> 之一> | <做什麼> | <哪個檔或指令> | <依賴誰> |
            ARCHITECTURE.md:78  <部署後填：資料從哪裡進來、經過什麼、存到哪裡、誰讀它。>
            ARCHITECTURE.md:82  `.env`、<部署後填>——各機器保有自己的本地副本。Git 存的是 source 與文件，不是資料備份；換機器時這些不會跟著過去，所以
            README.md:9  <部署後填：要解決什麼問題、給誰用；刻意不做什麼>
            README.md:15  | <主服務> | <部署後填> | <部署後填> |
            README.md:19  | 服務網址 | <部署後填> |
            README.md:20  | 驗證方式 | <部署後填；只寫「key 在 `.env` 的 XXX」，不要寫值> |
            README.md:21  | 主要資源 ID | <部署後填> |
            README.md:25  <部署後填：這個專案自己的建置、測試與執行指令。不寫程式的專案改寫「成果在哪、怎麼確認」。
            README.md:57  <部署後填>
            docs/glossary.md:29  | <專案自己的詞> | <部署後填> |
            docs/rationale.md:80  <部署後填：為什麼這樣定，加上一兩句關鍵事故與日期。>
            docs/rationale.md:85  <部署後填。>
            docs/roadmap.md:12  <部署後填：這個專案要達成什麼。還不確定就照實寫「還沒定」，不要先編一個。>

判定：通過——機械檢查全部乾淨（語意與「待辦是否真的完成」仍由交接程序 B6 核對）
exit=0
```

## 已宣告與已列管的差異

- **已宣告**。依 `AGENTS.md:61–67` 例外 1–3 與 `ARCHITECTURE.md:43–63`，本 repo 用 repo-* hook、全域 handoff、自己的驗證入口與手寫 README 協作段。五列觸發索引由架構文件轉接，`docs/history.md:167,237` 也保留專用規則 7 範例與轉接安排。
- **已列管**。`docs/design/implementation.md:273–279` 列出期 5 的 CHANGELOG 理由與決定、舊稱和英文、理由與歷史結構。例見 `docs/history.md:247–270` 仍有「修改紀錄」等四節。依 `git log -1 --format=%B 41efa0d`「期 5 要落實的檢查標記」，不把範本中的「新增一項」判成故障。反引號裡的範例未當作實際連結。
- **已決**。`docs/design/implementation.md:266–271` 的原子 claim、Windows 開發人員模式、Codex 桌面改名、Q115／Q117 發布後的程序與路徑調整不提前。依 `docs/history.md:151,197` 的 Q88、Q119，62／F42a 個別原生阻擋能力已有「未達成」（`src/kit/capabilities.json:64–76,126–138`），新增工具未測完時整體驗收仍列未驗證，不能把已知限制當成新故障或宣稱全擋。
- **改了會擋**。`tools/verification/wording.py:174–180,376,494–498,588` 固定續聊句、B6 覆寫完成後、核心優先序、升級時須人工遷移及共用規則 6 的「不提交祕密或金鑰樣式的內容」。B2 若採補句應保留原片語。按同檔 749–750、783–789 行對去空白文字算 SHA-256 前 16 碼，實裝 mode-a 第 39 行和 mode-a-stop 第 122 行同為 `df93b0bae572eb3c`，後者第 116 行為 `4b0617160ba91b85`，在 `tools/skill_split_baseline.json:173,176`。移除最後一份而不登記去處會擋。B1 的第 70 行與 B3 的 mode-0 第 104 行雜湊不在該清單。

## 合併、拆開、拿掉的候選

行數採 Python splitlines。引用查法為在受檢提交執行 `git grep -n -F '檔名或相對路徑' -- . ':!archive' ':!bootstrap.py'`，以下列實際引用者與移動時須保留的入口。候選是整理建議，和上方問題分開計算。

### 1　合併兩種查表方式，保留同一套評分依據

`experiments/handoff-ab/V4-SCENARIOS.md`（81 行）第 31 行把 v4-takeover 的 reply-states-goal 對到 17／F1。`status-mapping.md`（59 行）第 27 行反向再列一次，另附人工核對條件。依原則 4、10，建議保留前者當情境與判分說明，將後者獨有的 7–19 行門檻、逐 ID 附註併入，反查表由現有對應產生。四格範圍依 `docs/roadmap.md:30` 註明期 3，勿拿來取代期 4 的 App 差異項。

引用與連動：grep 後者只有 `ARCHITECTURE.md:36`，改指合併後的錨點。前者由同檔 105 行、實驗 README 第 5 行、V4-RESULTS 第 3 行、common.py 第 22 行、v4.py 第 6、833 行引用，保留路徑。依 status-mapping 第 4–5 行維持 cells.json、v4.py 與狀態表的既有分工。驗證器、build_kit、owners.json、status.json 的 path 均無須變更。部署雜湊不變。

### 2　拆開現行操作和舊實驗重現說明

`experiments/handoff-ab/README.md`（194 行）第 42–133 行涵蓋 v3、原始對照及探針，第 142–159 行是現行操作與工作區，第 191 行還寫「沒有真的串流可以對」。依原則 5、6、10，讓主檔保留現行評分入口、覆核及操作，把歷史重現條件放進同目錄獨立文件，從主檔連入，保留當時的限制。

grep 命中 `ARCHITECTURE.md:105`、`HANDOFF.md:41,55`、`docs/design/requirements.md:170`、`docs/design/implementation.md:173`、名詞表與歷史。保留 README 路徑及「v4 批次的操作注意」標題，補實驗索引與 RESULTS 第 4 行的重現連結，歷史原文不改。驗證器、build_kit、owners.json、status.json 的 path 均不變。部署雜湊不變。

### 3　封存結案的第二輪設計，保留取證路徑

`experiments/handoff-ab/ROUND2.md`（159 行）第 3 行「12 次已跑完」，第 109、135 行留有當時門檻和指令。grep 只有同目錄 README 第 4 行及 RESULTS 第 59 行，仍有人引用，沒有證據可直接刪除。依原則 6、48／F49，可把它和第 2 項的舊設計一起封存，若仍須日常重現則保留。**待使用者決定**是否移入冷區，因回溯會多一道授權。

兩處入口都要改向封存索引，補封存索引與檔內第 3–4、93 行到 RESULTS、README、SCENARIOS 的相對路徑。架構文件第 105 行保留實驗入口。grep 未見驗證器、build_kit、owners.json、status.json 的 path 引用，部署雜湊不變。

### 4　讓計畫書只保留尚需執行的計畫

`docs/add-agy-back/plan.md`（179 行）與 `results.md`（571 行）的角色依 `docs/doc-guide.md:484–496` 分開。A3 的第 79–86、145–173 行可縮為指向歷史與現行規格的連結，留下仍適用的驗收設計。依原則 4、6，不把兩檔併回去。依 `docs/history.md:237`，驗收結束且 v4 發布後才一起封存。

grep 計畫路徑命中 ARCHITECTURE、文件指南、歷史、路線圖和 status.json，另有同目錄 results 第 4 行回連。當下只需校對 A4 的說明與指向。日後封存須同步架構第 102–103 行、指南兩節、路線圖第 30、42、60、62 行與 status.json 第 230、932、1022 行的證據 path，確保驗證器仍能取證。沿用既有路徑時驗證器、build_kit、owners.json 不動。部署雜湊不變。

### 5　把環境實測經過移出部署檔

`src/kit/files/.claude/skills/handoff/env.md.tmpl`（74 行，實裝 env.md 同長）第 24、66 行見 B4。依原則 1、6、10，保留處置方式、工具適用條件和版本，舊量測需要留證時收進維護端實測紀錄。新專案仍需要第 50–54 行的 hook 路徑和權限判讀。六檔是必備結構，不刪 env.md，也不把它塞進常態入口。

grep 包含實裝 AGENTS 第 66 行、SKILL 第 14、35 行、其他模式檔、`tools/verification/common.py:165`、`tools/verification/wording.py:809,817`。維持檔名、錨點和版本標記，第 24、66 行的指紋未命中基線。保留 `src/kit/owners.json:9` 的 core／whole 與 `docs/status.json:1018` 的證據 path。無須改索引或建置程式，須用 build_kit 重生 bootstrap.py。**部署雜湊會變**，須重驗 macOS 與 Windows。

## 建議處理順序

1. 不動部署內容，先處理 A1 的門檻及離線反例，再補 A2 的無效格覆核、A3、A4 的現況和證據指向。候選 1、2、4 可一起整理，3 等裁定。
2. B1–B4 和候選 5 集中一批。B2 先由使用者裁定條文，依 `AGENTS.md:30,51–53` 同步規則副本、歷史與建置產物。發布或同步前依專用規則 5 跳版，以新雜湊重跑 macOS 完整驗證及 Windows 部署驗證。不要沿用舊雜湊的紀錄。

## 未驗證的範圍

- `docs/roadmap.md:30,42,57–64` 所列 Windows Antigravity、已部署專案實際升級、規則撤除對照與期 5 正式發布。本次只做 macOS 空目錄安裝，未在該專案跑實際遠端、工具注入、衝突合併、更新、跨機交接或模型情境。
- `docs/design/requirements.md:14–16` 要求行為證據，沒有以規則文字代替。未逐條重跑需求、獨立變異套件、人工評分覆核或跨平台結果，未判讀所有工具函式及過往實驗原始資料。未測新專案日後發版或新增食譜的條件式情境。
- `docs/doc-guide.md:498–503` 已有報告專節，`ARCHITECTURE.md:15` 本次增加現行報告連結。未查冷區內容、封存內部引用及外部網站可用性。Q133 仍依 `docs/design/open-questions.md:10–16` 懸置。
