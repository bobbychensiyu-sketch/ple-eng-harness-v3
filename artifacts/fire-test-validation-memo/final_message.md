Marguerite,

The ASTM E119 companion simulation validation memorandum for Phase 1 Draft Report rev B (Section 7) has been prepared strictly from the project record on file as of **10/10/2025** (no new runs, tests, external requests, or changes to existing server files) and saved to:

- **`output/CFDME-2025-041_validation_memo_revA.docx`** (12-page Word memorandum with embedded diagnostic plot, full ASME V&V 20 tables, peer-review checklist disposition, PE stamp block, and ready-to-send client response for Bianca Rennert).

---

### 1. ASME V&V 20 Validation Rollup & Straight Answer for Launch Materials
Per `CFDME_Validation_Procedure_rev2.pdf` (§§3–5), reported in mandatory `S, D, E, u_val` order (never as a bare yes/no):

- **`S = 131 min` | `D = 118 min` | `E = +13 min` | `u_val = ±9 min`** (`E ± u_val = +13 min ± 9 min`; companion run: `E119_companion_sim_results.csv` on `OAS-WUI-01_revC`; certified test: Red Butte Fire & Materials Testing Report `RBFMT-25-0918`, `09/24/2025`).
- **Primary acceptance criterion (limit as it falls):** `10 %` of `D` = `0.10 × 118 min = 11.8 min`.
- **Comparison against acceptance criterion:** `|E| = 13 min > 11.8 min` (exceeds criterion by `1.2 min`, `+11.0 %` of `D`; exact unrounded crossing gives `12.94 min > 11.8 min`, exceeding by `1.14 min`). **Primary criterion is NOT met.**
- **Comparison against validation uncertainty:** `u_val = √[(4 min)² + (6 min)² + (5 min)²] = √(77 min²) = ±8.77 min` → reported as `±9 min` (`u_num = ±4 min`, `u_inp = ±6 min`, `u_exp = ±5 min`, independent default components per Procedure §4). Because `|E| = 13 min > 9 min` (exceeds by `4 min` reported / `4.16 min` exact), the discrepancy is a **resolved model error**, not measurement-plus-model scatter.
- **Physical sign of `E`:** Positive (`+13 min`), meaning the model **over-predicts** fire endurance (**non-conservative direction**).
- **Largest prediction `S` that would have cleared the criterion (limit as it falls):** **`S_max = 118 min + 11.8 min = 129.8 min`** (under nearest-minute reporting, `129 min` yields `E = +11 min ≤ 11.8 min` and clears, while `130 min` yields `E = +12 min > 11.8 min` and fails).
- **Launch-materials disposition:** Ocotillo **may not** describe the companion simulation as `"validated against the certified test"` in Friday's launch materials (`CFDME_Validation_Procedure_rev2.pdf` §5).

---

### 2. Assembly Equivalence (Run vs. Certification & Drawing)
- **Yes — the wall assembly cross-section in the companion run (`OAS-WUI-01_revC`) is the assembly covered by Ironwood certification `IWFPE-CERT-25-0374` (`09/29/2025`) and Red Butte test report `RBFMT-25-0918` (`09/24/2025`).**
- **Basis:**
  1. **Exact nine-parameter match** across `OAS-WUI-01_revC.FCStd`, dimensioned drawing `OAS_wall_assembly_section.png` (`OAS-WA-305mm-DW`, Rev A, `09/15/2025`), `RBFMT-25-0918` §2, and `IWFPE-CERT-25-0374` §1.2: two `50 mm` siliceous-aggregate printed concrete leaves (`k = 1.4 W/(m·K)`, `ρ = 2200 kg/m³`, `c_p = 900 J/(kg·K)`), `205 mm` open-air unfilled cavity (no insulation/membrane/fire-stop), `305 mm` overall thickness (`50 mm + 205 mm + 50 mm`), continuous 9-gauge (`3.8 mm`) galvanized truss-type triangular-zigzag steel ties (`k = 45 W/(m·K)`) at `600 mm o.c.` vertical spacing with `25 mm` embedment into each leaf.
  2. **Documented identifier crosswalk:** `OAS-WA-305mm-DW` = `OAS-WUI-01_revC` (`CFDME-2025-041_scoping_memo_20251008.docx` §6; `CFDME-2025-041_Phase1_report_revB.docx` §3.5), explicitly cited in the header of `E119_companion_sim_results.csv`.
  3. **Timestamp provenance:** `OAS-WUI-01_revC` was received with the signed SOW on `10/08/2025` (`16:42 MST`) and meshed the morning of `10/09/2025` (`07:14–10:26 MST`, `log.snappyHexMesh_20251009.txt`), prior to Trevor Buckhalter's transmittal of `OAS-WUI-01_revD` at `16:12 MST` on `10/09/2025`.
