# accessibility_desert_diagnosis.py
"""
可达性沙漠街道的空间诊断分析
计算绕行系数、识别物理屏障、生成政策建议
"""

import pandas as pd
import requests
import time
from pathlib import Path
import numpy as np

BASE = Path(r"D:\project222")
API_KEY = "dd68cbb1f89a85e7e069c97c56db5ec4"

# ============================================================
# 1. 识别可达性沙漠街道
# ============================================================
transit = pd.read_csv(BASE / "transit_lisa_results.csv", encoding="utf-8-sig")

# 综合可达性最低的6个街道
desert_streets = transit.nsmallest(6, "公交_综合可达性")[["街道名称", "所属区", "经度", "纬度", "公交_综合可达性"]]
print("=== 可达性沙漠街道（按公交综合可达性排序）===")
print(desert_streets.to_string(index=False))
print()

# ============================================================
# 2. 加载设施POI数据（检查实际文件名）
# ============================================================
# 先列出所有CSV文件
print("检查POI文件...")
poi_files = list(BASE.glob("*.csv"))
poi_names = [f.stem for f in poi_files if "POI" not in f.stem and "street" not in f.stem.lower()]
print(f"找到的CSV文件：{len(poi_files)} 个")

# 尝试匹配设施文件
facility_mapping = {
    "基层医疗": ["基层医疗", "社区卫生", "医疗机构"],
    "三甲医院": ["三甲", "医院"],
    "公园": ["公园", "park"],
    "菜市场": ["菜市场", "市场", "农贸"]
}

pois = {}
for ftype, keywords in facility_mapping.items():
    found = False
    for keyword in keywords:
        matches = [f for f in poi_files if keyword in f.stem]
        if matches:
            file = matches[0]
            df = pd.read_csv(file, encoding="utf-8-sig")
            pois[ftype] = df
            print(f"✓ {ftype}：{file.name}（{len(df)} 个）")
            found = True
            break

    if not found:
        print(f"✗ {ftype}：未找到对应文件")

if len(pois) == 0:
    print("\n错误：未找到任何POI文件，请检查文件名")
    exit(1)

print()


# ============================================================
# 3. Haversine距离计算
# ============================================================
def haversine(lon1, lat1, lon2, lat2):
    """计算两点间的直线距离（米）"""
    from math import radians, sin, cos, sqrt, atan2
    R = 6371000
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c


# ============================================================
# 4. 高德步行路径规划API
# ============================================================
def get_walking_distance(origin_lon, origin_lat, dest_lon, dest_lat):
    """
    获取步行实际路径距离
    返回：(实际距离米, 预计时间秒)
    """
    url = "https://restapi.amap.com/v3/direction/walking"
    params = {
        "key": API_KEY,
        "origin": f"{origin_lon},{origin_lat}",
        "destination": f"{dest_lon},{dest_lat}"
    }

    try:
        r = requests.get(url, params=params, timeout=10)
        data = r.json()

        if data.get("status") != "1" or data.get("count") == "0":
            return None, None

        path = data["route"]["paths"][0]
        distance = int(path["distance"])  # 米
        duration = int(path["duration"])  # 秒

        return distance, duration

    except Exception as e:
        print(f"  API错误：{e}")
        return None, None


# ============================================================
# 5. 计算每个沙漠街道到最近设施的绕行系数
# ============================================================
results = []

for i, row in desert_streets.iterrows():
    street_name = row["街道名称"]
    street_lon = row["经度"]
    street_lat = row["纬度"]

    print(f"\n{'=' * 60}")
    print(f"诊断街道：{street_name} ({row['所属区']})")
    print(f"公交综合可达性：{row['公交_综合可达性']:.4f}")
    print(f"{'=' * 60}")

    street_diagnosis = {
        "街道名称": street_name,
        "所属区": row["所属区"],
        "公交_综合可达性": row["公交_综合可达性"]
    }

    # 对每类设施，找到最近的一个，计算绕行系数
    for ftype, poi_df in pois.items():
        print(f"\n--- {ftype} ---")

        # 计算直线距离，找最近的
        poi_df["直线距离"] = poi_df.apply(
            lambda x: haversine(street_lon, street_lat, x["经度"], x["纬度"]),
            axis=1
        )
        nearest = poi_df.nsmallest(1, "直线距离").iloc[0]

        straight_dist = nearest["直线距离"]
        poi_name = nearest["名称"]
        poi_lon = nearest["经度"]
        poi_lat = nearest["纬度"]

        print(f"最近设施：{poi_name}")
        print(f"直线距离：{straight_dist:.0f} 米")

        # 获取实际步行路径
        actual_dist, duration = get_walking_distance(
            street_lon, street_lat, poi_lon, poi_lat
        )

        if actual_dist is not None:
            detour_ratio = actual_dist / straight_dist
            walk_time = duration / 60  # 转为分钟

            print(f"实际路径：{actual_dist:.0f} 米")
            print(f"步行时间：{walk_time:.1f} 分钟")
            print(f"绕行系数：{detour_ratio:.2f}")

            # 判断障碍类型
            if detour_ratio > 1.5:
                barrier_type = "严重绕行（疑似物理屏障）"
            elif detour_ratio > 1.3:
                barrier_type = "中度绕行（路网不畅）"
            elif straight_dist > 1500:
                barrier_type = "设施缺失（距离过远）"
            else:
                barrier_type = "正常"

            print(f"障碍类型：{barrier_type}")

            street_diagnosis[f"{ftype}_最近设施"] = poi_name
            street_diagnosis[f"{ftype}_直线距离"] = straight_dist
            street_diagnosis[f"{ftype}_实际距离"] = actual_dist
            street_diagnosis[f"{ftype}_绕行系数"] = detour_ratio
            street_diagnosis[f"{ftype}_步行时间"] = walk_time
            street_diagnosis[f"{ftype}_障碍类型"] = barrier_type

        else:
            print("路径规划失败（可能无法步行到达）")
            street_diagnosis[f"{ftype}_最近设施"] = poi_name
            street_diagnosis[f"{ftype}_直线距离"] = straight_dist
            street_diagnosis[f"{ftype}_实际距离"] = None
            street_diagnosis[f"{ftype}_绕行系数"] = None
            street_diagnosis[f"{ftype}_步行时间"] = None
            street_diagnosis[f"{ftype}_障碍类型"] = "无法步行到达"

        time.sleep(0.5)  # API限流

    results.append(street_diagnosis)
    time.sleep(1)

