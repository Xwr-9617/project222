"""
标准2SFCA：步行15分钟菜市场可达性
供给：final_market_A.csv（43个菜市场，等权=1）
需求：street_with_coords.csv（65个街道，65岁以上老年人口）
阈值：0.875km（15分钟×3.5km/h）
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
supply = pd.read_csv(r"D:\project222\final_market_A.csv", encoding="utf-8-sig")
demand = pd.read_csv(r"D:\project222\street_with_coords.csv", encoding="utf-8-sig")
supply.columns = supply.columns.str.strip()
demand.columns = demand.columns.str.strip()

supply["权重"] = 1.0  # 菜市场等权

print(f"供给点：{len(supply)}个，需求点：{len(demand)}个，阈值：{THRESHOLD_KM:.3f}km")

# ── 预计算距离矩阵 ──
# dist[i,j] = 供给点i 到 需求点j 的距离(km)
S = len(supply)
D = len(demand)
dist = np.zeros((S, D))
for i, sr in supply.iterrows():
    for j, dr in demand.iterrows():
        dist[i, j] = haversine(sr["经度"], sr["纬度"], dr["经度"], dr["纬度"])

within = (dist <= THRESHOLD_KM)  # bool矩阵

# ── 第一步：计算每个供给点的服务人口比 Rj ──
# Rj = 供给量(权重) / 阈值内所有需求点的老年人口之和
elderly = demand["65岁以上"].values  # shape (D,)
pop_sum = within.T.dot(supply["权重"].values)  # shape (D,)：每个需求点覆盖的供给权重之和（暂存）

# 实际第一步：对每个供给点j，求阈值内需求点的老年人口总和
demand_in_catchment = within.dot(elderly)  # shape (S,)

# 避免除零
Rj = np.where(demand_in_catchment > 0,
              supply["权重"].values / demand_in_catchment,
              0)

print(f"\n供给点可达情况：")
supply_check = supply.copy()
supply_check["服务人口"] = demand_in_catchment
supply_check["Rj"] = Rj
print(supply_check[["名称", "所属区", "服务人口", "Rj"]].to_string())
isolated = (demand_in_catchment == 0).sum()
print(f"\n无需求点覆盖的菜市场：{isolated}个")

# ── 第二步：计算每个需求点的可达性得分 Ai ──
# Ai = 阈值内所有供给点的 Rj 之和
Ai = within.T.dot(Rj)  # shape (D,)

demand["可达性_2SFCA"] = Ai

# ── 标准化：转为0-100分 ──
ai_min, ai_max = Ai.min(), Ai.max()
demand["可达性_标准化"] = (Ai - ai_min) / (ai_max - ai_min) * 100 if ai_max > ai_min else 0

# ── 汇总输出 ──
print(f"\n{'='*50}")
print(f"各街道可达性得分（版本A，步行15分钟）：")
print(demand[["街道名称", "所属区", "65岁以上", "可达性_2SFCA", "可达性_标准化"]]
      .sort_values("可达性_2SFCA", ascending=False).to_string())

print(f"\n各区可达性均值：")
print(demand.groupby("所属区")["可达性_2SFCA"].mean().sort_values(ascending=False).to_string())

print(f"\n可达性为0的街道（无任何菜市场覆盖）：")
zero = demand[demand["可达性_2SFCA"] == 0][["街道名称", "所属区"]]
print(zero.to_string() if len(zero) > 0 else "无")

demand.to_csv(r"D:\project222\result_2sfca_A.csv", index=False, encoding="utf-8-sig")
print(f"\n✅ 保存至 result_2sfca_A.csv")
