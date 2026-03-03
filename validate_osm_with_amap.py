# validate_osm_with_amap.py
"""
用高德周边搜索API验证OSM公交站点数据准确性
对比15个样本街道的OSM vs 高德站点数/线路数
"""

import pandas as pd
import requests
import time
from pathlib import Path
from collections import Counter

BASE = Path(r"D:\project222")
API_KEY = "dd68cbb1f89a85e7e069c97c56db5ec4"

sample = pd.read_csv(BASE / "osm_validation_sample.csv", encoding="utf-8-sig")
print(f"验证样本：{len(sample)} 个街道\n")


# ============================================================
# 高德周边搜索：公交站点
# ============================================================
def get_amap_bus_stops(lon, lat, radius=800):
    """
    高德周边搜索公交站点
    返回：(站点数, 线路数, 站点列表)
    """
    url = "https://restapi.amap.com/v3/place/around"
    params = {
        "key": API_KEY,
        "location": f"{lon},{lat}",
        "keywords": "公交站",
        "types": "150700",  # 公交站类型码
        "radius": radius,
        "offset": 50,  # 每页最多50个
        "page": 1,
        "extensions": "all"
    }

    all_stops = []
    all_lines = set()

    try:
        for page in range(1, 4):  # 最多查3页（150个站点）
            params["page"] = page
            r = requests.get(url, params=params, timeout=10)
            data = r.json()

            if data.get("status") != "1":
                break

            pois = data.get("pois", [])
            if not pois:
                break

            for poi in pois:
                stop_name = poi.get("name", "")
                address = poi.get("address", "")

                # 提取线路信息（高德返回的address字段通常包含线路）
                # 例如："途经公交: 1路;2路;3路"
                if "途经" in address or "路" in address:
                    lines = [l.strip() for l in address.replace("途经公交:", "").replace("途经:", "").split(";") if
                             "路" in l]
                    all_lines.update(lines)

                all_stops.append({
                    "name": stop_name,
                    "address": address,
                    "location": poi.get("location", "")
                })

            time.sleep(0.3)

        return len(all_stops), len(all_lines), all_stops

    except Exception as e:
        print(f"  高德API错误：{e}")
        return 0, 0, []


# ============================================================
# 逐个验证
# ============================================================
results = []

for i, row in sample.iterrows():
    print(f"[{i + 1}/{len(sample)}] {row['街道名称']} ({row['所属区']})")
    print(f"  OSM：站点={row['stops_800m']:.0f}, 线路={row['lines_800m']:.0f}")

    n_stops, n_lines, stops = get_amap_bus_stops(row["经度"], row["纬度"], radius=800)

    print(f"  高德：站点={n_stops}, 线路={n_lines}")

    diff_stops = n_stops - row["stops_800m"]
    diff_lines = n_lines - row["lines_800m"]

    print(f"  差异：站点{diff_stops:+.0f}, 线路{diff_lines:+.0f}\n")

    results.append({
        "街道名称": row["街道名称"],
        "所属区": row["所属区"],
        "OSM_站点": row["stops_800m"],
        "OSM_线路": row["lines_800m"],
        "高德_站点": n_stops,
        "高德_线路": n_lines,
        "差异_站点": diff_stops,
        "差异_线路": diff_lines,
        "差异率_站点": (diff_stops / row["stops_800m"] * 100) if row["stops_800m"] > 0 else 0,
        "差异率_线路": (diff_lines / row["lines_800m"] * 100) if row["lines_800m"] > 0 else 0,
    })

    time.sleep(0.5)

# ============================================================
# 汇总分析
# ============================================================
df_result = pd.DataFrame(results)
df_result.to_csv(BASE / "osm_amap_validation.csv", index=False, encoding="utf-8-sig")

print("=" * 60)
print("验证结果汇总：")
print("=" * 60)
print(df_result[["街道名称", "OSM_站点", "高德_站点", "差异_站点", "OSM_线路", "高德_线路", "差异_线路"]].to_string())

print("\n统计摘要：")
print(f"  站点数差异均值：{df_result['差异_站点'].mean():.1f} 个")
print(f"  站点数差异中位数：{df_result['差异_站点'].median():.1f} 个")
print(f"  线路数差异均值：{df_result['差异_线路'].mean():.1f} 条")
print(f"  线路数差异中位数：{df_result['差异_线路'].median():.1f} 条")

print(f"\n  OSM低估站点的街道：{(df_result['差异_站点'] > 0).sum()} / {len(df_result)}")
print(f"  OSM低估线路的街道：{(df_result['差异_线路'] > 0).sum()} / {len(df_result)}")

print(f"\n  站点数平均差异率：{df_result['差异率_站点'].mean():.1f}%")
print(f"  线路数平均差异率：{df_result['差异率_线路'].mean():.1f}%")

print("\n✅ 验证结果已保存：osm_amap_validation.csv")
