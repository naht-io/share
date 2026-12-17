# Austrian public procurement (Kerndaten): red-flag screen and the 30 strongest leads

**Source:** `kerndaten_csv_dump_20261216_2200.csv` (data.gv.at Kerndaten dump of 16 Dec 2026). It has 249,690 notices. The analysis uses the 163,648 award notices (`KD_8_2_Z1` awards, `KD_7_2_Z1` concession awards) and the 2,597 contract-modification notices (`KD_8_2_Z3`). Contract dates run from 2019 to Sep 2026; older entries are rare.

**Read this first.** These are statistical red flags, not findings of wrongdoing. Each lead says which pattern was found, how unusual it is, which records support it, and which innocent explanations a reviewer has to rule out. Many leads have a plausible lawful explanation. The point is to decide where to request files (Vergabeakt, Bekanntmachungen, budget approvals) first.

---

## 1. Applicable thresholds (net, excl. VAT), by contract date

| Period | Direct award (Direktvergabe) ceiling | Legal basis |
|---|---|---|
| 2019 – 21 Jul 2025 | **€100,000** (all contract types, classic authorities) | SchwellenwerteVO 2018 and its extensions up to SchwellenwerteVO 2023 |
| 22 Jul 2025 – 28 Feb 2026 | **€143,000** | SchwellenwerteVO 2025, BGBl. II 167/2025 |
| from 1 Mar 2026 | **€140,000** supplies/services, **€200,000** works | Vergaberechtsgesetz 2026, BGBl. I 8/2026 |

| EU thresholds | Works | Central gov. supplies/services | Sub-central supplies/services | Utilities supplies/services |
|---|---|---|---|---|
| 2018–19 | 5,548,000 | 144,000 | 221,000 | 443,000 |
| 2020–21 | 5,350,000 | 139,000 | 214,000 | 428,000 |
| 2022–23 | 5,382,000 | 140,000 | 215,000 | 431,000 |
| 2024–25 | 5,538,000 | 143,000 | 221,000 | 443,000 |
| 2026–27 | 5,404,000 | 140,000 | 216,000 | 432,000 |

**The data confirms these breaks on its own.** Direct awards for supplies and services pile up in the last 1 % below whichever ceiling is in force:
- 1,142 contracts at €99–100k against 58 at €100–101k under the €100k regime.
- 27 at €141.6–143k against 1 just above under the €143k regime.

From August 2025 onward, direct awards between €100k and €150k jump from about 10 to about 100 a month (`scripts/thresholds.sql`, table `dv_thr`).

**Caveats**
- Utilities (sector) authorities have higher national ceilings for some procedure types. These include ÖBB, VERBUND, APG, Post, Flughafen Wien, Wiener Linien and TINETZ. Leads involving them are weighted accordingly.
- Social and other special services (Anhang XVI, e.g. AMS training courses, CPV 80) follow a lighter regime.
- The threshold figures for 2025–26 come from secondary legal sources: WKO, USP and law-firm summaries. Check them against the RIS consolidated text before relying on them in a formal report.

## 2. Method (all reproducible: `scripts/run.sh <csv>`)

