"""
公交出行2SFCA可达性分析
步骤1：计算各供给点的服务压力（第一步）
步骤2：计算各街道的公交可达性得分（第二步）

断点续传：中途中断后重新运行自动从上次进度继续
输出：transit_2sfca_results.csv
"""

import pandas as pd
import numpy as np
import requests
import time
import json
from pathlib import Path

BASE    = Path(r"D:\project222")
API_KEY = "5ce93e948cb600481c0f6ee3e34abdcc"
THRESHOLD = 1800   # 30分钟 = 1800秒
SLEEP     = 0.25   # 每次请求间隔（秒）
MAX_RETRY = 3      # 失败最大重试次数

# ============================================================
# 读取数据
# ============================================================
streets  = pd.read_csv(BASE / "street_with_coords.csv",  encoding="utf-8-sig")
clinic   = pd.read_csv(BASE / "poi_clinic_clean.csv",    encoding="utf-8-sig")
hospital = pd.read_csv(BASE / "poi_sanjia_final.csv",    encoding="utf-8-sig")
park     = pd.read_csv(BASE / "poi_park_clean.csv",      encoding="utf-8-sig")
market   = pd.read_csv(BASE / "final_market_B.csv",      encoding="utf-8-sig")
pop      = pd.read_csv(BASE / "street_analysis_elder.csv", encoding="utf-8-sig")

# 老年人口（需求权重）
pop_dict = dict(zip(pop["街道名称"], pop["65岁以上"]))
streets["elderly_pop"] = streets["街道名称"].map(pop_dict).fillna(0)

print(f"街道数：{len(streets)}")
print(f"供给点：基层医疗{len(clinic)} 三甲{len(hospital)} 公园{len(park)} 菜市场{len(market)}")
print(f"预计API调用：{len(streets)*(len(clinic)+len(hospital)+len(park)+len(market))*2} 次")

# ============================================================
# 核心函数：查询高德公交时间
# ============================================================
def get_transit_time(origin_lon, origin_lat, dest_lon, dest_lat):
    """
    返回公交出行时间（秒），超时或无路线返回None
    """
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
        except Exception as e:
            if attempt == MAX_RETRY - 1:
                return None
            time.sleep(1)
    return None

# ============================================================
# 阻力函数（高斯衰减）
# ============================================================
def gaussian_decay(t, t0=THRESHOLD):
    """t：实际出行时间（秒），t0：阈值"""
    if t is None or t > t0:
        return 0.0
    return np.exp(-0.5 * (t / t0) ** 2)

# ============================================================
# 第一步：计算供给点服务压力 Rj
# 对每类设施，计算阈值内各街道老年人口加权需求总量
# ============================================================
def compute_supply_ratio(poi_df, poi_name, lon_col="经度", lat_col="纬度"):
    """
    计算每个供给点的 Rj = Sj / sum(Di * f(tij))
    带断点续传：进度保存在 cache_{poi_name}_step1.json
    """
    cache_file = BASE / f"cache_{poi_name}_step1.json"

    # 读取已有进度
    if cache_file.exists():
        with open(cache_file) as f:
            cache = json.load(f)
        print(f"[{poi_name}] 第一步：读取缓存，已完成 {len(cache)}/{len(poi_df)} 个供给点")
    else:
        cache = {}

    poi_df = poi_df.copy().reset_index(drop=True)

    for pi, poi in poi_df.iterrows():
        poi_id = str(poi.get("poi_id", pi))
        if poi_id in cache:
            continue  # 已完成，跳过

        weighted_demand = 0.0
        for _, st in streets.iterrows():
            t = get_transit_time(
                st["经度"], st["纬度"],
                poi[lon_col], poi[lat_col]
            )
            time.sleep(SLEEP)
            w = gaussian_decay(t)
            weighted_demand += st["elderly_pop"] * w

        # Rj = 1 / weighted_demand（供需比，分母=0时赋0）
        rj = 1.0 / weighted_demand if weighted_demand > 0 else 0.0
        cache[poi_id] = {"rj": rj, "lon": poi[lon_col], "lat": poi[lat_col]}

        # 每完成一个就保存
        with open(cache_file, "w") as f:
            json.dump(cache, f)

        print(f"[{poi_name}] 第一步 {pi+1}/{len(poi_df)}：{poi.get('名称','?')} "
              f"加权需求={weighted_demand:.1f} Rj={rj:.8f}")

    print(f"[{poi_name}] 第一步完成 ✅")
    return cache

# ============================================================
# 第二步：计算街道公交可达性 Ai
# Ai = sum(Rj * f(tij))，对阈值内所有供给点求和
# ============================================================
def compute_street_accessibility(poi_df, poi_name, supply_cache,
                                  lon_col="经度", lat_col="纬度"):
    """
    计算每个街道的 Ai
    带断点续传：进度保存在 cache_{poi_name}_step2.json
    """
    cache_file = BASE / f"cache_{poi_name}_step2.json"

    if cache_file.exists():
        with open(cache_file) as f:
            cache = json.load(f)
        print(f"[{poi_name}] 第二步：读取缓存，已完成 {len(cache)}/{len(streets)} 个街道")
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
                poi[lon_col], poi[lat_col]
            )
            time.sleep(SLEEP)
            w = gaussian_decay(t)
            ai += rj * w

        cache[st_name] = ai
        with open(cache_file, "w") as f:
            json.dump(cache, f)

        print(f"[{poi_name}] 第二步 街道={st_name} Ai={ai:.6f}")

    print(f"[{poi_name}] 第二步完成 ✅")
    return cache

# ============================================================
# 主流程
# ============================================================
FACILITIES = [
    ("基层医疗", clinic,   "经度", "纬度"),
    ("三甲医院", hospital, "经度", "纬度"),
    ("公园",     park,     "经度", "纬度"),
    ("菜市场",   market,   "经度", "纬度"),
]

results = {}  # {poi_name: {street_name: ai}}

for poi_name, poi_df, lon_col, lat_col in FACILITIES:
    print(f"\n{'='*50}")
    print(f"开始处理：{poi_name}")
    print(f"{'='*50}")

    # 第一步
    supply_cache = compute_supply_ratio(poi_df, poi_name, lon_col, lat_col)

    # 第二步
    access_cache = compute_street_accessibility(
        poi_df, poi_name, supply_cache, lon_col, lat_col
    )

    results[poi_name] = access_cache

# ============================================================
# 汇总输出
# ============================================================
print("\n汇总结果...")

out = streets[["街道名称", "所属区", "经度", "纬度"]].copy()
for poi_name in ["基层医疗", "三甲医院", "公园", "菜市场"]:
    col = f"公交_{poi_name}_Ai"
    out[col] = out["街道名称"].map(results.get(poi_name, {})).fillna(0)

# 综合可达性（等权平均）
ai_cols = [f"公交_{n}_Ai" for n in ["基层医疗", "三甲医院", "公园", "菜市场"]]

# 标准化后加权
for col in ai_cols:
    max_val = out[col].max()
    out[col + "_norm"] = out[col] / max_val if max_val > 0 else 0

norm_cols = [c + "_norm" for c in ai_cols]
out["公交_综合可达性"] = out[norm_cols].mean(axis=1)

out_path = BASE / "transit_2sfca_results.csv"
out.to_csv(out_path, index=False, encoding="utf-8-sig")

print(f"\n✅ 结果已保存：{out_path.name}")
print(out[["街道名称", "所属区"] + ai_cols + ["公交_综合可达性"]].describe())
