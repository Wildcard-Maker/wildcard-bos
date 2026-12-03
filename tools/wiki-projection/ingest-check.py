#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ingest-check.py — Wildcard BOS 入库防重与收尾门禁（v1.5，2026-12-03）

两条互相独立的流水线，按需二选一或顺序跑：

1) --scan：入库第 2 步，新卡写入前扫已有库防重 + 主题聚类。
   - 防重比对：标题同/近 +3、bos_id 相同 +5、关键词交 ≥3 +2，总分 ≥3 列候选（≤10 条）；
   - 主题聚类：某主题关键词 ≥4 张卡且跨 ≥2 来源 → 写 _concept-candidates.md 概念卡候选清单
     （一行一主题；建卡须过用户的眼，不自动建卡，2026-11-30 定）。
   - 防重输出后的收尾清单（四条必做动作 + 门禁命令）以脚本输出为准。

2) --gate --file <path>：入库第 17 步，收尾门禁（v1.5，2026-12-03 升级为三卡校验）。
   卡 A 三字段：frontmatter 必须有 relations（备选 relations_targets/related；无目标写 []）、
     index_line、sources（备选 source_raw/sourcePath）。
   卡 B log 回执行：以 bos_id 定位当日 log-YYYY-MM.md 回执行（一卡一行，行首带 [bos_id]），
     行内必须含五项回执标记——[候选清单] [联想入口] [核心回填] [检索验收] [投影]。
   卡 C 反向验核心回填：relations 里指向 type: synthesis/entity/concept 的 target 卡，
     其正文骨干视图必须出现新卡内链 [[新卡名]]——防"回执谎报已回填"。
     --expect-core-frontback <卡名> 可显式声明须验的核心卡。
   A/B/C 任一缺即退出码 1，灯全绿才 0。

用法：
  python ingest-check.py --scan [--title T] [--keywords K] [--root "MY-WIKI/wiki"]
  python ingest-check.py --gate --file <新卡路径> [--expect-core-frontback <卡名>]
  python ingest-check.py --file <新卡路径> [--title T] [--keywords K]   # 只跑防重

