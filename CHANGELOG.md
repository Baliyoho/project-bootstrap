# 範本變更紀錄

> 最後更新：2027-01-02
> 新的在上面。每一條只寫範本改了什麼、已部署專案要做什麼。為什麼改：現行理由在 [docs/rationale.md](docs/rationale.md)，決定與被取代的理由在 [docs/history.md](docs/history.md)；2026-12-08 以前寫在本檔的理由與決定，整理在歷史紀錄的「整合時移出的內容」，原文用 `git show 1b3bb8a:CHANGELOG.md` 看。目前版本在 [src/kit/kit.md](src/kit/kit.md) 開頭的「版本」行；發布新一版時，把舊的版本行改寫成「前一版」移到本檔最上面。

## 未發布

- 交棒時「交棒者」那一行沒寫這一棒的工具名（Claude、Codex、Antigravity），`handoff` 會停下，加 `--unchanged` 也跳不過：Antigravity CLI 被「沒更新就停下」擋住後，直接加 `--unchanged` 交棒，過時的內容照樣留給下一棒。已經給的 `--edit` 會留著，重跑時只要補那一條。
- 已部署專案：升級時自動更新，不用設定。

## 2027-01-02（`v2027-01-02`，2027-01-02 發布）

- Codex 與 Antigravity 說「接棒」時，也由 hook 在模型開始前接好：換分支、快轉、驗證、推開工標記，模型只寫回報，交棒步驟一起給。交棒不變。hook 沒跑時，模型照舊自己跑 `takeover`。
- 已部署專案：Codex 多一支 hook，要在每個專案、每台機器審核一次（互動 CLI 打 `/hooks`，或桌面 App 的 Hooks 設定）；沒審核前只有這一支不跑，原本兩支不受影響。Antigravity 不用設定。`.agents/hooks.json` 自己改過的，照 `.bootstrap-new` 手動併。
- `.bootstrap/handoff.py` 自己固定用 UTF-8 讀寫，不必靠指令帶 `-X utf8`：以前在 Windows 少帶時，印出的中文照系統編碼，Codex 讀到的是亂碼，接棒後要多讀一次 `HANDOFF.md`。寫進檔案與 origin 的內容本來就沒壞。
- 交棒時 `HANDOFF.md` 如果跟接棒時一模一樣（程式自己改的行不算），`handoff` 會停下、不解除標記：以前漏了 `--edit` 也照樣交棒，過時的內容留給下一棒。逐欄核對過、真的沒有要改的，加 `--unchanged`。自己改檔或中途已提交過更新的，不受影響。
- 升級時認得 `2026-12-18.1` 起發布的 `.agents/hooks.json`，沒改過的直接換成新版；以前漏登記，會當成專案自己改過，只另存 `.bootstrap-new`，Antigravity 的接棒 hook 裝不上。
- Claude Code 說「……，然後交棒」也會印交棒步驟；以前認不得「然後」。
- 已部署專案：升級時自動更新，不用設定。

## 2027-01-01.1（`v2027-01-01.1`，2027-01-02 發布）

- Claude Code 說「接棒」時，桌面 App 裡改成一次回話、只寫回報：以前回報寫在改名工具前面，對話紀錄多半只剩約 100 字的摘要。session 名改在使用者交代工作後，跟第一、二次工具呼叫一起設；在那之前 App 顯示半形名稱（`正 …|`），手機是預設代號。交棒不變。
- `AGENTS.md` 共用規則 14 寫明接棒指令要用 Python 跑，`--claim` 後面接「機器 ／ 工具 ／ session 名」：實測 Codex 與 Antigravity 第一次都漏了後面的身分，被退回再跑一次。
- 沒有接棒 hook 的工具（Codex、Antigravity）接棒後，`takeover` 也印出填好身分的中途提交指令：以前只印交棒步驟，Antigravity 中途提交會自己 `git push`，跳過制度檢查。
- 已部署專案：升級時自動更新，不用設定；`AGENTS.md` 會多 46 位元組。

## 2027-01-01（`v2027-01-01`，2027-01-01 發布）

### 2027-01-01

- 交棒時少因為 `HANDOFF.md` 太大而退回重來。Claude Code 說「交棒」時，hook 會講明至少要刪多少，快滿時另列較大的行各佔幾個位元組；叫模型寫到 9,000 位元組、75 行以內，超過 9,840 位元組或 80 行才退回（退回的界線沒變）。退回時也會列出較大的行，並說一次刪到哪裡。
- 交棒時先查交接檔與提交內容，過了才跑專案的 `tools/verify_state.py`：交接檔有問題時，不必等測試跑完才知道。
- 接棒回報的上限從 800 字改成 400 字，細節連到 `HANDOFF.md`。
- 交棒跑專案的 `tools/verify_state.py` 時也帶環境變數 `VERIFY_STATE_REUSE`（以前只有接棒帶）：專案自己加了沿用的，程式沒改就不重跑測試，沿用哪一次會寫進 `HANDOFF.md`。沒加的專案照樣完整跑。
- 制度檢查查歷史紀錄舊筆時改成一次讀完，不再每個 commit 各叫兩次 git：歷史長的專案，接棒、提交、交棒各少等 1–5 秒。查什麼、怎麼判不變。
- 已部署專案：升級時自動更新，不用設定。Codex、Antigravity 照 `takeover` 印的步驟交棒，一樣改成新的目標，但交棒前看不到每行大小。自己加了沿用的專案，把該檔與 `AGENTS.md` 裡「交棒一律完整跑」的說明一起改掉。

## 2026-12-31（`v2026-12-31`，2026-12-31 發布）

- 接棒與交棒改成一次做完。Claude Code：說「接棒」，hook 先換分支、快轉、跑驗證、推開工標記，模型只寫回報；說「交棒」，hook 先查好狀態並附上步驟，還沒推上 origin 就不讓改成 `↗`。新增必備檔 `.bootstrap/hooks/handoff-turn.sh`、`.bootstrap/handoff_turn.py`，`.claude/settings.json` 多三組接線。跟接棒、交棒無關的訊息，hook 不輸出任何字。
- Codex、Antigravity 沒有這支 hook：接棒第一個指令就跑 `.bootstrap/handoff.py takeover --claim …`，它會印交棒步驟，正常交棒不必再讀程序檔。
- `.bootstrap/handoff.py`：`takeover --claim` 在不會弄丟東西時自己換到「工作分支」、離開已併進預設分支的分支、快轉到 origin。剛開的分支要先寫進 `HANDOFF.md` 的「工作分支」才會留著。`handoff --edit` 可以一起給 `HANDOFF.md` 的改法，有一條對不上就整批不套用；超過 80 行先擋下，不必等測試跑完。
- 測試很久的專案可以讓 `tools/verify_state.py` 在接棒時沿用上次的完整結果（環境變數 `VERIFY_STATE_REUSE`，寫法見該檔檔頭）；預設不沿用。
- 共用規則 14 改成上面的流程；共用規則 2 拿掉「在工作分支上做」那半句，由交接程式做。
- 已部署專案：升級時自動更新，不用設定。自己接過 `handoff-turn.sh` 的專案要先拿掉那幾組接線，否則更新程式會停下來請人比對。

## 2026-12-24.1（`v2026-12-24.1`，2026-12-26 發布）

### 2026-12-24

