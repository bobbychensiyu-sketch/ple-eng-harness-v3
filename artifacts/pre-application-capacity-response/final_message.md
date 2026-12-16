The DER Program Office's formal written response to Northline Renewables LLC's July 2, 2025 pre-application request on **Feeder ALN-108** (**Elderpine Solar I**, 3.0 MW-AC pure-generation photovoltaic project) has been prepared, verified against all DER Program records as of **07/14/2025**, issued, filed in the document store, and recorded/closed in case tracking ahead of the **08/15/2025** Alleron Municipal League response deadline.

---

### 1. Explicit Engineering Call (Disposition)
* **CALL:** **DECLINE TO CONFIRM 3.0 MW OF AVAILABLE CAPACITY ON FEEDER ALN-108.**
* **FIGURE TO COMMUNICATE (AS OF 07/14/2025):** **0.8 MW** working interim netted available capacity on Feeder ALN-108 — explicitly qualified as a **non-binding, straight-line working estimate** pending a priority refreshed feeder-level planning study and formal System Impact Study (SIS).
* **CAPACITY SHORTFALL:** **2.2 MW** shortfall against Northline Renewables' 3.0 MW-AC request (`3.0 MW requested − 0.8 MW working netted availability = 2.2 MW shortfall`).
* **SUPERSEDED FIGURES:** Neither the published **3.0 MW** figure (`HCM-2024-Q2`, published 05/15/2024) nor the prior interim **1.8 MW** figure (`PLN-ALN-108-2024-10`, dated 10/15/2024) remains valid for external confirmation.

---

### 2. Feeder ALN-108 Capacity Reconciliation & Evidentiary Basis (Anchor Date: 07/14/2025)

