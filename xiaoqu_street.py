"""
高德逆地理编码：给小区补充街道信息
"""

import pandas as pd
import requests
import time
import random

AMAP_KEY = "dd68cbb1f89a85e7e069c97c56db5ec4"   # ← 替换

df = pd.read_csv(r"D:\project222\xiaoqu_final.csv", encoding="utf-8-sig")
print(f"总小区数：{len(df)}")

# 只处理有坐标的
df_valid = df[df["经度"].notna() & df["纬度"].notna()].copy()
print(f"有坐标的：{len(df_valid)}")


def regeo(lng, lat, retries=3):
    """逆地理编码，返回街道名称"""
    url = "https://restapi.amap.com/v3/geocode/regeo"
    params = {
        "key":      AMAP_KEY,
        "location": f"{lng},{lat}",
        "poitype":  "",
        "radius":   100,
        "extensions": "base",
        "output":   "json",
    }
    for attempt in range(retries):
        try:
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()
            if data.get("status") == "1":
                comp = data["regeocode"]["addressComponent"]
                township = comp.get("township", "")   # 街道/镇
                district = comp.get("district", "")   # 区
                return township, district
            else:
                print(f"  API错误：{data.get('info')}")
                return None, None
        except Exception as e:
            print(f"  请求异常（第{attempt+1}次）：{e}")
            time.sleep(2)
    return None, None


townships = []
districts = []
failed    = 0

for i, (idx, row) in enumerate(df_valid.iterrows()):
    township, district = regeo(row["经度"], row["纬度"])
    townships.append(township)
    districts.append(district)

    if township:
        if (i + 1) % 50 == 0:
            print(f"[{i+1}/{len(df_valid)}] ✅ {row['小区名称']} → {district} {township}")
    else:
        failed += 1
        print(f"[{i+1}/{len(df_valid)}] ❌ {row['小区名称']} 失败")

    # 避免QPS超限
    time.sleep(random.uniform(0.3, 0.6))

    # 每200条保存一次
    if (i + 1) % 200 == 0:
        df_valid.loc[df_valid.index[:i+1], "街道"] = townships
        df_valid.loc[df_valid.index[:i+1], "所属区_高德"] = districts
        df_valid.to_csv(r"D:\project222\xiaoqu_with_street_tmp.csv",
                        index=False, encoding="utf-8-sig")
        print(f"💾 中间保存：{i+1}条")

df_valid["街道"]      = townships
df_valid["所属区_高德"] = districts

# 合并回原始df
df = df.merge(
    df_valid[["小区名称", "经度", "纬度", "街道", "所属区_高德"]],
    on=["小区名称", "经度", "纬度"],
    how="left"
)

df.to_csv(r"D:\project222\xiaoqu_with_street.csv", index=False, encoding="utf-8-sig")

print(f"""
── 完成 ──
成功：{len(df_valid) - failed}条
失败：{failed}条
✅ 保存至 xiaoqu_with_street.csv
""")
