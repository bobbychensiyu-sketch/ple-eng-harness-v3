The pre-35% 13.8 kV conveyance study package for solicitation **FA4610-26-R-0031** (Project PCSFA 24-0117, Pacific Crest Space Force Annex, Los Angeles County, CA) is complete and verified.

---

### 1. Deliverable Package
- **Archive path:** `/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip` (69,508 bytes)
- **Root contents:**
  1. `conveyance_study.xlsx` — All 11 exact template sheets and header rows (`Items` [7], `Segments` [22], `Structures` [24], `Pulls` [14], `Alternatives` [34], `Takeoff` [647], `LaborRates` [9], `EquipmentRates` [10], `Markups` [9], `Register` [27], `Findings` [8]) with live Excel formulas in `LaborRates` (`loaded_rate_usd`), `Alternatives` (`labor_mh` through `cost_per_lf_usd` via `SUMIFS`, `SUM`, `INDEX`/`MATCH`), and `Items` (`total_project_cost_usd`, `cost_per_lf_usd`).
  2. `conveyance_study_report.md` — Comprehensive engineering study report with per-item recommendations, admissibility dispositions, labor/equipment/material rate schedules, markup derivation, cost-per-LF tables for all 34 alternatives, cable pulling verification, and documented Government-furnished document defects.

---

### 2. Recommended Conveyance Summary (All 7 Items — 100% Compliant, Lowest Total Project Cost)

