"""G0 for recvrole3: recvrole2's fixtures under this import (results written here, not into recvrole2), plus scoring fixtures."""
import hashlib
import importlib.util
import json
import types


def main(M):
    # 1 recvrole2 fixtures through a shim whose HERE is this round's directory
    shim = types.SimpleNamespace(**{k: getattr(M.R2, k) for k in dir(M.R2) if not k.startswith("__")})
    shim.HERE = M.HERE
    spec = importlib.util.spec_from_file_location("recvrole2_fixtures_ro", M.R2.HERE / "fixtures.py")
    F2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(F2)
    F2.main(shim)
    p = M.HERE / "result.json"
    d = json.load(open(p, encoding="utf-8"))
    r2 = d.pop("G0")
    rows = []

    def ok(name, cond, info=None):
        rows.append({"name": name, "ok": bool(cond), "info": info})
        print("OK " if cond else "BAD", name, "" if cond else info)

    ok("R2 夹具在本轮导入下全过", r2["pass"], f"{r2['passed']}/{r2['n']}")
    ok("留出 SHA 与第 1 轮一致", hashlib.sha256(open(M.R1.HERE / "heldout.json", "rb").read()).hexdigest() == M.HELD_SHA)
    units = M.load_units()
    ok("30 个单元都在第 1 轮全量单元里找到别名和 shape", len(units) == 30 and all(u["found_full"] and u["aliases"] is not None and u["shape"] for u in units),
       [u["uid"] for u in units if not u["found_full"]])

    # 2 scoring
    U = [{"uid": "a", "origin": "x.c:1:write_mem", "aliases": []}, {"uid": "b", "origin": "x.c:9:read_mem", "aliases": []},
         {"uid": "c", "origin": "y.c:1:kvm_vm_ioctl_irq_line", "aliases": []}, {"uid": "d", "origin": "z.c:1:kvm_vm_ioctl_irq_line", "aliases": []},
         {"uid": "e", "origin": "w.c:1:foo", "aliases": ["q"]}]
    gs = M.groups(U)
    ok("S1 两对近似重复合成两组", sorted(map(sorted, gs)) == sorted([["a", "b"], ["c", "d"], ["e"]]), gs)
    lab = {"value": "p", "role": "使用前提", "predicates": ["非空"], "uses": [4, 5]}
    u = {"aliases": ["q"]}
    good = {"value": "q", "role": "使用前提", "requirement": {"predicate": "非空", "uses": [4]}}
    ok("S2 别名、谓词、uses 子集 → 全对", M.correct(lab, u, good, "已核对前提"))
    ok("S3 uses 超出标签 → 不对", not M.correct(lab, u, dict(good, requirement={"predicate": "非空", "uses": [4, 6]}), "已核对前提"))
    ok("S4 拒收 → 不对", not M.correct(lab, u, good, "拒收"))
    ok("S5 待补证按内容判对", M.correct(lab, u, good, "待补证"))
    ok("S6 不能裁定 → 不对且不进分母", not M.correct(dict(lab, role="不能裁定"), u, good, "已核对前提"))
    rows_ = [{"uid": x, "decidable": x != "e", "model_ok": x in ("a", "b", "c"), "prog_ok": x in ("a",), "label_role": "使用前提",
              "model": "已核对前提", "model_value": "p", "label_value": "p"} for x in "abcde"]
    g = M.gates(U, rows_)
    ok("S7 组口径：一组两个都对才算对，不能裁定的组不进分母", g["G1"]["groups_decidable"] == 2 and g["G1"]["groups_correct"] == 1, g["G1"])

    allok = all(r["ok"] for r in rows)
    d["G0"] = {"pass": allok, "n": len(rows), "passed": sum(r["ok"] for r in rows), "rows": rows, "recvrole2_fixtures": r2}
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("G0", allok, f"{sum(r['ok'] for r in rows)}/{len(rows)}")
