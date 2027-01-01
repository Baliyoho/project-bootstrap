# 封存索引

> 最後更新：2027-01-01（封存自檢報告 `checking-261224.md`）；前次 2026-12-24（封存自檢報告 `checking-261223.md`）；前次 2026-12-23（封存制度過時審查）；前次 2026-12-18（Q136 封存自檢報告 `checking-261218.md`）；同日前次（v4 發布後封存 Antigravity 計畫書，驗收紀錄移至 `experiments/handoff-ab/AGY-RESULTS.md`）；前次 2026-12-17（封存文件合規檢查與複查）；前次 2026-12-15（封存兩份結構檢查）；同日前次（封存 structure 提案檔）；前次 2026-12-14（封存四份 v4 過程稿）；前次 2026-11-18（資料夾從 `docs/archive/` 搬到根目錄冷區 `archive/docs/`，需求決策書 v3 Q45）；前次同日（資料夾從 `docs/history/` 改名 `docs/archive/`，需求決策書 v3 Q44；`docs/history/` 改放可以自由查的熱歷史）；前次 2026-11-17（加 handoff-ab 的改進計畫與 ARCHITECT 的結構變更紀錄）；前次同日（建立：根目錄 19 份結案或被取代的需求與計畫類文件封存到這裡）
> **平常不讀，要回溯歷史先經使用者同意**（需求決策書 v3 Q39）。程式與測試不得引用這裡任何檔，`verify_bootstrap.py`「封存原件」會擋。現行的約束文件是 v4 那組，見 [AGENTS.md](../../AGENTS.md) 專用規則 3（2026-12-07 起；v3 的決策書與計畫也已封存在這裡）。
> 除了 v2 決策書逐位元組凍結，其餘檔搬來時只把連到根目錄的相對連結改成 `../../`，內文不改；檔內的「權威版」「待決」「未採納」都是當時的狀態。

## 決策書與需求定義

| 檔案 | 是什麼 | 何時結案 | 結論落在哪裡 |
|---|---|---|---|
| [requirements-decision-v2.md](requirements-decision-v2.md) | 需求決策書決策版本 2，含 Q1–Q31 與逐條否決理由 | 2026-11-17 退休，凍結原件（v3 Q39） | 51 個需求 ID 沿用到 v3 第 4 節 |
| [project-bootstrap-requirements-history.md](project-bootstrap-requirements-history.md) | 需求定義 v1 到 v3.10 的全文與修訂理由 | 2026-11-06 封存，由決策版本 2 取代 | 需求 ID 到 v3.10 為止的來歷；現行條文在 v3 第 4 節 |
| [project-bootstrap-requirements-decision-v3.md](project-bootstrap-requirements-decision-v3.md)、[project-bootstrap-requirements-v3-history.md](project-bootstrap-requirements-v3-history.md) | 需求決策書 v3 與它的歷史紀錄（修改紀錄、已決的 Q32–Q61） | 2026-12-07 v4 期 1 封存，由 v4 的目標、需求與設計原則取代 | 需求 ID 拆分與退役見 v4 的需求與歷史紀錄；現況索引 2026-12-07 遷到 v4 |
| [project-bootstrap-implementation-plan-v3.md](project-bootstrap-implementation-plan-v3.md)、[project-bootstrap-implementation-v3-history.md](project-bootstrap-implementation-v3-history.md) | 實施計畫 v3 與它的歷史紀錄：路線選擇、三期、非目標 | 2026-12-07 v4 期 1 封存，由 v4 的實施計畫取代 | v4 實施計畫的分期與「暫緩與另案」；放棄的路線在 v4 歷史紀錄 |

## 需求來回討論（2026-11-04 到 11-06）

每一輪的結論都寫回了當時的需求定義，所以結論落在需求歷史原件的對應版本，ID 沿用到 v3。

