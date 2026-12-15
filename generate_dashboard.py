import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent

def read(name):
    with (BASE / 'data' / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def main():
    data = {'products': read('combined_products.csv'), 'matches': read('price_comparison.csv')}
    payload = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    (BASE / 'index.html').write_text(TEMPLATE.replace('__DATA__', payload), encoding='utf-8')
    print('Dashboard created:', BASE / 'index.html')

TEMPLATE = (BASE / 'dashboard.template').read_text(encoding='utf-8')

if __name__ == '__main__':
    main()
