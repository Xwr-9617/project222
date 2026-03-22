# -*- coding: utf-8 -*-
"""
统计新旧清单中各医院的Rj值
对比有效医院数量
"""
import json
from pathlib import Path

BASE = Path(r"D:\project222")

# 读取新清单的Rj缓存
new_cache_file = BASE / "cache_三甲医院_v2_step1.json"
with open(new_cache_file) as f:
    new_cache = json.load(f)

# 读取旧清单的Rj缓存
old_cache_file = BASE / "cache_三甲医院_step1.json"
with open(old_cache_file) as f:
    old_cache = json.load(f)

import pandas as pd
new_hospitals = pd.read_csv(BASE / "poi_sanjia_final_v2.csv", encoding="utf-8-sig")
old_hospitals = pd.read_csv(BASE / "poi_sanjia_final.csv",    encoding="utf-8-sig")

print("=" * 60)
print("旧清单（15条）各医院Rj值：")
print("=" * 60)
old_valid = 0
for i, row in old_hospitals.iterrows():
    poi_id = str(row.get("poi_id", i))
    rj = old_cache.get(poi_id, {}).get("rj", 0)
    status = "✅" if rj > 0 else "❌"
    if rj > 0:
        old_valid += 1
    print(f"  {status} {row['名称']:25s} Rj={rj:.8f}")
print(f"\n有效医院数：{old_valid}/{len(old_hospitals)}")

print("\n" + "=" * 60)
print("新清单（22条）各医院Rj值：")
print("=" * 60)
new_valid = 0
for i, row in new_hospitals.iterrows():
    poi_id = str(row.get("poi_id", i))
    rj = new_cache.get(poi_id, {}).get("rj", 0)
    status = "✅" if rj > 0 else "❌"
    if rj > 0:
        new_valid += 1
    print(f"  {status} {row['名称']:25s} Rj={rj:.8f}")
print(f"\n有效医院数：{new_valid}/{len(new_hospitals)}")

print("\n" + "=" * 60)
print(f"结论：旧清单有效 {old_valid} 条，新清单有效 {new_valid} 条")
print("=" * 60)