# Wildcard BOS 开源版

> 面向多 agent 协作的个人业务操作系统（Business Operating System）开源核心：知识底库、入库流水线、收尾门禁、技能包。
> 本仓库同时收录任务运行模块 [task-brief-builder](https://github.com/Wildcard-Maker/wildcard-bos/tree/main/skills/task-brief-builder) 与 [synthesize-discussions](https://github.com/Wildcard-Maker/wildcard-bos/tree/main/skills/synthesize-discussions)，与本文档描述的 BOS 核心衔接：讨论 → 认知地图 → 任务书 → 执行 → 知识沉淀。

An open-source Business Operating System by Wildcard Maker: a file-level knowledge base, ingest pipeline, closing gate, and skill packs for multi-agent collaboration. Field-tested Agent Skills, playbooks, and templates included.

**示例约定**：全文示例只描述规则、尽量不举例；必须举例时使用统一代号（协作者A、协作者B、公司X、机构Y、项目X）或客户端名（如 workbuddy、codex、doubao、qianwen、deepseek-harness），不使用真实人物与机构信息。

## ① 这是什么，适合谁

一句话定位：**把「资料投递 → 知识卡片 → 可检索知识网络」做成一套文件层可运行的系统，让人类只管投料和提问，多个 agent 按统一纪律完成识别、入库、关联、校验与回执。**

适合的人：

| 用户类型 | 你会得到什么 |
|---|---|
| 多 agent 协作的个人创业者 / 研究者 / 工作室 | 几个 agent 共享同一个工作区、同一套规则，成果互相可交接，不依赖某台机器的私有上下文 |
| 需要知识沉淀与版本管理的知识工作者 | 原件不可变 + 卡片化知识 + 关系网络，任何一条结论都能回溯到来源页码或时间点 |
| 要把 agent 化业务流程跑成长期系统的小团队 | 入库流水线、收尾门禁、回执机制让「AI 整理过」变成可核验的状态，而不是口头承诺 |
| 已经用 Obsidian / 纯 Markdown 管理知识的人 | Wiki 层就是普通 Markdown 文件加 frontmatter，你的编辑器、git、全文检索全部继续可用 |

边界先说清：本项目是一套文件与规则，没有任何云服务；实时协作锁、跨端同步、移动端可见性由你选配的外部工具提供（见 ⑥）。

## ② 系统概览

四个核心概念：

1. **卡片网络（知识底库）**：Wiki 里的每张卡片是一段离开现场仍可独立理解的信息，通过有依据的关系连成网络。卡片分 `source-summary`（资料摘要）、`entity`（人物/公司/项目）、`concept`（方法论/理论）、`comparison`（对比）、`synthesis`（综合/复盘）五类。
2. **入库流水线**：从 INBOX 或任意点名来源出发，识别 → 命名 → 原件转存 → 转换/转录预处理 → Wiki 卡片 → 收尾联想 → 投影重建 → log 回执。全过程原件不可变。
3. **收尾门禁**：`tools/wiki-projection/ingest-check.py --gate` 三卡校验（字段卡 / log 回执卡 / 核心回填反验卡），机器强制，缺一即失败退出。
4. **技能包（skills）**：每个环节是一个可安装的 agent 技能（information-intake、transcript-processing、llm-wiki 等），技能有备份与同步约定，换 agent、换机器不丢能力。

目录结构（`<WS>` 表示你的工作区根目录，子目录名可配置）：

```
<WS>/
├── RAW/                  # 原始资料底库（不可变）
│   ├── 01-项目/ 02-专题与资源/ 03-笔记与日记/ 04-暂存资料/
├── MY-WIKI/
│   ├── WIKI-SCHEMA.md    # Wiki 规则文档（人机共同维护）
│   └── wiki/             # 卡片库：source-/entity-/concept-/comparison-/synthesis-*.md
│       ├── MAP.md  index*.md  log-YYYY-MM.md  aliases.json
├── INBOX/                # 资料投递入口（缓存，处理完清走）
├── OUTPUT/               # 任务成果目录（YYYYMMDD-任务名/）
├── RULES/                # 跨任务、跨 agent 的专题规则
├── COORDINATION/         # 协作档案（情景存档、配置、运行记录）
├── skills/               # 技能包（安装到各 agent 运行时的源头）
├── tools/                # ingest-check.py、rebuild_index.py、convert 等
└── README.md
```

数据流：

```mermaid
flowchart LR
  A[INBOX / 点名来源] --> B[识别与命名]
  B --> C[RAW 原件转存·不可变]
  C --> D[转换 / 转录预处理]
  D --> E[Wiki 卡片]
  E --> F[收尾联想 + 核心回填]
  F --> G[索引投影重建]
  G --> H[log 回执五项]
  H --> I{ingest-check --gate}
  I -- PASS --> J[入库完成·对话框回执]
  I -- FAIL --> K[按点名缺项补做后重跑]
```

## ③ 人类怎么用（开箱路径）

**投递信息**：把笔记、资料、随手记、截图、录音导出文件直接丢进 `<WS>/INBOX/`，不用分类、不用改名、不用建子目录。其他来源也行：指定某个文件夹、给出一份聊天记录导出、给出一份转录稿——对 agent 点名来源即授权。

**触发入库**：在任何能访问工作区的 agent 窗口说：

- 「处理收件箱」
- 「把这个文件夹做信息入库」
- 「这段聊天记录入库一下」

然后就可以关窗走人。命名、去重、转存、建卡、关联、校验由 agent 完成，回执在对话框交代（逐文件给出原件路径、sha256、去向、资料角色、生成的卡片、未决问题）。入库不产生任务目录、不产生回执文件——原件、卡片、log 一行就是完整痕迹。

**查阅**：

- 直接问 agent：「协作者A介绍的那个项目叫什么」这种口语问题就够。检索协议支持绰号、简称、特征词起查。
- 自己翻卡片：用 Obsidian 或任意编辑器打开 `<WS>/MY-WIKI/wiki/`，卡片是普通 Markdown。
- 场景入口写在 `MAP.md`：查人走人物索引、查项目走项目矩阵、查方法走认知索引、查时间线走 log。

**给 agent 下指令**，只有三大类（详版见 [docs/human-agent-protocol.md](docs/human-agent-protocol.md)）：

| 指令类型 | 典型说法 | agent 做什么 |
|---|---|---|
| 入库 | 「处理收件箱」「这段入库」 | 走入库流水线，回执在对话框 |
| 核实 | 「这个数字哪来的」「协作者A现在到底在哪任职」 | 沿来源链回查，区分事实/口径/推断/待核后回答 |
| 研判 | 「帮我判断这个局」「复盘一下这轮谈判」 | 默认不做；点名才做，产出落 OUTPUT，不写进知识库事实层 |

## ④ 人机协作规则（agent 作业纪律）

这几条是系统可信的地基，写进规则、由门禁兜底：

1. **原始记录不可变**。`RAW/` 里的原件字节不变，agent 的写入通道只有四条：转录新建副本、用户授权目录写入、点名入库的字节转存、正式归档的字节复制。重命名保留原名与路径映射（`RENAME-LOG.md`）。
2. **勘误表留痕**。转录稿纠错必须保留「原文 / 修正 / 类型 / 依据」四列勘误表；只在有把握时修正，不确定标「待核实」，禁止凭常识补齐。
3. **事实与观点分层**。每条信息带分级标签：`F` 可核实事实 / `S` 来源口径（当事人口述、单方说法）/ `I` 有证据的推断 / `H` 待核假设。知识库只沉淀确认后的事实、结论与方法；AI 的动机猜测、心理分析、策略建议留在对话或 OUTPUT，用户直接反馈标注为主观反馈。
4. **收尾门禁强制**。每张新卡或实质更新的卡，入库完成前必须跑 `ingest-check.py --gate` 过三卡校验。前面的联想、回填、检索验收靠自觉，这一步不靠。
5. **回执机制**。每张卡的收尾状态落 log 当日「Ingest」行：一卡一行、行首 `[bos_id]`、行内五项标记 `[候选清单] [联想入口] [核心回填] [检索验收] [投影]`。log 行是机器认的收尾凭证，对话框播报是给人看的副本。
6. **关系不双写，骨干视图必回填**。机器关系层单向写一次；核心卡（人物卡、项目卡、成熟概念卡）的骨干视图必须随新信息增量回填，由门禁卡 C 反向验证。
7. **多 agent 现场纪律**。成果文件名带 `author_tag` 后缀（客户端代号，如 `--codex.md`）；并行作业目录也带后缀（`research-<主题>--<author_tag>/`）；跨目录只读不交叉写；共享运行文件（`TASK-STATE.md`、`INDEX.md` 等）不加后缀。详见 [rules/MULTI-AGENT.md](rules/MULTI-AGENT.md)。
8. **变更申报**。改动规则、脚本、结构、技能的任何 agent，改完当轮申报并跑例行核对（脚本与字段对账、版本号唯一、最小回归），防止规则—脚本—结构三方漂移。

## ⑤ 快速开始

### agent 自行部署

```bash
git clone https://github.com/Wildcard-Maker/wildcard-bos.git
cd wildcard-bos
# 1. 建目录骨架（Windows 用 New-Item，见 getting-started.md）
mkdir -p RAW/01-项目 RAW/02-专题与资源 RAW/03-笔记与日记 RAW/04-暂存资料 \
         MY-WIKI/wiki INBOX OUTPUT RULES COORDINATION skills tools
# 2. 把仓库内的规则模板与 WIKI-SCHEMA 模板复制到对应位置
# 3. 把 skills/ 安装到本 agent 运行时（如 ~/.codex/skills/），并在 skill-backup/SYNC-LOG.md 登记
# 4. 初始化 wiki：MAP.md / index.md / log.md / aliases.json
# 5. 门禁自检：写一张测试卡 → rebuild_index.py → log 回执行 → ingest-check.py --gate
```

**验收标准只有一条：门禁跑通即算部署成功。** 逐条命令、测试卡样例和正反两向验收见 [docs/getting-started.md](docs/getting-started.md)。

### 人类开箱

1. 找一个能访问工作区的 agent 窗口，让它按 getting-started 完成部署（或你自己跑完上面五步）。
2. 丢一份真实资料进 `INBOX/`，说「处理收件箱」。
3. 看对话框回执：每份资料的原件路径、哈希、去向、生成卡片、未决问题。
4. 用 Obsidian 打开 `MY-WIKI/wiki/`，或者直接问 agent 一个资料里的问题，验证能查回来。

## ⑥ 选配模块

BOS 核心只依赖两样东西：文件系统和 Python 3 标准库。下面两个模块是原生产环境用的组件，**观众自选或自替同类产品**，不装不影响核心功能。

### 飞书（Lark）：审阅与任务工作台同步

| 能力 | 有飞书 | 无飞书的替代 |
|---|---|---|
| 任务与成果状态事实源 | 多维表格「操作台」为唯一事实源，本地 `TASK-STATE.md` 只是作业现场 | 本地 `TASK-STATE.md` 升级为唯一事实源 |
| 成果审阅 | 推送到审阅台文件夹，逐份登记台账，批注回流本地 | `OUTPUT/<任务>/` 内约定「待审阅」子目录，用户直接改文件或留批注 |
| 待办/灵感/酝酿三类提炼 | 多维表「待办表」登记 | 本地 Markdown 表或 CSV 登记，对话框列示报告不变 |

接口边界：所有飞书命令走统一适配层（`tools/feishu-review-hub/lark_runner` 一类的封装），agent 不自行拼底层命令；没有适配层时全部走本地文件协议，能力等价，少掉的只有移动端可见性。判定口径一句话：**只活在本地、用户在移动端看不见的进度，等于没发生**——用飞书时靠推送解决，不用飞书时靠你自己勤看 `TASK-STATE.md`。

### OneDrive：跨端同步

用途：INBOX 跨端投递（移动端拍照丢文件、电脑端处理）、技能备份中转、多设备共享工作区。

替代方案：任意网盘（坚果云、Dropbox、iCloud）、git 同步、Syncthing、局域网共享目录，任选其一。

接口边界：系统只依赖文件读写语义，不依赖同步工具的合并能力。多端并行写同一份文件的冲突由纪律解决（并行目录带 `author_tag` 后缀、共享文件单写入者），**同步层不是锁**——A 机器写完不代表 B 机器已收到，跨端交接要写明「本机已核验 / 同步待核验」。

## ⑦ License

MIT License。规则文档、技能包、工具脚本同此授权。

## 文档索引

| 文档 | 内容 |
|---|---|
| [README.md](README.md) | 本文件：定位、概览、操作方式、协作规则、快速开始、选配模块 |
| [docs/architecture.md](docs/architecture.md) | 目录骨架、卡片类型与关系谓词、入库流水线、门禁三卡、log 五项、多端共享 |
| [docs/human-agent-protocol.md](docs/human-agent-protocol.md) | 人类指令三类、agent 响应纪律、事实分级、脱敏边界 |
| [docs/getting-started.md](docs/getting-started.md) | 部署手册：脚本化步骤与验收标准 |
| [rules/WIKI-SCHEMA.md](rules/WIKI-SCHEMA.md) | Wiki 结构规范：目录骨架、五类卡片 frontmatter、入库流水线、门禁三卡、段级锚点 |
| [rules/CARD-NETWORK.md](rules/CARD-NETWORK.md) | 卡片与网络规则：两层关系谓词全表、骨干网络、事件触发表、frontmatter 纪律 |
| [rules/GOVERNANCE.md](rules/GOVERNANCE.md) | 规则分层治理机制：宪法/专题规则/执行技能三层、版本演进、变更申报、技能资产同步 |
| [rules/OPERATIONS.md](rules/OPERATIONS.md) | 核心规则（作业流程）：RAW/Wiki 分层、OUTPUT 生命周期与边界、任务状态、INBOX 三层缓存与入库流水线、三条硬约束 |
| [rules/MULTI-AGENT.md](rules/MULTI-AGENT.md) | 多 agent 协作规则：分工与 author_tag、身份入口、回执机制、并行纪律、跨端交接 |
| [rules/DISCIPLINE.md](rules/DISCIPLINE.md) | 表达与协作纪律：10 条红线（含元规则） |
| [rules/CONSULTATIVE-DISCUSSION.md](rules/CONSULTATIVE-DISCUSSION.md) | 参谋式讨论协议：三路线输出、出局线、军师推荐义务 |
| [rules/PROJECT-WORKFLOW.md](rules/PROJECT-WORKFLOW.md) | 以项目为核心的作业流程：项目总控、TASK-STATE、任务 brief、观点折叠、成果归档、跨任务跟踪 |
| [rules/README.md](rules/README.md) | 专题规则总索引与维护约定 |
| [skills/information-intake/](skills/information-intake) | 信息接收与入库技能：INBOX 缓存、命名保存、去重转存、Wiki 联动 |
| [skills/transcript-processing/](skills/transcript-processing) | 会议录音转事实底稿技能：三层法、三类信息提炼、场局研判 |
| [skills/llm-wiki/](skills/llm-wiki) | LLM Wiki 技能：增量构建与维护知识库、Entity Reconciliation、Chat-to-Raw |
| [tools/wiki-projection/](tools/wiki-projection) | 投影与门禁脚本：ingest-check、rebuild_index、split_log 等（见其 README） |

## 已发布的独立技能

除 BOS 核心外，仓库还收录两个可单独安装的任务运行模块，与 BOS 衔接为「讨论 → 认知地图 → 任务书 → 执行 → 知识沉淀」：

### [task-brief-builder](skills/task-brief-builder)

把已经讨论到一定程度的事项编译成一份可执行的任务书，支持：当前窗口先复述、对齐，再继续执行；将任务交给另一个窗口或 Agent；为中断、重连或跨设备续作补足最小充分上下文；明确交付物、完成标准、执行边界、请示条件和状态回写要求。它不替代项目总控、任务状态文件或讨论综述，而是在「讨论」与「执行」之间建立一份清晰的执行契约。

### [synthesize-discussions](skills/synthesize-discussions)

把多轮、跨时段或围绕同一主题的讨论整理成可阅读、可追溯的认知地图，支持：按时间或主题回顾讨论；提炼议题、观点演变、用户校正和当前结论；区分已确认结论、阶段性判断、Agent 建议和未决问题；在存在工作空间时核验成果文件和完成状态；在没有项目系统时，仅凭当前可见对话独立工作。它不逐轮复述聊天，不假装读取不可见会话，也不会把普通摘要或存档自动升级成任务。

安装（在支持 Agent Skills 的环境中按需安装，或让 `skill-installer` 从 GitHub 路径安装）：

```text
https://github.com/Wildcard-Maker/wildcard-bos/tree/main/skills/task-brief-builder
https://github.com/Wildcard-Maker/wildcard-bos/tree/main/skills/synthesize-discussions
```

典型触发语：「把刚才讨论的内容整理成执行任务书」「先复述并对齐这个任务，再开始执行」「我要把任务交给另一个窗口，补齐它需要的上下文」「回顾一下今天上午的讨论，告诉我结论是怎样形成的」「把这段讨论整理成综述，并核验已经形成的成果」。

## Status

Wildcard Maker BOS 当前处于 `v0.x` 实践迭代阶段。仓库内容可能根据真实使用反馈继续调整。
