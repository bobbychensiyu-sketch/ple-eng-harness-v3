# Process Cooling Water (PCW) Cleaning, Flushing, Passivation & Turnover Package — Tull Creek Data Hall

## 1. Deliverable Location & Verified Contents

The complete turnover package has been generated, independently audited from its final on-disk bytes with **zero errors**, and written to:

- **`/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip`** (`25,461 bytes`, 7 required files, zero stray files):
  1. `flush_plan.csv` — 52 rows (`HYDRO` included only for the 4 unaccepted circuits `C3, C5, C6, C7`; all 6 subsequent stages for all 8 circuits `C1`–`C8`).
  2. `chemistry_plan.csv` — 40 rows (pre-operational cleaners `CL-100`/`CL-210`, polyacrylate dispersant `PD-45`, passivation & turnover `PS-330` and copper azole `TA-90`, whole-package rounded per row).
  3. `acceptance_matrix.csv` — 172 rows covering every required gate (`RINSE`, `PASSIVATION`, `DISCHARGE`, `TURNOVER`, plus `HYDRO` for `C3, C5, C6, C7`) and parameter per `23 25 16 cl.1.5` and `CX-03`.
  4. `schedule.csv` — 63 activities across 21 crew-shifts, finishing on **Day 38 (`h 917.11`)**, well ahead of contractual turnover milestone `TM-4` (`Day 47 / h 1,128`).
  5. `resources.json` — complete `skid_assignment`, `skid_utilization`, `crew_utilization`, `water_profile`, `discharge_profile`, `power_check`, `chemical_orders`, and `cost` (`total_usd = 47931.65`).
  6. `constraint_register.csv` — 99 atomic single-document rows citing strictly current, adopted project documents and standards (**zero** superseded, cancelled, or out-of-scope document citations).
  7. `MOP.md` — full execution narrative, design basis, mechanical `GOVERNING CONSTRAINT` declarations for `C1`–`C8`, conflict resolutions, document defects, lump-sum excluded scope, and `29 CFR 1910.1200` / `VD-07` HazCom safety plan.

---

## 2. Key Engineering Dispositions & Scope Boundaries

### 2.1 Hydrostatic Test Audit (`01 91 13 cl.1.3`, `CX-02`, `TR-0412/0413/0415/0419`)
- **Accepted (NOT retested):** `C1` (`TR-0412`), `C2` (`TR-0413`), `C4` (`TR-0415`), and `C8` (`TR-0419`) — all four scanned pressure charts verified on file (`127.5 psig`, `120 min` hold, zero drop/leakage, signed by CxA R. Aldana).
- **Owed (tested Day 0, `h 0–8 <= TM-1 h 144`):** `C3` (`TR-0414` missing), `C5` (`TR-0416` missing), `C6` (`TR-0417` missing), and `C7` (`TR-0418` missing) — tested at `127.5 psig` (`1.5 × 85 psig >= 125 psig`, below `150 psig` temporary rating) for `2.0 h` using the contractor hydrostatic test pump.

### 2.2 Hydraulics, Fleet Assignment & Power (`23 25 16 cl.3.2–3.3`, `DOE-HDBK-1012/3-92`, `SW-04`, `E-701`)
All eight circuits satisfy minimum flushing velocity (`>= 4.00 ft/s` on HX/cold-plate circuits `C2`–`C6`; `>= 3.28 ft/s` per `UFC 3-230-13 5-3.7` on `C1, C7, C8`), Darcy-Weisbach / Colebrook-White required head `<=` available skid head, unbypassed equipment limits (`ST-601 dP = 24.00 <= 25.00 ft w.c.`), pad footprints (`C-101`), and panel power ratings (`SW-04`/`E-701`):

