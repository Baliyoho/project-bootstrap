# 待決事項

> 最後更新：2026-12-08
> v4 文件組的一份，不是約束文件。回答「現在有哪些事等使用者決定」。編號接續 v3 的登記，下一個是 Q69；整合時發現、還沒編號的列在最後。

**怎麼登記**：每筆寫編號、登記日期、起因、選項、影響的 ID、狀態。決定之後，完整紀錄搬到[歷史紀錄](../history.md)的「決策紀錄」，這裡刪掉，約束文件改成現況，需要時附一個指向歷史紀錄的連結。已決的事項被後來的決定撤銷或改掉一部分時，在舊的那筆標「被取代」或「部分被取代」，並寫明是哪一筆。

## 已登記

### Q65 其餘六份部署文件的十欄規定

- **登記**：2026-12-05
- **起因**：使用者裁定 Q64 時說「剩下幾份你也都直接寫上去，我有空再一一看」。[structure_v4.md](structure.md) 已寫入 `CLAUDE.md`、`docs/roadmap.md`、`docs/rationale.md`、`docs/history.md`、`docs/glossary.md`、`CHANGELOG.md` 六節，都標「提案，待裁定：Q65」。
- **選項**：每份 (a) 照草稿；(b) 逐項調整。草稿裡要特別看的幾點：
  1. roadmap、rationale、history、名詞表的檔頭產生的區段只放一句回答什麼加連結，連到 `ARCHITECTURE.md` 共用結構段那一節（history 另放每筆的格式）；不放整套寫法的副本。採用的話，「部署文件裡的共用內容」表裡 rationale、history 那一列的「檔頭寫回答什麼、放什麼不放什麼、寫法」要一起改。
  2. 誰能寫：roadmap 的目標、分期、取消項目與改優先要使用者決定，項目狀態與新增項目 AI 自行；名詞表改既有名詞的意思或改名要使用者決定，新增 AI 自行；history 只記使用者的決定，AI 的提案在決定前不記。
  3. `CLAUDE.md` 改成只由程式寫（結構表的擁有者現寫 project），內容恰好 `@AGENTS.md` 一行，現行範本的 HTML 註解拿掉。
  4. 制度檢查新增三項：`HANDOFF.md` 引用的 roadmap 項目 ID 都要存在；rationale 裡沒有任何規則連進來的段落；history 舊筆被改了「狀態」以外內容的 commit。
  5. `CHANGELOG.md` 照 Keep a Changelog 的慣例。
  6. 裁定後拿掉「四份協作文件」那張表；「四個檔之間」四條與「專案可自訂的範圍」留下，改成一節「協作文件之間」。
- **已先定的部分**：理由檔的「共用規則的理由」段與名詞表維持必備，2026-12-05 已定，見[草稿歷史](../history.md)；理由檔一節的其餘部分仍在本題。
- **影響的 ID**：F2、F6、F7、F8、F28、F36、F53、D12
- **狀態**：待使用者決定（使用者說有空再看）；須在實施計畫期 3 開跑前決定（2026-12-06 定），期 3 考的範本含裁定後的規定

### Q67 handoff skill 的十欄規定

- **登記**：2026-12-08
- **起因**：範本說明第 2 節每份部署文件都有十欄規定，handoff skill（七個檔與 Codex 指標）只有文件表的兩列；操作食譜的十欄 12-08 定案（Q66）後，handoff skill 是剩下沒寫的。AI 起草在 [structure.md](structure.md) 的 handoff skill 一節，標「提案，待裁定：Q67」。
- **選項**：(a) 照草稿；(b) 逐項調整。草稿裡要特別看的幾點：
  1. 「不放什麼」寫明搬遷與改版的經過不留在 skill 裡。採用的話，使用者 2026-11-21 排定「之後再辦」的那件整理（七個範本裡混在現況中的搬遷經過）就成了照規定要做的事。
  2. 膨脹控制新增「其他每個檔最多 12000 字元」；現在只有入口加 `mode-a.md` 有上限。
  3. 制度檢查新增一項：handoff 的指標也照操作食譜的指標查（`name`、`description` 跟權威版相同、只連權威版）。
- **影響的 ID**：F6、F8、F22、F53、D3、D12
- **狀態**：待使用者決定；不擋期 2，要不要在期 3 開跑前決定由使用者定

### Q68 Codex 的權限委託怎麼裝

- **登記**：2026-12-08
- **起因**：I12 要範本在 Codex 專案層 `.codex/config.toml` 寫沙箱與核准設定，範本說明第 2 節結構表把它列為必備。12-08 在 macOS 用 Codex CLI 0.174.0 不呼叫模型量到兩件事：(1) `codex sandbox -P :workspace`（工作區沙箱）下 `.git` 是唯讀、網路不通，`git add`、`git commit`、`git push` 都要使用者核准，非互動的 `codex exec` 不能提交；(2) `.codex/rules/*.rules` 的 `prefix_rule(..., decision = "forbidden")` 擋得到 `git reset --hard`、`git push --force`／`-f`／`--force-with-lease`，但只比指令開頭，`git push origin main --force`、`git -C . reset --hard` 擋不到。兩者都只在專案被信任時載入；規則檔不在結構表裡。細節在能力表 Codex macOS「工具權限擋下禁止的操作」那格。
- **選項**：
  - (a) 只裝規則檔 `.codex/rules/handoff.rules`，forbidden 共用規則 7 寫得成開頭樣式的操作；沙箱與核准不寫，照使用者自己的 Codex 設定。結構表把 `.codex/config.toml` 從必備改成不裝，加規則檔一列。
  - (b) (a) 再加 `.codex/config.toml`：`sandbox_mode = "workspace-write"`、`approval_policy = "on-request"`。越界的寫入與連網都要核准；代價是每次 commit、push 都要核准，`codex exec` 不能提交。
  - (c) 都不裝，能力表 Codex 那格標「未達成」。
- **AI 建議**：(a)。擋得下的照擋，不拖慢每天的提交與推送；沙箱強度屬於使用者自己的取捨。
- **影響的 ID**：F42a、F47、F48、F54、D9
- **狀態**：待使用者決定；相依的 Codex 權限設定在決定前不動，Claude Code 的禁止清單不相依、已先做

Q66 已在 2026-12-08 決定，紀錄在[歷史紀錄](../history.md)；Q62–Q64 已在 2026-12-05 決定，紀錄在[草稿歷史](../history.md)；Q60、Q61 已在 2026-12-03 決定，紀錄在需求決策書 v3 的歷史紀錄（已封存：`archive/docs/project-bootstrap-requirements-v3-history.md`）。

## 還沒編號

- **待過目，不擋工作**（登記 2026-12-06）：名詞表 2026-12-05 補寫的定義（懸置事項、安裝程式與更新程式、開場 hook、push 前 hook、可加不可搬、約束文件）與 2026-12-06 新增的 handoff-ab；[實施計畫](implementation.md) I2 寫進的 session 標題格式（沿用 v3）；implementation-v4 I7 下沿用 v3 的安裝程式規格（照「沿用」，沒異議就照舊）。使用者有空時看，有異議再改。
