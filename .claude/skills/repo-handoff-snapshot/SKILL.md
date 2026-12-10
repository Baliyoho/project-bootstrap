---
name: repo-handoff-snapshot
description: 在本 repo 交棒、覆寫 HANDOFF.md 時讀。涵蓋本 repo 交接快照的寫法、懸置事項與待決事項 Q 編號的寫法、test_contradictions_repo 與驗證器對 HANDOFF.md 的檢查、期望快照與未驗證項目。交接程序本身在 handoff skill。
---

# 寫本 repo 的交接快照

## 什麼時候用

本 repo 交棒、把 `HANDOFF.md` 改成當下狀態時。交接程序本身在 handoff skill（本 repo 讀全域那份，見 [AGENTS.md](../../../AGENTS.md) 例外 2），這裡只寫本 repo 多出來的部分。[為什麼](../../../docs/rationale.md#snapshot)

## 步驟

1. 逐欄核對 `HANDOFF.md`、改成當下狀態（≤80 行；用編輯改過時的段落即可，不必整份重寫）：移除已完成的待辦；未知的事分清是現行故障還是歷史無法歸因；版本與驗證照實際結果寫；沒做完的寫明風險與續作步驟；收工清掉工作中標記。
2. 等使用者決定的事，先在[待決事項](../../../docs/design/open-questions.md)開 Q；懸置只列 Q 編號與一句話（沒有就寫 `- 無。`），不放進「下一步」。
3. 期望快照寫這一棒實跑的結果，沒跑的列進「未驗證」。驗證器已在背景跑全套 unittest，交棒不必另跑 `uv run --offline pytest`；它只多那三支要外部套件的測試，有改到相關檔才跑。
4. 提交與推送用 `python3 -X utf8 tools/repo_handoff.py commit -F - HANDOFF.md [其他檔]`：一次做完逐檔 stage、`--staged` 驗證、commit、push、再 fetch 印出 origin 上的「工作中」。它停下來時照它印的原因處理，不要改用 `git add -A`。

[為什麼](../../../docs/rationale.md#snapshot)

## 坑

- 驗證器只守必要欄位，不判斷待辦是否真的完成；`骨架版本` 要有且只有一列，等於 `VERSION`。
- `test_contradictions_repo` 讀 `HANDOFF.md`：「下一步」與懸置裡不要把已有裁定的 Q 編號跟等待決定的字樣寫在一起；懸置列的 Q 要在待決事項登記過。
- 要額外模型呼叫的探針先取得授權、只用訂閱額度（[AGENTS.md](../../../AGENTS.md) 專用規則 8）。

[為什麼](../../../docs/rationale.md#snapshot)

## 做完怎麼確認

照 [kit-change](../kit-change/SKILL.md)「做完怎麼確認」跑驗證器，看「本 repo 交接狀態」那一項；推送前 fetch，確認 origin 上的工作中標記確實是本 session。[為什麼](../../../docs/rationale.md#rule-4)
