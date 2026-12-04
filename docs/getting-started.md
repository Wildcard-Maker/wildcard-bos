# 部署手册（getting-started）

> 目标：让一个 agent（或人类）把 Wildcard BOS 开源版部署成可运行的工作区。
> **验收标准只有一条：门禁跑通即算部署成功。** 本文步骤 5 给出正向与反向两次验收。
> 示例约定：全文尽量不举例；必须举例时使用统一代号——协作者A、协作者B、公司X、机构Y，或客户端名。

## 1. 前置条件

| 项 | 要求 | 说明 |
|---|---|---|
| Python | 3.10+ | 核心工具（`ingest-check.py`、`rebuild_index.py`、`wiki-candidates.py`）只用标准库 |
| agent | 任意能读写文件、能跑命令的 agent | Codex、Claude Code、DeepSeek Harness 等均可 |
| 编辑器 | 可选 | Obsidian 查看卡片网络图；VS Code / 任意编辑器都行 |
| 转换工具依赖 | 可选 | `tools/convert/` 处理 PDF/docx/pptx/xlsx 时按脚本头部说明装对应库；OCR 版另需 tesseract |
| 同步层 | 可选 | OneDrive / 网盘 / git / Syncthing 任选，见 README ⑥ |

## 2. agent 端自动部署（脚本化步骤）

把下面步骤整段交给 agent 执行，或由 agent 自行运行。Windows 下命令换成 PowerShell 等价写法（每步给出）。

### 步骤 0：获取仓库

```bash
git clone https://github.com/Wildcard-Maker/wildcard-bos.git
cd wildcard-bos
```

### 步骤 1：建目录骨架

```bash
mkdir -p RAW/01-项目 RAW/02-专题与资源 RAW/03-笔记与日记 RAW/04-暂存资料 \
         MY-WIKI/wiki INBOX/_RECEIVED INBOX/_ARCHIVED INBOX/_TRASH \
         OUTPUT COORDINATION/情景 COORDINATION/配置 COORDINATION/运行记录 \
         RULES skills playbooks tools
```

PowerShell：

```powershell
'RAW/01-项目','RAW/02-专题与资源','RAW/03-笔记与日记','RAW/04-暂存资料',
'MY-WIKI/wiki','INBOX/_RECEIVED','INBOX/_ARCHIVED','INBOX/_TRASH',
'OUTPUT','COORDINATION/情景','COORDINATION/配置','COORDINATION/运行记录',
'RULES','skills','playbooks','tools' | ForEach-Object { New-Item -ItemType Directory -Force -Path $_ }
```

> 路径全部相对工作区根 `<WS>`。子目录名要改的话，同步改 `WIKI-SCHEMA.md` 与工具参数（如 `ingest-check.py --root`），保持规则—脚本—结构一致。

> **`INBOX/` 下三个目录是什么**：`_RECEIVED/`（已收待处理）、`_ARCHIVED/`（已处理暂存）、`_TRASH/`（废弃）是收件箱的三层缓存，配 `_INBOX-LOG.md` 流水账，详见 `rules/OPERATIONS.md` §8。空着是常态——INBOX 是缓存性质，资料处理完就清走；有文件进来时由 information-intake 技能在三层间流转。

### 步骤 2：放置规则与 schema 模板

1. 把仓库里的 `RULES/` 模板（卡片与网络规则、作业细则模板）复制到 `<WS>/RULES/`。
2. 把 `WIKI-SCHEMA.md` 模板复制到 `<WS>/MY-WIKI/WIKI-SCHEMA.md`，按自己的领域改分类与页面模板（这份文件人机共同维护）。
3. 写一份 `<WS>/README.md`：目录结构、协作身份总表（每个 agent 的 `author_tag`）、顶层红线。

### 步骤 3：安装技能包