| 檔案 | 是什麼 | 何時結案 | 結論落在哪裡 |
|---|---|---|---|
| [project-bootstrap-requirements-review-2026-11-04.md](project-bootstrap-requirements-review-2026-11-04.md) | Q1–Q7 審閱意見 | 2026-11-04 | 需求定義 v2 |
| [project-bootstrap-requirements-review-reply-2026-11-04.md](project-bootstrap-requirements-review-reply-2026-11-04.md) | 對 Q1–Q7 的逐項評估回覆 | 2026-11-04 全部採納 | 需求定義 v2 |
| [project-bootstrap-requirements-response-2026-11-04-2230.md](project-bootstrap-requirements-response-2026-11-04-2230.md) | 對 v2 修訂的再評估（S1–S6） | 2026-11-04 | 下一列的回覆 |
| [project-bootstrap-requirements-response-reply-2026-11-04-2310.md](project-bootstrap-requirements-response-reply-2026-11-04-2310.md) | 對 S1–S6 與六條校正的逐項回覆 | 2026-11-05 | 需求定義 v3 |
| [project-bootstrap-requirements-response-review-2026-11-05-0927.md](project-bootstrap-requirements-response-review-2026-11-05-0927.md) | 第三輪審閱 | 2026-11-05 | 下一列的回覆 |
| [project-bootstrap-requirements-response-review-reply-2026-11-05-1545.md](project-bootstrap-requirements-response-review-reply-2026-11-05-1545.md) | 對第三輪審閱的回覆與 v3 採納紀錄 | 2026-11-05 | 需求定義 v3 |
| [project-bootstrap-requirements-response-review-2026-11-05-1606.md](project-bootstrap-requirements-response-review-2026-11-05-1606.md) | 對需求 v3 的審閱 | 2026-11-05 | 下一列的回覆 |
| [project-bootstrap-requirements-response-review-reply-2026-11-05-1620.md](project-bootstrap-requirements-response-review-reply-2026-11-05-1620.md) | 對 1606 的回覆與 v3.1 採納紀錄 | 2026-11-05 | 需求定義 v3.1 |
| [project-bootstrap-requirements-response-review-2026-11-05-1632.md](project-bootstrap-requirements-response-review-2026-11-05-1632.md) | v3.1 的五項定向審閱 | 2026-11-05 採納 | 下一列的回覆 |
| [project-bootstrap-requirements-response-review-reply-2026-11-05-2150.md](project-bootstrap-requirements-response-review-reply-2026-11-05-2150.md) | 對 1632 的回覆與 v3.2 採納紀錄 | 2026-11-05 | 需求定義 v3.2 |
| [project-bootstrap-requirements-final-review-2026-11-05-2214.md](project-bootstrap-requirements-final-review-2026-11-05-2214.md) | v3.2 最後審閱與五項修改指令 | 2026-11-06 實作 | 需求定義 v3.3 |
| [project-bootstrap-requirements-completeness-audit-2026-11-06.md](project-bootstrap-requirements-completeness-audit-2026-11-06.md) | 功能完整性複查，八項候選缺口 C01–C08 | 2026-11-06 定案 | 需求定義 v3.10，見需求歷史原件「已定案（原待決）：功能完整性複查的八項候選缺口」 |

## 結構紀錄

| 檔案 | 是什麼 | 何時結案 | 結論落在哪裡 |
|---|---|---|---|
| [rationale-history.md](rationale-history.md) | 理由檔的歷史紀錄：被取代的理由、2026-11-18 拆分前的理由原文、v3 以前的帶日期經過 | 2026-12-07 v4 期 1 封存；還在用的理由早已在理由檔 | 現行理由在 `docs/rationale.md`；之後被取代的理由記進歷史紀錄 |
| [architect-log.md](architect-log.md) | ARCHITECT.md 開頭原本的逐次結構變更紀錄（2026-08-05 到 2026-11-17） | 2026-11-17 搬出，ARCHITECT 改成只寫現況 | 現況在 ARCHITECT.md；之後的變更看 Git 歷史 |

## 查核、計畫與設計

