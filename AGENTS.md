# AGENTS.md — 改這個 repo 之前先讀

> 最後更新：2027-01-01

<!-- 共用制度開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案只能加嚴或填空，要改回範本改再同步 -->
## 共用制度

### 協作目標

這個專案由不同的 session、模型、機器輪流做。你要讓下一棒不必問任何人，就能從 origin 拿到最新成果、知道現況，而且不會跟別人互相覆寫。怎麼做到由你判斷。

### 環境事實

- 本機的檔案可能是舊的。別台機器可能已經推了新東西到 origin，包含更新過的 `HANDOFF.md`。
- 可能有另一個 session 正在同一條分支上工作。唯一的訊號是 origin 上 `HANDOFF.md` 的「工作中」那一行：`無（已交棒）` 表示沒人在做，其他值表示有人。
- session 開始時會自動 fetch 一次，印出 `[facts]` 開頭的幾行。那是當下的快照，之後會過期。

### 共用規則

1. 改任何檔案之前，本機要跟 origin 一致（落後時同步後重讀 `HANDOFF.md`），而且 origin 上的「工作中」要先推成你自己（`機器 ／ 工具 ／ session 名`，加開工時間）。推不上去就不算。只讀、只回答問題的 session 不寫。
2. `main` 上的測試要一直是過的：沒做完的工作放分支推上去，把分支名寫進 `HANDOFF.md` 的「工作分支」。
3. 接棒時跑 `HANDOFF.md` 的「驗證指令」，跟期望快照比對，指出跟實況不一致的地方；證據不足的項目標「未驗證」，並在回報裡逐項寫出來，不要只從 `HANDOFF.md` 刪掉。
4. 確認不了該接續哪個版本、這份工作歸誰，或遇到本檔沒講、而且做錯無法復原的狀況（例如 fetch 失敗、來源不明的未提交變更），不改檔、不推送，停下來告訴使用者哪件事沒確認。
5. 等使用者決定的事不代為決定，寫進 `HANDOFF.md` 的「懸置事項」；相依於它的工作先停，不相依的可以繼續。使用者授權你代選的，選了什麼、為什麼，跟成果同一個 commit 記進 `docs/history.md`。
6. 不提交祕密或金鑰樣式的內容，也不提交 `.gitignore` 排除的東西。提交前看 staged 清單，逐檔加入，不用 `git add -A` 或 `git add .`。
7. 不做這些事：`reset --hard`、force push、改寫已推送的歷史、刪分支、自行 stash、刪除不是你建立的檔案；看不出屬於這份工作的未追蹤檔也不搬動、不提交，留在原位並在回報裡寫出來。
8. 其他不可逆或有破壞性的操作，使用者的授權要涵蓋操作、對象與影響範圍；確認不了有沒有涵蓋，就先問。
9. 會產生額外費用、或超出使用者已授權用途或額度的操作，先取得同意；已授權用途與上限的，在範圍內可以做。叫你做某一項，不等於同意那一項裡的花費：要花錢先另外問過。
10. 用子代理時，它沿用這個任務的範圍、權限與用量限制。
11. 改 `AGENTS.md` 的規則、例外或其他約束文件的規範，要使用者在聊天中決定，AI 只提案；採用的條文跟 `docs/history.md` 的那一筆放在同一個 commit。純文字校正可以直接改。
12. 沒驗證過的事不寫成已驗證。回報檢查結果只用三種：通過、未達成、未驗證；沒跑或跳過的算未驗證。
13. 使用者要求交棒時才交棒，沒要求就保留你的「工作中」。交棒前先 fetch。只讀接棒或續聊時，若 origin 工作分支上的「工作中」已是 `無（已交棒）`、本 session 無未交付成果且無需提交或推送，依共用規則 15 只讀交棒，不改檔、不提交、不推送。其餘情況先確認 origin 上的「工作中」標記確由本 session 推上。一般交棒完成的定義：所有成果都在 origin 上；成果在 repo 外時，「repo 外成果」寫明在哪、已確認的狀態與待辦；`HANDOFF.md` 逐欄核對、改成當下狀態：過時的改掉或刪掉，沒變的可以留著，交接時間一定要更新（欄位照現有格式，80 行以內，不累積歷史）；「工作中」改回 `無（已交棒）`；本機沒有留下沒推的東西。
14. 接棒與交棒走最短的路：
    - 使用者說「接棒」，或在 Claude Code 說「交棒」，即授權 `.bootstrap/hooks/handoff-turn.sh` 推標記、改名、結束該輪；照它印的步驟做完，不開任務清單、不另收尾。
    - hook 沒輸出時，接棒第一個指令用 Python 跑 `.bootstrap/handoff.py takeover`（要改檔加 `--claim "機器 ／ 工具 ／ session 名"`），不先讀別的檔；交棒照它印的步驟做。
    - 開場 `[facts]` 有不正常的值、程式停下，或有沒做完的工作要收，才讀 [`.bootstrap/handoff/`](.bootstrap/handoff/SKILL.md)。
