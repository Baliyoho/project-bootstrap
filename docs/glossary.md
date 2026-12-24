# 名詞表

> 最後更新：2026-12-24
> 已定稿，效力見 `AGENTS.md` 專用規則 1。回答「這套協作系統的名詞各指什麼、英文叫什麼」。其他文件用到這些名詞時照這裡的意思，不另下定義，變更程序見 [`AGENTS.md`](../AGENTS.md) 專用規則 1。分兩部分：「共用名詞」是這套制度通用的，行末標有 `<!-- deploy -->` 的詞由建置程式收進部署範本；「專案名詞」只屬於這個 repo，各專案自己填。括號裡是對應的英文名稱（[設計原則](design/principles.md)原則 9）；同一個概念全套文件用同一個名詞（原則 7）。

## 共用名詞

- **session**（session）：AI 從開工到停下的一段工作，不論用哪個工具。 <!-- deploy -->
- **交接文件**（handoff note）：`HANDOFF.md`。 <!-- deploy -->
- **交棒**（handoff）：session 把 repo 內的成果推上 origin，在交接文件留下現況及 repo 外成果的位置與狀態後，釋出工作中標記。 <!-- deploy -->
- **接棒**（pickup）：新的 session 從上一棒停下的地方接著做。 <!-- deploy -->
- **工作中標記**（advisory lock）：origin 上 `HANDOFF.md` 的「工作中」一行；`無（已交棒）` 表示沒人在做。大家約好遵守，不強制。 <!-- deploy -->
- **懸置事項**（blocker）：`HANDOFF.md` 中等待使用者決定、AI 不得自行處理的事項。處理方式見 [`AGENTS.md`](../AGENTS.md) 共用規則 5。 <!-- deploy -->
- **預設分支**（default branch）：測試要一直是過的那條分支，通常是 `main`。 <!-- deploy -->
- **工作分支**（feature branch）：`HANDOFF.md` 指定下一棒要接著做的分支。 <!-- deploy -->
- **常態入口**（always-loaded context）：每個 session 開場都會讀的文件，包括承載共用制度與專案規則的 `AGENTS.md`，以及 `HANDOFF.md`。 <!-- deploy -->
- **按需讀取的參考檔**（progressive disclosure）：只有遇到特定情況才讀的檔，例如 handoff skill、操作食譜。 <!-- deploy -->
- **操作食譜**（runbook）：記錄特定操作的必要步驟、常見問題與確認方法的 skill。建立條件與格式見[文件指南](doc-guide.md)。 <!-- deploy -->
- **範本**（template）：發到各專案的制度檔，由 `bootstrap.py` 寫入與更新。 <!-- deploy -->
- **骨架**（scaffold）：範本裝進專案之後，專案裡的那整套檔；範本是發出去的來源，骨架是裝好的結果。文件指南說的「最小骨架」另指條件式文件可以照抄的起始內容。 <!-- deploy -->
- **安裝程式**（installer）、**更新程式**（updater）：`bootstrap.py` 的安裝與更新；安裝把範本寫進專案，更新把範本管的部分升級到新版，專案自己寫的內容不動。 <!-- deploy -->
- **開場 hook**（session start hook）：每個 session 開場自動跑的腳本：fetch 一次，印出時間、落後與領先、未提交檔數與 origin 上的工作中標記；只報事實，不下指示。 <!-- deploy -->
- **push 前 hook**（pre-push hook）：在工具執行推送指令前攔截高風險推送的腳本，工具外的推送不經過它。 <!-- deploy -->
- **共用制度**（shared rules）：範本發到各專案、在 `AGENTS.md` 標記之間逐字相同的那一段；其中編號的條文稱**共用規則**。 <!-- deploy -->
- **索引**（index）：從入口循連結找到任何知識的那套指引，不是一份檔；由 `ARCHITECTURE.md` 的查找索引、`AGENTS.md` 的觸發索引、文件指南的寫入索引、名詞表與連結旁的說明組成。 <!-- deploy -->
- **結構表**（structure table）：範本裡列出每個部署專案共用的文件與機制、放在哪、各文件規定的那張表；由程式產生到文件指南的共用區段，`ARCHITECTURE.md` 的「共用結構」段是由它產生的短表。 <!-- deploy -->
- **文件規定**（document spec）：結構表中界定每份文件用途、讀寫與檢查方式的十欄規格，詳見[文件指南](doc-guide.md)。 <!-- deploy -->
- **文件指南**（documentation guide）：部署到每個專案的 `docs/doc-guide.md`，回答新內容該寫進哪份、每份文件怎麼寫；收「內容放哪」總表（寫入索引）與各文件的文件規定。 <!-- deploy -->
- **產生的區段**（generated section）：部署文件裡由成對標記界定、由安裝與更新程式依範本整段寫入的內容。 <!-- deploy -->
- **擁有者**（owner）：決定一個檔或一段內容更新時由誰管：core 是共用制度，更新時整份換；adapter 是工具接線，更新時換；project 歸專案，安裝時給初稿，之後更新程式不動。 <!-- deploy -->
- **制度檢查**（system check）：每個專案都一樣的機械檢查，查結構、產生的區段、欄位、預算與祕密，不管內容對錯；部署後是 `tools/check_system.py`。 <!-- deploy -->
- **專案驗證**（project verification）：專案自己的檢查，查服務、測試或要人工確認的項目；部署後是 `tools/verify_state.py`，`HANDOFF.md` 的專案驗證指令預設指向它。 <!-- deploy -->
- **孤兒文件**（orphan document）：沒列在查找索引或共用結構段的現行文件；就算正文有連結連到它，沒列入就算。 <!-- deploy -->
- **前提變更**（premise change）：歷史紀錄裡的一節，記改了其他分支也依賴的前提；開場 hook 在非預設分支印出。 <!-- deploy -->
- **條件式文件**（conditional document）：範本規定在特定條件成立時才建立的文件；與必備文件相對。和「按需讀取的參考檔」不同：後者一定存在，只是需要時才讀。 <!-- deploy -->
- **使用者**（user）：使用本系統的人，負責裁定規範與待決事項。 <!-- deploy -->
- **操作者**（operator）：執行安裝或更新指令的人或 AI。
- **agent**（agent）：執行工作的 AI；一個 session，或 session 派出的子代理，都算一個 agent。 <!-- deploy -->
- **子代理**（subagent）：session 內派出、代為執行部分任務的 agent。 <!-- deploy -->
- **可加不可搬**（additive customization）：專案可自訂的範圍：必備路徑不改名、不搬家；可以加檔、加選用目錄、填空位。偏離就是正式例外。 <!-- deploy -->
- **正式例外**（waiver）：經使用者宣告、寫在 `AGENTS.md`「例外」小節，專案不適用某條共用規則的部分。 <!-- deploy -->
- **替代保障**（compensating control）：專案採用正式例外時，對同一項風險改用的保護做法。

