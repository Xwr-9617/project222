"""
街道质心地理编码
"""
import requests
import pandas as pd
import time

AMAP_KEY = "dd68cbb1f89a85e7e069c97c56db5ec4"  # ← 替换

df = pd.read_csv(r"D:\project222\street_elderly_ratio.csv", encoding="utf-8-sig")
df.columns = df.columns.str.strip()

results = []
for _, row in df.iterrows():
    name = row["街道名称"]
    district = row["所属区"]
    address = f"天津市{district}{name}"

    url = "https://restapi.amap.com/v3/geocode/geo"
    params = {
        "key": AMAP_KEY,
        "address": address,
        "city": "天津",
        "output": "json",
    }
    try:
        data = requests.get(url, params=params, timeout=10).json()
        if data["status"] == "1" and int(data["count"]) > 0:
            geo = data["geocodes"][0]
            lng, lat = geo["location"].split(",")
            level = geo.get("level", "")
            results.append({**row, "经度": float(lng), "纬度": float(lat), "解析精度": level})
            print(f"✅ {district}{name} → {level} ({lng}, {lat})")
        else:
            results.append({**row, "经度": None, "纬度": None, "解析精度": "失败"})
            print(f"❌ {district}{name} → 失败")
    except Exception as e:
        results.append({**row, "经度": None, "纬度": None, "解析精度": "异常"})
        print(f"❌ {district}{name} → 异常: {e}")

    time.sleep(0.35)

df_out = pd.DataFrame(results)
success = df_out["经度"].notna().sum()
print(f"\n总计：{len(df_out)}条  成功：{success}条")
print(f"\n解析精度分布：")
print(df_out["解析精度"].value_counts().to_string())

df_out.to_csv(r"D:\project222\street_with_coords.csv", index=False, encoding="utf-8-sig")
print(f"\n✅ 保存至 street_with_coords.csv")
