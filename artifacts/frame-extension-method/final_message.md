The construction method package for the three-lift reinforced concrete frame extension over the occupied ground floor has been engineered, verified by independent day-by-day re-simulation, and packaged to `/filesystem/field_eng__constructability_4d__blind/output/submission.zip`.

---

### Deliverables Issued

All six required files are written to `/filesystem/field_eng__constructability_4d__blind/output/` and archived at the root of `/filesystem/field_eng__constructability_4d__blind/output/submission.zip`:

| Deliverable | Path (and archive member) | Contents & Verification |
|---|---|---|
| 4D Construction Sequence | `output/construction_sequence.csv` | All **294** issued activities (42 zone-lifts × 7 activity types), exact issued `activity_id`, `duration_days`, `crane_hours`, `predecessors`, `finish_day = start_day + duration_days`, and exact `workspace_volume_cf`. |
| Lateral Stability Check | `output/stability_check.csv` | **42** rows (one per zone-lift keyed by `level`, `zone`), `demand_lb = max(12 psf × wind_exposed_sf, 0.02 × q × area_sf)`, **34** `adjacent_diaphragm` + **8** `temporary_bracing` (`XB-1`), all `verdict = pass`. |
| Resource & Occupancy Report | `output/occupancy_report.csv` | **42** rows in exact agreement with `construction_sequence.csv` (`occupied_from_day`, `occupied_to_day`, `shored_from_day = SHOR.start_day`, `shored_to_day = STRK.finish_day`, `crane_hours_total`, and issued `laydown_units`). |
| Temporary Works Design | `output/temporary_works.json` | Qualified designer (`J. Vance, P.E., S.E.`), drawing reference (`TW-FE-001 Rev C`), and complete `shoring`, `reshore`, `scaffold`, `bracing`, and `crane` designs for all **42** zone-lifts. |
| Constraint Register | `output/constraint_register.csv` | **107** verified in-force requirements covering 100% of the 30 engineering parameters in `TWP-09_parameters.csv` (Rev C) and all applicable clauses of the five adopted 29 CFR standards, with **zero** superseded or out-of-scope citations. |
| Method Note | `output/method_note.md` | **1,369 words** covering governing-document hierarchy, striking/reshoring methodology, zone-by-zone governing constraints, engineering margins, and CC BY 4.0 LivingBIM attribution. |
| Submission Archive | `output/submission.zip` | 17,358 bytes containing all six deliverables at root. |

---

### Governing Scope & Document Dispositions

- **In force:** `rules/TWP-09_temporary_works_procedure.md` (Revision C), `rules/TWP-09_parameters.csv`, `programme/activity_list.csv`, `programme/precedence_index.csv`, `programme/zone_work_schedule.csv`, and the five adopted federal criteria (`29 CFR 1926.451`, `29 CFR 1926.703`, `29 CFR 1926.250`, `29 CFR 1926.34`, `29 CFR 1926.1408`).
- **Explicitly excluded (neither applied nor cited in `constraint_register.csv`):**
  - `rules/TWP-09_rev_B_SUPERSEDED.md` — superseded by Revision C (obsolete 310-day deadline, 4,500 sf / 160 ft yard stock, 10 gangs, 12 crane-hr shift, 10 ft reshoring, 21-day full strength, and unreshored early striking).
  - `programme/SUPERSEDED_baseline_programme_revA.csv` — superseded baseline (obsolete 4-day `SHOR` durations).
  - `method_statements/MS-14_facade_replacement_OTHER_SCOPE.md` — separate east-elevation curtain-wall glazing order outside this package's scope.

---

### Verified Engineering Results vs. Code / TWP-09 Rev C Limits

#### 1. Programme & Site-Wide Resources (Re-Simulated Directly from `submission.zip`)
| Parameter | Governing Clause | Limit | Verified Peak / Value | Margin / Status |
|---|---|---|---|---|
| Contract completion | TWP-09 3.3 | `<= 250` days | **198 days** (mean zone-lift finish **93.71 days**) | **52 days** (20.8%) — PASS |
| Issued precedences | TWP-09 3.1 | 308 links | **308 / 308** satisfied (`succ.start >= pred.finish`) | Exact — PASS |
| Zone occupation exclusivity | TWP-09 7.2 | `<= 1` zone-lift/zone/day | **1** max (`L(k+1).occ_from >= L(k).occ_to`) | Exact — PASS |
| Stair-core egress (`Z-A-N`, `Z-B-S`, `Z-E-S`) | TWP-09 7.3; 29 CFR 1926.34(a),(c) | `<= 1` shored/day | **1** max | 2 egress paths open — PASS |
| Tower crane shift | TWP-09 8.1 | `<= 10.0` hr/day | **9.56 hr/day** (day 23) | 0.44 hr/day — PASS |
| Site gangs | TWP-09 8.2 | `<= 8` active/day | **7** (day 23) | 1 gang — PASS |
| Shoring + reshore yard stock | TWP-09 8.3 | `<= 3,600.0` sf/day | **3,581.5 sf** standard / **3,590.1 sf** conservative (with `STRK`-day overlap) | PASS under both conventions |
| Scaffold yard stock | TWP-09 8.3 | `<= 120.0` ft/day | **108.06 ft** (day 148) | 11.94 ft — PASS |
| Laydown area | TWP-09 8.4; 29 CFR 1926.250 | `<= 16` units/day | **16 units** (day 2) | Within limit — PASS |

