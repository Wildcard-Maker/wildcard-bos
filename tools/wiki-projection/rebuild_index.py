# 索引投影重建：从卡片元数据全量生成三片索引＋资料月清单＋别名词典(auto)
# 设计：卡片是权威，本脚本产物是投影；幂等（每次从卡片重新生成整片）；无 LLM、秒级
# 产物：index-项目矩阵.md / index-人物与机构.md / index-认知与方法.md / index-资料清单.md / aliases.json
import io, os, re, json, sys, datetime

ROOT = os.environ.get("WS") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WIKI = os.path.join(ROOT, "MY-WIKI", "wiki")
LINE_BUDGET = 300          # 每片行数预算，超出在体检里亮灯
GIST_LEN = 110             # 索引行正文截断字数

# —— 项目判定：项目矩阵总览链接里的 hub 卡名＋标题后缀规则
PROJECT_SUFFIX = re.compile(r"(项目|计划|募资|清盘|重启|化债|重组|处置|维权|合作)$")
# —— 机构判定词（标题/摘要命中任一）
ORG_WORDS = re.compile(r"(公司|集团|资本|银行|协会|研究院|研究所|中心|学院|大学|基金|合伙|有限|医院|学会|商会|事务所|管委会|示范区|平台|机构|部委|局$|厂|店)")
# —— 实体行内类型标记（旧 index 行里的人工标注）
MARK_PERSON = ("（人物）", "(人物)")
MARK_ORG = ("（公司）", "(公司)", "（机构）", "(机构)")
MARK_PROJ = ("（项目）", "(项目)", "（项目方向）", "(项目方向)")
# —— 认知三分关键词
LIFE_KW = re.compile(r"(人生|战略|主线|主场|愿景|文明备份|工程学|个人战略|野咖|内核|生命力)")
JUDGE_KW = re.compile(r"(判断|思维|因果|条件|机会|决策|理解|试错|结构化|收窄|效果推理|建模|叙事事实比)")


def parse_card(path):
    text = io.open(path, encoding="utf-8-sig").read()
    fm, body = {}, text
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end > 0:
            for ln in text[4:end].splitlines():
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    fm[k.strip()] = v.strip()
            body = text[end + 4:]
    return fm, body


def field(fm, key):
    v = fm.get(key, "")
    if v.startswith('"') and v.endswith('"'):
        try:
            v = json.loads(v)
        except ValueError:
            v = v[1:-1]
    return v


def gist(s, n=GIST_LEN):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def month_of(name, fm):
    for pat in (r"(20\d{2})-(\d{2})-\d{2}", r"(20\d{2})(\d{2})\d{2}"):
        m = re.search(pat, name)
        if m:
            return f"{m.group(1)}-{m.group(2)}"
    occ = field(fm, "occurred_at") or field(fm, "created") or ""
    m = re.match(r"(20\d{2})-(\d{2})", occ)
    return f"{m.group(1)}-{m.group(2)}" if m else "未标月"


def load_cards():
    cards = []
    for f in sorted(os.listdir(WIKI)):
        if not f.endswith(".md") or f.startswith("index") or f == "MAP.md":
            continue
        fm, body = parse_card(os.path.join(WIKI, f))
        stem = f[:-3]
        prefix = stem.split("-", 1)[0]
        title = field(fm, "title") or stem.split("-", 1)[-1]
        line = field(fm, "index_line") or field(fm, "summary") or gist(body.replace("#", ""), 80)
        tags = field(fm, "tags").strip("[]").replace('"', "") if fm.get("tags") else ""
        links = len(re.findall(r"\[\[", body))
        ents = field(fm, "entities").strip("[]").replace('"', "") if fm.get("entities") else ""
        cards.append({
            "stem": stem, "prefix": prefix, "title": title, "fm": fm, "body": body,
            "line": line, "tags": tags, "updated": field(fm, "updated") or field(fm, "created") or "",
            "hub_score": links + len([x for x in ents.split(",") if x.strip()]),
            "ents": ents,
        })
    return cards


def load_matrix_projects():
    # 从项目矩阵总览抽：项目名 → (领域, 状态, 优先级, hub 链接)
    p = os.path.join(WIKI, "synthesis-项目矩阵总览.md")
    if not os.path.exists(p):
        return {}
    text = io.open(p, encoding="utf-8-sig").read()
    out = {}
    for ln in text.splitlines():
        if not ln.startswith("|") or "[[" not in ln:
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if len(cells) < 5 or not re.match(r"^\d+$", cells[0]):
            continue
        name = re.sub(r"\*\*", "", cells[1])
        hubs = [h.rstrip("\\") for h in re.findall(r"\[\[([^\]|]+)", ln)]
        out[name] = {"领域": cells[2], "状态": cells[3], "优先级": cells[4], "hubs": hubs}
    return out


