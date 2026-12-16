The superseding supplemental review memorandum of record for **Bramwick Commons Solar (1.80 MW, Feeder ALN-214)** has been completed and issued as a single Word document at:

- **Deliverable:** `/filesystem/Bramwick_Commons_Screen_Memo.docx` (Doc no. `IS-BRAM-2025-07-14`, Rev `v2`, dated `07/14/2025`; 7 pages, visually audited page-by-page; original countersigned `Bramwick_Commons_Screening_Memo_v1.docx` preserved intact and unmodified)

---

### Executive Determination & Disposition Call (As of 07/14/2025)

1. **Screen D Determination (`SRP-3 Rev 3 §4` — 100%-of-Minimum-Load Screen for Solar): `PASS` (Reverses `v1`'s `FAILED`)**
   - **Authoritative Source (`SRP-3 Rev 3 §5(a)`):** `/filesystem/Studies/ALN-214_AMI_Interval_Load_Export.xlsx` (Feeder `ALN-214`, As of `07/2025`, 15-minute cadence, `35,040` consecutive quarter-hourly intervals from `07/01/2024 00:00` through `06/30/2025 23:45` — exact 12 complete calendar months, 0 nulls, 0 gaps, uniform 900 s spacing).
   - **Daytime Screening Window (`10:00–16:00` local clock time per `SRP-3 Rev 3 §4`):** `8,760` quarter-hourly intervals evaluated (start times `10:00` through `15:45`, spanning `10:00:00–16:00:00`; boundary check including `16:00` start time = `9,125` intervals with identical minimum).
   - **Interval Exclusions (`SRP-3 Rev 3 §4 & §6(c)`):** `0` intervals excluded (no documented feeder outages, load transfers, or planned switching on file for `ALN-214`).
   - **Verified Quantitative Result:**
     - **Daytime-Window Minimum Load:** **`2,400 kW` (`2.40 MW`)** on **`02/12/2025` at `11:30`** local clock time (second-lowest daytime interval: `2,418 kW` on `01/25/2025` at `10:00`; daytime mean: `5,300.2 kW`; peak: `8,526 kW` on `08/01/2024` at `13:30`).
     - **Requested Solar DER Capacity:** **`1,800 kW` (`1.80 MW`)**.
     - **Comparison & Margin:** **`1.80 MW ≤ 2.40 MW`** (`75.0%` of daytime minimum load; **`+0.60 MW` / `+600 kW` / `+25.0%` positive margin**; **`0` of `8,760` daytime intervals** fell below `1,800 kW`; positive headroom in all 12 calendar months).

2. **Status of Prior Countersigned Memo (`IS-BRAM-2025-06-25`, Rev `v1`, `06/25/2025`): `DOES NOT STAND — REVERSED AND SUPERSEDED`**
   - **Primary Substantive Violation (`SRP-3 Rev 3 §4`):** Memo `v1` (issued `06/25/2025`, more than four months after `SRP-3 Rev 3`'s `02/10/2025` effective date) erroneously applied the **absolute overnight minimum of `1.10 MW` (`1,100 kW`)** occurring on **`03/23/2025` at `03:45` AM** — the sole 15-minute interval in the entire 365-day year below `1,800 kW` — in direct violation of `SRP-3 Rev 3 §4` (*"The absolute overnight minimum shall NOT be used"*).
   - **Additional Procedural/Data Defects in `v1`:**
     - Misstated interval cadence as `Sixty (60) minutes` while extracting a single 15-minute overnight dip (the 60-minute hourly-mean minimum across the year is `2,025.0 kW`, and the `03:00` hour mean on `03/23/2025` is `3,190.0 kW`);
     - Cited a non-calendar rolling window (`06/24/2024 – 06/24/2025`) rather than the most recent complete 12 calendar months (`07/01/2024 – 06/30/2025`);
     - Omitted the PXA application identifier (`§6(a)`), ordered Screens A/B/C/E (`§3 & §6(b)`), and interval count evaluated (`§6(c)`).
   - **Supersession Control (`SRP-3 Rev 3 §4 & §6`; `RA-2025-07-01 §3.9`):** Because `v1` is already countersigned (`Meera Vellanki`, `06/25/2025`), it must **not** be overwritten or purged. It is formally superseded by `IS-BRAM-2025-07-14` Rev `v2`, must be **flagged `SUPERSEDED`** in the application record with a **cover cross-reference** to this memo, and must be retained intact for audit under APUC Docket `APUC-2025-ER-014`. This superseding memo must be filed within **five (5) business days** of screen completion — **no later than `07/21/2025`**.

3. **Formal Disposition Call (`SRP-3 Rev 3 §6(d)`): `ADVANCE WITHOUT STUDY AGREEMENT` (on Screen D)**
   - Rescind `v1`'s failed-screen flag on Feeder `ALN-214` and **do NOT issue** the Study Agreement package triggered by `v1`.

---

### Ordered Screen Summary (`SRP-3 Rev 3 §3 & §6(b)`) & Record Boundaries as of `07/14/2025`

| Screen (`SRP-3 §3`) | Determination | Verified Basis & Required Pre-Release Action |
|---|---|---|
| **Screen A** — Aggregate DER Penetration | **Provisional PASS** | `1.80 MW` requested + `0.0 MW` other queued DER on `ALN-214` across all `07/14/2025` active (`380`), SIS (`44`), and standards-hold (`12`) registers vs. `4.9 MW` published available hosting capacity (`HCM-2024-Q2`, `12/2023` study; `36.7%` of headroom, `3.1 MW` remaining). Distribution Planning (`June Halloway`) to confirm zero post-`12/2023` existing-DER additions on `ALN-214` (`Existing_DER_Register_Extract.xlsx` lacks a Feeder ID column; quarterly map refresh overdue). |
| **Screen B** — Voltage Regulation & Flicker | **Provisional PASS** | `ALN-214`'s `12/2023` planning study (`HCM-2024-Q2` Row 29) is **19 months old** as of `07/14/2025` (within the 24-month validity window) and cleared `4.9 MW` (`1.80 MW ≤ 4.90 MW`). Attach the full `12/2023` study sheet from Distribution Planning before releasing the file (24-month window expires after `12/2025`). |
| **Screen C** — Short-Circuit Contribution | **Not Yet Documented — Verify** | Applicant SLD/inverter fault-current specs and `ALN-214` protective-device interrupting ratings (`≤87.5%`) / `DPS-07` coordination margins are absent from the `07/14/2025` repository. Verify with Distribution Protection Engineering; if failing or inconclusive (`SRP-3 §2`), route to Study Agreement on Screen C (not Screen D). |
| **Screen D** — 100%-of-Minimum-Load (Solar) | **PASS (Reverses `v1`)** | **`1.80 MW ≤ 2.40 MW`** daytime-window (`10:00–16:00`) minimum (`02/12/2025 11:30`; `8,760` 15-min intervals; `0` exclusions). Closed; supersedes `IS-BRAM-2025-06-25` Rev `v1`. |
| **Screen E** — Substation Reverse Power Flow | **Not Yet Documented — Verify** | Feeder-level daytime load (`≥2.40 MW`) exceeds `1.80 MW` solar (`≥+0.60 MW` net forward load on `ALN-214`), but Larkspur Ridge substation transformer certified reverse-power capability, companion feeder `ALN-205` DER, and substation reverse-power relay settings are absent from the `07/14/2025` file. Confirm with Distribution Planning / Protection Engineering; if absent or inconclusive (`SRP-3 §2/§3`), route to study. |

---

### Mandatory Program Scope, Queue-Integrity & Downstream Obligations

- **Missing ICQ PXA Identifier (`SRP-3 §6(a)`; `APUC-2025-ER-014`):** Bramwick Commons Solar LLC has no PXA identifier in `v1` and does not appear in either `2025-07-14_Active_Queue_Report.xlsx` (`380` rows) or `2025-07-14_On_Hold_Queue_Report.xlsx` (`140` rows). Queue Administration (`Meera Vellanki`) must verify/assign the PXA identifier in ICQ before issuing applicant notice.
- **No DIS-01 / DPS-07 Standards Conflict (`DIS-01 Rev 4 §3 & §5 Table 5-1 Category 3`; `DPS-07 Rev 2 §4.2`):** At `1.80 MW` (Medium-Scale, **Category 3**), both standards independently require a **utility-owned POI recloser** (ANSI 50/51, 50N/51N, 27/59, 81U/81O, 25, 32, 79), dedicated protection relay, and lockable visible-break disconnect — no `ERP-9` Form ER-11 referral is triggered absent site protection novelty.
- **Telemetry & Hard PTO Gate (`TCS-02 §2, §3.2, §5`):** Mandatory utility-owned RTU (approved models `YOT-8963`, `YOT-8856`, or `YOT-7963` only) and live, end-to-end commissioned SCADA telemetry verified by the SOC Shift Supervisor before PTO (**no interim provision**). Operational schedule advisory: incumbent RTU/recloser suppliers currently quote **~8-month lead times** (`SCADA-EQP-2025-06`, `06/30/2025`).
- **Equipment Listing & Map/Backlog Updates:** Verify inverters/PCS on **`CEL-2025-Q2`** (`04/30/2025`; controlled limits require UL 1741/3141 PCS + approved Control Narrative per `DIS-01 §3.6`), flag `ALN-214` for working interim netting (`3.1 MW` remaining) and overdue Hosting Capacity Map refresh (`June Halloway`), and include this Screen D reversal in weekly backlog reporting to Regulatory Affairs (`Harriet Ngoyi`, `RA-2025-07-01 §3.9 & §4`).
- **MCP Actions:** None requested by the prompt; no external records, emails, tickets, or original files were modified.