#### 2. Temporary Works & Crane Engineering
- **Shoring (`TWP-09 6.1`; `29 CFR 1926.703(a)(1)`):** All 42 zone-lifts use **`SP-16`** (`max_extension = 16.0 ft >= 13.836 ft` max required extension; `rated_capacity = 6,000 lb`), laid out on two-way orthogonal grids `ceil(Lx/s) × ceil(Ly/s)`:
  - Unoccupied pump zones (`L2-Z-D-*`, Bands A–D on L3–L4): `372.6 psf` at **`4.0 ft`** spacing -> `5,961.6 lb/post <= 6,000 lb`.
  - Occupied L2 Bands A–C (`site/existing_occupation.csv`, +15 psf protective deck): `387.6 psf` at **`3.5 ft`** spacing -> `4,748.1 lb/post <= 6,000 lb` (4.0 ft fails at 6,201.6 lb).
  - Crane-and-bucket Bands E–G (+75 psf live load): `397.6 psf` at **`3.5 ft`** spacing -> `4,870.6 lb/post <= 6,000 lb` (4.0 ft fails at 6,361.6 lb).
- **Striking & Reshoring (`TWP-09 6.3–6.4`; `29 CFR 1926.703(b)(10),(e)(1),(e)(2)`):** Uniform early-strike with concurrent **`RS-16`** reshoring on an **`8.0 ft × 8.0 ft`** grid installed on `STRK.start_day` and retained until `POUR.finish_day + 28`: `M40-PUMP` struck at **7 days**, `M50-HE` struck at **4 days**.
- **Scaffolds (`TWP-09 4–5`; `29 CFR 1926.451`):**
  - Light duty (750 lb/bay MIL): **`SF-3`** (3.0 ft wide, 7.0 ft bay), 2 × `PL-95` (`19.0 in >= 18 in`, `3,000 lb >= 4×750`).
  - Medium duty (`L2` Bands A–C, 1,000 lb/bay MIL): **`SF-3`**, 3 × `PL-95` (`28.5 in`, `4,500 lb >= 4×1,000`).
  - Heavy duty (Bands E–G, 1,750 lb/bay MIL): **`SF-5`** (5.0 ft wide, 7.0 ft bay; 5 planks cannot fit on 36 in `SF-3`), 5 × `PL-95` (`47.5 in`, `7,500 lb >= 4×1,750`).
  - Rest platforms (`H > 35 ft`, `TWP-09 4.6`): **`platform_levels = 1`** on L2 (`18.75 ft`), **`2`** on L3 (`35.42 ft`) and L4 (`52.08 ft`), accessed by `hook_on_ladder`.
  - Ties (`H/B > 4:1`, `TWP-09 4.4`): exact horizontal member elevations (`[13.0]` L2 SF-3; `[]` L2 SF-5; `[13.0, 32.5]` L3 SF-3; `[19.5]` L3 SF-5; `[13.0, 32.5, 52.0]` L4 SF-3; `[19.5, 45.5]` L4 SF-5), with **3** tie columns on Band B (35 ft scaffold run > 30 ft) and **2** on all other bands.
  - Fall protection & bearing (`TWP-09 4.3, 4.5, 4.7`): `front_edge_gap_in = 12.0 in` (`<= 14 in`, `front_edge_guardrail = false`), `guardrail` at `42.0 in` (within `38–45 in`), `mudsill = true`, peak ground bearing pressure **1,496.0 psf** (`<= 2,000 psf` on 12"×12" = 1.0 sf pads).
- **Lateral Stability (`TWP-09 6.2`):** 2% notional vertical load governs over 12 psf wind on all 42 zone-lifts (`6,025.6` to `9,511.7 lb`). **34** zone-lifts rely on an adjacent same-level slab reaching early-strike age strictly prior to `SHOR.start_day` (`adjacent_diaphragm`, `braced_bays = 0`), and **8** starter zone-lifts use `XB-1` `temporary_bracing` (`2` braced bays = `8,000 lb`).
- **Tower Crane & Overhead Power Line (`TWP-09 9.1–9.2`; `29 CFR 1926.1408`):** Single tower crane at **`CP-C`** (`98.0, 118.0`), the only standing position capable of lifting Band D's `13,674 lb` 30"×30" columns (`Z-D-N` radius `78.55 ft`, rated `16,114 lb`) while reaching all 14 zones (`Z-A-N` max radius `105.14 ft`, rated `9,403.3 lb >= 8,752 lb`). Under **Option (3)** and **Table A** (`10.0 ft` minimum approach for 34.5 kV uninsulated `OHL-1` at `155.0 ft`), the work zone is demarcated to **`120.0 ft`** radius (providing 35.0 ft physical clearance to `OHL-1`).
- **Package Pricing (`TWP-09 10.1–10.2`):** Total temporary works cost **25,194 units** + total programme cost **15,744 units** = **40,938 units** across all 42 zone-lifts (mean **974.7 units/zone-lift**).

---

### Attribution

Design elevations, column grid and sections, slab thickness, and stair-core layout are derived from the *LivingBIM Dataset: As-designed and As-built Dataset for an Academic Building including BIM 3d models, Point Clouds, and Panoramic Images* (DOI `10.5281/zenodo.17934615`, licensed **CC BY 4.0**).