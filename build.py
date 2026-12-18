"""從 vault 的考古題 md 產生刷題網站的 data.js 與圖片。

用法：python3 -I build.py   （在任何目錄都可以）
單元依「主要概念」（標籤第一個概念）分配；沒被任何單元列到的概念會進該科的「其他」。
單元題依 [重複::] 標籤去重；共用同一段題目的小題合成一張卡。
"""
import os, re, json, glob, shutil

VAULT = os.environ.get("VAULT", "/Users/chenan/Documents/chenan_vault")
ROOT = os.path.join(VAULT, "40 Sources", "資工所考古題")
OUT = os.path.dirname(os.path.abspath(__file__))
TAG = re.compile(r"^🏷️ (?:Q(\S+) )?\[概念:: ([^\]]*)\](.*)$")
SCHOOL_ORDER = {"中央": 0, "交大": 1}
# 每單元最多出幾題（題多的概念優先輪流抽）。刷題只用來找弱點，錯的檢討時再加出。
UNIT_CAP = 10
# 不常考的概念不出單元題（模考仍保留整份考卷）：主要概念在中央、交大都只出現在 ≤ RARE_MAX_YEARS 個年份。
# 約等於 cshub 重要度 1（出現年份 < 15%）在兩校都成立。
RARE_MAX_YEARS = 1

