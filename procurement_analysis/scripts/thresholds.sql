-- Applicable thresholds by contract date (net EUR). Sources: SchwellenwerteVO 2018-2023, SchwellenwerteVO 2025
-- (BGBl II 167/2025, 22.07.2025-28.02.2026), Vergaberechtsgesetz 2026 (BGBl I 8/2026, from 01.03.2026),
-- EU delegated regulations for each biennium.
CREATE OR REPLACE TABLE dv_thr AS SELECT * FROM (VALUES
 (DATE '2015-01-01', DATE '2025-07-21', 'all', 100000.0),
 (DATE '2025-07-22', DATE '2026-02-28', 'all', 143000.0),
 (DATE '2026-03-01', DATE '2026-12-31', 'Bauauftrag', 200000.0),
 (DATE '2026-03-01', DATE '2026-12-31', 'other', 140000.0)) t(dfrom, dto, typ, thr);
CREATE OR REPLACE TABLE eu_thr AS SELECT * FROM (VALUES
 (2018, 5548000.0, 144000.0, 221000.0, 443000.0),(2019, 5548000.0, 144000.0, 221000.0, 443000.0),
 (2020, 5350000.0, 139000.0, 214000.0, 428000.0),(2021, 5350000.0, 139000.0, 214000.0, 428000.0),
 (2022, 5382000.0, 140000.0, 215000.0, 431000.0),(2023, 5382000.0, 140000.0, 215000.0, 431000.0),
 (2024, 5538000.0, 143000.0, 221000.0, 443000.0),(2025, 5538000.0, 143000.0, 221000.0, 443000.0),
 (2026, 5404000.0, 140000.0, 216000.0, 432000.0)) t(yr, works, central_ls, subcentral_ls, sector_ls);
CREATE OR REPLACE VIEW awards_t AS
SELECT a.*, (SELECT thr FROM dv_thr t WHERE a.d BETWEEN t.dfrom AND t.dto AND (t.typ='all' OR t.typ = CASE WHEN a.auftragsart='Bauauftrag' THEN 'Bauauftrag' ELSE 'other' END)) dv_thr,
 e.works eu_works, e.subcentral_ls eu_sub, e.central_ls eu_cen, e.sector_ls eu_sec
FROM awards a LEFT JOIN eu_thr e ON e.yr = greatest(2018, year(a.d));
