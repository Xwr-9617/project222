# transit_analysis.py
import pandas as pd
import numpy as np
from pathlib import Path
from scipy.stats import spearmanr

BASE = Path(r"D:\project222")

transit = pd.read_csv(BASE / "transit_2sfca_results.csv", encoding="utf-8-sig")
elder   = pd.read_csv(BASE / "street_analysis_elder.csv", encoding="utf-8-sig")
lisa    = pd.read_csv(BASE / "bivariate_lisa_elder_results.csv", encoding="utf-8-sig")

# 合并房价和老年人口
df = transit.merge(
    lisa[["街道名称","所属区","均价中位数"]],
    on=["街道名称","所属区"], how="left"
).merge(
    elder[["街道名称","65岁以上"]],
    on="街道名称", how="left"
)

print("=== 公交可达性描述统计 ===")
ai_cols = ["公交_基层医疗_Ai","公交_三甲医院_Ai","公交_公园_Ai","公交_菜市场_Ai","公交_综合可达性"]
print(df[ai_cols].describe().round(6))

print("\n=== 与步行可达性对比（街道级均值）===")
walk_cols = ["基层医疗_Ai","三甲医院_Ai","公园_Ai","菜市场_Ai","综合可达性"]
elder_sub = elder[["街道名称"] + walk_cols]
merged = df.merge(elder_sub, on="街道名称", suffixes=("_transit","_walk"))
for w, t in zip(walk_cols, ai_cols):
    corr, p = spearmanr(merged[w], merged[t])
    print(f"  步行{w} vs 公交{t}：ρ={corr:.3f}, p={p:.3f}")

print("\n=== 公交可达性 vs 房价 Spearman ===")
valid = df.dropna(subset=["均价中位数"])
for col in ai_cols:
    rho, p = spearmanr(valid["均价中位数"], valid[col])
    print(f"  {col}：ρ={rho:.3f}, p={p:.3f}")

print("\n=== 公交综合可达性最高/最低10个街道 ===")
print("最高：")
print(df.nlargest(10,"公交_综合可达性")[["街道名称","所属区","公交_综合可达性","均价中位数"]].to_string())
print("\n最低：")
print(df.nsmallest(10,"公交_综合可达性")[["街道名称","所属区","公交_综合可达性","均价中位数"]].to_string())

print("\n=== 按区汇总 ===")
print(df.groupby("所属区")["公交_综合可达性"].agg(["mean","std","min","max"]).round(4))

df.to_csv(BASE / "transit_analysis_merged.csv", index=False, encoding="utf-8-sig")
print("\n✅ 合并数据保存至 transit_analysis_merged.csv")
