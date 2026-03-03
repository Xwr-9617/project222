"""
高德POI抓取 v4：text搜索 + adcode精确限区
"""

import requests
import pandas as pd
import time
import random

AMAP_KEY   = "dd68cbb1f89a85e7e069c97c56db5ec4"   # ← 替换
OUTPUT_DIR = r"D:\project222"

# 用adcode精确限定区域
DISTRICTS = {
    "和平区": "120101",
    "河东区": "120102",
    "河西区": "120103",
    "南开区": "120104",
    "河北区": "120105",
    "红桥区": "120106",
}

POI_TYPES = [
    {
        "name":     "社区卫生服务中心",
        "keywords": ["社区卫生服务中心", "社区卫生服务站", "社区医院"],
        "types":    "090101|090102",
        "output":   "poi_clinic.csv",
    },
    {
        "name":     "三甲医院",
        "keywords": ["医院"],
        "types":    "090100",
        "output":   "poi_hospital.csv",
    },
    {
        "name":     "公园绿地",
        "keywords": ["公园"],
        "types":    "110101|110104|110103",
        "output":   "poi_park.csv",
    },
    {
        "name":     "菜市场",
        "keywords": [
            "菜市场", "农贸市场", "集贸市场",
            "生鲜市场", "便民蔬菜", "菜场",
            "惠民蔬菜", "平价菜",
        ],
        "types":    "060905|060100|060200",
        "output":   "poi_market.csv",
    },
]


def search_poi(keyword, poi_type, adcode, page=1):
    """text搜索 + adcode限区"""
    url = "https://restapi.amap.com/v3/place/text"
    params = {
        "key":       AMAP_KEY,
        "keywords":  keyword,
        "types":     poi_type,
        "city":      adcode,      # 传adcode，高德能精确识别到区级
        "citylimit": "true",      # 严格限制在city范围内
        "output":    "json",
        "offset":    25,
        "page":      page,
        "extensions":"base",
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
    """翻页抓完某区某关键词所有POI"""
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


def fetch_facility(cfg):
    name     = cfg["name"]
    keywords = cfg["keywords"]
    poi_type = cfg["types"]

    print(f"\n{'='*50}")
    print(f"抓取：{name}")
    print(f"{'='*50}")

    all_results = []
    seen_ids    = set()

    for dist_name, adcode in DISTRICTS.items():
        dist_new = 0

        for kw in keywords:
            pois = fetch_all(kw, poi_type, dist_name, adcode)
            new  = [p for p in pois if p["poi_id"] not in seen_ids]
            seen_ids.update(p["poi_id"] for p in new)
            all_results.extend(new)
            dist_new += len(new)
            print(f"  [{dist_name}] {kw} → {len(pois)}条（新增{len(new)}条）")
            time.sleep(random.uniform(0.8, 1.5))  # 避免QPS超限

        print(f"  {dist_name}小计：{dist_new}条\n")

    df = pd.DataFrame(all_results).drop_duplicates(subset=["poi_id"])
    path = rf"{OUTPUT_DIR}\{cfg['output']}"
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"✅ {name}：共{len(df)}条 → {path}")
    return df


if __name__ == "__main__":
    summary = {}
    for cfg in POI_TYPES:
        df = fetch_facility(cfg)
        summary[cfg["name"]] = len(df)
        time.sleep(3)  # 换设施类型时多休息

    print(f"\n{'='*50}")
    print("抓取完成：")
    for k, v in summary.items():
        print(f"  {k}：{v}条")
    print(f"{'='*50}")