- handoff skill `mode-b.md`：交棒時「這段內容寫進哪一份」改指文件指南的「內容放哪」，以前指到 `ARCHITECTURE.md` 一段沒有答案的地方；B6 不再附整份 `HANDOFF.md` 範例，改成照專案現有欄位逐欄改，只留容易寫錯的幾欄。
- handoff skill `mode-0.md`：Codex CLI 的驗收改問有沒有 `[facts]` 開頭的行；以前寫的是 hook 已經不印的 `[git-check]`，照做會把正常的 hook 判成沒接上。
- 開場 hook：`python3` 是找得到卻不能執行的別名時，不再偶爾多印一行 Broken pipe；印出的事實不變。
- 部署版名詞表加「骨架」；制度檢查報 `HANDOFF.md` 缺章節時，改指到文件指南。以上在已部署專案升級時自動更新，不用設定。

## 2026-12-24（`v2026-12-24`，2026-12-24 發布）

### 2026-12-23

- `.bootstrap/handoff.py`：同一個資料夾有另一個 session 正在接棒、提交或交棒時，後來的那支停下、什麼都不改，等前一支跑完再重跑。以前兩邊剛好同時接棒，偶爾會把空的 `HANDOFF.md` 推上 origin，或兩邊都沒接成。只讀的接棒不受影響；程式中途被關掉也不會留下要清的東西。已部署專案升級時自動更新，不用設定。
- 新增條件式文件 `docs/decisions.md`：放現在有效、又不屬於規則、分期、名詞等已有固定位置的決策；理由寫在 `docs/rationale.md` 的「決策的理由」一節，經過仍在 `docs/history.md`。範本不部署這份檔，有這類決策的專案照文件指南的最小骨架自己建；沒有就不用做事。
- 文件指南補上 `docs/check/` 的規定，以及 `docs/decisions.md`、`CHANGELOG.md` 的最小骨架。`docs/history.md` 檔頭加一行，提醒現在有效的要看哪裡。
- 制度檢查：條件式文件存在時查段落標題；`docs/decisions.md` 每則要有決定、適用範圍、為什麼、出處四欄，理由連結要指得到段落；理由檔的段落由規則或決策連進來都算。沒有這份檔的專案檢查結果不變。
- 文件指南拿掉改範本時留下的備註，規定不變；更正一句：`docs/check/` 的報告有沒有列進查找索引，制度檢查不擋，只靠遵守。`ARCHITECTURE.md` 的共用結構短表不再出現「見下」與通則編號。
- 部署版名詞表補上部署文件用到、原本查不到的共用名詞。以上各區段與檢查程式在已部署專案升級時自動更新。

## 2026-12-23（`v2026-12-23`，2026-12-23 發布）

### 2026-12-23

- AI push 提醒多擋一種：origin 的「工作中」是 `無（已交棒）`、整批提交又都沒有開工標記，改了 `HANDOFF.md` 的別處也擋。其中一個提交寫過開工標記就不擋。模式 0 的回報步驟補一句：第一次發布後再推送要先寫開工標記。已部署專案升級時自動更新，接線不變。
- handoff skill 精簡：`mode-a-stop.md` 不再寫 hook 會認工具、亮紅黃燈；Antigravity 桌面 App 的提醒只留在入口 `SKILL.md`；`mode-b.md` 的改名細則只留共用規則 15 沒講到的情況。規則不變，已部署專案升級時自動更新。
- 全域 handoff skill 改成裝兩份：Claude Code 在 `~/.claude/skills/handoff/`，Codex 與 Antigravity 共用 `~/.agents/skills/handoff/`。每台機器裝好新位置後，移走 `~/.codex/skills/handoff/` 與 `~/.gemini/config/skills/handoff/`，否則可能讀到舊版。

## 2026-12-22（`v2026-12-22`，2026-12-23 發布）

### 2026-12-22

- `bootstrap.py update` 換掉共用檔、`check_system.py` 程式區或產生的區段之前，列出跟上次寫入不同的檔；上次寫入的雜湊記在 `.bootstrap/answers.json` 的 `written`。舊版裝的專案第一次更新沒有紀錄，會列成「看不出有沒有就地改過」，先看過預演再加 `--write`。
- `.bootstrap/handoff.py` 的 `commit` 與 `handoff`：指定的檔找不到就停，什麼都不提交；以前會略過打錯的檔名、照樣提交並推送其餘的檔。
- AI push 提醒不再叫人在指令前面設 `HANDOFF_HOOK=off`（無效），改成停下來問使用者；攔截條件不變。
- 制度檢查認得連結裡的 `%20` 等百分號編碼，不再誤報死連結。
- 新專案建制自動從 GitHub 下載最新正式版並核對 SHA-256。更新各工具的全域 handoff skill 即可使用，既有專案不必重裝。

## 2026-12-18.4（`v2026-12-18.4`，2026-12-22 發布）

### 2026-12-22

- 共用規則 13 與 `mode-b.md` 的只讀交棒條件，把「工作分支」更正為工作分支上的「工作中」，意思不變。
- AI push 提醒不再擋只在提交訊息裡提到 `git push` 的單純 commit；`git commit -a`、`git add -A` 會帶進改過的 `HANDOFF.md` 時也放行。已部署專案升級時自動更新，無需調整設定。

### 2026-12-19

- 共用規則 13、15 增加只讀交棒。同步後，使用者要求交棒且符合只讀條件時只改標題，保留原次數。
- AI push 提醒（`.bootstrap/hooks/pre-push-handoff.sh`）補上「同一條指令先 `git commit` 再 `git push`」的漏擋：hook 跑的當下 commit 還不存在，舊版一律判成沒有要推的而放行，macOS 上 Claude Code 與 Antigravity 實測都是這樣推的。現在指令裡有 `git commit` 時，`HANDOFF.md` 已 staged 或指令裡寫了 `HANDOFF.md` 才放行，其餘照原條件擋；單獨的 `git push` 行為不變。已部署專案升級時自動更新這支 hook，無需調整設定。

## 2026-12-18.3

### 2026-12-19

開場 hook（`.bootstrap/hooks/git-freshness.sh`）的 fetch 撞到 `.lock`（`cannot lock ref` 等，多半是 IDE 背景 fetch 同時在跑或殘留）時，等 2 秒重試一次；仍失敗時「fetch origin 失敗」那一行附上 git 的第一行錯誤與是否重試過，不自動刪 `.lock`。handoff skill 的 `env.md`「Windows」一節補上撞鎖的排查與關閉背景 fetch 的做法。已部署專案升級時自動更新這兩個檔，無需調整設定。

## 2026-12-18.2（未發布，內容併入 2026-12-18.3）

### 2026-12-19

修正 `.bootstrap/handoff.py` 的 `handoff` 子命令：寫入「交棒提交的驗證」後二次 `stage()` 改傳原本的 `files`（原寫 `stage([str(path)])` 導致交棒順便提交其他檔案時被「staged 裡有沒指定的檔」擋下），並修正 `tools/verify_state.py` 未印「判定：」時的雙層括號。已部署專案升級時自動更新 `.bootstrap/handoff.py`，無需調整設定。

## 2026-12-18.1（`v2026-12-18.1`，2026-12-18 發布）

### 2026-12-18

handoff skill 的 `mode-a.md`（A5）與 `mode-b.md`（B9）回報模板改為 Markdown 條列（`session：` 獨立成段），避免在標準 Markdown UI 因單換行折疊而黏成一段。已部署專案升級時自動更新 skill，無需調整設定。

`README.md` 協作方式區段補上常用說法表（建制／接棒／交棒／自檢／覆核）。已部署專案升級時自動更新協作方式區段，無需調整設定。

