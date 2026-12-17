"""Build cleaned analysis tables from the raw Kerndaten dump."""
import duckdb, re, unicodedata, pandas as pd
con = duckdb.connect('kd.duckdb')

LEGAL = r'\b(gesellschaft mit beschrankter haftung|gesellschaft m\.?b\.?h\.?|ges\.?m\.?b\.?h\.?|gesmbh|gmbh|ag|aktiengesellschaft|kg|og|e\.?u\.?|co\.?|und|& co|mbh|ltd|llc|sa|srl|spa|bv|nv|zentrale|firmenhauptsitz|zweigniederlassung|znl|niederlassung)\b'
def norm(s):
    if s is None: return ''
    s = unicodedata.normalize('NFKD', s.lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = s.replace('ß','ss').replace('&',' ').replace('+',' ')
    s = re.sub(r'[^a-z0-9 ]', ' ', s)
    s = re.sub(LEGAL, ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def valid_sz(s):
    s = (s or '').strip().replace(' ', '').lower()
    s = s[2:] if s.startswith('fn') else s
    if re.fullmatch(r'\d{1,6}[a-z]', s): return 'FN' + s.lstrip('0')
    if re.fullmatch(r'9\d{12}', s): return 'GLN' + s
    return None
con.create_function('norm', norm, ['VARCHAR'], 'VARCHAR')
con.create_function('valid_sz', valid_sz, ['VARCHAR'], 'VARCHAR', null_handling='special')

con.execute(r"""
CREATE OR REPLACE TABLE awards AS
SELECT
  id::BIGINT id, art,
  auftragsart, nullif(left(cpv, 8),'') cpv8, left(cpv,2) cpv2, cpv cpv_full,
  titel, beschreibung, auftraggeber ag_name, norm(auftraggeber) ag_norm,
  -- authority = the specific contracting office (normalised name). The legal ID (Stammzahl/GLN) is kept as ag_legal:
  -- it lumps e.g. all AMS regional offices or all Land NÖ departments together.
  'N:'||replace(norm(auftraggeber),' ','') ag_id, coalesce(valid_sz("auftraggeber stammzahl"), 'N:'||norm(auftraggeber)) ag_legal,
  "auftraggeber geschäftszahl" gz,
  lieferant sup_name, replace(norm(lieferant),' ','') sup_norm, valid_sz("lieferant stammzahl") sup_sz,
  "weitere lieferanten" weitere_lief,
  verfahrensart proc,
  try_cast(wert AS DOUBLE) wert,
  try_strptime(nullif("tag vertragsabschluss",''), '%d.%m.%Y')::DATE vdate,
  try_strptime(aktualisiert, '%d.%m.%Y')::DATE pubdate,
  try_cast("anzahl eingegangener angebote" AS INT) n_bids,
  try_cast("anzahl teilnehmer" AS INT) n_part,
  "oberschwellenbereich / unterschwellenbereich" osb_usb,
  try_cast("laufzeit (in tagen)" AS INT) laufzeit
FROM raw WHERE art IN ('KD_8_2_Z1','KD_7_2_Z1');
""")
# best-available contract date
con.execute("""ALTER TABLE awards ADD COLUMN d DATE; UPDATE awards SET d = CASE WHEN vdate BETWEEN DATE '2015-01-01' AND DATE '2026-12-31' THEN vdate ELSE pubdate END;""")
# supplier entity: stammzahl if valid, else map normalised name -> unique stammzahl, else normalised name
con.execute("""
CREATE OR REPLACE TABLE name2sz AS
SELECT sup_norm, any_value(sup_sz) sz FROM awards WHERE sup_sz IS NOT NULL AND sup_norm<>''
GROUP BY 1 HAVING count(DISTINCT sup_sz)=1;
ALTER TABLE awards ADD COLUMN sup_id VARCHAR;
UPDATE awards a SET sup_id = coalesce(a.sup_sz, (SELECT sz FROM name2sz n WHERE n.sup_norm=a.sup_norm), 'N:'||a.sup_norm);
-- flag placeholder / framework-with-multiple-suppliers rows
ALTER TABLE awards ADD COLUMN sup_junk BOOLEAN;
UPDATE awards SET sup_junk = sup_norm='' OR length(sup_norm)<3 OR regexp_matches(sup_norm,'^(x+|na|tbd|keineangabe|nichtvorhanden|diverse|div|mehrere.*|rahmenvereinbarung.*|daessich.*|siehe.*|bietergemeinschaft|unbekannt|anonym.*|dieangabe.*|.*nichtbekanntgegeben.*|.*keinebekanntgabe.*)$');
""")
# canonical display name per supplier & authority
con.execute("""CREATE OR REPLACE TABLE sup_names AS SELECT sup_id, mode(sup_name) sup_label FROM awards GROUP BY 1;
CREATE OR REPLACE TABLE ag_names AS SELECT ag_id, mode(ag_name) ag_label FROM awards GROUP BY 1;""")
# contract modifications
con.execute(r"""
CREATE OR REPLACE TABLE mods AS SELECT id::BIGINT id, titel, beschreibung, auftraggeber ag_name, lieferant sup_name,
  "auftraggeber geschäftszahl" gz, try_cast("wert vor veränderung" AS DOUBLE) wert_vor,
  try_cast("wert zusätzliche leistung" AS DOUBLE) wert_zus, "gründe notwendigkeit" gruende,
  "beschreibung der maßgeblichen gründe" gruende_txt, try_strptime(aktualisiert,'%d.%m.%Y')::DATE pubdate
FROM raw WHERE art='KD_8_2_Z3';""")
print(con.execute("""select count(*), count(wert), count(d), sum(sup_junk::int), count(distinct sup_id), count(distinct ag_id),
 min(d), max(d), sum(wert)/1e9 bn from awards""").df().to_string())

# ---- data-quality flags ------------------------------------------------------------------
con.execute(r"""
ALTER TABLE awards ADD COLUMN is_calloff BOOLEAN;
UPDATE awards SET is_calloff = regexp_matches(lower(coalesce(titel,'')||' '||coalesce(beschreibung,'')),
  '(\babruf|abrufe|\brv\b|rahmenvereinbarung|rahmenvertrag|\bbbg\b|bundesbeschaffung|einzelauftrag aus|call[- ]off|aus der rv|lt\. rv|gem\. rv)');
ALTER TABLE awards ADD COLUMN is_correction BOOLEAN;
UPDATE awards SET is_correction = regexp_matches(lower(coalesce(titel,'')||' '||coalesce(beschreibung,'')), '(berichtigung|korrektur|richtigstellung)');
-- exact republication duplicates: same authority, supplier, value, title -> keep lowest id
ALTER TABLE awards ADD COLUMN is_dup BOOLEAN;
UPDATE awards a SET is_dup = EXISTS (SELECT 1 FROM awards b WHERE b.ag_id=a.ag_id AND b.sup_id=a.sup_id AND b.wert=a.wert
   AND lower(trim(b.titel))=lower(trim(a.titel)) AND b.id < a.id);
-- decimal-shift errors: another record (same authority & supplier, within 180 days) whose value x10/x100/x1000 equals this one
ALTER TABLE awards ADD COLUMN is_decimal_err BOOLEAN;
UPDATE awards a SET is_decimal_err = EXISTS (SELECT 1 FROM awards b WHERE b.ag_id=a.ag_id AND b.sup_id=a.sup_id AND b.id<>a.id
   AND abs(b.d - a.d) <= 180 AND b.wert > 0 AND a.wert <> round(a.wert,-3) AND list_contains([10::BIGINT,100,1000], round(a.wert/b.wert)::BIGINT) AND abs(a.wert/b.wert - round(a.wert/b.wert)) < 0.001*round(a.wert/b.wert));
""")
print(con.execute("select sum(is_calloff::int) calloffs, sum((is_calloff and proc='Direktvergabe')::int) dv_calloffs, sum(is_correction::int) corr, sum(is_dup::int) dups, sum(is_decimal_err::int) dec_err, sum(wert) filter (is_decimal_err)/1e6 dec_err_eur_m from awards").df().to_string())