# 每一科：使用哪些考卷資料夾、模考、單元（分組標題, [(單元 id, 名稱, [概念…])]）
SECTIONS = [
    dict(id="sw", name="軟體", folders=[("中央", "軟體"), ("交大", "軟體")],
         mocks=[("中央", 112), ("交大", 113), ("中央", 113),
                ("中央", 114), ("交大", 114), ("中央", 115), ("交大", 115)],
         groups=[("資料結構＋演算法", [
             ("U1", "線性結構", ["expression-conversion", "stack", "queue", "linked-list",
                               "array-matrix-storage", "pointer-memory", "c-programming", "sparse-matrix"]),
             ("U2", "Hashing", ["hashing"]),
             ("U3", "樹、BST、Heap", ["tree-traversal", "binary-tree-properties", "bst", "heap",
                                   "advanced-heap", "heapsort"]),
             ("U4", "平衡樹", ["avl-tree", "red-black-tree", "b-tree"]),
             ("U5", "Sorting", ["sorting-comparison", "quicksort", "mergesort", "linear-time-sort",
                                "selection-median", "lower-bound", "searching"]),
             ("U6", "複雜度與遞迴", ["asymptotic-notation", "recurrence-solving", "master-theorem",
                                 "recursion", "divide-and-conquer"]),
             ("U7", "圖", ["graph-representation", "bfs-dfs", "topological-sort",
                          "graph-connectivity", "aoe-critical-path"]),
             ("U8", "最短路徑", ["shortest-path"]),
             ("U9", "MST＋Greedy", ["mst", "greedy", "huffman-coding"]),
             ("U10", "Max flow", ["network-flow"]),
             ("U11", "DP", ["dynamic-programming"]),
             ("U12", "NP＋進階", ["np-completeness", "reduction", "approximation-algorithm",
                                "backtracking-branch-bound", "amortized-analysis", "union-find",
                                "algorithm-design", "string-matching", "randomized-algorithm",
                                "matching", "computability"]),
         ])],
         strict=True),
    dict(id="math", name="數學", folders=[("中央", "數學"), ("交大", "數學")],
         mocks=[("中央", 113), ("交大", 114), ("中央", 114), ("中央", 115), ("交大", 115)],
         groups=[
             ("線性代數", [
                 ("LA1", "線性方程組與矩陣", ["linear-system-gauss", "matrix-operations", "matrix-inverse",
                                        "elementary-matrix", "lu-decomposition"]),
                 ("LA2", "行列式", ["determinant"]),
                 ("LA3", "向量空間", ["vector-space", "subspace", "linear-independence", "basis-dimension",
                                  "rank-nullity", "four-fundamental-subspaces"]),
                 ("LA4", "線性變換", ["linear-transformation", "change-of-basis", "similar-matrix"]),
                 ("LA5", "內積與正交", ["inner-product", "orthogonality-projection", "gram-schmidt-qr",
                                   "least-squares", "orthogonal-matrix"]),
                 ("LA6", "特徵值與對角化", ["eigenvalue", "diagonalization", "cayley-hamilton",
                                      "matrix-power-function"]),
                 ("LA7", "對稱、正定、SVD", ["symmetric-matrix", "positive-definite", "quadratic-form", "svd",
                                       "hermitian-unitary", "numerical-methods"]),
             ]),
             ("離散數學", [
                 ("DM1", "邏輯與證明", ["propositional-logic", "predicate-logic", "proof-methods", "induction"]),
                 ("DM2", "集合、函數、關係", ["set-theory", "function", "cardinality", "relation-properties",
                                        "equivalence-relation", "partial-order"]),
                 ("DM3", "計數與機率", ["counting", "pigeonhole", "inclusion-exclusion", "probability",
                                   "random-variable"]),
                 ("DM4", "遞迴關係與生成函數", ["recurrence-relation", "generating-function"]),
                 ("DM5", "數論與代數", ["number-theory", "modular-arithmetic", "algebraic-structure",
                                   "cryptography", "boolean-algebra-kmap", "automata-language"]),
                 ("DM6", "圖論與樹", ["graph-basics", "isomorphism", "euler-hamilton", "planar-graph",
                                  "graph-coloring", "tree-theory", "matching"]),
             ]),
         ],
         strict=True),
    dict(id="hw", name="硬體", folders=[("中央", "硬體"), ("交大", "硬體")],
         mocks=[("中央", 113), ("交大", 114), ("中央", 114), ("中央", 115), ("交大", 115)],
         groups=[
             ("計算機組織", [
                 ("CO1", "效能", ["performance-cpi", "amdahl", "power-energy", "computer-abstraction",
                                "roofline-model", "dependability-availability"]),
                 ("CO2", "ISA 與 MIPS", ["mips-assembly", "instruction-encoding", "isa-design", "addressing-mode",
                                       "risc-cisc", "procedure-call-stack", "endian", "compiler",
                                       "programming-language"]),
                 ("CO3", "數字表示與算術", ["integer-representation", "ieee754", "alu-design",
                                     "multiplication-division", "adder-cla", "digital-logic-circuit",
                                     "boolean-algebra-kmap"]),
                 ("CO4", "Datapath 與控制", ["datapath-single-multi", "control-signals", "exception-handling"]),
                 ("CO5", "Pipeline 與 hazard", ["pipeline-basics", "data-hazard-forwarding", "load-use-stall",
                                             "control-hazard", "branch-prediction", "structural-hazard",
                                             "loop-unrolling"]),
                 ("CO6", "ILP 與平行", ["ilp-multiple-issue", "register-renaming", "dynamic-scheduling",
                                     "parallel-multicore", "gpu-simd", "hardware-multithreading",
                                     "interconnect-network", "cache-coherence", "ai-accelerator"]),
                 ("CO7", "Cache 與記憶體", ["cache-mapping-bits", "cache-amat", "cache-miss-types",
                                        "cache-simulation", "multilevel-cache", "cache-write-policy",
                                        "memory-hierarchy", "memory-locality", "memory-technology",
                                        "memory-interleaving", "tlb-cache-interaction"]),
                 ("CO8", "I/O 與儲存", ["dma", "io-polling-interrupt", "raid", "ecc-hamming",
                                     "disk-access-time", "ssd", "io-bus", "graphics-frame-buffer"]),
             ]),
             ("作業系統", [
                 ("OS1", "OS 結構與保護", ["os-structure", "dual-mode", "system-call", "interrupt-trap",
                                      "privileged-instruction", "microkernel", "mechanism-policy", "boot",
                                      "virtualization", "container", "linux-x86-practice",
                                      "multiprogramming", "security-attack", "buffer-overflow",
                                      "least-privilege", "network-protocol", "ip-addressing", "socket"]),
                 ("OS2", "Process 與 Thread", ["process-state", "context-switch-pcb", "fork-exec",
                                             "thread-model", "thread-shared-resources", "ipc", "pipe",
                                             "message-passing", "implicit-threading",
                                             "thread-scheduling-scope", "memory-layout"]),
                 ("OS3", "CPU 排班", ["cpu-scheduling", "round-robin", "sjf-srtf", "priority-scheduling",
                                    "multilevel-queue", "multiprocessor-scheduling", "scheduling-starvation",
                                    "real-time", "priority-inversion"]),
                 ("OS4", "同步", ["semaphore", "critical-section", "spinlock", "race-condition", "monitor",
                                "atomic-instruction", "producer-consumer", "readers-writers",
                                "dining-philosophers", "transaction-atomicity"]),
                 ("OS5", "Deadlock", ["deadlock-handling", "deadlock-conditions", "bankers-algorithm",
                                    "resource-allocation-graph"]),
                 ("OS6", "記憶體管理", ["paging", "page-table-structure", "page-table-size", "page-table-bits",
                                   "tlb-eat", "segmentation", "fragmentation", "contiguous-allocation",
                                   "address-binding", "dynamic-loading-linking", "kernel-memory-allocation",
                                   "page-size"]),
                 ("OS7", "虛擬記憶體", ["virtual-memory", "page-replacement", "demand-paging", "page-fault",
                                   "thrashing-working-set", "copy-on-write", "mmap"]),
                 ("OS8", "檔案系統與 I/O", ["file-system-ops", "file-allocation", "directory-link",
                                       "inode-max-file-size", "vfs-page-cache", "file-system-layout",
                                       "disk-scheduling", "io-subsystem", "blocking-io"]),
             ]),
         ],
         strict=False),
]


