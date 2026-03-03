"""
高德逆地理编码 v2：修复中间保存bug，支持断点续跑
"""

import pandas as pd
import requests
import time
import random

AMAP_KEY = "dd68cbb1f89a85e7e069c97c56db5ec4"   # ← 替换

df = pd.read_csv(r"D:\project222\xiaoqu_final.csv", encoding="utf-8-sig")
df_valid = df[df["经度"].notna() & df["纬度"].notna()].copy()
df_valid = df_valid.reset_index(drop=True)

# 读取已有中间结果，断点续跑
try:
    df_tmp = pd.read_csv(r"D:\project222\xiaoqu_with_street_tmp.csv", encoding="utf-8-sig")
    done_count = df_tmp["街道"].notna().sum()
    print(f"读取中间结果：已完成{done_count}条，从第{done_count+1}条继续")
    # 已完成的结果
    result_dict = {}
    for _, row in df_tmp.iterrows():
        if pd.notna(row.get("街道")):
            key = (row["经度"], row["纬度"])
            result_dict[key] = (row["街道"], row.get("所属区_高德", ""))
except FileNotFoundError:
    done_count  = 0
    result_dict = {}
    print("未找到中间结果，从头开始")


def regeo(lng, lat, retries=3):
    url = "https://restapi.amap.com/v3/geocode/regeo"
    params = {
        "key":        AMAP_KEY,
        "location":   f"{lng},{lat}",
        "radius":     100,
        "extensions": "base",
        "output":     "json",
    }
    for attempt in range(retries):
        try:
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()
            if data.get("status") == "1":
                comp     = data["regeocode"]["addressComponent"]
                township = comp.get("township", "")
                district = comp.get("district", "")
                return township, district
            else:
                print(f"  API错误：{data.get('info')}")
                return None, None
        except Exception as e:
            print(f"  请求异常（第{attempt+1}次）：{e}")
            time.sleep(2)
    return None, None


failed = 0

for i, row in df_valid.iterrows():
    if i < done_count:
        continue   # 跳过已完成的

    lng, lat = row["经度"], row["纬度"]
    township, district = regeo(lng, lat)

    result_dict[(lng, lat)] = (township or "", district or "")

    if township:
        if (i + 1) % 50 == 0:
            print(f"[{i+1}/{len(df_valid)}] ✅ {row['小区名称']} → {district} {township}")
    else:
        failed += 1
        print(f"[{i+1}/{len(df_valid)}] ❌ {row['小区名称']} 失败")

    time.sleep(random.uniform(0.3, 0.6))

    # 每200条保存一次
    if (i + 1) % 200 == 0:
        df_save = df_valid.iloc[:i+1].copy()
        df_save["街道"]      = df_save.apply(
            lambda r: result_dict.get((r["经度"], r["纬度"]), ("", ""))[0], axis=1)
        df_save["所属区_高德"] = df_save.apply(
            lambda r: result_dict.get((r["经度"], r["纬度"]), ("", ""))[1], axis=1)
        df_save.to_csv(r"D:\project222\xiaoqu_with_street_tmp.csv",
                       index=False, encoding="utf-8-sig")
        print(f"💾 中间保存：{i+1}条")

# ── 最终保存 ─────────────────────────────────────────
df_valid["街道"]      = df_valid.apply(
    lambda r: result_dict.get((r["经度"], r["纬度"]), ("", ""))[0], axis=1)
df_valid["所属区_高德"] = df_valid.apply(
    lambda r: result_dict.get((r["经度"], r["纬度"]), ("", ""))[1], axis=1)

# 合并回原始df
df = df.merge(
    df_valid[["小区名称", "经度", "纬度", "街道", "所属区_高德"]],
    on=["小区名称", "经度", "纬度"],
    how="left"
)

df.to_csv(r"D:\project222\xiaoqu_with_street.csv", index=False, encoding="utf-8-sig")

success = sum(1 for v in result_dict.values() if v[0])
print(f"""
── 完成 ──
成功：{success}条
失败：{failed}条
✅ 保存至 xiaoqu_with_street.csv
""")
