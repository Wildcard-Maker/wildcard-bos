# 入口与 skill 旧 README 章节引用 → BOS作业细则 引用（一次性补丁，2026-11-30）
# 背景：S5 权威下移后各端入口文件与 skill 仍指旧 README 编号章节，构成断链。
# 映射：旧「根 README §N」→「RULES/BOS作业细则.md §N」（细则保留 §1–§8 编号）
import io, os, sys

os.chdir(os.environ.get("WS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

# 替换对：先长后短，防止前缀误替换
REPL = [
    # 入口文件「开工前必读」段落（各 agent 端同款句式）
    ("含表达与协作纪律红线（交付前逐条自检）、协作身份、作业精度与授权边界、命名约定、核心规则。",
     "含表达与协作纪律红线（交付前逐条自检）、协作身份、命名约定与规则路由表；作业细则（作业精度与授权边界、核心规则 §1–§8）见 `RULES/BOS作业细则.md`。"),
    # 根 AGENTS.md 章节索引表
    ("| 作业精度与分工 | 授权边界、未核边界 |",
     "| 作业精度与分工 | 授权边界、未核边界（正文见 RULES/BOS作业细则.md） |"),
    ("| 核心规则 §1–§8 | RAW/Wiki、默会知识、OUTPUT、任务状态、技能、Playbook、工具、INBOX |",
     "| 核心规则 §1–§8 | RAW/Wiki、默会知识、OUTPUT、任务状态、技能、Playbook、工具、INBOX（正文见 RULES/BOS作业细则.md） |"),
    ("README §3 / §5 / §7 ＋《飞书审阅与任务工作台规则》",
     "RULES/BOS作业细则.md §3 / §5 / §7 ＋《飞书审阅与任务工作台规则》"),
    # 豆包「按任务读取」表
    ("根 `README.md`（协作身份、表达纪律、作业精度、命名约定、核心规则 §1–§8）",
     "根 `README.md`（协作身份、表达纪律、命名约定、路由表）＋[BOS作业细则](RULES/BOS作业细则.md)（作业精度、核心规则 §1–§8）"),
    ("根 README 第 5 节；共享源 `skill-backup/`",
     "`RULES/BOS作业细则.md` §5；共享源 `skill-backup/`"),
    # codex「按任务读取」表
    ("根 README（协作身份、表达纪律、作业精度、命名约定、核心规则 §1–§8）",
     "根 README（协作身份、表达纪律、命名约定、路由表）＋`RULES/BOS作业细则.md`（作业精度、核心规则 §1–§8）"),
    ("修改时遵守 README 第 6 节",
     "修改时遵守 `RULES/BOS作业细则.md` §6"),
    # skill 精确行号引用（行号在新文件里已失效，去行号）
    ("README §3 第 96 行", "RULES/BOS作业细则.md §3"),
    ("README §1 第 64 行", "RULES/BOS作业细则.md §1"),
    ("README §3/§5/§7", "RULES/BOS作业细则.md §3/§5/§7"),
    ("工作区 README §8", "RULES/BOS作业细则.md §8"),
    # 通用旧章节引用（注意 §5.1 先于 §5 替换）
    ("根 README.md §5.1", "RULES/BOS作业细则.md §5.1"),
    ("根 README §5.1", "RULES/BOS作业细则.md §5.1"),
    ("按 README §5.1", "按 RULES/BOS作业细则.md §5.1"),
    ("根 README §5", "RULES/BOS作业细则.md §5"),
    ("根 README §3 / §7", "RULES/BOS作业细则.md §3 / §7"),
    ("根 README.md §3 / §7", "RULES/BOS作业细则.md §3 / §7"),
    ("根 README §3 / §7", "RULES/BOS作业细则.md §3 / §7"),
    # MEMORY.md
    ("权威＝README §5", "权威＝RULES/BOS作业细则.md §5"),
]

FILES = [
    "AGENTS.md",
    ".codex/AGENTS.md",
    ".doubao/AGENTS.md",
    ".agent-runtime/AGENTS.md",
    ".alma/AGENTS.md",
    ".zcode/AGENTS.md",
    "skill-backup/feishu-review-hub/SKILL.md",
    "skill-backup/information-intake/SKILL.md",
    "skill-backup/feishu-docs/SKILL.md",
    ".workbuddy/memory/MEMORY.md",
]

total_hits = 0
for fp in FILES:
    if not os.path.exists(fp):
        print(f"MISSING {fp}")
        continue
    text = io.open(fp, encoding="utf-8").read()
    hits = 0
    for old, new in REPL:
        n = text.count(old)
        if n:
            text = text.replace(old, new)
            hits += n
    if hits:
        io.open(fp, "w", encoding="utf-8").write(text)
    print(f"{'OK' if hits else '--'} {fp}: {hits} 处")
    total_hits += hits

print(f"总计替换 {total_hits} 处")
if total_hits == 0:
    sys.exit("未命中任何替换对，检查映射是否已应用过")