| Screen | Output | Method |
|---|---|---|
| Threshold bunching | `out/01_*` | Per authority, direct awards in [0.95·T, T) are counted against [0.75·T, 0.95·T), where T is the ceiling in force on the contract date. The test is a one-sided binomial against the national share (0.313). The national share is itself bunched, so the test is conservative. Benjamini–Hochberg q-values are reported. |
| Repeated direct/non-competitive awards | `out/02_*` | Authority × supplier pairs among direct awards and procedures without prior notice. Expected count = (authority's non-competitive awards × supplier's non-competitive awards) / total. A Poisson tail p is reported. |
| Contract splitting | `out/03_*`, `out/05b_*` | Same office, supplier and CPV 5-digit group, each contract below the ceiling, gaps of 60 days or less, and a cluster total above the ceiling. A second pass uses fuzzy title matching (rapidfuzz token-set ≥ 90) with amounts within ±10 %. |
| Exclusive suppliers | `out/04_*` | Suppliers with ≥5 awards, all from one authority. |
| Identical amounts and descriptions | `out/05_*`, `out/05b_*` | Exact non-round amounts repeated across records, plus fuzzy title matching. |
| Single-bidder rate vs peers | `out/06_*` | Only open, restricted-with-notice and negotiated-with-notice procedures, framework call-offs excluded. The expected rate per contract is a leave-one-out mean over CPV division × contract type × procedure × year × value band. Each authority is scored as observed/expected with a Poisson p, a z-score and BH q-values. |
| Sudden supplier growth | `out/07b_*` | A supplier-year with ≥5 awards, ≥€2M and ≥5× the average of the two prior years (floor €50k). No single contract may exceed 60 % of the year, and framework maxima are excluded. |
| Direct awards above the ceiling | `out/09_*` | Direct awards whose value is at or above the ceiling in force. |
| Contract modifications | `out/08_*` | `KD_8_2_Z3` records with a value before modification and an additional value. |

**Data-cleaning steps that change the results** (`scripts/clean.py`):
- **Authority = the specific office name**, not the legal ID (Stammzahl/GLN). One GLN covers AMS Wien, Niederösterreich, Steiermark, Burgenland and Tirol together. Grouping by legal ID would have attributed Burgenland's pattern to Vienna.
- **Supplier = company register number (FN) or GLN** where it is valid. Otherwise the normalised name, mapped back to an FN when that name only ever appears with one FN. Name variants remain, for example "ZIB Training GmbH" vs "ZIB training GmbH", so per-supplier totals in `leads/` add up all variants.
- **Framework call-offs are flagged** by title or description (Abruf, RV, Rahmenvereinbarung, BBG …). There are 51,904 of them, 2,198 of which are labelled "Direktvergabe" but are actually call-offs. They are excluded from the direct-award and single-bidder screens.
- **Republication duplicates (10,471) and decimal-shift errors (370) are flagged.** A decimal-shift error is a record that equals another record of the same authority and supplier × 10, 100 or 1000. These are excluded from totals.

---

## 3. The 30 leads, ranked

The ranking weighs how strong the statistics are, how much money is involved, how specific and checkable the pattern is, and how weak the innocent explanation is. € = net contract values as reported. Every lead's underlying records are in `leads/LNN_*.csv`, and the exact SQL predicate is in `leads/_summary.csv` and `scripts/leads.py`.

### A. Threshold engineering and repeated direct awards (AMS cluster)

**1 · AMS Wien: systematic pricing just under the €100k direct-award ceiling** (`L01`, 290 records, €28.9M)
- **Statistics:** 290 direct awards in [€95k, €100k) against 64 in [€75k, €95k): 82 % vs a national 31 % (binomial p = 5×10⁻⁸⁶, q = 5×10⁻⁸⁴).
  - 279 of AMS Wien's 466 non-call-off direct awards (60 %) fall in **€99,000–99,999.99**. Nationally the figure is 1,235 of 22,388 (5.5 %).
  - 32 awards are for exactly **€99,999.99**, across 8 suppliers. Examples: everyone codes ids 48232, 67871, 86554, 116469, 121741, 137354, 158387, 216914; BFI Wien ids 47585, 48159, 49336, 49729.
  - Only 1 award is above the ceiling.
- **Innocent explanations:**
  - AMS commissions courses per cohort and may set the budget cap itself. Pricing to a known cap is not illegal if the cohort is a genuinely separate need.
  - After the ceiling rose to €143k/€140k (Jul 2025), AMS Wien still prices at €99.9k: 30 of 63 awards since then, none near the new ceiling. That points to an **internal €100k AMS rule** rather than evasion of the statute.
- **What to check:** whether recurring identical course series (leads 2–4) should have been aggregated (BVergG § 13 ff., Zusammenrechnung) and tendered.

