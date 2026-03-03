"""
菜市场POI抓取（含早市）- 与poi_market.csv对比版
"""

import requests
import pandas as pd
import time
import random

AMAP_KEY   = "dd68cbb1f89a85e7e069c97c56db5ec4"   # ← 替换
OUTPUT_DIR = r"D:\project222"

DISTRICTS = {
    "和平区": "120101",
    "河东区": "120102",
    "河西区": "120103",
    "南开区": "120104",
    "河北区": "120105",
    "红桥区": "120106",
}

KEYWORDS = [
    "菜市场", "农贸市场", "集贸市场",
    "生鲜市场", "便民蔬菜", "菜场",
    "惠民蔬菜", "平价菜", "早市",
]

TYPES = "060905|060100|060200"


def search_poi(keyword, poi_type, adcode, page=1):
    url = "https://restapi.amap.com/v3/place/text"
    params = {
        "key":        AMAP_KEY,
        "keywords":   keyword,
        "types":      poi_type,
        "city":       adcode,
        "citylimit":  "true",
        "output":     "json",
        "offset":     25,
        "page":       page,
        "extensions": "base",
    }
    try:
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
        if data.get("status") == "1":
            return data.get("pois", []), int(data.get("count", 0))
        else:
            print(f"    API错误：{data.get('info')}")
            return [], 0
    except Exception as e:
        print(f"    请求异常：{e}")
        return [], 0


def parse_pois(raw_pois, district_name):
    results = []
    for p in raw_pois:
        loc = p.get("location", "")
        lng, lat = loc.split(",") if "," in loc else (None, None)
        results.append({
            "poi_id": p.get("id", ""),
            "名称":   p.get("name", ""),
            "类型":   p.get("type", ""),
            "地址":   p.get("address", ""),
            "所属区": district_name,
            "经度":   float(lng) if lng else None,
            "纬度":   float(lat) if lat else None,
        })
    return results


def fetch_all(keyword, poi_type, dist_name, adcode):
    all_pois = []
    page = 1
    while True:
        pois, total = search_poi(keyword, poi_type, adcode, page)
        all_pois.extend(pois)
        if not pois or len(all_pois) >= total or page >= 40:
            break
        page += 1
        time.sleep(random.uniform(0.5, 1.0))
    return parse_pois(all_pois, dist_name)


# ── 主抓取 ────────────────────────────────────────────
print("抓取菜市场（含早市）")
print("=" * 50)

all_results = []
seen_ids    = set()

# 记录早市单独带来的新增
zaoши_new = []

for dist_name, adcode in DISTRICTS.items():
    dist_new = 0
    for kw in KEYWORDS:
        pois = fetch_all(kw, "060905|060100|060200", dist_name, adcode)
        new  = [p for p in pois if p["poi_id"] not in seen_ids]

        # 标记来源关键词
        for p in new:
            p["来源关键词"] = kw

        seen_ids.update(p["poi_id"] for p in new)
        all_results.extend(new)
        dist_new += len(new)

        if kw == "早市" and new:
            zaoши_new.extend(new)

        print(f"  [{dist_name}] {kw} → {len(pois)}条（新增{len(new)}条）")
        time.sleep(random.uniform(0.8, 1.5))

    print(f"  {dist_name}小计：{dist_new}条\n")

df_new = pd.DataFrame(all_results).drop_duplicates(subset=["poi_id"])
df_new.to_csv(rf"{OUTPUT_DIR}\poi_market_v2.csv", index=False, encoding="utf-8-sig")
print(f"✅ 含早市版保存至 poi_market_v2.csv，共{len(df_new)}条")

# ── 与旧版对比 ────────────────────────────────────────
print(f"\n{'='*50}")
print("与 poi_market.csv 对比")
print("=" * 50)

try:
    df_old = pd.read_csv(rf"{OUTPUT_DIR}\poi_market.csv", encoding="utf-8-sig")
    print(f"旧版（无早市）：{len(df_old)}条")
    print(f"新版（含早市）：{len(df_new)}条")
    print(f"净增加：        {len(df_new) - len(df_old)}条")

    # 早市新增的条目
    if zaoши_new:
        df_zaoshi = pd.DataFrame(zaoши_new)
        print(f"\n早市关键词新增：{len(df_zaoshi)}条")
        print("早市条目列表：")
        print(df_zaoshi[["名称", "所属区", "地址"]].to_string())
    else:
        print("\n早市关键词未带来新增条目")

    # 各区对比
    print("\n各区数量对比：")
    old_count = df_old["所属区"].value_counts()
    new_count = df_new["所属区"].value_counts()
    compare = pd.DataFrame({
        "旧版": old_count,
        "新版": new_count,
    }).fillna(0).astype(int)
    compare["增加"] = compare["新版"] - compare["旧版"]
    print(compare.to_string())

except FileNotFoundError:
    print("⚠️ 未找到 poi_market.csv，跳过对比")
