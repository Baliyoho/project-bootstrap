# 文件合規檢查（2026-12-17）

> 最後更新：2026-12-17
> 本檔記錄 2026-12-17 以 `docs/design/` 規格文件為基準，對本 repo 現行文件（不含冷區 `archive/`）進行唯讀合規檢查的結果與後續處理建議。

## 檢查基準與總體判定

- **比對標準**：[目標](../../docs/design/goal.md)、[設計原則](../../docs/design/principles.md)、[需求](../../docs/design/requirements.md)、[實施計畫](../../docs/design/implementation.md)、[理由與依據](../../docs/design/spec-rationale.md)，以及由其授權細化的[範本說明第 2 節](../../src/kit/kit.md#2-檔案結構與文件規定)、[文件指南](../../docs/doc-guide.md)與[名詞表](../../docs/glossary.md)。
- **查核基準 commit**：`724313a`（分支 `v4_draft`）。
- **總體判定**：**未達成**（機械驗證器快速驗證 57／57 通過，但人工與腳本細查出實質不合規、未宣告的結構／格式偏離，另區分已列管於期 5 生效清單的過渡差異）。

## 一、已合規項目（通過）

- **常態入口預算（41／F22）**：
  - [AGENTS.md](../../AGENTS.md)：82 行（上限 100）、12,220 位元組（上限 12,288，剩餘 68 位元組）；共用制度段 32 行（上限 40）、4,639 位元組（上限 6,144）。
  - [HANDOFF.md](../../HANDOFF.md)：72 行（上限 80）、8,741 位元組（上限 10,240）。
  - [CLAUDE.md](../../CLAUDE.md)：1 行（`@AGENTS.md`）。
- **需求 ID、項次與狀態表對齊**：[需求](../../docs/design/requirements.md)全部 69 列項次（1–69）連號無缺；所有 F ID 與[需求狀態表](../../docs/status.json)一一對應且項次相符；[實施計畫](../../docs/design/implementation.md#需求對照表)需求對照表完整涵蓋所有 F／D ID。
- **約束文件歷史配對（51／F51）**：檢視最近 40 筆 commit，未同時改 `docs/history.md` 的僅有只更新 `docs/roadmap.md` 進度列的提交（依 `AGENTS.md` 專用規則 1，進度不屬約束範圍）。
- **文件指南覆蓋與名詞表英文註記**：`docs/` 底下所有非共用 `.md` 皆列於[文件指南](../../docs/doc-guide.md#專案文件)「專案文件」；[名詞表](../../docs/glossary.md)全部詞條皆附對應英文名稱（原則 9）。

## 二、實質不合規（未達成，未列管於例外或期 5 清單）

### 1. `docs/design/open-questions.md` 滯留已決定事項，且 Q123／Q124 漏記進歷史紀錄

- **對象**：[待決事項](../../docs/design/open-questions.md)（Q123–Q126、Q130–Q132）與[歷史紀錄](../../docs/history.md)。
- **違反規格**：[設計原則](../../docs/design/principles.md)原則 4、原則 6；[文件指南](../../docs/doc-guide.md#docsdesignopen-questionsmd)（「不放已決定的事，決定後完整紀錄搬到 `docs/history.md` 的『決策紀錄』，這裡刪掉」）。
- **現況**：現行登記的 Q123、Q124、Q125、Q126、Q130、Q131、Q132 狀態全部為「已決定」，卻仍留在待決事項未移除；其中 **Q123、Q124 在 `docs/history.md` 查無紀錄**，其餘五筆已在歷史紀錄。

### 2. `docs/design/spec-rationale.md`「規則帳」未登記 Q132 對常態入口的新增條文與對照實測

- **對象**：[理由與依據](../../docs/design/spec-rationale.md#規則帳)「共用規則 1」列，以及[理由檔範本](../../src/kit/files/docs/rationale.md.tmpl)。
- **違反規格**：[需求](../../docs/design/requirements.md) 54／D10（新規則須記反例、模型、工具、日期；列入常態入口須有符合 D14 的對照實測結果）；[實施計畫](../../docs/design/implementation.md#i13-證據表與規則帳) I13。
- **現況**：2026-12-17 Q132 在常態入口（`AGENTS.md` 共用規則 1）新增「（落後時同步後重讀 `HANDOFF.md`）」，但「規則帳」共用規則 1 仍停留在 2026-10-30 舊紀錄、對照結果仍寫「未驗證」，未補記 Q132 的反例（Antigravity CLI 1.5.25、Gemini 4 Hydrogen Low、2026-12-17）與前後對照結果；部署範本 `docs/rationale.md.tmpl` 的共用規則 1 亦未補述快轉後未重讀事故。

### 3. `src/kit/kit.md` 第 2 節與 `docs/doc-guide.md` 存在破句、錯誤章節引用與條文自相矛盾

- **對象**：[範本說明第 2 節](../../src/kit/kit.md#2-檔案結構與文件規定)、[文件指南](../../docs/doc-guide.md)、[文件指南範本](../../src/kit/files/docs/doc-guide.md.tmpl)、[建置腳本](../../tools/build_kit.py)。
- **違反規格**：[設計原則](../../docs/design/principles.md)原則 3、原則 6.2／6.3；[需求](../../docs/design/requirements.md) 46／F53；範本說明通則 2。
- **現況**：
  - **產生區段破句（已進部署範本）**：`tools/build_kit.py` 的 `deployable()` 剝離 `kit.md` 裡的 `F34` 後，在 `docs/doc-guide.md`（L384）與 `src/kit/files/docs/doc-guide.md.tmpl`（L384）留下殘句「`寫在 AGENTS.md「專案專用」的「例外」小節（ 的承擔）。`」。
  - **指向不存在的章節**：`docs/doc-guide.md`（L5）檔頭註解寫見「`ARCHITECTURE.md「協作文件之間」`」，但 [ARCHITECTURE.md](../../ARCHITECTURE.md#共用結構) 實際節名是「共用結構」。
  - **同節自相矛盾與事實錯誤**：`kit.md`（L501，同步產出至 `docs/doc-guide.md` L388）對 handoff skill 的「回答什麼」寫「某條規則背後出過什麼事」，與同節 6 行後「不放什麼：規則的理由與關鍵事故（`docs/rationale.md`）」直接矛盾；L504 仍誤寫「session 命名細則放入口的命名一節」，實際已位於 `mode-b.md`（見 [SKILL.md.tmpl](../../src/kit/files/.claude/skills/handoff/SKILL.md.tmpl)「session 命名」一節）。
  - **現況規格夾雜改動口吻**：`kit.md` 與 `docs/doc-guide.md` 的各檔「機械檢查」與 `CLAUDE.md`「不放什麼」多處殘留「新增一項：…」「現行範本那段 HTML 註解拿掉」「第 12 項拿掉對 handoff 的排除」等改動經過語句。

### 4. `docs/add-agy-back/plan.md` 缺日期標頭、事實矛盾且定位漂移

- **對象**：[Antigravity 計畫書](../../docs/add-agy-back/plan.md)。
- **違反規格**：[設計原則](../../docs/design/principles.md)原則 3、4、5、6；[文件指南](../../docs/doc-guide.md#docsadd-agy-backplanmd)（不放決定本身、能力表實測結果、進度；決定後結論搬進對應文件，本檔刪掉或封存；專案文件預設須有 `最後更新：YYYY-MM-DD` 標頭）。
- **現況**：
  - 前 10 行缺 `最後更新：YYYY-MM-DD` 標頭（僅寫 `> 2026-12-15 起草`）。
  - 第 9 行仍寫「本 repo 沒有加 Antigravity 接線」，與 2026-12-17 已加上 `.agents/hooks.json` 與 `repo-ag-wrap.sh`（[歷史紀錄](../../docs/history.md#決策紀錄)、`AGENTS.md` 例外 1）直接矛盾。
  - 已累積至 745 行（57 KB）成為 Antigravity 實測總紀錄，並被 `HANDOFF.md`、`docs/roadmap.md`、`docs/status.json`、`docs/design/spec-rationale.md` 引用，與 `doc-guide.md` 定義的臨時計畫書角色不符。

### 5. `docs/roadmap.md` 的 D2 判定混用與期 4 進度漏列 Antigravity 缺口

- **對象**：[路線圖](../../docs/roadmap.md#各期進度)與[項目表](../../docs/roadmap.md#項目)。
- **違反規格**：[需求](../../docs/design/requirements.md) 12／D2（已有證據未滿足標「未達成」，證據不足標「未驗證」）、31／F52（能從路線圖說出各期進度與缺口）、59／F3。
- **現況**：
  - 項目表 I1–I14 全部一律標為「未達成」，將「尚未核對／尚缺驗證」（如 I2「待依驗收欄核對整項狀態」、I4／I5／I6／I8／I10 僅缺未驗證項）與「已有失敗證據」混用；不排期的「想要」項目 I14 亦標為「未達成」。
  - 「各期進度」期 4（L42）只寫「還差 54／D10 的撤規則對照與使用者裁定」，漏列期 4 退出條件（L30）已納入的 Antigravity Windows 驗收缺口（F10b、F14、F15、F42a、F56）。

### 6. `docs/design/implementation.md` 違反自身檔頭的連結規則

- **對象**：[實施計畫](../../docs/design/implementation.md)檔頭（L4）與正文（L174、L181、L183、L275）。
- **違反規格**：[設計原則](../../docs/design/principles.md)原則 3；本檔檔頭自定規則（「本檔只連結目標、設計原則、需求三份……`src/kit/kit.md` 第 2 節本檔只寫路徑、不連結」）。
- **現況**：正文出現四處違規連結，包含 L181 直接連向 `src/kit/kit.md#2-檔案結構與文件規定`，以及 L174（`AGENTS.md`）、L183（`docs/glossary.md`）、L275（`docs/roadmap.md`）。

## 三、未宣告的結構、命名與用語偏離

1. **本 repo `AGENTS.md` 缺五條「按需讀取」共用列且未列例外（49／F34、53／D6）**：對照 [AGENTS.md.tmpl](../../src/kit/files/AGENTS.md.tmpl)，本 repo [AGENTS.md](../../AGENTS.md#按需讀取) 缺少 `README.md`、`docs/roadmap.md`、`docs/history.md`、`docs/glossary.md`、`docs/doc-guide.md` 等共用列（僅由 `ARCHITECTURE.md` 轉接），未於「例外」宣告；且全檔距 12 KiB 上限僅剩 68 位元組。
2. **`docs/` 檔名規則偏離（[範本說明](../../src/kit/kit.md#放哪裡怎麼命名)）**：[結構檢查待定](../../docs/check/structure-pending-261215.md)（查核時原路徑 `docs/結構檢查待定.md`）為 `docs/` 下非「全小寫英文＋連字號」檔名，未列例外（雖為用完即刪的臨時檔）。
3. **現況文件與範本細節過期／用語不一致（原則 6、原則 7、12／D2）**：
   - [mode-b.md.tmpl](../../src/kit/files/.claude/skills/handoff/mode-b.md.tmpl)（L120）交接模板仍寫「`未能查的層級寫 SKIPPED 與原因`」，未對齊 D2／共用規則 12 的「未驗證」；同檔 L89 仍寫「覆寫」，未完全對齊 Q74 後的「逐欄核對、改成當下狀態」。
   - [kit.md](../../src/kit/kit.md) 3.28（L851）仍寫「Windows 正式接線待驗」，與 2026-12-16 Windows CLI／App D2／D3 正式接線通過紀錄衝突；同檔 L25 與 L41 殘留舊查核報告編號 `(F10)`、`(F15)`，與需求 ID F10／F15 同名異義（違反原則 7）。
   - [CHANGELOG.md](../../CHANGELOG.md)（L94）含壞錨點連結 `[為什麼](docs/rationale.md#rule-N)`（範例字串未放反引號內）。
   - 另缺 `最後更新：YYYY-MM-DD` 標頭：[kit.md](../../src/kit/kit.md)、[PHASE2-RESULTS.md](../../experiments/handoff-ab/PHASE2-RESULTS.md)、[baseline.md](../../experiments/handoff-efficiency/baseline.md)。
4. **實驗結果檔索引粒度**：`experiments/handoff-ab/` 下的 `CODEX-RESULTS.md`、`PHASE2-RESULTS.md`、`RESULTS.md`、`ROUND2.md`、`V4-RESULTS.md` 未個別列在 [ARCHITECTURE.md](../../ARCHITECTURE.md)，僅由目錄連結至 [experiments/handoff-ab/README.md](../../experiments/handoff-ab/README.md) 轉接。

## 四、已列管於期 5 生效清單的過渡差異（已知，尚未對齊）

以下差異已列在[實施計畫「v4 生效時要一起做的事」](../../docs/design/implementation.md#v4-生效時要一起做的事)與 [ARCHITECTURE.md](../../ARCHITECTURE.md#共用結構)，不歸為未列管漂移，但目前尚未完成遷移：

- **舊名詞殘留**：`部署包`、`碰到才讀`、`權威分支` 仍散見於 `AGENTS.md`、`ARCHITECTURE.md`、`docs/rationale.md`、`src/kit/kit.md` 與各 `.tmpl` 範本檔頭，尚未統一換成「範本」「按需讀取」「預設分支」。
- **本 repo `docs/rationale.md`**：仍為 v3 格式，無「共用規則的理由」段，且正文多處含帶日期的歷史經過。
- **本 repo `docs/history.md`**：節名仍為「決策紀錄」（範本為「決定紀錄」），並保留 v4 過渡四節（`修改紀錄`、`退役的約束與需求`、`放棄的路線`、`整合時移出的內容`）。
- **本 repo `CHANGELOG.md`**：仍含少量 Q 編號與尚未發版的開發紀錄。

## 五、未驗證範圍與建議處理順序

- **未驗證範圍**：依 `AGENTS.md` 專用規則 2 未讀取冷區 `archive/`；`experiments/handoff-ab/` 各歷史結果檔僅核對檔頭與索引涵蓋，未逐行核對內容；外部依據 E3–E17 原網頁未重查（[理由與依據](../../docs/design/spec-rationale.md#適用範圍與怎麼取回f49)已標取得時間未知）。
- **建議處理順序（依原則 11 影響面）**：
  1. **影響部署範本的項目**（改 `kit.md` 第 2 節屬約束文件，須使用者決定並配對 `docs/history.md`；會改變 `bootstrap.py` 雜湊，可集中於下次跳版前處理）：修 `build_kit.py`／`kit.md` 破句「`（ 的承擔）`」、修正 `kit.md` 第 2 節 handoff skill 矛盾與命名細則位置、更新 `mode-b.md.tmpl` 的 `SKIPPED` 與「覆寫」措辭。
  2. **純本 repo 文件（不動部署內容雜湊，可先修）**：補記 Q123／Q124 至 `docs/history.md` 後清空 `docs/design/open-questions.md` 已決事項；在 `docs/design/spec-rationale.md` 規則帳補記 Q132；更正 `docs/add-agy-back/plan.md` 第 9 行事實錯誤並補日期標頭；修正 `docs/roadmap.md` 期 4 進度缺口與項目表 D2 判定；清理 `docs/design/implementation.md` 違規連結與 `CHANGELOG.md` L94 壞錨點。
  3. **需使用者裁定的規範決策**：`AGENTS.md` 缺少五條按需讀取共用列是要精簡補入或宣告為例外 4；`docs/add-agy-back/plan.md` 是否正式改定位為 Antigravity 驗收紀錄檔（同步更新 `docs/doc-guide.md`）。
