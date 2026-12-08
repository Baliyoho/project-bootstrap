---
name: version-archive
description: 本 repo 換版（新版約束文件成為權威、舊版殘留要清）或封存結案文件時讀。涵蓋驗證器的「版本更替」、需求檔頭「> 版本：N。」、路線圖「各期進度」期 1 列、vN_draft 草稿區、git mv 到 archive/ 與 archive/docs/README.md 索引、封存原件檢查、v2 封存程式。
---

# 換版與封存

## 什麼時候用

新一版約束文件要成為權威，或一份需求、計畫類文件結案或被取代時。`archive/` 平常不讀，見 [AGENTS.md](../../../AGENTS.md) 專用規則 2；文件的分工見 [ARCHITECTURE.md](../../../ARCHITECTURE.md)「找什麼看哪份」。[為什麼](../../../docs/rationale.md#doc-roles)

## 步驟

1. 換版：`AGENTS.md` 專用規則 1 改連新版（要使用者決定），驗證器的「版本更替」就開始擋舊版本名稱。
2. 現行區裡檔名、資料夾名或程式識別字帶舊版本號的東西，逐一刪除、`git mv` 到 `archive/`，或改成新版本的名稱，同時更新讀它們的程式與文件。
3. 舊版的約束文件搬進 `archive/docs/`，檔名加上舊版本號（例如 `requirements-v4.md`），免得跟新版同名；`docs/history.md` 不封存，接著記。
4. 封存結案文件：用 `git mv` 移到 `archive/docs/`，在它的[索引](../../../archive/docs/README.md)加一行；只把還有效的內容併進現行的約束文件。

[為什麼](../../../docs/rationale.md#doc-roles)

## 坑

- 驗證器從 `AGENTS.md` 連到的需求書（檔名含 requirements）讀現行版本：檔頭「> 版本：N。」那一行，或檔名的版本號；換版時改那一行，保留格式。
- 路線圖「各期進度」表要保留以「1」開頭的期 1 列：期 1 未退出時，上一版殘留列為過渡中、不算未達成；期 1 已退出才擋。版本號不小於現行的草稿區（`vN_draft/`）不掃。
- 程式與測試不讀封存區（`verify_bootstrap.py`「封存原件」守）。v2 的程式全部封存在 `archive/v2-*/`，不執行、不維護；要重新研究照各自的 README 在暫存目錄拼回。

[為什麼](../../../docs/rationale.md#dev-notes)

## 做完怎麼確認

照 [kit-change](../kit-change/SKILL.md)「做完怎麼確認」跑驗證器，看「版本更替」與「封存原件」兩項；換版那一步要在切換前、過渡中、退出後三種狀態各驗一次。[為什麼](../../../docs/rationale.md#rule-4)
