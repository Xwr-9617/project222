import pandas as pd
from pathlib import Path

BASE = Path(r"D:\project222")

# 查找公园相关文件
print("查找公园POI文件：")
for f in BASE.glob("*.csv"):
    if "park" in f.stem.lower() or "公园" in f.stem:
        print(f"\n{f.name}:")
        try:
            df = pd.read_csv(f, encoding="utf-8-sig", nrows=2)
            print(f"  列名：{df.columns.tolist()}")
            print(f"  行数：{len(pd.read_csv(f, encoding='utf-8-sig'))}")
        except Exception as e:
            print(f"  读取失败：{e}")