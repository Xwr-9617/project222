# -*- coding: utf-8 -*-
"""
对比新旧三甲医院公交可达性结果（60分钟阈值）
"""
import pandas as pd

BASE = r"D:\project222"

old = pd.read_csv(f"{BASE}\\transit_2sfca_results_backup_before_sanjia_v2.csv", encoding="utf-8-sig")
new = pd.read_csv(f"{BASE}\\transit_2sfca_results.csv", encoding="utf-8-sig")

compare = old[["街道名称", "所属区", "公交_三甲医院_Ai"]].copy()
compare.columns = ["街道名称", "所属区", "旧_Ai"]
compare["新_Ai"] = new["公交_三甲医院_Ai"]
compare["变化"] = compare["新_Ai"] - compare["旧_Ai"]
compare["变化率%"] = (compare["变化"] / compare["旧_Ai"] * 100).round(1)

print("=" * 70)
print("新旧三甲医院公交可达性对比（新清单用60分钟阈值）")
print("=" * 70)

print("\n变化最大的10个街道（按变化率）：")
compare_sorted = compare.sort_values("变化率%", ascending=False)
print(compare_sorted.head(10).to_string(index=False))

print("\n变化最小的10个街道（按变化率）：")
print(compare_sorted.tail(10).to_string(index=False))

print("\n区级均值对比：")
district_compare = pd.DataFrame({
    "旧_均值": old.groupby("所属区")["公交_三甲医院_Ai"].mean(),
    "新_均值": new.groupby("所属区")["公交_三甲医院_Ai"].mean(),
})
district_compare["变化"] = district_compare["新_均值"] - district_compare["旧_均值"]
district_compare["变化率%"] = (district_compare["变化"] / district_compare["旧_均值"] * 100).round(1)
district_compare = district_compare.sort_values("变化率%", ascending=False)
print(district_compare.to_string())

print("\n整体统计：")
print(f"  旧清单（15条，30分钟）全市均值：{old['公交_三甲医院_Ai'].mean():.6f}")
print(f"  新清单（22条，60分钟）全市均值：{new['公交_三甲医院_Ai'].mean():.6f}")
print(f"  变化率：{((new['公交_三甲医院_Ai'].mean() / old['公交_三甲医院_Ai'].mean() - 1) * 100):.1f}%")

print("\n排名变化TOP5（上升最快）：")
old["旧_排名"] = old["公交_三甲医院_Ai"].rank(ascending=False, method="min")
new["新_排名"] = new["公交_三甲医院_Ai"].rank(ascending=False, method="min")
rank_compare = old[["街道名称", "所属区", "旧_排名"]].copy()
rank_compare["新_排名"] = new["新_排名"]
rank_compare["排名变化"] = rank_compare["旧_排名"] - rank_compare["新_排名"]
rank_up = rank_compare.sort_values("排名变化", ascending=False).head(5)
print(rank_up.to_string(index=False))

print("\n排名变化TOP5（下降最快）：")
rank_down = rank_compare.sort_values("排名变化", ascending=True).head(5)
print(rank_down.to_string(index=False))

print("=" * 70)