The low-voltage conductor, equipment grounding conductor, interior raceway, roof cable tray, and underground duct-bank package for **Project P-4210 — Building 4210, Consolidated Support Facility (NSA Whitmore Ridge)** has been engineered, globally optimized via exact mixed-integer linear programming (MILP), independently verified, and packaged into:

- **Final Deliverable Archive**: `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip` (47,699 bytes; 5 files at top level, zero stray files in `output/`):
  1. `wire_schedule.csv` — All 32 low-voltage power circuits from `P-4210_connected_load_schedule.xlsx` across the exact 27 required columns.
  2. `E-621_wire_schedule.dxf` — Issued-for-Construction contract sheet `E-621` with `P-4210` title block, abbreviation legend, design notes, and all 32 circuit schedule lines stored as `TEXT` entities in exact `wire_schedule.csv` column order, agreeing identically with `wire_schedule.csv`.
  3. `calc_book.xlsx` — Three-sheet workbook (`front_sheet`, `duct_assignment`, `cost_ledger`) written strictly as stored numeric/text values (zero formulas), carrying all 17 required front-sheet parameters plus rejected alternative parameters (`0.95 K·m/W` native soil resistivity; `22.1–28.4 °C` seasonal ground probes).
  4. `design_basis.md` — Opens with the required fenced ```` ```json ```` block followed by the complete engineering narrative.
  5. `constraint_register.xlsx` — 130 atomic, single-requirement compliance rows (stored values, zero formulas) tracing every applicable governing requirement and conflict resolution across the data room.

---

### Key Engineering Dispositions & Scope Boundaries

1. **Codes of Record, Adoption Chain, and Precedence** (`G-001`, `UFC 1-200-01`, `UFC 3-501-01`, `UFC 3-520-01`, `EDS-26 Rev 4 §1.1`):
   - **Adopting document**: `UFC 1-200-01` (*DoD Building Code*, 1 Sep 2022, Change 4, 17 Dec 2024).
   - **IBC**: **2024 Edition** (`UFC 1-200-01 §1-6.1`), with Chapter 27 electrical references directed to `UFC 3-501-01` and `UFC 3-520-01` (`§1-6.2`, `§2-27`).
   - **NFPA 70 (NEC)**: **2023 Edition** (edition in effect at the 14 July 2025 start of design per `G-001` Code Note 3 and `UFC 3-501-01 §1-9`).
   - **Precedence**: Where two governing criteria set different limits, **the most restrictive requirement governs** (`G-001`; `EDS-26 Rev 4 §1.1`); where `EDS-26 Rev 4` is silent, the UFC governs.
   - **Explicitly Excluded / Non-Governing Documents**:
     - `EDS-26 Rev 2` (3 Mar 2022): Superseded in full by Rev 4 (`EDS-26 Rev 4 §1.2`; `G-001` Note C) — not used.
     - `E-601 Revision A` (8 Feb 2026): Superseded by IFC Revision C (12 Jun 2026) — not used.
     - `Meridian Cable MC-BW-2025`: Not basis of design (`Spec 26 05 19 §1.3` fixes **Cascadia Wire & Cable Engineering Data Section 4, issue 2026-1** as sole data of record) — not used.
     - `E-401` Fire Alarm Riser: Power-limited 14 AWG TSP fire alarm circuits are outside the 32-circuit low-voltage power conductor scope (`E-401` General Note).

2. **Environmental Parameters, Provenance, and Ampacity Basis** (`EDS-26 Rev 4 §5`, `NOAA USW00003145`, `GEO-4210-T`, `M-501-C`):
   - **Ampacity basis**: Calculated under engineering supervision per **NFPA 70 Article 310 (`310.14(B)`)** using Cascadia Wire heat balance (raceway and sun-exposed roof tray) and simplified Neher-McGrath (underground duct banks); NFPA 70 tables are not basis of design.
   - **Outdoor design dry-bulb**: **`42 °C`** (NOAA highest `DLY-TMAX-NORMAL = 106.8 °F = 41.56 °C`, rounded up per `EDS-26 §5.4`).
   - **Roof cable tray ambient (`CT-R1`)**: **`46 °C`** (`42 + 4 K`, `EDS-26 §5.4` & `M-501-C`), with solar irradiance **`1030 W/m²`** (`alpha_s = 0.6`, `h = 14.0 W/(m²·K)` -> `dT_s = 14.1 K`) and grouping factor `k_t = 1 + 0.06*(18 - 3) = 1.90`.
   - **Earth ambient**: **`27.45 °C`** (`27.446 °C`: NOAA annual mean `DLY-TAVG-NORMAL = 76.00 °F = 24.45 °C` plus `3 K` per `EDS-26 §5.3.2`; April–June probe logs `22.1–28.4 °C` rejected per `GEO-4210-T §2.4`).
   - **Trench backfill thermal resistivity**: **`0.60 K·m/W`** (full-width fluidised thermal backfill per `GEO-4210-T §2.2` & `E-619`; native SP-SM `0.95 K·m/W` in `§2.1` rejected and documented separately in `calc_book.xlsx`). Concrete encasement resistivity: **`0.55 K·m/W`** (`GEO-4210-T §2.3`). Load factor: **`1.0` (100%)** (`UFC 3-501-01 §3-2.3.3`; `EDS-26 §5.3`).
   - **Interior ambients (`M-501-C`)**: **`45 °C`** for Mechanical Room 121 and Fire Pump Room 105 circuits (`F-01`, `F-03`, `B-11`–`B-15`); **`40 °C`** for all ceiling-cavity/plenum and Building 4212 shop circuits (`B-01`–`B-10`, `B-16`–`B-18`, `F-02`, `F-06`, `F-07`, `F-09`, `F-11`), all above the `25 °C` floor (`UFC 3-520-01 §3-6.3.2`).
   - **Circuit lengths (`EDS-26 §4.2.4`; `UFC 3-520-01 §3-6.3.2`)**: Exact orthogonal plan routing (`E-611`–`E-616`) + vertical rise (`E-618`) + **`8 ft` per end (`16 ft` total)** termination allowance, rounded up to whole feet.

3. **Service-Entrance (`SE-1`) & Duct-Bank Assignment (`DB-1`, `DB-2`)**:
   - **`SE-1` sizing**: Sized for `MSB-1`'s **`2000 A` main bus ampacity** (`UFC 3-501-01 §3-2.3.3`; `EDS-26 §2.2`), with VD evaluated at **`1600 A`** main service OCPD rating as explicitly authorized by `EDS-26 §2.3`. Selected **`6 × 500 kcmil CU`** (`2088.7 A >= 2000 A`, `1.043%` VD, `4/0 CU` EGC per duct).
   - **`DB-1` (10 available ducts out of 12; `D11, D12` reserved and unloaded)**: Assigned `SE-1` to **`D1, D2, D5, D6, D9, D10`** and `F-10` (`2 × 500 kcmil AL`, `604.5 A >= 600 A`) to **`D4, D8`**, leaving **`D3, D7`** empty as a vertical thermal barrier column. Worst-case mutual heating rise is **`31.09 K`** on `SE-1` (`D6`) and **`23.53 K`** on `F-10` (`D8`); verified compliant under both bank-center and individual duct-depth `L` and both 366- and 365-day NOAA means.
   - **`DB-2` (3 available ducts out of 4; `E4` reserved)**: Assigned `F-05` (`3 × 600 kcmil AL` with `250 kcmil CU` EGC per duct) to **`E1, E2, E3`** (`dT_m = 1.54 K`, `1008 A >= 400 A`, `1.537%` VD).

4. **Voltage-Drop Budget Allocation & Equipment Limits (`UFC 3-501-01 §3-2.7`, `WRPU-2026-0412`)**:
   - Starts at **`T-1` secondary lugs** (point of government ownership) with **no transformer reset** at `K-13` or `DP-3` (`transformer_reset = false`, `UFC 3-501-01 §3-2.7.4.5.3`).
   - **Feeder chains (limit `<= 3.0%`)**: `SE-1` `1.043%`, `MCC-1` `2.575%`, `DP-2` `1.407%`, `K-13` `1.606%`, `LP-1` `2.809%`, `DP-3` `2.581%`, `ATS-1` `2.777%`.
   - **Branch & equipment loads (limit `<= 3.0%` own, `<= 5.0%` cumulative)**: All 10 `LP-1` branches (`max 4.896%` on `B-06`), 5 `MCC-1` motor branches (`max 3.493%` on `B-15`), 3 `DP-3` branches (`max 4.933%` on `B-17`, holding `CMP-1`'s `#6` lug cap without a reduced tail), 3 `DP-2` equipment feeders (`max 2.519%`), and 3 `MSB-1` equipment feeders (`max 2.620%`) strictly satisfy all limits.
   - **Fire pump `F-03` (`1 × #1 CU`, NFPA 70 Art. 695)**: Cumulative VD from `T-1` is **`1.340% <= 5.0%`** at `96 A` FLA and **`2.71% <= 15.0%`** (`3.07%` with simultaneous `SE-1` LRA delta) at `543 A` locked rotor.
   - **Critical equipment lug bindings**: `LP-1` `60 °C` listed lugs capped `F-07` (`3 × 500 kcmil AL`, `263 A/set`, `789 A >= 781.25 A`); all 32 circuits comply directly with both source and load max conductor size and terminal count.

