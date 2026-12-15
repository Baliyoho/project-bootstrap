# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-15 16:35（+08）
- **交棒者**：Claude Code／Mac mini（落實 Q114：文件指南獨立、`reasons.md` 拆掉）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Claude Code ／ ㊣　12.15.16｜待指派｜工作中｜交棒0次（開工 2026-12-15 16:42 +08）
- **骨架版本**：`2026-12-14.2`
- 本機能力：三台 git push 都可用。Mac mini：Python 3.15.2，有 `uv`、`.venv`、Codex CLI 0.174.0；`claude` 不在 PATH，由 `CLAUDE_CODE_EXECPATH` 指到。MacBook Pro：Python 3.13.7，沒有 `uv` 與 `.venv`（驗證器不跑要 `markdown-it-py` 的三支測試，不影響）；12-15 用 Homebrew 裝了 Codex CLI 0.177.4，沒登入。Windows 11：Python 3.13.15（用 `python`，`python3` 是替身），沒有 `uv` 與 `.venv`，有 Codex CLI 0.174.0。

## 目前進度

- 期 4 文件結構整理中，見[路線圖的各期進度](docs/roadmap.md#各期進度)與[項目表](docs/roadmap.md#項目)。本棒照[決策紀錄](docs/history.md#決策紀錄) Q114 新增部署文件[文件指南](docs/doc-guide.md)（「內容放哪」總表與各文件的規定），`ARCHITECTURE.md` 共用結構段改成短表，handoff skill 拿掉 `reasons.md`、剩六個檔。部署內容 `9e60edc77eb6`，尚未發布。
- Windows 首次部署驗證改驗這份內容，macOS 紀錄已在 [deploy-verified.json](docs/deploy-verified.json)。已部署專案未同步。
- `docs/本 repo 檔案結構檢查.md` 執行欄 37 項中 30 項改了、B11 部分改了。

## 未完成／下一步

1. Windows 接棒試跑部署驗證，按[交接快照食譜](.claude/skills/repo-handoff-snapshot/SKILL.md#坑)核對紀錄與耗時。這次不發布，未達成也如實交棒，回 macOS 修。若交棒工具本身出錯就停下回報。
2. 回 macOS 核對 `python3 -X utf8 tools/deploy_records.py`，依結果更新 7／F35 的說明及 I8、I9 的缺口。部署內容改變後兩平台重驗。
3. 照「內容放哪」總表還沒做的三項，都改部署內容，做完兩平台重驗：A．handoff skill 入口的「全程禁令」「必須停下來問」重寫了共用規則 4、7，改成連到規則；B 收尾．各模式檔帶日期的「為什麼」（例如 `mode-b.md` B7 的 2026-11-02）移到理由檔範本；E．範本說明 `src/kit/kit.md` 照主題拆開（工具實測紀錄即結構檢查 B6、操作卡即 C9）。另兩項見懸置。
4. 結構檢查剩 B6、B7、B8、C2、C9、C10；B11 的歷史紀錄與 CHANGELOG 併既定遷移。C2 的欄位與重複 ID 檢查仍待補；路線圖「優先」欄 14 列有 13 列填「依分期」，沒提供資訊，下次動路線圖時改成待裁定或請使用者排。
5. 54／D10 的範圍見[規則帳](docs/design/spec-rationale.md#規則帳)。使用者暫緩無開場事實的對照和 Windows 全域 skill 重裝。對照已用 6／24 次，執行設定見[實測說明](experiments/handoff-ab/README.md)。模型實測依專用規則 8 逐批請准，撤規則由使用者決定。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜的規則變更注意事項](.claude/skills/verifier-change/SKILL.md#新增或改規則)。
- 其他機器的 clone 還留著已刪的舊分支與標籤：`git fetch --prune` 只清遠端追蹤分支，不要用 `git push --all`、`--tags` 把它們推回來。
- `AGENTS.md` 現為 12265 位元組，距 12 KiB 上限只剩 23 位元組，所以本 repo 的按需讀取沒有文件指南那一列（見 Q116）。
- 部署內容 12-15 變了、`VERSION` 沒跳：要再同步到已部署專案之前先跳版（專用規則 5），否則各專案分不出拿到哪一份。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- 做某件事才用得到的注意事項在操作食譜（`AGENTS.md` 按需讀取）；跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。

## repo 外成果

- 全域 handoff skill（`~/.claude/skills/handoff/`、`~/.codex/skills/handoff/`）：Mac mini 兩份 12-15 照 Q114 覆蓋，六個檔跟範本相同，各留一份舊的 `reasons.md`，刪不刪由使用者決定；Windows 兩份上次核對是 2026-12-14，合併觸發詞未同步，重裝暫緩；MacBook Pro 兩份是 2026-11-21.3，比範本舊，重裝由使用者決定。
- 已部署專案清單：Mac mini 的 `.git/deployed-projects.json`（含本機路徑，不提交）。
- handoff-ab 的受測工作區與登入設定，在 Mac 與 Windows 的暫存目錄：位置與哪些要留著，見 `experiments/handoff-ab/README.md`「repo 外的工作區」。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-15 16:35（+08），`--staged` 判定：通過——快速驗證 57 項全部通過；部署包測試沿用本機 2026-12-15 16:33 +0800 的完整驗證（輸入與環境相同）（1 秒）
- Mac mini 2026-12-15 14:38 接棒驗證（`d2f8dab`）：通過，快速驗證 57 項；`27d31d9`、`0f836b1` 逐筆核對過，列進 `HISTORY_PAIR_REVIEWED`。
- macOS 2026-12-15 完整驗證 84 項通過（部署內容 `9e60edc77eb6`，少的一項是隨對照表拿掉的「skill 規則對照表」）。驗證器變異：受 Q114 影響的四項 10 筆全 killed；全套上次 90 筆通過是 Q114 之前，範圍見[需求狀態表](docs/status.json) 10／F29。
- 未驗證：
  - Windows：部署驗證 `--deployed`、接棒自動驗與交棒帶紀錄，只在 macOS 模擬過，沒在 Windows 跑過。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫（`batch.py` 的登記與核對 12-14 用過兩批）、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 在真正的 `workspace-write` 下擋不擋 `git push origin main --force`（12-12 那次實際生效的是 `read-only`，要先在隔離的 `CODEX_HOME` 設好 Windows 沙箱，要呼叫模型、先請准）；互動模式實推；已部署專案同步後的 hook（含新 session）。
  - 能力表兩列：限制花費或子代理、關掉 session 的事件。
  - 兩個專案改過的食譜沒實際用過：拆檔後沒跑過一份摘要、補入口檔的 mod 沒在有資料的 Windows 開過面板（mod 自己的測試通過）。
  - 驗證器變異全套在 Q114 之後沒跑。
  - handoff-ab 每格只跑一次，可靠性未驗證；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- Q115：交接程序要不要改成部署出去的程式。
- Q116：要不要推翻 Q101，把專用規則 7 的範例與工具細節搬到操作食譜。
