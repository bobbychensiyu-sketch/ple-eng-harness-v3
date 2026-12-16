The Phase 1 foundation package for the six building pads (`CR-P1` through `CR-P6`, 36 foundation units total) at the Cattail Run Data Campus (Loudoun County, Virginia) is complete, verified against all governing criteria, globally cost-optimised, and packaged at:

- **`/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip`** (40,235 bytes, containing the exact 6 required files at archive root: `foundation_geometry.json`, `ground_improvement_plan.json`, `foundation_schedule.xlsx`, `foundation_feasibility_matrix.md`, `constraint_register.xlsx`, and `design_basis.md`).

---

### 1. Executive Campus Programme & Cost Summary

- **Total Optimised Campus Programme Cost:** **`$351,737.60`** (`$271,737.60` direct pad costs + `$80,000.00` rig mobilisation).
- **Ground-Improvement Programme (2 Rigs Mobilised, max 2 pads/rig per Kettleridge Proposal `KGS-26-0917` §§4–5):**
  - **`RIG-1` ($40,000):** `CR-P1` (`585 LF`, `D_pier = 9 ft`, `k_g = 165 pci`, 1 modulus test) + `CR-P2` (`760 LF`, `D_pier = 10 ft`, `k_g = 140 pci`, 1 modulus test)
  - **`RIG-2` ($40,000):** `CR-P4` (`344 LF`, `D_pier = 8 ft`, `k_g = 195 pci`, 1 modulus test) + `CR-P6` (`657 LF`, `D_pier = 9 ft`, `k_g = 155 pci`, 1 modulus test)
- **Shallow Spread Footings Only:** `CR-P3` and `CR-P5`.
- **Why 4 Improved Pads / 2 Rigs Is Globally Optimal:** The three data halls (`CR-P1`, `CR-P2`, `CR-P6`) have deep, soft Stratum I (`Es = 85–110 ksf`, base to `12.5–14.0 ft`), heavy reactions (`P_ser` up to `1,505.2 kips`), `FS = 3.5`, and shallow groundwater (`8.0–9.0 ft`), making spread-only construction prohibitively expensive (`$204.9k–$260.7k`/pad due to 6.5–10.0 ft sloped cuts and dewatering) and mandating at least `ceil(3 / 2) = 2` rigs (`$80,000`). That leaves one unused pad slot on `RIG-2` at `$0` marginal mobilisation cost. Improving `CR-P4` (`$35,751.69` incl. `$9,500` modulus test) instead of spread footings (`$54,971.04` at `D_f = 4.00 ft`) uses that fourth slot and saves **`$19,219.35`** net on the campus programme (`$351,737.60` vs. `$370,956.96` for 3 improved pads). Conversely, `CR-P3` (`$32,381.35`) and `CR-P5` (`$17,916.22`) are cheaper on shallow spread footings at frost depth even before mobilisation, and improving either would trigger a third rig (`+$40,000`).

| Pad | Building | Occupancy (`UFC 3-220-01` Table 2-3) | `FS_BC` | Exposure / `f'c` / `max w/cm` | Bearing Depth | Spread-Only Optimal (USD) | Improved Optimal ex-Mob (USD) | Decision | Governing Constraint |
|---|---|---|---:|---|---:|---:|---:|---|---|
| **CR-P1** | Data Hall 1 | Light Industrial, Public | 3.5 | F1, W1, C1, S1 (`SO4 = 0.14%`) / 4,000 psi / 0.50 | 42 in (3.50 ft, Str. I) | $229,206.49 | $56,083.74 | `IMPROVED_SPREAD` | `PIER_STRESS` |
| **CR-P2** | Data Hall 2 | Light Industrial, Public | 3.5 | F1, W1, C1, S2 (`SO4 = 0.23%`) / 4,500 psi / 0.45 | 42 in (3.50 ft, Str. I) | $260,700.00 | $67,925.43 | `IMPROVED_SPREAD` | `TOTAL_SETTLEMENT` |
| **CR-P3** | Electrical Yard Building | Light Industrial, Public | 3.5 | F1, W1, C1, S0 (`SO4 = 0.07%`) / 4,000 psi / 0.50 (`W1` governs) | 42 in (3.50 ft, Str. I) | $32,381.35 | $39,524.03 | `SPREAD` | `BEARING_CAPACITY` |
| **CR-P4** | Admin & Operations Building | Apartments, Office | 3.0 | F1, W1, C1, S1 (`SO4 = 0.11%`) / 4,000 psi / 0.50 | 42 in (3.50 ft, Str. I) | $54,971.04 | $35,751.69 | `IMPROVED_SPREAD` | `PIER_STRESS` |
| **CR-P5** | Logistics & Spares Warehouse | Warehouse | 2.5 | F3, W1, C1, S0 (`SO4 = 0.05%`) / 5,000 psi / 0.40 (`F3` governs) | 42 in (3.50 ft, Str. I) | $17,916.22 | $33,260.80 | `SPREAD` | `BEARING_CAPACITY` |
| **CR-P6** | Data Hall 3 | Light Industrial, Public | 3.5 | F1, W1, C1, S2 (`SO4 = 0.26%`) / 4,500 psi / 0.45 | 42 in (3.50 ft, Str. I) | $204,883.06 | $61,679.17 | `IMPROVED_SPREAD` | `TOTAL_SETTLEMENT` |

