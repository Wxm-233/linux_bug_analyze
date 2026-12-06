"""b1_pipeline_leads_20261206: Verify pipeline.py B1 triage integration (G0) & record 5-lead forensic audit (G1)."""
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
REPO = CT.parent.parent
sys.path.insert(0, str(REPO))

from static_analyzer import pipeline as PL  # noqa: E402
from static_analyzer import recv_premise as RP  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402

LINUX_GIT = Path("/root/repos/linux")
OUT = HERE / "out"
DF_TABLE = CT / "pathproof_20261206/out/table_pathv2_df2908090cda.json"
DF_REC_DIR = Path("/root/work/anyver/df2908090cda")
B1_SCAN = CT / "b1width_20261206/out/b1_df_scan.json"
B1_CACHE = CT / "llm_b1_triage_20261206/out/cache"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    checks = []

    def ok(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond), "detail": detail})
        print(f"{'OK  ' if cond else 'FAIL'} {name}" + (f" ({detail})" if detail else ""))

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        # 1. Pipeline with b1_triage_mode="off" (0-diff baseline)
        out_off = td / "run_off"
        tbl_off, man_off = PL.run_pipeline(
            rev="df2908090cda", src_root=LINUX_GIT, rec_dir=DF_REC_DIR,
            base_table_path=DF_TABLE, base_cards_dir=None, out_dir=out_off,
            ws_profile="none", recv_mode="off", noise_filter_mode="v1",
            ec_domain_mode="v1", rank_mode="v3", b1_triage_mode="off",
        )
        ok(
            "P-01 b1_triage=off 无旁表文件且 manifest 0 新增键",
            "b1_triage_summary" not in man_off
            and not (out_off / "b1_triage_full.json").exists()
            and not (out_off / "b1_high_risk_queue.json").exists(),
        )

        # 2. Pipeline with b1_triage_mode="cached" + missing input -> graceful skip
        out_skip = td / "run_skip"
        _tbl_s, man_skip = PL.run_pipeline(
            rev="df2908090cda", src_root=LINUX_GIT, rec_dir=DF_REC_DIR,
            base_table_path=DF_TABLE, base_cards_dir=None, out_dir=out_skip,
            ws_profile="none", recv_mode="off", noise_filter_mode="v1",
            ec_domain_mode="v1", rank_mode="v3", b1_triage_mode="cached",
        )
        ok(
            "P-02 缺少 B1 输入时优雅降级记录 skipped=True",
            man_skip.get("b1_triage_summary", {}).get("skipped") is True
            and man_skip["b1_triage_summary"].get("reason") == "missing_b1_input",
        )

        # 3. Full CLI end-to-end run with --b1-triage cached on df2908090cda (0 live calls)
        out_cli = OUT / "df_pipeline_b1_cached"
        cmd = [
            sys.executable, "-m", "static_analyzer.pipeline",
            "--rev", "df2908090cda",
            "--src", str(LINUX_GIT),
            "--rec-dir", str(DF_REC_DIR),
            "--table", str(DF_TABLE),
            "--out", str(out_cli),
            "--ws", "none",
            "--recv", "off",
            "--noise-filter", "v1",
            "--ec-domain", "v1",
            "--rank-mode", "v3",
            "--b1-triage", "cached",
            "--b1-scan-json", str(B1_SCAN),
            "--b1-cache-dir", str(B1_CACHE),
        ]
        r = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True)
        ok("P-03 CLI --b1-triage cached 退出码 0", r.returncode == 0, r.stdout.strip() or r.stderr[-200:])
        man_cli = TU.jload(out_cli / "pipeline_manifest.json")
        hq = TU.jload(out_cli / "b1_high_risk_queue.json")
        full_b1 = TU.jload(out_cli / "b1_triage_full.json")
        s = man_cli["b1_triage_summary"]
        hq_funcs = {x["func"] for x in hq["rows"]}
        ok(
            "P-04 离线 0 调用产出 17 行/17 族高危队列且 ≤20 准入线过关",
            s["live_calls"] == 0 and s["cache_hits"] == 57
            and s["raw_rows"] == 58 and s["benign_downgraded_rows"] == 25
            and hq["high_risk_rows"] == 17 and hq["high_risk_families"] == 17
            and hq["le20_ceiling_pass"] is True and len(full_b1["rows"]) == 58,
            f"hq={hq['high_risk_rows']}/{hq['high_risk_families']} hits={s['cache_hits']} live={s['live_calls']}",
        )
        expected_funcs = {
            "crash_shrink_memory", "srcu_should_expedite",
            "protmem_pool_op_dyn_free", "protmem_pool_op_static_free",
            "uefi_init", "wb_update_dirty_ratelimit", "bfq_update_rate_reset",
        }
        ok(
            "P-05 高危队列包含 2/2 已知真缺陷及全部 5 处新疑点",
            expected_funcs.issubset(hq_funcs),
            f"missing={sorted(expected_funcs - hq_funcs)}",
        )
        # Main table & ranked_queue 0-diff vs b1_triage=off
        rk_off = TU.jload(out_off / "ranked_queue.json")
        rk_cli = TU.jload(out_cli / "ranked_queue.json")
        ok(
            "P-06 开启 B1 旁表精筛对主表与 ranked_queue 零侵入（逐字节一致）",
            rk_off == rk_cli,
        )

    # 4. Run full regression suites: llm_witness G0 + llm_b1_triage G0 (includes sacore4 92 fixtures!)
    r_w = subprocess.run([sys.executable, str(CT / "llm_witness_20261206/run_witness.py"), "g0"], capture_output=True, text=True)
    r_b = subprocess.run([sys.executable, str(CT / "llm_b1_triage_20261206/run_b1_triage.py"), "g0"], capture_output=True, text=True)
    ok("P-07 既有回归全过（llm_witness 15/15 + sacore4 92/92 + llm_b1_triage 9/9）", r_w.returncode == 0 and r_b.returncode == 0)

    # 5. Kernel repo clean check
    head = subprocess.check_output(["git", "-C", str(LINUX_GIT), "rev-parse", "--short=12", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", str(LINUX_GIT), "status", "--short"], text=True).strip()
    ok("P-08 /root/repos/linux 干净停在 df2908090cda", head == "df2908090cda" and not dirty, f"head={head}")

    all_pass = all(c["pass"] for c in checks)
    TU.jdump({"g0_pass": all_pass, "passed": sum(c["pass"] for c in checks), "total": len(checks), "checks": checks}, OUT / "g0_pipeline_verify.json")
    print(f"\nPIPELINE B1 VERIFY: {'PASS' if all_pass else 'FAIL'} ({sum(c['pass'] for c in checks)}/{len(checks)})")
    if not all_pass:
        sys.exit(1)


if __name__ == "__main__":
    main()