# ============================================================
# 6. 保存诊断结果
# ============================================================
df_diagnosis = pd.DataFrame(results)
df_diagnosis.to_csv(BASE / "accessibility_desert_diagnosis.csv",
                    index=False, encoding="utf-8-sig")

print("\n" + "=" * 60)
print("诊断完成，结果已保存：accessibility_desert_diagnosis.csv")
print("=" * 60)

# ============================================================
# 7. 生成政策建议摘要
# ============================================================
print("\n" + "=" * 60)
print("政策建议摘要")
print("=" * 60)

# 统计障碍类型分布
barrier_counts = {}
for ftype in pois.keys():
    col = f"{ftype}_障碍类型"
    if col in df_diagnosis.columns:
        counts = df_diagnosis[col].value_counts()
        barrier_counts[ftype] = counts

print("\n各类设施的障碍类型分布：")
for ftype, counts in barrier_counts.items():
    print(f"\n{ftype}：")
    for barrier, count in counts.items():
        print(f"  {barrier}：{count} 个街道")

# 识别高绕行系数的街道-设施对
print("\n高绕行系数案例（绕行系数>1.5）：")
high_detour = []
for ftype in pois.keys():
    col = f"{ftype}_绕行系数"
    if col in df_diagnosis.columns:
        for _, row in df_diagnosis.iterrows():
            ratio = row[col]
            if pd.notna(ratio) and ratio > 1.5:
                high_detour.append({
                    "街道": row["街道名称"],
                    "设施类型": ftype,
                    "最近设施": row[f"{ftype}_最近设施"],
                    "直线距离": row[f"{ftype}_直线距离"],
                    "实际距离": row[f"{ftype}_实际距离"],
                    "绕行系数": ratio,
                    "步行时间": row[f"{ftype}_步行时间"]
                })

if high_detour:
    df_high = pd.DataFrame(high_detour).sort_values("绕行系数", ascending=False)
    print(df_high.to_string(index=False))
else:
    print("（无）")

# 识别设施缺失的街道
print("\n设施缺失案例（最近设施>1.5km）：")
missing = []
for ftype in pois.keys():
    col = f"{ftype}_直线距离"
    if col in df_diagnosis.columns:
        for _, row in df_diagnosis.iterrows():
            dist = row[col]
            if pd.notna(dist) and dist > 1500:
                missing.append({
                    "街道": row["街道名称"],
                    "设施类型": ftype,
                    "最近设施": row[f"{ftype}_最近设施"],
                    "直线距离": dist
                })

if missing:
    df_missing = pd.DataFrame(missing).sort_values("直线距离", ascending=False)
    print(df_missing.to_string(index=False))
else:
    print("（无）")

# ============================================================
# 8. 生成分类建议
# ============================================================
print("\n" + "=" * 60)
print("分类干预建议")
print("=" * 60)

# 按街道分类
street_types = {}
for _, row in df_diagnosis.iterrows():
    street = row["街道名称"]
    barriers = []

    for ftype in pois.keys():
        barrier = row.get(f"{ftype}_障碍类型")
        if pd.notna(barrier):
            barriers.append(barrier)

    # 判断主要问题类型
    if barriers.count("严重绕行（疑似物理屏障）") >= 2:
        street_types[street] = "物理屏障阻隔型"
    elif barriers.count("设施缺失（距离过远）") >= 2:
        street_types[street] = "设施绝对缺失型"
    elif barriers.count("无法步行到达") >= 1:
        street_types[street] = "物理屏障阻隔型"
    else:
        street_types[street] = "公交网络低效型"

print("\n街道分类结果：")
for stype in ["物理屏障阻隔型", "设施绝对缺失型", "公交网络低效型"]:
    streets = [s for s, t in street_types.items() if t == stype]
    if streets:
        print(f"\n{stype}：")
        for s in streets:
            print(f"  - {s}")

        # 针对性建议
        if stype == "物理屏障阻隔型":
            print("  建议措施：")
            print("    1. 增设人行天桥或地下通道（配备电梯）")
            print("    2. 打通断头路，恢复路网连通性")
            print("    3. 优化过街设施布局（缩短绕行距离）")

        elif stype == "设施绝对缺失型":
            print("  建议措施：")
            print("    1. 建设嵌入式养老服务综合体（集成多种功能）")
            print("    2. 盘活存量空间（老旧小区微更新）")
            print("    3. 引入移动服务设施（流动医疗车、流动菜市场）")

        elif stype == "公交网络低效型":
            print("  建议措施：")
            print("    1. 开通社区微循环专线（站间距300-500m）")
            print("    2. 增设横向连接线路（减少绕行市中心）")
            print("    3. 优化既有线路站点布局（贴近居民区）")

print("\n✅ 诊断分析完成")