def scan_file(path):
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    school, subject = rel.split("/")[0], rel.split("/")[1]
    lines = open(path, encoding="utf-8").read().split("\n")
    ym = re.search(r"^year:\s*(\d+)", "\n".join(lines[:15]), re.M)
    year = int(ym.group(1)) if ym else 0
    start = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                start = i + 1
                break
    while start < len(lines) and (not lines[start].strip() or lines[start].startswith("# ")):
        start += 1
    out, prev_end, i = [], start, 0
    while i < len(lines):
        if not TAG.match(lines[i]):
            i += 1
            continue
        group, j = [], i
        while j < len(lines) and TAG.match(lines[j]):
            group.append((j, TAG.match(lines[j])))
            j += 1
        body = "\n".join(lines[prev_end:i]).strip("\n")
        for ln, mm in group:
            concepts = [c.strip() for c in mm.group(2).split(",")]
            rest = mm.group(3)
            q = mm.group(1)
            if not q:
                qm = re.search(r"^\s*(?:-\s*)?(?:#+\s*)?(?:\*\*)?(\d+)\s*[.、)]", body, re.M)
                q = qm.group(1) if qm else "?"
            rep = re.search(r"\[重複:: ([^\]]*)\]", rest)
            out.append(dict(school=school, subject=subject, year=year, q=q,
                            file=os.path.basename(path)[:-3], line=ln + 1,
                            concepts=concepts, key="重點::" in rest,
                            repeat=rep.group(1) if rep else "", body=body))
        prev_end = j
        i = j
    return out


def merge_shared(qs):
    """幾個小題共用同一段題目時合成一張卡，避免同一段題目連續出現好幾次。"""
    out, seen = [], {}
    for q in qs:
        k = (q["file"], q["body"])
        if k not in seen:
            seen[k] = dict(q, nums=[q["q"]])
            out.append(seen[k])
            continue
        m = seen[k]
        m["nums"].append(q["q"])
        m["concepts"] = m["concepts"] + [c for c in q["concepts"] if c not in m["concepts"]]
        m["key"] = m["key"] or q["key"]
        m["repeat"] = ", ".join(dict.fromkeys(x for x in (m["repeat"] + ", " + q["repeat"]).split(", ") if x))
    return out


