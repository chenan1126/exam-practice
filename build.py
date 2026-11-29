"""從 vault 的考古題 md 產生刷題網站的 data.js 與圖片。

用法：python3 -I build.py   （在任何目錄都可以）
"""
import os, re, json, glob, shutil

VAULT = "/Users/chenan/Documents/chenan_vault"
ROOT = os.path.join(VAULT, "40 Sources", "資工所考古題")
OUT = os.path.dirname(os.path.abspath(__file__))
TAG = re.compile(r"^🏷️ (?:Q(\S+) )?\[概念:: ([^\]]*)\](.*)$")

SUBJECTS = {("中央", "軟體"), ("交大", "軟體"), ("清大", "計算機科學")}
MOCKS = [("中央", 112), ("交大", 113), ("中央", 113), ("清大", 108),
         ("中央", 114), ("交大", 114), ("中央", 115), ("交大", 115), ("清大", 109)]
MOCK_SET = set(MOCKS)

UNITS = [
    ("U1", "線性結構", ["expression-conversion", "stack", "queue", "linked-list",
                      "array-matrix-storage", "pointer-memory", "c-programming"]),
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
                       "algorithm-design", "string-matching"]),
]
SCHOOL_ORDER = {"中央": 0, "交大": 1, "清大": 2}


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
    # 跳過標題行
    while start < len(lines) and (not lines[start].strip() or lines[start].startswith("# ")):
        start += 1
    out, prev_end, i = [], start, 0
    while i < len(lines):
        m = TAG.match(lines[i])
        if not m:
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


def fix_images(body, school, subject):
    def rep(m):
        name = m.group(1).split("|")[0].strip()
        src = os.path.join(ROOT, school, subject, name)
        if not os.path.exists(src):
            return m.group(0)
        dst_dir = os.path.join(OUT, "img")
        os.makedirs(dst_dir, exist_ok=True)
        shutil.copy2(src, os.path.join(dst_dir, name))
        return f"![](img/{name})"
    body = re.sub(r"!\[[^\]]*\]\(([^)]+)\)", rep, body)
    body = re.sub(r"!\[\[([^\]]+)\]\]", rep, body)
    return body


def main():
    qs = []
    for path in sorted(glob.glob(os.path.join(ROOT, "*", "*", "*.md"))):
        if "考點分析" in path:
            continue
        parts = os.path.relpath(path, ROOT).split(os.sep)
        if (parts[0], parts[1]) not in SUBJECTS:
            continue
        qs.extend(scan_file(path))
    if os.path.isdir(os.path.join(OUT, "img")):
        shutil.rmtree(os.path.join(OUT, "img"))
    last = {}
    for q in qs:
        q["prev"] = last.get(q["file"], "")
        last[q["file"]] = f"{q['file']}:{q['line']}"
    for k, q in enumerate(qs):
        q["id"] = f"{q['file']}:{q['line']}"
        q["body"] = fix_images(q["body"], q["school"], q["subject"])
        q["label"] = f"{q['school']}{q['year']} Q{q['q']}"

    units = []
    for uid, name, concepts in UNITS:
        items = [q for q in qs if q["concepts"][0] in concepts
                 and (q["school"], q["year"]) not in MOCK_SET]
        items.sort(key=lambda q: (SCHOOL_ORDER[q["school"]],
                                  0 if (q["school"] == "中央" and (q["key"] or q["repeat"])) else 1,
                                  q["year"], q["line"]))
        units.append(dict(id=uid, name=name, kind="unit", qids=[q["id"] for q in items]))
    for school, year in MOCKS:
        items = [q for q in qs if q["school"] == school and q["year"] == year]
        items.sort(key=lambda q: q["line"])
        units.append(dict(id=f"M-{school}{year}", name=f"模考 {school} {year}", kind="mock",
                          qids=[q["id"] for q in items]))

    used = {i for u in units for i in u["qids"]}
    data = dict(questions={q["id"]: {k: q[k] for k in
                                     ("label", "school", "year", "q", "file", "line", "concepts",
                                      "key", "repeat", "body", "prev")}
                           for q in qs if q["id"] in used or any(q["id"] == p.get("prev") for p in qs if p["id"] in used)},
                units=units)
    with open(os.path.join(OUT, "data.js"), "w", encoding="utf-8") as f:
        f.write("window.DATA = ")
        json.dump(data, f, ensure_ascii=False)
        f.write(";\n")
    for u in units:
        print(u["id"], u["name"], len(u["qids"]))


if __name__ == "__main__":
    main()