5. **Tray Fill, Standardisation, EGCs, Raceways, and Verified Installed Cost**:
   - **Roof cable tray `CT-R1`**: All 4 circuits standardised to `4/0 AL` (`F-04, F-12`: 2 sets each; `F-08, F-13`: 1 set each; `N = 18` CCC, `171.9 A/set`). Sum of cable ODs = **`12.206 in`** including EGCs (`10.404 in` phase-only) `<= 16.20 in` (`90%` of `18 in`).
   - **Size standardisation (`EDS-26 §3.4.2`)**: **`4`** distinct phase-conductor trade sizes larger than `#1 AWG` (`4/0, 300 kcmil, 500 kcmil, 600 kcmil`) and **`5`** distinct `(size, material)` pairs `<= 5`.
   - **Raceways & EGCs**: All 25 interior raceways use RSC `>=` Cascadia §4.4 reference size; every conduit and duct verifies fill `<= 19.2%` (limit `40%`) and jam ratio `>= 4.25` (outside `2.8–3.2`). All copper EGCs comply with NFPA 70 Table 250.122, 250.122(B) proportional upsizing, and 250.122(F) per parallel set.
   - **Installed Cost Ledger** (`41,032 ft >= 38,000 ft` threshold -> **`-6%` campus quantity break** captured on all conductor material and labour):
     - Gross Conductors (phase + EGC, `41,032 ft`): Material `$64,983.52` + Labour `$34,272.45` = `$99,255.97`
     - Campus Quantity Break (`-6%`): Material `-$3,899.01` + Labour `-$2,056.35` = `-$5,955.36` (Net Conductors: `$93,300.61`)
     - Terminations (`94` set-ends): Material `$5,595.44` + Labour `$4,058.50` = `$9,653.94`
     - Interior RSC Raceway (`4,897 ft`): Material `$30,347.39` + Labour `$17,746.21` = `$48,093.60` (existing `DB-1`, `DB-2`, `CT-R1` = `$0.00`)
     - **Total Installed Cost**: **Material `$97,027.34` + Labour `$54,020.81` = `$151,048.15`** (independently recomputed from `wire_schedule.csv` + raw price tables: `$151,048.14`, exact reconciliation across `calc_book.xlsx` and `design_basis.md`).