**2 · AMS Wien ↔ ZIB Training GmbH** (`L02`, 100 records, €128.0M incl. consortia)
- **Statistics:**
  - 66 direct awards against an expected 1.6 under independence (p = 5×10⁻⁹⁹), of which 51 sit in the €95k–100k band.
  - Near-identical series: "FIA+ Einzelhandel Textil mit digitalem Verkauf" 11× (€99,836–100,000, 2019–2026, €1.10M); "Deutsch4Job Pflege/Soziales" 10× (€0.97M); "Deutsch4Job Tourismus" 7× (€0.68M).
  - 6 same-cpv awards within 42 days in 2019 totalled €592,593.
  - In addition, ZIB-led consortia with "the update training" and Weidinger won 15 large lots (€86.5M). 13 of those had exactly **one bid** (e.g. ids 92965, 93004, 126864, 126856, 160962, 160976, 198723, 198714, at €4–7.4M each).
- **Innocent explanations:** long-standing incumbent provider for German-language and FIA courses; few providers have AMS-certified trainers and premises; single bids for large lots are common in adult-education tenders.

**3 · AMS Wien ↔ Murad & Murad GmbH** (`L03`, 64 records, €9.8M)
- **Statistics:**
  - 55 direct awards against an expected 0.9 (p = 3×10⁻⁸⁴), 35 of them in €99k–100k.
  - Clusters: 4× €99,999 in Apr–May 2021, 4 awards at €99,993–100,000 in spring 2022, and **5 awards at €99,977–99,999 between 5 Aug and 14 Sep 2026** (ids 292124, 293231, 293978, 294206, 296005).
  - "FIT FIA Betriebslogistik" was bought 8× (€99,972–100,000).
  - On 2 Oct 2026 a follow-on "Kompetenz mit System Betriebslogistik und Spedition" was awarded for €597,444 (id 299951).
- **Innocent explanations:** niche bilingual Arabic/German provision; the same internal-cap caveat as lead 1.

**4 · AMS Wien ↔ ipcenter.at GmbH and its consortia** (`L04`, 67 records, €194.0M)
- **Statistics:**
  - 44 of 45 awards to ipcenter.at alone were direct (expected 0.6, p = 4×10⁻⁶⁷), 28 in the €99k band.
  - "FIA+ Friseurin" 8× at €99,994–100,000; "FIA+ Kosmetik für Frauen" 6× at €99,977–99,998.
  - ipcenter's consortia with ibis acam, bit schulungscenter and BFI Wien/Kapsch won lots of €6–14M, **all single-bid**.
- **Innocent explanations:** as for leads 2–3; consortia are often formed because of AMS's capacity requirements.

**5 · AMS Burgenland ↔ Berufsförderungsinstitut (BFI) Burgenland, and direct awards above the ceiling** (`L05`, 165 records, €41.9M)
- **Statistics:**
  - 110 non-competitive awards to BFI Burgenland (all name variants) against an expected 0.7 (Poisson p ≈ 10⁻²²⁰), worth €22.4M.
  - The office also bunches below the ceiling: 92 vs 37 (71 %, p = 1×10⁻²⁰).
  - **84 direct awards at or above the ceiling in force (€32.8M)**, median 2.2× the ceiling. BFI Burgenland alone has 53 such awards, median €102,939.
  - Same-day bundles: 4 BFI awards on 13 Nov 2020 (ids 67625–67629, €371,988); 5 ZIB Training awards on 17 Nov 2020 (€368,008).
- **Innocent explanations:**
  - Training services may fall under the special-services regime (Anhang XVI), which allows lighter procedures. If so, "Direktvergabe" may be a mislabel for a permitted procedure.
  - BFI is a social-partner institution with regional reach.
- **What to check:** the legal basis for each award above €100k.

**6 · AMS Niederösterreich: bunching and sole-trader series** (`L06`, 100 records, €9.8M)
- **Statistics:** 93 vs 80 (54 % vs 31 %, q = 3×10⁻⁸).
  - KAIPO EDV: 23 direct awards against an expected 0.16, 12 of them at €99.0k–99.99k (e.g. ids 46847, 72578, 89014, 80948).
  - Sole trader **Peter Grassberger**: 13 direct awards (all name variants), including **3 awards on 6–7 Dec 2021** (ids 106072, 106074, 106077: €99,999, €99,984, €99,999.96 = €299,983).
