import requests
import pandas as pd
import time

AMAP_KEY = "dd68cbb1f89a85e7e069c97c56db5ec4"  # ← 替换

# 需要修正的8个街道，用辖区内标志性地址定位质心
FIXES = [
    # (街道名称, 所属区, 修正地址)
    ("天津铁厂街道", "河东区", "天津市河东区成林道与津塘路交口"),      # 铁厂街道核心区域
    ("越秀路街道",   "河西区", "天津市河西区越秀路与利民道交口"),
    ("友谊路街道",   "河西区", "天津市河西区友谊路与黑牛城道交口"),
    ("天塔街道",     "河西区", "天津市河西区天塔街道天津电视塔附近"),
    ("尖山街道",     "河西区", "天津市河西区尖山路与洞庭路交口"),
    ("东海街道",     "河西区", "天津市河西区东海路与宾馆南道交口"),
    ("梅江街道",     "河西区", "天津市河西区珠江道与友谊南路交口"),
    ("太湖路街道",   "河西区", "天津市河西区太湖路与气象台路交口"),
]

df = pd.read_csv(r"D:\project222\street_with_coords.csv", encoding="utf-8-sig")
df.columns = df.columns.str.strip()

for name, district, address in FIXES:
    url = "https://restapi.amap.com/v3/geocode/geo"
    params = {"key": AMAP_KEY, "address": address, "city": "天津", "output": "json"}
    try:
        data = requests.get(url, params=params, timeout=10).json()
        if data["status"] == "1" and int(data["count"]) > 0:
            geo = data["geocodes"][0]
            lng, lat = geo["location"].split(",")
            df.loc[df["街道名称"] == name, "经度"] = float(lng)
            df.loc[df["街道名称"] == name, "纬度"] = float(lat)
            df.loc[df["街道名称"] == name, "解析精度"] = "手动修正"
            print(f"✅ {name} → ({lng}, {lat})")
        else:
            print(f"❌ {name} → 失败")
    except Exception as e:
        print(f"❌ {name} → 异常: {e}")
    time.sleep(0.35)

# 验证重叠是否清除
df["坐标key"] = df["经度"].round(4).astype(str) + "_" + df["纬度"].round(4).astype(str)
dup = df[df.duplicated(subset=["坐标key"], keep=False)]
print(f"\n修正后坐标重叠：{len(dup)}条")
if len(dup) > 0:
    print(dup[["街道名称", "所属区", "坐标key"]].to_string())

df = df.drop(columns=["坐标key"])
df.to_csv(r"D:\project222\street_with_coords.csv", index=False, encoding="utf-8-sig")
print(f"\n✅ 已更新 street_with_coords.csv")
