"""
敏感性分析：步行阈值对2SFCA结果的影响
阈值：875m（基准）/ 1000m / 1250m / 1500m
供给：版本A（菜市场43个）+ 版本B（全业态90个）
"""
import pandas as pd
import numpy as np
from math import radians, sin, cos, sqrt, atan2

def haversine(lng1, lat1, lng2, lat2):
    R = 6371
    φ1, φ2 = radians(lat1), radians(lat2)
    Δφ = radians(lat2 - lat1)
    Δλ = radians(lng2 - lng1)
    a = sin(Δφ/2)**2 + cos(φ1)*cos(φ2)*sin(Δλ/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1-a))

def run_2sfca(supply, demand, threshold_km, label):
    S, D = len(supply), len(demand)
    elderly = demand["65岁以上"].values
    dist = np.zeros((S, D))
    for i, sr in supply.iterrows():
        for j, dr in demand.iterrows():
            dist[i, j] = haversine(sr["经度"], sr["纬度"], dr["经度"], dr["纬度"])
    within = (dist <= threshold_km)
    demand_in = within.dot(elderly)
    Rj = np.where(demand_in > 0, supply["权重"].values / demand_in, 0)
    Ai = within.T.dot(Rj)
    zero_count = (Ai == 0).sum()
    district_mean = pd.Series(Ai, index=demand["所属区"].values)
    return Ai, zero_count, district_mean

# 读取数据
supply_A = pd.read_csv(r"D:\project222\final_market_A.csv", encoding="utf-8-sig")
supply_B = pd.read_csv(r"D:\project222\final_market_B.csv", encoding="utf-8-sig")
demand   = pd.read_csv(r"D:\project222\street_with_coords.csv", encoding="utf-8-sig")
for df in [supply_A, supply_B, demand]:
    df.columns = df.columns.str.strip()
supply_A["权重"] = 1.0
supply_B["权重"] = 1.0

THRESHOLDS = [0.875, 1.000, 1.250, 1.500]
LABELS     = ["875m(基准)", "1000m", "1250m", "1500m"]

results = {}
summary_rows = []

for thresh, label in zip(THRESHOLDS, LABELS):
    for version, supply in [("A(菜市场)", supply_A), ("B(全业态)", supply_B)]:
        Ai, zero_cnt, dist_mean = run_2sfca(supply, demand, thresh, label)
        key = f"{label}_{version}"
        results[key] = Ai
        district_avgs = demand.groupby("所属区")["65岁以上"].first()  # placeholder
        summary_rows.append({
            "阈值": label, "版本": version,
            "可达性>0街道数": 65 - zero_cnt,
            "可达性=0街道数": zero_cnt,
            "全市均值": Ai.mean(),
            "全市中位数": np.median(Ai),
            "Gini系数": (np.sum(np.abs(np.subtract.outer(Ai, Ai))) / (2 * len(Ai)**2 * Ai.mean())) if Ai.mean() > 0 else 0,
        })

summary = pd.DataFrame(summary_rows)
print("="*70)
print("敏感性分析汇总：")
print(summary.to_string(index=False))

# 各区均值 × 阈值 × 版本 交叉表
print("\n各区均值（版本A）：")
district_A = {}
for thresh, label in zip(THRESHOLDS, LABELS):
    Ai, _, _ = run_2sfca(supply_A, demand, thresh, label)
    demand[f"Ai_{label}"] = Ai
    district_A[label] = demand.groupby("所属区")[f"Ai_{label}"].mean()
df_district_A = pd.DataFrame(district_A)
print(df_district_A.to_string())

print("\n各区均值（版本B）：")
district_B = {}
for thresh, label in zip(THRESHOLDS, LABELS):
    Ai, _, _ = run_2sfca(supply_B, demand, thresh, label)
    demand[f"AiB_{label}"] = Ai
    district_B[label] = demand.groupby("所属区")[f"AiB_{label}"].mean()
df_district_B = pd.DataFrame(district_B)
print(df_district_B.to_string())

# 各区排序稳健性
print("\n各区排序（版本A，各阈值）：")
for label in LABELS:
    ranked = df_district_A[label].rank(ascending=False).astype(int)
    print(f"  {label}: {dict(ranked.sort_values())}")

# 保存
demand.to_csv(r"D:\project222\result_sensitivity.csv", index=False, encoding="utf-8-sig")
summary.to_csv(r"D:\project222\sensitivity_summary.csv", index=False, encoding="utf-8-sig")
df_district_A.to_csv(r"D:\project222\sensitivity_district_A.csv", encoding="utf-8-sig")
df_district_B.to_csv(r"D:\project222\sensitivity_district_B.csv", encoding="utf-8-sig")
print("\n✅ 保存至 result_sensitivity.csv / sensitivity_summary.csv")
