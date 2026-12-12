"""Generates FICTIONAL (synthetic) supply chain data. Run from project root."""
import os, numpy as np, pandas as pd
rng = np.random.default_rng(42)
OUT = 'data/raw'; os.makedirs(OUT, exist_ok=True)
dates = pd.date_range('2023-01-01', '2024-12-31'); T = len(dates)
P, S, W = 60, 12, 4
sup = pd.DataFrame({'supplier_id': range(1, S+1), 'name': [f'Supplier {i:02d} (synthetic)' for i in range(1, S+1)],
  'country': rng.choice(['China', 'Vietnam', 'Germany', 'India', 'Mexico', 'Poland'], S),
  'tier': rng.choice(['Strategic', 'Preferred', 'Standard'], S, p=[.25, .4, .35]),
  'contracted_lead_days': rng.integers(5, 25, S)})
rel = rng.uniform(.62, .96, S); drift = np.zeros(S); drift[[2, 5, 9]] = .25   # 3 suppliers worsen over time
regions = ['North', 'South', 'East', 'West']
wh = pd.DataFrame({'warehouse_id': range(1, W+1), 'name': [f'DC {r} (synthetic)' for r in regions], 'region': regions,
  'capacity_units': [60000, 45000, 50000, 55000]})
cats = ['Electronics', 'Apparel', 'Home', 'Grocery', 'Toys', 'Sports']
cr = {'Electronics': (40, 120), 'Apparel': (8, 45), 'Home': (10, 60), 'Grocery': (1, 8), 'Toys': (6, 35), 'Sports': (12, 80)}
cat = [cats[i % 6] for i in range(P)]
cost = np.array([rng.uniform(*cr[c]) for c in cat]).round(2)
base = rng.lognormal(2.3, .6, P)
prod = pd.DataFrame({'product_id': range(1, P+1), 'sku': [f'SKU-{i:04d}' for i in range(1, P+1)],
  'name': [f'{cat[i]} Item {i+1} (synthetic)' for i in range(P)], 'category': cat, 'unit_cost': cost,
  'unit_price': (cost * rng.uniform(1.25, 1.8, P)).round(2), 'supplier_id': rng.integers(1, S+1, P)})
rk = base.argsort().argsort() / P
prod['abc_class'] = np.where(rk > .8, 'A', np.where(rk > .4, 'B', 'C'))
tt = np.arange(T); amp = rng.uniform(0, .4, P); ph = rng.uniform(0, 6.28, P)
season = 1 + amp[None] * np.sin(2*np.pi*tt[:, None]/365 + ph[None])
hol = np.where(np.isin(dates.month, [11, 12])[:, None] & np.isin(cat, ['Toys', 'Electronics'])[None], 1.3, 1.0)
dow = np.array([.9, .9, .95, 1, 1.1, 1.2, .95])[dates.dayofweek][:, None]
promo = (rng.random((T, P)) < .02).astype(float)
promo = np.clip(np.apply_along_axis(lambda c: np.convolve(c, np.ones(5))[:T], 0, promo), 0, 1)
lam = base[None] * season * hol * dow * (1 + .1*tt[:, None]/T) * (1 + .4*promo)
share = rng.dirichlet(np.ones(W)*8, P)
dem = rng.poisson(lam[:, :, None] * share[None])
sold = np.zeros((T, P, W), int); H = np.zeros((T, P, W), int)
po, od, shp, tcost, inv_cur = [], [], [], [], []
carriers = {'SwiftFreight': .9, 'GlobalLogix': 1.1, 'BlueRoute': 1.0}; pid = 0
for p in range(P):
  s = prod.supplier_id[p] - 1; lead = int(sup.contracted_lead_days[s])
  for w in range(W):
    avg = lam[:, p].mean() * share[p, w]
    rop = int(avg*(lead+3)*rng.uniform(.75, 1.1)) + 5; Q = int(avg*rng.integers(12, 25)) + 10
    inv = int(avg*20); pend = []
    for t in range(T):
      for a in [x for x in pend if x[0] <= t]: inv += a[1]; pend.remove(a)
      sd = min(inv, dem[t, p, w]); inv -= sd; sold[t, p, w] = sd; H[t, p, w] = inv
      if inv + sum(x[1] for x in pend) <= rop:
        pl = min(.95, 1 - rel[s] + drift[s]*t/T + (.12 if dates[t].month in (11, 12) else 0))
        dly = int(rng.integers(1, 10)) if rng.random() < pl else -int(rng.integers(0, 2))
        arr = t + lead + dly; pend.append((arr, Q)); pid += 1
        got = arr < T; rd = dates[arr] if got else pd.NaT
        po.append((pid, s+1, w+1, dates[t], dates[t] + pd.Timedelta(days=lead), rd, 'Received' if got else 'Open'))
        rq = int(Q * (1 - (rng.random() < .1) * rng.uniform(.02, .12))) if got else 0
        od.append((pid, p+1, Q, cost[p], rq))
        c = list(carriers)[rng.integers(0, 3)]; dist = float(rng.uniform(100, 2500)); wt = Q * (.5 + cost[p]/50)
        planned = dates[t] + pd.Timedelta(days=lead)
        stt = 'In Transit' if not got else ('Delayed' if rd > planned else 'On Time')
        shp.append((pid, pid, c, regions[w], round(dist, 1), round(wt, 1), dates[t] + pd.Timedelta(days=1), planned, rd, stt))
        b = round(40 + dist*carriers[c]*(wt/500), 2); f = round(b*rng.uniform(.05, .15), 2); h = round(wt*.02, 2)
        tcost.append((pid, b, f, h, round(b+f+h, 2)))
    inv_cur.append((p+1, w+1, inv, rop, int(rop*.4), rop+Q, dates[-1]))
