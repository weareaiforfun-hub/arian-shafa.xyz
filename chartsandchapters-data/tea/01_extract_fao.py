"""Stream the large FAOSTAT bulk zips and keep only the tea rows (plus population).

Usage: python3 -I 01_extract_fao.py RAW_DIR
  RAW_DIR holds qcl.zip, fbs.zip, fbsh.zip (see README.md for the URLs).
Writes RAW_DIR/fao_tea_extract.csv with columns:
  dataset,area_code,m49,area,item_code,element_code,year,unit,value,flag
"""
import csv
import io
import os
import sys
import zipfile

RAW = sys.argv[1]
KEEP = {
    # dataset: (zip, csv name, {item_code: {element codes}})
    'QCL': ('qcl.zip', 'Production_Crops_Livestock_E_All_Data_(Normalized).csv', {'667': {'5510'}}),
    'FBS': ('fbs.zip', 'FoodBalanceSheets_E_All_Data_(Normalized).csv',
            {'2635': {'645', '5142', '5511', '5301'}, '2501': {'511'}}),
    'FBSH': ('fbsh.zip', 'FoodBalanceSheetsHistoric_E_All_Data_(Normalized).csv',
             {'2635': {'645', '5142', '5511', '5301'}, '2501': {'511'}}),
}

out_path = os.path.join(RAW, 'fao_tea_extract.csv')
with open(out_path, 'w', newline='', encoding='utf-8') as fo:
    w = csv.writer(fo)
    w.writerow(['dataset', 'area_code', 'm49', 'area', 'item_code', 'element_code', 'year', 'unit', 'value', 'flag'])
    for ds, (zname, cname, items) in KEEP.items():
        n = 0
        with zipfile.ZipFile(os.path.join(RAW, zname)) as z, z.open(cname) as raw:
            rd = csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8', errors='replace'))
            for r in rd:
                els = items.get(r['Item Code'])
                if not els or r['Element Code'] not in els:
                    continue
                w.writerow([ds, r['Area Code'], r['Area Code (M49)'].lstrip("'"), r['Area'], r['Item Code'],
                            r['Element Code'], r['Year'], r['Unit'], r['Value'], r.get('Flag', '')])
                n += 1
        print(ds, n, 'rows kept', flush=True)
print('wrote', out_path)