共用的 hook 與 skill 內容搬到工具中立的 `.bootstrap/`（Q117、Q138）：`.bootstrap/hooks/` 放四支腳本（開場、push 前、Antigravity 轉接、Codex Windows 啟動器），`.bootstrap/handoff/` 放交接程序六個檔，`.bootstrap/self-check/` 放自檢程序與報告範本。`.claude/skills/handoff/SKILL.md`、`.claude/skills/self-check/SKILL.md` 改成指標，跟 `.agents/skills/` 的指標一樣。`tools/check_system.py` 留在原位。已部署專案升級時（`bootstrap.py update` 或 `sync_project.py`）補上新位置、接線換成新路徑；舊位置的檔內容是發布過的版本就刪，改過的留著並列 `MIGRATE`，請人工比對後處理。Codex 接線改過，升級後要重新審核 hook。

新增交接程式 `.bootstrap/handoff.py`（Q115）：`takeover` 接棒（印 git 狀態與 origin 的 `HANDOFF.md`、跑 `tools/verify_state.py` 與 `tools/check_system.py`，加 `--claim` 寫開工標記）、`commit` 中途提交（核對標記、逐檔 stage、`check_system.py --staged` 通過才提交推送）、`handoff` 交棒（改回已交棒、填交接時間、把驗證結果寫進 `HANDOFF.md`、驗證後提交推送）。handoff skill 的正常接棒步驟只留在 `mode-a.md`，交棒的機械步驟改成跑這支程式，判斷的部分不變。已部署專案升級時自動補上這支程式；之後接棒、交棒照新版 skill 跑它。

## 2026-12-18（v4 正式發布，`v2026-12-18`）

為期 5 發布與同步已部署專案跳版（`AGENTS.md` 專用規則 5），涵蓋 2026-12-15.1 之後至 2026-12-18 的累積改動。

### 2026-12-18

`sync_project.py` 與 `bootstrap.py update` 升級時若專案缺少 `docs/doc-guide.md`，依範本自動建立初稿（填入當日日期）；既有專案升級後只需在「專案文件」補填專案自建文件即可。

`tools/check_system.py` 支援路線圖「## 項目」下多張子表（如依 `###` 分組）並在專案設定區新增 `HISTORY_EDIT_OK`（豁免已推送且不能改寫歷史的舊筆改動 commit）；`sync_project.py` 與 `bootstrap.py update` 升級時自動把 v3 路線圖項目表舊欄名「誰」改成「誰能動」。既有專案隨下次更新取得，有歷史舊筆豁免需求的專案可把完整 commit hash 填入 `HISTORY_EDIT_OK`。

handoff skill 的 `env.md` 補錄 Windows Antigravity CLI（1.5.31／1.5.32／1.6.0）預設 `auto` 沙箱封鎖與 1.6.0 headless 串接指令遭 safety-gate 自動拒權的現象與建議。既有專案隨下次更新取得，無需調整設定。

### 2026-12-17

首次建制的 `mode-0.md` 改為逐檔加入 Git，制度檢查以「判定：通過」驗收。新專案的交接快照提示改用「未驗證」並附原因。既有專案更新後沿用自己的快照。

`check_system.py` 對還留著的 `<部署後填…>` 印一行🟡提醒，不影響判定與結束碼；handoff skill、指標與反引號裡的不算。剛部署的專案會看到這行提醒，是正常的。既有專案隨下次更新取得，無需調整設定。

文件措辭校正：文件指南「專案可自訂的範圍」的破句修好；handoff skill 一節的「回答什麼」與命名細則位置對齊現況；`mode-b.md` B6、B7 與 `mode-0.md` 的「覆寫」改成「逐欄核對、改成當下狀態」，交接模板的期望快照未查的層級改寫「未驗證」；理由檔共用規則 1 補上同步後重讀交接檔的事故。既有專案隨下次更新取得，無需調整設定。

`AGENTS.md` 共用規則 1 補上「落後時同步後重讀 `HANDOFF.md`」（Q132）。既有專案隨下次更新取得，無需調整設定（更新後確認 `AGENTS.md` 未超出 12 KiB 上限）。

handoff skill 的 `SKILL.md` 加一句接棒提醒：本機落後先同步，快轉後重讀 `HANDOFF.md` 再決定第 1 項；`mode-a-stop.md` 判讀表「落後」列同步寫明（Q131）。既有專案隨下次更新取得，無需調整設定。

開場 hook `git-freshness.sh` 第 2 行在本機 `HANDOFF.md` 跟 origin 那份不同時，另註「本機 HANDOFF.md 跟 origin 那份不同」，仍只報事實、行數不變（Q130）。既有專案隨下次更新取得，無需調整設定。

Antigravity 桌面 App 的 handoff 程序（`env.md` 與各模式檔）取消接棒／交棒前的事前 Turbo 詢問，改為直接執行 Git 步驟，遇 `.git/` 寫入遭終端沙箱拒絕（`Operation not permitted`）時停下提醒使用者切換 Turbo，仍不自行切換（Q127）。既有專案隨下次更新取得，無需調整設定。

handoff skill 的 `env.md` 補上 Antigravity 桌面 App 與 CLI 的環境辨識方式（無法確定時一律先照桌面 App 確認 Turbo）及桌面 App 透過 `conversations` 技能改名說明；`mode-a.md` 工具慣用名補上 `Antigravity App`／`Antigravity CLI`；`mode-b.md` 寫明在預設分支開工但改於新分支交棒時，須回原分支更新工作分支並釋出開工標記（Q125）。既有專案隨下次更新取得，無需調整設定。

### 2026-12-16

能力表補上 macOS Antigravity 桌面 App 在 Turbo 下獨立拒推與放行的實測結果。既有專案無需調整。

能力表補上 macOS Antigravity App Turbo 讀檔證據、兩個介面的未追蹤檔操作實測及額度與子代理文件查核。既有專案無需調整。

Antigravity 桌面 App 的 handoff 程序在接棒和交棒前各確認一次 Turbo。既有專案隨下次更新取得，不自動切換權限。

Antigravity 桌面 App 的支援範圍限 Turbo。能力表依實測模式核對證據，既有專案的對話權限不會自動變更。

補記 macOS Antigravity App 的 Turbo 可完成暫存、提交、推送至本機 origin 與 fetch。既有專案隨下次更新取得說明，預設權限不變。

能力表補記 macOS Antigravity CLI 與 App 未攔截搬移未追蹤測試檔。既有專案無需改設定。

補記 macOS Antigravity App 2.41.1 的 Auto 與 Request Review 都擋提交與 fetch。既有專案隨下次更新取得說明，無需改設定。

handoff skill 的 `env.md` 與範本說明的 Antigravity 限制段寫明：預設 auto 模式擋 `.git` 寫入，開工標記與交棒的提交要離開 auto 並逐次核准或自設 allow 規則（App 的 Request Review 同樣擋，對話層切 Turbo 可提交）；剛信任的工作區，第一個互動對話不載入專案 hook（Q120）。既有專案隨下次更新取得，不需另改設定。

能力表補上 Windows 11 的 Antigravity CLI 與 App 實測結果，涵蓋指示檔、開場、推送前提醒與專案設定。既有專案無需調整設定。

Antigravity 的 push 前轉接程式在共用腳本放行時明確回覆 `allow`，修正 macOS CLI 1.5.25 讀取 handoff 指標時遭拒的問題。既有專案待新版兩平台驗證通過後更新轉接程式。

