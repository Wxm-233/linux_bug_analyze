package resourcecheck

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
			Val:    0x1000,                    // slot 1 = size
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