- **Data error:** record 72922 (€7,232,994 to a natural person) is a decimal error of €72,329.94. It is flagged and excluded.
- **Innocent explanations:** separate course measures with distinct course codes (D40/22, D51/22, D65/22).

**7 · AMS Kärnten: bunching, a high single-bid rate and a dominant WIFI** (`L07`, 144 records, €47.3M)
- **Statistics:**
  - Bunching: 20 vs 7 (74 %, q = 2×10⁻⁴).
  - Competitive single-bid rate: 111/120 = **92.5 % vs 67.1 % expected** (z = 5.9, q = 0.04, €53M awarded with a single bid).
  - WIFI Kärnten GmbH won 103 contracts (€42.1M) from this office, 102 of them with one bid.
- **Innocent explanations:** a small regional training market, where WIFI and BFI are the only providers with statewide premises.

### B. Contract splitting and recurring needs bought piecemeal

**8 · Arbeiterkammer Wien ↔ Ing. Emmerich Csernohorszky GmbH: framework overrun, call-offs labelled as direct awards** (`L08`, 48 records, €24.0M)
- **Statistics:**
  - The framework of Feb 2021 (id 77631, **€2,654,591.63**) was followed by 16 call-offs worth **€3,960,598 (149 % of the framework value)** up to Nov 2024. They include id 122717 (€885,111), id 91487 (€499,164) and id 167357 (€411,540).
  - The 2019 framework (€2.60M) had €2.32M of call-offs.
  - 42 records, almost all "Abruf RV" call-offs, are published as "Direktvergabe"; 27 of them are above the ceiling.
  - Record 164046 shows **€41,153,985**, a decimal error later "BERICHTIGT" to €411,539.85 (id 167357).
- **Innocent explanations:** the framework may permit volume variation; the "Direktvergabe" label may be a coding habit for call-offs.
- **What to check:** whether the framework ceiling was exceeded.

**9 · Währinger Gürtel 97 GmbH & Co KG (WKO Campus Wien): same-day splits and "Mängelbehebung" paid to the builder** (`L09`, 12 records, €2.66M)
- **Records:**
  - On **21 Oct 2022, 8 direct awards** went to ARGE Währinger Gürtel 97 Böhm-Pittel Brausewetter for "Sanierung/Mängelbehebung …" (ids 255065–255332), totalling €2.36M. Five are above the ceiling, e.g. €843,312 for radiators.
  - Further awards: "Zusatzauftrag 3" (€1.45M, id 255406) and "Zusatzauftrag Totalunternehmer" (id 255402).
  - **Kahmann-Frilla: 4 direct awards for the identical title** "Errichtung eines neuen Leitsystems am WKO-Campus für die Bauteile A/B/C" on 14–15 Mar 2023 (ids 255277, 255036, 255042, 255223; €299,725). Each is under €80k; together they are three times the €100k ceiling.
- **Innocent explanations:** separate building parts or sub-trades; defect works that fall outside warranty; owner-requested changes.
- **Red flag:** paying the original general contractor for "defect remedy" outside the warranty, and splitting by building part.

**10 · Wildbach- und Lawinenverbauung (WLV): same-day multi-award to one supplier** (`L10`, 10 records, €0.80M)
- **Records:**
  - Würth-Hochenburger: 5 direct awards on 15 Nov 2022 for construction or reinforcing steel (ids 137104–137110: 4× €79,500 + €63,600 = €381,600).
  - Friedl Seer (WLV Pongau): 5 awards on 30 Oct 2020 for excavators, lorries and rock (ids 68017–68148: €416,000, including 3× €94,000).
- **Innocent explanation:** separate torrent-control sites with separate budgets. The Kleinlosregelung (small-lot rule) may also apply if the lots belong to one procedure.