15. session 命名：工具能改名才做。格式 `<符號>　MM.DD.HH｜<主題>｜<狀態>｜交棒<N>次`，符號後接一個全形空格。兩種狀態：`㊣` 工作中、`↗` 已交棒。
    - `MM.DD.HH` 用開場 `[facts]` 印的值，之後不改；主題 ≤10 字，還不知道寫 `待指派`；新 session 的 N 從 0 起算。
    - 開始工作改 `㊣`；依共用規則 13 只讀交棒只改為 `↗ 已交棒`，N 不變。一般交棒的 push 成功後才改 `↗`，N 加 1。是 `↗` 時收到任何新訊息，先改回 `㊣`，時間戳、主題與 N 不變。
    - 接棒與交棒的回覆各寫一行 `session：<實際標題>`；工具不能改名就寫 `session：不適用：<原因>；交棒<N>次`。
<!-- 共用制度結束 -->

## 專案專用

驗證器擋不到的寫在各條底下。[為什麼](docs/rationale.md#shared)

### 專用規則

1. 本 repo 約束文件為 v4：[目標](docs/design/goal.md)最高，他檔不得牴觸；[需求](docs/design/requirements.md)與[設計原則](docs/design/principles.md)全文約束；[實施計畫](docs/design/implementation.md)只約束路線、暫緩與取捨，不約束步驟；[路線圖](docs/roadmap.md)只約束「分期與退出條件」，進度不約束；[範本說明](src/kit/kit.md)第 2 節整節約束，效力低於目標、原則與需求，衝突時問使用者；[名詞表](docs/glossary.md)只約束用語，不定規則。理由與依據、待決事項、歷史紀錄不是約束文件。要偏離須先經使用者在聊天中決定、改檔並同 commit 記進[歷史紀錄](docs/history.md)，AI 只提案。新增或改變需求先問；與本檔衝突即停下回報。
    - 擋不到：改了約束文件卻沒記歷史。[為什麼](docs/rationale.md#rule-7)
2. 根目錄 `archive/` 是冷區：平常不讀，要回溯先經使用者同意。
    - 擋不到：AI 自己開檔讀封存區。[為什麼](docs/rationale.md#doc-roles)
3. 這是公開 repo（MIT）：不寫客戶／單位名稱、內部代號、本機絕對路徑。範本會發到每個專案，只放通用制度與佔位符，不放專案專屬內容（網址、docId、憑證檔名、業務規則）。
    - 擋不到：範本內容是不是專案專屬；本 repo 自己文件裡的絕對路徑、名稱與代號。提交前自己看 staged 內容。[為什麼](docs/rationale.md#rule-6)
4. 範本權威在 `src/kit/`。本檔共用制度標記間是 `src/kit/files/AGENTS.md.tmpl` 逐字副本，改範本後手動重貼，勿就地改。改 `src/kit/` 來源、`src/project_bootstrap/installer.py` 或 `tools/sync_project.py` 合併函式後，跑 `python3 -X utf8 tools/build_kit.py` 重生 `bootstrap.py`，來源與產物同 commit；勿手改 `bootstrap.py`，勿放回 `PROJECT-BOOTSTRAP.md`。[為什麼](docs/rationale.md#rule-1)
5. `VERSION` 是發布的版本號：共用檔改動要發給各專案才跳；分支平常不跳，同步到已部署專案或發布前再跳。跳版後的部署內容須有 macOS 完整驗證與 Windows 部署驗證通過紀錄，才推 `main`、打標籤或同步。共用檔檔頭 `source:` 標記一律等於 `VERSION`，由 `tools/build_kit.py` 寫入，不手寫。
    - 擋不到：該發布卻沒跳版。[為什麼](docs/rationale.md#rule-2)
6. 別處引用規則寫「共用規則 N」或「專用規則 N」，例外寫「例外 N」。[為什麼](docs/rationale.md#shared)
7. 本 repo 僅在 macOS 修改與驗證；Windows 僅為部署驗證（`tools/verify_bootstrap.py --deployed`）或使用者批准的產品實測接棒，只提交結果與 `HANDOFF.md`。驗證入口是 `python3 -X utf8 tools/verify_bootstrap.py`（非 `verify_state.py`），自動決定快速或完整，`--full` 強制完整。接棒跑一次、只記不修：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`。交棒與改約束文件的提交先跑 `--staged`，exit 0 才提交；其他中途提交不強制；`tools/repo_handoff.py` 自動決定。
    - 擋不到：Windows 上直接用 git 提交別的檔；手動提交時忘了跑；完整驗證漏列會改變結果的檔。[為什麼](docs/rationale.md#rule-4)
8. 跑 handoff-ab 或其他拿模型實測制度的批次之前，每批標明用途、情境、工具、平台與預計呼叫數，等使用者批准才跑；同一個決策的對照實測累計不超過 24 次呼叫，拆批不重設；只用訂閱額度；任一用量窗到 85% 就停，使用者逐批同意可放寬；不為制度維護常態並行多個 agent。
    - 擋不到：用途標錯、帳本沒推、Codex 首格用量。[為什麼](docs/rationale.md#cost)

### 例外

1. 開場與 push 前 hook：偏離部署結構的 `git-freshness.sh`、`pre-push-handoff.sh`、`ag-wrap.sh`。本 repo 用 `.claude/hooks/repo-git-check.sh`、`repo-pre-push.sh`（兩支範本逐字副本）與 `repo-ag-wrap.sh`；重查開場事實跑 `repo-git-check.sh`。
    - 擋不到：跑了不存在的 `git-freshness.sh`。[為什麼](docs/rationale.md#start)
2. handoff skill 與文件檢查：偏離共用規則 14 的 skill 位置，與必備的 `.bootstrap/handoff/`、其指標與文件檢查程式。本 repo 改讀全域 `~/.claude/skills/handoff/`（Codex 為 `~/.agents/skills/handoff/`），本機沒有就讀 [範本](src/kit/files/.bootstrap/handoff/SKILL.md.tmpl)，勿搬檔或憑記憶重刻；文件檢查由專用規則 7 驗證入口做，補裝由使用者決定。
    - 擋不到：全域副本比範本舊（只印提醒）。[為什麼](docs/rationale.md#what)
3. README 的協作方式：偏離「`README.md` 協作方式為產生區段」。段落照範本排，但協作方式手寫本 repo 版、不放標記；範本該段改了不必重貼，本 repo 改了自行核對指令與連結。
    - 擋不到：協作方式寫的指令或文件過期。[為什麼](docs/rationale.md#readme)
4. 覆核：偏離共用規則 1 的「工作中」與專用規則 7 的 Windows 限制。說「覆核」時不寫「工作中」，只提交 `docs/check/` 的報告；push hook 擋就停下問使用者。
    - 擋不到：改到報告以外的檔。[為什麼](docs/rationale.md#self-check)
5. 接棒與交棒：共用規則 14 的 hook 與程式，本 repo 用 `repo-handoff-turn.sh` 與 `tools/repo_handoff.py`。
    - 擋不到：模型沒照步驟做完。[為什麼](docs/rationale.md#handoff-turn)

### 按需讀取

| 什麼時候 | 讀哪份 |
|---|---|
| 合併分支、併 main | [B1 合併權限](src/kit/files/.bootstrap/handoff/mode-b.md.tmpl#b1-收斂到安全點) |
| 要改、質疑或想繞過某條規則 | [理由檔](docs/rationale.md) |
| 改範本或安裝程式、改 hook 訊息、重生 `bootstrap.py` | [kit-change](.claude/skills/kit-change/SKILL.md) |
| 把範本同步到已部署的專案 | [sync-projects](.claude/skills/sync-projects/SKILL.md) |
| 改驗證器或測試、新增規則、測 Windows | [verifier-change](.claude/skills/verifier-change/SKILL.md) |
| 換版、封存結案文件 | [version-archive](.claude/skills/version-archive/SKILL.md) |
| 交接快照怎麼寫拿不準 | [repo-handoff-snapshot](.claude/skills/repo-handoff-snapshot/SKILL.md) |
| 找檔案、某份文件回答什麼問題 | [ARCHITECTURE.md](ARCHITECTURE.md) |
| 工具或平台上指令失敗、行為不同，或要記新的環境差異 | [env.md](src/kit/files/.bootstrap/handoff/env.md.tmpl) |
