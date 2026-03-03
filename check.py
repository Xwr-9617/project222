"""
手动名单地理编码：43个菜市场 → 坐标
"""
import requests
import pandas as pd
import time

AMAP_KEY = "dd68cbb1f89a85e7e069c97c56db5ec4"  # ← 替换

MARKETS = [
    # 和平区
    ("福安菜市场",         "和平区", "建物大街312号"),
    ("绵阳道菜市场",       "和平区", "绵阳道与昆明路交口"),
    ("贵阳路副食综合商场", "和平区", "贵阳路"),
    ("长春道菜市场",       "和平区", "赤峰道26号"),
    ("宜昌道菜市场",       "和平区", "宜昌道21号"),
    ("云南路菜市场",       "和平区", "云南路与营口道交口"),
    # 河东区
    ("大直沽菜市场",       "河东区", "津塘路荐福观音寺对面"),
    ("大王庄菜市场",       "河东区", "北长路11号"),
    ("阳安里菜市场",       "河东区", "阳安里"),
    ("富民路社区菜市场",   "河东区", "国泰路"),
    ("朝阳菜市场",         "河东区", "津塘路175号"),
    ("阳光菜市场",         "河东区", "晨阳道晨阳花园东北角"),
    ("万东路菜市场",       "河东区", "万东路"),
    # 河西区
    ("越秀菜市场",         "河西区", "利民道94号"),
    ("美丽菜市场",         "河西区", "三水道"),
    ("新世纪菜市场",       "河西区", "新世纪菜市场天津河西区"),
    ("宸塘锦苑菜市场",     "河西区", "宸塘锦苑"),
    ("郁江道菜市场",       "河西区", "郁江道"),
    ("友谊菜市场",         "河西区", "友谊菜市场天津河西区"),
    ("梅江菜市场",         "河西区", "梅江菜市场天津河西区"),
    ("永安菜市场",         "河西区", "永安菜市场天津河西区"),
    # 南开区
    ("体育中心菜市场",     "南开区", "体育中心菜市场天津南开区"),
    ("万德庄菜市场",       "南开区", "万德庄大街"),
    ("四季村菜市场",       "南开区", "卫津路92号"),
    ("荣迁里菜市场",       "南开区", "荣迁东里15号楼"),
    ("平湖路菜市场",       "南开区", "平湖路12号"),
    ("云阳菜市场",         "南开区", "云阳道10号"),
    ("罗江菜市场",         "南开区", "雅安道22号"),
    ("广开街菜市场",       "南开区", "广开街菜市场天津南开区"),
    # 河北区
    ("中山路菜市场",       "河北区", "中山路菜市场天津河北区"),
    ("金蕾菜市场",         "河北区", "金蕾菜市场天津河北区"),
    ("幸福道商业街菜市场", "河北区", "王串场三号路"),
    ("泰来嘉园菜市场",     "河北区", "新开河街泰来嘉园"),
    ("泰兴路菜市场",       "河北区", "真理道与泰兴路交口"),
    ("庆安街菜市场",       "河北区", "庆安街与建国道交口"),
    ("南口路菜市场",       "河北区", "南口路菜市场天津河北区"),
    # 红桥区
    ("惠灵顿菜市场",       "红桥区", "小伙巷河庭花苑二期底商"),
    ("一号路菜市场",       "红桥区", "丁字沽一号路与勤俭道交口"),
    ("芥园道菜市场",       "红桥区", "芥园道菜市场天津红桥区"),
    ("西北角菜市场",       "红桥区", "西北角菜市场天津红桥区"),
    ("旺海菜市场",         "红桥区", "河北大街111号"),
    ("清源道菜市场",       "红桥区", "丁字沽凤城楼"),
    ("佳园里菜市场",       "红桥区", "佳园里菜市场天津红桥区"),
]


def geocode(name, district, address):
    """高德地址解析"""
    # 先用名称直接搜索
    url = "https://restapi.amap.com/v3/place/text"
    params = {
        "key":      AMAP_KEY,
        "keywords": f"天津{district}{name}",
        "city":     "天津",
        "citylimit":"true",
        "offset":   5,
        "page":     1,
        "output":   "json",
    }
    try:
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
        if data.get("status") == "1" and data.get("pois"):
            poi  = data["pois"][0]
            loc  = poi["location"].split(",")
            return float(loc[0]), float(loc[1]), poi.get("address", ""), "搜索命中"
    except Exception:
        pass

    # 备用：地址解析
    url2 = "https://restapi.amap.com/v3/geocode/geo"
    params2 = {
        "key":     AMAP_KEY,
        "address": f"天津市{district}{address}",
        "city":    "天津",
        "output":  "json",
    }
    try:
        resp = requests.get(url2, params=params2, timeout=10)
        data = resp.json()
        if data.get("status") == "1" and data.get("geocodes"):
            loc = data["geocodes"][0]["location"].split(",")
            return float(loc[0]), float(loc[1]), address, "地址解析"
    except Exception:
        pass

    return None, None, address, "失败"


results = []
for name, district, addr in MARKETS:
    lng, lat, ret_addr, method = geocode(name, district, addr)
    results.append({
        "名称":   name,
        "所属区": district,
        "地址":   addr,
        "返回地址": ret_addr,
        "经度":   lng,
        "纬度":   lat,
        "方法":   method,
    })
    status = "✅" if lng else "❌"
    print(f"{status} {district} {name} → {method} ({lng}, {lat})")
    time.sleep(0.4)

df = pd.DataFrame(results)
success = df["经度"].notna().sum()
print(f"\n成功：{success}/{len(df)}条")
print(f"失败：{df[df['经度'].isna()]['名称'].tolist()}")

df.to_csv(r"D:\project222\poi_market_manual.csv", index=False, encoding="utf-8-sig")
print("✅ 保存至 poi_market_manual.csv")