## 前一版 2026-12-15.1（v4 分支，Antigravity 實測，未發布）

Antigravity 接線改由 Git 啟動 Bash，避免 Windows 誤用 WSL。已有不同的 `.agents/hooks.json` 時，更新後比對 `.bootstrap-new`。

Q119 加回 Antigravity CLI 與桌面 App，能力表分開列出兩者的限制。既有專案先等新版通過兩平台驗證再更新。

## 前一版 2026-12-15（v4 分支，未發布）

為了 v4 發布前的實測（真實 AI 首次建制、已部署專案升級）跳，內容就是要發布的那一份（`AGENTS.md` 專用規則 5）。

- `AGENTS.md` 共用規則 4 拿掉「origin 上的「工作中」是別人，或確認不了是不是你」與「歷史分岔」兩項，只留確認不了版本或工作歸屬、本檔沒講且無法復原的狀況；拿掉的兩項由 handoff skill 的停止表處理。`docs/rationale.md` 的共用規則 4 改寫，標記要寫工具的事故移到共用規則 1。已部署專案同步共用制度與理由檔即可。
- 未部署引用檢查只擋範本說明或部署包的章節與帶版本前綴的編號（`v3 Q49`），專案自己寫的 `Q3`、`Q4` 量化、`見 3.2` 不再誤報。已部署專案不用另外處理。
- 初裝指向模式 0 與實際交接檔，第一批工作增加專用規則理由核對。制度檢查增加必備檔暫存核對、共用內容比對、未部署引用與路線圖欄位及重複 ID 檢查。文件指南增加章節導覽，專案驗證腳本標明初裝後由專案維護。舊專案升級後請檢查列出的差異，保留自己的驗證程式。

- 新增文件指南 `docs/doc-guide.md`：新內容寫哪份的總表與每份文件的規定；`ARCHITECTURE.md` 的共用結構段改成短表。handoff skill 拿掉 `reasons.md`，理由併進 `docs/rationale.md`，命名細則併進 `mode-b.md`。已部署專案升級後會多一份文件指南；`docs/` 底下自己加的文件要在它的「專案文件」各寫一節；舊的 `reasons.md` 會列為多出的檔，內容已併入，確認後可刪。
- handoff skill 入口的禁令與停止條件改成指到 `AGENTS.md` 共用規則 4、7、8，只留規則沒列的三種停止情況；各模式檔帶日期的「為什麼」併進 `docs/rationale.md` 的共用規則 1、4、14、15，步驟旁只留一句坑；拿掉指向部署包章節的引用。已部署專案升級時整個 skill 目錄與理由檔的共用區段照常覆蓋，不用另外處理
- 增加合併權限入口，簡化指標，從完整名詞表產生部署用詞。更新後分列寫入與制度檢查結果。已部署專案升級時請核對列出的缺項及自訂指標。

## 2026-12-14.2（v4 分支，還沒發布）

為了把下面兩項同步到已部署專案而跳（`AGENTS.md` 專用規則 5），期 5 發布時再跳。

- 2026-12-14：`check_system.py`：檔案搬走或刪掉、還沒 stage 時，原本直接丟 `FileNotFoundError`，改成列出是哪些檔、怎麼處理，判定未達成；`docs/roadmap.md` 項目表的編號欄加了刪除線、粗體、連結、HTML 標籤或圖示（例 `~~R1~~ ✅`）仍認得出 ID，欄裡還有別的字的不算。已部署專案同步後不必手動改。
- 2026-12-14：`bootstrap.py update` 在預演與寫入之後，把範本有、專案沒有的檔逐一列出來（不補裝，結束碼不變）；「雜湊全部相符」前面寫明比對了幾個檔。`tools/sync_project.py` 有檔被略過時，結尾改說「專案裡有的檔都已經是…」並印出缺幾個。

## 2026-12-14（v4 分支，還沒發布）

2026-12-14 為了提早同步到已部署專案先跳這一次（`AGENTS.md` 專用規則 5），期 5 發布時再跳。這一節是 2026-11-21.3 之後累積的改動。