**11 · Universität Innsbruck ↔ EAE Stöckl** (`L11`, 35 records, €5.1M)
- **Records:** 3 direct awards on 18 Dec 2019 for "Überprüfung der elektrotechnischen Anlagen …" split by building group (ids 43355, 43357, 43360: €99,380 / €97,319 / €99,209 = €295,908).
- **Statistics:** the university's single-bid rate is 80.8 % vs 67.5 % expected (z = 3.1).
- **Innocent explanation:** periodic statutory inspection contracts organised per building.

**12 · ÖBB-Produktion GmbH ↔ F. Leitner Mineralöle: diesel bought by direct award** (`L12`, 26 records, €3.80M)
- **Records:** 26 direct awards for "Dieselkraftstoff (EN 590)" from 16 Feb 2022 to 1 Mar 2023. 17 are above the ceiling, median €108k.
- **Statistics:** in `05b` there are 8 near-identical awards of €84–98k. The yearly total is far above the sector EU threshold (€431k).
- **Innocent explanation:** price volatility and supply security during the 2022 energy crisis; the sector rules allow exceptions for commodity purchases.
- **What to check:** why no framework was set up after the first months.

**13 · ÖBB-Infrastruktur: orders tightly under €100k to Swietelsky and STRABAG** (`L13`, 12 records, €1.10M)
- **Records:**
  - Swietelsky: 6 orders between 11 Apr and 6 May 2019. Four are €98,732–99,969, signed in pairs on 25 Apr and 6 May (ids 36969, 39074, 35990, 36825, 34746, 38413).
  - STRABAG Bahnbau (Oberbau): **5 hires of two-way (road-rail) excavators all signed on 17 May 2024**, each €96,854–99,370, €491,329 in total (ids 192388, 192392, 192394, 192404, 192408). A 6th, from another STRABAG division, followed on 4 Jul 2024 at €76,049.
- **Innocent explanation:** work tied to separate track-possession windows and locations. ÖBB-Infrastruktur is a sector authority, but the ceiling still appears to drive the order size.

### C. Large or recurring direct awards with weak competition

**14 · ÖBB-Personenverkehr ↔ Worldline** (`L14`, 13 records, €42.7M)
- **Records:**
  - 12 "Direktvergabe" records under a **single purchase order 4350788144** (card acquiring fees), €23.7M from 2022 to 2025. 11 are above the ceiling, e.g. €5.47M (id 219293) and €5.59M (id 261044).
  - Plus a €19.0M "Nachabbildung Payment Service Provider & Acquiring" (id 251280, Sep 2025). Nachabbildung means a retroactive mapping of an existing contract.
- **Innocent explanation:** transaction-volume-based fees under an older competed contract, re-reported per period.
- **What to check:** whether the underlying contract was ever tendered and is still within its term.

**15 · Österreich Werbung ↔ Vizeum Deutschland / dentsu X: media buying** (`L15`, 89 records, €22.5M)
- **Statistics:** 89 non-competitive awards between Dec 2019 and Oct 2022 (Vizeum: 71 awards, €17.8M, all single-supplier). 38 are above the ceiling, mostly COVID "Restart" campaigns.
- **Innocent explanations:**
  - Buying media time and space is partly exempt.
  - The agency may have been chosen in an earlier competitive procedure, with each flight booked separately.

**16 · VERBUND group: rotating media agencies, all by direct award** (`L16`, 296 records, €71.9M)
- **Records:**
  - dentsu X / dentsu Media: 175 awards, €32.0M.
  - Vizeum Austria: 72 awards, €23.8M.
  - Stargate Group: 11 awards, €9.2M from Jul 2025.
  - IPG Mediabrands: 27 awards, €5.1M from Feb 2026.
- About 200 of them are above the ceiling. Expected counts per pair are below 0.5, with p < 10⁻¹⁹.
- **Innocent explanations:** utility status; exempt media purchases; a periodic agency pitch that is not visible in this dataset.

