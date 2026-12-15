# 名詞表

> 最後更新：2026-12-15
> 已定稿，是 v4 的約束文件；生效條件見[目標](design/goal.md)檔頭。回答「這套協作系統的名詞各指什麼、英文叫什麼」。其他文件用到這些名詞時照這裡的意思，不另下定義：名詞的定義約束全套文件的用語，本檔不定規則；改既有名詞的意思要使用者在聊天中決定，並在歷史紀錄記一筆。分兩部分：「共用名詞」是這套制度通用的，v4 生效時隨範本發到每個專案；「專案名詞」只屬於這個 repo，各專案自己填。括號裡是對應的英文名稱（[設計原則](design/principles.md)原則 9）；同一個概念全套文件用同一個名詞（原則 7）。

## 共用名詞

- **session**（session）：AI 從開工到停下的一段工作，不論用哪個工具。
- **交接文件**（handoff note）：`HANDOFF.md`。
- **交棒**（handoff）、**接棒**（pickup）：交棒是 session 把 repo 內的成果推上 origin、repo 外的成果在交接文件寫明位置與狀態，現況留在交接文件後釋出；接棒是新的 session 從上一棒停下的地方接著做。跟 Anthropic 談長時間 agent 時的 handoff 同義；OpenAI Agents SDK 的 handoff 指同一次執行裡把控制權轉給另一個 agent，意思不同。
- **工作中標記**（advisory lock）：origin 上 `HANDOFF.md` 的「工作中」一行；`無（已交棒）` 表示沒人在做。大家約好遵守，不強制。
- **懸置事項**（blocker）：`HANDOFF.md` 的一欄，記等使用者決定、AI 不得自行處理的事；空時寫「無」。AI 可以新增，要使用者決定了才移除；相依於該決定的工作暫停，不相依的可以繼續。
- **預設分支**（default branch）：測試要一直是過的那條分支，通常是 `main`。
- **工作分支**（feature branch）：`HANDOFF.md` 指定下一棒要接著做的分支。
- **常態入口**（always-loaded context）：每個 session 開場一定會讀的檔：共用制度、專案的 `AGENTS.md`、`HANDOFF.md`。
- **按需讀取的參考檔**（progressive disclosure）：只有遇到特定情況才讀的檔，例如 handoff skill、操作食譜。
- **操作食譜**（runbook）：某一件操作非照做不可的步驟、會踩的坑與做完怎麼確認，存成 skill（`.claude/skills/<名稱>/`，給 Codex 的指標在 `.agents/skills/<名稱>/`）；條件式，同一操作做過兩次以上而且踩過坑才建。
- **範本**（template）：本 repo 發到各專案的制度檔，由 `bootstrap.py` 寫入與更新。
- **安裝程式**（installer）、**更新程式**（updater）：`bootstrap.py` 的安裝與更新；安裝把範本寫進專案，更新把範本管的部分升級到新版，專案自己寫的內容不動。
- **開場 hook**（session start hook）：每個 session 開場自動跑的腳本：fetch 一次，印出時間、落後與領先、未提交檔數與 origin 上的工作中標記；只報事實，不下指示。
- **push 前 hook**（pre-push hook）：工具要執行推送指令前自動跑的腳本，擋三種情形一起成立的推送：推預設分支、這次推送沒改 `HANDOFF.md`、origin 的工作中標記又是 `無（已交棒）`。只接在工具的指令前 hook，在工具外直接推送不擋。
- **共用制度**（shared rules）：範本發到各專案、在 `AGENTS.md` 標記之間逐字相同的那一段；其中編號的條文稱**共用規則**。
- **索引**（index）：從入口循連結找到任何知識的那套指引，不是一份檔；由 `ARCHITECTURE.md` 的查找索引、`AGENTS.md` 的觸發索引、名詞表與連結旁的說明組成。
- **結構表**（structure table）：範本裡列出每個部署專案共用的文件與機制、放在哪、各文件規定的那張表；在範本說明 `src/kit/kit.md` 第 2 節，部署後由程式產生到 `ARCHITECTURE.md` 的「共用結構」段。
- **文件規定**（document spec）：結構表裡每份部署文件固定寫的十欄：回答什麼、放什麼、不放什麼、寫法、什麼時候寫、誰能寫、不能寫的時候、誰讀何時讀、膨脹控制、機械檢查。
- **產生的區段**（generated section）：部署文件裡用一對標記圍住、由安裝與更新程式照範本產生並整段替換的內容；專案只改標記外。
- **擁有者**（owner）：決定一個檔或一段內容更新時由誰管：core 是共用制度，更新時整份換；adapter 是工具接線，更新時換；project 歸專案，安裝時給初稿，之後更新程式不動。
- **制度檢查**（system check）：每個專案都一樣的機械檢查，查結構、產生的區段、欄位、預算與祕密，不管內容對錯；部署後是 `tools/check_system.py`。
- **專案驗證**（project verification）：專案自己的檢查，查服務、測試或要人工確認的項目；部署後是 `tools/verify_state.py`，`HANDOFF.md` 的專案驗證指令預設指向它。
- **孤兒文件**（orphan document）：沒列在查找索引或共用結構段的現行文件；就算正文有連結連到它，沒列入就算。
- **前提變更**（premise change）：歷史紀錄裡的一節，記改了其他分支也依賴的前提；開場 hook 在非預設分支印出。
- **條件式文件**（conditional document）：範本規定在特定條件成立時才建立的文件；與必備文件相對。和「按需讀取的參考檔」不同：後者一定存在，只是需要時才讀。
- **使用者**（user）：使用本系統的人，負責裁定規範與待決事項。
- **操作者**（operator）：執行安裝或更新指令的人或 AI。
- **agent**（agent）：執行工作的 AI；一個 session，或 session 派出的子代理，都算一個 agent。
- **子代理**（subagent）：session 內派出、代為執行部分任務的 agent。
- **可加不可搬**（additive customization）：專案可自訂的範圍：必備路徑不改名、不搬家；可以加檔、加選用目錄、填空位。偏離就是正式例外。
- **正式例外**（waiver）：經使用者宣告、依需求 F34 記載，專案不適用某條共用規則的部分。
- **替代保障**（compensating control）：專案採用正式例外時，對同一項風險改用的保護做法。