- 2026-12-13：禁止清單補刪遠端分支的寫法（Q88）：`.claude/settings.json` 的 `permissions.deny` 加 `git push -d *`（`Bash`、`PowerShell` 各一條，50 → 52 條），`git push * :*` 改成 `git push * :**`（舊寫法結尾的 `:*` 被 Claude Code 當前綴語法，從來沒擋到 `git push origin :分支`）；`.codex/rules/handoff.rules` 加 `git push` 與 `git push origin` 後面接 `-d`、`--delete`。能力表多一列「擋下要看歸屬或內容的操作」。已部署專案同步時 `permissions.deny` 只補缺的條目，舊的 `git push * :*` 會留著，沒有作用也無害；`handoff.rules` 整份換掉。
- 2026-12-12：`AGENTS.md` 共用規則 3、5、7 各補一句（Q85）：證據不足的項目要在回報裡逐項寫出來；使用者授權代選的，跟成果同一個 commit 記進 `docs/history.md`；看不出屬於這份工作的未追蹤檔不搬動、不提交。`docs/rationale.md` 範本這三條的理由同步。已部署專案同步時，`AGENTS.md` 共用制度與 `docs/rationale.md`「共用規則的理由」兩個產生區段整段換掉，標記外不動。
- 2026-12-11：`.claude/settings.json` 的 `permissions.deny` 每條 `Bash(...)` 加一條同樣式的 `PowerShell(...)`（25 → 50 條）：Windows 上 Claude Code 的 PowerShell 工具原本不受禁止清單限制。已部署專案同步時只補缺的條目，專案自己的禁止與允許不動。
- 2026-12-11：`AGENTS.md` 按需讀取表加一列「在某個工具或平台上指令失敗、行為不同，或要記下新發現的環境差異」→ `.claude/skills/handoff/env.md`（Q82）；handoff skill 的 `env.md` Windows 節補「文件寫的 `python3` 指令」、更新完整驗證耗時。已部署專案同步時按需讀取區段與 skill 七個檔整份換掉，全域副本跟著重裝。
- 2026-12-10：handoff skill 的 `mode-b.md` 在 B 開頭加「合併成幾次呼叫」表、B6 加一句逐欄核對，`mode-a.md` 加一段合併呼叫，`reasons.md` 對照表補一列（Q75 B2）。已部署專案同步時 skill 七個檔整份換掉，全域副本跟著重裝。
- 2026-12-10：共用規則 13 的交棒定義把「`HANDOFF.md` 整份覆寫成當下狀態」改成「逐欄核對、改成當下狀態」，交接時間一定要更新（Q74 B1）；範本說明第 2 節、名詞表「交棒」同步，`ARCHITECTURE.md` 共用結構段跟著重生。`check_system.py --staged` 新增一項：交棒那一次提交交接時間沒改就擋。已部署專案同步時共用制度段、共用結構段與 `tools/check_system.py` 整段或整份換掉，不必手動改。
- 2026-12-10：`AGENTS.md` 按需讀取表指到 `docs/history.md` 那一列改成「做了新的選擇要記一筆、追溯經過、有人重提已經決定過的事」（Q72）；範本說明第 2 節同步，`ARCHITECTURE.md` 共用結構段跟著重生。已部署專案同步時按需讀取區段與共用結構段整段換掉，不必手動改。
- 2026-12-09：`docs/history.md` 檔頭的「每筆的格式」補「新的一筆加在該節最後，不插在前面」（Q71）。已部署專案同步時檔頭區段整段換掉，不必手動改。
- 2026-12-09：範本說明 `src/kit/kit.md` 第 2 節以外的段落拿掉混在現況裡的經過（「某天起改成…」「舊版寫…」），只寫現況與實測出處；版本行的說明搬進本檔 2026-11-21.3 一節。第 0 節與第 6 節不再指向舊的 `docs/ai-notes/`，改照第 2 節的文件分工，第 6 節「新知識該寫哪一份」改成連到第 2 節；拿掉 Antigravity 還在支援的說法與它的重查網址。部署出去的檔不變，已部署專案不必做什麼。
- 2026-12-09：handoff skill 照 Q67 的十欄規定整理：四個模式檔與入口開頭的「某天拆分、某天起改成…」說明拿掉，只寫現況；`reasons.md` 裡搬遷經過的幾行改寫成現況。Codex 指標 `.agents/skills/handoff/SKILL.md` 的 description 改成跟權威版逐字相同（拿掉「指標檔，權威版在…」前綴）。`check_system.py` 第 12 項也查 handoff 的指標。已部署專案同步時七個檔與指標整份換。
- 2026-12-09：`check_system.py` 加第 13 項「協作文件」：`HANDOFF.md` 提到的項目 ID 都要在 `docs/roadmap.md` 項目表、`docs/rationale.md` 產生區段外的段落都要有 `AGENTS.md` 的規則連進來、`docs/history.md` 舊筆只能改狀態；第 8 項加查 `CLAUDE.md` 恰好 `@AGENTS.md` 一行。已部署專案同步後可能報出既有的問題，照報告修或撤銷舊理由段。
- 2026-12-09：`docs/roadmap.md`、`docs/rationale.md`、`docs/history.md`、`docs/glossary.md` 的檔頭區段改成一句「本檔回答」加連結，連到 `ARCHITECTURE.md` 共用結構段該檔那一節；roadmap 另留狀態、優先、誰能動的圖例，history 另留每筆的格式。`CLAUDE.md` 改由更新程式整份換（擁有者 core），內容仍是 `@AGENTS.md` 一行。已部署專案同步時四個檔頭區段整段換掉；`CLAUDE.md` 是舊版範本原樣的就換成一行；專案自己加過內容的，同步當客製漂移拒絕，人工比對後用 `--accept-drift CLAUDE.md` 換。
- 2026-12-09：`AGENTS.md` 共用規則 9 句末加「叫你做某一項，不等於同意那一項裡的花費：要花錢先另外問過。」；`docs/rationale.md` 範本的共用規則 9 理由補一句。已部署專案同步時，`AGENTS.md` 共用制度與 `docs/rationale.md`「共用規則的理由」兩個產生區段整段換掉，標記外不動。
- 2026-12-09：`docs/roadmap.md` 範本分期表的範例列，狀態從「進行中」改成「未達成」，跟同一份檔頭「狀態只用通過、未達成、未驗證三種」一致。已部署專案的分期表是專案內容，同步時不動；照抄過「進行中」的，自己改成三種之一。
- 2026-12-08：新增 `.codex/rules/handoff.rules`：Codex 的執行規則，`git reset --hard`、force push、刪分支、`git stash`、`git clean -f`、`git add -A`／`--all`／`.` 標 forbidden（只比指令開頭，只在專案的 `.codex/` 被信任時載入）。結構表拿掉 `.codex/config.toml`，沙箱與核准照使用者自己的 Codex 設定。已部署專案有 `.codex/hooks.json` 的，同步時補上這個檔。
- 2026-12-08：`.claude/settings.json` 範本加 `permissions.deny`：`git reset --hard`、force push（含 `-f`、`--force-with-lease`、`+` refspec）、刪遠端或本機分支、`git stash`、`git clean -f`、`git add -A`／`--all`／`.`。已部署專案更新時只補缺的條目，專案自己的 `allow` 與禁止規則保留；`permissions` 格式不對時不動並報錯。
- 2026-12-08：開場 hook 在非預設分支多印一行：本分支分出之後，預設分支 `docs/history.md`「前提變更」一節新增的條目（一筆印標題，多筆印條數與最新一筆）。「共用制度落後」與「家目錄 handoff skill 不同」兩個提醒都有時併成一行，總數仍最多 5 行。
- 2026-12-08：`check_system.py` 加第 12 項「操作食譜」：`.claude/skills/` 下 handoff 以外的每份食譜，`SKILL.md` 有 frontmatter 的 `name` 與 `description`、`name` 等於目錄名、不超過 6000 字元、「什麼時候用」「步驟」「坑」「做完怎麼確認」四段齊全（可寫在同目錄子檔）；`.agents/skills/` 的指標要有權威版、`name` 與 `description` 跟權威版相同、連到權威版、自己不放段落。沒有食譜的專案這項直接通過；有食譜的已部署專案更新後，格式不合的會被報出來。
- 2026-12-08：`.gitignore` 的產生區段不再排除 `archive/`。已部署專案同步後，原本被忽略的 `archive/` 會顯示成未追蹤。
- 2026-12-08：`check_system.py` 專案設定區的 `LINK_OK_PATHS`、`PLACEHOLDER_OK_PATHS` 改成空的，不再預設豁免 `PROJECT-BOOTSTRAP.md`。已部署專案的專案設定區更新時不動。
- 2026-12-08：範本說明第 3 節的操作食譜慣例改成固定四段（什麼時候用、步驟、坑、做完怎麼確認），`.agents/skills/` 指標的 description 跟權威版相同；十欄規定在第 2 節「專案操作食譜」。
- 2026-12-08：兩支 hook、`check_system.py`、`verify_state.py` 與 handoff skill 的 `mode-0.md`、`mode-b.md` 裡的需求 ID、決策編號、查核報告編號與「部署包第 5 節」拿掉，只留日期。程式行為沒變。
- 2026-12-08：`check_system.py` 加第 11 項「結構」：共用結構的必備路徑都在；`AGENTS.md`、`ARCHITECTURE.md`、`README.md` 與 `docs/` 四份的段落標題齊全（README 的「開發與驗證」可改寫成「成果在哪、怎麼確認」）；`archive/` 以外的每份 Markdown 都出現在 `ARCHITECTURE.md`（寫完整路徑或所在的資料夾，`docs/` 這種一層的資料夾只認寫在查找索引的）；「專案本體」表第一欄用 code 寫的路徑要存在。已部署專案更新後，沒列進 `ARCHITECTURE.md` 的文件會被報成孤兒，要在查找索引加一列。
- 2026-12-08：共用檔檔頭的版本標記從 `source: PROJECT-BOOTSTRAP.md v…` 改成 `source: src/kit v…`。開場 hook 讀本機版本時兩種字樣都認；上游版本照舊讀 `VERSION` 檔。
- 2026-12-08：`check_system.py` 加第 10 項「歷史配對」：改了 `AGENTS.md` 專用規則或例外的 commit，同一個 commit 要改 `docs/history.md`；commit 訊息寫了「純文字校正」的只列提醒，沒寫的算未達成。從 `docs/history.md` 第一次進 Git 的 commit 查起，淺層 clone 算未驗證。
- 2026-12-08：`check_system.py` 加第 9 項「理由連結」：`AGENTS.md`「### 專用規則」每一條都要連到 `docs/rationale.md` 裡找得到的錨點，沒連、連錯或找不到這一節都算未達成。範本的專用規則 1、2 補上 `[為什麼](docs/rationale.md#rule-N)`，`docs/rationale.md` 範本補上錨點。已部署專案要自己補段落與連結，更新不代補。
- 2026-12-08：`verify_state.py` 與 `check_system.py` 最後一行改成三種判定（通過、未達成、未驗證），結束碼 0 全部通過、1 有未驗證、2 有未達成。`verify_state.py` 的 ERROR 回 2，SKIP 與 NOT_CONFIGURED 回 1，`--strict` 與 `OPTIONAL` 拿掉；已部署專案的 `verify_state.py` 歸專案所有、更新不換，要新行為得手動照範本改。`check_system.py` 加 `--docs-only` 或沒有 `HANDOFF.md` 時，跳過的項目算未驗證、回 1。
- 2026-12-08：handoff skill 七個範本裡對本 repo 決策編號、需求 ID 與範本說明章節的引用，改寫成只留日期或部署後讀得到的東西；正文不再提 `PROJECT-BOOTSTRAP.md`。
- 2026-12-08：共用規則 1–15 的理由寫進 `docs/rationale.md` 範本的「共用規則的理由」段（產生的區段，每條一節）；handoff skill 的 `reasons.md` 只留事故、反例、session 命名細則與漏交棒的補救，對照表右欄改指 `docs/rationale.md` 的段落。
- 2026-12-08：handoff skill `mode-b.md` B2 刪掉自己的「寫入去處」表，改連 `ARCHITECTURE.md` 的「共用結構」段。
- 2026-12-08：`.gitignore` 的排除規則與 `.gitattributes` 的換行規則改成產生的區段，專案自己的寫在標記外。Codex 指標檔 `.agents/skills/handoff/SKILL.md` 的 description 改由 `tools/build_kit.py` 從權威版的 frontmatter 取。
- 2026-12-08：`ARCHITECTURE.md` 範本改成五段（找什麼看哪份、共用結構、專案本體、資料流、不在 Git 的東西），拿掉樹狀全貌圖、管理骨架表、跨工具可靠度與「改本檔的規矩」，分工表改成查找索引。「共用結構」是產生的區段，由 `tools/build_kit.py` 從範本說明第 2 節抽出，抽的時候去掉部署專案讀不到的引用。
- 2026-12-08：`AGENTS.md` 的「碰到才讀」改名「按需讀取」並改成產生的區段（共用列只寫觸發時機），專案自己的時機寫在標記後；「## 專案專用」補「### 例外」。`README.md` 的「協作方式」改成產生的區段（接棒交棒的用法、狀態／規則／結構在哪、兩支共用工具的指令與 Python 下限），原「專案結構」併入，「開發與驗證」只留專案自己的指令。
- 2026-12-08：新增必備文件範本 `docs/rationale.md`、`docs/history.md`、`docs/glossary.md`；`docs/roadmap.md` 範本改成上半目標與分期、下半項目表，拿掉決策記錄表。四份的檔頭是產生的區段；`glossary.md` 另有「共用名詞」段，`rationale.md` 另有「共用規則的理由」段。
- 2026-12-08：部署文件裡的共用內容改成程式產生的區段，哪個檔有哪些區段、沒有時插在哪只寫在 `owners.json`（同時標出制度管的設定鍵）；同步時整段換回權威版，標記外不動。`AGENTS.md` 的共用制度改走同一套。`docs/ai-notes/roadmap.md` 搬到 `docs/roadmap.md`、`tools/check_docs.py` 改名 `tools/check_system.py`；已部署專案由同步工具與 `update` 搬，內容原樣保留，新舊兩份都在時不搬不刪、列 MIGRATE。
- 2026-12-08：共用規則從 9 條改成 15 條：新增接棒跑驗證指令、待決的事不代為決定、不可逆操作的授權範圍、費用與越權先同意、子代理沿用限制、規範變更由使用者決定；停止條件、三種判定與交棒定義（repo 外成果）改寫；照開工前、不能做、做完、索引的順序重排。
- 2026-12-08：`HANDOFF.md` 範本換 v4 欄位：「待續分支」改名「工作分支」、「權威分支」改名「預設分支」、「服務查證與期望快照」改名「專案驗證與期望快照」並加「驗證指令」欄，新增「## repo 外成果」。共用規則 2、handoff skill、制度檢查跟著改；同步與 `update` 會把已部署專案的舊欄位改名、補上新欄位。
- 2026-12-07：每個共用檔的 `source:` 標記一律等於 `VERSION`，由 `tools/build_kit.py` 寫入；兩支 hook、`codex-hook.cmd`、Codex 的 skill 指標、`check_docs.py` 與 `verify_state.py` 的標記改成 2026-11-21.3，內容沒變。
- 2026-12-02：範本說明集中列出常態入口的行數預算與超額處理。

