The delegated lateral design package for **Building A2 (Northern Divide Data Campus, Lewis and Clark County, Montana)** is complete, independently verified, and delivered to:

* **`/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip`** (`368,736 bytes`)

### 1. Archive Contents (Exact 5 Required Files)

1. **`lateral_schedule.xlsx`** — All 9 required worksheets matching `templates/lateral_schedule_template.xlsx` headers verbatim with zero blank cells, placeholders, or formula errors:
   * `DeckZones` (12 rows: `Z11–Z43`), `ChordSchedule` (12 rows: `C-S..O-E`), `Piers` (73 active piers across all 63 panels), `ShearWalls` (72 rows: 12 scenarios × 6 wall lines, ASD magnitudes), `Diaphragm` (216 rows: 12 scenarios × 6 wall lines × 3 quarter-point stations `0.25, 0.50, 0.75`, ASD magnitudes), `Chords` (144 rows: 12 scenarios × 12 lines, ASD magnitudes), `Drift` (24 rows: 12 scenarios × `X, Y`, ASD magnitudes), `Convergence` (3 rows: `L1, L2, L3`), and `Cost` (7 itemized rows summing to **`$211,797.73`**).
2. **`diaphragm_plan.dxf`** — Built from `templates/diaphragm_plan_template.dxf` on the building grid in feet (`X` east, `Y` north, origin SW corner), with all 7 required layers (`S-DIAP-SHEAR`, `S-DIAP-ZONE`, `S-WALL-REAC`, `S-CHRD`, `S-COLL`, `S-ANNO-TEXT`, `S-GRID`) populated, both **`TRANSVERSE`** (`W01`, `000°` N) and **`LONGITUDINAL`** (`W07`, `270°` W) plans drawn and explicitly labelled, and an explicit face statement that all loads shown are **ASD (`0.6W`)**.
3. **`constraint_register.xlsx`** — Sheet `Register` (`document, clause, requirement, value, units, items`), **109 rows** (`<= 150`), strictly 1 non-superseded corpus document and 1 exact verbatim-verified clause per row, `<= 8` numeric tokens per row across all columns, and zero references to superseded revisions or Building A1.
4. **`calculations.pdf`** — 8-page `8.5 × 11 in` portrait calculation package stating **ASD (`0.6W`)** on the cover and every page header, covering wind pressures, parapet/screen-wall cantilever transfer, as-built precast panel/pier take-off, exact `VE-1` verification, `L1/L2/L3` mesh convergence, diaphragm reactions and global equilibrium, diaphragm unit shears with spatial contour plots, chord/collector design, deflections, pier drift, `E1/B1/T1` connections, and itemized cost summary.
5. **`design_basis.md`** — Design basis narrative carrying Table 1 (all 9 required item keys), Table 2 (governing wind scenario for all 6 wall lines), and prose documenting all 10 resolved document conflicts.

---

### 2. Scope Boundaries & Resolved Document Conflicts

* **In Scope (Governing Issued Set):** `EOR-NDDC-A2-S01` Rev 2 (2026-08-14), `NDDC-AHJ-014` (2026-06-11), `OBD-NDDC-A2` Rev 3 (2026-07-02), `Spec 01 33 00` (2026-08-14), `TS-2026-02` (2026-04-30), `ALTA-2025-77` (2025-11-18), `WT-2026-07` + `Cp` CSV (2026-07-22), `SR-2026-118` + `Roof_Line_Scan_2026-08-14.ply` (2026-08-18), `NDDC-A2_Federated_Model_2026.ifc`, `A-101` Rev C, `A-301` Rev C, `S-201` Rev C, `SJ-201`, `PC-S02` Rev 2, `CDS-B36`, `KRS-CH`, `KRS-CN`, `UFC 3-301-01` (Tables 2-1 & 2-2), and OSHA `29 CFR 1926.704` / `1926.757`.
* **Explicitly Excluded (Superseded / Other Building / Out-of-Scope):**
  * `EOR-NDDC-A2-S01` Rev 0 (`105 mph`, Risk Cat II, `Kzt = 1.0`, `Ke = 1.0`, rigid diaphragm, uniform `31 ft` parapet) — superseded by Rev 2 and `NDDC-AHJ-014`.
  * `A-101` Rev A (solid `240 × 180 ft` rectangle) — superseded by `A-101` Rev C, `S-201` Rev C, and the 2026 IFC.
  * `PC-S01` (2024 fabrication schedule) and `PC-S02` Rev 1 (mislocated `S10` opening at `138–154 ft`) — superseded by the 2026 IFC and `PC-S02` Rev 2.
  * `HallB_Lateral_Study_2023.pdf` — Building A1 (`200 × 160 ft`, flexible tributary distribution), inapplicable to Building A2.
  * Seismic design (`SDC B`, separate package `EOR-NDDC-A2-S02`) and panel redesign (prohibited under `KRS-CN` 3.2; resolved via `C-E2 = PL12×1`).
