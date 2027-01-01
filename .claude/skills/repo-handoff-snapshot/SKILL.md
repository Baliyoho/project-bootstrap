---
name: repo-handoff-snapshot
description: 本 repo 的 handoff 停下、或 HANDOFF.md 怎麼寫拿不準時讀；正常交棒照 hook 或 takeover 印的步驟做，不必讀（那段已不在對話裡才讀）。接棒也不必讀：對話裡有「[接棒] hook 已接棒完成」就已做完；沒有時第一個指令就跑 python3 -X utf8 tools/repo_handoff.py takeover --claim "Mac ／ Claude Code ／ ㊣　<MM.DD.HH>｜待指派｜工作中｜交棒0次"（機器與工具照實改），它自己換分支、快轉、印 HANDOFF.md 全文與等決定的 Q，不要先 cat HANDOFF.md 或看 --help。涵蓋本 repo 交接快照的寫法、懸置事項與待決事項 Q 編號的寫法、test_contradictions_repo 與驗證器對 HANDOFF.md 的檢查、期望快照與未驗證項目。交接程序本身在 handoff skill。
---

# 寫本 repo 的交接快照

## 什麼時候用

本 repo 交棒、把 `HANDOFF.md` 改成當下狀態時。交接程序本身在 handoff skill（本 repo 讀全域那份，見 [AGENTS.md](../../../AGENTS.md) 例外 2），這裡只寫本 repo 多出來的部分。[為什麼](../../../docs/rationale.md#snapshot)

## 步驟

1. 逐欄核對 `HANDOFF.md`、改成當下狀態（≤80 行；用編輯改過時的段落即可，不必整份重寫）：移除已完成的待辦；未知的事分清是現行故障還是歷史無法歸因；版本與驗證照實際結果寫；沒做完的寫明風險與續作步驟；「工作中」、交接時間與「交棒提交的驗證」由第 4 步的 `handoff` 改。
2. 等使用者決定的事，先在[待決事項](../../../docs/design/open-questions.md)開 Q；懸置只列 Q 編號與一句話（沒有就寫 `- 無。`），不放進「下一步」。
3. 期望快照寫這一棒實跑的結果，沒跑的列進「未驗證」；接下來幾棒碰不到的移到[路線圖](../../../docs/roadmap.md#長期未驗證)，不留在這裡每棒重讀。交棒提交那次 `--staged` 的判定由第 4 步的 `handoff` 寫進「交棒提交的驗證」那一行（驗證過了才寫、寫完再驗證一次才提交），不要手寫、也不要先猜（2026-12-10 猜成快速驗證，實際跑的是完整驗證），更不要為了寫快照先另跑一次；這一行以外的實跑結果照實寫。驗證器已在背景跑全套 unittest，交棒不必另跑 `uv run --offline pytest`；它只多那三支要外部套件的測試，有改到相關檔才跑。
4. 提交與推送用 `python3 -X utf8 tools/repo_handoff.py handoff --claim "<開工標記裡的機器 ／ 工具 ／ session 名>" -m "<訊息>" HANDOFF.md [其他檔]`：一次做完 fetch、確認 origin 上的「工作中」是自己（共用規則 13）、把「工作中」改回「無（已交棒）」、交接時間填當下、逐檔 stage、`--staged` 驗證（handoff skill 的 B1、B3、B4、B7 在本 repo 就是這一次）、把判定寫進「交棒提交的驗證」並再驗證一次、commit、push、再 fetch 印出 origin 上的「工作中」。這三處不要自己改。它停下來時照它印的原因處理，不要改用 `git add -A`。

**Claude Code 一次回話做完**：說「交棒」時 hook 會附上 `HANDOFF.md` 全文、剩餘位元組與步驟（[AGENTS.md](../../../AGENTS.md) 例外 5），照它做；要改步驟就改 `tools/handoff_turn.py` 的 `STEPS`。

**其他工具合成三次呼叫**（每多回一次話就重讀整段對話，交棒時一次約 20–50 萬 token；不為了更新任務清單、看 `--help` 或再確認一次而多回話）。步驟在 `takeover` 最後印的 `[handoff-steps]`，分支與 `--claim` 都填好了；要改步驟就改 `tools/repo_handoff.py` 的 `HANDOFF_STEPS`，這裡只補寫法：
1. 核對標記、改 `HANDOFF.md`、跑 `handoff` 放同一支 Bash，用 `&&` 接：標記不是自己的就停在第一段，不會改到檔（共用規則 13）。改法用 `--edit -` 從 heredoc 給，只寫那一行的開頭就好，有一條對不上就整批不套用。commit 訊息用 `-m "…"` 直接寫在參數裡，多行用 `$'…\n\n…'` 或給多個 `-m`，每個一段；heredoc 只留給 `--edit`，同一條指令只能有一段 heredoc；2026-12-10 兩段 heredoc 排反過一次。改動多、用編輯工具改比較穩時，才跟它分兩次。
2. push 成功後改 session 名（共用規則 15）；工具要求的收尾呼叫（例如 `wrap_up`）跟改名同一次送出。
3. 回報。

[為什麼](../../../docs/rationale.md#snapshot)

## 坑

- Windows 上（專用規則 7）：`takeover --claim` 只在部署內容等著驗時跑部署驗證；`commit`、`handoff` 只收 `HANDOFF.md`、`docs/deploy-verified.json` 與 handoff-ab 的結果檔，其他檔拒絕；`handoff` 自動帶上驗證紀錄，驗證只查 `HANDOFF.md`。macOS 要請 Windows 驗時，先跑 `tools/deploy_records.py verify` 並提交，否則 Windows 接棒不會跑。
- 接棒（專用規則 7）第一個指令就跑 `takeover`，例：`python3 -X utf8 tools/repo_handoff.py takeover --claim "Mac ／ Claude Code ／ ㊣　12.10.20｜待指派｜工作中｜交棒0次"`。它會換到「工作分支」、快轉到 origin、印出 `HANDOFF.md` 全文與等決定的 Q，所以不必先讀 `HANDOFF.md`、本檔、`mode-a.md` 或 `--help`，也不必把輸出轉到檔案再挑著看；它停下來（結束碼 3）才照印的原因去讀 `mode-a-stop.md`。機器欄 Windows 寫 `Windows`、Mac 寫 `Mac`，不寫電腦名；文件裡提到已部署專案也用通稱（公開 repo，專用規則 3）。要先載入改名工具的，載入跟它同一次送出（Codex 桌面版直接用 `set_thread_title`）。
- `--claim` 要寫開工標記裡的完整三段，逐段相同才算自己（2026-12-14 以前用包含比對，`s1` 能替 `s10` 交棒）。session 後來改過名的，照 origin 上「工作中」那一行寫，不照新標題；中途提交的 `commit` 也要帶。
- 發布時把工作分支併進 `main`、在 `main` 收尾，開工標記會同時留在兩條分支，交棒 hook 會擋（2026-12-27）。分支已完全併入 `main` 時：換回分支、`git merge --ff-only origin/main`，在那裡跑 `handoff`，成功後把 `main` 快轉到同一個 commit 並推上，兩邊的標記一次清掉。hook 這樣擋下時不會附對話壓縮的原始紀錄，壓縮過就自己核對使用者說過的話。
- `handoff` 在 `HANDOFF.md` 超過 9,840 位元組時停：上限 10,240，留 400 給下一棒的開工標記與驗證判定（2026-12-14 交出時沒超過，下一棒寫完標記就超過）。hook 叫模型寫到 9,000 以內，中間留給估不準的新內容；超過 8,000 就列出較大的行各佔多少。平常寫到 7 KB 左右：做某件事才用得到的注意事項放操作食譜，歷次測試只留最新一次。
- 驗證器只守必要欄位，不判斷待辦是否真的完成；`骨架版本` 要有且只有一列，等於 `VERSION`。
- `test_contradictions_repo` 讀 `HANDOFF.md`：「下一步」與懸置裡不要把已有裁定的 Q 編號跟等待決定的字樣寫在一起；懸置列的 Q 要在待決事項登記過。
- 要額外模型呼叫的探針先取得授權、只用訂閱額度（[AGENTS.md](../../../AGENTS.md) 專用規則 8）。

[為什麼](../../../docs/rationale.md#snapshot)

## 做完怎麼確認

看 `handoff` 印的 `[verify] 要跑：交棒提交` 與判定，以及最後印的 origin 上的「工作中」是「無（已交棒）」。不另跑驗證器、不用 grep 找通過的那一行：`--quiet` 只印沒過的項目，沒過 `commit` 就停。推送前的占用核對由 `handoff` 開頭的 fetch 與 `--claim` 比對做。[為什麼](../../../docs/rationale.md#rule-4)