退出码：--gate 时 0=收尾齐全，1=缺项或参数错误；--scan 恒 0。
依赖：标准库。
"""

import argparse
import datetime
import io
import os
import re
import sys

ROOT = os.environ.get("WS") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 工作区根：<WS> 环境变量优先，缺省由脚本位置推导（tools/wiki-projection/ 上三级）
WIKI = os.path.join(ROOT, "MY-WIKI", "wiki")
CAND = os.path.join(WIKI, "_concept-candidates.md")

TOPIC_MIN_CARDS = 4      # 概念候选：主题 ≥4 张卡
TOPIC_MIN_PROJECTS = 2   # 且跨 ≥2 来源

STOPWORDS = set("""的 了 和 与 及 或 在 是 有 对 被 把 从 关于 通过 进行 相关 主要 情况 问题
记录 转录 转录稿 调研 分析 会议 访谈 会谈 项目 投资 公司 2026""".split())

RECEIPT_MARKS = ["候选清单", "联想入口", "核心回填", "检索验收", "投影"]


# ---------------- 通用 ----------------

def norm(s):
    return (s or "").lower()


def read_text(path):
    with io.open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def split_frontmatter(text):
    """返回 (fm_text, body_text, has_fm)。"""
    if not text.startswith("---"):
        return "", text, False
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, flags=re.S)
    if not m:
        return "", text, False
    return m.group(1), text[m.end():], True


def parse_card(path):
    """读卡，返回 frontmatter dict（值为字符串；引号剥离）。"""
    text = read_text(path)
    fm_text, _, _ = split_frontmatter(text)
    fm = {}
    for ln in fm_text.splitlines():
        if ":" not in ln:
            continue
        k, v = ln.split(":", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and not k.startswith("-") and not ln.startswith(" "):
            fm[k] = v
    return fm


# ---------------- --scan：防重 + 主题聚类 ----------------

def load_lib(root=None):
    """加载卡片库：跳过 index/MAP/log/_ 开头的投影与流水文件。"""
    base = root or WIKI
    lib = []
    for f in sorted(os.listdir(base)):
        if not f.endswith(".md") or f.startswith(("index", "MAP", "log", "_")):
            continue
        p = os.path.join(base, f)
        fm = parse_card(p)
        tags = fm.get("tags", "").replace("[", "").replace("]", "").replace('"', "")
        kws = fm.get("keywords", "").replace("[", "").replace("]", "").replace('"', "")
        words = [w.strip() for w in (tags + "," + kws).split(",") if w.strip()]
        lib.append({
            "file": f,
            "title": fm.get("title", f[:-3]),
            "kws": words,
            "bos_id": fm.get("bos_id", ""),
            "text": read_text(p)[:2000],
        })
    return lib


def dedup(title, kws, bos_id, lib):
    """防重打分：标题同/近 +3、bos_id 相同 +5、关键词交 ≥3 +2；总分 ≥3 列候选。"""
    hits = []
    for c in lib:
        score, why = 0, []
        t = (c.get("title") or "")
        if norm(t) == norm(title) or norm(title) in norm(t) or norm(t) in norm(title):
            score += 3
            why.append("标题同/近")
        if bos_id and c.get("bos_id") and norm(c["bos_id"]) == norm(bos_id):
            score += 5
            why.append("bos_id 相同")
        overlap = sorted(set(kws) & set(c.get("kws") or []))
        if len(overlap) >= 3:
            score += 2
            why.append("关键词交:" + "/".join(overlap[:5]))
        if score >= 3:
            hits.append((score, c["file"], why))
    hits.sort(key=lambda x: (-x[0], x[1]))
    return hits[:10]


def scan_topics(lib):
    """主题聚类：关键词 ≥TOPIC_MIN_CARDS 张卡且跨 ≥TOPIC_MIN_PROJECTS 来源。"""
    word_cards = {}
    for c in lib:
        for k in c["kws"]:
            if k in STOPWORDS or len(k) < 2 or re.fullmatch(r"\d{4}.*", k):
                continue
            word_cards.setdefault(k, []).append(c)
    rows = []
    for word, cards in word_cards.items():
        if len(cards) < TOPIC_MIN_CARDS:
            continue
        sources = {re.sub(r"\d{4}.*", "", c["file"]).split("-")[0] for c in cards}
        if len(sources) >= TOPIC_MIN_PROJECTS:
            rows.append((word, cards))
    rows.sort(key=lambda x: -len(x[1]))
    return rows


def write_candidates(rows):
    today = datetime.date.today().isoformat()
    lines = [
        "<!-- 由 tools/wiki-projection/ingest-check.py --scan 生成（%s）；" % today,
        "     一句一题；建卡须过用户的眼，不自动建卡，被否的记原因 -->",
        "",
        "# 概念卡候选清单",
        "",
    ]
    for word, cards in rows[:40]:
        names = [c["title"][:40] for c in cards[:4]]
        sample = "、".join(names) + (" 等" if len(cards) > 4 else "")
        lines.append("- **%s**（%d 张卡片：%s）" % (word, len(cards), sample))
    with io.open(CAND, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


# ---------------- --gate：收尾门禁（v1.5） ----------------

def find_log_rows(root, bos_id):
    """在 log 月流水里按 bos_id 定位回执行（一卡一行，行首带 [bos_id]）。"""
    hits = []
    for name in sorted(os.listdir(root), reverse=True):
        if not (name == "log.md" or re.match(r"log-\d{4}-\d{2}\.md$", name)):
            continue
        p = os.path.join(root, name)
        with io.open(p, "r", encoding="utf-8-sig", errors="replace") as f:
            for ln_no, ln in enumerate(f, 1):
                if bos_id and bos_id in ln:
                    hits.append((name, ln_no, ln.rstrip()))
    return hits


def check_final_gate(path, root=None, expect_core=None):
    """收尾门禁（WIKI-SCHEMA #17，v1.5）：卡 A 三字段 / 卡 B log 回执五项 / 卡 C 反向验核心回填。"""
    base = root or WIKI
    name = os.path.basename(path)
    print("== 收尾门禁 / Final Gate（第 17 步，v1.5）==\n卡：%s" % name)
    if not os.path.isfile(path):
        print("FAIL  卡片不存在：%s" % path)
        return 1
    fm = parse_card(path)
    text = read_text(path)
    fm_text, body, _ = split_frontmatter(text)
    problems = []

    # 卡 A：三字段（字段名备选沿用 v1.4 口径）
    if not (fm.get("relations") is not None or fm.get("relations_targets") is not None
            or fm.get("related") is not None):
        problems.append("A: frontmatter 缺 relations 字段（WIKI-SCHEMA #16 要求；'无合适目标'也要写 relations: []）")
    if fm.get("index_line") is None:
        problems.append("A: 缺 index_line（投影必需字段，rebuild_index.py 会收录）")
    if not (fm.get("sources") is not None or fm.get("source_raw") is not None
            or fm.get("sourcePath") is not None):
        problems.append("A: 缺 sources/source_raw（来源追溯）")

    # 卡 B：log 回执行五项（bos_id 定位）
    bos_id = fm.get("bos_id", "").strip()
    if not bos_id:
        problems.append("B: 缺 bos_id（frontmatter），log 回执行无法定位")
    else:
        rows = find_log_rows(base, bos_id)
        if not rows:
            problems.append("B: log 回执行未找到（按 bos_id「%s」检索 log-*.md）；处理：当日 log 追加一行，"
                            "行首带 [%s]，含五项 %s" % (bos_id, bos_id,
                            " ".join("[%s]" % m for m in RECEIPT_MARKS)))
        else:
            for logname, ln_no, ln in rows:
                missing = [m for m in RECEIPT_MARKS if "[%s]" % m not in ln]
                if missing:
                    problems.append("B: log 回执行缺五项标记 %s（%s 行 %d）" % (missing, logname, ln_no))
                else:
                    print("PASS  卡 B：log 回执五项齐全（%s 行 %d）" % (logname, ln_no))

    # 卡 C：反向验核心回填（relations 指向的 synthesis/entity/concept 卡正文须有新卡内链）
    core_names = set()
    if expect_core:
        core_names.add(expect_core)
    # target 用 frontmatter 原文正则提取——parse_card 只取单行字段，YAML 多行列表提不到。
    for t in re.findall(r"target:\s*(\S+)", fm_text):
        t_stem = os.path.basename(t).rstrip(".md").strip("[]")
        t_path = os.path.join(base, t_stem + ".md")
        if os.path.isfile(t_path):
            t_fm = parse_card(t_path)
            if t_fm.get("type", "") in ("synthesis", "entity", "concept"):
                core_names.add(t_stem)
    self_keys = {norm(name), norm(name[:-3] if name.endswith(".md") else name), norm(bos_id)} - {""}
    if not core_names:
        print("PASS  卡 C 跳过（relations 无核心节点 target、无 --expect-core-frontback）")
    else:
        missing = []
        for cname in sorted(core_names):
            cpath = os.path.join(base, cname + ".md")
            if not os.path.isfile(cpath):
                print("WARN  核心卡 %s 不存在，无法反向验证（请核对 relations target 命名）" % cname)
                continue
            _, c_body, _ = split_frontmatter(read_text(cpath))
            c_links = {norm(x) for x in re.findall(r"\[\[([^\]|#]+)(?:#[^\]|]+)?[^\]]*\]\]", c_body)}
            if self_keys & c_links:
                print("PASS  卡 C：%s 正文骨干视图含新卡内链" % cname)
            else:
                missing.append(cname)
        if missing:
            problems.append("C: 核心节点回填反向验证未通过：%s 正文未见新卡内链（回执可能谎报）；"
                            "处理：补核心卡正文骨干视图（关联入口/See Also/当前事实卡加一行 [[新卡名]] 内链）" % missing)

    if problems:
        print("[尾部交验 FAIL] %s" % name)
        for p in problems:
            print("  [FAIL] %s" % p)
        return 1
    print("[尾部交验 PASS] %s: relations/index_line/sources + log 回执 + 核心回填 OK" % name)
    return 0


