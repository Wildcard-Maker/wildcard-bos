# S1 验收：三场景走新索引，计加载字符量（一次性验收脚本，留档供检修）
import io, os, re

W = os.path.join(os.environ.get("WS") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "MY-WIKI", "wiki")
BRACKET_CLOSE = "]"

def read(p):
    return io.open(os.path.join(W, p), encoding="utf-8-sig").read()

def entity_refs(text):
    refs = set(re.findall(r"\[\[(entity-[^" + BRACKET_CLOSE + r"|]+)", text))
    for m in re.findall(r"entities:\s*\[([^" + BRACKET_CLOSE + r"]*)\]", text):
        for e in m.split(","):
            e = e.strip().strip('"')
            if e:
                refs.add(e if e.startswith("entity-") else "entity-" + e)
    return refs

map_txt = read("MAP.md")
print("MAP 大小:", os.path.getsize(os.path.join(W, "MAP.md")), "bytes（预算 3072）",
      "PASS" if os.path.getsize(os.path.join(W, "MAP.md")) <= 3072 else "FAIL")

# 场景1 查人：协作者B最近在忙什么
loaded = len(map_txt)
people = read("index-人物与机构.md")
hits = [ln for ln in people.splitlines() if "[[entity-协作者B]]" in ln]
loaded += sum(len(l) for l in hits) + len(read("entity-协作者B.md"))
print(f"场景1 查人（协作者B）: 命中 {len(hits)} 行，加载约 {loaded} 字符 → {'PASS' if hits else 'FAIL'}")

# 场景2 查项目：公司X什么状态
loaded = len(map_txt)
proj = read("index-项目矩阵.md")
hits = [ln for ln in proj.splitlines() if "公司X" in ln]
loaded += sum(len(l) for l in hits) + len(read("synthesis-公司X项目.md"))
print(f"场景2 查项目（公司X）: 命中 {len(hits)} 行，加载约 {loaded} 字符 → {'PASS' if hits else 'FAIL'}")

# 场景3 查交集：公司X与量子的共享主体（业务特性示例）
# 真实路径：hub 卡实体引用求交 → 不中则退到「双关键词卡＋实体名出现」的 grep 路径
loaded = len(map_txt)
mg = entity_refs(read("synthesis-公司X项目.md"))
quantum_files = [f for f in os.listdir(W) if f.endswith(".md") and "量子" in f]
cross_all = {}
for f in quantum_files:
    ents = entity_refs(read(f))
    cross = sorted(x.replace("entity-", "") for x in ents & mg)
    if cross:
        cross_all[f[:-3]] = cross
loaded += sum(len(read(f)) for f in ["synthesis-公司X项目.md"] + quantum_files[:6])
ok = bool(cross_all)
print(f"场景3a 查交集·实体引用相交（公司X∩量子）: {len(cross_all)} 张卡共享实体", "PASS" if ok else "未命中→走 3b")
for k, v in list(cross_all.items())[:5]:
    print(f"   {k[:48]} ∩ = {v[:6]}")

# 3b 兜底路径：同一张卡同时含两域关键词（记忆里的「公司X与量子共享主体」实际形态）
bridge = []
for f in sorted(os.listdir(W)):
    if not f.endswith(".md"):
        continue
    t = read(f)
    head = t.split("---")[1] if t.startswith("---") else t[:800]
    if "自动化" in head and "量子" in head:
        shared = [e.replace("entity-", "") for e in entity_refs(t) & mg]
        bridge.append((f[:-3], shared))
loaded += 2000
ok2 = bool(bridge)
print(f"场景3b 查交集·双关键词卡: {len(bridge)} 张卡同时含自动化与量子", "PASS" if ok2 else "FAIL")
for k, v in bridge[:6]:
    print(f"   {k[:56]} 共享实体={v[:5]}")
print(f"   加载约 {loaded} 字符（旧路径对照：index 全文 329,803）")