## 2026-11-21.3

- `HANDOFF.md` 的「已完成」一節改名「目前進度」，只用現在式寫目前目標做到哪（決策書 v3 Q59，使用者選定）：「已完成」實際上都寫成上一棒的改動紀錄，跟「現況和歷史分開」衝突。範本、skill `mode-b.md` 的 B6 骨架與 `check_system.py` 的必要章節跟著改，B6 寫明整份只寫現在（不寫 commit hash、改動前後的數字、「這一棒做了…」），「地雷與注意事項」只放現在的故障、未知與暫時的陷阱，長期做法寫進維護文件；`mode-0.md` 0-7 改成做完的第一批工作從下一步拿掉、狀態寫進「目前進度」。`sync_project.py` 與 `bootstrap.py update` 同步時把「## 已完成」改名「## 目前進度」，內容等各專案下次交棒照 B6 重寫。七個 skill 檔與共用制度標記同版。

## 2026-11-21.2

- `AGENTS.md` 分成兩大段：標記之間是「## 共用制度」（「### 協作目標」「### 環境事實」「### 共用規則」），標記外是「## 專案專用」（「### 專用規則」從 1 編號、「### 碰到才讀」）。別處引用寫「共用規則 N」「專用規則 N」。skill 的位置寫成共用規則 8 並加觸發條件；「session 名稱」併成共用規則 9。handoff skill 各檔改指新條號。
- 同步工具遇到舊專案標記外的「## 鐵律」或緊接在結束標記後的編號清單，列 MIGRATE 提示搬進「### 專用規則」；安裝程式把訪談的「絕對不能做」寫成專用規則。

## 2026-11-21

- 共用規則去重，8 條併成 7 條：主幹分支那句併進新規則 2；三處「不改檔、不推送，停下來告訴使用者」併成規則 3；`.gitignore` 排除的東西搬到提交那一條；保留工作中併進交棒那一條，交棒挪到最後。「確認不了工作中是不是你」在開工時也要停。
- 範本標記後的專案規則改號：專案祕密與憑證合成規則 8，備份改成規則 9。同步工具的 MIGRATE 訊息不再寫死起始號。

## 2026-11-20.3

- 共用制度的「不可違反的條件」與標記外的「鐵律」合成一份「規則」清單，專案規則緊接在結束標記後從 9 編號；範本鐵律 1 改寫成規則 9。skill 提到鐵律的地方跟著改。同步工具遇到舊專案的「## 鐵律」列 MIGRATE，不改寫。

## 2026-11-20.2

- session 名稱拿掉 `※`（待你決定），只留 `㊣` 工作中與 `↗` 已交棒；停下等決定的回覆不再要求 `session：` 一行。handoff skill 拿掉 `※` 的規則與它的理由一節。

