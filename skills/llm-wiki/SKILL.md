---
name: LLM Wiki
description: Build and maintain a personal knowledge base from authorized sources; 提炼已保存资料、更新 Wiki 知识页与来源关联。INBOX 接收由上游 information-intake 负责。
description_zh: "承接 information-intake 等上游已保存来源，提炼、入库和维护 Wiki。"
version: "2026.09.15-public"
description_en: "Build a persistent personal wiki with LLM-maintained knowledge"
homepage: https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f
allowed-tools: Read, Write, Bash, Grep, Glob
disable: false
---

> 这是 Wildcard BOS 公开提炼版，示例尽量不举例；必须举例时使用统一代号（协作者A、协作者B、公司X、机构Y）或客户端名（如 workbuddy、codex），不使用真实人物与机构信息。

在 Wildcard BOS 中，卡片属性、关系与链接遵循工作区 `COORDINATION/配置/card-network-protocol.md`（从当前工作区根目录定位）。各类卡片沿用自己的权威文件与状态；共享协议统一语义、身份、来源和关系，并保留各自授权边界。


# llm-wiki

A pattern for building personal knowledge bases using LLMs.

> Based on [Andrej Karpathy's LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).

## The Core Idea

Instead of RAG (retrieve-on-every-query), the LLM **incrementally builds and maintains a persistent wiki** — a structured, interlinked collection of markdown files. When you add a new source, the LLM reads it, extracts key information, and integrates it into the existing wiki — updating entity pages, revising topic summaries, noting contradictions, and strengthening the evolving synthesis.

**The wiki is a persistent, compounding artifact.** Cross-references are already there. Contradictions have been flagged. Synthesis reflects everything you've read. It gets richer with every source and every question.

You never write the wiki yourself — the LLM writes and maintains all of it. You're in charge of sourcing, exploration, and asking the right questions.

## 信息卡片与知识网络

卡片是一段相对完整的信息片段，目的是使信息在脱离原始现场后仍可理解，并能成为有机知识网络中的节点，而不是把资料机械切成碎片。相对完整的尺度由内容决定：保留足以理解含义、成立条件、来源与关联的必要语境，不追求全文搬运或固定卡片模板。

处理讨论的提炼、沉淀时，先识别完整的语义单元。其意义可能由用户原话、助手反馈、用户再反馈共同形成；按对理解的贡献保留互动、修正和当前落点，清楚区分各方判断及确认程度。若可用，使用synthesize-discussions的轻量卡片模式；不可用时按上述目的完成提炼，不因此阻塞。

入库检验不是“存了多少句、生成多少页”，而是：后来者能否理解这段信息在说什么、为什么如此、适用到哪里；能否说明它与既有节点的补充、修正、例证或应用关系。重要语境缺失时先补齐；来源不可得时标明缺口，不猜补。链接承载真实语义关系，不以关键词或标签数量代替知识连接。

文件安排服从来源可追溯与知识可用性：原始记录与提炼明确区分，可复用已有来源和知识页，不强制每次生成“原话＋卡片＋摘要”三份副本。卡片不自动意味着新目录、新页面类型或正式结论；沿用工作区允许的角色与结构。

### 卡片写入调用点

新建或实质更新 Markdown 卡前，读取卡片协议的“事件触发与完成检查”，定位同主题卡并去重，按协议补齐基础索引（含多值关键词与领域，沿用既有字段映射）。既有 `tags` 等兼容字段可保留作等价映射，不重复双写。每条关系须说明理由；新证据修正判断时更新原卡，移动、合并或归档后检查链接。行动线索先查同主题酝酿记录和成熟条件，明确启动才转任务，并带上原卡来源与项目归属。

## Architecture (Three Layers)

### 1. Raw Sources
Your curated collection of source documents — articles, papers, images, data files. These are **immutable**. The LLM reads from them but never modifies them. This is your source of truth.

In the `Wildcard BOS` workspace, raw sources can have different roles:

- `final_artifact`: final published, sent, or delivered output.
- `key_process_artifact`: a process artifact worth preserving because it explains a key judgment, preserves a reusable workflow, supports future audit, or documents a meaningful alternative path.
- `raw_source`: original material such as articles, meeting notes, reports, transcripts, data files, and converted markdown.
- `process_draft`: ordinary drafts, temporary previews, test files, or intermediate versions. These generally should not enter `RAW/`; if already present, do not ingest them as durable knowledge unless the user confirms their value.

Key process artifacts must not be treated as ordinary final sources. They enter the wiki only if they create at least one explicit knowledge link: attached to a related final source-summary, extracted into a concept/synthesis page, or summarized as an independent source-summary with its role and relationship clearly marked.

### 2. The Wiki
A directory of LLM-generated markdown files — summaries, entity pages, concept pages, comparisons, overview, synthesis. The LLM owns this layer entirely: creates pages, updates them when new sources arrive, maintains cross-references, keeps everything consistent. **You read it; the LLM writes it.**

### 3. The Schema
A configuration document (this skill) that tells the LLM the wiki's structure, conventions, and workflows. You and the LLM co-evolve this over time.

## Operations

### 接收上游来源

information-intake 负责 INBOX 接收、命名、转存和缓存清理。本技能收到已保存来源与本次授权后，直接执行 Ingest，返回实际页面路径、完成情况和未决问题，由上游完成批次验收。

若用户在本技能入口直接要求“处理收件箱”，先按 [上游路由](references/inbox-intake.md) 进入 information-intake；不要在收到已转存来源后再次启动收件流程。用户直接指定其他正式来源入库时，可独立调用本技能。

### Ingest
User drops a new source. The LLM:
1. Classifies the source role: `final_artifact`, `key_process_artifact`, `raw_source`, or `process_draft`
2. Reads the source and discusses key takeaways
3. Writes or updates a summary page in the wiki when appropriate
4. Updates the index
5. Updates relevant entity, concept, synthesis, or final source-summary pages across the wiki
6. Appends an entry to the log

Update only pages materially affected by the source; do not target a page count. Reconcile related files as one batch, then ingest each meaningful source with its context and provenance.

写入完成前逐项记录卡片检查结果与未完成项；索引/投影失败标记为“已保存、待刷新”，保留可恢复入口，不把静态写入当作完整完成。

### Entity Reconciliation During Ingest

For each source that mentions an existing important person or organization, do a targeted reconciliation before writing wiki pages:

1. Locate only the mentioned or linked existing entity pages; do not run a whole-wiki relationship scan.
2. Classify each new statement as one of: current-fact change, historical event, cooperation/communication record, user feedback, project event, or execution action.
3. Compare current-fact changes against the entity's current-fact block. Update matching facts, surface unresolved conflicts as `待核验`, and move superseded facts into dated history where appropriate.
4. Add a cooperation/communication record only when it materially updates the subject's current matter, interaction history, or the user's direct feedback. Routine details stay in the source-summary.
5. Update an existing BOS Task State only for factual progress; capture prospective actions through the incubation protocol when authorized. Carry out new work only under the corresponding user instruction.
6. In the ingest log, name the entity pages materially updated. Do not create a separate relationship database or source page merely to record the write-back.

For person entities, keep durable fields limited to background, relationship source, current cooperation/communication matters, material interaction records, and the user's dated direct feedback. Do not add “narrative membership”, desired role changes, or AI predictions about the relationship as person-record fields until the narrative-management model is explicitly defined.

### Chat-to-Raw Ingest

When the user provides diary text, notes, scattered thoughts, meeting fragments, project facts, or other source-like material directly in chat and explicitly asks to "入库", "更新 wiki", "按日记处理", "作为项目事实入库", or similar, do **not** write directly from the chat into `MY-WIKI/wiki/`.

Common trigger phrases include:

- "这段话入库一下"
- "这件事记录一下"
- "这段讨论提炼入库一下"
- "把刚才这段写进 wiki"
- "把这个作为项目事实入库"
- "这段按日记/笔记处理"
- "这段先存到 0-note 再入库"

Instead:

1. Treat the chat content as an original source candidate.
2. Create a markdown source file under `$(ws)/RAW/03-笔记与日记/` first.
   - Use `YYYYMMDD-chat-diary.md` for diary-like entries.
   - Use `YYYYMMDD-chat-note-<short-topic>.md` for notes, fragments, project facts, or other daily information.
   - Preserve the source wording and speaker attribution. For a discussion, retain the exchanges needed to understand its meaning, including assistant feedback and user responses where relevant. Do not insert newly generated interpretation into a verbatim source section; label any semantic condensation as such rather than presenting it as a transcript.
   - Include YAML frontmatter that identifies the source, capture context, agent, platform, model, and ingest status. This is source metadata, not an `output` deliverable author block.
   - Recommended frontmatter:
     ```yaml
     ---
     title: "<short title>"
     source_type: chat-diary | chat-note | chat-fragment | chat-project-fact
     source_role: raw_source
     created: "YYYY-MM-DD"
     captured_at: "YYYY-MM-DDTHH:mm:ss+08:00"
     source_channel: codex-chat | workbuddy-chat | doubao-chat
     captured_by:
       agent: codex | workbuddy | doubao | qianwen | unknown-agent
       platform: codex | workbuddy | doubao | unknown-platform
       model: "<exact visible model name, or unknown-model>"
       model_slug: "<filename-safe model slug, or unknown-model>"
     origin: "user-provided chat content"
     capture_status: recorded
     ---
     ```
   - Put preserved exchanges under `## 原文` with clear speaker attribution. Optional capture notes explain scope and omissions. When preserving an authorized synthesized discussion card, identify its derived role (for example, key_process_artifact under workspace rules), link its available sources, and do not label the synthesis as verbatim user text.
3. Keep the saved raw source immutable; record later ingest completion in the receiving receipt or Wiki log, not by editing the source metadata. Then run the normal ingest workflow using the preserved source. For a request to distill a discussion, organize the resulting knowledge around the relatively complete information unit described above, retaining the context that makes it meaningful and connecting it to relevant existing knowledge.
4. For diary-like sources, wiki updates must still only preserve facts, people, events, project progress, and necessary indexing. Do not ingest `diary-interpretation` psychological analysis, life-strategy advice, or task suggestions unless the user explicitly asks for those to become durable knowledge.
5. If the user only asks for reading, discussion, interpretation, or reflection and does not explicitly ask for ingest, do not create a raw file and do not update the wiki.

This rule preserves source traceability: chat material becomes a raw source first, then wiki knowledge is derived from that source.

### Direct Entity Correction

When the user directly corrects a fact already recorded on an existing entity page and asks to update the relevant page, treat it as a **direct entity correction**, not a new source-ingest task.

1. Update the existing entity page directly; do not create a chat raw file, a standalone “fact correction” source-summary, a new entity, or a dedicated log entry solely for the correction.
2. Update the page's current-fact block and any affected historical/relationship wording. Record the basis in the affected row as `用户 YYYY-MM-DD 直接确认`.
3. Preserve genuinely historical source statements in their time context, but make sure they cannot be mistaken for the current state.
4. Propagate the correction only to existing pages that repeat or rely on the incorrect fact. Do not expand the wiki structure merely to make the correction more traceable.
5. If the user is not explicit enough to resolve a conflict, retain the existing source evidence and mark the current fact as `待核验`; never invent a reconciliation.

For `key_process_artifact`, use the lightest linkage that preserves value:

- Add it to the related final source-summary under `## Key Process Artifacts`.
- Extract reusable methods or judgments into an existing/new concept or synthesis page.
- Create a standalone source-summary only when the process artifact is independently important.

If none of these linkages is justified, leave the file in `OUTPUT/B-已归档待清理/` rather than ingesting it into the wiki.

### Query
Ask questions against the wiki. The LLM:
1. Reads `index.md` to find relevant pages
2. Reads those pages and synthesizes an answer with citations
3. **Good answers get filed back into the wiki as new pages** — comparisons, analyses, connections should be persisted, not lost in chat history

### Lint (Health Check)
Periodically health-check the wiki. Look for:
- Contradictions between pages
- Stale claims superseded by newer sources
- Orphan pages with no inbound links
- Important concepts mentioned but lacking their own page
- Missing cross-references
- Data gaps that could be filled with a web search

## Default Location

The wiki lives at **`$(ws)/MY-WIKI/`** (OneDrive-synced, accessible from all channels), where `$(ws)` is the Wildcard BOS workspace root directory on the current machine.

This is the default. The LLM should:
1. **Always check `<workspace-root>/MY-WIKI/` first** when the user mentions their wiki, regardless of the current workspace or channel (IDE / 飞书 Claw / etc.).
2. If the directory exists and contains `WIKI-SCHEMA.md`, use it directly — no need to ask the user for a path.
3. Only ask for a custom path if the user explicitly wants a separate wiki.

## Getting Started

When a user wants to create a wiki, follow these steps:

### Step 1: Initialize Structure
Create at `<workspace-root>/MY-WIKI/` (or a user-specified path):
```
<workspace-root>/
├── RAW/               # Immutable source documents（工作区根，按主题子目录组织，如 03-笔记与日记/）
└── MY-WIKI/
    ├── wiki/          # LLM-maintained markdown files
    │   ├── index.md   # Content catalog
    │   └── log.md     # Chronological operation log
    └── WIKI-SCHEMA.md # Schema & conventions (co-evolve with user)
```

### Step 2: Create index.md
A catalog of everything in the wiki — each page listed with a link, a one-line summary, and metadata (date, source count). Organized by category. The LLM updates it on every ingest.

### Step 3: Create log.md
Append-only chronological record. Each entry format:
```markdown
## [YYYY-MM-DD] operation_type | Title
Brief description of what was done.
```
Use consistent prefixes so it's parseable with grep:
```bash
grep "^## \[" log.md | tail -5
```

### Step 4: Create WIKI-SCHEMA.md
A configuration file describing:
- Directory structure and conventions
- Page format templates
- Cross-referencing rules
- Domain-specific categories
- Workflows for ingest/query/lint

Customize this with the user for their specific domain.

## Page Format Template

```markdown
---
title: Page Title
type: entity | concept | source-summary | comparison | synthesis
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources: [list of source filenames]
source_role: final_artifact | key_process_artifact | raw_source
related_final: optional related final source-summary
tags: [relevant tags]
---

# Page Title

Content here. Use [[wiki-links]] for cross-references.

## See Also
- [[related-page-1]]
- [[related-page-2]]
```

For a standalone `key_process_artifact` source-summary, include these sections:

```markdown
## File Role
This is a key process artifact, not the final deliverable.

## Preservation Rationale
Why this artifact deserves to remain in raw and wiki.

## Key Judgments
The judgments or evidence that remain useful.

## Methodological Value
Reusable workflow, template, prompt, analytic frame, or decision pattern.

## Relationship To Final Artifact
What was absorbed into the final version, what was rejected, and why.
```

## Use Cases

| Domain | Raw Sources | Wiki Pages |
|--------|------------|------------|
| **Personal** | Journal entries, articles, podcast notes | Goals, health tracking, self-improvement |
| **Research** | Papers, articles, reports | Entities, concepts, evolving thesis |
| **Book reading** | Chapter notes | Characters, themes, plot threads |
| **Business** | Slack threads, meeting transcripts, docs | Internal knowledge base |
| **Competitive analysis** | Company reports, news | Competitor profiles, comparisons |
| **Course notes** | Lecture notes, readings | Topic summaries, concept maps |

## Tips

- **Obsidian** works great as the wiki viewer — graph view shows connections, Dataview plugin queries frontmatter metadata
- **The wiki is just a git repo of markdown files** — version history, branching, and collaboration for free
- **Marp** can generate slide decks from wiki content
- **Web Clipper** (Obsidian plugin) converts web articles to markdown for easy source ingestion
- **Download images locally** for persistence — set a fixed attachment directory

## Important Principles

1. **Raw sources are immutable** — never modify source documents
2. **The LLM owns the wiki** — users read, LLM writes and maintains
3. **Knowledge compounds** — every ingest and query enriches the wiki
4. **File good answers back** — don't let valuable analysis disappear into chat
5. **Regular lint passes** — keep the wiki healthy as it grows
6. **Key process artifacts require linkage** — if a process artifact cannot be linked to a final source-summary, concept/synthesis page, or standalone source-summary, it should not be ingested into the wiki
