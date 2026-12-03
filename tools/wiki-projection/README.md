# wiki-projection 投影与门禁脚本

Wiki 的索引与 log 都是投影：脚本产物可随时全量重建，不作为第二事实源。用法均以工作区根 `<WS>` 为当前目录；脚本按所在位置推导工作区根，也可用环境变量 `WS` 显式指定。

| 脚本 | 用途 | 用法 |
|---|---|---|
| `ingest-check.py` | 入库防重与收尾门禁：`--scan` 候选清单＋概念聚类，`--gate` 三卡校验（字段卡 / log 回执卡 / 核心回填反验卡） | `python tools/wiki-projection/ingest-check.py --scan`；`--gate --file <卡片>` |
| `rebuild_index.py` | 全量重建四份索引投影（项目矩阵 / 人物与机构 / 认知与方法 / 资料清单）与 aliases.json，幂等、无 LLM | `python tools/wiki-projection/rebuild_index.py` |
| `split_log.py` | 把 `MY-WIKI/log.md` 按月切分为 `log-YYYY-MM.md`，log.md 收为月度指针 | `python tools/wiki-projection/split_log.py` |
| `harvest_index.py` | 一次性迁移：把旧 `index.md` 精编行收进卡片 frontmatter `index_line`（默认 dry-run） | `python tools/wiki-projection/harvest_index.py --apply` |
| `patch_entry_refs.py` | 一次性补丁：入口文件的旧「README §N」引用批量换成 `RULES/BOS作业细则.md §N` | `python tools/wiki-projection/patch_entry_refs.py` |
| `patch_rules_v17.py` | 一次性补丁示例：规则文件 v1.6→v1.7 精确串替换（含谓词改名扩义、变更记录） | `python tools/wiki-projection/patch_rules_v17.py` |
| `acceptance_s1.py` | S1 迁移验收：三场景查人 / 查项目 / 查交集＋加载字符量统计 | `python tools/wiki-projection/acceptance_s1.py` |
| `acceptance_s6.py` | S6 九场景回归验收：查人 / 查项目 / 查交集 / 防重 / 聚类 / 路由表 / log 月查询 | `python tools/wiki-projection/acceptance_s6.py` |