def classify_entity(card):
    line = card["line"]
    t = card["title"]
    for mk in MARK_PROJ:
        if mk in line:
            return "project"
    # 原始标题含「项目/计划」（含括号内，如「公司X（协作者B矿产项目）」）判项目
    if re.search(r"(项目|计划)", t):
        return "project"
    t2 = re.sub(r"（[^）]*）$", "", t).strip()
    if PROJECT_SUFFIX.search(t2):
        return "project"
    for mk in MARK_ORG:
        if mk in line:
            return "org"
    for mk in MARK_PERSON:
        if mk in line:
            return "person"
    if ORG_WORDS.search(t):
        return "org"
    return "person"


def classify_synthesis(card, matrix_hubs):
    if card["stem"] in matrix_hubs:
        return "project"
    if PROJECT_SUFFIX.search(card["title"]):
        return "project"
    return "cognitive"


def rep_matters(card):
    # 代表事项：relations 目标 → tags 前几个
    rel = field(card["fm"], "relations")
    if rel:
        targets = re.findall(r"target:\s*([^\n,}]+)", rel)
        if targets:
            return "、".join(t.strip().strip('"\'') for t in targets[:4])
    tags = [t.strip() for t in card["tags"].split(",") if t.strip()]
    return "、".join(tags[:4])


def render_entry(card, with_date=True, matter=False):
    d = card["updated"][5:] if with_date and card["updated"] else ""
    head = f'- [[{card["stem"]}]]' + (f'（{d}）' if d else '')
    mid = f'：{rep_matters(card)}｜' if matter else '：'
    return head + mid + gist(card["line"])


