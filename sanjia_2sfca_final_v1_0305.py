# -*- coding: utf-8 -*-
"""
三甲医院公交2SFCA 重跑脚本（仅更新三甲医院列）
使用新的22条三甲医院清单（poi_sanjia_final_v2.csv）
复用原 transit_2sfca.py 的参数和逻辑，断点续传机制保持一致

输出：更新 transit_2sfca_results.csv 中的三甲医院相关列
"""

import pandas as pd
import numpy as np
import requests
import time
import json
from pathlib import Path

BASE      = Path(r"D:\project222")
API_KEY   = "dd68cbb1f89a85e7e069c97c56db5ec4"   # 与原脚本保持一致
THRESHOLD = 3600    # 60分钟 = 3600秒
SLEEP     = 0.5    # 每次请求间隔（秒）
MAX_RETRY = 3       # 失败最大重试次数

# ============================================================
# 读取数据
# ============================================================
streets  = pd.read_csv(BASE / "street_with_coords.csv",       encoding="utf-8-sig")
hospital = pd.read_csv(BASE / "poi_sanjia_final_v2.csv",      encoding="utf-8-sig")   # 新22条
pop      = pd.read_csv(BASE / "street_analysis_elder.csv",    encoding="utf-8-sig")
existing = pd.read_csv(BASE / "transit_2sfca_results.csv",    encoding="utf-8-sig")

# 备份原文件
import shutil
backup_path = BASE / "transit_2sfca_results_backup_before_sanjia_v2.csv"
if not backup_path.exists():
    shutil.copy(BASE / "transit_2sfca_results.csv", backup_path)
    print(f"✅ 原文件已备份至：{backup_path.name}")
else:
    print(f"（备份文件已存在，跳过备份）")

# 老年人口（需求权重）
pop_dict = dict(zip(pop["街道名称"], pop["65岁以上"]))
streets["elderly_pop"] = streets["街道名称"].map(pop_dict).fillna(0)

print(f"\n街道数：{len(streets)}")
print(f"新三甲医院数：{len(hospital)}")
print(f"预计最大API调用：{len(streets) * len(hospital) * 2} 次")
print(f"预计耗时（约）：{round(len(streets) * len(hospital) * 2 * SLEEP / 60, 1)} 分钟\n")

# ============================================================
# 核心函数：查询高德公交时间（与原脚本完全一致）
# ============================================================
def get_transit_time(origin_lon, origin_lat, dest_lon, dest_lat):
    for attempt in range(MAX_RETRY):
        try:
            r = requests.get(
                "https://restapi.amap.com/v3/direction/transit/integrated",
                params={
                    "origin":      f"{origin_lon},{origin_lat}",
                    "destination": f"{dest_lon},{dest_lat}",
                    "city":        "天津",
                    "cityd":       "天津",
                    "strategy":    "0",
                    "key":         API_KEY,
                },
                timeout=10
            )
            data = r.json()
            if data.get("status") != "1":
                return None
            transits = data.get("route", {}).get("transits", [])
            if not transits:
                return None
            return int(transits[0]["duration"])
        except Exception:
            if attempt == MAX_RETRY - 1:
                return None
            time.sleep(1)
    return None

# ============================================================
# 阻力函数（高斯衰减，与原脚本完全一致）
# ============================================================
def gaussian_decay(t, t0=THRESHOLD):
    if t is None or t > t0:
        return 0.0
    return np.exp(-0.5 * (t / t0) ** 2)

# ============================================================
# 第一步：计算供给点服务压力 Rj（断点续传）
# 缓存文件命名与原脚本区分，加 _v2 后缀
# ============================================================
def compute_supply_ratio(poi_df):
    cache_file = BASE / "cache_三甲医院_v2_step1.json"

    if cache_file.exists():
        with open(cache_file) as f:
            cache = json.load(f)
        print(f"[三甲医院v2] 第一步：读取缓存，已完成 {len(cache)}/{len(poi_df)} 个供给点")
    else:
        cache = {}

    poi_df = poi_df.copy().reset_index(drop=True)

    for pi, poi in poi_df.iterrows():
        poi_id = str(poi.get("poi_id", pi))
        if poi_id in cache:
            continue

        weighted_demand = 0.0
        for _, st in streets.iterrows():
            t = get_transit_time(
                st["经度"], st["纬度"],
                poi["经度"], poi["纬度"]
            )
            time.sleep(SLEEP)
            w = gaussian_decay(t)
            weighted_demand += st["elderly_pop"] * w

        rj = 1.0 / weighted_demand if weighted_demand > 0 else 0.0
        cache[poi_id] = {"rj": rj, "lon": poi["经度"], "lat": poi["纬度"]}

        with open(cache_file, "w") as f:
            json.dump(cache, f)

        print(f"[三甲医院v2] 第一步 {pi+1}/{len(poi_df)}：{poi.get('名称','?')} "
              f"加权需求={weighted_demand:.1f} Rj={rj:.8f}")

    print(f"[三甲医院v2] 第一步完成 ✅")
    return cache

