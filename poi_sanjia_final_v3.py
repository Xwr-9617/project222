# -*- coding: utf-8 -*-
"""
手动修正异常坐标
对3条问题记录重新地理编码或手动输入坐标
"""

import pandas as pd
import requests
import time

API_KEY = "dd68cbb1f89a85e7e069c97c56db5ec4"
FILE = r"D:\project222\poi_sanjia_final_v2.csv"

df = pd.read_csv(FILE, encoding="utf-8-sig")

def geocode_by_address(full_address, api_key):
    """用完整地址重新地理编码"""
    url = "https://restapi.amap.com/v3/geocode/geo"
    params = {
        "key": api_key,
        "address": full_address,
        "city": "天津",
        "output": "json",
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        data = r.json()
        if data.get("status") == "1" and data.get("geocodes"):
            loc = data["geocodes"][0]["location"]
            lng, lat = loc.split(",")
            return float(lng), float(lat)
    except Exception as e:
        print(f"  失败: {e}")
    return None, None

# 需要重新编码的3条记录
corrections = [
    {
        "名称": "天津市儿童医院",
        "完整地址": "天津市河西区马场道225号",
    },
    {
        "名称": "天津医科大学代谢病医院",
        "完整地址": "天津市南开区同安道66号",
    },
    {
        "名称": "天津市安定医院",
        "完整地址": "天津市河西区柳林路13号",
    },
]

print("=" * 60)
print("重新地理编码3条问题记录")
print("=" * 60)

for c in corrections:
    print(f"\n处理：{c['名称']}")
    print(f"  地址：{c['完整地址']}")

    # 旧坐标
    old = df[df["名称"] == c["名称"]][["经度", "纬度"]].values
    if len(old):
        print(f"  旧坐标：({old[0][0]}, {old[0][1]})")

    # 重新编码
    lng, lat = geocode_by_address(c["完整地址"], API_KEY)
    if lng:
        print(f"  新坐标：({lng}, {lat})")
        df.loc[df["名称"] == c["名称"], "经度"] = lng
        df.loc[df["名称"] == c["名称"], "纬度"] = lat
        df.loc[df["名称"] == c["名称"], "坐标来源"] = "地理编码(手动修正)"
    else:
        print(f"  ❌ 地理编码失败，请手动输入坐标")

    time.sleep(0.5)

# 保存
df.to_csv(FILE, index=False, encoding="utf-8-sig")
print("\n" + "=" * 60)
print(f"✅ 已保存修正结果至 {FILE}")
print("\n修正后完整清单：")
print(df[["名称", "所属区", "经度", "纬度", "坐标来源"]].to_string(index=False))
print("=" * 60)