**17 · Wirtschaftskammer Österreich ↔ Havas Media** (`L17`, 9 records, €2.65M, 2025)
- **Records:** 9 non-competitive "Medienkooperation" awards, 7 of them above the ceiling (e.g. €265,441, €244,765, €282,837).
- **Innocent explanation:** media partnerships (advertorials) may be exempt as purchases of media time and space.

**18 · Flughafen Wien AG: direct awards far above any ceiling** (`L18`, 27 records, €123.3M)
- **Records:**
  - Metallica Stahl- und Fassadentechnik, "OBJ 420 Dreherei Fassadenerneuerung", **€97,712,250** as a direct award (id 209261; 977× the ceiling). This is possibly a decimal error for €977,122.50, which would still be a direct award at nearly 10× the ceiling.
  - Smiths Detection CT scanners for cabin-baggage screening, €13.73M (id 272842).
  - OMV fuel 2025–2028, €5.16M (id 265485).
- **Innocent explanations:** sector authority; security equipment certified by only one vendor; possibly a mislabelled procedure type.

**19 · Rail Cargo Austria: XXXLutz vouchers and the Innofreight surge** (`L19`, 21 records, €28.2M)
- **Records:**
  - €6.56M direct award to XXXLutz KG for furniture vouchers resold to staff (id 134478, Dec 2022).
  - Innofreight Austria: **13 negotiated awards without notice in 2025, €18.3M**, against an average of €0.78M in 2023–24 (23×). Six of them were signed on **11 Aug 2025** (ids 247726–248033, €15.8M) for wagons and containers.
- **Innocent explanations:**
  - Purchases for resale are exempt.
  - Innofreight's container-wagon systems are patented, which justifies a single-source procedure on technical grounds (§ 37 BVergG).

### D. Authorities with abnormal single-bidder rates (competitive procedures only, call-offs removed)

The national single-bid rate in these procedures is 46.4 %. The expected rate for each authority is adjusted for its CPV × type × procedure × year × value-band mix.

**20 · ASFINAG (Autobahnen- und Schnellstraßen-Finanzierungs-AG)** (`L20`, 314 single-bid works records, €211.6M)
- **Statistics:**
  - Overall: 2,307/4,790 = **48.2 % vs 38.3 % expected** (O/E 1.26, z = 14.0, q = 5×10⁻²⁴), €957M awarded with a single bid.
  - Strongest in works (CPV 45): 21.3 % vs 8.6 % expected (n = 1,470).
  - In IT, A1 Telekom won 133 of 133 with one bid, and Bechtle, ACP and Softcom were also 100 % single-bid.
- **Innocent explanations:**
  - Night-time and closure-window works and specialised tunnel equipment limit the pool of bidders.
  - IT single bids are probably untagged mini-competitions within frameworks.

**21 · ASFINAG ↔ VITRONIC (section-control and enforcement systems): exclusive supplier and identical prices** (`L21`, 93 records, €45.5M)
- **Records:**
  - All 93 awards come from ASFINAG, and 86 of them had a single bid.
  - Supplier spend jumped to €27.4M in 2021 from a prior average of €0.16M (167×).
  - The same price, **€743,519.16**, appears 3 times for "Neubeschaffung 2 mob. SC Anlagen" (ids 260413, 261398, 274560).
- **Innocent explanation:** proprietary, type-approved enforcement technology (vendor lock-in); identical unit prices are expected for repeat purchases.
- **What to check:** whether lock-in was considered before the 2021 roll-out.

**22 · ASFINAG Service GmbH and ASFINAG Alpenstraßen GmbH** (`L22`, 490 records, €78.3M)
- **Statistics:**
  - ASFINAG Service: 351/497 = **70.6 % vs 51.3 % expected** (z = 8.6, q = 9×10⁻⁷).
  - Alpenstraßen: 74.3 % vs 55.3 % (z = 5.2).
  - Recurrent sole bidders: Obermayr Holzkonstruktionen (34 of 34 single-bid, €8.2M), Brantner (44 of 44, €4.4M), and road-marking consortia (ARGE Bodenmarkierung, several lots).
