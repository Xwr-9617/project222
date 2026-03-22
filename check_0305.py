# -*- coding: utf-8 -*-
"""
测试备用API Key
"""
import requests
import json

API_KEY = "dd68cbb1f89a85e7e069c97c56db5ec4"

origin_lon, origin_lat = 117.20, 39.13
dest_lon,   dest_lat   = 117.184617, 39.117383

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
print("完整返回结果：")
print(json.dumps(data, ensure_ascii=False, indent=2))

if data.get("status") == "1":
    print("\n✅ API Key可用")
    transits = data.get("route", {}).get("transits", [])
    if transits:
        print(f"出行时间：{int(transits[0]['duration'])/60:.1f} 分钟")
else:
    print(f"\n❌ API Key不可用：{data.get('info')}")