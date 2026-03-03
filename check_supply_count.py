# check_supply_count.py
import pandas as pd
from pathlib import Path
BASE_DIR = Path(r"D:\project222")

files = {
    "基层医疗": "primary_care.csv",
    "三甲医院": "hospitals.csv",
    "公园": "parks.csv",
    "菜市场": "markets.csv",
}

for name, fname in files.items():
    try:
        df = pd.read_csv(BASE_DIR / fname, encoding="utf-8-sig")
        print(f"{name}：{len(df)} 个供给点")
    except:
        print(f"{name}：文件 {fname} 不存在，请告知实际文件名")