| 檔案 | 是什麼 | 何時結案 | 結論落在哪裡 |
|---|---|---|---|
| [checking-261224.md](checking-261224.md) | 2026-12-24 依 `self-check` 食譜跑的本 repo 與暫存部署骨架結構與文件自檢報告，18 項（原在 `docs/check/`） | 2026-12-24 結案（C-04 不改，其餘已改），2027-01-01 依使用者指示封存 | 歷史紀錄 2026-12-24「自檢報告 C-02 到 C-18 直接修，做法由 AI 代選」與「名詞表加『骨架』，自檢報告動到範本的四項在分支完成」，以及 Q152 |
| [checking-261223.md](checking-261223.md) | 2026-12-23 依 `self-check` 食譜跑的本 repo 與暫存部署骨架結構與文件自檢報告，18 項（原在 `docs/check/`） | 2026-12-23 結案（C-01 到 C-17 已改、C-18 不改），2026-12-24 依使用者指示封存 | 歷史紀錄 2026-12-23「自檢報告 C-01 到 C-16 直接修，不做覆核」與 Q148 |
| [checking-261218.md](checking-261218.md) | 2026-12-18 依 `self-check` 食譜跑的本 repo 與暫存部署骨架結構與文件自檢報告（原在 `docs/check/`） | 2026-12-18 結案，依 Q136 (a) 封存 | 採用項目已併入 v4 發布前修訂；封存決定見歷史紀錄 Q136 |
| [add-agy-back-plan.md](add-agy-back-plan.md) | 把 Antigravity（CLI 與桌面 App）加回支援清單的計畫書（原 `docs/add-agy-back/plan.md`） | 2026-12-18 驗收結束，依同日使用者裁定於 v4 `v2026-12-18` 發布後封存 | 裁定在歷史紀錄 Q119–Q135；現行規格在 v4 需求、實施計畫與範本說明；驗收紀錄移至 `experiments/handoff-ab/AGY-RESULTS.md` |
| [checking-261217.md](checking-261217.md) | 2026-12-17 以 `docs/design/` 為標準的本 repo 文件合規檢查：實質不合規 6 項、未宣告偏離 4 項、期 5 過渡差異 4 項與建議順序（原在 `docs/check/`） | 2026-12-17 同意的已改、三項由使用者裁定、不採用的寫明理由，同日封存 | commit 41efa0d 的訊息；裁定見歷史紀錄 2026-12-17「文件合規檢查的三項裁定」；期 5 過渡差異照實施計畫「v4 生效時要一起做的事」 |
| [checking-261217-review.md](checking-261217-review.md) | 同日第二份合規複查，含實裝骨架、整理候選與逐項複核 | 2026-12-17 依使用者指示封存 | A1 見 33525f2，A2–A4、B1、B3 與候選 4 見 03527df。B2 仍由 [Q134](../../docs/design/open-questions.md) 追蹤。 |
| [project-bootstrap-audit.md](project-bootstrap-audit.md) | 第三方查核 F01–F16（查核編號，不是需求 ID） | 2026-11-03：15 條修正，F12 完成協調邊界 | 唯一沒做的原子 claim 在實施計畫 v3 第 4 節（F12、F25） |
| [project-bootstrap-audit-progress.md](project-bootstrap-audit-progress.md) | 上一列 16 條的處理進度 | 2026-11-03 | 同上 |
| [project-bootstrap-reaudit-2026-11-03.md](project-bootstrap-reaudit-2026-11-03.md) | 第二輪複審 R01–R09 | 2026-11-03 修完（`4cd9262`、`a762ad1`） | 修正在程式與驗證器裡，沒有留下待辦 |
| [project-bootstrap-skill-split-design.md](project-bootstrap-skill-split-design.md) | handoff skill 依模式拆分的設計與實測 | 2026-11-10 寫進部署包（當時的 Q9 (a)） | F22；字元上限後來由 v3 的 D11 行數預算取代 |
| [project-bootstrap-efficiency-plan.md](project-bootstrap-efficiency-plan.md) | 效率改進提案：接棒分流、驗證分層、必讀精簡、來源與產物分離 | 2026-11-17 由實施計畫 v3 取代 | 驗證分層與沿用結果在實施計畫 v3 第 4 節（F22、F24），還成立的非目標在第 5 節；「接棒 5 分鐘內」使用者不再要（F22 只照 D11） |
| [project-bootstrap-implementation-plan.md](project-bootstrap-implementation-plan.md) | v2 時代的實現規劃：技術棧、51 項映射、P0–P5 | 2026-11-17 使用者判定 P0–P5 不算數 | 實施計畫 v3 第 2 節的否決路線 |
| [handoff-ab-optimization-plan.md](handoff-ab-optimization-plan.md) | handoff-ab 的交接棒執行與量測改進計畫（原 `experiments/handoff-ab/OPTIMIZATION-PLAN.md`） | 2026-11-15 兩階段做完，結果在 `experiments/handoff-ab/PHASE2-RESULTS.md`；2026-11-17 封存 | 怎麼跑搬進 `experiments/handoff-ab/README.md`「純任務 A/B 與後續探針」；量測對應 F22、F24 |
| [correct_for_v4.md](correct_for_v4.md) | v4 草稿三輪自我完備性檢查（r1–r3 的 Q 與 A）：Codex 提問、Opus 逐項複核與修法 | 2026-12-06 三輪處理完，期 1 開工後封存 | 修正與裁定記在 v4 的歷史紀錄（2026-12-06 各筆） |
| [target-shape.md](target-shape.md) | v4 草稿零件「部署目標形狀」：安裝程式、共用協作文件與完整結構表的草稿，從需求決策書 v3 第 4、5 節拆出 | 2026-12-06 封存，內容已併進 v4 的共用協作文件結構 | v4 的共用協作文件結構；幾個標題是 v4 歷史紀錄的連結錨點 |
| [governance.md](governance.md) | v4 草稿零件「文件權威與變更」，從需求決策書 v3 檔頭與第 7、8 節拆出 | 2026-12-06 封存，內容已併進 v4 文件組 | v4 的設計原則、需求與歷史紀錄（2026-11-23「設計原則整理時丟掉的內容」） |
| [design-principles.md](design-principles.md) | v4 草稿零件「協作系統的設計原則」，從原則草稿拆出 | 2026-12-06 封存，由 v4 的設計原則取代 | v4 的設計原則 |
| [collaboration-system-principles-draft.md](collaboration-system-principles-draft.md) | 協作系統的前提、效用與設計原則（共識草稿），原放根目錄 | 2026-12-07 封存，已整合進 v4 | v4 的目標與設計原則；整合時丟掉的內容記在 v4 歷史紀錄「整合時移出的內容」 |
| [handoff-efficiency-plan.md](handoff-efficiency-plan.md) | 接棒、交棒效率改進方案（原 `docs/design/temp/plan.md`） | 2026-12-11 各項做完或決定不做，2026-12-14 封存 | 歷史紀錄 Q76–Q81；基準與複測在 `experiments/handoff-efficiency/baseline.md` |
| [verifier-layering-plan.md](verifier-layering-plan.md) | 驗證器分快速與完整兩層的規劃（原 `docs/design/temp/verifier-plan.md`） | 2026-12-10 兩階段做完，2026-12-14 封存 | 歷史紀錄 Q79、`AGENTS.md` 專用規則 7；使用者決定先不做的加速方向只記在這份的「以後可以改進的方向」 |
| [本 repo 檔案結構檢查.md](<本 repo 檔案結構檢查.md>) | 2026-12-15 本 repo 檔案結構檢查 A1–C10、五項裁定與 Opus 回應、逐項執行欄（原在 `docs/`） | 2026-12-15 使用者決定退役 | 裁定在歷史紀錄 Q105–Q113；未定論的併進 `docs/結構檢查待定.md` |
| [部署出檔案結構檢查.md](部署出檔案結構檢查.md) | 部署出去的檔案逐檔審查、檢查缺口 A1–A6、實測證據、架構選項 B1–B5，附 Opus 審核、複核與 astra 執行欄（原在 `docs/`） | 2026-12-15 使用者決定退役 | 修正在程式、測試與 CHANGELOG 12-15；未定論的併進 `docs/結構檢查待定.md` |
| [改進建議261214.md](改進建議261214.md) | 2026-12-14 整體審查的 17 項發現（原在 `docs/design/temp/`） | 2026-12-14 17 項都做好，同日封存 | 歷史紀錄 2026-12-14 各筆；修正在程式與測試裡 |
| [handoff-efficiency-optimisation.md](handoff-efficiency-optimisation.md) | Codex 提的接棒、交棒效率方案 r1、r2（原 `docs/design/temp/optimisation.md`） | 2026-12-14 使用者決定 r2 不做，同日封存 | r1 在歷史紀錄 Q81，r2 在 Q95 |
| [structure-proposals.md](structure-proposals.md) | 共用協作文件結構待裁定的十欄提案（原 `docs/design/structure.md`） | 2026-12-09 提案都已裁定，2026-12-15 使用者決定封存 | 範本說明 `src/kit/kit.md` 第 2 節 |
| [system-obsolescence-review-261223.md](system-obsolescence-review-261223.md) | 對照三個工具的現況審查共用制度哪些過時，八項建議（原 `docs/check/`） | 2026-12-23 第 1–7 項做完並發布、第 8 項另案，同日封存 | 歷史紀錄 Q144、Q145 與同日三筆；第 8 項與沒跑的實測在實施計畫「暫緩與另案」 |
