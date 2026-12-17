"""Red-flag analytics on Austrian procurement Kerndaten. Run after clean.py. Writes CSVs to out/."""
import duckdb, numpy as np, pandas as pd
from scipy import stats
con = duckdb.connect('kd.duckdb'); con.execute(open(__import__('os').path.join(__import__('os').path.dirname(__file__),'thresholds.sql')).read())
Q = lambda s: con.execute(s).df()
def bh(p):  # Benjamini-Hochberg q-values
    p = np.asarray(p); n=len(p); o=np.argsort(p); q=np.empty(n); r=p[o]*n/np.arange(1,n+1)
    q[o]=np.minimum.accumulate(r[::-1])[::-1].clip(max=1); return q

# Valid-amount filter: drop placeholder values (e.g. 9,999,999,999.99, PO numbers in value field)
con.execute("""CREATE OR REPLACE VIEW av AS SELECT * FROM awards_t WHERE wert > 0 AND wert < 3e9
  AND NOT regexp_matches(printf('%.0f', wert), '^9{6,}') AND NOT sup_junk AND NOT is_dup AND NOT is_decimal_err""")
# genuine direct awards = labelled Direktvergabe and not a framework call-off
con.execute("CREATE OR REPLACE VIEW avd AS SELECT * FROM av WHERE NOT (is_calloff AND proc='Direktvergabe')")

# ---- 1. Threshold bunching per authority (direct awards, all regimes) -------------------
# just-below window = [0.95T, T); comparison window = [0.75T, 0.95T) (4x width).
# Under a smooth density, below-window ~ 0.25 * comparison-window counts (slightly less, density falls).
# Use global national ratio as null instead (conservative: national data is itself bunched).
b = Q("""SELECT ag_id, count(*) FILTER (wert >= 0.95*dv_thr AND wert < dv_thr) n_below,
  count(*) FILTER (wert >= 0.75*dv_thr AND wert < 0.95*dv_thr) n_comp,
  count(*) FILTER (wert >= dv_thr AND wert < 1.10*dv_thr) n_above,
  sum(wert) FILTER (wert >= 0.95*dv_thr AND wert < dv_thr) eur_below
  FROM avd WHERE proc='Direktvergabe' GROUP BY 1""")
g = b[['n_below','n_comp']].sum(); p0 = g.n_below/(g.n_below+g.n_comp)
b['tot']=b.n_below+b.n_comp; b=b[b.tot>=15].copy()
b['share_below']=b.n_below/b.tot; b['national_share']=p0
b['p']=stats.binom.sf(b.n_below-1, b.tot, p0); b['q']=bh(b.p)
b=b.merge(Q("select * from ag_names"),on='ag_id').sort_values('p')
b.to_csv('out/01_threshold_bunching_by_authority.csv',index=False)
print('national share just-below among 75-100%:',round(p0,3))

# EU-threshold bunching for USB-declared non-works supplies/services and works (by authority)
e = Q("""SELECT ag_id,
  count(*) FILTER (osb_usb='USB' AND auftragsart<>'Bauauftrag' AND wert>=0.9*eu_sub AND wert<eu_sub) ls_below,
  count(*) FILTER (auftragsart<>'Bauauftrag' AND wert>=0.6*eu_sub AND wert<0.9*eu_sub) ls_comp,
  count(*) FILTER (auftragsart='Bauauftrag' AND wert>=0.9*eu_works AND wert<eu_works) w_below,
  count(*) FILTER (auftragsart='Bauauftrag' AND wert>=0.6*eu_works AND wert<0.9*eu_works) w_comp
  FROM av GROUP BY 1""")
e.to_csv('out/01b_eu_threshold_by_authority.csv',index=False)

# ---- 2. Repeated direct awards: authority x supplier pairs ------------------------------
dv = "proc IN ('Direktvergabe','Direktvergabe mit vorheriger Bekanntmachung','Verhandlungsverfahren ohne vorherige Bekanntmachung')"
pr = Q(f"""WITH x AS (SELECT * FROM avd WHERE {dv}),
 ag AS (SELECT ag_id, count(*) ag_n FROM x GROUP BY 1),
 su AS (SELECT sup_id, count(*) su_n FROM x GROUP BY 1),
 tot AS (SELECT count(*) ntot FROM x)
 SELECT x.ag_id, x.sup_id, count(*) n, sum(wert) eur, min(d) first_d, max(d) last_d,
   count(*) FILTER (proc='Direktvergabe') n_dv, sum(wert) FILTER (proc='Direktvergabe') eur_dv,
   count(DISTINCT cpv8) n_cpv, any_value(ag_n) ag_n, any_value(su_n) su_n, any_value(ntot) ntot,
   list(id ORDER BY d) ids
 FROM x JOIN ag USING(ag_id) JOIN su USING(sup_id), tot GROUP BY 1,2 HAVING count(*)>=5""")