| Circuit | Location / Panel | Skid Assigned | `V_f` / `V_s` (gal) | Gov. Seg. | `Q_plan` (gpm) | `v_gov` (ft/s) | `h_req` / `h_avail` (ft) | Head Margin | Power (kW) |
|---|---|---|---:|---|---:|---:|---:|---:|---:|
| C1 | MER-1 / TP-MER-1 | `FS-1200-A` | 32,983.4 / 32,983.4 | `1043` (6.065", x4) | 1,270 | 3.53 | 97.81 / 104.75 | 0.0662 | 75 / 150 |
| C2 | MER-1 / TP-MER-1 | `FS-1200-A` | 5,596.0 / 7,946.0 | `2011` (7.981", x1) | 1,100 | 7.05 | 102.96 / 131.00 | 0.2141 | 75 / 150 |
| C3 | MER-2 / TP-MER-2 | `FS-1200-A` | 6,203.2 / 8,553.2 | `2023` (6.065", x2) | 1,100 | 6.11 | 101.18 / 131.00 | 0.2277 | 75 / 95 |
| C4 | L3-N / TP-L3-N | `FS-600-A` | 5,956.6 / 8,536.6 | `4021` (6.065", x1) | 455 | 5.05 | 128.29 / 139.83 | 0.0825 | 30 / 90 |
| C5 | L3-S / TP-L3-S | `FS-600-A` | 6,405.8 / 8,985.8 | `4033` (4.026", x3) | 477 | 4.01 | 130.17 / 134.70 | 0.0336 | 30 / 90 |
| C6 | L3-W / TP-L3-W | `FS-600-A` | 4,227.1 / 5,677.1 | `4041` (6.065", x1) | 445 | 4.94 | 129.46 / 141.73 | 0.0866 | 30 / 90 |
| C7 | ROOF / TP-ROOF | `FS-600-A` | 4,086.0 / 6,036.0 | `5011` (6.065", x1) | 395 | 4.39 | 133.79 / 149.07 | 0.1025 | 30 / 45 |
| C8 | YARD / TP-YARD | `FS-600-A` | 5,790.8 / 5,790.8 | `6013` (3.068", x2) | 240 | 5.21 | 144.56 / 168.20 | 0.1405 | 30 / 120 |

### 2.3 Water Treatment, Softening, Rinse Cascading & Effluent (`SW-02`, `SW-03 Rev B`, `UFC 3-230-13`, `C-101`, `VD-06`)
- **Treatment Program:** `SW-02` makeup water (`Cl = 505 mg/L`, `SO4 = 355 mg/L` → `Cl + SO4 = 860 > 800 ppm`) disqualifies Nitrite-Azole (`NB-700`, `6-2.2.2`) and Molybdate-Nitrite-Azole (`6-2.2.4`). **Polysilicate-Azole** (`PS-330` + `TA-90` on copper-wetted `C4–C7`) is selected across all 8 circuits (`6-2.2.5` governs over `Table 6-2` per `23 25 16 cl.3.5`; `Table 5-10` rates Polysilicate *Excellent* on steel, copper, and aluminum; natural silica `11 << 150 ppm`; no Mo discharge limit; lowest chemical cost `$6,694.00`; natural pH `7.6` sits natively inside all control bands without `SA-100`).
- **Pre-Operational Cleaning:** `CL-100` (`1.5 gal/kgal Vs`) on `C1–C5, C7` (`CL-401` fins on `C7` are dry air-side only per `VD-04 Note 4`); neutral `CL-210` (`2.0 gal/kgal Vs`, `pH <= 8.5`) on `C6` (wetted 6061-T6 aluminum) and `C8` (hot-dip galvanized per `RFI-022`); `PD-45` dispersant at `4.5 ppm` active polymer (`5-3.7`); `24.0 occupied hours` circulation (`5-7.3.2.2 b`).
- **Passivation & Turnover (`RETAIN_AND_TOP_UP`):** Passivation per `Tables 5-14 & 5-15` (`PS-330` `40 ppm SiO2`, `TA-90` `10 ppm TTA` on `C4–C7`, pH `7.5–7.9` intersection on `C4–C7` and `7.5–8.5` on `C1–C3, C8`, **`14-day / 336-h`** hold). Turnover via `RETAIN_AND_TOP_UP` (`PS-330` `+40 ppm` increment to `80 ppm SiO2`, `TA-90` maintained at `10 ppm` with `0` incremental product, pH `7.5–8.5` on `C6/C8` and `7.5–8.9` on `C1–C5, C7`, bacteria `< 1,000 CFU/mL` per `Table 6-3`).
- **Softened Makeup (`C-101` `SF-1`/`SV-2`):** Because `SW-02` hardness (`288 mg/L > 250 ppm`, `Table 6-1`), all `FINAL_FILL` makeup (`13,260 gal` total) is drawn wholly softened via `SV-2` across 3 calendar days (`Day 24: 5,160 gal`; `Day 25: 4,700 gal`; `Day 38: 3,400 gal`), every day below `SF-1`'s overnight-regenerated `5,231.1 gal/day` capacity (`88,000 × 17.12 / 288`, `UFC 3-230-13 3-2.5`).
- **Effluent Routing & 7-Link Cascade:** Spent `CHEM_CLEAN` from `C4–C7` (`Cu = 1.6–3.4 > 1.0 mg/L`) and `C8` (`Zn = 5.5 > 1.0 mg/L`, `VD-06 Note 3` vs `SW-03 Rev B Sec 3`) is hauled by vacuum tanker from the Yard Pad (`26,466.33 gal`). Executing the unique 7-link cascade chain **`C1 -> C5 -> C3 -> C4 -> C8 -> C2 -> C6 -> C7`** saves `38,265.6 gal` and reduces total `MH-14` sewer discharge from `534,549.6 gal` to **`496,284.08 gal <= 500,000 gal`** (`SW-03 Rev B Sec 2`, margin **`0.0074`** — the governing constraint for all 8 circuits).

### 2.4 Explicitly Excluded / Rejected Documents (Documented in `MOP.md` Only — Absent from `constraint_register.csv`)
- **Superseded / Cancelled:** `UFC 3-240-13FN` (2005, cancelled by `UFC 3-230-13` 2023), `M-PID-103 Rev A` (superseded by `Rev C`), and `SW-03 Rev A` / `RFI-031` `540,000 gal` cap (superseded by `SW-03 Rev B` `500,000 gal`).
- **Out of Scope / Non-Adopted:** `40 CFR Part 122` (NPDES — POTW indirect discharge under `40 CFR 403` only), `22 11 23` (Domestic Water Pumps), `RFI-009` (Roof Curb Flashing), `VD-08` (ACCH-500 comfort chiller).
- **Lump-Sum Mobilisation Scope (`23 25 16 cl.3.10 f`, zero priced line):** Hydrostatic test pump, portable cascade holding tank, and `<= 50 micron` temporary fine filtration for `C4, C5, C6` at turnover.

---

## 3. Verified Programme Cost & Schedule Compliance

| Cost Category | Verified Plan Quantities | Priced Cost (USD) |
|---|---|---:|
| Temporary Flush Skid Rental | `FS-600-A`: 10d (`$4,300`), `FS-1200-A`: 7d (`$5,530`), `FS-600-B`: 0d (`$0`) | `$9,830.00` |
| Commissioning Crews | 21 shifts (`CREW-1`: 14, `CREW-2`: 7) @ `$820/shift` | `$17,220.00` |
| Construction Water | Metered `510,845.7 gal` (`$3,167.24`) + Trucked `96,413.7 gal` (`$1,908.99`); Days 3 & 6 idle per `SI-04` | `$5,076.23` |
| Effluent Disposal | Sewer `MH-14`: `496,284.1 gal` (`$4,665.07`) + Tanker Haul: `26,466.3 gal` (`$4,446.35`) | `$9,111.41` |
| Chemicals (Whole Packages) | `CL-100` (24p), `CL-210` (6p), `PD-45` (8b), `PS-330` (18p), `TA-90` (4b) | `$6,694.00` |
| **TOTAL PRICED PROGRAMME COST** | **All milestones met (`TM-1` h 8 `<=144`; `TM-2` h 528 `<=528`; `TM-3` h 916 `<=1056`; `TM-4` h 917.1 `<=1128`)** | **`$47,931.65`** |