def save(df, n): df.to_csv(f'{OUT}/{n}.csv', index=False); return df
tabs = {'Suppliers': sup, 'Warehouses': wh, 'Products': prod}
tabs['Inventory'] = pd.DataFrame(inv_cur, columns=['product_id', 'warehouse_id', 'on_hand', 'reorder_point', 'safety_stock', 'max_stock', 'as_of_date'])
tabs['Purchase_Orders'] = pd.DataFrame(po, columns=['po_id', 'supplier_id', 'warehouse_id', 'order_date', 'promised_date', 'received_date', 'status'])
tabs['Order_Details'] = pd.DataFrame(od, columns=['po_id', 'product_id', 'quantity', 'unit_cost', 'received_quantity'])
tabs['Shipments'] = pd.DataFrame(shp, columns=['shipment_id', 'po_id', 'carrier', 'region', 'distance_km', 'weight_kg', 'ship_date', 'planned_delivery_date', 'actual_delivery_date', 'delivery_status'])
tabs['Transportation_Costs'] = pd.DataFrame(tcost, columns=['shipment_id', 'base_cost', 'fuel_surcharge', 'handling_cost', 'total_cost'])
ti, pi, wi = np.indices((T, P, W)); m = sold > 0
sl = pd.DataFrame({'sale_date': dates[ti[m]], 'product_id': pi[m]+1, 'warehouse_id': wi[m]+1, 'units': sold[m]})
sl.insert(0, 'sale_id', range(1, len(sl)+1)); sl['revenue'] = (sl.units * prod.unit_price.values[sl.product_id-1]).round(2)
sl['promo_flag'] = promo[ti[m], pi[m]].astype(int); tabs['Sales'] = sl
D = dem.sum(2); t2, p2 = np.indices((T, P))
tabs['Demand_History'] = pd.DataFrame({'demand_date': dates[t2.ravel()], 'product_id': p2.ravel()+1, 'units': D.ravel(), 'promo_flag': promo.ravel().astype(int)})
tabs['Inventory_History'] = pd.DataFrame({'snap_date': dates[ti.ravel()], 'product_id': pi.ravel()+1, 'warehouse_id': wi.ravel()+1, 'on_hand': H.ravel()})
for n, df in tabs.items(): save(df, n)
# --- validation: fails loudly if integrity rules are broken ---
assert (tabs['Order_Details'].quantity > 0).all() and (tabs['Sales'].units > 0).all()
r = tabs['Purchase_Orders'].dropna(subset=['received_date']); assert (r.received_date >= r.order_date).all()
assert set(tabs['Order_Details'].po_id) <= set(tabs['Purchase_Orders'].po_id)
assert set(tabs['Sales'].product_id) <= set(prod.product_id)
open('data/DATA_SOURCE.txt', 'w').write('ALL DATA IN THIS PROJECT IS SYNTHETIC (randomly generated, fictional).\n')
try:
  with pd.ExcelWriter('data/excel/supply_chain_synthetic.xlsx') as xw:
    pd.DataFrame({'NOTE': ['SYNTHETIC DATA - fictional company, randomly generated.']}).to_excel(xw, sheet_name='README', index=False)
    for n in ['Suppliers', 'Warehouses', 'Products', 'Inventory', 'Purchase_Orders', 'Order_Details', 'Shipments', 'Transportation_Costs', 'Demand_History']:
      tabs[n].to_excel(xw, sheet_name=n, index=False)
except Exception as e: print('Excel skipped:', e)
print({n: len(df) for n, df in tabs.items()})