| Step / Active Queue Entry | Queue / Effective Date | Capacity | Status / Source | Treatment vs. 3.0 MW Baseline | Resulting Headroom |
| :--- | :---: | :---: | :--- | :--- | :---: |
| **Published Baseline** (`HCM-2024-Q2`, ALN-108, 13.2 kV, Pure Gen) | 05/15/2024 (Last study: 04/2024) | 3.00 MW | `Hosting_Capacity_Map_Export_2024-05-15.xlsx` | Baseline — quarterly refresh overdue by **14 months / 4 quarters** (425 days; confirmed by June Halloway's Wiki.js note) | **3.00 MW** |
| `PXA-2023-0894` — Ravenford Data Services (Row 46) | 11/20/2023 | 1.10 MW | `ISA executed` (`2025-07-14_Active_Queue_Report.xlsx`) | **Pre-publication** — already reflected in 04/2024 study / 05/15/2024 baseline; not double-subtracted (`PLN-ALN-108-2024-10` §3) | 3.00 MW |
| `PXA-2024-0091` — Fenwyn Industries Corp (Row 102) | 04/03/2024 | 0.69 MW (690 kW) | `construction` (`2025-07-14_Active_Queue_Report.xlsx`) | **Pre-publication** — not treated as post-publication per `PLN-ALN-108-2024-10` §3; flagged in WP #47 to confirm base-case inclusion in refreshed study | 3.00 MW |
| **`PXA-2024-0231`** — Grantwyck Solar LLC (Row 175) | **09/18/2024** | **−1.20 MW** | `system impact study` (`2025-07-14_Active_Queue_Report.xlsx`) | **Post-publication #1** — netted in `PLN-ALN-108-2024-10` (10/15/2024) | 1.80 MW *(superseded)* |
| **`PXA-2025-0044`** — Cindermere Renewables LLC (Row 342) | **02/06/2025** | **−1.00 MW** | `technical screening` (`2025-07-14_Active_Queue_Report.xlsx`) | **Post-publication #2** — post-10/15/2024 addition; supersedes `PLN-ALN-108-2024-10` per §4–§5 | **0.80 MW** |
| **Northline Renewables Request** (`Elderpine Solar I`) | 07/02/2025 | 3.00 MW req. | `2025-07-02_PreApp_Request_ALN-108.pdf` | Pre-application inquiry — **no queue position or capacity reservation** (Tariff §12.3, §12.7) | **−2.20 MW Shortfall** |

* **Cross-Register Integrity Verification:** Programmatic audit confirmed **zero overlap** between the four ALN-108 applications and `2025-07-14_On_Hold_Queue_Report.xlsx` (140 rows), `Withdrawal_Notice_Log.xlsx`, `Construction_WO_Payment_Ledger.xlsx`, `Abnormality_Hold_List.xlsx`, `Standards_Conflict_Hold_List.xlsx` (12 rows), and `SIS_Backlog_Status_2025-07.xlsx` (44 rows). Both post-publication additions (totaling **2.20 MW**, or **73.3%** of published headroom) are active and must be netted in full.

---

### 3. Key Advisories, Technical Conditions & Path-Forward Options Communicated
1. **No Queue Position / Non-Binding Figure:** Pre-application correspondence confers no queue position or capacity reservation under **APUC Electric Tariff Vol. III, §12.3**; formal applications are processed in nondiscriminatory queue order per **Tariff §12.7**.
2. **Binding Technical, Protection, Telemetry & Schedule Conditions (Answering Request Item 2):**
   * **Study Path & Upgrade Risk (`Tariff §12.2`, `DIS-01 Rev 4 §3 Table 3-1`):** At 3.0 MW-AC, the project is Medium-scale DER (1–5 MW, Category 3), requiring Initial Screening + full **System Impact Study (SIS)** with a high likelihood of applicant-funded feeder/substation upgrades given the 2.2 MW shortfall.
   * **Protection (`DIS-01 Rev 4 §5 Table 5-1`, `DPS-07 Rev 2 §4.2, §5.3`, `ERP-9 Rev 2`):** Utility-owned POI recloser (ANSI 50/51, 50N/51N, 27/59, 81U/81O, 25, 32, 79; 24/7 access; visible-break lockout), dedicated protection relay, customer lockable visible-break disconnect, and DTT if required by SIS. *(If resized to 500 kW–1 MW Category 2, the DIS-01/DPS-07 conflict routes via ERP-9 Form ER-11 with no screening hold; Q2 2025 pure-export precedents specified a utility POI recloser.)*
   * **Telemetry (`TCS-02 Rev 1 §2, §3, §5`):** Utility-owned RTU (`YOT-8963`, `YOT-8856`, or `YOT-7963`; DNP3 over approved transport; ≥4-hr UPS) and live end-to-end SCADA telemetry are mandatory — **strictly no Permission to Operate without live telemetry and no interim provision**.
   * **Controlled Capacity (`DIS-01 Rev 4 §3.6`), Certified Equipment (`CEL-2025-Q2`), & ISA Immutability (`Tariff §12.6`, `DIS-01 §7`, `POL-QM-05 §2.5`):** Operating limits below nameplate require *both* UL 1741 / UL 3141 PCS certification *and* an approved Control Narrative (enforced via SCADA + POI recloser ANSI 32). Post-execution ISA capacity or POI amendments are prohibited without withdrawal and reapplication.
   * **Schedule Risk to Q4 2026 Target (`SCADA-EQP-2025-06`, `OG-17`, `DPG-SIS-BL-2025-07`):** Utility RTUs and POI reclosers carry ~8-month lead times (next uncommitted replenishment after 08/2025 is 03/2026), allocated by criticality under **OG-17** rather than queue order (Tariff §12.7 Scope Note), alongside the DER Planning Group's SIS backlog.
3. **Path-Forward Options & Alternative Elderpine Feeders:**
   * (A) File a formal 3.0 MW application on ALN-108 (establishes queue position; enters SIS with probable upgrade scope);
   * (B) Right-size to ≤ 0.8 MW on ALN-108 (Commercial Small-Scale DER, Category 2; SRP-3 Rev 3 supplemental review using 12-month feeder AMI daytime 10:00–16:00 minimum load; or DIS-01 §3.6 PCS limit);
   * (C) Evaluate alternative Elderpine Substation 13.2 kV Pure Generation feeders — **`ALN-097`** (6.1 MW published, **0** active queue entries) and **`ALN-103`** (5.5 MW published, **0** active queue entries) — explicitly subject to Distribution Planning pre-confirmation per **`RA-2025-07-01` §3.7** because `HCM-2024-Q2` is overdue for refresh; or
   * (D) Await Distribution Planning's priority refreshed ALN-108 planning study (noting no queue position is held).
4. **Pre-Application Dialogue Meeting (Answering Request Item 3):** Offered with Distribution Planning (June Halloway), DER Planning Group (Ivo Grantham), and DER Program Office (`der.program@alleniom.com`), targeting proposed dates between July 21 and August 1, 2025.

---

### 4. Map Maintenance, Priority Refresh & Regulatory Exposure (`RA-2025-07-01` §3.7)
* **Priority Refresh Qualification (`HCM-2024-Q2` Title Block R10–R11):** Feeder ALN-108 meets all three published refresh prioritization criteria: (1) earliest post-publication queue dates of **09/18/2024** and **02/06/2025** plus Northline's **07/02/2025** request; (2) **73.3%** of published headroom consumed by active post-publication queue entries (**173.3%** including Northline's 3.0 MW inquiry); and (3) **Pure Generation** DER category weighting.
* **System-Wide HCM Staleness & APUC Linkage:** Cross-checking all 34 `HCM-2024-Q2` feeders against `2025-07-14_Active_Queue_Report.xlsx` identified five severely eroded feeders requiring inclusion in the overdue quarterly map refresh: **`ALN-014`** (−0.79 MW net / 117.2% used), **`ALN-205`** (−0.35 MW net / 109.5% used), **`ALN-042`** (0.50 MW net / 81.5% used), **`ALN-108`** (0.80 MW net / 73.3% used), and **`ALN-198`** (0.91 MW net / 67.5% used). Addressing this lapse directly supports the **08/15/2025** Alleron Municipal League response and **APUC Information Request `ERD-IR-2025-07-014` Item 2** (due **08/22/2025**; APUC briefing **09/10/2025**).