def main():
    cards = load_cards()
    matrix = load_matrix_projects()
    matrix_hubs = {h for v in matrix.values() for h in v["hubs"]}

    ents = [c for c in cards if c["prefix"] == "entity"]
    proj_ents = [c for c in ents if classify_entity(c) == "project"]
    people = [c for c in ents if classify_entity(c) != "project"]
    syn = [c for c in cards if c["prefix"] == "synthesis"]
    syn_proj = [c for c in syn if classify_synthesis(c, matrix_hubs) == "project"]
    syn_cog = [c for c in syn if classify_synthesis(c, matrix_hubs) == "cognitive"]
    concepts = [c for c in cards if c["prefix"] in ("concept", "comparison")]
    sources = [c for c in cards if c["prefix"] == "source"]

    now = datetime.date.today().isoformat()
    hdr = f"<!-- 本文件由 tools/wiki-projection/rebuild_index.py 自动生成（{now}）；权威在卡片，勿手改——改卡片后重跑脚本 -->\n"

    # ===== 1) 项目矩阵 =====
    groups, seen = {}, set()
    for name, meta in matrix.items():
        groups.setdefault(meta["领域"], []).append((name, meta))
        seen.update(meta["hubs"])
    extra = [c for c in syn_proj + proj_ents if c["stem"] not in seen]
    lines = [hdr, "# index-项目矩阵", "",
             "> 按《项目矩阵总览》口径组织（领域分组＋状态／优先级）；矩阵外新增项目单列、不预设分层。一行＝一个项目或项目 hub 卡。", ""]
    for dom in sorted(groups):
        lines.append(f"## {dom}")
        for name, meta in groups[dom]:
            hub_links = " ".join(f"[[{h}]]" for h in meta["hubs"][:3])
            lines.append(f"- **{name}**（{meta['状态']}｜{meta['优先级']}）：{hub_links}")
        lines.append("")
    if extra:
        lines.append("## 矩阵外新增项目（待纳入总览）")
        for c in sorted(extra, key=lambda x: x["updated"], reverse=True):
            lines.append(render_entry(c))
        lines.append("")
    # 项目相关实体（项目方向）
    lines.append("## 项目方向实体")
    for c in sorted(proj_ents, key=lambda x: x["updated"], reverse=True):
        lines.append(render_entry(c, matter=True))
    fp = os.path.join(WIKI, "index-项目矩阵.md")
    io.open(fp, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    n_proj = len(lines)

    # ===== 2) 人物与机构 =====
    hubs = sorted(people, key=lambda x: -x["hub_score"])[:15]
    hub_stems = {c["stem"] for c in hubs}
    lines = [hdr, "# index-人物与机构", "",
             "> 实体卡（人物/机构）按活跃度（updated）排列，跨项目枢纽置顶。代表事项自动提取，卡片更新时在摘要行补写。", "",
             "## 跨项目枢纽（★）"]
    for c in hubs:
        lines.append(f"★ " + render_entry(c, matter=True))
    lines.append("")
    lines.append("## 全部人物与机构（按活跃度）")
    for c in sorted(people, key=lambda x: x["updated"], reverse=True):
        mark = "★ " if c["stem"] in hub_stems else ""
        lines.append(mark + render_entry(c, matter=True))
    fp = os.path.join(WIKI, "index-人物与机构.md")
    io.open(fp, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    n_people = len(lines)

    # ===== 3) 认知与方法 =====
    def cog_group(c):
        s = c["title"] + " " + c["line"][:200]
        if LIFE_KW.search(s):
            return "人生战略"
        if JUDGE_KW.search(s):
            return "判断框架"
        return "方法论"

    lines = [hdr, "# index-认知与方法", "",
             "> concept/synthesis（非项目）/comparison 卡，按方法论／判断框架／人生战略三分（启发式分组，可调词表重跑）。", ""]
    all_cog = concepts + syn_cog
    for g in ("方法论", "判断框架", "人生战略"):
        rows = sorted([c for c in all_cog if cog_group(c) == g], key=lambda x: x["updated"], reverse=True)
        lines.append(f"## {g}（{len(rows)}）")
        for c in rows:
            lines.append(render_entry(c))
        lines.append("")
    fp = os.path.join(WIKI, "index-认知与方法.md")
    io.open(fp, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    n_cog = len(lines)

    # ===== 4) 资料清单（按月） =====
    by_month = {}
    for c in sources:
        by_month.setdefault(month_of(c["stem"], c["fm"]), []).append(c)
    lines = [hdr, "# index-资料清单", "",
             "> source 卡按月文件名清单（一行一卡）；模糊检索直接 grep 本文件或卡内 keywords，不必通读。", ""]
    for m in sorted(by_month, reverse=True):
        rows = sorted(by_month[m], key=lambda x: x["stem"], reverse=True)
        lines.append(f"## {m}（{len(rows)}）")
        for c in rows:
            lines.append(f'- [[{c["stem"]}]]：{gist(c["line"], 70)}')
        lines.append("")
    fp = os.path.join(WIKI, "index-资料清单.md")
    io.open(fp, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    n_src = len(lines)

    # ===== 5) 别名词典（auto 段重生成，manual 段保留） =====
    al_path = os.path.join(WIKI, "aliases.json")
    manual = {}
    if os.path.exists(al_path):
        try:
            manual = json.load(io.open(al_path, encoding="utf-8")).get("manual", {})
        except ValueError:
            manual = {}
    pat = re.compile(r"(?:别名|又称|花名|外号|绰号|原名|本名|化名|笔名|简称|误写|异文|代称)[^\w]{0,4}[:：「『\"]?([^\n」』\"]{1,20})")
    auto = {}
    for c in cards:
        for m in pat.finditer(c["body"][:6000] + " " + c["line"][:400]):
            frag = m.group(1).strip().strip("：:。，,、（）()")
            for piece in re.split(r"[、/／]", frag):
                piece = piece.strip()
                if 1 < len(piece) <= 12 and piece != c["title"]:
                    auto.setdefault(piece, []).append(c["stem"])
    aliases = {"manual": manual,
               "auto": {k: sorted(set(v)) for k, v in sorted(auto.items())},
               "generated_at": now}
    io.open(al_path, "w", encoding="utf-8", newline="\n").write(json.dumps(aliases, ensure_ascii=False, indent=1))

    # ===== 体检 =====
    print("== 投影重建体检 ==")
    for label, n in [("index-项目矩阵", n_proj), ("index-人物与机构", n_people),
                     ("index-认知与方法", n_cog), ("index-资料清单", n_src)]:
        fp = os.path.join(WIKI, label + ".md")
        size = os.path.getsize(fp)
        flag = ""
        entry_lines = n - 6
        if label != "index-资料清单" and entry_lines > LINE_BUDGET:
            flag = f" ⚠ 超行数预算 {LINE_BUDGET}"
        print(f"  {label}: {size:,} bytes / 约 {entry_lines} 行{flag}")
    print(f"  aliases.json: auto {len(auto)} 条 / manual {len(manual)} 条")
    print(f"  卡片总数 {len(cards)}：entity {len(ents)}（人机构 {len(people)}＋项目实体 {len(proj_ents)}）"
          f" concept+comparison {len(concepts)} synthesis {len(syn)}（项目 {len(syn_proj)}＋认知 {len(syn_cog)}）source {len(sources)}")


if __name__ == "__main__":
    main()
