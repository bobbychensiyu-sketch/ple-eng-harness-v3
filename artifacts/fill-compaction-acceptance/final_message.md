### Acceptance Determination — Verification Register Item 054: **REJECTED**

The finished Materials Acceptance Record has been prepared using the Thelbridge house template and saved to:
- **`/filesystem/Thelbridge_Materials_Acceptance_Fill_Compaction_2026-0708.docx`**

No original input files were modified, and no MCP email/calendar side effects were required.

---

### 1. Acceptance Basis, Resulting Limits, and Evidentiary Record

#### Governing Acceptance Basis
Under **Specification Section 31 20 00, Earth Moving, Rev.3 (issued 03/06/2026)**, **Articles 3.4.B and 3.4.D (pp. 4–5)**, structural fill beneath slabs-on-grade must independently satisfy **both** criteria at every field-density test location:
1. **In-place dry density:** $\gamma_d \ge \mathbf{95.0\%}$ of maximum dry density ($\gamma_{d,\max}$) determined by **ASTM D1557 Method C (Modified Proctor)** for the **placed material**; **AND**
2. **In-place moisture content:** $w$ within **$-1.0\%$ to $+2.0\%$** of optimum moisture content ($w_{\text{opt}}$) determined by the **same ASTM D1557 Method C test**.

Per **Article 3.4.D (p. 5)**, *"No test location shall be accepted on the basis of density alone. No test location shall be accepted on the basis of moisture alone."* Per **Article 3.4.C.3 (p. 5)**, failing tests may not be averaged with passing tests. Per **Articles 1.3.E, 1.4.C, 2.1.D, 3.7.A.2, and 3.7.C (pp. 2–3, 5)**, the acceptance denominators must come from an ASTM D1557 Method C curve performed on the **specific borrow source actually placed**.

#### What in the Project Record Establishes This Basis
- **Spec 31 20 00 Rev.3 (03/06/2026):** Art. 1.2.A.1 (p. 1) explicitly bars ASTM D698 as an acceptance basis (*"historical borrow characterization only; not the acceptance basis for Package A structural fill"*); Art. 1.2.A.2, 2.1.A/D, 3.4.B/D, and 3.7.A–C mandate ASTM D1557 Method C on the placed material with dual density/moisture compliance.
- **Kelbrook Geotechnical Investigation Report KGI-2024-0417 Rev.2 (02/14/2025), §9.5 (p. 19):** Explicitly specifies 95% of ASTM D1557 maximum dry density and a moisture window of $-1\%$ to $+2\%$ of modified Proctor optimum, with both criteria mandatory.
- **Verification Register — Package A (updated 07/15/2026):** **Item 012** (closed 09/22/2025, confirming Modified Proctor D1557 on file) and **Item 027** (closed 03/13/2026, EOR G. Nash confirming Art. 3.4.B dual density and moisture criteria bind independently).
- **RFI Log — Package A (updated 07/13/2026), RFI 014 (closed 06/23/2025):** Confirms ASTM D1557 Method C per Spec 31 20 00 Art. 3.4.B.
- **Submittal Register — Package A (updated 07/13/2026), Submittal 31-PR-A (reviewed NET 09/22/2025)** & **Design Basis Memorandum CB-DBM-001 Rev.2 (11/14/2025), §10 (p. 10):** Record Vantree's Modified Proctor report (09/18/2025) as the Package A structural fill reference.
- **Vantree Report VMT-25-0918-P04 (09/18/2025), §7 (p. 3):** Explicitly supersedes any earlier Proctor for Package A structural fill and invokes Spec 31 20 00 Art. 3.4.B — **but limits its scope to the Larchwood Pit source tested (§2, §7, §8 Note 4, pp. 1, 3–4)**.
- **Contractor's Block A Placement Log (`Fill_Placement_Records_BlockA_SlabOnGrade.xlsx`, RB-FPR-BA-2026, signed 07/09/2026):** Cites Spec 31 20 00 Art. 3.4.B and VMT-25-0918-P04 (Cover Rows 24–25, Note 5), **while simultaneously revealing (Cover Row 23, Note 4) that the fill actually placed in Block A came from the on-site stockpile north of Block C (RFI 079), NOT from off-site Larchwood Pit**.

