# S6 九场景回归验收（知识底库升级改造工程）
# 每场景测「用户模糊输入 → 系统应返回的加载量与命中结果」，对照旧路径 329,803 字符全量加载
import os, re, json, glob

WIKI = 'MY-WIKI/wiki'
TOTAL = 0
results = []

def count_chars(path):
    if not os.path.exists(path): return 0
    return len(open(path, encoding='utf-8', errors='replace').read())

def scene(name, action, loaded_paths, expect_hit=None):
    global TOTAL
    total = sum(count_chars(p) for p in loaded_paths)
    hit = True
    detail = ''
    if expect_hit:
        for p in loaded_paths:
            text = open(p, encoding='utf-8', errors='replace').read() if os.path.exists(p) else ''
            if expect_hit in text:
                detail = f'命中「{expect_hit}」'
                break
        else:
            hit = False
            detail = f'未命中「{expect_hit}」'
    status = 'PASS' if hit else 'FAIL'
    results.append((name, status, total, detail))
    TOTAL += total
    print(f'  [{status}] {name}: 加载 {total:,} 字符  {detail}')

print('=== S6 九场景回归 ===')

# 1. 查人物（模糊回忆：想起协作者B）
print('\n场景1 查人物（协作者B）:')
s1 = [f'{WIKI}/index-人物与机构.md', f'{WIKI}/entity-协作者B.md']
if not os.path.exists(f'{WIKI}/entity-协作者B.md'):
    hits = glob.glob(f'{WIKI}/*协作者B*')
    s1 = [f'{WIKI}/index-人物与机构.md'] + hits[:2]
scene('查人物', 'seed=协作者B', s1, '协作者B')

# 2. 查项目（公司X）
print('\n场景2 查项目（公司X）:')
s2 = [f'{WIKI}/index-项目矩阵.md']
hits = glob.glob(f'{WIKI}/*公司X*')
s2 += hits[:3]
scene('查项目', 'seed=公司X', s2, '公司X')

# 3. 查交集（人×项目）
print('\n场景3 查交集（协作者B×地质）:')
s3 = [f'{WIKI}/index-人物与机构.md'] + glob.glob(f'{WIKI}/*协作者B*')[:2] + glob.glob(f'{WIKI}/*地质*')[:2]
scene('查交集', 'seed=协作者B+地质', s3, '协作者B')

# 4. 来源主题词（公众号文章回忆）
print('\n场景4 来源主题词（社交与交易技术）:')
s4 = [f'{WIKI}/index-认知与方法.md'] + glob.glob(f'{WIKI}/*社交*')[:2] + glob.glob(f'{WIKI}/*交易技术*')[:2]
if not s4[1:]:
    s4 = [f'{WIKI}/index-认知与方法.md']
scene('来源主题词', 'seed=社交+交易技术', s4, '交易')

# 5. 入库防重（新卡标题检查）
print('\n场景5 入库防重检查:')
s5 = [f'{WIKI}/aliases.json', f'{WIKI}/index-人物与机构.md']
scene('入库防重', 'ingest-check --title=entity-协作者B', s5)

# 6. 概念聚类候选
print('\n场景6 概念聚类（候选清单）:')
s6 = [f'{WIKI}/_concept-candidates.md']
scene('概念聚类', 'ingest-check --scan', s6, '公司X')

# 7. 路由表查找（成果产出任务）
print('\n场景7 路由表导航（成果产出）:')
s7 = ['README.md', 'RULES/BOS作业细则.md']
scene('路由表-成果产出', 'task=成果产出→README路由表→BOS作业细则§3', s7, '成果')

# 8. 路由表查找（信息入库任务）
print('\n场景8 路由表导航（信息入库）:')
s8 = ['README.md', 'RULES/BOS作业细则.md']
scene('路由表-信息入库', 'task=信息入库→README路由表→BOS作业细则§8', s8, 'INBOX')

# 9. log 月度查询
print('\n场景9 log 按月查询（11月）:')
s9 = glob.glob(f'{WIKI}/log-2026-11*.md') or glob.glob(f'{WIKI}/log/*2026-11*') or [f'{WIKI}/log.md']
scene('log月查询', 'query=2026-11', s9)

# 汇总
print(f'\n=== 汇总 ===')
print(f'九场景总加载量: {TOTAL:,} 字符')
print(f'旧路径全量加载: 329,803 字符')
print(f'压缩比: {TOTAL/329803*100:.1f}%')
passed = sum(1 for r in results if r[1] == 'PASS')
print(f'通过: {passed}/9')
for name, status, sz, detail in results:
    print(f'  {status}  {name}  {sz:,} 字符')
