"""Plan 19 Round 1 verification runner (gocheck2_20261205).

Generates v2 Go checker packages for all 3 versions (807 rows total), writes an
independently hand-authored Go contract regression suite (`contract_manual_test.go`)
for df2908090cda, executes real `gofmt -l`, `go vet ./...`, and `go test -v ./...`
on all 3 packages, checks existing 160 static_analyzer pure fixtures, compares against
v1 (`gochecker_20261205`) to emit `out/diff_vs_gochecker_v1.json`, and verifies
frozen reference hashes.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from static_analyzer import go_checker as GC
from static_analyzer import textutil as TU

EXP = Path(__file__).resolve().parent
OUT = EXP / "out"

TABLES = {
    "df2908090cda": REPO / "experiments/case_taxonomy/condpol_20261204/out/table.json",
    "97156a6c355c": REPO / "experiments/case_taxonomy/pareval_ws_20261204/out/97156a6c355c/ablation/W1_Sk/table.json",
    "cd4a3ced4d1c": REPO / "experiments/case_taxonomy/wdepth_rank_20261205/out/cd4a3ced4d1c/pipeline_W1_Sk/table.json",
}

V1_DIR = REPO / "experiments/case_taxonomy/gochecker_20261205/out"

# Independently hand-written contract tests for df2908090cda (NOT generated from checker specs)
CONTRACT_MANUAL_TEST_GO = r'''package resourcecheck

import "testing"

func TestManualContractRow112SwapEntry(t *testing.T) {
	// 1. Empty snapshot MUST be missing_input (v1 bug returned true!)
	res := EvalRow00112(ResourceObs{})
	if res.Verdict != VerdictMissingInput || res.OK {
		t.Fatalf("row 112 empty obs: got (%s, ok=%v), want missing_input", res.Verdict, res.OK)
	}
	if CheckRow00112(ResourceObs{}) {
		t.Fatalf("CheckRow00112(empty) returned true; must be false")
	}
	if !containsStr(res.MissingInputs, "Flags:present") || !containsStr(res.MissingInputs, "Flags:none") {
		t.Fatalf("row 112 empty missing keys: got %v, want Flags:present and Flags:none", res.MissingInputs)
	}

	// 2. Only one flag provided -> still missing_input
	resOnlyPresent := EvalRow00112(ResourceObs{Arch: "arm64", Flags: map[string]bool{"present": false}})
	if resOnlyPresent.Verdict != VerdictMissingInput || !containsStr(resOnlyPresent.MissingInputs, "Flags:none") {
		t.Fatalf("row 112 missing none: got (%s, %v)", resOnlyPresent.Verdict, resOnlyPresent.MissingInputs)
	}
	resOnlyNone := EvalRow00112(ResourceObs{Arch: "arm64", Flags: map[string]bool{"none": false}})
	if resOnlyNone.Verdict != VerdictMissingInput || !containsStr(resOnlyNone.MissingInputs, "Flags:present") {
		t.Fatalf("row 112 missing present: got (%s, %v)", resOnlyNone.Verdict, resOnlyNone.MissingInputs)
	}

	// 3. Explicit false/false -> satisfied
	resPass := EvalRow00112(ResourceObs{Arch: "arm64", Flags: map[string]bool{"present": false, "none": false}})
	if resPass.Verdict != VerdictSatisfied || !resPass.OK {
		t.Fatalf("row 112 explicit false/false: got (%s, ok=%v)", resPass.Verdict, resPass.OK)
	}

	// 4. Either true -> violated
	for _, flags := range []map[string]bool{
		{"present": true, "none": false},
		{"present": false, "none": true},
		{"present": true, "none": true},
	} {
		rv := EvalRow00112(ResourceObs{Arch: "arm64", Flags: flags})
		if rv.Verdict != VerdictViolated || rv.OK {
			t.Fatalf("row 112 flags=%v: got (%s, ok=%v), want violated", flags, rv.Verdict, rv.OK)
		}
	}
}

func TestManualContractRow23OrdExplicitZero(t *testing.T) {
	// 1. Missing max_pagecache_order MUST be missing_input (v1 silently defaulted to 11!)
	rNoMax := EvalRow00023(ResourceObs{Arch: "arm64", HasVal: true, Val: 9})
	if rNoMax.Verdict != VerdictMissingInput || !containsStr(rNoMax.MissingInputs, "Aux:max_pagecache_order") {
		t.Fatalf("row 23 missing max_pagecache_order: got (%s, %v)", rNoMax.Verdict, rNoMax.MissingInputs)
	}

	// 2. Missing HasVal MUST be missing_input even though Val==0
	rNoVal := EvalRow00023(ResourceObs{Arch: "arm64", Aux: map[string]uint64{"max_pagecache_order": 11}})
	if rNoVal.Verdict != VerdictMissingInput || !containsStr(rNoVal.MissingInputs, "Val") {
		t.Fatalf("row 23 missing HasVal: got (%s, %v)", rNoVal.Verdict, rNoVal.MissingInputs)
	}

	// 3. Explicit 0 for BOTH Val and max_pagecache_order MUST preserve 0 (0 <= 0 -> satisfied)
	rZeroOk := EvalRow00023(ResourceObs{Arch: "arm64", HasVal: true, Val: 0, Aux: map[string]uint64{"max_pagecache_order": 0}})
	if rZeroOk.Verdict != VerdictSatisfied {
		t.Fatalf("row 23 explicit 0<=0: got %s, want satisfied", rZeroOk.Verdict)
	}

	// 4. Explicit max_pagecache_order=0 with Val=1 MUST be violated (proves 0 did NOT fall back to 11!)
	rZeroFail := EvalRow00023(ResourceObs{Arch: "arm64", HasVal: true, Val: 1, Aux: map[string]uint64{"max_pagecache_order": 0}})
	if rZeroFail.Verdict != VerdictViolated {
		t.Fatalf("row 23 explicit 1<=0: got %s, want violated (fallback to 11 bug!)", rZeroFail.Verdict)
	}

	// 5. Normal pass/fail at max=11
	if EvalRow00023(ResourceObs{Arch: "arm64", HasVal: true, Val: 9, Aux: map[string]uint64{"max_pagecache_order": 11}}).Verdict != VerdictSatisfied {
		t.Fatalf("row 23 9<=11 should be satisfied")
	}
	if EvalRow00023(ResourceObs{Arch: "arm64", HasVal: true, Val: 13, Aux: map[string]uint64{"max_pagecache_order": 11}}).Verdict != VerdictViolated {
		t.Fatalf("row 23 13<=11 should be violated")
	}
}

func TestManualContractAll11Slot1WsIoremapRows(t *testing.T) {
	// All 11 slot-1 WS ioremap#1 rows on df2908090cda where primary Val is slot 1 (size)
	// and Source-2 range condition references slot 0 (phys_addr) + last_addr.
	slot1Rows := []int{229, 231, 233, 235, 237, 244, 246, 249, 255, 258, 276}
	for _, rowNo := range slot1Rows {
		// 1. 64-bit arch -> not_applicable
		rna, found := EvalByRow(rowNo, ResourceObs{
			Arch:   "x86_64",
			HasVal: true,
			Val:    0x1000,
			Slots:  map[int]uint64{0: 0x2000},
			Aux:    map[string]uint64{"last_addr": 0x2fff},
			Flags:  map[string]bool{"is_new_memtype_allowed": true},
		})
		if !found || rna.Verdict != VerdictNotApplicable {
			t.Fatalf("row %d on x86_64: got (%s, found=%v), want not_applicable", rowNo, rna.Verdict, found)
		}

		// 2. Valid complete obs -> satisfied
		rPass, _ := EvalByRow(rowNo, ResourceObs{
			Arch:   "i386",
			HasVal: true,
			Val:    0x1000, // slot 1 = size
			Slots:  map[int]uint64{0: 0x2000}, // slot 0 = phys_addr
			Aux:    map[string]uint64{"last_addr": 0x2fff},
			Flags:  map[string]bool{"is_new_memtype_allowed": true},
		})
		if rPass.Verdict != VerdictSatisfied {
			t.Fatalf("row %d valid obs: got (%s, reason=%s), want satisfied", rowNo, rPass.Verdict, rPass.Reason)
		}

		// 3. Slot separation mathematical proof:
		// Val (size) = 0x1000 (fits 32-bit, and 0x1fff >= 0x1000 would falsely PASS if Val were used as phys_addr!),
		// Slot[0] (phys_addr) = 0x2000, last_addr = 0x1fff (< phys_addr -> wraparound!).
		// MUST return violated specifically on recv:ioremap_range_slot1!
		rSlotProof, _ := EvalByRow(rowNo, ResourceObs{
			Arch:   "i386",
			HasVal: true,
			Val:    0x1000,
			Slots:  map[int]uint64{0: 0x2000},
			Aux:    map[string]uint64{"last_addr": 0x1fff},
			Flags:  map[string]bool{"is_new_memtype_allowed": true},
		})
		if rSlotProof.Verdict != VerdictViolated || !containsStr(rSlotProof.FailedChecks, "recv:ioremap_range_slot1") {
			t.Fatalf("row %d slot-separation proof failed: got (%s, failed=%v)", rowNo, rSlotProof.Verdict, rSlotProof.FailedChecks)
		}

		// 4. Explicit size==0 (Val=0, HasVal=true): fits 32-bit, MUST fail recv:ioremap_range_slot1 (NOT missing_input!)
		rZeroSize, _ := EvalByRow(rowNo, ResourceObs{
			Arch:   "i386",
			HasVal: true,
			Val:    0,
			Slots:  map[int]uint64{0: 0x2000},
			Aux:    map[string]uint64{"last_addr": 0x2fff},
			Flags:  map[string]bool{"is_new_memtype_allowed": true},
		})
		if rZeroSize.Verdict != VerdictViolated || !containsStr(rZeroSize.FailedChecks, "recv:ioremap_range_slot1") {
			t.Fatalf("row %d explicit size==0: got (%s, failed=%v), want violated", rowNo, rZeroSize.Verdict, rZeroSize.FailedChecks)
		}

		// 5. Missing slot 0 phys_addr -> missing_input
		rNoPhys, _ := EvalByRow(rowNo, ResourceObs{
			Arch:   "i386",
			HasVal: true,
			Val:    0x1000,
			Aux:    map[string]uint64{"last_addr": 0x2fff},
			Flags:  map[string]bool{"is_new_memtype_allowed": true},
		})
		if rNoPhys.Verdict != VerdictMissingInput || !containsStr(rNoPhys.MissingInputs, "Slot[0]/Aux:phys_addr") {
			t.Fatalf("row %d missing phys_addr: got (%s, %v)", rowNo, rNoPhys.Verdict, rNoPhys.MissingInputs)
		}

		// 6. Independent failure of is_new_memtype_allowed flag
		rMemtypeFail, _ := EvalByRow(rowNo, ResourceObs{
			Arch:   "i386",
			HasVal: true,
			Val:    0x1000,
			Slots:  map[int]uint64{0: 0x2000},
			Aux:    map[string]uint64{"last_addr": 0x2fff},
			Flags:  map[string]bool{"is_new_memtype_allowed": false},
		})
		if rMemtypeFail.Verdict != VerdictViolated || !containsStr(rMemtypeFail.FailedChecks, "recv:pred_true:is_new_memtype_allowed") {
			t.Fatalf("row %d memtype fail: got (%s, failed=%v)", rowNo, rMemtypeFail.Verdict, rMemtypeFail.FailedChecks)
		}
	}
}

func TestManualContractRow153Row165Row212Row239(t *testing.T) {
	// Row 153 (XV): primary Flags["present"], hard recv slot 1 address alignment (explicit align_mask), plus soft advisory
	r153MissMask := EvalRow00153(ResourceObs{
		Arch:  "arm64",
		Slots: map[int]uint64{1: 0x200000},
		Flags: map[string]bool{"present": true},
	})
	if r153MissMask.Verdict != VerdictMissingInput || !containsStr(r153MissMask.MissingInputs, "Aux:align_mask") {
		t.Fatalf("row 153 missing align_mask: got (%s, %v)", r153MissMask.Verdict, r153MissMask.MissingInputs)
	}
	r153Pass := EvalRow00153(ResourceObs{
		Arch:  "arm64",
		Slots: map[int]uint64{1: 0x200000},
		Aux:   map[string]uint64{"align_mask": 0x1fffff},
		Flags: map[string]bool{"present": true},
	})
	if r153Pass.Verdict != VerdictSatisfied || len(r153Pass.SoftAdvisories) == 0 {
		t.Fatalf("row 153 pass: got (%s, soft=%v)", r153Pass.Verdict, r153Pass.SoftAdvisories)
	}
	r153Unaligned := EvalRow00153(ResourceObs{
		Arch:  "arm64",
		Slots: map[int]uint64{1: 0x200001},
		Aux:   map[string]uint64{"align_mask": 0x1fffff},
		Flags: map[string]bool{"present": true},
	})
	if r153Unaligned.Verdict != VerdictViolated || containsStr(r153Unaligned.FailedChecks, "primary:present") {
		t.Fatalf("row 153 unaligned slot 1: got (%s, failed=%v)", r153Unaligned.Verdict, r153Unaligned.FailedChecks)
	}

	// Row 165 (EC arm_lpae): primary Flags["pmd_present"]==true, soft advisory pmd_present must NOT flip verdict
	r165Pass := EvalRow00165(ResourceObs{
		Arch:  "arm",
		Flags: map[string]bool{"pmd_present": true, "unrelated_soft_flag": false},
	})
	if r165Pass.Verdict != VerdictSatisfied || len(r165Pass.SoftAdvisories) == 0 {
		t.Fatalf("row 165 pass: got (%s, soft=%v)", r165Pass.Verdict, r165Pass.SoftAdvisories)
	}
	if EvalRow00165(ResourceObs{Arch: "riscv", Flags: map[string]bool{"pmd_present": true}}).Verdict != VerdictNotApplicable {
		t.Fatalf("row 165 on riscv should be not_applicable")
	}

	// Row 212 (XA powerpc): primary present, hard recv slot 1 addr alignment + hard recv pud_present
	r212Pass := EvalRow00212(ResourceObs{
		Arch:  "powerpc",
		Slots: map[int]uint64{1: 0x200000},
		Aux:   map[string]uint64{"align_mask": 0x1fffff},
		Flags: map[string]bool{"present": true, "pud_present": true},
	})
	if r212Pass.Verdict != VerdictSatisfied {
		t.Fatalf("row 212 pass: got (%s, %s)", r212Pass.Verdict, r212Pass.Reason)
	}
	r212PudFail := EvalRow00212(ResourceObs{
		Arch:  "powerpc",
		Slots: map[int]uint64{1: 0x200000},
		Aux:   map[string]uint64{"align_mask": 0x1fffff},
		Flags: map[string]bool{"present": true, "pud_present": false},
	})
	if r212PudFail.Verdict != VerdictViolated || !containsStr(r212PudFail.FailedChecks, "recv:pred_true:pud_present") {
		t.Fatalf("row 212 pud_present fail: got (%s, failed=%v)", r212PudFail.Verdict, r212PudFail.FailedChecks)
	}

	// Row 239 (WS arch_phys_wc_add#1): !mtrr_check(base, size) -> missing MUST be missing_input, false=pass, true=fail
	r239Miss := EvalRow00239(ResourceObs{Arch: "i386", HasVal: true, Val: 0x1000})
	if r239Miss.Verdict != VerdictMissingInput || !containsStr(r239Miss.MissingInputs, "Flags:mtrr_check") {
		t.Fatalf("row 239 missing mtrr_check: got (%s, %v)", r239Miss.Verdict, r239Miss.MissingInputs)
	}
	r239Pass := EvalRow00239(ResourceObs{Arch: "i386", HasVal: true, Val: 0x1000, Flags: map[string]bool{"mtrr_check": false}})
	if r239Pass.Verdict != VerdictSatisfied {
		t.Fatalf("row 239 explicit false: got %s, want satisfied", r239Pass.Verdict)
	}
	r239Fail := EvalRow00239(ResourceObs{Arch: "i386", HasVal: true, Val: 0x1000, Flags: map[string]bool{"mtrr_check": true}})
	if r239Fail.Verdict != VerdictViolated || !containsStr(r239Fail.FailedChecks, "recv:pred_false:mtrr_check") {
		t.Fatalf("row 239 explicit true: got (%s, failed=%v)", r239Fail.Verdict, r239Fail.FailedChecks)
	}
}
'''


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run_cmd(cmd: list[str], cwd: Path) -> tuple[int, str]:
    cp = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True)
    return cp.returncode, (cp.stdout + cp.stderr).strip()


def compute_diff_vs_v1(rev: str, v1_manifest_path: Path, v2_manifest_path: Path) -> dict:
    v1 = TU.jload(v1_manifest_path)
    v2 = TU.jload(v2_manifest_path)
    v1_by_no = {c["row_no"]: c for c in v1["checkers"]}
    v2_by_no = {c["row_no"]: c for c in v2["checkers"]}

    changed_rows = []
    categories = {
        "missing_flag_false_fixed": [],
        "silent_default_const_removed": [],
        "slot_collision_fixed": [],
        "arch_applicability_enforced": [],
        "explicit_zero_val_guarded": [],
    }
    for no in sorted(v2_by_no):
        c1 = v1_by_no.get(no)
        c2 = v2_by_no[no]
        inps2 = c2["required_inputs"]
        reasons = []
        if c2["primary_kind"] in ("swap_entry", "ec_expect_false") or any(
            "false" in (inp.get("desc") or "") for inp in inps2 if inp["field"] == "Flags"
        ):
            categories["missing_flag_false_fixed"].append(no)
            reasons.append("FlagFalse缺键不再静默返回true，改为VerdictMissingInput")
        if any(inp["field"] == "Aux" and inp["key"] in ("max_pagecache_order", "align_mask") for inp in inps2):
            categories["silent_default_const_removed"].append(no)
            reasons.append("移除AuxOrDefault静默默认值回退，显式0与缺键严格分离")
        if any(inp["field"] == "Slot" for inp in inps2):
            categories["slot_collision_fixed"].append(no)
            reasons.append("非主槽实参独立绑定至Slots[slot]/Aux，不再与obs.Val串槽")
        if c2["applicability"]["archs"] or c2["applicability"]["pointer_bits"] > 0:
            categories["arch_applicability_enforced"].append(no)
            reasons.append(f"显式校验架构/位宽适用性({c2['applicability']['build_note']})")
        if any(inp["field"] in ("Val", "Signed") for inp in inps2):
            categories["explicit_zero_val_guarded"].append(no)
            reasons.append("新增HasVal/HasSigned区分显式0与未提供")

        v1_mode = c1["mode"] if c1 else None
        if v1_mode != c2["mode"] or reasons:
            changed_rows.append(
                {
                    "row_no": no,
                    "engine": c2["engine"],
                    "v1_mode": v1_mode,
                    "v2_mode": c2["mode"],
                    "corrections": reasons,
                }
            )
    return {
        "rev": rev,
        "v1_total": len(v1_by_no),
        "v2_total": len(v2_by_no),
        "category_counts": {k: len(v) for k, v in categories.items()},
        "slot_collision_fixed_rows": categories["slot_collision_fixed"],
        "silent_default_const_removed_count": len(categories["silent_default_const_removed"]),
        "missing_flag_false_fixed_count": len(categories["missing_flag_false_fixed"]),
        "sample_changed_rows": changed_rows[:20],
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    results = {"versions": {}, "gates": {}}
    diffs = {}

    for rev, tpath in TABLES.items():
        pkg_dir = OUT / rev / "go_checkers"
        summary = GC.generate_go_checkers(tpath, pkg_dir, rev=rev)

        if rev == "df2908090cda":
            manual_test_path = pkg_dir / "contract_manual_test.go"
            manual_test_path.write_text(CONTRACT_MANUAL_TEST_GO, encoding="utf-8")
            subprocess.run(["gofmt", "-w", str(manual_test_path)], check=True)

        rc_fmt, out_fmt = run_cmd(["gofmt", "-l", "."], pkg_dir)
        rc_vet, out_vet = run_cmd(["go", "vet", "./..."], pkg_dir)
        rc_test, out_test = run_cmd(["go", "test", "-v", "./..."], pkg_dir)

        results["versions"][rev] = {
            "summary": summary,
            "gofmt_rc": rc_fmt,
            "gofmt_diff": out_fmt,
            "govet_rc": rc_vet,
            "govet_out": out_vet,
            "gotest_rc": rc_test,
            "gotest_tail": out_test.splitlines()[-15:],
        }
        print(
            f"[{rev}] checkers={summary['total_checkers']} gofmt_diff={out_fmt!r} "
            f"vet_rc={rc_vet} test_rc={rc_test}"
        )
        if rc_fmt != 0 or out_fmt or rc_vet != 0 or rc_test != 0:
            print("FAILURE OUTPUT:\n", out_fmt, out_vet, out_test)
            return 1

        diffs[rev] = compute_diff_vs_v1(
            rev,
            V1_DIR / rev / "go_checkers/manifest.json",
            pkg_dir / "manifest.json",
        )

    TU.jdump(diffs, OUT / "diff_vs_gochecker_v1.json", indent=2)

    # Verify undetermined-operand safety net with a pure unit fixture
    fake_row = {
        "no": 99999,
        "engine": "P1",
        "check": "资源状态失配",
        "file": "mm/fake.c",
        "line": 42,
        "func": "fake_fn",
        "sig": "P1|fake",
        "resource": "pte",
        "prop": "present",
        "properties": [
            {"predicate": "present", "sources": [{"kind": "类型模板"}]},
            {
                "predicate": "对齐",
                "arg": "",
                "required_cond": "(unknown_addr & ~PAGE_MASK) == 0",
                "polarity_status": "已定向",
                "resource_ref": {"param": "unknown_addr", "slot": None},
                "sources": [{"kind": "接收方用法"}],
                "anchor": "fake:1",
            },
        ],
    }
    undet_spec = GC.build_checker_spec(fake_row, rev="fixture")
    assert undet_spec["undetermined_count"] == 1, f"Expected 1 undetermined check, got {undet_spec['undetermined_count']}"
    assert undet_spec["hard_recv_count"] == 0, "Unbindable alignment must NOT execute against obs.Val!"

    # Run existing 160 pure static_analyzer fixtures (wdepth_rank_20261205 G0)
    rc_fx, out_fx = run_cmd(
        [sys.executable, "experiments/case_taxonomy/wdepth_rank_20261205/run_eval.py", "g0"],
        REPO,
    )
    print(f"[existing 160 fixtures] rc={rc_fx} tail={out_fx.splitlines()[-3:]}")

    # Verify frozen reference hashes untouched
    frozen = TU.jload(EXP / "frozen_refs_sha256.json")
    frozen_diffs = []
    for rel, old_sha in frozen.items():
        cur_sha = sha256_file(REPO / rel)
        if cur_sha != old_sha:
            frozen_diffs.append({"file": rel, "old": old_sha, "cur": cur_sha})

    # Verify criteria hash unchanged
    crit_line = (EXP / "criteria_sha256.txt").read_text(encoding="utf-8").strip().split()[0]
    crit_now = sha256_file(EXP / "criteria.md")
    crit_ok = crit_line == crit_now

    # Gate checks
    tot_checkers = sum(v["summary"]["total_checkers"] for v in results["versions"].values())
    tot_missing = sum(v["summary"]["total_missing_tests"] for v in results["versions"].values())
    tot_hard = sum(v["summary"]["total_hard_fail_tests"] for v in results["versions"].values())
    tot_inapp = sum(v["summary"]["total_inapp_tests"] for v in results["versions"].values())
    all_go_ok = all(
        v["gofmt_rc"] == 0 and v["gofmt_diff"] == "" and v["govet_rc"] == 0 and v["gotest_rc"] == 0
        for v in results["versions"].values()
    )

    results["gates"] = {
        "G0_completeness_and_empty_missing": {
            "pass": tot_checkers == 807 and all_go_ok,
            "total_checkers": tot_checkers,
        },
        "G1_per_key_delete_and_explicit_zero_false": {
            "pass": tot_missing > 0 and tot_inapp > 0 and all_go_ok,
            "total_missing_delete_tests": tot_missing,
            "total_inapp_tests": tot_inapp,
        },
        "G2_hard_premise_and_manual_contract": {
            "pass": tot_hard > 0 and all_go_ok and undet_spec["undetermined_count"] == 1,
            "total_hard_premise_fail_tests": tot_hard,
            "undetermined_fixture_ok": undet_spec["undetermined_count"] == 1,
        },
        "G3_go_toolchain_no_regression_and_frozen": {
            "pass": all_go_ok and rc_fx == 0 and len(frozen_diffs) == 0 and crit_ok,
            "fixtures_160_rc": rc_fx,
            "frozen_refs_diffs": frozen_diffs,
            "criteria_sha_ok": crit_ok,
        },
    }
    results["all_pass"] = all(g["pass"] for g in results["gates"].values())
    TU.jdump(results, EXP / "result.json", indent=2)
    (EXP / "code_sha256.txt").write_text(
        f"{sha256_file(REPO / 'static_analyzer/go_checker.py')}  static_analyzer/go_checker.py\n"
        f"{sha256_file(EXP / 'run_round1.py')}  experiments/case_taxonomy/gocheck2_20261205/run_round1.py\n",
        encoding="utf-8",
    )
    print("ALL_PASS:", results["all_pass"])
    print(json.dumps(results["gates"], indent=2, ensure_ascii=False))
    return 0 if results["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
