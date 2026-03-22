# accessibility_desert_diagnosis.py
"""
可达性沙漠街道的空间诊断分析
计算绕行系数、识别物理屏障、生成政策建议
"""

import pandas as pd
import requests
import time
from pathlib import Path

BASE = Path(r"D:\project222")
API_KEY = "dd68cbb1f89a85e7e069c97c56db5ec4"

# ============================================================
# 1. 识别可达性沙漠街道
# ============================================================
transit = pd.read_csv(BASE / "transit_lisa_results.csv", encoding="utf-8-sig")

desert_streets = transit.nsmallest(6, "公交_综合可达性")[
    ["街道名称", "所属区", "经度", "纬度", "公交_综合可达性"]
]
print("=== 可达性沙漠街道（按公交综合可达性排序）===")
print(desert_streets.to_string(index=False))
print()

# ============================================================
# 2. 加载设施POI数据（明确指定文件名）
# ============================================================
print("加载POI数据...")

facility_files = {
    "基层医疗": "poi_clinic_clean.csv",
    "三甲医院": "poi_hospital_clean.csv",
    "公园":    "poi_park_clean.csv",
    "菜市场":  "final_market_A.csv",
}

pois = {}
for ftype, filename in facility_files.items():
    fp = BASE / filename
    if fp.exists():
        df = pd.read_csv(fp, encoding="utf-8-sig")
        pois[ftype] = df
        print(f"✓ {ftype}：{filename}（{len(df)} 条）")
    else:
        print(f"✗ {ftype}：{filename} 不存在，跳过")

if not pois:
    print("错误：未加载任何POI文件")
    exit(1)

print()

# ============================================================
# 3. Haversine距离
# ============================================================
def haversine(lon1, lat1, lon2, lat2):
    from math import radians, sin, cos, sqrt, atan2
    R = 6371000
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1 - a))