def dedupe(pool, sort_key):
    """依 [重複::] 標籤分組，每組只留一份考卷的版本（同一份考卷內的小題都保留）。
    留小題最多的那份，一樣多就留排序在前的。回傳 (保留清單, 移除清單)。"""
    by_num = {}
    for q in pool:
        for n in q["nums"]:
            by_num.setdefault((q["school"], q["year"], n), []).append(q)
    parent = {q["id"]: q["id"] for q in pool}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    for q in pool:
        for school, year, n in re.findall(r"(中央|交大|清大)(\d+) Q(?:問答|申論)?(\d+)", q["repeat"]):
            # 同一份考卷可能有兩個相同題號（不同大題），用概念重疊來分辨
            for o in by_num.get((school, int(year), n), []):
                if o["file"] != q["file"] and set(o["concepts"]) & set(q["concepts"]):
                    parent[find(q["id"])] = find(o["id"])
    groups = {}
    for q in pool:
        groups.setdefault(find(q["id"]), []).append(q)
    kept, dropped = [], []
    for g in groups.values():
        g.sort(key=sort_key)
        parts = {}
        for q in g:
            parts[q["file"]] = parts.get(q["file"], 0) + len(q["nums"])
        keep = max(parts, key=parts.get)
        for q in g:
            (kept if q["file"] == keep else dropped).append(q)
    return kept, dropped


def pick(items):
    """每個主要概念輪流抽一題，直到上限。概念內：重點／重複優先、年份新的優先，中央與交大輪流。"""
    by_concept = {}
    for q in items:
        by_concept.setdefault(q["concepts"][0], []).append(q)
    queues = []
    for qs in sorted(by_concept.values(), key=len, reverse=True):
        schools = {}
        for q in sorted(qs, key=lambda q: (not (q["key"] or q["repeat"]), -q["year"], q["line"])):
            schools.setdefault(q["school"], []).append(q)
        order = sorted(schools, key=SCHOOL_ORDER.get)
        queues.append([schools[k][i] for i in range(len(qs)) for k in order if i < len(schools[k])])
    cap = UNIT_CAP
    out = [qs[i] for i in range(len(items)) for qs in queues if i < len(qs)]
    return out[:cap]


RECENT = (113, 114, 115)


def importance(share):
    """cshub 的重要度：出題年份比例 ≥70% 5、≥50% 4、≥30% 3、≥15% 2，其餘 1。"""
    return 5 if share >= .7 else 4 if share >= .5 else 3 if share >= .3 else 2 if share >= .15 else 1


def unit_stats(raw, section_folders, concepts):
    """單元在中央、交大的題數、重要度（兩校取平均），以及中央＋交大近三年（113–115）比例的升溫／降溫。"""
    pool = [q for q in raw if (q["school"], q["subject"]) in section_folders]
    mine = [q for q in pool if q["concepts"][0] in concepts]
    info, shares = {}, []
    for school in ("中央", "交大"):
        ys = {q["year"] for q in pool if q["school"] == school}
        hit = {q["year"] for q in mine if q["school"] == school}
        info[school] = sum(q["school"] == school for q in mine)
        if ys:
            shares.append(len(hit) / len(ys))
    imp = importance(sum(shares) / len(shares)) if shares else 1

    def ratio(years_in):
        tot = sum(q["year"] in years_in(q["year"]) for q in pool)
        return sum(1 for q in mine if q["year"] in years_in(q["year"])) / tot if tot else 0
    new = ratio(lambda y: RECENT)
    old = ratio(lambda y: () if y in RECENT else (y,))
    trend = ""
    if old and new >= old * 1.3 and new - old >= .02:
        trend = "升溫"
    elif new <= old * .7 and old - new >= .02:
        trend = "降溫"
    return dict(ncu=info["中央"], nycu=info["交大"], imp=imp, trend=trend)


def fix_images(body, school, subject):
    def rep(m):
        name = m.group(1).split("|")[0].strip()
        src = os.path.join(ROOT, school, subject, name)
        if not os.path.exists(src):
            return m.group(0)
        shutil.copy2(src, os.path.join(OUT, "img", name))
        return f"![](img/{name})"
    body = re.sub(r"!\[[^\]]*\]\(([^)]+)\)", rep, body)
    return re.sub(r"!\[\[([^\]]+)\]\]", rep, body)


