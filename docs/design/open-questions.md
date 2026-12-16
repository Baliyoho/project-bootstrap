# 待決事項

> 最後更新：2026-12-16
> v4 文件組的一份。回答「現在有哪些事等使用者決定」。編號接續 v3 的登記，下一個是 Q121；整合時發現、還沒編號的列在最後。

每筆怎麼寫、決定後搬到哪，見[文件指南的本檔一節](../doc-guide.md#docsdesignopen-questionsmd)。

## 已登記

### Q120 Antigravity 預設 auto 模式擋本機提交，部署文件怎麼寫

- **登記**：2026-12-16
- **起因**：macOS CLI 實測，預設 auto 模式的終端沙箱擋 `.git` 寫入，allow 規則解不開；離開 auto 並允許 `command(git commit)` 才能提交（[計畫書](../add-agy-back/plan.md#macos-cli-本機提交的權限對照2026-12-16)）。部署包不寫使用者層權限（Q119 A6），開工標記與交棒都要提交。
- **選項**：(a) env.md 與能力表寫明離開 auto 模式、逐次核准或自設 allow 規則；(b) 能力表記未達成，Antigravity 只支援到推既有提交；(c) 另想做法（例如安裝時提示使用者設定）。
- **影響**：1／F14、2／F15（D4）、D6 首次建制、13／F47 能力表。
- **狀態**：待使用者決定。

已決定的事項在[歷史紀錄](../history.md)的「決策紀錄」，v3 時期的在封存的需求決策書 v3 歷史紀錄（`archive/docs/project-bootstrap-requirements-v3-history.md`，冷區，回溯先經使用者同意）。

## 還沒編號

- 無。
