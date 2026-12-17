"""Near-identical direct awards: same authority+supplier, title similarity >=90 (token_set), amount within 10%, >=3 repetitions."""
import duckdb, pandas as pd
from rapidfuzz import fuzz
con=duckdb.connect('kd.duckdb'); con.execute(open(__import__('os').path.join(__import__('os').path.dirname(__file__),'thresholds.sql')).read())
df=con.execute("""SELECT id, d, ag_name, sup_id, sup_name, titel, wert, dv_thr FROM awards_t
  WHERE proc='Direktvergabe' AND NOT is_dup AND NOT sup_junk AND NOT is_calloff AND wert>0 ORDER BY d, id""").df()
out=[]
for (ag,s),g in df.groupby(['ag_name','sup_id']):
    if len(g)<3: continue
    rows=g.to_dict('records'); used=set()
    for i,r in enumerate(rows):
        if r['id'] in used: continue
        grp=[r]
        for r2 in rows[i+1:]:
            if r2['id'] in used: continue
            if fuzz.token_set_ratio(r['titel'] or '', r2['titel'] or '')>=90 and abs(r2['wert']-r['wert'])<=0.10*r['wert']:
                grp.append(r2)
        if len(grp)>=3:
            used|={x['id'] for x in grp}
            out.append(dict(ag_name=ag, sup_name=r['sup_name'], n=len(grp), eur=sum(x['wert'] for x in grp),
               thr=r['dv_thr'], d0=grp[0]['d'], d1=grp[-1]['d'], title=r['titel'][:90], ids=[x['id'] for x in grp],
               amounts=[round(x['wert']) for x in grp]))
o=pd.DataFrame(out).sort_values('eur',ascending=False); o.to_csv('out/05b_near_identical_direct_awards.csv',index=False)
pd.set_option('display.width',280); pd.set_option('display.max_colwidth',70)
print(len(o)); print(o.head(25)[['ag_name','sup_name','n','eur','d0','d1','title','amounts']].to_string())
