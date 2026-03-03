# debug_coords.py
import pandas as pd

# 沙漠街道坐标
DESERT_STREETS = [
    {"name": "华苑街道",   "lon": 117.126661, "lat": 39.085784},
    {"name": "双环村街道", "lon": 117.130096, "lat": 39.194909},
]

# HH街道坐标
lisa = pd.read_csv(r"D:\project222\bivariate_lisa_elder_results.csv", encoding="utf-8-sig")

print("=== 沙漠街道坐标 ===")
for d in DESERT_STREETS:
    print(f"{d['name']}：lon={d['lon']}, lat={d['lat']}")

print("\n=== 综合可达性HH街道坐标 ===")
hh = lisa[lisa["综合可达性_type"]=="HH"][["街道名称","经度","纬度"]]
print(hh.to_string())

print("\n=== 公园HH街道坐标 ===")
hh_park = lisa[lisa["公园_type"]=="HH"][["街道名称","经度","纬度"]]
print(hh_park.to_string())

print("\n=== 距离检验（沙漠街道 vs 所有HH街道）===")
import numpy as np
for d in DESERT_STREETS:
    for _, row in hh_park.iterrows():
        dist = np.sqrt((d["lon"]-row["经度"])**2 + (d["lat"]-row["纬度"])**2)
        print(f"{d['name']} vs {row['街道名称']}：差距={dist:.6f}度")