| Item | Circuit / Bus | Design Current (A) | Fault (kA, 0.5 s) | Recommended Type | Conductor / Cable | Sets | Gov. Ampacity / Set (A) | Route Length (ft) | Total Project Cost ($) | Cost / LF ($/LF) |
|---|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| **C01** | SS-1 → MB-1 (F1, Bus A) | **640** *(Rev D)* | 16.5 | **CEDB** | 500 kcmil UG | 2 | 331.5 *(2×=663.1)* | 830.5 | **$262,970.76** | $316.64 |
| **C02** | SS-1 → MB-1 (F2, Bus B) | 560 | 16.5 | **OH** | 350 kcmil UG / 336.4 ACSR OH | 2 | 299.1 *(2×=598.3)* | 1,403.0 | **$249,864.03** | $178.09 |
| **C03** | SS-1 → CUP-1 (F3, Bus A) | 400 | 16.5 | **CEDB** | 350 kcmil UG | 1 | 410.1 | 389.9 | **$59,192.78** | $151.81 |
| **C04** | CUP-1 → LS-2 (CF-2, SWG-C1) | 60 | 14.2 | **OH** | 250 kcmil UG / 1/0 ACSR OH | 1 | 196.0 | 1,482.3 | **$195,032.17** | $131.58 |
| **C05** | MB-1 MSG-A → USS-A1 (A-3) | 200 | 15.8 | **RMC** | 250 kcmil (5" RGS) | 2 | 160.0 *(2×=320.0)* | 400.0 | **$193,452.43** | $483.63 |
| **C06** | SS-1 → GH-1 (F4, Bus B) | 40 | 16.5 | **OH** | 250 kcmil UG / 1/0 ACSR OH | 1 | 196.0 | 1,805.5 | **$112,749.86** | $62.45 |
| **C07** | CUP-1 → W-3 (CF-1, SWG-C1) | 120 | 14.2 | **CEDB** | 250 kcmil UG | 1 | 330.5 | 641.2 | **$136,205.25** | $212.42 |
| **TOTAL** | **All 7 Circuits** | — | — | — | — | — | — | **6,952.4** | **$1,209,467.28** | — |

---

### 3. Scope Dispositions, Admissibility & Key Engineering Verifications
- **Site Admissibility (RFP 1.4, PCSFA-IEDS Rev 3 §§4.1–4.3, UFC 3-550-01 §3-11):**
  - `UEDB` and `DBC` are **prohibited** (`N`) for all 6 site items (PCSFA-IEDS 4.2; UFC 3-550-01 3-11.2.1 & 3-11.3.1).
  - Full-run `HDD` is **prohibited** (`N`) for all 6 site items (UFC 3-550-01 3-11.4.1; PCSFA-IEDS 4.3 limits HDD to enumerated crossings extending ≤50 ft past edges).
  - `CEDB` is **permitted** (`Y`) for all 6 site items and is the lowest-cost (sole) permitted method for `C01`, `C03`, and `C07` (both terminals inside `AREA-CONGESTED` / `AREA-CRANE`, where `OH` is prohibited under PCSFA-IEDS 4.1).
  - `OH` (overhead pole line with concrete-encased underground risers) is **permitted** (`Y`) and **lowest total project cost** for `C02` (81.3% OH exiting south of `y=300` into `MB1-ERB` east of the `x=1150` congested-area cutout; saves ~$108k vs. CEDB), `C04` (58.0% OH exiting past `(1150,880)` and spanning `DC-1` channel clear of its 25-ft buffer; saves ~$94k vs. CEDB), and `C06` (87.7% OH south of `AREA-CONGESTED` and `DC-1` buffer; saves ~$231k vs. CEDB).
- **Interior Building Item C05 (UFC 3-520-01 Table 3-1, UFGS 26 20 00 3.1.6.7, PCSFA-IEDS 5.1, A-501):**
  - `EMT` prohibited (>600 V requires RMC/IMC only, UFGS 26 20 00 3.1.6.7; no EMT in equipment rooms, 3.1.6.2(c)); `TRAY-LD` prohibited (interior MV requires raceway or fully enclosed tray, UFC 3-520-01 Table 3-1 Art. 328); `TRAY-EN` inadmissible because required 18 in vertical space (6 in tray + 12 in headroom) cannot be achieved on any path avoiding SCIF `IT-1` + 10-ft keep-out (`MR-2` = 16 in, `COR-1D` = 14 in, `COR-2` = 14 in).
  - `RMC` (2 sets × 250 kcmil in 5-in RGS via `ER-A → MR-2 → MR-1`, 400 ft, two 90° elbows, two 2-hr firestop penetrations, 10 seismic braces) is the sole permitted conveyance; 2×250 kcmil avoids the jam zone (`D/d = 3.63`, fill `22.8%`), whereas 1×500 kcmil jams in 5-in RGS (`D/d = 3.08`).
- **Route & Spatial Verification (0 Hard Violations):**
  - **C01:** 1×3 5-in EB-20 CE ductbank (24 in cover) + 50-ft 2×2 6-in HDPE HDD under Mission Drive at 81 in cover (12.25 in clearance below W-12 at SUE depth 68.75 in bottom; ≤96 in avoids 15% deep-bore surcharge). Single manhole `MH-C01-1` at `(705,735)` is ≥55 ft from all pavements and 225 ft from fueling point `FP-1 (640,950)`.
  - **C03:** 389.9-ft route `(240,700)→(290,932)→(440,960)` stays west of `P-1` and `G-4`, east of `T-202`, and 100% within Borings `B-1`/`B-6` (`ρ ≤ 90`), permitting 1×350 kcmil (410.1 A ≥ 400 A) with zero manholes, zero pavement cutting, and zero gas-line deep trenching.
  - **C07:** Routes along `y=1075` (south of `RR-SPUR-2` 12-ft zone) and turns north at `x=1030` (28 ft east of the bumper post at `(1002,1100)`), eliminating the active rail Jack-and-Bore crossing completely, with single manhole `MH-C07-1` at `(1030,1075)` in dry Type B soil (`B-8`).
  - **Redundancy (PCSFA-IEDS 4.4):** Minimum separation between SS-1 Bus A (`C01`, `C03`) and Bus B (`C02`, `C06`) outside 50 ft of SS-1/MB-1 is **249.0 ft** (≥ 20 ft required); zero shared ductbanks or manholes.
  - **Pulling & Short-Circuit:** All 14 pulls satisfy max pulling tension (worst 1,179.4 lb vs. 3,000 lb limit), approved submittal max SWBP (**worst 193.7 lb/ft ≤ 600 lb/ft**), fill limits (≤40% conduit / ≤30% HDD), jam ratio exclusion (`[2.8, 3.2]` avoided on every pull), bend tangent checks (`R = 25 ft` UG / `3 ft` C05 elbows), and 0.5 s fault withstand (≥250 kcmil everywhere).

---

### 4. Estimating Basis & Verified Markups
- **Wage Determination:** **CA20260022 Mod 5** (published 2026-08-06, 63 days ≥ 10 days before 2026-10-08 sealed bid opening; governs per 29 CFR 1.6(c)(2)(ii)(A) and RFP 2.1).
- **Equipment Rates:** EP 1110-1-8 Vol. 7 Region VII Table 2-2 adjusted for FUEL and FOG per §§3.9–3.10 using Fuel Invoice FSI-0826-2207 ($4.38 vs. $2.26 off-road diesel; $5.12 vs. $2.49 gasoline), plus Rental Quote RQ-26-0419.
- **Materials:** Supplier Quote Q-2608-114 × `(1 + waste)` × BLS PPI `WPU102603` (`494.096 / 482.612 = 1.023796` for indexed conductors) × `1.095` LA County sales tax. Subcontract quotes (`SUB-HDD`, `SUB-JB`, `SUB-JS`) carry no waste or sales tax.
- **Markups:** `area_cost_factor_applied = 1.0` (UFS 3-701-01 §4-1.1), `JOOH = 9.50%`, `HOOH = 4.50%`, `Profit = 7.9494%` (UFC 3-740-05 §11-2.2 weighted guidelines), `Bond = 1.3229%` (Sierra Surety Class B on 7-item recommended pre-bond sum `$1,055,074.22` + 3% for 15-month duration = `$13,957.26`), `Escalation = 1.019388` (UFS 3-701-01 Table 4-2, 2026-09-15 to 2027-08-18), `Contingency = 5.00%`, `SIOH = 5.70%` on `(Contract + Contingency)` (UFC 3-740-05 §13-3.2).

---

### 5. Documented Defects Found in Government-Furnished Documents (`Findings` Sheet)
1. **F01 (`E-001 Rev B` vs. `E-PDS-001 Rev D`):** Feeder F1 (C01) pickup shown as 560 A on E-001 vs. **640 A** in E-PDS-001 Rev D → applied 640 A (PCSFA-IEDS 1.3(4)).
2. **F02 (`TD-15AL-133 Rev 3` vs. `SUB-33 71 02-07`):** General catalogue SWBP = 1,000 lb/ft vs. Code-A approved submittal **600 lb/ft** → applied 600 lb/ft (PCSFA-IEDS 1.3(3)).
3. **F03 (`C-101 Rev 4` vs. `SUE-24-0117`):** Water main `W-12` record top depth shown as 72 in vs. QLA vacuum test holes TH-1/TH-2 **56 in** (bottom 68.75 in) → applied 56 in top depth (PCSFA-IEDS 1.3(5)).
4. **F04 (`C-101 Rev 4` vs. `TS-24-0117`):** Retained tree `T-208` (14 in DBH Jacaranda at `(170,395)`) omitted from C-101 → protected with 14 ft TPZ (PCSFA-IEDS 1.3(7)).
5. **F05 (`C-101 Rev 4` vs. `PCSFA-IEDS 4.14`):** TPZ circles on C-101 drawn at 0.8 ft/in DBH instead of **1.0 ft/in DBH** → applied full 1.0 ft/in DBH on all retained trees.
6. **F06 (`GEO-24-0117 Table 2` vs. `B-07.csv`, `B-10.csv` & 29 CFR 1926 Subpart P App. A):** Borings `B-7` (SP sand 3–9 ft, GW 4.0 ft) and `B-10` (SM sand 2–12 ft, GW 3.0 ft) misclassified as OSHA Type B → classified as **Type C** (PCSFA-IEDS 1.3(6) & 4.12).
7. **F07 (`Government_Estimate_Template_PCSFA_FY26.xlsx` vs. `UFS 3-701-01 §4-1.1` & `RFP 3.1`):** Template applies MILCON ACF `1.16` to locally priced bottom-up direct costs → applied `ACF = 1.0`.
8. **F08 (`Attachment J-3 CA20260022 Mod 2` vs. `CA20260022 Mod 5` & `29 CFR 1.6(c)(2)(ii)(A)`):** Attachment J-3 is superseded Mod 2; applied Mod 5 (2026-08-06) and flagged the anomalous `ELEC0011-004` effective-date reversion (`01/27/2026` → `06/30/2023`) for Contracting Officer confirmation.