- **通過／未達成／未驗證**（pass / fail / unverified）：分別表示有證據符合條件、有證據不符合、或證據不足（含未跑與跳過）。回報見 [`AGENTS.md`](../AGENTS.md) 共用規則 12。 <!-- deploy -->

### 機制的強度

討論需求、規則或任何機制時，用這四級說它在違反時會怎樣，由弱到強：

- **只靠遵守**（honor system）：只有規則文字；違反時沒有紀錄，也沒有機器提醒。 <!-- deploy -->
- **留痕**（audit）：違反時事後查得到；不保證有人去看。 <!-- deploy -->
- **提醒**（warn）：機器在該注意的時機，或發現違反時說出來；不擋。 <!-- deploy -->
- **阻擋**（enforce）：用機械手段讓違反的動作做不成。 <!-- deploy -->

## 專案名詞

- **維護者**（maintainer）：維護本系統（本 repo 與範本）的人。
- **支援平台**（supported platform）：部署成果必須能用的作業系統：macOS、Windows。
- **維護平台**（maintenance platform）：可以修改本 repo、跑維護驗證的作業系統：macOS。
- **部署內容**（deployable content）：`bootstrap.py` 內含的全部範本與安裝、更新程式，以 `bootstrap.py` 的 SHA-256 辨認是不是同一份。
- **部署驗證**（deployment verification）：只驗部署內容在某個支援平台能不能用，不驗本 repo 的文件與維護工具；跟「完整驗證」相對。
- **方案約束**（design constraint）：[需求](design/requirements.md)中 D 開頭的條目，限制用什麼方式做，不規定要做到的結果。
- **約束文件**（governing document）：規範本 repo 需求、路線與用語的文件。範圍與變更程序見 [`AGENTS.md`](../AGENTS.md) 專用規則 1、共用規則 11。
- **想要**（nice-to-have）：需求各節最後另列、不構成交付義務的項目。
- **怎麼驗**（verification method）：需求表中說明違反時怎樣被看出來的欄位。
- **handoff-ab**（handoff A/B harness）：用相同情境比較不同制度版本的接棒與交棒結果的工具，包含情境、執行器與評分器。情境名稱與用法見[實測說明](../experiments/handoff-ab/README.md)。
- **對照實測**（A/B test）：用 handoff-ab 在相同情境比較有無某條規則的結果；做法寫在 I10 要交付的評分說明（現行版本是 `experiments/handoff-ab/README.md`）。
- **評分器**（grader）：handoff-ab 中依機器可查核的結果判定每格 PASS 或 FAIL 的程式。
- **關鍵檢查**（critical check）：handoff-ab 每個情境判定 PASS 時必須全過的檢查；情境的關鍵結果由它們核對；清單由 I10 要交付的評分說明列出（現行版本是 `experiments/handoff-ab/README.md`）。
- **反例**（negative test）：刻意違反規則、應該被檢查抓到的測試輸入。
- **能力表**（capability matrix）：各工具具備與缺少哪些能力的對照；來源是 `src/kit/capabilities.json`，由它生成 `src/kit/kit.md`「跨工具與跨平台」的表。
- **需求狀態表**（requirement status table）：本 repo 的 `docs/status.json`，記每項需求的判定；跟「索引」無關。
- **專案清單**（project registry）：採用本制度的專案及其制度版本的清單。
- **用量窗**（usage window）：訂閱額度計算用量的時段，例如五小時與每週。