- **Innocent explanation:** regional maintenance lots with a small local supplier base.
- **What to check:** whether the regional lots were cut in a way that limits who can bid.

**23 · TINETZ (Tiroler Netze, for TIWAG)** (`L23`, 57 records, €14.4M)
- **Statistics:** 57/174 = **32.8 % vs 16.7 % expected** (O/E 1.97, z = 5.7, q = 2×10⁻⁴). Recurring sole bidders include Hans Hauser (8/8), RBS Rohrbau (12/12) and Hitthaller+Trixl (9/9). KONČAR won 3 transformer lots worth €5.1M, each with one bid.
- **Innocent explanation:** Alpine grid works with very local contractor markets; specialist transformers.

### E. Other threshold bunching

**24 · Wiener Gesundheitsverbund (WIGEV)** (`L24`, 46 records, €4.74M)
- **Statistics:** 46 vs 41 (53 % vs 31 %, q = 5×10⁻⁴). The pattern runs across medical-device vendors, e.g. Olympus 3× ~€99.7k, Philips 3× ~€98.4k, Siemens Healthineers, Abbott.
- **Innocent explanation:** department-level purchases of individual devices within delegated budgets.
- **What to check:** whether like devices were aggregated.

**25 · Federal Ministry of Defence (Republik Österreich, vertr. durch BMLV)** (`L25`, 125 records, €12.3M)
- **Statistics:** 124 vs 193 (39 % vs 31 %, q = 0.02), with 63 awards in €99,000–99,999. Repeat sub-ceiling suppliers include Goldeck (4), TMH Trading (5 across name variants) and Joanneum Research (3).
- **Innocent explanation:** many small, separate equipment buys; defence exemptions under BVergGVS.

**26 · BMLV Direktion 7 – Infrastruktur: bunching plus very large "direct awards"** (`L26`, 71 records, €30.0M)
- **Statistics:** bunching of 38 vs 40 (q = 0.013).
- **Records:**
  - **CADMETALL €9,991,600** for "Bürosanierung, Schlosserarbeiten" (id 131892). This is either a direct award of about 100× the ceiling, or a decimal error of €99,916, which would itself sit just under the ceiling.
  - Pittel+Brausewetter "Zusatz-Nachtrag" €5.61M as a direct award (id 154938).
- **Innocent explanations:** decimal errors; change orders on contracts that were competed earlier.

### F. Exclusive suppliers and growth

**27 · ÖBB-Infrastruktur ↔ Sprecher Automation, and ARGE Verkehrslenkzentrale (VLZ)** (`L27`, 134 records, €133.9M)
- **Records:**
  - Sprecher Automation: 122 awards (€86.8M) across its three name variants, almost all from ÖBB-Infrastruktur. In 2023 it received 8 non-competitive awards worth €8.0M, against €0.25M a year before (32×).
  - ARGE VLZ: 11 awards (€46.7M), **all without competition**, all from ÖBB-Infrastruktur.
- **Innocent explanation:** proprietary interlocking and telecontrol systems that only the original installer can extend.

**28 · Albertina: art transport and IT by direct award above the ceiling** (`L28`, 51 records, €15.9M)
- **Records:** 51 direct awards at or above the ceiling. Kunsttrans (10, €3.24M) and hs art service (3 in this file; 11 across name variants, €3.9M) are the main suppliers. Others: TGW "Modernisierung Hochregallager" €890k (id 152779); Navision → Business Central upgrade €752k (id 186060).
- **Innocent explanations:** lenders of artworks often require their designated fine-art shipper; system-owner upgrades.

**29 · COVID-19 PPE: Hygiene Austria and Dach Medical Group** (`L29`, 25 records, €59.9M)
- **Records:**
  - WIGEV bought "Medizinische Schutzausrüstung" from **Hygiene Austria LP GmbH for €42.4M** by negotiated procedure without notice (id 61384, Jul 2020).
  - Hygiene Austria also supplied Land NÖ, BMBWF, KABEG, ÖGK, ÖBB-BCC and WKNÖ, and was part of a consortium with Dach Medical for Land NÖ (id 70754, €836k).
  - Dach Medical Group: 12 awards without notice from OÖ Gesundheitsholding in 8 weeks (Mar–May 2020, €13.96M, e.g. FFP3 masks €3.71M, id 57580).