---

### 2. Governing Criteria Applied vs. Excluded / Set Aside

- **In Scope & Governing:** `UFC 3-220-01` (2012, Change 3, 2025), `UFC 3-301-01` (2023, Change 4, 2025), `UFGS 03 30 00` (Feb 2024), `UFGS 31 00 00` (Aug 2023), `UFC 3-220-20` (DM 7.2, 2025), `EM 1110-1-1905`, `EM 1110-2-2000` (Table 2-2), `EM 1110-2-2104` (excluding Table 3-1), `EM 1110-2-2502`, `FHWA GEC 13 Vol. 1` (Ch. 5), `AV-CR-2604_Basis_of_Design_Structural_Rev3.docx`, `Loudoun_County_AHJ_amendment_letter_LC-BD-26-0774.pdf` (Amendments 3 & 4), `AV-CR-2604_RFI_log.xlsx`, `AV-CR-2604_Geotechnical_Data_Report_Rev2.pdf` + 12 boring logs, `AV-CR-2604_laboratory_test_summary.xlsx`, `NOAA_NCEI_AFI_1981-2010_rtp_tavg_afzndx.txt` (`USC00444909` Lincoln, VA), `AV-CR-2604_grading_and_groundwater_record.pdf`, `AV-CR-2604_load_combination_memo.docx`, `AV-CR-2604_base_reactions.csv`, `AV-CR-2604_column_grid.dxf`, `AV-CR-2604_bid_schedule_Rev1.xlsx`, `Kettleridge_Ground_Systems_budget_proposal.pdf` (`KGS-26-0917`), and `AV-CR-2604_BIM_parameter_standard.md` (Rev. 2).
- **Explicitly Excluded / Set Aside:**
  1. `UFC 3-220-01N` (2005, CANCELLED) and `UFC 3-220-10N` (2005, CANCELLED) — superseded by `UFC 3-220-01` and `UFC 3-220-20`.
  2. `FHWA GEC 6` (2002) — written for highway bridges (different class of structure); its relaxed tolerable movement criteria (`0.004–0.005` distortion, `1.5–2.0 in` settlement) are rejected in favour of `UFC 3-220-01 §2-4.7.1`.
  3. `AV-CR-2604_Basis_of_Design_Structural_Rev1_SUPERSEDED.docx` — superseded in entirety by Rev. 3.
  4. `AV-CR-2604_Geotechnical_Addendum_1_SUPERSEDED.pdf` — superseded by GDR Rev. 2.
  5. `Adjacent_Parcel_Report_Broadview_Commons_2023.pdf` — adjacent parcel only, excluded per `RFI-013`.
  6. `NOAA_NCEI_AFI_return_periods_1951-1980.xls` (`416 °F-days` → 30 in) — superseded by 1981–2010 product (`556 °F-days` → 42 in) per AHJ Amendment 3 & `RFI-007`.
  7. `EM 1110-2-2104` Table 3-1 — hydraulic structure load factors explicitly excluded by `AV-CR-2604_load_combination_memo.docx §3`.

---

### 3. Verified Numerical Compliance Across All 36 Foundations