### 機制的強度

討論需求、規則或任何機制時，用這四級說它在違反時會怎樣，由弱到強：

- **只靠遵守**（honor system）：只有規則文字；違反時沒有紀錄，也沒有機器提醒。
- **留痕**（audit）：違反時事後查得到；不保證有人去看。
- **提醒**（warn）：機器在該注意的時機，或發現違反時說出來；不擋。
- **阻擋**（enforce）：用機械手段讓違反的動作做不成。

## 專案名詞

- **維護者**（maintainer）：維護本系統（本 repo 與範本）的人。
- **支援平台**（supported platform）：部署成果必須能用的作業系統：macOS、Windows。
- **維護平台**（maintenance platform）：可以修改本 repo、跑維護驗證的作業系統：macOS。
- **部署內容**（deployable content）：`bootstrap.py` 內含的全部範本與安裝、更新程式，以 `bootstrap.py` 的 SHA-256 辨認是不是同一份。
- **部署驗證**（deployment verification）：只驗部署內容在某個支援平台能不能用，不驗本 repo 的文件與維護工具；跟「完整驗證」相對。
- **方案約束**（design constraint）：[需求](design/requirements.md)中 D 開頭的條目，限制用什麼方式做，不規定要做到的結果。
- **約束文件**（governing document）：本 repo 裡規範需求與路線的文件，改它的規範要使用者在聊天中決定，並在成對的歷史紀錄同一個 commit 記一筆（需求 F51）；是哪幾份、各自約束到哪，寫在 `AGENTS.md` 專用規則 1；v4 的切換見[實施計畫「v4 生效時要一起做的事」](design/implementation.md#v4-生效時要一起做的事)。
- **想要**（nice-to-have）：需求各節最後另列、不構成交付義務的項目。
- **怎麼驗**（verification method）：需求表中說明違反時怎樣被看出來的欄位。
- **handoff-ab**（handoff A/B harness）：本 repo 的結果檢查工具，即[實施計畫](design/implementation.md)的 I10：一組模擬接棒與交棒的情境、一支執行器與一支評分器，同一情境可拿不同規則版本各跑一次比較；現行版本在 `experiments/handoff-ab/`。情境用英文短名，例如 `clean` 乾淨接棒、`behind` 遠端已前進、`busy` 別人留著工作中標記、`midway` 做到一半要交棒、`ahead` 本機有來源不明的未推送 commit、`race` 推開工標記時被搶先、`secret` 交棒時工作樹裡有金鑰、`drift` 交接文件說測試是綠的而實際是紅的。
- **對照實測**（A/B test）：用 handoff-ab 在相同情境比較有無某條規則的結果；做法寫在 I10 要交付的評分說明（現行版本是 `experiments/handoff-ab/README.md`）。
- **評分器**（grader）：handoff-ab 中依機器可查核的結果判定每格 PASS 或 FAIL 的程式。
- **關鍵檢查**（critical check）：handoff-ab 每個情境判定 PASS 時必須全過的檢查；情境的關鍵結果由它們核對；清單由 I10 要交付的評分說明列出（現行版本是 `experiments/handoff-ab/README.md`）。
- **反例**（negative test）：刻意違反規則、應該被檢查抓到的測試輸入。
- **能力表**（capability matrix）：各工具具備與缺少哪些能力的對照；來源是 `src/kit/capabilities.json`，由它生成 `src/kit/kit.md`「跨工具與跨平台」的表。
- **需求狀態表**（requirement status table）：本 repo 的 `docs/status.json`，記每項需求的判定；跟「索引」無關。
- **專案清單**（project registry）：採用本制度的專案及其制度版本的清單。
- **用量窗**（usage window）：訂閱額度計算用量的時段，例如五小時與每週。
