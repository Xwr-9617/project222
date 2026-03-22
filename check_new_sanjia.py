# -*- coding: utf-8 -*-
"""
检查street_with_coords.csv中的街道坐标
以及到天津市天津医院(和平院区)的公交时间分布
"""
import pandas as pd
import requests
import time

API_KEY = "dd68cbb1f89a85e7e069c97c56db5ec4"

streets = pd.read_csv(r"D:\project222\street_with_coords.csv", encoding="utf-8-sig")

dest_lon, dest_lat = 117.197077, 39.116536  # 天津市天津医院(和平院区)

print(f"测试目标：天津市天津医院(和平院区)")
print(f"共{len(streets)}个街道\n")

results = []
for _, st in streets.iterrows():
    r = requests.get(
        "https://restapi.amap.com/v3/direction/transit/integrated",
        params={
            "origin":      f"{st['经度']},{st['纬度']}",
            "destination": f"{dest_lon},{dest_lat}",
            "city":        "天津",
            "cityd":       "天津",
            "strategy":    "0",
            "key":         API_KEY,
        },
        timeout=10
    )
    data = r.json()
    transits = data.get("route", {}).get("transits", [])
    if transits:
        t = int(transits[0]["duration"]) / 60
        results.append({"街道": st["街道名称"], "时间(分钟)": round(t, 1)})
        print(f"  {st['街道名称']}: {t:.1f}分钟")
    else:
        results.append({"街道": st["街道名称"], "时间(分钟)": None})
        print(f"  {st['街道名称']}: 无路线")
    time.sleep(0.5)

df = pd.DataFrame(results)
within_30 = df[df["时间(分钟)"] <= 30]
print(f"\n30分钟内可达的街道：{len(within_30)}/{len(streets)}")
print(within_30.to_string(index=False))