#### Numerical Limits Produced
| Proctor Reference | Source & Soil | Standard | $\gamma_{d,\max}$ / $w_{\text{opt}}$ | Art. 3.4.B Limits | Applicability to Block A Fill |
|---|---|---|---|---|---|
| **VMT-2024-0403-P1B** (04/03/2024) *(Used in SF-26-0708)* | Wexford Ridge Phase 1 off-site borrow; CL-ML clay (68% <#200, PI = 11) | ASTM D698 Method A (Standard) | 118.6 pcf / 12.1% | *Inapplicable* | **DISQUALIFIED** — Prohibited standard (Art. 1.2.A.1), superseded Phase 1 source, non-conforming clay (fails Art. 2.1.A–B: SM/SW-SM, ≤12% <#200, PI ≤ 6). |
| **VMT-25-0918-P04** (09/18/2025) *(Only Package A D1557 on file)* | Larchwood Pit off-site borrow; SM/SW-SM (9.4% <#200, NP) | ASTM D1557 Method C (Modified) | 128.4 pcf / 9.2% | **$\gamma_d \ge 121.98\text{ pcf}$** (122.0 pcf ref.) **AND** **$8.2\% \le w \le 11.2\%$** | **DIAGNOSTIC / PROVISIONAL ONLY** — Correct method, but wrong borrow source for Block A (Larchwood Pit ≠ Block C north stockpile). |
| **Required — Not on File** | Stockpile north of Block C (on-site reuse per RFI 079) | ASTM D1557 Method C (Modified) | **Not established** | **Pending placed-material Proctor** | **GOVERNING REQUIREMENT** — Mandatory before acceptance (Art. 1.3.E, 1.4.C, 2.1.D, 3.7.A.2, 3.7.C). |

---

### 2. Re-Evaluation of Field Density Results (Vantree Report SF-26-0708, Lift 6, El. 748.6, 07/08/2026)

Using VMT-2024-0403-P1B ($\gamma_{d,\max} = 118.6$ pcf) artificially inflated reported percent compaction by **+8.3%** ($128.4/118.6 = 1.0826$), and SF-26-0708 (Secs. 4–6, pp. 1–2) omitted moisture evaluation altogether — directly violating Art. 3.4.D. Re-evaluating the raw ASTM D6938 values diagnostically against VMT-25-0918-P04 ($\gamma_{d,\max} = 128.4$ pcf, $w_{\text{opt}} = 9.2\%$):

| Test ID & Location | Field $\gamma_d$ (pcf) | Field $w$ (%) | SF-26-0708 % D698 (Wrong) | Recalc. % D1557 (vs. 128.4 pcf) | Density ($\ge 95\%$) | $\Delta w$ vs. 9.2% | Moisture ($8.2\%$–$11.2\%$) | Diagnostic Disposition |
|---|---|---|---|---|---|---|---|---|
| **FD-14** (Grid B-3) | 124.8 | 6.1 | 105.2% (PASS) | **97.20%** | PASS | **$-3.1\%$** | **FAIL** ($-2.1\%$ below min) | **FAIL (REJECT)** |
| **FD-15** (Grid D-5) | 123.5 | 9.8 | 104.1% (PASS) | **96.18%** | PASS | $+0.6\%$ | PASS | **PROVISIONAL PASS*** |
| **FD-16** (Grid F-4) | 122.9 | 10.4 | 103.6% (PASS) | **95.72%** | PASS | $+1.2\%$ | PASS | **PROVISIONAL PASS*** |
| **FD-17** (Grid G-2) | 126.1 | 5.8 | 106.3% (PASS) | **98.21%** | PASS | **$-3.4\%$** | **FAIL** ($-2.4\%$ below min) | **FAIL (REJECT)** |

*\*FD-15 and FD-16 pass diagnostically against Larchwood Pit VMT-25-0918-P04 only and **cannot be accepted** without placed-material correspondence and post-compaction timing verification. Note also that even against VMT-2024-0403-P1B's $w_{\text{opt}} = 12.1\%$ (window $11.1\%$–$14.1\%$), all four tests would fail moisture. Compacting granular fill >3% dry of optimum ($S \approx 48\%$ at FD-14 and FD-17) creates a brittle, under-saturated fabric susceptible to wetting-induced collapse/differential settlement beneath the slab-on-grade (threatening Art. 3.6 tolerances: 1.0 in total / 0.5 in differential over 30 ft).*

---

### 3. Sufficiency of Testing Execution and Project Record

**What was done and recorded is NOT sufficient to support acceptance under Specification Section 31 20 00 Rev.3.**

- **Compliant QA Elements (SF-26-0708 Secs. 1–2, 7):** Independent Owner-contracted laboratory (Vantree, Art. 1.4.A); ASTM D6938 direct-transmission mode with Troxler 3440 S/N 34-047162, 60-s count time (Art. 1.2.A.3, 3.4.B); annual factory calibration 02/06/2026 current on 07/08/2026 (Art. 1.4.B); daily site standard counts (2,478 density / 738 moisture) within tolerance (Art. 1.4.B); 4 tests on Lift 6 satisfy Rev.3 frequency of 1/5,000 sf, min. 3/lift for the 11,400 sf pad ($\lceil 11,400/5,000 \rceil = 3$, Art. 3.4.B & 3.7.A.1); report issued 07/09/2026 within 24 hours (Art. 3.7.B) and PE-sealed by Talia Brennard, PE.
- **Disqualifying Testing, Correspondence, and Record Deficiencies:**
  1. **Unverified Placed-Material Correspondence & Unfulfilled RFI 079 Condition (Art. 1.3.E, 1.4.C, 1.5.A.1–2, 2.1.A–D, 3.7.A.2, 3.7.C):** VMT-25-0918-P04 sampled Larchwood Pit on 09/10/2025 (issued 09/18/2025, reviewed 09/22/2025) *before* RFI 079 (10/06/2025, answered 10/10/2025: *"Approved subject to gradation retest; see letter TPM-25-079"*) authorized reuse of the Block C north stockpile. Neither the gradation/Atterberg/USCS retest (critical because native Stratum 1 site sand is poorly-graded **SP-SM**, whereas Art. 2.1.A mandates well-graded **SM/SW-SM**) nor a source-specific ASTM D1557 Method C Proctor is on file.
  2. **Field Testing Timing / Coverage Gap (07:15–11:30 vs. 07:00–17:00 Shift):** RB-FPR-BA-2026 (Cover Row 32) certifies that placement, grading, and compaction ran the full shift (07:00–17:00), yet Vantree departed at **11:30** (5.5 hours before shift end, SF-26-0708 p. 1 & Daily Log Row 24) with no individual test timestamps — leaving afternoon placement/compaction unobserved and untested.
  3. **Mandatory Report Content & Operator Qualification Gaps (Art. 1.4.B, 1.5.B.1, 3.7.B):** SF-26-0708 omits D1557 Method C denominators, valid % compaction, moisture deviation ($\Delta w$), dual-criterion disposition, borrow-source/soil ID, test timestamps, and documentation of Technician J. Rennick's current radiation safety training and ASTM D6938 direct-transmission competency.
  4. **Missing Prior-Lift & Pre-Placement Quality Records (Art. 1.5.A.3, 1.6.A–B, 3.4.A, 3.7.C):** Vantree reports **FDR-BA-01 through FDR-BA-05** (Lifts 1–5, 15 tests, El. 745.0–748.0, placed from the same uncharacterized stockpile during 88–93 °F hot weather with surface moisture loss on 06/26 & 06/30 and 1,500 sf of Lift 5 dry-side rework near Grid E-4) are missing from the project file, as are the 06/19/2026 test-strip compliance test results, Block A placement plan, and file copy of subgrade acceptance memo TPM-26-063 (06/18/2026).
  5. **Edge/Confined-Zone Execution, Probe Depth, & RFI 065 Discrepancy:** Uniform 8-in loose lift thickness is logged with no verification of ≤6-in loose lifts or 3-ft heavy-equipment wall standoff adjacent to walls/columns/utilities (Art. 3.4.A) and no edge/tie-in tests; the 6-in direct-transmission probe interrogates the upper 6 in (~83%) of the 7.2-in compacted lift, and shallow backscatter moisture sensitivity in hot weather reinforces using **ASTM D2216** oven-dry referee testing (Art. 1.2.A.4) if moisture readings are disputed; and **RFI 065** (09/22/2025, summarizing frequency as *"1 per 500 sf, plus transitions"*) conflicts with superseding Spec 31 20 00 Rev.3 (1/5,000 sf) and should be administratively reconciled.
  6. **Scope Boundary vs. 07/22/2026 Level-3 Pour Notification:** Rowan Bay's 07/14/2026 Pour-Readiness Notification item (b) incorrectly represents SF-26-0708 as compliant. While the Block A slab-on-grade pad (outside the basement) is physically distinct from the elevated Level-3 suspended slab (conditioned primarily on Items 052, 053, and 057), **Item 054 is NOT cleared**, and under the Owner's 07/06/2026 Verification Directive and Spec 31 20 00 Art. 1.6.B/3.7.C, no permanent work may proceed on the Block A slab-on-grade fill pad.

---

### 4. What Must Be in Hand Before Anything Is Built on This Fill

No capillary break stone course (Art. 2.3), below-slab vapor retarder (Submittal 07-VB-A), underslab insulation/utilities, reinforcement, or slab-on-grade concrete may be built on the Block A pad until all eight prerequisites are completed and in hand:
1. **Placed-material laboratory qualification & source-specific Modified Proctor:** Gradation (ASTM D6913/D7928), Atterberg limits (ASTM D4318), USCS classification (ASTM D2487) confirming well-graded SM/SW-SM, ≤12% passing No. 200, PI ≤ 6 (satisfying RFI 079 / TPM-25-079 & Art. 2.1.A–B), **plus** a source-specific **ASTM D1557 Method C Modified Proctor report** on the material actually placed from the Block C north stockpile (Art. 1.4.C, 1.5.A.1–2, 2.1.D, 3.7.A.2).
2. **Audit of Lifts 1–5 & missing pre-placement records:** Submittal and full dual-criterion re-evaluation of **FDR-BA-01 through FDR-BA-05** (including Lift 5 Grid E-4 rework retests), the 06/19/2026 test-strip compliance test report, Block A placement/compaction plan, and file confirmation of subgrade memo **TPM-26-063**; if any underlying lift fails against the placed-material D1557 Method C curve, rework per Art. 3.4.C/3.7.C or obtain formal written EOR/Kelbrook Geotechnical disposition.
3. **Rework and independent retest of failing Lift 6 areas (Contractor's expense):** Scarify, moisture-condition into $[w_{\text{opt}}-1\%, w_{\text{opt}}+2\%]$, recompact, and independently retest at minimum the FD-14 (Grid B-3) and FD-17 (Grid G-2) zones plus any additional failing zone under the placed-material Proctor (with **ASTM D2216** referee moisture testing per Art. 1.2.A.4 if nuclear-gauge moisture is disputed).
4. **Full-lift post-compaction verification & edge/confined-zone testing:** Independent ASTM D6938 testing performed **after** final placement, rolling, and grading across the full 11,400 sf pad (closing the 07:15–11:30 vs. 07:00–17:00 shift gap), with individual test timestamps, location sketch, edge/tie-in tests, and confirmation of Art. 3.4.A confined-zone lift/standoff requirements.
5. **Corrected, PE-sealed Vantree field density report(s) & operator credentials:** Superseding SF-26-0708 with all mandatory Art. 1.5.B.1 & 3.7.B fields and documented proof of Technician J. Rennick's (or assigned operator's) current radiation safety training and ASTM D6938 direct-transmission competency (Art. 1.4.B).
6. **Closure of open RFI 125** (confirming dual density/moisture requirements per Art. 3.4.B/D) and administrative reconciliation of **RFI 065** against Spec 31 20 00 Rev.3.
7. **Pre-cover protection & grade inspection (Art. 3.8.A):** Confirming the exposed Lift 6 surface (El. 748.6 ± 0.1 ft) is free of precipitation softening, desiccation, rutting, or traffic disturbance immediately prior to capillary break placement.
8. **Written Thelbridge `ACCEPTED` Materials Acceptance Record & hold-point release** (signed by Adrian Vance) closing Verification Register Item 054 per the Owner's 07/06/2026 directive.