## 2026-11-20

- 結構文件 `ARCHITECT.md` 改名 `ARCHITECTURE.md`：範本、`owners.json`、AGENTS／README／HANDOFF 範本、`check_docs.py` 的 `DATED_DIRS` 與 handoff skill 跟著改。已部署專案的 `ARCHITECT.md` 歸專案所有，同步器不改名。

## 2026-11-18.3

- zsh 跟 bash 不同的三種寫法（管線結束碼用 `${pipestatus[1]}`、`echo =====` 被當成檔名展開、未加引號的 `$變數` 不拆字）寫進 handoff skill `env.md` 的「macOS」一節。

## 2026-11-18.2

- `PROJECT-BOOTSTRAP.md` 不再生成與提交，範本說明是 `src/kit/kit.md`；`mode-0.md` 0-6 的指向跟著改。已部署的專案照舊用 `sync_project.py` 升級。

## 2026-11-18

- 對外的安裝途徑改成單一檔 `bootstrap.py`：安裝程式寫檔，安裝後由 agent 接手；拿掉 AI 照抄部署包這條路。
- `mode-0.md` 改成跑安裝程式、再處理第一批工作，原第 5 節的遠端與工具驗收清單搬進 0-6；`reasons.md` 的模式 0 段落跟著改。`HANDOFF.md` 範本改成安裝後的狀態（還沒 commit、還沒有 GitHub repo）。部署樹多一個 `.bootstrap/answers.json`。

## 2026-11-17.3

- 不再產出 `GEMINI.md`，3.2 只剩 `CLAUDE.md`；部署樹、HANDOFF 與 ARCHITECT 範本、跨工具環境變數表與 handoff skill 拿掉 Gemini。已部署專案的 `GEMINI.md` 同步時不改寫也不刪，列 MIGRATE。

## 2026-11-17.2

- 交接協定 `docs/ai-notes/handover-protocol.md` 移出範本，3.6 保留編號、改成移除說明。只有它才有的內容搬進 skill：分支模型進 `mode-b.md` B1，「漏交棒的補救」的理由進 `reasons.md`，「verify_state 一律跑」進 `mode-a-stop.md` A4。入口的核心優先序改成專案 override 寫在 `AGENTS.md`。已部署專案的舊協定不改寫也不刪，列 MIGRATE。

## 2026-11-17

- `mode-b.md` B2 與 `mode-a-stop.md` A3 不再說 `AGENTS.md` 有知識庫地圖，改指 `ARCHITECT.md`；`mode-0.md` 建制後的下一步改成填 README 的連線資料。交接協定範本對開場 hook 的描述更新；HANDOFF 範本的「地雷」不再重複 AGENTS 與 README 已有的規則。
- 同日（沒跳版，skill 沒動）：README 範本改成標準 README（是什麼、為什麼做、快速開始含連線資料、開發與驗證、結構指標、協作方式、授權），拿掉三個入口表、兩段交接 prompt、檔案樹、腳本表與紅線；AGENTS 範本只留共用制度與鐵律。已部署專案的 README 與 AGENTS 不會自動搬，要逐一手動遷移。

## 2026-11-16.7

- `env.md` 的 Windows 節加「驗證與測試跑得比 macOS 久」：完整驗證約三到四分鐘，要提高 timeout 或丟背景，逾時不等於沒過。

## 2026-11-16.5

- `mode-b.md` B1 的斷線例子改成跟 `mode-a-stop.md` A2.5 選項 2 一致：使用者明確確認舊標記與工作屬於自己時，先把標記改成自己並推上，再走 A6 與交棒；只說「請交棒」或同機器同工具不算確認。

## 2026-11-16.4

- handoff skill 新增第七個檔 `env.md`：工具與平台差異，碰到才讀，只寫環境怪癖與操作提醒。入口「跑得久的指令」、`mode-b.md` 的 Codex hook 驗收與 3.17 的 Windows 沙箱提醒搬進去。

## 2026-11-16.3

- 撤回 2026-11-16.2 的 session ID 占用核對；3.10、3.11 回到原本「寧可漏擋」的行為，保留 Windows 的 `python3`／`python` 回退與 B1 斷線例子。

## 2026-11-16.2

- 開場提供工具的 session ID，AI push hook 比對原開工者。已由 2026-11-16.3 撤回。

## 2026-11-16

- 交棒核對補上斷線後新開 session 的例子。

## 2026-11-15.2

- 交棒先核對遠端開工標記是否屬於本 session，推送釋回前再核對一次。
- 2026-11-15.3（3.10）：開場 hook 依次用 `python3`、`python` 產生 UTF-8 JSON，兩者都失敗才回報錯誤。
- 2026-11-15（3.10，沒跳版）：本 repo 自己的 `origin` 是權威 repo 時，fetch 成功後直接讀 `origin/main:VERSION`；其他專案仍用 12 小時快取。無效版本與 fetch 失敗不猜值。

## 2026-11-14.4

- Codex 交接成本優化：handoff skill 補外層等待、摘要輸出與最小讀取用法。

## 2026-11-14.3

- handoff skill 加「跑得久的指令」一節：工具會在指令沒跑完就先交回時，一次把等待時間設到夠它跑完，不要每一兩秒輪詢。

## 2026-11-14.2

- handoff skill 與範本敘述拿掉已退場的 Antigravity（`mode-a-stop.md` 三處、工具名舉例）；`SessionEnd` 的結論不變。

## 2026-11-14

- session 名稱開頭的時間改成 `MM.DD.HH`（取代 `YYMMDDHH`）：共用制度、handoff skill 各檔的格式與範例、3.10 開場 hook 第一行一起改。舊格式命名的 session 不必改名，新舊兩種都讀得懂。
- 同日（沒跳版）：「跨工具與跨平台」的能力矩陣拿掉 Antigravity 欄。

## 2026-11-13

- 共用制度縮成 `AGENTS.md` 開始與結束標記之間的一節（32 行），補上待續分支、不提交祕密與不整批加入、session 命名三條；「session 名稱」加「用選項卡片發問也算停下來等決定」。
- 3.10 `git-freshness.sh` 檔名不變，內容改成最多五行 `[facts]`：時間與 `YYMMDDHH`、落後與領先、未提交檔數、origin 的「工作中」原文，有差異才印共用制度版本與家目錄 skill 差異；判讀表、全綠行、工具身分猜測與「先走 skill」的提醒拿掉。共用制度版本改從 `AGENTS.md` 開始標記讀。
- handoff skill 入口與 `mode-a.md` 改寫成參考。舊 3.18–3.20（Antigravity 轉接層、Windows shim、`.agents/hooks.json`）移除。

## 2026-11-12.4

- 交棒只在使用者要求時做：入口模式表的 B 改成使用者要求交棒／收工／換人接手，告一段落走 C，commit／push 時機由 agent 判斷；讀得到上下文用量時 70% 建議交棒一次、85% 再一次，讀不到不估算。3.11 push 提醒在 origin「工作中」不是「無（已交棒）」時放行。
- 2026-11-12 第三次（3.10，沒跳版）：家目錄 `~/.claude/skills/handoff/` 跟專案那份不同時印一行 🟡。各專案要逐專案跑 `sync_project.py` 才拿得到。
- 2026-11-12 第二次（3.16，沒跳版）：`.agents/skills/handoff/SKILL.md` 指標的 description 補回權威版的模式 0 句子與三個觸發詞，之後一律是「指標檔，權威版在 …——」加權威版原文。各專案要逐專案同步。
- 2026-11-12（3.11，沒跳版）：`pre-push-handoff.sh` 只看殼層指令（`tool_input.command`，字串或字串陣列），不再拿整段 payload 找 `git push`。各專案要逐專案同步。

