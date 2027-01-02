# 待決事項

> 最後更新：2027-01-02
> v4 文件組的一份。回答「現在有哪些事等使用者決定」。編號接續 v3 的登記，下一個是 Q161；整合時發現、還沒編號的列在最後。

每筆怎麼寫、決定後搬到哪，見[文件指南的本檔一節](../doc-guide.md#docsdesignopen-questionsmd)。

## 已登記

### Q159：交接程式固定輸出 UTF-8 的修正，什麼時候跳版發布

- **登記**：2027-01-02，AI 提出；使用者說先去 Windows 驗。
- **起因**：修正在分支 `fix/handoff-utf8`，沒跳版。版本號寫在部署內容裡，跳版後兩個平台都要再驗一次。
- **選項**：(a) Windows 驗過就跳版發布，同步 10 個專案；(b) 驗過先併 `main`，不跳版，等下一批改動一起發；(c) 留在分支，等下一批。
- **AI 建議**：(a)，免得分支放久忘記。不急：只讓 Codex 在 Windows 多讀一次檔，寫進去的內容沒壞。
- **影響**：`.bootstrap/handoff.py` 範本、`bootstrap.py`、10 個部署專案。
- **狀態**：待使用者決定。

### Q160：Codex、Antigravity 也用 hook 在模型開始前接棒，先做哪個、批不批准實測

- **登記**：2027-01-02，AI 提出；使用者同意寫進待決、交給 Mac 下一批做，不併進 `fix/handoff-utf8` 這次修正。
- **起因**：Claude Code 由 hook 接棒約 2.7 秒，另兩個工具由模型自己跑，那一步各約 7 秒，估計每次能省約 4 秒（未驗證）。官方文件寫明兩個工具都做得到，還沒實測；對照表、要改的地方與來源在 `experiments/handoff-ab/V4-RESULTS.md` 最後一節。
- **選項**：(a) 兩個工具都做；(b) 先做 Antigravity，Codex 等下次本來就要改接線時再做；(c) 先做 Codex；(d) 都不做，維持現況。
- **代價**：Codex 的接線一改，每個專案在每台機器都要重新審核信任，沒審過 hook 就不跑；[實施計畫](implementation.md)暫緩的「Codex 的 push hook 加 `matcher`」要一起做，才只需審核一次。Antigravity 的 hook 每次呼叫模型前都會跑，要限定只在第一次動作。
- **要先實測**（用訂閱額度，跑之前另外批准）：Antigravity 的 `invocationNum` 在同一段對話第二則訊息會不會從 0 重算；Codex 審核信任後 hook 是否真的會跑、輸出有沒有完整進入對話；hook 裡的推送會不會被沙箱擋；實際省下的時間。
- **影響**：`handoff_turn.py` 範本與本 repo 對應的程式、兩個工具的 hook 接線、範本說明、10 個部署專案；F10b、D3。
- **狀態**：待使用者決定範圍與實測額度。

已決定的事項在[歷史紀錄](../history.md)的「決定紀錄」，v3 時期的在封存的需求決策書 v3 歷史紀錄（`archive/docs/project-bootstrap-requirements-v3-history.md`，冷區，回溯先經使用者同意）。

## 還沒編號

- 無。