def main():
    folders = {f for s in SECTIONS for f in s["folders"]}
    qs, raw = [], []
    for path in sorted(glob.glob(os.path.join(ROOT, "*", "*", "*.md"))):
        if "考點分析" in path:
            continue
        parts = os.path.relpath(path, ROOT).split(os.sep)
        if (parts[0], parts[1]) in folders:
            items = scan_file(path)
            raw.extend(items)
            qs.extend(merge_shared(items))
    if os.path.isdir(os.path.join(OUT, "img")):
        shutil.rmtree(os.path.join(OUT, "img"))
    os.makedirs(os.path.join(OUT, "img"))
    last = {}
    for q in qs:
        q["id"] = f"{q['file']}:{q['line']}"
        q["prev"] = last.get(q["file"], "")
        last[q["file"]] = q["id"]
        q["body"] = fix_images(q["body"], q["school"], q["subject"])
        nums = q["nums"]
        q["label"] = f"{q['school']}{q['year']} Q{nums[0]}" + (f"–{nums[-1]}" if len(nums) > 1 else "")

    sort_key = lambda q: (SCHOOL_ORDER[q["school"]], 0 if (q["school"] == "中央" and (q["key"] or q["repeat"])) else 1,
                          q["year"], q["line"])
    years = {}
    for q in raw:
        if q["school"] in ("中央", "交大"):
            years.setdefault(q["concepts"][0], {}).setdefault(q["school"], set()).add(q["year"])
    main_concepts = {q["concepts"][0] for q in raw}
    rare = {c for c in main_concepts
            if all(len(years.get(c, {}).get(k, ())) <= RARE_MAX_YEARS for k in ("中央", "交大"))}
    print("不常考、不出單元題的概念：", " ".join(sorted(rare)))

    sections = []
    for s in SECTIONS:
        pool = [q for q in qs if (q["school"], q["subject"]) in s["folders"]]
        hold = set(s["mocks"]) | set(s.get("exclude", []))
        # 單元題去掉重複；模考維持整份考卷
        practice, dropped = dedupe([q for q in pool if (q["school"], q["year"]) not in hold], sort_key)
        print(s["name"], "移除重複", len(dropped), "題")
        n = len(practice)
        practice = [q for q in practice if q["concepts"][0] not in rare]
        print(s["name"], "移除不常考", n - len(practice), "題")
        listed = {c for _, units in s["groups"] for _, _, cs in units for c in cs}
        groups = []
        for gname, units in s["groups"]:
            us = []
            for uid, name, cs in units:
                items = sorted(pick([q for q in practice if q["concepts"][0] in cs]), key=sort_key)
                us.append(dict(id=uid, name=name, kind="unit", qids=[q["id"] for q in items],
                               **unit_stats(raw, s["folders"], set(cs))))
            groups.append(dict(name=gname, units=us))
        # 清大計算機科學同時含離散與演算法，各自只收列到的概念
        other = sorted([q for q in practice if q["concepts"][0] not in listed and q["subject"] != "計算機科學"],
                       key=sort_key)
        if True:
            if other:
                other = sorted(pick(other), key=sort_key)
                groups[-1]["units"].append(dict(id=f"{s['id']}-other", name="其他", kind="unit",
                                                qids=[q["id"] for q in other]))
        mocks = []
        for school, year in s["mocks"]:
            items = sorted([q for q in pool if q["school"] == school and q["year"] == year],
                           key=lambda q: q["line"])
            mocks.append(dict(id=f"M-{s['id']}-{school}{year}", name=f"模考 {s['name']} {school} {year}",
                              kind="mock", qids=[q["id"] for q in items]))
        groups.append(dict(name="模考（整份計時）", units=mocks))
        sections.append(dict(id=s["id"], name=s["name"], groups=groups))

    used = {i for s in sections for g in s["groups"] for u in g["units"] for i in u["qids"]}
    used |= {qq["prev"] for qq in qs if qq["id"] in used and qq["prev"]}
    data = dict(questions={q["id"]: {k: q[k] for k in ("label", "school", "year", "q", "concepts",
                                                       "key", "repeat", "body", "prev")}
                           for q in qs if q["id"] in used},
                sections=sections)
    with open(os.path.join(OUT, "data.js"), "w", encoding="utf-8") as f:
        f.write("window.DATA = ")
        json.dump(data, f, ensure_ascii=False)
        f.write(";\n")
    for s in sections:
        for g in s["groups"]:
            print(s["name"], g["name"], " ".join(
                f"{u['id']}:{len(u['qids'])}" + (f"(★{u['imp']} 中央{u['ncu']}/交大{u['nycu']}{u['trend']})" if "imp" in u else "")
                for u in g["units"]))


if __name__ == "__main__":
    main()
