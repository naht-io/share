import duckdb, sys, pandas as pd, csv
src = sys.argv[1]
df = pd.read_csv(src, dtype=str, keep_default_na=False, engine='c')
print(df.shape)
df.columns = [c.strip() for c in df.columns]
con = duckdb.connect('kd.duckdb')
con.execute("CREATE OR REPLACE TABLE raw AS SELECT * FROM df")
print(con.execute("select count(*), count(distinct id) from raw").fetchall())
