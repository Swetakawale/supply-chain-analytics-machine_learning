"""Loads CSVs + ML outputs into SQL Server. Needs env DB_URL, e.g.
mssql+pyodbc://user:pass@localhost/SupplyChainSynth?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes"""
import os, sys, glob, pandas as pd
from sqlalchemy import create_engine, text
if 'DB_URL' not in os.environ: sys.exit('Set DB_URL first (see README).')
eng = create_engine(os.environ['DB_URL'], fast_executemany=True)
ORDER = ['Suppliers', 'Warehouses', 'Products', 'Inventory', 'Purchase_Orders', 'Order_Details', 'Shipments',
         'Transportation_Costs', 'Sales', 'Demand_History', 'Inventory_History']
def rd(path):
  df = pd.read_csv(path)
  for c in df.columns:
    if 'date' in c: df[c] = pd.to_datetime(df[c])
  return df
with eng.begin() as cx:
  for n in reversed(ORDER): cx.execute(text(f'DELETE FROM {n}'))
  for n in ORDER:
    df = rd(f'data/raw/{n}.csv'); df.to_sql(n, cx, if_exists='append', index=False, chunksize=2000); print(n, len(df))
  for f in glob.glob('data/processed/*.csv'):
    n = 'ml_' + os.path.basename(f)[:-4]; df = rd(f); df.to_sql(n, cx, if_exists='replace', index=False, chunksize=2000); print(n, len(df))