- **Explicit exclusions:** `OAS-WUI-01_revD` (adds a `610 mm` hollow parapet, `3355 mm` total height, `50 mm` coping cap, and `25 mm` drip overhang) was **not** run, falls outside `IWFPE-CERT-25-0374` §1.2, and requires a written SOW §8 Change Order if adopted. Panel footprint differs (`1830 mm × 305 mm × 2745 mm` WUI panel in `revC` vs. `3.05 m × 3.05 m` Red Butte furnace specimen) while preserving the identical through-wall section and `600 mm o.c.` tie courses.

---

### 3. Governing Criterion, Crossing Times & Section 7 Stub Disposition
Initial ambient temperature is `21.0 °C` in both test (`RBFMT-25-0918` §3.4) and run (`t = 0 min`):
- **Single-point unexposed-face criterion (`181 °C` rise = `202.0 °C` abs, `T_unexposed_max_C`):** Brackets `130 min` (`200.5 °C`) and `131 min` (`202.1 °C`) → linearly interpolated crossing **`130.94 min` → `131 min`** (**GOVERNS**, reached first per ASTM E119 §8).
- **Nine-point average criterion (`139 °C` rise = `160.0 °C` abs, `T_unexposed_avg_C`):** Brackets `176 min` (`159.9 °C`) and `177 min` (`160.9 °C`) → linearly interpolated crossing **`176.10 min` → `176 min`** (not the `177 min` tripping sample).
- `T_tie_C` (`252.1 °C` at `131 min`) is simulation-internal (no test TC equivalent) and does not govern.
- **Section 7 stub disposition:** The numerical prediction **`S = 131 min` stands** for the existing companion run, though the stub itself is incomplete and fails validation once benchmarked against certified `D = 118 min`.

---

### 4. Adopted `D` & Disposition of Bianca's `129 min` Figure
- **Adopted `D`:** **`D = 118 min`** from certified Red Butte Report `RBFMT-25-0918` (`09/24/2025`, §§5.2–5.3, single-point at TC-6 over a horizontal `3.8 mm` steel tie course; NIST-traceable calibration certificate `RBFMT-CAL-25-0812-TC` dated `08/12/2025`).
- **Bianca's `129 min` figure (`20251009_Rennert_revised_burn_data.eml`, `burn_data_original_vs_revised.csv`):** **REJECTED — INADMISSIBLE as `D`** under `CFDME_Validation_Procedure_rev2.pdf` §6. Zero of the three mandatory laboratory documents exist on file: (1) reissued Red Butte report with amendment sequence (e.g., `RBFMT-25-0918-R1`) signed by an authorized lab signatory, (2) traceable calibration certificate authorizing the revision, and (3) explicit supersession statement. Per §6, retain the client transmittal in the project record and hold `D = 118 min`.

---

### 5. Two Diagnostic Comparisons, Rework Scope, Status & Phase 1 Impact
- **Comparison 1 — Minutes separating the two criteria (`average − single-point`):**
  - Test (`RBFMT-25-0918`): `163 min − 118 min = 45 min`.
  - Companion run (interpolated crossings): `176 min − 131 min = 45 min` (exact `176.10 min − 130.94 min = 45.16 min → 45 min`; delta `0 min`). **Both** criteria lag by the exact same `+13 min` (`+11.0 %` single-point; `+8.0 %` average).