1. 把仓库 `skills/` 下技能（information-intake、transcript-processing、llm-wiki 等）安装到本 agent 运行时的技能目录（如 `~/.codex/skills/`、各端自有位置）。
2. 在 `<WS>/skills/SYNC-LOG.md`（或 `skill-backup/SYNC-LOG.md`）登记一行：日期、来源、变化、验证状态。
3. 现有可装的运行模块：[task-brief-builder](https://github.com/Wildcard-Maker/wildcard-bos/tree/main/skills/task-brief-builder)、[synthesize-discussions](https://github.com/Wildcard-Maker/wildcard-bos/tree/main/skills/synthesize-discussions)（讨论 → 认知地图 → 任务书）。

### 步骤 4：初始化 wiki

在 `<WS>/MY-WIKI/wiki/` 建四个文件：

- `MAP.md`：场景路由（查人 / 查项目 / 查方法 / 查时间线各指向哪片索引）。
- `index.md`：内容目录（每页一行链接+一句话摘要+来源数），入库时由流程更新。
- `log.md` 或 `log-YYYY-MM.md`：追加式操作日志，Ingest 行是收尾凭证。
- `aliases.json`：别名映射（重建投影时自动补全）。

### 步骤 5：门禁自检（部署验收）

**5a. 写一张测试卡**（虚构内容，验收完可删）：

```yaml
---
title: 测试卡-门禁自检
type: source-summary
bos_id: card-selfcheck-0001
summary: 部署自检用测试卡，验证三卡门禁可运行
domains: [系统自检]
keywords: [自检, 测试卡, 部署验证]
occurred_at: null
created: "2026-12-03"
updated: "2026-12-03"
sources: [SELF-CHECK]
entities: []
index_line: 自检测试卡（部署完成后可删除）
relations: []
---
# 测试卡-门禁自检

部署自检用，验证新建卡、log 回执与门禁三卡校验的完整链路。
```

存为 `<WS>/MY-WIKI/wiki/source-测试卡-门禁自检.md`。

**5b. 重建投影**：

```bash
python tools/wiki-projection/rebuild_index.py
```

**5c. 写 log 回执行**（追加到 `log-YYYY-MM.md` 当日「Ingest」段）：

```markdown
## [2026-12-03] Ingest
[card-selfcheck-0001] [候选清单：无重复] [联想入口：无合适目标（自检卡不连真实卡）] [核心回填：无涉及] [检索验收：关键词「自检」可定位] [投影：已重建]
```

**5d. 跑门禁（正向验收）**：

```bash
python tools/wiki-projection/ingest-check.py --gate --file MY-WIKI/wiki/source-测试卡-门禁自检.md
```

预期：三卡（字段卡 / log 回执卡 / 核心回填反验卡）全部 PASS，退出码 0。

**5e. 反向验收**：删掉 5c 的 log 行，重跑 5d。预期：卡 B 点名「缺 log 回执行/缺标记」，退出码非 0。把 log 行加回去，再跑一次恢复 PASS。

**5f. 清理**：删除测试卡，重跑 `rebuild_index.py`，把 log 里测试行替换为一行「部署自检完成（测试卡已删）」或直接删除。不给测试用银行卡号一类真实数据。

## 3. 验收标准

| 项 | 通过条件 |
|---|---|
| 部署成功 | **门禁跑通**：5d 正向 PASS（退出码 0）且 5e 反向点名失败（退出码非 0） |
| 目录骨架 | 步骤 1 目录齐全，`WIKI-SCHEMA.md` 位于 `MY-WIKI/` 下 |
| 技能可用 | agent 能按技能完成一次「处理收件箱」演练（可用虚构样例文件） |
| 投影可用 | `rebuild_index.py` 幂等：连跑两次结果一致 |

## 4. 人类开箱（5 分钟版）

1. 让 agent 跑完第 2 节，确认它回报「门禁自检通过」。
2. 丢一份真实资料进 `<WS>/INBOX/`（不用分类改名）。
3. 对 agent 说「处理收件箱」，看对话框回执：每份资料的原件路径、sha256、去向、生成卡片、未决问题。
4. 用 Obsidian 打开 `<WS>/MY-WIKI/wiki/`，或直接问 agent 一个资料里的问题（例如「协作者A的公司叫什么」），验证能查回来。
5. 后续日常就是三句话：投料进 INBOX 说「处理收件箱」；疑问直接问；要分析就点名「研判」。

## 5. 常见问题

| 现象 | 处理 |
|---|---|
| 门禁卡 A 失败 | 看点名：新卡 `relations` 缺 `reason`、`index_line` 未落位或 `sources` 不可回溯，补上重跑 |
| 门禁卡 B 失败 | log 当日 Ingest 行缺五项标记或不是一卡一行，按第 7 节格式补齐 |
| 门禁卡 C 失败 | 新卡关系指向核心卡但核心卡正文没有 `[[新卡名]]` 内链，去核心卡骨干视图增量补链 |
| 索引显示旧状态 | 索引是投影，不手工改；重跑 `rebuild_index.py`（幂等全量） |
| 检索查不到新卡 | 确认 5b 投影重建过、log 里 `[检索验收]` 用的是关键词而非完整标题 |
| 同步冲突 | 同步层不是锁：并行目录带 `author_tag` 后缀、共享文件单写入者；冲突内容保留为待核实项交用户合并 |
| 多张卡疑似重复 | `ingest-check.py --file` 比对 ≥3 分必须人工确认是新卡还是更新旧卡，实质更新优先改原卡 |

## 6. 可选：选配模块接入

- **飞书**：装好 `tools/feishu-review-hub/` 适配层后，任务状态事实源切到多维表操作台、成果走审阅台；不装则本地 `TASK-STATE.md` 为事实源（README ⑥ 有对照表）。所有命令走统一适配层封装。
- **OneDrive / 网盘**：把 `<WS>` 放进同步盘即可；注意跨端交接写明「本机已核验 / 同步待核验」。
- **转换工具**：`python tools/convert/convert.py <文件>` 转 Markdown 后入库；扫描版 PDF 用 `convert_ocr.py`。
