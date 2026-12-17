"""Refined sudden-growth screen: many awards, not one framework maximum, predominantly non-competitive."""
import duckdb, pandas as pd
con=duckdb.connect('kd.duckdb'); con.execute(open(__import__('os').path.join(__import__('os').path.dirname(__file__),'thresholds.sql')).read())
dv = "proc IN ('Direktvergabe','Direktvergabe mit vorheriger Bekanntmachung','Verhandlungsverfahren ohne vorherige Bekanntmachung','nicht offenes Verfahren ohne vorherige Bekanntmachung')"
df = con.execute(f"""
WITH base AS (SELECT * FROM awards WHERE wert>0 AND wert<3e8 AND NOT sup_junk AND NOT is_dup AND NOT is_decimal_err
   AND NOT regexp_matches(lower(titel), '(rahmenvereinbarung|rahmenvertrag|basisausschreibung)')),
y AS (SELECT sup_id, year(d) yr, count(*) n, sum(wert) eur, count(*) FILTER ({dv}) n_nc, sum(wert) FILTER ({dv}) eur_nc,
      count(DISTINCT ag_id) n_ag, mode(ag_name) top_ag, max(wert) max_w FROM base WHERE year(d) BETWEEN 2019 AND 2026 GROUP BY 1,2),
w AS (SELECT y.*, coalesce((SELECT sum(eur) FROM y p WHERE p.sup_id=y.sup_id AND p.yr IN (y.yr-1,y.yr-2)),0)/2 prev_avg,
      coalesce((SELECT sum(n) FROM y p WHERE p.sup_id=y.sup_id AND p.yr IN (y.yr-1,y.yr-2)),0) prev_n,
      (SELECT min(yr) FROM y p WHERE p.sup_id=y.sup_id) first_yr FROM y)
SELECT w.*, eur/greatest(prev_avg,50000) growth, eur_nc/eur nc_share, max_w/eur top_share, s.sup_label
FROM w JOIN sup_names s USING(sup_id)
WHERE yr>=2021 AND n>=5 AND eur>=2e6 AND eur >= 5*greatest(prev_avg,50000) AND max_w/eur < 0.6
ORDER BY eur_nc DESC NULLS LAST""").df()
df.to_csv('out/07b_supplier_growth_refined.csv', index=False)
pd.set_option('display.width',280); pd.set_option('display.max_colwidth',45)
print(df.head(30)[['sup_label','yr','n','eur','prev_avg','prev_n','growth','n_nc','eur_nc','nc_share','n_ag','top_ag','first_yr']].to_string())
