"""Stream the large FAOSTAT bulk zips and keep only the rows this story needs.

Usage: python3 -I 01_extract_fao.py RAW_DIR
  RAW_DIR/fao holds the three bulk zips listed in README.md (downloaded unchanged).
Writes RAW_DIR/fao_kilo_extract.csv with columns:
  dataset,area_code,m49,area,item_code,item,element_code,year,unit,value,flag

Nothing is unzipped to disk: each CSV is read line by line from inside its zip.
"""
import csv
import io
import os
import sys
import zipfile

RAW = sys.argv[1]
FAO = os.path.join(RAW, 'fao')

# Live animals (QCL "Stocks"): 5111 = heads, 5112 = 1000 heads (poultry, rabbits, rodents).
QCL_ITEMS = {
    '866': 'Cattle', '946': 'Buffalo', '976': 'Sheep', '1016': 'Goats', '1034': 'Swine / pigs',
    '1096': 'Horses', '1107': 'Asses', '1110': 'Mules and hinnies', '1126': 'Camels', '1157': 'Other camelids',
    '1140': 'Rabbits and hares', '1150': 'Other rodents',
    '1057': 'Chickens', '1068': 'Ducks', '1072': 'Geese', '1079': 'Turkeys', '1083': 'Other birds',
}
QCL_ELEMENTS = {'5111', '5112'}

# Food balances: 645 = food supply quantity (kg/capita/yr); population 2501/511 (1000 persons).
FBS_ITEMS = {'2731', '2732', '2733', '2734', '2848', '2949', '2911', '2905'}
FBS_ELEMENTS = {'645'}

# Land use: 5110 = area (1000 ha).
LU_ITEMS = {'6601', '6610', '6620', '6655'}
LU_ELEMENTS = {'5110'}

JOBS = [
    ('QCL', 'Production_Crops_Livestock_E_All_Data_(Normalized).zip',
     lambda r: r['Item Code'] in QCL_ITEMS and r['Element Code'] in QCL_ELEMENTS),
    ('FBS', 'FoodBalanceSheets_E_All_Data_(Normalized).zip',
     lambda r: (r['Item Code'] in FBS_ITEMS and r['Element Code'] in FBS_ELEMENTS)
     or (r['Item Code'] == '2501' and r['Element Code'] == '511')),
    ('LU', 'Inputs_LandUse_E_All_Data_(Normalized).zip',
     lambda r: r['Item Code'] in LU_ITEMS and r['Element Code'] in LU_ELEMENTS),
]

out_path = os.path.join(RAW, 'fao_kilo_extract.csv')
with open(out_path, 'w', newline='', encoding='utf-8') as fo:
    w = csv.writer(fo)
    w.writerow(['dataset', 'area_code', 'm49', 'area', 'item_code', 'item', 'element_code', 'year', 'unit', 'value', 'flag'])
    for ds, zname, keep in JOBS:
        n = 0
        with zipfile.ZipFile(os.path.join(FAO, zname)) as z:
            cname = zname.replace('.zip', '.csv')
            with z.open(cname) as raw:
                rd = csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8', errors='replace'))
                for r in rd:
                    if not keep(r):
                        continue
                    w.writerow([ds, r['Area Code'], r['Area Code (M49)'].lstrip("'"), r['Area'], r['Item Code'], r['Item'],
                                r['Element Code'], r['Year'], r['Unit'], r['Value'], r.get('Flag', '')])
                    n += 1
        print(ds, n, 'rows kept', flush=True)
print('wrote', out_path)
