"""
标准2SFCA：步行15分钟菜市场可达性
版本B（稳健性）：90个供给点（菜市场+社区生鲜+超市生鲜）
"""
import pandas as pd
import numpy as np
from math import radians, sin, cos, sqrt, atan2

THRESHOLD_KM = 3.5 * 15 / 60  # 0.875 km

def haversine(lng1, lat1, lng2, lat2):
    R = 6371
    φ1, φ2 = radians(lat1), radians(lat2)
    Δφ = radians(lat2 - lat1)
    Δλ = radians(lng2 - lng1)
    a = sin(Δφ/2)**2 + cos(φ1)*cos(φ2)*sin(Δλ/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1-a))

# ── 读取数据 ──
supply = pd.read_csv(r"D:\project222\final_market_B.csv", encoding="utf-8-sig")  # ← 改为版本B
demand = pd.read_csv(r"D:\project222\street_with_coords.csv", encoding="utf-8-sig")
supply.columns = supply.columns.str.strip()
demand.columns = demand.columns.str.strip()

supply["权重"] = 1.0

print(f"供给点：{len(supply)}个，需求点：{len(demand)}个，阈值：{THRESHOLD_KM:.3f}km")

# ── 距离矩阵 ──
S = len(supply)
D = len(demand)
dist = np.zeros((S, D))
for i, sr in supply.iterrows():
    for j, dr in demand.iterrows():
        dist[i, j] = haversine(sr["经度"], sr["纬度"], dr["经度"], dr["纬度"])

within = (dist <= THRESHOLD_KM)

# ── 第一步：Rj ──
elderly = demand["65岁以上"].values
demand_in_catchment = within.dot(elderly)
Rj = np.where(demand_in_catchment > 0,
              supply["权重"].values / demand_in_catchment,
              0)

isolated = (demand_in_catchment == 0).sum()
print(f"无需求点覆盖的供给点：{isolated}个")

# ── 第二步：Ai ──
Ai = within.T.dot(Rj)
demand["可达性_2SFCA_B"] = Ai

ai_min, ai_max = Ai.min(), Ai.max()
demand["可达性_标准化_B"] = (Ai - ai_min) / (ai_max - ai_min) * 100 if ai_max > ai_min else 0

# ── 输出 ──
print(f"\n各街道可达性（版本B）：")
print(demand[["街道名称", "所属区", "65岁以上", "可达性_2SFCA_B", "可达性_标准化_B"]]
      .sort_values("可达性_2SFCA_B", ascending=False).to_string())

print(f"\n各区可达性均值：")
print(demand.groupby("所属区")["可达性_2SFCA_B"].mean().sort_values(ascending=False).to_string())

zero_B = demand[demand["可达性_2SFCA_B"] == 0]
print(f"\n可达性为0的街道：{len(zero_B)}个")
print(zero_B[["街道名称", "所属区"]].to_string() if len(zero_B) > 0 else "无")

# ── 与版本A对比 ──
result_A = pd.read_csv(r"D:\project222\result_2sfca_A.csv", encoding="utf-8-sig")
result_A.columns = result_A.columns.str.strip()
demand["可达性_2SFCA_A"] = result_A["可达性_2SFCA"].values

print(f"\n版本A vs 版本B 各区均值对比：")
comp = demand.groupby("所属区")[["可达性_2SFCA_A", "可达性_2SFCA_B"]].mean()
comp.columns = ["版本A（菜市场）", "版本B（全业态）"]
print(comp.sort_values("版本A（菜市场）", ascending=False).to_string())

demand.to_csv(r"D:\project222\result_2sfca_B.csv", index=False, encoding="utf-8-sig")
print(f"\n✅ 保存至 result_2sfca_B.csv")