# ============================================================
# 第二步：计算街道公交可达性 Ai（断点续传）
# ============================================================
def compute_street_accessibility(poi_df, supply_cache):
    cache_file = BASE / "cache_三甲医院_v2_step2.json"

    if cache_file.exists():
        with open(cache_file) as f:
            cache = json.load(f)
        print(f"[三甲医院v2] 第二步：读取缓存，已完成 {len(cache)}/{len(streets)} 个街道")
    else:
        cache = {}

    poi_df = poi_df.copy().reset_index(drop=True)
    poi_ids = [str(row.get("poi_id", i)) for i, row in poi_df.iterrows()]

    for _, st in streets.iterrows():
        st_name = st["街道名称"]
        if st_name in cache:
            continue

        ai = 0.0
        for pi, poi in poi_df.iterrows():
            poi_id = poi_ids[pi]
            rj = supply_cache.get(poi_id, {}).get("rj", 0.0)
            if rj == 0:
                continue

            t = get_transit_time(
                st["经度"], st["纬度"],
                poi["经度"], poi["纬度"]
            )
            time.sleep(SLEEP)
            w = gaussian_decay(t)
            ai += rj * w

        cache[st_name] = ai
        with open(cache_file, "w") as f:
            json.dump(cache, f)

        print(f"[三甲医院v2] 第二步 街道={st_name} Ai={ai:.6f}")

    print(f"[三甲医院v2] 第二步完成 ✅")
    return cache

# ============================================================
# 主流程
# ============================================================
print("=" * 55)
print("第一步：计算三甲医院服务压力 Rj")
print("=" * 55)
supply_cache = compute_supply_ratio(hospital)

print("\n" + "=" * 55)
print("第二步：计算街道可达性 Ai")
print("=" * 55)
access_cache = compute_street_accessibility(hospital, supply_cache)

# ============================================================
# 更新 transit_2sfca_results.csv
# ============================================================
print("\n更新结果文件...")

# 新的 Ai 列
ai_series = existing["街道名称"].map(access_cache).fillna(0)

# 标准化（min-max，与原脚本一致）
ai_max = ai_series.max()
ai_norm = ai_series / ai_max if ai_max > 0 else ai_series * 0

# 更新两列（注意原文件列名有空格：'公交_ 三甲医院_Ai_norm'）
existing["公交_三甲医院_Ai"] = ai_series.values

# 处理原文件列名（有空格版本和无空格版本都更新）
if "公交_ 三甲医院_Ai_norm" in existing.columns:
    existing["公交_ 三甲医院_Ai_norm"] = ai_norm.values
if "公交_三甲医院_Ai_norm" in existing.columns:
    existing["公交_三甲医院_Ai_norm"] = ai_norm.values

# 重新计算综合可达性（等权平均标准化值）
norm_cols = [c for c in existing.columns if "_Ai_norm" in c and "综合" not in c]
print(f"综合可达性计算列：{norm_cols}")
existing["公交_综合可达性"] = existing[norm_cols].mean(axis=1)

# 保存
existing.to_csv(BASE / "transit_2sfca_results.csv", index=False, encoding="utf-8-sig")
print(f"✅ 已保存至：transit_2sfca_results.csv")

# ============================================================
# 结果报告
# ============================================================
print("\n" + "=" * 55)
print("三甲医院公交可达性（新22条清单）结果报告")
print("=" * 55)

report = existing[["街道名称", "所属区", "公交_三甲医院_Ai"]].copy()
report = report.sort_values("公交_三甲医院_Ai", ascending=False)

print("\n可达性排名前10：")
print(report.head(10).to_string(index=False))

print("\n可达性排名后10：")
print(report.tail(10).to_string(index=False))

print("\n区级均值排序：")
district_stats = existing.groupby("所属区")["公交_三甲医院_Ai"].agg(["mean", "min", "max"]).round(6)
district_stats.columns = ["均值", "最小值", "最大值"]
district_stats = district_stats.sort_values("均值", ascending=False)
print(district_stats.to_string())

print("\n与旧结果对比说明：")
print(f"  旧清单：15条（含2条错误非三甲）")
print(f"  新清单：22条（核实后全部三甲）")
print(f"  备份文件：transit_2sfca_results_backup_before_sanjia_v2.csv")
print("=" * 55)