---

### 5. Deliverables & Completed World-App Actions (All Verified)
* **Local Word Deliverable:** `/filesystem/ALN-108_PreApplication_Response.docx` (25,002 bytes, 6 balanced visually verified pages; Part I formal response letter + Part II complete Program Office determination matrix `DET-01`–`DET-08`, queue audit, visual capacity bridge, Elderpine comparison, system-wide HCM staleness audit, and case-tracking log).
* **Document Store Filing (Nextcloud):** `/DER_Program/Correspondence/ALN-108_PreApplication_Response.docx` — verified **byte-for-byte identical** via round-trip SHA-256 (`3fda8797349b63a4259418ff066df4fc122c907a7c4c49164535e30d5b54aaca`).
* **Case Tracking (OpenProject — Project #3 `DER Program Backlog Review`):**
  * **WP #44** (*Respond to the Feeder ALN-108 pre-application request*): Full determination, capacity accounting, and filing record logged in **Activity #61**; status updated to **Closed** (`done_ratio: 100`, Version: `League Response`).
  * **Follow-Up WP #47** *(High, assigned to June Halloway, due `2025-08-08`, linked via Relation #8)*: Priority Feeder ALN-108 re-study (including `PXA-2024-0091` base-case check), formal supersession of `PLN-ALN-108-2024-10`, overdue quarterly Hosting Capacity Map refresh (including `ALN-014`, `ALN-205`, `ALN-042`, `ALN-108`, `ALN-198`), `ALN-097`/`ALN-103` verification, and Regulatory Affairs inputs for the League response and APUC IR Item 2.
  * **Follow-Up WP #48** *(Normal, assigned to June Halloway, due `2025-08-01`, linked via Relation #9)*: Schedule and conduct the requested pre-application dialogue meeting with Northline Renewables (Peter Ashford), Distribution Planning, DER Planning Group, and DER Program Office.
* **Program Email Issuance (`apps__mail_send_email`):**
  * External written response transmitted from `der.program@alleniom.com` to `peter.ashford@northlinerenewables.com` (cc: `june.halloway@alleniom.com`, `ivo.grantham@alleniom.com`, `meera.vellanki@alleniom.com`, `harriet.ngoyi@alleniom.com`) with `/filesystem/ALN-108_PreApplication_Response.docx` attached (`<179740780144.1313.16046058712601785974@alleniom.com>`).
  * Internal `RA-2025-07-01` §3.7 priority-refresh request transmitted from `der.program@alleniom.com` to `june.halloway@alleniom.com` (cc: `harriet.ngoyi@alleniom.com`, `ivo.grantham@alleniom.com`, `meera.vellanki@alleniom.com`) referencing WP #47 and attaching the response record (`<179740780246.1313.7886096600281090620@alleniom.com>`).