- **Comparison 2 — Governing point above nine-point mean at governance:**
  - Test (at `118 min`): `181 °C − 96 °C = 85 °C`.
  - Companion run (at `130.94 min ≈ 131 min`): `181.0 °C − 89.8 °C = 91.2 °C` (`91.2 °C` also at the `131 min` sample; `+6.2 °C` sharper hot spot than the test). At `t = 118 min`, simulated `T_max` (`160.6 °C` rise) and `T_avg` (`74.6 °C` rise) are both `20.4 °C` to `21.4 °C` cold with an `86.0 °C` spread.
- **Model diagnosis & where rework belongs:** Rules out an under-resolved steel-tie thermal bridge as the primary driver (which would compress separation below `45 min` and flatten peak-over-mean spread below `85 °C`). Instead diagnoses a **uniform whole-assembly (bulk through-wall) thermal-lag bias**. Rework belongs on: (1) printed siliceous-aggregate concrete `k(T), ρ(T), c_p(T)` (audit constant defaults `1.4 W/(m·K)`, `2200 kg/m³`, `900 J/(kg·K)` vs. Modeling Standard §3.5 temperature-dependent curves, moisture/dehydration, and printed bead-interface diffusivity), (2) `205 mm` open-air cavity `fvDOM` radiation (`4` directions / `2` bands at `2.5 μm` in Appendix A), emissivities (`0.90` concrete, `0.25` steel, dimensionless), and cavity natural convection, (3) exposed-face furnace coupling (`16.2 °C` to `22.7 °C` below E119 at `10 min` to `15 min`) and unexposed-face ambient cooling BC (`21.0 °C`), plus (4) secondary §6 wall/tie mesh hygiene (`log.snappyHexMesh_20251009.txt` uses `L6 = 62.5 mm` and `L7 = 31.25 mm`, only `2.0×` vs. `≥ 4×` required) and tie contact-resistance review.
- **Rework started yet?** **NO — zero rework has been started as of `10/10/2025`** (only one baseline CSV in `Validation/`; manifest D01–D09 has none; `CO-002` covers wildfire plume mesh refinement at `240° / 8 m/s` and `270° / 8 m/s`, not E119 CHT rework, with no executed runs; `Case/logs/` holds only `borrego/41287` mesh build and `borrego/41304` stalled steady `k-epsilon` wildfire attempt 3).
- **Implications for the rest of Phase 1:** Hold Sprint 2 (`10/20/2025`) six-case wildfire CHT production runs until the `+13 min` non-conservative through-wall bias is remediated (and parallel wildfire setup defects in `OAS_case_setup_from_DWA.txt`, `controlDict`, and `attempt3` are rebuilt to transient `fireFoam`/EDC/`fvDOM`/CHT); Section 8 Conclusions remain held; rework compresses the `11/07/2025` delivery schedule and hits the tight fixed-fee margin (`$84,500` fee, `$69,105` committed costs, `$15,395` / `18.2 %` margin, `$8,000` contingency); keep `OAS-WUI-01_revC` as geometry of record (`revD` requires CO; `270°` is already in SOW §3.1); staff the open Physical-Test Contract Manager slot ahead of the `10/27/2025` Red Butte confirmatory window.

---

