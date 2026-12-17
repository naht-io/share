"""Extract the underlying records for each ranked lead. Run after clean.py.
Each lead = a SQL predicate over view `L` (cleaned awards + applicable thresholds + quality flags).
Writes leads/LNN_<slug>.csv and leads/_summary.csv."""
import duckdb, os, pandas as pd
con = duckdb.connect('kd.duckdb'); con.execute(open(__import__('os').path.join(__import__('os').path.dirname(__file__),'thresholds.sql')).read())
con.execute("""CREATE OR REPLACE VIEW L AS SELECT id, d, ag_name, sup_name, proc, auftragsart, cpv_full, titel, beschreibung, wert,
  dv_thr, round(wert/dv_thr,3) wert_to_dv_thr, n_bids, osb_usb, is_calloff, is_dup, is_decimal_err, is_correction
  FROM awards_t WHERE NOT is_dup""")
DV = "proc='Direktvergabe'"
NC = "proc IN ('Direktvergabe','Direktvergabe mit vorheriger Bekanntmachung','Verhandlungsverfahren ohne vorherige Bekanntmachung','nicht offenes Verfahren ohne vorherige Bekanntmachung')"
AMSW = "ag_name='Arbeitsmarktservice Wien'"
LEADS = [
 ("01","ams_wien_threshold_bunching", f"{AMSW} AND {DV} AND wert>=0.95*dv_thr AND wert<dv_thr"),
 ("02","ams_wien_zib_training", f"{AMSW} AND regexp_matches(sup_name,'(?i)zib training')"),
 ("03","ams_wien_murad", f"{AMSW} AND regexp_matches(sup_name,'(?i)murad')"),
 ("04","ams_wien_ipcenter_consortia", f"{AMSW} AND regexp_matches(sup_name,'(?i)ipcenter')"),
 ("05","ams_burgenland_bfi_and_above_ceiling", "ag_name='Arbeitsmarktservice Burgenland' AND ((regexp_matches(sup_name,'(?i)(berufsf.rderungsinstitut|bfi)') AND regexp_matches(sup_name,'(?i)burgenland') AND " + NC + ") OR (proc='Direktvergabe' AND wert>=dv_thr AND NOT is_decimal_err))"),
 ("06","ams_noe_bunching_grassberger", "ag_name='Arbeitsmarktservice Niederösterreich' AND proc='Direktvergabe' AND ((wert>=0.95*dv_thr AND wert<dv_thr) OR sup_name ILIKE 'Grassberger%')"),
 ("07","ams_kaernten", "ag_name='Arbeitsmarktservice Kärnten' AND ((proc='Direktvergabe' AND wert>=0.75*dv_thr AND wert<dv_thr) OR regexp_matches(sup_name,'(?i)wifi k.rnten'))"),
 ("08","ak_wien_csernohorszky", "regexp_matches(ag_name,'(?i)arbeiter') AND ag_name ILIKE '%Wien%' AND sup_name ILIKE '%Csernohorszky%'"),
 ("09","wko_campus_same_day_splits", "ag_name ILIKE 'Währinger Gürtel 97%' AND (sup_name ILIKE 'Kahmann%' OR sup_name ILIKE 'ARGE Währinger%') AND d BETWEEN '2022-10-01' AND '2023-03-31'"),
 ("10","wlv_same_day_splits", "ag_name ILIKE 'Wildbach%' AND ((sup_name ILIKE 'Würth%' AND d='2022-11-15') OR (sup_name ILIKE 'Friedl Seer%' AND d='2020-10-30'))"),
 ("11","uni_innsbruck_eae_stoeckl", "ag_name='Universität Innsbruck' AND sup_name ILIKE 'EAE St%'"),
 ("12","oebb_produktion_diesel_leitner", "ag_name='ÖBB-Produktion GmbH' AND sup_name ILIKE 'F. Leitner%' AND proc='Direktvergabe'"),
 ("13","oebb_infra_just_below_clusters", "id IN (36969,39074,35990,36825,34746,38413,192388,192392,192394,192404,192408,197858)"),
 ("14","oebb_pv_worldline", "ag_name='ÖBB-Personenverkehr AG' AND sup_name ILIKE '%Worldline%'"),
 ("15","oesterreich_werbung_media", f"ag_name='Verein Österreich Werbung' AND regexp_matches(sup_name,'(?i)vizeum|dentsu') AND {NC}"),
 ("16","verbund_media_agencies", f"ag_name ILIKE 'VERBUND%' AND regexp_matches(sup_name,'(?i)vizeum|dentsu|ipg mediabrands|stargate|mediacom|havas') AND {NC}"),
 ("17","wko_havas_media", f"ag_name='Wirtschaftskammer Österreich' AND sup_name ILIKE 'Havas%' AND {NC}"),
 ("18","flughafen_wien_dv_above_ceiling", f"ag_name='Flughafen Wien AG' AND {DV} AND wert>=dv_thr"),
 ("19","rail_cargo_xxxlutz_innofreight", "ag_name='Rail Cargo Austria AG' AND (sup_name ILIKE 'XXXLutz%' OR sup_name ILIKE 'Innofreight%')"),
 ("20","asfinag_single_bid_works", "ag_name='Autobahnen- und Schnellstraßen-Finanzierungs-Aktiengesellschaft' AND auftragsart='Bauauftrag' AND n_bids=1 AND NOT is_calloff AND proc IN ('offenes Verfahren','nicht offenes Verfahren mit vorheriger Bekanntmachung','Verhandlungsverfahren mit vorheriger Bekanntmachung')"),
 ("21","asfinag_vitronic", "ag_name ILIKE 'Autobahnen- und Schnell%' AND sup_name ILIKE 'VITRONIC%'"),
 ("22","asfinag_service_alpenstrassen_single_bid", "ag_name IN ('ASFINAG Service GmbH','ASFINAG Alpenstraßen GmbH') AND n_bids=1 AND NOT is_calloff AND proc IN ('offenes Verfahren','nicht offenes Verfahren mit vorheriger Bekanntmachung','Verhandlungsverfahren mit vorheriger Bekanntmachung')"),
 ("23","tinetz_single_bid", "ag_name ILIKE 'TIWAG%TINETZ%' AND n_bids=1 AND NOT is_calloff AND proc IN ('offenes Verfahren','nicht offenes Verfahren mit vorheriger Bekanntmachung','Verhandlungsverfahren mit vorheriger Bekanntmachung')"),
 ("24","wigev_threshold_bunching", "ag_name='Stadt Wien - Wiener Gesundheitsverbund' AND proc='Direktvergabe' AND wert>=0.95*dv_thr AND wert<dv_thr AND NOT is_calloff"),
 ("25","bmlv_threshold_bunching", "ag_name='REPUBLIK ÖSTERREICH vertreten durch die Bundesministerin für Landesverteidigung' AND proc='Direktvergabe' AND wert>=0.95*dv_thr AND wert<dv_thr AND NOT is_calloff"),
 ("26","bmlv_direktion7", "ag_name IN ('Direktion 7 – Infrastruktur','BMLV/Direktion 7 - Infrastruktur') AND proc='Direktvergabe' AND (wert>=0.95*dv_thr) AND NOT is_calloff"),
 ("27","oebb_infra_sprecher_arge_vlz", "ag_name LIKE 'ÖBB-Infrastruktur%' AND (sup_name ILIKE 'Sprecher Automation%' OR sup_name ILIKE 'ARGE Verkehrslenkzentrale%')"),
 ("28","albertina_direct_awards", f"ag_name='Albertina' AND {DV} AND wert>=dv_thr"),
 ("29","covid_ppe_dach_hygiene_austria", "(sup_name ILIKE 'Dach Medical%' AND d<'2021-06-01') OR sup_name ILIKE '%Hygiene Austria%'"),
]
os.makedirs('leads', exist_ok=True); summ=[]
for num, slug, where in LEADS:
    df = con.execute(f"SELECT * FROM L WHERE {where} ORDER BY d, id").df()
    df.to_csv(f'leads/L{num}_{slug}.csv', index=False)
    ok = df[~df.is_decimal_err]
    summ.append(dict(lead=num, slug=slug, n_records=len(df), eur_total=round(ok.wert.sum(),2),
       n_direct=int((df.proc=='Direktvergabe').sum()), first=df.d.min(), last=df.d.max(), sql_where=where))
# Lead 30: contract modifications (separate table)
m = con.execute("""SELECT * FROM mods WHERE (ag_name ILIKE 'Tirol Kliniken%' AND titel ILIKE '%Frauen-Kopf%')
   OR (ag_name ILIKE 'WIENER LINIEN%' AND titel ILIKE '%U2/22%') ORDER BY pubdate""").df()
m.to_csv('leads/L30_contract_modifications.csv', index=False)
summ.append(dict(lead='30', slug='contract_modifications', n_records=len(m), eur_total=None, n_direct=None,
     first=m.pubdate.min(), last=m.pubdate.max(), sql_where='mods: Tirol Kliniken FKF / Wiener Linien U2/22'))
s=pd.DataFrame(summ); s.to_csv('leads/_summary.csv', index=False)
pd.set_option('display.width',200); print(s.drop(columns='sql_where').to_string())
