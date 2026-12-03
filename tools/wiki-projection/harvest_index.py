# 收割旧 index.md 的精编行进卡片 frontmatter 的 index_line 字段
# 一次性迁移工具（S1）：旧行权威 → 卡上权威；输出 harvest-mapping.json 供审计与回滚
import io, os, re, json, sys

WIKI = os.path.join(os.environ.get("WS") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "MY-WIKI", "wiki")
INDEX = os.path.join(WIKI, "index.md")
BACKUP = os.path.join(os.environ.get("WS") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                      "COORDINATION", "运行记录", "20261125-LLM-Wiki架构评估", "实施备份-S1")
APPLY = "--apply" in sys.argv

# 行首形态：- [[卡名]]（…）：… / - [[卡名]]：… / - [[卡名]] —— …（含缩进）
ENTRY = re.compile(r"^\s*-\s*\[\[([^\]|]+?)(?:\|[^\]]*)?\]\]\s*(.*)$")


def parse_frontmatter(text):
    # 返回 (frontmatter 行列表, 正文)；无 frontmatter 时 fm 为空
    if text.startswith("﻿"):
        text = text[1:]
    if not text.startswith("---\n"):
        return [], text
    end = text.find("\n---", 4)
    if end < 0:
        return [], text
    fm_lines = text[4:end].splitlines()
    body = text[end + 4:]
    return fm_lines, body


def extract_field(fm_lines, key):
    for ln in fm_lines:
        if ln.startswith(key + ":"):
            return ln.split(":", 1)[1].strip()
    return ""


def main():
    raw = io.open(INDEX, encoding="utf-8-sig").read()
    # 卡名 → 最富的一行（纵览与按类型分有重复条目，取最长）
    best = {}
    for ln in raw.splitlines():
        m = ENTRY.match(ln)
        if not m:
            continue
        name, rest = m.group(1).strip(), m.group(2).strip()
        if not name or "/" in name:
            continue
        cur = best.get(name, "")
        if len(rest) > len(cur):
            best[name] = rest
    print(f"index 条目卡数（去重取最长）: {len(best)}")

    mapping, written, no_fm, no_file, replaced = {}, 0, [], [], 0
    for name, line in sorted(best.items()):
        fp = os.path.join(WIKI, name + ".md")
        if not os.path.exists(fp):
            no_file.append(name)
            continue
        text = io.open(fp, encoding="utf-8-sig").read()
        fm_lines, body = parse_frontmatter(text)
        if not fm_lines:
            no_fm.append(name)
            continue
        old = extract_field(fm_lines, "index_line")
        val = json.dumps(line, ensure_ascii=False)
        if old == val:
            mapping[name] = {"line_len": len(line), "status": "unchanged"}
            continue
        # 改写/新增 index_line：统一放 frontmatter 末行
        new_fm = [ln for ln in fm_lines if not ln.startswith("index_line:")]
        if old:
            replaced += 1
        new_fm.append(f"index_line: {val}")
        out = "---\n" + "\n".join(new_fm) + "\n---" + body
        if APPLY:
            io.open(fp, "w", encoding="utf-8", newline="\n").write(out)
        mapping[name] = {"line_len": len(line), "status": "written" if APPLY else "dry"}
        written += 1

    os.makedirs(BACKUP, exist_ok=True)
    io.open(os.path.join(BACKUP, "harvest-mapping.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(mapping, ensure_ascii=False, indent=1))
    print(f"写入 index_line: {written} 张（其中替换旧值 {replaced}）")
    print(f"无 frontmatter 跳过: {len(no_fm)} 张")
    print(f"index 有条目但缺文件: {len(no_file)} 张")
    if no_fm[:10]:
        print("  无frontmatter样例:", no_fm[:10])
    if no_file[:10]:
        print("  缺文件样例:", no_file[:10])
    # 文件数对账
    cards = [f for f in os.listdir(WIKI) if f.endswith(".md")]
    matched = len([n for n in best if os.path.exists(os.path.join(WIKI, n + ".md"))])
    print(f"库内 md 卡 {len(cards)} 张，index 命中 {matched}，未进 index {len(cards) - matched}")
    if not APPLY:
        print("（dry-run 未落写；加 --apply 执行）")


if __name__ == "__main__":
    main()
