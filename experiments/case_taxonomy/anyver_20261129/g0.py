"""G0: every hard-coded version / path in the modules the chain actually loads, and whether anyver overrides it. WSL.
Loads the stage modules the same way anyver does (no stage is run), then scans their source files."""
import ast
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(HERE))
import anyver as AV  # noqa: E402

v = AV.Ver("df2908090cda")
AV.CURRENT[0] = v
AV._wire(v)
for d in ("p1xvprove_20261128", "official_20261128", "cls2_20261128", "evid4_20261128"):
    sys.path.insert(0, str(CT / d))
import p1xvprove  # noqa: E402,F401
import build  # noqa: E402,F401
import cls2  # noqa: E402,F401
import evid4  # noqa: E402,F401
import bres_w  # noqa: E402,F401
import layer5  # noqa: E402,F401
import layer_c  # noqa: E402,F401
import pp  # noqa: E402,F401

PAT = re.compile(r"df2908090cda|/root/repos/linux|/root/work/[\w./{}-]*")
over = set()
for node in ast.walk(ast.parse((HERE / "anyver.py").read_text(encoding="utf-8"))):
    if isinstance(node, ast.Assign):
        for t in node.targets:
            for e in (t.elts if isinstance(t, ast.Tuple) else [t]):
                if isinstance(e, ast.Attribute):
                    over.add(e.attr)
mods = sorted({(n, Path(m.__file__).resolve()) for n, m in list(sys.modules.items())
               if getattr(m, "__file__", None) and str(Path(m.__file__).resolve()).startswith(str(CT)) and "anyver_" not in m.__file__},
              key=lambda x: str(x[1]))
rows = []
for name, f in mods:
    src = f.read_text(encoding="utf-8", errors="replace").split("\n")
    for i, l in enumerate(src, 1):
        s = l.strip()
        if not PAT.search(l) or s.startswith("#") or s.startswith('"""') and i < 8:
            continue
        m = re.match(r"^([A-Z][A-Z0-9_]*)\s*=", l)
        const = m.group(1) if m else None
        refs = sum(1 for x in src if const and re.search(rf"\b{const}\b", x)) - 1 if const else None
        if const and const in over:
            kind = "已覆盖（anyver 改模块常量）"
        elif const and refs == 0:
            kind = "定义了但模块内没用到"
        elif const:
            kind = "模块常量，anyver 没覆盖"
        else:
            kind = "写在函数里（非模块常量）"
        rows.append({"module": name, "file": str(f.relative_to(CT)), "line": i, "const": const, "kind": kind, "text": s[:140]})
from collections import Counter  # noqa: E402
summary = {"modules": len(mods), "hits": len(rows), "by_kind": dict(Counter(r["kind"] for r in rows))}
json.dump({"summary": summary, "modules": [str(f.relative_to(CT)) for _, f in mods], "rows": rows},
          open(HERE / "hardcoded_scan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False))
for r in rows:
    if r["kind"] in ("模块常量，anyver 没覆盖", "写在函数里（非模块常量）"):
        print(" ", r["kind"][:6], r["file"], r["line"], r["text"][:110])