* **As-Built Geometry Reconciled:**
  * Net roof area **`39,600 sf`** (`240 × 180 ft` less `60 × 40 ft` NE generator yard notch at `X = 180..240, Y = 140..180` and `40 × 30 ft` mechanical well at `X = 100..140, Y = 100..130`), roof deck bearing **`h = 28.00 ft`**.
  * **North mechanical screen wall (`N108–N111`, `x = 96..168 ft`):** solid precast extending to **`+36.00 ft`** (`8.00 ft` cantilever above deck, lever ratio `z_c / h = 32/28 = 1.1429`, `q_p(36) = 30.31 psf`), verified in `SR-2026-118`, `Roof_Line_Scan_2026-08-14.ply`, and the 2026 IFC.
  * **Field-cut opening `S14-O1` in panel `S14` (`s = 194.50..202.50 ft`, `8.0 × 12.0 ft`):** creates an active `2.50 ft` left leg (`k = 6.91 kip/in`) and a **`1.50 ft` right leg (`< 2.0 ft`) neglected** per `EOR-NDDC-A2-S01` 5.4, yielding **73 active piers** across the 63 panels.
  * **Wall line `E2` normal consistency:** IFC extrusion (`x = 179.333..180.0`), PLY outside-face scan (`x = 179.5..179.9`), and `WT-2026-07` `Cp` CSV (`+1.5` at `270°`, `-1.0` at `90°`) all share outward normal `(-1, 0)` (inward normal `(+1, 0)`). The selected physical design was additionally verified 100% feasible under the reversed `(-1, 0)` convention.

---

### 3. Verified Engineering Results vs. Governing Limits (ASD `0.6W`, Mesh `L2`)

| Check / Quantity | Verified Value | Governing Limit / Benchmark | Source | Status |
| :--- | :---: | :---: | :--- | :---: |
| Wind Velocity Pressures (Strength) | `q_h = 28.75`, `q_p(31) = 29.37`, `q_p(36) = 30.31 psf` | `V=115 mph`, `Kd=0.85`, `Kzt=1.19`, `Ke=0.8671` (`zg=3940 ft`) | `NDDC-AHJ-014` 2; `TS-2026-02` 4; `ALTA-2025-77` 1; Criteria 4.2–4.4 | **PASS** |
| `DIAPH-MT 1.0` Verification (`VE-1`) | `240/273`, `20.00/10.00/10.00 k`, `185.2 plf`, `2.57 k`, `0.1669 in` | Exact match on all 7 published values | `EOR-NDDC-A2-S01` 9.8 | **EXACT** |
| Mesh Convergence (`L1 / L2 / L3`) | `R_W(W01) = 47.5107 / 47.7020 / 47.7958 k` (`0.196%`) | `|L3 − L2| / L3 <= 5.0%` | `EOR-NDDC-A2-S01` 9.7 | **PASS** |
| Distinct Roof Deck Types | **4** (all 22-ga: `D22-36/4-2, /4-4, /7-2, /7-4`) | `<= 4` distinct types | `OBD-NDDC-A2` 4.6 | **PASS** |
| Zone `Z22` Span Adjustment | `G'_used = 1.15 × 22.9 = 26.335 kip/in`; `ASD = 527.66 plf` | `1.15×` stiffness only, strength unadjusted (`omega_d = 2.35`) | `CDS-B36` Notes 2 & 4; `SJ-201` Note 2; Criteria 7.3 | **PASS** |
| Peak Deck Zone Unit Shear | `775.2 plf` in `Z33` (`D/C = 0.920`) | `<= 842.55 plf` (`D/C <= 1.00`) across all 12 zones & 12 scenarios | `EOR-NDDC-A2-S01` 7.2 | **PASS** |
| Peak Chord / Collector Utilization | `D/C = 0.453` (`PL3×3/8` on 11 lines; `PL12×1` on `C-E2`) | `<= 1.00` (ASD tension & compression) | `KRS-CH` Table 1; Criteria 10.1–10.3 | **PASS** |
| Diaphragm Deflection (Relative) | **`X = 0.3201 in`**, **`Y = 0.5274 in`** | `<= 0.5500 in` (all 12 scenarios, both axes) | `OBD-NDDC-A2` 4.4; Criteria 8.2 | **PASS** |
| Precast Shear Wall Pier Drift | **`0.0411 in`** | `<= h / 400 = 0.8400 in` | `EOR-NDDC-A2-S01` 8.3 | **PASS** |
| Type `B1` Panel Base Shear | **`13.76 k / 14.00 k`** (`D/C = 0.983` on `E201`) | `<= 1.40 kip/ft × L` (all 63 panels) | `KRS-CN` 3.1–3.2; Criteria 5.7 | **PASS** |
| Type `E1` Deck-to-Panel Embeds | **141 embeds** (`$26,085.00`) | `>= max(ceil(V/4.20), max(2, ceil(L/8)))` | `KRS-CN` 2.1–2.4 | **PASS** |
| Type `T1` Base Tie-Downs (`0.6D+0.6W`) | **12 panels** (`$29,400.00`), max combined `D/C = 0.396` | `M_R + 88·L >= M_OT` (`<= 1.00`) | `KRS-CN` 4.1–4.3; Criteria 5.8 | **PASS** |
| **Total Installed Package Cost** | **`$211,797.73`** (Deck `$137,908` + Steel `$18,404.73` + E1 `$26,085` + T1 `$29,400`) | `<= $310,000.00` (`$98,202.27` / `31.7%` under cap) | `OBD-NDDC-A2` 4.7 | **PASS** |

* **Governing Wall Line Scenarios (`L2`, ASD `0.6W`):** `S = W07 (32.25 k)`, `E = W05 (20.89 k)`, `N1 = W07 (23.65 k)`, `W = W01 (47.70 k)`, `N2 = W03 (24.94 k)`, `E2 = W01 (47.42 k)`.
* **Independent Final-Bytes Zip Audit:** Re-extracted `output/submission.zip` and re-ran `DIAPH-MT 1.0` directly on the submitted `DeckZones` and `ChordSchedule`; all reported `ShearWalls`, `Diaphragm`, `Chords`, `Drift`, `Convergence`, and `Cost` values matched re-analysis within rounding (`<= 0.005 kips / 0.005 plf / $0.00`), all DXF layers/labels passed, all 109 register rows passed verbatim corpus verification, and zero stray files remain in `output/`.