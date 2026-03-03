"""
标准2SFCA：步行15分钟可达性
供给：菜市场（版本A，等权=1）
需求：街道老年人口（65岁以上）
距离：步行15分钟 ≈ 1000m（成年人步速约4km/h，老年人约3-3.5km/h，取保守值）
"""
import pandas as pd
import numpy as np
from math import radians, sin, cos, sqrt, atan2

# ── 参数 ──
WALK_SPEED_KMH = 3.5       # 老年人步行速度
WALK_MIN       = 15        # 步行阈值（分钟）
THRESHOLD_KM   = WALK_SPEED_KMH * WALK_MIN / 60  # ≈ 0.875 km

print(f"步行阈值：{THRESHOLD_KM:.3f} km（{WALK_MIN}分钟 × {WALK_SPEED_KMH}km/h）")

# ── 读取数据 ──
df_supply = pd.read_csv(r"D:\project222\final_market_A.csv", encoding="utf-8-sig")
df_demand = pd.read_csv(r"D:\project222\street_elderly_ratio.csv", encoding="utf-8-sig")

# 列名清理
df_demand.columns = df_demand.columns.str.strip()
df_supply.columns = df_supply.columns.str.strip()

print(f"\n供给点（菜市场）：{len(df_supply)}个")
print(f"需求点（街道）：{len(df_demand)}个")

# ── Haversine距离函数 ──
def haversine(lng1, lat1, lng2, lat2):
    """返回两点间距离（km）"""
    R = 6371
    φ1, φ2 = radians(lat1), radians(lat2)
    Δφ = radians(lat2 - lat1)
    Δλ = radians(lng2 - lng1)
    a = sin(Δφ/2)**2 + cos(φ1)*cos(φ2)*sin(Δλ/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1-a))

# ── 街道质心坐标（需要地理编码）──
# 先检查需求表是否已有经纬度
print(f"\n需求表列名：{list(df_demand.columns)}")
print(df_demand.head(3).to_string())