All checks were independently re-derived directly from the final on-disk `output/submission.zip`:
- **Frost & Bearing Elevation:** All 6 pads founded at **42 in (3.50 ft)** below finished grade (`1981–2010` 100-yr AFI = `556 °F-days > 500 °F-days`, Loudoun County AHJ Amendment 3), `4.5–17.5 ft` above stabilised groundwater (`0` dewatering days, vertical open-cut excavations `<= 4.0 ft`).
- **Bearing Capacity & Groundwater:** Presumptive bearing values excluded (`UFC 3-220-01 §2-4.5.1/2-4.5.2`, AHJ Amendment 4, `RFI-009`). Spread footings (`CR-P3`, `CR-P5`) satisfy the least of Terzaghi, Meyerhof, and Brinch Hansen (`UFC 3-220-20 Eqs. 5-3, 5-14, 5-15`; `EM 1110-1-1905 Eq. 4-1`; `RFI-021`) with `q_net / q_allow <= 0.999`. Improved footings (`CR-P1`, `CR-P2`, `CR-P4`, `CR-P6`) apply groundwater correction (`UFC 3-220-20 §5-3.2, Fig. 5-6`) and satisfy both composite bearing capacity (`10.08–15.34 ksf`) and warranted top-of-pier stress `q_g <= 18,000 psf` (max achieved `17,978 psf`).
- **Settlement & Angular Distortion:** Evaluated by 2V:1H layered elastic compression (`dz = 0.25 ft`, `H = max(4B, 40 ft)`, `RFI-019`) and two-layer RAP settlement (`FHWA GEC 13 Eqs. 5-11 to 5-14`). Maximum total settlement across all 36 units = **`0.998 in <= 1.000 in`**; maximum adjacent angular distortion across all 30 spans = **`0.00191 <= 0.00200`** (`1/500`, `UFC 3-220-01 §2-4.7.1`).
- **Aggregate Piers:** `n_s = 10.0` (`FHWA GEC 13 §4.2.1`, `RFI-011`), `D_p = 30 in`, `0.340 <= R_a <= 0.459` (within `[0.33, 0.4627]` and explicitly verified with zero-clash 2D pier center coordinates strictly inside every footing with `>= 1.00 ft` clear spacing), uniform pad treatment depths `8–10 ft` (within `8–25 ft`), 1 production modulus test per improved pad.
- **Shear-Wall `W1` Stability (All 6 Pads):**
  - Sliding (`0.6D_PLUS_W`, `FS >= 2.0` per `UFC 3-220-01 §2-4.6.3`): base friction alone yields `FS = 2.45–2.66 >= 2.0` (0% passive force mobilized per `EM 1110-2-2502 §3-8c(2)`).
  - Overturning (`SERVICE_D_PLUS_L_PLUS_W`, middle third): `e = 6.94–7.54 in <= B/6` (`11.00–19.50 in`) and `<= L/6` (`48.50–54.50 in`).
  - Uplift (`0.6D` vs `UPLIFT_W`, `FS >= 2.0` per `EM 1110-1-1905 Eq. 4-15`): `FS = 2.93–3.11 > 2.0`.
- **Structural Concrete & Detailing:** All dimensions on 3-in grid (`t >= 15 in >= 12 in`, `B >= 66 in >= 24/20 in`); two-way punching and one-way shear checked at `phi_v = 0.75` (`EM 1110-2-2104 §5.1`); flexure at `phi_f = 0.90`; `rho >= 0.0018` everywhere and `rho >= 0.0030` (`>= #7`, spacing `<= 10 in`) on all three footings thicker than 36 in (`CR-P1 F3`, `CR-P2 F3`, `CR-P6 F3`); exact match between `bar_size`, `bar_spacing_in`, and `reinforcement_ratio`.
- **Cross-File Reconciliation & Constraint Register:** `foundation_geometry.json`, `ground_improvement_plan.json`, `foundation_schedule.xlsx` (36/36 rows), `foundation_feasibility_matrix.md`, and `design_basis.md` reconcile 100% cell-by-cell; `constraint_register.xlsx` registers 74 rows (`<= 96` limit) covering all governing requirement families with real data-room citations and explicit `"Set aside"` dispositions for every cancelled/superseded document.