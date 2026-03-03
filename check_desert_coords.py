# check_desert_coords.py
import pandas as pd
df = pd.read_csv(r"D:\project222\street_analysis_elder.csv", encoding="utf-8-sig")
streets = ["华苑街道", "双环村街道"]
print(df[df["街道名称"].isin(streets)][["街道名称","所属区","经度","纬度","65岁以上"]].to_string())

# 同时查HH街道坐标
lisa = pd.read_csv(r"D:\project222\bivariate_lisa_elder_results.csv", encoding="utf-8-sig")
hh = lisa[lisa["综合可达性_type"]=="HH"][["街道名称","所属区","经度","纬度"]]
print("\nHH街道坐标：")
print(hh.to_string())
