"""
高德地理编码API：给未匹配的582条小区补经纬度
"""

import pandas as pd
import requests
import time
import random

# ── 配置 ──────────────────────────────────────────────
AMAP_KEY         = "dd68cbb1f89a85e7e069c97c56db5ec4"          # ← 替换成你的key
PATH_UNMATCHED   = r"D:\project222\xiaoqu_unmatched.csv"
PATH_MATCHED     = r"D:\project222\xiaoqu_matched.csv"
OUTPUT_GEOCODED  = r"D:\project222\xiaoqu_unmatched_geocoded.csv"
OUTPUT_FINAL     = r"D:\project222\xiaoqu_final.csv"     # 最终合并结果

# ── 读取未匹配数据 ────────────────────────────────────
df = pd.read_csv(PATH_UNMATCHED, encoding="utf-8-sig")
print(f"待编码：{len(df)}条")


def geocode(name, district, city="天津市", retries=3):
    """
    调用高德地理编码API
    返回 (经度, 纬度, 格式化地址) 或 (None, None, None)
    """
    # 查询关键词：小区名+区，提高精度
    keyword = f"{name}{district}"
    url = "https://restapi.amap.com/v3/geocode/geo"
    params = {
        "key":      AMAP_KEY,
        "address":  keyword,
        "city":     city,
        "output":   "json",
    }

    for attempt in range(retries):
        try:
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()

            if data.get("status") == "1" and data.get("geocodes"):
                geo = data["geocodes"][0]
                loc = geo.get("location", "")
                if loc:
                    lng, lat = loc.split(",")
                    addr = geo.get("formatted_address", "")
                    return float(lng), float(lat), addr

            return None, None, None

        except Exception as e:
            print(f"  请求异常（第{attempt+1}次）：{e}")
            time.sleep(2)

    return None, None, None


# ── 批量编码 ──────────────────────────────────────────
lngs, lats, addrs = [], [], []
failed_count = 0

for i, row in df.iterrows():
    name     = str(row["小区名称"]).strip()
    district = str(row["所属区"]).strip()

    lng, lat, addr = geocode(name, district)

    lngs.append(lng)
    lats.append(lat)
    addrs.append(addr)

    if lng:
        print(f"[{i+1}/{len(df)}] ✅ {name} → ({lng:.4f}, {lat:.4f})")
    else:
        failed_count += 1
        print(f"[{i+1}/{len(df)}] ❌ {name} 编码失败")

    # 随机延迟，避免超频
    time.sleep(random.uniform(0.3, 0.8))

    # 每100条保存一次
    if (i + 1) % 100 == 0:
        df_tmp = df.iloc[:i+1].copy()
        df_tmp["经度"] = lngs
        df_tmp["纬度"] = lats
        df_tmp["小区地址"] = addrs
        df_tmp.to_csv(OUTPUT_GEOCODED, index=False, encoding="utf-8-sig")
        print(f"\n💾 中间保存：{i+1}条\n")

df["经度"]    = lngs
df["纬度"]    = lats
df["小区地址"] = addrs
df["模糊匹配名称"] = ""
df["匹配相似度"]   = 0

df.to_csv(OUTPUT_GEOCODED, index=False, encoding="utf-8-sig")

success = sum(1 for x in lngs if x)
print(f"""
── 编码完成 ──
成功：{success}条（{success/len(df)*100:.1f}%）
失败：{failed_count}条
""")

# ── 合并三份数据：精确+模糊匹配 + 高德编码 ───────────────
print("── 合并最终数据 ──")
df_matched  = pd.read_csv(PATH_MATCHED,   encoding="utf-8-sig")
df_geocoded = pd.read_csv(OUTPUT_GEOCODED, encoding="utf-8-sig")

df_final = pd.concat([df_matched, df_geocoded], ignore_index=True)
df_final = df_final.drop_duplicates(subset=["小区名称", "所属区"])

# 检查坐标覆盖率
has_coord = df_final["经度"].notna() & df_final["纬度"].notna()
print(f"""
最终数据：{len(df_final)}条
有坐标：  {has_coord.sum()}条（{has_coord.sum()/len(df_final)*100:.1f}%）
无坐标：  {(~has_coord).sum()}条
""")

df_final.to_csv(OUTPUT_FINAL, index=False, encoding="utf-8-sig")
print(f"✅ 最终数据保存至：{OUTPUT_FINAL}")