# ---------------- 收尾清单（防重输出后必做） ----------------

def print_tail_checklist(card_arg):
    print("\n[[收尾清单（第 16/17 步）—— 四条必做动作 + 门禁命令，缺任一不算完]]")
    print("  □ 收尾联想：python tools/wiki-candidates.py %s 拿候选、逐条判断（采用|跳过|理由），"
          "结果写当日 log 回执行 [候选清单][联想入口]；写 relations，'无合适目标'也写 relations: []。" % card_arg)
    print("  □ 核心节点回填（#13.5）：涉及核心节点时把新卡补进 entity/synthesis/concept 卡正文骨干视图，"
          "log 回执写 [核心回填]。")
    print("  □ 投影重建：python tools/wiki-projection/rebuild_index.py，log 回执写 [投影]。")
    print("  □ 检索验收：用代表性关键词（非完整标题）定位新卡并沿关联找回语境，log 回执写 [检索验收]。")
    print("  □ 门禁检查：python tools/wiki-projection/ingest-check.py --gate --file %s"
          "（卡 A 三字段 / 卡 B log 五项 / 卡 C 核心回填反验，缺任一 FAIL）。" % card_arg)
    print("  回执格式：log 每卡一行，行首 [bos_id]，五项标记齐全："
          "[候选清单]… [联想入口]… [核心回填]… [检索验收]… [投影]…")