pr['expected']=pr.ag_n*pr.su_n/pr.ntot
pr['p']=stats.poisson.sf(pr.n-1, pr.expected); pr['share_of_ag_noncomp']=pr.n/pr.ag_n
# total awards the supplier got from that AG through ANY procedure
allp = Q("SELECT ag_id, sup_id, count(*) n_all, sum(wert) eur_all FROM av GROUP BY 1,2")
pr=pr.merge(allp,on=['ag_id','sup_id']).merge(Q("select * from ag_names"),on='ag_id').merge(Q("select * from sup_names"),on='sup_id')
pr['noncomp_share']=pr.n/pr.n_all
pr.sort_values('eur',ascending=False).to_csv('out/02_repeat_noncompetitive_pairs.csv',index=False)

# ---- 3. Contract splitting --------------------------------------------------------------
# same authority (exact name = same office) + same supplier + same CPV 5-digit group, contracts each
# below the applicable DV threshold, signed within 60 days; cluster sum exceeds the threshold.
sp = Q("""WITH x AS (SELECT id, ag_name, ag_id, sup_id, left(cpv8,5) cpv5, d, wert, dv_thr, titel, proc
   FROM avd WHERE wert < dv_thr AND cpv8 IS NOT NULL AND NOT is_calloff),
 s AS (SELECT *, CASE WHEN d - lag(d) OVER w > 60 OR lag(d) OVER w IS NULL THEN 1 ELSE 0 END newc
   FROM x WINDOW w AS (PARTITION BY ag_name, sup_id, cpv5 ORDER BY d, id)),
 c AS (SELECT *, sum(newc) OVER (PARTITION BY ag_name, sup_id, cpv5 ORDER BY d, id) cl FROM s)
 SELECT ag_name, any_value(ag_id) ag_id, sup_id, cpv5, cl, count(*) n, sum(wert) eur, max(dv_thr) thr,
   min(d) d0, max(d) d1, max(d)-min(d) span_days, count(*) FILTER (proc='Direktvergabe') n_dv,
   list(id ORDER BY d) ids, list(round(wert) ORDER BY d) amounts, list(titel ORDER BY d)[1:4] titles
 FROM c GROUP BY ag_name, sup_id, cpv5, cl HAVING count(*)>=2 AND sum(wert) > max(dv_thr)""")
sp['ratio']=sp.eur/sp.thr
sp=sp.merge(Q("select * from sup_names"),on='sup_id')
sp.sort_values(['n_dv','eur'],ascending=False).to_csv('out/03_splitting_clusters.csv',index=False)

# ---- 4. Supplier exclusive to one authority ---------------------------------------------
ex = Q(f"""SELECT sup_id, count(*) n, count(DISTINCT ag_id) n_ag, any_value(ag_id) ag_id, sum(wert) eur,
  count(*) FILTER ({dv}) n_noncomp, sum(wert) FILTER ({dv}) eur_noncomp, min(d) first_d, max(d) last_d,
  avg(n_bids) FILTER (n_bids>0) avg_bids, count(DISTINCT year(d)) n_years
  FROM av GROUP BY 1 HAVING count(DISTINCT ag_id)=1 AND count(*)>=5""")
ex=ex.merge(Q("select * from ag_names"),on='ag_id').merge(Q("select * from sup_names"),on='sup_id')
ex.sort_values('eur_noncomp',ascending=False).to_csv('out/04_exclusive_suppliers.csv',index=False)

# ---- 5. Duplicate / near-identical amounts & descriptions -------------------------------
du = Q("""SELECT wert, count(*) n, count(DISTINCT ag_id) n_ag, count(DISTINCT sup_id) n_sup,
  list(id) ids, list(DISTINCT ag_name)[1:3] ags, list(DISTINCT sup_name)[1:3] sups, list(DISTINCT titel)[1:3] titles,
  min(d) d0, max(d) d1
  FROM av WHERE wert >= 20000 AND wert <> round(wert, -3) AND wert <> round(wert,-2) GROUP BY 1 HAVING count(*)>=2""")
