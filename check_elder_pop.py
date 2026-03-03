# D:\project222\check_elder_pop.py
import pandas as pd
df = pd.read_csv(r"D:\project222\street_analysis_main.csv", encoding="utf-8-sig")
print(df[["街道名称","所属区","总人口","65岁以上","老龄化比例_65"]].to_string())
print(f"\n65岁以上 为0或NaN的街道数：{(df['65岁以上'].isna() | (df['65岁以上']==0)).sum()}")
print(f"最小值：{df['65岁以上'].min()}，最大值：{df['65岁以上'].max()}")