# ---------------- main ----------------

def main():
    ap = argparse.ArgumentParser(description="Wildcard BOS 入库防重与收尾门禁")
    ap.add_argument("--file", default="", help="新卡路径")
    ap.add_argument("--title", default="", help="检索标题（缺省取卡 frontmatter title）")
    ap.add_argument("--keywords", default="", help="逗号分隔关键词（缺省取卡 tags/keywords）")
    ap.add_argument("--scan", action="store_true", help="主题聚类写概念卡候选清单 _concept-candidates.md")
    ap.add_argument("--gate", action="store_true", help="收尾门禁校验：卡 A 三字段 / 卡 B log 五项 / 卡 C 核心回填")
    ap.add_argument("--expect-core-frontback", dest="expect_core", default=None,
                    help="显式声明须验核心回填的核心卡名")
    ap.add_argument("--root", default=None, help="卡片库根目录（默认 MY-WIKI/wiki）")
    args = ap.parse_args()
    root = args.root or WIKI

    if args.gate:
        if not args.file:
            print("--gate 需要 --file <新卡路径>", file=sys.stderr)
            return 1
        return check_final_gate(args.file, root=root, expect_core=args.expect_core)

    lib = load_lib(root)

    if args.scan:
        rows = scan_topics(lib)
        write_candidates(rows)
        print("概念候选 %d 条 → 写入 _concept-candidates.md，" % len(rows))
        print("（句一条；建卡须过用户的眼，不自动建卡）")

    if args.file:
        fm = parse_card(args.file) if os.path.isfile(args.file) else {}
        title = args.title or fm.get("title", os.path.basename(args.file)[:-3])
        kws_raw = args.keywords or (fm.get("tags", "") + "," + fm.get("keywords", ""))
        kws = [w.strip() for w in kws_raw.replace("[", "").replace("]", "")
               .replace('"', "").split(",") if w.strip()]
        bos_id = fm.get("bos_id", "")
        print("类目比对：%s" % title)
        print("  关键词：%s" % ("、".join(kws) if kws else "（无）"))
        hits = dedup(title, kws, bos_id, lib)
        if not hits:
            print("  候选重复 0 条")
        else:
            print("  候选重复 %d 条（≤3 条人工确认）：" % len(hits))
            for i, (s, f, why) in enumerate(hits, 1):
                print("  [%d] %s（%d 分：%s）" % (i, f, s, "；".join(why)))
        print_tail_checklist(args.file)

    return 0


if __name__ == "__main__":
    sys.exit(main())