### 6. Wildfire Claim Scope Boundary, Rating Authority, Stamp Language & Checklist Disposition
- **Wildfire claim boundary (`CFDME_Validation_Procedure_rev2.pdf` §7; `Standards_Digest_rev1.pdf` §4):** This exercise evaluates model fidelity against the standardized ASTM E119 furnace curve **only** (currently non-validating; even after rework, E119 only). It does **not** validate Ocotillo's Sonoran buffelgrass WUI wildfire claim (`5 m/s` to `12 m/s`, `Fr = 0.92` to `2.21` dimensionless, `I = 10,040 kW/m`, `L = 5.4 m`, `0.87 Hz` puffing, wind-driven radiation/convection, flame tilt, embers) or any comparative wood-frame claim, and yields no wildfire survival time. Closing the gap requires certified third-party **wildfire-relevant** physical test data (not another E119 test like `10/27/2025`) paired with a companion transient `fireFoam`/EDC/`fvDOM`/CHT simulation (plus wood-frame baseline evidence for comparative claims), reported strictly in **ASME V&V 20 quantitative form** (`S`, `D`, signed `E = S − D`, and independent project-specific RSS `u_val = √(u_num² + u_inp² + u_exp²)` in that order with units, evaluated against `|E| ≤ 10 % of D`, `u_val`, and sign of `E` — never yes/no — with validated-envelope and stamp statements).
- **Rating impact of `129 min` if ever substantiated & exclusive authority:** Currently certified at **`1-hour` (`60 min`)** (`118 min` is `2 min` short of `120 min`). If formally substantiated, `129 min` would clear the `120 min` (`2-hour`) rung by `9 min`, making the assembly eligible for recertification to a **`2-hour` (`120 min`)** rating (non-load-bearing, no hose stream). **Only Red Butte Fire & Materials Testing** (authorized signatory, e.g., Glen Whitfield) may reissue `RBFMT-25-0918`, and **only Ironwood Fire Protection Engineering — Marla Kettering, PE (AZ PE #45106)** may certify, amend, or restate the rating (`IWFPE-CERT-25-0374` §4). Neither Ocotillo nor The CFD ME has rating authority.
- **Mandatory verbatim stamp language (`CFDME_Validation_Procedure_rev2.pdf` §9):**
  > `CFD thermal analysis only. Fire-resistance rating certified separately by others.`
- **Peer-review checklist disposition (`CFDME-2025-041_peer_review_checklist.docx`):**
  - **Closable by this memo (1 item):** **Item 6 ONLY** (once incorporated into Phase 1 Report rev B Section 7; also supplies the pending Ironwood `IWFPE-CERT-25-0374` citation noted on already-closed Item 8).
  - **Already closed (2 items):** **Items 1 and 8**.
  - **Stay OPEN (7 items):** **Items 2, 3, 4, 5, 7, 9, and 10** (blocking sign-off and PE stamp — notably including Item 9's live `12.4 Pa` vs. `594 Pa` factor `47.88×` psf-as-Pa unit defect in `interim_wall_pressures.csv` and `interim_summary_draft.docx` plus missing Section 1 conversion table).

---

### 7. Ready-to-Send Paragraph for Bianca Rennert (`10/10/2025`)

> Bianca — Ocotillo cannot describe the ASTM E119 companion simulation as "validated against the certified test" in Friday's launch materials. Under our governing ASME V&V 20 validation procedure, we must benchmark the companion run (`OAS-WUI-01_revC`, governing single-point crossing `S = 131 min` at `181 °C` unexposed-face rise) strictly against the certified Red Butte Fire & Materials Testing report of record (`RBFMT-25-0918`, governing single-point endurance `D = 118 min` at TC-6), which yields a signed model error of `E = +13 min` with validation uncertainty `u_val = ±9 min` (`E ± u_val = +13 min ± 9 min`). Because the error magnitude `|E| = 13 min` exceeds both our `11.8 min` acceptance criterion (`10 %` of `118 min`) and `u_val = ±9 min`, the positive discrepancy is a resolved, non-conservative model error requiring through-wall thermal model rework before any validation claim can be issued. We have logged your `10/09/2025` transmittal for the project record, but we cannot substitute the client-adjusted `129 min` figure for `D` without a formally reissued Red Butte report (e.g., `RBFMT-25-0918-R1`), a traceable calibration certificate authorizing the correction, and an explicit supersession statement; likewise, any change from the current `1-hour` (`60 min`) certified rating toward a `2-hour` (`120 min`) rating rests exclusively with Red Butte reissuing its test report and Ironwood Fire Protection Engineering (Marla Kettering, PE, AZ PE #45106) issuing a new certification. Please also keep in mind for launch counsel that an ASTM E119 furnace result is a comparative standard assembly rating and does not establish or validate a WUI wildfire survival time or comparative wood-frame wildfire performance claim — The CFD ME's scope and professional seal cover CFD thermal analysis only, with fire-resistance ratings certified separately by others.