du.sort_values(['n','wert'],ascending=False).to_csv('out/05_identical_nonround_amounts.csv',index=False)

# ---- 6. Single-bidder rate vs peers ------------------------------------------------------
comp = "proc IN ('offenes Verfahren','nicht offenes Verfahren mit vorheriger Bekanntmachung','Verhandlungsverfahren mit vorheriger Bekanntmachung')"
con.execute(f"""CREATE OR REPLACE TABLE sb AS SELECT ag_id, id, wert, (n_bids=1)::INT single,
  coalesce(cpv2,'xx')||'|'||auftragsart||'|'||proc||'|'||year(d)||'|'||(CASE WHEN wert<eu_sub THEN 'lo' WHEN wert<eu_works THEN 'mid' ELSE 'hi' END) cell
  FROM av WHERE {comp} AND n_bids >= 1 AND NOT is_calloff""")
con.execute("CREATE OR REPLACE TABLE sb2 AS SELECT sb.*, (sum(single) OVER (PARTITION BY cell) - single) / nullif(count(*) OVER (PARTITION BY cell)-1,0) exp_rate FROM sb")
s6 = Q("""SELECT ag_id, count(*) n, sum(single) obs, sum(coalesce(exp_rate,0)) exp, sum(wert) FILTER (single=1) eur_single, sum(wert) eur
  FROM sb2 GROUP BY 1 HAVING count(*)>=30""")
s6['rate']=s6.obs/s6.n; s6['exp_rate']=s6.exp/s6.n; s6['oe']=s6.obs/s6.exp
s6['p']=stats.poisson.sf(s6.obs-1, s6.exp); s6['q']=bh(s6.p)
s6['z']=(s6.obs-s6.exp)/np.sqrt(s6.exp*(1-s6.exp_rate))
s6=s6.merge(Q("select * from ag_names"),on='ag_id').sort_values('p')
s6.to_csv('out/06_single_bidder_by_authority.csv',index=False)
print('national single-bid rate (competitive):', Q("select avg(single) from sb").iloc[0,0])

# ---- 7. Sudden supplier growth ------------------------------------------------------------
yr = Q(f"""SELECT sup_id, year(d) y, sum(wert) eur, count(*) n, count(*) FILTER ({dv}) n_nc, sum(wert) FILTER ({dv}) eur_nc,
  count(DISTINCT ag_id) n_ag FROM av WHERE year(d) BETWEEN 2019 AND 2026 GROUP BY 1,2""")
piv = yr.pivot(index='sup_id',columns='y',values='eur').fillna(0)
rows=[]
for y in range(2021,2027):
    prev = piv[[y-1,y-2]].mean(axis=1); cur=piv[y]
    m = (cur>=3e6) & (cur >= 10*prev.clip(lower=1e5))
    for s in piv.index[m]:
        r=yr[(yr.sup_id==s)&(yr.y==y)].iloc[0]
        rows.append(dict(sup_id=s, year=y, eur_year=cur[s], eur_prev2_avg=prev[s], growth=cur[s]/max(prev[s],1e5),
            n=r.n, n_noncomp=r.n_nc, eur_noncomp=r.eur_nc, n_ag=r.n_ag, first_year=int(piv.loc[s][piv.loc[s]>0].index.min())))
g7=pd.DataFrame(rows).merge(Q("select * from sup_names"),on='sup_id')
g7['noncomp_share_eur']=g7.eur_noncomp.fillna(0)/g7.eur_year
g7.sort_values('eur_noncomp',ascending=False).to_csv('out/07_supplier_growth.csv',index=False)

# ---- 8. Contract modifications (value increases) ------------------------------------------
md = Q("""SELECT *, wert_zus/nullif(wert_vor,0) incr FROM mods WHERE wert_vor>0 AND wert_zus>0 AND wert_vor<3e9""")
md.sort_values('wert_zus',ascending=False).to_csv('out/08_contract_modifications.csv',index=False)

# ---- 9. Direct awards above the applicable ceiling -----------------------------------------
over = Q("""SELECT id, d, ag_name, ag_id, sup_name, sup_id, auftragsart, titel, wert, dv_thr, wert/dv_thr ratio, cpv_full
  FROM avd WHERE proc='Direktvergabe' AND wert >= 1.0*dv_thr ORDER BY wert DESC""")
over.to_csv('out/09_direct_awards_above_ceiling.csv',index=False)
print('done')