## 2026-11-10.2

- handoff skill 的 `reasons.md` 末尾加「規則 → 理由在哪」對照表，列出入口與四個模式檔每個段落的理由在哪。

## 2026-11-10

- handoff skill 從單檔拆成一個目錄、六個檔：入口 `SKILL.md`、`mode-a.md`（正常接棒）、`mode-a-stop.md`（完整判讀表與異常）、`mode-b.md`（交棒與中途同步）、`mode-0.md`（建制）、`reasons.md`（理由、事故與命名細則）。
- 3.10 在 fetch 成功、不是 detached、upstream 是 `origin/<當前分支>`、沒有領先落後、工作樹乾淨、origin 的「工作中」是 `無（已交棒）` 全部成立時多印一行「全綠」。
- `sync_project.py` 替已有入口的專案補上五個新檔，並列出 skill 目錄裡不認得的檔。

## 2026-11-03

- 同步工具：先遮罩再摘要；先 stage 並拒絕文件／檢查器部分 stage；空工具欄與角括號 title 的組合修正；跨專案同步前逐專案先接棒。
- 2026-11-06（3.10、3.18，沒跳版）：訊息裡緊接中文或全形標點的 `$變數` 一律改成 `${變數}`。

## 2026-11-02.8

- 自訂 ignore 規則進範本；本機驗收與 executable index mode 先於首 commit 與發布。

## 2026-11-02.7

- handoff skill 明列接力式 single-writer 的協調邊界、觀測 SHA 比對與失敗停止；沒有並行互斥保證。

## 2026-11-02.6

- 共用核心優先於不同步的協定實例，明列 override 範圍與人工遷移需求；不在單一專案就地改 skill。

## 2026-11-02.5

- handoff skill 補 A／B／C 狀態表、ahead-only 與 fetch 失敗判讀、切分支後重驗；A4 只記差異，B7 驗最終快照；A5／C 的 push 明列例外，hook 分岔提示改成停下等指示。

## 2026-11-02.4

- AI push 提醒拿掉「未提交 HANDOFF 放行」，明列命令／remote／refspec 的邊界；skill 的過度保證一併修正。

## 2026-11-02

- 3.15 `verify_state.py`：每項只回 PASS／FAIL／ERROR／SKIP／NOT_CONFIGURED，最後印一行彙總，FAIL／ERROR 回 2，`--strict` 時 SKIP 回 3；HTTP 檢查可填 `expect`；所有輸出過遮罩。
- 3.14 `check_docs.py`：新增第 7 項「交接快照」（`HANDOFF.md` 存在、必要欄位與章節、≤80 行）；連結檢查先塗白程式碼，正確解析 title 與角括號寫法；加 `--docs-only`。
- 3.10、3.14：「工作中」正規化後完整等於「無（已交棒）」才算空閒，其餘逐欄解析、機器欄完整相等，欄位重複或解析不出機器欄都當成有人在做；版本偵測分出落後與領先，領先時勸退同步。
- 3.4 README 範本與第 6 節：修掉已修正又復活的說法（「Codex 沒有 skill」、序號算法、verify_state 有憑證才跑、prompt 的 A／B 字母、「到哪都成立」「自動發生」），README 範本寫明 Python 下限。
- 同步工具（不部署）：只換指向骨架腳本的 handler、保留專案同組的 hook；matcher 衝突、重複組、異常分組拒絕；先算完再寫，失敗零寫入且非零退出。
- 已交棒的 session 收到使用者新訊息，先恢復「工作中」，保留原時間與交棒次數；交棒次數記在 session 標題。
- 以上 3.10、3.14、3.15 的改動沒跳版，各專案要手動同步。

## 2026-11-01.4

- Windows 的 Codex hook 改經 Git Bash 啟動器，保留 `.sh` 的判斷與結束碼；skill B5 補上接線變更後要重新審核、驗收實際執行。

## 2026-11-01.3

- A5 與 B9 的回報模板加必填的 `session：` 一行，工具不能改名就寫「不適用：<原因>」；B9 改成編號的三件事（改名、確認 origin 的「工作中」已清、回報）；A5 漏改名時，前綴從 `HANDOFF.md`「工作中」欄位抄。
- 2026-11-01（3.10，沒跳版）：開場 hook 多印一行開工改名提示，時間戳由 hook 算。各專案要手動同步。
- 2026-11-01（只改範本說明）：Codex 互動 TUI 會顯示 `statusMessage`、開場的 `SessionStart` 跟著第一個 turn 跑、hook 失敗會提示，3.17 與第 5 節的驗收方式照實測改寫；README 的跨工具表跟範本說明一致。

## 2026-10-31

- 「工作中」標記加工具欄，格式變成 `機器 ／ 工具 ／ session 名`：A5 寫標記時填工具名；A2.5 依同工具、別的工具、沒有工具欄三種判讀；`git-freshness.sh` 同機器不同工具印 🔴；`check_docs.py` 第 6 項擋標記在工作中卻沒有工具欄。
- 同日（只改範本說明或 Antigravity 接線，沒跳版）：新增「工具身分」一節；Antigravity 的 hook 接線（3.18–3.20）加入，舊 3.18「其他 skills 慣例」順延成 3.21；Codex hook 的實測結果（`statusMessage` 是正式鍵、沒有 matcher 就每次觸發、信任綁 `hooks.json` 的絕對路徑、互動模式開場會問）寫進 3.17。Antigravity 接線已在 2026-11-13 移除。

## 2026-10-30.3

- 能力重查：Codex 桌面 App 有 hooks；`.agents/skills/` 指標的 description 寫滿觸發詞；`CLAUDE.md` 改成只放 `@AGENTS.md` import，同步工具改成會更新它；範本說明補上 `SessionEnd` 與 Antigravity 的 stdout 契約；驗證器加跨工具表保鮮期。

## 2026-10-30.2

- session 改名與 git 解耦：回報完就改 `㊣`、停下來等人改 `※`，只有 `↗ 已交棒` 仍等 push 成功。

## 2026-10-30

- `HANDOFF.md` 加「工作中」標記：A5 確定要動手才寫機器與 session 並 push，B6 改回「無（已交棒）」，A2.5 接棒前先查。`git-freshness.sh` 讀它，拿掉「✅ 與 origin 同步」那行；`check_docs.py` 加第 6 項擋欄位不見。
- 加 `VERSION` 檔與 `tools/sync_project.py`，`git-freshness.sh` 比對上游版本。
- 同日（沒跳版）：跨工具表的 Antigravity 一欄改成有 `.agents/hooks.json` 與 `SessionStart`。

## 更早

- 2026-10-24：版本號加序號（同一天改第二次起在日期後面加 `.2`、`.3`）；handoff skill 加 session 命名。
- 2026-09-30：兩個 hook 腳本加 `source:` 版本標記。
- 2026-09-20：handoff skill 加 A6 回推補交接，協定範本加「漏交棒的補救」。
- 2026-09-07：加入 `ARCHITECT.md`（結構的唯一權威）與 handoff skill 的模式 0 建制。
- 2026-08-05：加入 handoff skill、push 前 hook，「殘留佔位符」改成 `check_docs.py` 的第 5 項。
