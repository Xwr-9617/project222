# district_accessibility_stats.py
"""
各区公交可达性均值与标准差汇总
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

BASE = Path(r"D:\project222")

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

# ============================================================
# 1. 加载数据
# ============================================================
transit = pd.read_csv(BASE / "transit_2sfca_results.csv", encoding="utf-8-sig")

aging = pd.read_csv(BASE / "result_2sfca_clinic.csv", encoding="utf-8-sig")[
   ["街道名称", "所属区", "老龄化比例_65"]
]
df = transit.merge(aging, on=["街道名称", "所属区"], how="left")

# ============================================================
# 2. 各区汇总统计
# ============================================================
facility_cols = {
   "基层医疗": "公交_基层医疗_Ai_norm",
   "三甲医院": "公交_三甲医院_Ai_norm",
   "公园":    "公交_公园_Ai_norm",
   "菜市场":  "公交_菜市场_Ai_norm",
   "综合可达性": "公交_综合可达性",
}

rows = []
for district, grp in df.groupby("所属区"):
   row = {"所属区": district, "街道数": len(grp), "老龄化比例_均值": round(grp["老龄化比例_65"].mean(), 4)}
   for fname, col in facility_cols.items():
       if col in grp.columns:
           row[f"{fname}_均值"] = round(grp[col].mean(), 4)
           row[f"{fname}_标准差"] = round(grp[col].std(), 4)
           row[f"{fname}_最低值"] = round(grp[col].min(), 4)
           row[f"{fname}_最高值"] = round(grp[col].max(), 4)
   rows.append(row)

df_stats = pd.DataFrame(rows).sort_values("综合可达性_均值", ascending=False)

print("=== 各区公交可达性统计 ===\n")
print(df_stats[["所属区", "街道数", "老龄化比例_均值",
                "综合可达性_均值", "综合可达性_标准差",
                "综合可达性_最低值", "综合可达性_最高值"]].to_string(index=False))

print("\n=== 各类设施分区均值 ===\n")
for fname in facility_cols:
   col_mean = f"{fname}_均值"
   if col_mean in df_stats.columns:
       print(f"\n{fname}：")
       sub = df_stats[["所属区", col_mean, f"{fname}_标准差"]].sort_values(col_mean, ascending=False)
       print(sub.to_string(index=False))

# ============================================================
# 3. 可视化：各区综合可达性均值柱状图（含误差棒）
# ============================================================
fig, axes = plt.subplots(1, 2, figsize=(16, 6))

# 左：综合可达性
ax = axes[0]
districts = df_stats["所属区"]
means = df_stats["综合可达性_均值"]
stds  = df_stats["综合可达性_标准差"]

colors = plt.cm.RdYlGn(np.linspace(0.2, 0.9, len(districts)))
bars = ax.bar(districts, means, yerr=stds, capsize=5,
             color=colors, edgecolor="white", linewidth=0.8, alpha=0.85)
ax.set_title("各区公交综合可达性均值（±标准差）", fontsize=12)
ax.set_xlabel("所属区", fontsize=10)
ax.set_ylabel("综合可达性", fontsize=10)
ax.tick_params(axis='x', rotation=30)
for bar, val in zip(bars, means):
   ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
           f"{val:.3f}", ha='center', va='bottom', fontsize=8)

# 右：四类设施热力表
ax2 = axes[1]
heatmap_cols = ["基层医疗_均值", "三甲医院_均值", "公园_均值", "菜市场_均值"]
heatmap_data = df_stats.set_index("所属区")[heatmap_cols].astype(float)
heatmap_data.columns = ["基层医疗", "三甲医院", "公园", "菜市场"]

im = ax2.imshow(heatmap_data.values, aspect="auto", cmap="RdYlGn")
ax2.set_xticks(range(len(heatmap_data.columns)))
ax2.set_xticklabels(heatmap_data.columns, fontsize=10)
ax2.set_yticks(range(len(heatmap_data.index)))
ax2.set_yticklabels(heatmap_data.index, fontsize=10)
ax2.set_title("各区各类设施公交可达性均值", fontsize=12)
plt.colorbar(im, ax=ax2, label="标准化可达性")

for i in range(len(heatmap_data.index)):
   for j in range(len(heatmap_data.columns)):
       val = heatmap_data.values[i, j]
       ax2.text(j, i, f"{val:.3f}", ha="center", va="center",
                fontsize=8, color="black" if 0.3 < val < 0.7 else "white")

fig.tight_layout()
fig.savefig(BASE / "district_accessibility_stats.png", dpi=150, bbox_inches="tight")

# ============================================================
# 4. 保存统计表
# ============================================================
df_stats.to_csv(BASE / "district_accessibility_stats.csv", index=False, encoding="utf-8-sig")

print("\n✅ 已保存：")
print("  district_accessibility_stats.csv（完整统计表）")
print("  district_accessibility_stats.png（可视化图）")