- **Innocent explanation:** extreme urgency is a legal ground (§ 35 (1) Z 4 BVergG).
- **Why it still matters:** in 2021 Hygiene Austria was publicly reported to be under investigation over the origin of its masks. Contract performance and the quality and origin of what was delivered are therefore worth checking. Verify current case status from primary sources before citing it.

### G. Waste in contract modifications

**30 · Contract modifications: Tirol Kliniken (Frauen-Kopf-Klinik) and Wiener Linien U2/U5** (`L30`, 88 records)
- **Tirol Kliniken:** for the three planning contracts on the FKF top-up storey (ids 281674–281676), the cost basis rose from **€39.9M to €75.99M (+90 %)**. The stated reasons also say the phase-II planner was chosen "im Wesentlichen aufgrund der konkreten Erfahrungen bei Bauabschnitt I", i.e. mainly because of its experience in phase I.
- **Wiener Linien U2/22–U5/2:** repeated modifications. One adds **€176M** for "unbekannte antike Kanäle" (unknown ancient sewers) and extra bracing (id 141345). Another cites "politischer Einflussnahme des Bezirksvorstehers": 6 trees transplanted instead of felled (id 106680).
- **Caveat:** the meaning of "wert zusätzliche Leistung" varies between filers; sometimes it is the new total rather than the increment. Read the full notices.
- **Innocent explanations:** unforeseeable ground conditions (§ 365 (3) Z 4–6 BVergG); scope changes.

---

## 4. Systemic data-quality findings

These distort any naive analysis and deserve a separate report to the data owner.

- **Decimal errors and placeholders:**
  - AMS NÖ €7,232,994 to a natural person (actually €72k).
  - AK Wien €41.15M (actually €411k).
  - Values such as 9,999,999,999.99 and purchase-order numbers entered as amounts (e.g. OMV "Coiled Tubing" €4.51bn = PO 4510033009).
- **Concessions with implausible values:** tobacco-shop concessions (Monopolverwaltung) valued at €2.66bn (id 229100) and €859M (id 271125).
- **Framework maxima copied to every lot or supplier:** for example, all 10 suppliers on the Spittal school renovation show €13,346,969.31. Summing per supplier inflates totals.
- **Call-offs are labelled as direct or open procedures, and their "number of offers" is usually 1.** Untagged call-offs therefore inflate single-bidder rates, as seen at BRZ, BMI and MA 15.
- **One legal ID (GLN) covers several contracting offices,** for example AMS with all its regional offices.

## 5. Files

```
procurement_analysis/
├── README.md                 this report
├── scripts/run.sh <csv>      reproduces everything (pandas, duckdb, scipy, rapidfuzz)
├── scripts/load.py           CSV → DuckDB
├── scripts/clean.py          normalisation, entity keys, quality flags
├── scripts/thresholds.sql    national + EU threshold tables by date
├── scripts/analysis.py       screens 01–09
├── scripts/growth2.py        refined growth screen (07b)
├── scripts/similar.py        fuzzy near-identical direct awards (05b)
├── scripts/leads.py          the 30 leads: SQL predicates → leads/LNN_*.csv
├── out/                      full screen outputs (ranked candidate lists beyond the top 30)
└── leads/                    underlying records per lead + _summary.csv
```

To query interactively after `run.sh`:

```python
import duckdb; con = duckdb.connect('kd.duckdb'); con.execute(open('scripts/thresholds.sql').read())
con.sql("SELECT * FROM awards_t WHERE ag_name='Arbeitsmarktservice Wien' AND proc='Direktvergabe' AND wert BETWEEN 0.95*dv_thr AND dv_thr-0.01")
```
