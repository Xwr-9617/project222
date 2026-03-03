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

supply_B = pd.read_csv(r"D:\project222\final_market_B.csv", encoding="utf-8-sig")
demand   = pd.read_csv(r"D:\project222\street_with_coords.csv", encoding="utf-8-sig")
supply_B.columns = supply_B.columns.str.strip()
demand.columns   = demand.columns.str.strip()
supply_B["权重"] = 1.0

THRESHOLD_KM = 1.500
S, D = len(supply_B), len(demand)
elderly = demand["65岁以上"].values

dist = np.zeros((S, D))
for i, sr in supply_B.iterrows():
    for j, dr in demand.iterrows():
        dist[i, j] = haversine(sr["经度"], sr["纬度"], dr["经度"], dr["纬度"])

within = (dist <= THRESHOLD_KM)
demand_in = within.dot(elderly)
Rj = np.where(demand_in > 0, supply_B["权重"].values / demand_in, 0)
Ai = within.T.dot(Rj)

demand["可达性_1500m_B"] = Ai

zero_streets = demand[demand["可达性_1500m_B"] == 0][
    ["街道名称", "所属区", "65岁以上", "经度", "纬度"]
].copy()

# 计算到最近供给点的距离
def min_dist_to_supply(row, supply_B):
    dists = [haversine(row["经度"], row["纬度"], sr["经度"], sr["纬度"])
             for _, sr in supply_B.iterrows()]
    return min(dists)

zero_streets["距最近供给点km"] = zero_streets.apply(
    lambda r: min_dist_to_supply(r, supply_B), axis=1
)
zero_streets = zero_streets.sort_values("距最近供给点km", ascending=False)

print("1500m阈值版本B仍为0的街道（真正可达性沙漠）：")
print(zero_streets.to_string(index=False))

print(f"\n这6个街道老年人口合计：{zero_streets['65岁以上'].sum():,}人")
print(f"占全市老年人口比例：{zero_streets['65岁以上'].sum()/demand['65岁以上'].sum()*100:.1f}%")
