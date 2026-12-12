"""Flask server: serves the dashboard, the synthetic sample files, and reads Excel uploads. Run from project root: python backend/app.py"""
import os, io, json, pandas as pd
from flask import Flask, jsonify, request, send_from_directory
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SAMPLE = f'{BASE}/data/sample'; STATIC = f'{BASE}/backend/static'
NAMES = ['products', 'suppliers', 'sales_orders', 'purchase_orders', 'shipments', 'transportation_costs', 'inventory', 'warehouse_inventory', 'demand_forecast', 'stockout_risk']
app = Flask(__name__, static_folder=STATIC, static_url_path='/static'); app.config['MAX_CONTENT_LENGTH'] = 60 * 1024 * 1024
@app.errorhandler(Exception)
def err(e):
  code = e.code if isinstance(getattr(e, 'code', None), int) else 500
  return jsonify(error=('File is too large (limit 60 MB).' if code == 413 else str(e))), code
@app.get('/')
def index(): return send_from_directory(STATIC, 'index.html')
@app.get('/api/health')
def health(): return jsonify(ok=True)
@app.get('/api/sample_bundle')
def bundle():
  csv = {n: open(f'{SAMPLE}/{n}.csv', encoding='utf-8').read() for n in NAMES}
  return jsonify(csv=csv, metrics=json.load(open(f'{SAMPLE}/model_metrics.json')))
@app.get('/sample/<path:name>')
def sample(name):
  if name not in [f'{n}.csv' for n in NAMES] + ['supply_chain_sample_data.xlsx']: return jsonify(error='Unknown file'), 404
  return send_from_directory(SAMPLE, name, as_attachment=True)
@app.post('/api/parse_excel')
def parse_excel():
  f = request.files.get('file')
  if f is None: return jsonify(error='No file received.'), 400
  if not f.filename.lower().endswith('.xlsx'): return jsonify(error='The server reads .xlsx files only; older .xls files are read in the browser.'), 415
  try: sheets = pd.read_excel(io.BytesIO(f.read()), sheet_name=None, dtype=object, engine='openpyxl')
  except Exception as e: return jsonify(error=f'This is not a valid .xlsx workbook ({type(e).__name__}).'), 400
  out = {}
  for n, df in sheets.items():
    df = df.astype(object).where(df.notna(), ''); df.columns = [str(c).strip() for c in df.columns]
    out[n] = {'columns': list(df.columns), 'rows': json.loads(df.to_json(orient='records', date_format='iso'))}
  return jsonify(sheets=out)
if __name__ == '__main__': app.run(port=5000, debug=False)
