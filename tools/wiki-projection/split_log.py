# log.md 按月切分（S2）：月文件＝本月条目一行清单＋全量明细；log.md 收为月度指针
# 一次性迁移工具；幂等保护（已切分则退出）。备份与清单落 实施备份-S2/
import io, os, re, sys, shutil, datetime

ROOT = os.environ.get("WS") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WIKI = os.path.join(ROOT, "MY-WIKI", "wiki")
LOG = os.path.join(WIKI, "log.md")
BK = os.path.join(ROOT, "COORDINATION", "运行记录", "20261125-LLM-Wiki架构评估", "实施备份-S2")
APPLY = "--apply" in sys.argv

HEADER = re.compile(r"^## \[(20\d{2})-(\d{2})-(\d{2})([^\]]*)\]\s*(.*)$")


def main():
    raw = io.open(LOG, encoding="utf-8-sig").read()
    if "本文件为月度指针" in raw:
        print("log.md 已是月度指针，退出（幂等保护）")
        return

    os.makedirs(BK, exist_ok=True)
    shutil.copy2(LOG, os.path.join(BK, "log-原样备份.md"))

    # 解析：文件头（首个日期头之前）＋条目块
    entries = []   # (year_month, one_line, full_block)
    cur = None
    preamble = []
    for ln in raw.splitlines(keepends=True):
        m = HEADER.match(ln.rstrip("\n"))
        if m:
            if cur:
                entries.append(cur)
            ym = f"{m.group(1)}-{m.group(2)}"
            one = ln.strip()
            cur = [ym, one, [ln]]
        else:
            if cur:
                cur[2].append(ln)
            else:
                preamble.append(ln)
    if cur:
        entries.append(cur)

    print(f"解析条目 {len(entries)} 条；文件头 {len(preamble)} 行")
    by_month = {}
    for ym, one, block in entries:
        by_month.setdefault(ym, []).append((one, block))

    # 每月：一行清单在前，全量明细在后
    for ym, items in sorted(by_month.items()):
        lines = [f"# 操作日志 {ym}", "",
                 f"> 本月 {len(items)} 条。上方清单一行一条供扫描；明细在下，保 `## [YYYY-MM-DD]` 头可回查。", "",
                 "## 本月条目清单", ""]
        for one, _ in items:
            lines.append(one)
        lines += ["", "## 明细", ""]
        for _, block in items:
            lines += block
            if not block[-1].endswith("\n"):
                lines.append("")
        fp = os.path.join(WIKI, f"log-{ym}.md")
        if APPLY:
            io.open(fp, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
        print(f"  log-{ym}.md: {len(items)} 条")

    # log.md 收为指针
    router = ["# Wiki 操作日志（月度指针）", "",
              "> 本文件为月度指针（2026-11-30 知识底库升级 S2）。明细按月在 log-YYYY-MM.md；",
              "> 旧版全文备份于 `COORDINATION/运行记录/20261125-LLM-Wiki架构评估/实施备份-S2/log-原样备份.md`。",
              "> 新条目追加到当月文件（无则建），条目保留 `## [YYYY-MM-DD] …` 头；入库防重走 ingest-check 脚本，不扫流水。", "",
              "## 月份清单", "",
              "| 月份 | 条数 | 文件 |", "|---|---|---|"]
    for ym in sorted(by_month, reverse=True):
        router.append(f"| {ym} | {len(by_month[ym])} | [log-{ym}.md](log-{ym}.md) |")
    router.append("")
    if APPLY:
        io.open(LOG, "w", encoding="utf-8", newline="\n").write("\n".join(router))

    # 污染事故备份挪进 S2 备份区（wiki 目录只放卡片与索引）
    bak = os.path.join(WIKI, "log.md.bak-pollution-20261129")
    if os.path.exists(bak) and APPLY:
        shutil.move(bak, os.path.join(BK, "log.md.bak-pollution-20261129"))
        print("  已挪 log.md.bak-pollution-20261129 → 实施备份-S2/")

    total = sum(len(v) for v in by_month.values())
    print(f"合计 {total} 条 / {len(by_month)} 个月")
    if not APPLY:
        print("（dry-run 未落写；加 --apply 执行）")


if __name__ == "__main__":
    main()
