#!/usr/bin/env python3
"""check_anchors.py — MULTI-Expert 锚点全量机检

扫描 skill / 治理文档里的 md 文件，检查其中每个锚点是否真实存在、行号是否合法。

用法：
    python3 agent/check_anchors.py                 # 检查全部 skill + agent/*.md
    python3 agent/check_anchors.py <文件或目录>...  # 只检查指定范围
    python3 agent/check_anchors.py --quiet         # 只输出汇总与错误

检查的锚点形式
  A) 源码锚点  <路径>:L<行>            例  r94/m2d-core-9.1/M20_Step.r:L122
              <路径>:L<起>-L<止>        例  MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L113-L141
              <路径>:L<起>-L<止>,L<起>-L<止>
  B) 文档锚点  <文档文件名> §<节>       例  MULTI-2D_梳理文档.md §8.2    （只查文件是否存在）

路径解析规则（ARCHITECTURE.md §3）
  以 MULTI-3D.2026.2/ 或 $MULTI3D_ROOT/ 开头 → 相对 MULTI-3D 树（默认 ../MULTI-3D.2026.2）
  以 $MULTI_ROOT/ 开头                   → 相对 MULTI-2D 树（默认本脚本所在的 MULTI-2D.2026.3）
  以 $MULTI_LIBS/ 开头                   → 相对外部工具前缀（默认 /home/ubuntu/local）
  其它                                   → 相对 MULTI-2D 树（既有 2D skill 的约定）

退出码：0 = 全部通过；1 = 存在坏锚点。
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT2D = os.path.dirname(HERE)                       # $MULTI_ROOT
LIBS = os.environ.get("MULTI_LIBS", os.path.dirname(ROOT2D))
ROOT3D = os.environ.get("MULTI3D_ROOT", os.path.join(LIBS, "MULTI-3D.2026.2"))

SCAN_DEFAULT = [os.path.join(ROOT2D, ".claude", "skills"), HERE]
DOC_EXEMPT_DIRS = (os.path.join("agent", "pitfalls"),      # 踩坑实录：路径保留原样，不检查
                    os.path.join("agent", "TEMPLATES"),    # 模板里是占位符
                    os.path.join("agent", "proposals"))    # 提案草稿
SKIP_NAMES = {"check_anchors.py"}

SRC_RE = re.compile(
    r"(?P<path>[^\s`:：，；（）()\[\]<>*\"'|=]+?):"
    r"(?P<lines>L\d+(?:-L\d+)?(?:,L\d+(?:-L\d+)?)*)")
DOC_RE = re.compile(
    r"(?P<name>[\w\-.\u4e00-\u9fff]+(?:\.md|\.pdf|\.tex|\.txt))\s?§")

FILE_CACHE = {}


def nlines(path):
    if path not in FILE_CACHE:
        try:
            with open(path, "rb") as f:
                FILE_CACHE[path] = f.read().count(b"\n") + 1
        except OSError:
            FILE_CACHE[path] = None
    return FILE_CACHE[path]


_INDEX = None


def build_index():
    """短文件名索引：r94/<模块>/、work/、根目录下的全部文件（按 basename 与路径后缀检索）。"""
    global _INDEX
    if _INDEX is not None:
        return _INDEX
    idx = {}
    roots = [os.path.join(ROOT2D, "r94"), os.path.join(ROOT2D, "work"), ROOT2D,
             os.path.join(ROOT3D, "r94"), os.path.join(ROOT3D, "cases"), ROOT3D]
    for root in roots:
        for dp, dns, fns in os.walk(root):
            depth = os.path.relpath(dp, root).count(os.sep)
            if depth > 2 or "/.git" in dp or dp.endswith(".git"):
                dns[:] = []
                continue
            if root in (ROOT2D, ROOT3D) and depth >= 1:
                dns[:] = []          # 根目录只索引一层
            for fn in fns:
                idx.setdefault(fn, []).append(os.path.join(dp, fn))
    _INDEX = idx
    return idx


def find_short(path):
    """既有 2D skill 常用短名（M20_Step.r:L63、m150304.f95:L368、tables/README:L14）。"""
    idx = build_index()
    cands = idx.get(os.path.basename(path), [])
    if "/" in path:                      # 带目录的短路径：只接受路径后缀完全匹配的
        cands = [c for c in cands if c.replace(os.sep, "/").endswith("/" + path)]
    return sorted(set(cands))


def resolve(path):
    """返回 (绝对路径列表, 说明)；无法解析返回 ([], 原因)。"""
    if path.startswith("MULTI-3D.2026.2/"):
        return [os.path.join(LIBS, path)], None
    if path.startswith("$MULTI3D_ROOT/"):
        return [os.path.join(ROOT3D, path[len("$MULTI3D_ROOT/"):])], None
    if path.startswith("$MULTI_ROOT/"):
        return [os.path.join(ROOT2D, path[len("$MULTI_ROOT/"):])], None
    if path.startswith("$MULTI_LIBS/"):
        return [os.path.join(LIBS, path[len("$MULTI_LIBS/"):])], None
    if path.startswith("$MULTI_APP/"):
        return [], "应用路径不在检查范围"
    if "$" in path or "..." in path:
        return [], "未知路径变量或占位符"
    if path.startswith("~"):
        return [os.path.expanduser(path)], None
    if os.path.isabs(path):
        return [path], None
    if "/" not in path:
        c = find_short(path)            # 短文件名：先看 3D 树里有没有同名文件
        c3 = [x for x in c if x.startswith(ROOT3D)]
        return (c3 or c), None if (c3 or c) else "找不到文件"
    full = os.path.join(ROOT2D, path)
    if os.path.exists(full):
        return [full], None
    c = find_short(path)                # 相对某模块目录的短路径（tables/README、cli/eos_convert.py）
    return c, None if c else "找不到文件"


def looks_like_source(path):
    """排除被误识别为锚点的 'xx:L..' 形式（如时间 12:L?）。要求路径带扩展名或目录。"""
    return ("/" in path or "\\" in path or re.search(r"\.\w+$", path)) and not path.startswith("-")


def iter_md(targets):
    for t in targets:
        if os.path.isfile(t):
            yield t
        elif os.path.isdir(t):
            for dp, _, fns in os.walk(t):
                if any(seg in dp for seg in DOC_EXEMPT_DIRS):
                    continue
                for fn in sorted(fns):
                    if fn.endswith(".md"):
                        yield os.path.join(dp, fn)


_MD_INDEX = None


def md_index():
    """项目内全部 md 文件索引（不含 r94/、cases/、validation_cases/ 等重目录）。"""
    global _MD_INDEX
    if _MD_INDEX is not None:
        return _MD_INDEX
    out = []
    for dp, dns, fns in os.walk(ROOT2D):
        rel = os.path.relpath(dp, ROOT2D)
        top = rel.split(os.sep)[0]
        if rel != "." and top in ("r94", "cases", "validation_cases", ".git",
                                  "installer", "archive", "node_modules"):
            dns[:] = []
            continue
        if rel.count(os.sep) > 4:
            dns[:] = []
            continue
        out += [os.path.join(dp, f) for f in fns if f.endswith(".md")]
    _MD_INDEX = out
    return out


_DOC3D = None


def doc_index_3d():
    """3D 树内的文档索引：manual_zh/、各模块 doc/、手册、README。"""
    global _DOC3D
    if _DOC3D is not None:
        return _DOC3D
    out = []
    for dp, dns, fns in os.walk(ROOT3D):
        rel = os.path.relpath(dp, ROOT3D)
        top = rel.split(os.sep)[0]
        if rel != "." and top in ("archive", "installer", "cases", "work"):
            dns[:] = []
            continue
        if rel.count(os.sep) > 4:
            dns[:] = []
            continue
        out += [os.path.join(dp, f) for f in fns
                if f.endswith((".md", ".pdf", ".tex", ".txt", ".README")) or f == "README"]
    _DOC3D = out
    return out


def check_file(path, errors, stats):
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    # 引用机检自身输出的行（以 ✗ 开头）里是故意展示的坏锚点，跳过
    text = "\n".join(ln for ln in text.split("\n") if not ln.lstrip().startswith("✗"))
    # 代码块里的注释同样要求锚点真实，所以不跳过代码块。
    for m in SRC_RE.finditer(text):
        sp, lines = m.group("path"), m.group("lines")
        if not looks_like_source(sp):
            continue
        stats["src"] += 1
        paths, why = resolve(sp)
        line = text.count("\n", 0, m.start()) + 1
        where = f"{os.path.relpath(path, ROOT2D)}:{line}"
        if not paths:
            errors.append(f"{where}  无法解析: {sp}:{lines}  ({why})")
            continue
        counts = [n for n in (nlines(x) for x in paths) if n]
        if not counts:
            errors.append(f"{where}  文件不存在: {sp}:{lines}")
            continue
        for part in lines.split(","):
            a, _, b = part[1:].partition("-L")
            a = int(a)
            b = int(b) if b else a
            if not any(1 <= a <= b <= n for n in counts):   # 多个同名文件时，任一满足即通过
                errors.append(f"{where}  行号越界: {sp}:{part}  (文件共 {counts[0]} 行)")
    for m in DOC_RE.finditer(text):
        name = m.group("name")
        stats["doc"] += 1
        line = text.count("\n", 0, m.start()) + 1
        base = name if "/" in name else os.path.basename(name)
        d = os.path.dirname(path)
        cands = [os.path.join(d, base), os.path.join(d, "knowledge", base),
                 os.path.join(os.path.dirname(d), "knowledge", base),
                 os.path.join(ROOT2D, base), os.path.join(ROOT3D, base),
                 os.path.join(ROOT3D, "manual_zh", base),              # 中文手册 PDF
                 os.path.join(ROOT3D, "r94", "26_MULTI-3D.1", "doc", "MULTI_manual.pdf"),
                 os.path.join(ROOT3D, "r94", "26_MULTI-3D.1", "doc", base),
                 os.path.join(ROOT3D, "manual_zh", "chapters", base),
                 os.path.join(ROOT2D, "agent", base), os.path.join(ROOT2D, "docs", base),
                 os.path.join(ROOT2D, name), os.path.join(ROOT3D, name)]
        # 跨 skill 知识文件、治理模板、项目内其它 md（inversion/PLAN.md 等）：按文件名在整个项目里找
        hits = [x for x in md_index() if x.endswith(os.sep + base)]
        hits += [x for x in doc_index_3d() if x.endswith(os.sep + base)]
        if not any(os.path.exists(c) for c in cands) and not hits:
            errors.append(f"{os.path.relpath(path, ROOT2D)}:{line}  文档不存在: {name}")


def main(argv):
    quiet = "--quiet" in argv
    targets = [a for a in argv if not a.startswith("--")] or SCAN_DEFAULT
    errors, stats = [], {"src": 0, "doc": 0}
    files = list(iter_md(targets))
    for p in files:
        check_file(p, errors, stats)
    per = {}
    for e in errors:
        per[e.split(":", 1)[0]] = per.get(e.split(":", 1)[0], 0) + 1
    print(f"检查文件 {len(files)} 个；源码锚点 {stats['src']} 个；文档锚点 {stats['doc']} 个；"
          f"问题 {len(errors)} 处")
    if not quiet:
        for e in errors:
            print("  ✗", e)
    elif errors:
        for k, v in sorted(per.items(), key=lambda kv: -kv[1]):
            print(f"  {v:4d}  {k}")
    if errors:
        print("根目录: MULTI-2D =", ROOT2D, "| MULTI-3D =", ROOT3D, "| LIBS =", LIBS)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