# ============================================================
# 4. 高德步行路径API
# ============================================================
def get_walking_distance(olon, olat, dlon, dlat):
    url = "https://restapi.amap.com/v3/direction/walking"
    params = {
        "key": API_KEY,
        "origin": f"{olon},{olat}",
        "destination": f"{dlon},{dlat}",
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        data = r.json()
        if data.get("status") != "1" or data.get("count") == "0":
            return None, None
        path = data["route"]["paths"][0]
        return int(path["distance"]), int(path["duration"])
    except Exception as e:
        print(f"  API错误：{e}")
        return None, None

# ============================================================
# 5. 主循环：计算绕行系数
# ============================================================
results = []

for _, row in desert_streets.iterrows():
    sname  = row["街道名称"]
    slon   = row["经度"]
    slat   = row["纬度"]

    print(f"\n{'='*60}")
    print(f"诊断街道：{sname} ({row['所属区']})")
    print(f"公交综合可达性：{row['公交_综合可达性']:.4f}")
    print(f"{'='*60}")

    rec = {
        "街道名称": sname,
        "所属区": row["所属区"],
        "公交_综合可达性": row["公交_综合可达性"],
    }

    for ftype, poi_df in pois.items():
        print(f"\n--- {ftype} ---")

        tmp = poi_df.copy()
        tmp["直线距离"] = tmp.apply(
            lambda x: haversine(slon, slat, x["经度"], x["纬度"]), axis=1
        )
        nearest = tmp.nsmallest(1, "直线距离").iloc[0]

        straight = nearest["直线距离"]
        pname    = nearest["名称"]
        plon     = nearest["经度"]
        plat     = nearest["纬度"]

        print(f"最近设施：{pname}")
        print(f"直线距离：{straight:.0f} 米")

        actual, duration = get_walking_distance(slon, slat, plon, plat)

        if actual is not None:
            ratio     = actual / straight
            walk_min  = duration / 60

            print(f"实际路径：{actual:.0f} 米")
            print(f"步行时间：{walk_min:.1f} 分钟")
            print(f"绕行系数：{ratio:.2f}")

            if ratio > 1.5:
                btype = "严重绕行（疑似物理屏障）"
            elif ratio > 1.3:
                btype = "中度绕行（路网不畅）"
            elif straight > 1500:
                btype = "设施缺失（距离过远）"
            else:
                btype = "正常"

            print(f"障碍类型：{btype}")

            rec[f"{ftype}_最近设施"] = pname
            rec[f"{ftype}_直线距离"] = round(straight, 0)
            rec[f"{ftype}_实际距离"] = actual
            rec[f"{ftype}_绕行系数"] = round(ratio, 2)
            rec[f"{ftype}_步行时间"] = round(walk_min, 1)
            rec[f"{ftype}_障碍类型"] = btype
        else:
            print("路径规划失败")
            rec[f"{ftype}_最近设施"] = pname
            rec[f"{ftype}_直线距离"] = round(straight, 0)
            rec[f"{ftype}_实际距离"] = None
            rec[f"{ftype}_绕行系数"] = None
            rec[f"{ftype}_步行时间"] = None
            rec[f"{ftype}_障碍类型"] = "无法步行到达"

        time.sleep(0.5)

    results.append(rec)
    time.sleep(1)

# ============================================================
# 6. 保存结果
# ============================================================
df_diag = pd.DataFrame(results)
out_path = BASE / "accessibility_desert_diagnosis.csv"
df_diag.to_csv(out_path, index=False, encoding="utf-8-sig")
print(f"\n✅ 诊断结果已保存：{out_path}")

# ============================================================
# 7. 汇总报告
# ============================================================
print("\n" + "="*60)
print("【高绕行系数案例（绕行系数 > 1.5）】")
print("="*60)
high = []
for ftype in pois:
    col = f"{ftype}_绕行系数"
    if col not in df_diag.columns:
        continue
    for _, r in df_diag.iterrows():
        v = r[col]
        if pd.notna(v) and v > 1.5:
            high.append({
                "街道": r["街道名称"], "设施类型": ftype,
                "最近设施": r[f"{ftype}_最近设施"],
                "直线(m)": r[f"{ftype}_直线距离"],
                "实际(m)": r[f"{ftype}_实际距离"],
                "绕行系数": v,
                "步行(min)": r[f"{ftype}_步行时间"],
            })
if high:
    print(pd.DataFrame(high).sort_values("绕行系数", ascending=False).to_string(index=False))
else:
    print("（无）")

print("\n" + "="*60)
print("【设施缺失案例（直线距离 > 1500m）】")
print("="*60)
missing = []
for ftype in pois:
    col = f"{ftype}_直线距离"
    if col not in df_diag.columns:
        continue
    for _, r in df_diag.iterrows():
        v = r[col]
        if pd.notna(v) and v > 1500:
            missing.append({
                "街道": r["街道名称"], "设施类型": ftype,
                "最近设施": r[f"{ftype}_最近设施"],
                "直线(m)": v,
            })
if missing:
    print(pd.DataFrame(missing).sort_values("直线(m)", ascending=False).to_string(index=False))
else:
    print("（无）")

# ============================================================
# 8. 街道分类与干预建议
# ============================================================
print("\n" + "="*60)
print("【街道障碍分类与干预建议】")
print("="*60)

street_types = {}
for _, r in df_diag.iterrows():
    sname = r["街道名称"]
    btypes = [r.get(f"{ft}_障碍类型") for ft in pois if pd.notna(r.get(f"{ft}_障碍类型"))]

    if btypes.count("严重绕行（疑似物理屏障）") >= 2:
        street_types[sname] = "物理屏障阻隔型"
    elif btypes.count("设施缺失（距离过远）") >= 2:
        street_types[sname] = "设施绝对缺失型"
    elif "无法步行到达" in btypes:
        street_types[sname] = "物理屏障阻隔型"
    else:
        street_types[sname] = "公交网络低效型"

advice = {
    "物理屏障阻隔型": [
        "增设人行天桥或地下通道（配备无障碍电梯）",
        "打通断头路，恢复路网连通性",
        "优化过街设施布局，缩短绕行距离",
    ],
    "设施绝对缺失型": [
        "建设嵌入式养老服务综合体（整合医疗、日照、购物）",
        "盘活存量空间（老旧小区底层改造微更新）",
        "引入移动服务设施（流动医疗车、流动菜市场）",
    ],
    "公交网络低效型": [
        "开通社区微循环专线（站间距300-500m，10-15min班次）",
        "增设横向连接线路，减少绕行市中心",
        "优化既有线路站点布局，贴近居民聚集区",
    ],
}

for stype in ["物理屏障阻隔型", "设施绝对缺失型", "公交网络低效型"]:
    streets = [s for s, t in street_types.items() if t == stype]
    if not streets:
        continue
    print(f"\n▶ {stype}：{' / '.join(streets)}")
    for i, a in enumerate(advice[stype], 1):
        print(f"    {i}. {a}")

print("\n✅ 诊断分析完成")