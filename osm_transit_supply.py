# osm_transit_supply.py
# 只修改读取数据部分，其余不变

import pandas as pd
import numpy as np
import requests
import json
import matplotlib.pyplot as plt
from pathlib import Path
from scipy.stats import spearmanr
from libpysal.weights import KNN
from esda.moran import Moran_BV
from esda import Moran_Local_BV
import warnings
warnings.filterwarnings("ignore")

plt.rcParams["font.family"] = ["SimHei", "Microsoft YaHei", "Arial Unicode MS", "sans-serif"]
plt.rcParams["axes.unicode_minus"] = False

BASE = Path(r"D:\project222")

# ============================================================
# 读取数据（直接用transit，已含均价中位数）
# ============================================================
transit = pd.read_csv(BASE / "transit_lisa_results.csv", encoding="utf-8-sig")
elder   = pd.read_csv(BASE / "bivariate_lisa_elder_results.csv", encoding="utf-8-sig")

# 补充步行LISA类型列
walk_type_cols = ["街道名称", "综合可达性_type", "公园_type", "基层医疗_type", "菜市场_type"]
df = transit.merge(elder[walk_type_cols], on="街道名称", how="left")

print(f"街道数：{len(df)}")
print(f"均价中位数有效：{df['均价中位数'].notna().sum()} 个")

# ============================================================
# 读取OSM缓存（已下载）
# ============================================================
cache_file = BASE / "osm_transit_stops.json"
with open(cache_file) as f:
    osm_data = json.load(f)

stops = []
for elem in osm_data.get("elements", []):
    if elem["type"] == "node":
        tags = elem.get("tags", {})
        stops.append({
            "osm_id": elem["id"],
            "lat":    elem["lat"],
            "lon":    elem["lon"],
            "name":   tags.get("name", ""),
            "type":   tags.get("highway", tags.get("public_transport",
                      tags.get("railway", "unknown"))),
            "lines":  tags.get("route_ref", tags.get("ref", "")),
        })

stops_df = pd.DataFrame(stops)
print(f"公交站点：{len(stops_df)} 个")

# ============================================================
# 计算缓冲区内站点数/线路数
# ============================================================
def haversine(lon1, lat1, lon2, lat2):
    R = 6371000
    dlat = np.radians(lat2 - lat1)
    dlon = np.radians(lon2 - lon1)
    a = (np.sin(dlat/2)**2
         + np.cos(np.radians(lat1)) * np.cos(np.radians(lat2))
         * np.sin(dlon/2)**2)
    return R * 2 * np.arcsin(np.sqrt(a))

stop_lons  = stops_df["lon"].values
stop_lats  = stops_df["lat"].values
stop_lines = stops_df["lines"].values

for buf in [500, 800]:
    df[f"stops_{buf}m"] = 0
    df[f"lines_{buf}m"] = 0
    for i, row in df.iterrows():
        dists = haversine(row["经度"], row["纬度"], stop_lons, stop_lats)
        mask  = dists <= buf
        n_stops = mask.sum()
        all_lines = set()
        for line_str in stop_lines[mask]:
            if line_str:
                for l in str(line_str).split(";"):
                    l = l.strip()
                    if l:
                        all_lines.add(l)
        df.at[i, f"stops_{buf}m"] = n_stops
        df.at[i, f"lines_{buf}m"] = len(all_lines)

print("\n=== 缓冲区统计 ===")
print(df[["stops_500m","lines_500m","stops_800m","lines_800m"]].describe().round(1))

# ============================================================
# Spearman相关 + 双变量LISA
# ============================================================
valid = df.dropna(subset=["均价中位数"]).reset_index(drop=True)
print(f"\n有效街道（含房价）：{len(valid)} 个")

print("\n=== Spearman相关：公交供给密度 vs 房价 ===")
supply_cols = ["stops_500m","lines_500m","stops_800m","lines_800m"]
for col in supply_cols:
    rho, p = spearmanr(valid["均价中位数"], valid[col])
    print(f"  {col} vs 均价：ρ={rho:.3f}, p={p:.3f}")

print("\n=== 双变量LISA ===")
coords = list(zip(valid["经度"], valid["纬度"]))
w = KNN.from_array(coords, k=5)
w.transform = "r"

def standardize(x):
    return (x - x.mean()) / x.std()

price_z = standardize(valid["均价中位数"].values)

LISA_COLORS = {
    "HH": "#d7191c", "HL": "#fdae61",
    "LH": "#abd9e9", "LL": "#2c7bb6", "ns": "#cccccc"
}
LISA_LABEL = {
    "HH": "HH：高房价-高供给",
    "HL": "HL：高房价-低供给（空间错位）",
    "LH": "LH：低房价-高供给",
    "LL": "LL：低房价-低供给（双重剥夺）",
    "ns": "ns：不显著",
}

lisa_results = {}
for col in supply_cols:
    acc_z = standardize(valid[col].values)
    bv    = Moran_BV(price_z, acc_z, w, permutations=999)
    lbv   = Moran_Local_BV(price_z, acc_z, w, permutations=999)

    sig   = lbv.p_sim < 0.05
    quad  = lbv.q
    quad_labels = {1:"HH", 2:"LH", 3:"LL", 4:"HL"}
    types = [quad_labels.get(q,"ns") if sig[i] else "ns"
             for i, q in enumerate(quad)]
    valid[f"supply_{col}_type"] = types

    counts = pd.Series(types).value_counts()
    print(f"  {col}：全局I={bv.I:.3f}, p={bv.p_sim:.3f} | "
          f"HH={counts.get('HH',0)} HL={counts.get('HL',0)} "
          f"LH={counts.get('LH',0)} LL={counts.get('LL',0)}")
    lisa_results[col] = {"I": bv.I, "p": bv.p_sim}

valid.to_csv(BASE / "osm_supply_lisa.csv", index=False, encoding="utf-8-sig")

# ============================================================
# 出图：2×2 机制验证图
# ============================================================
PANELS = [
    ("supply_stops_500m_type", "stops_500m",
     f"（a）500m内公交站点数\n(I={lisa_results['stops_500m']['I']:.3f}, "
     f"p={lisa_results['stops_500m']['p']:.3f})"),
    ("supply_lines_500m_type", "lines_500m",
     f"（b）500m内公交线路数\n(I={lisa_results['lines_500m']['I']:.3f}, "
     f"p={lisa_results['lines_500m']['p']:.3f})"),
    ("supply_stops_800m_type", "stops_800m",
     f"（c）800m内公交站点数\n(I={lisa_results['stops_800m']['I']:.3f}, "
     f"p={lisa_results['stops_800m']['p']:.3f})"),
    ("supply_lines_800m_type", "lines_800m",
     f"（d）800m内公交线路数\n(I={lisa_results['lines_800m']['I']:.3f}, "
     f"p={lisa_results['lines_800m']['p']:.3f})"),
]

fig, axes = plt.subplots(2, 2, figsize=(14, 12))
axes = axes.flatten()

for ax, (type_col, val_col, title) in zip(axes, PANELS):
    for qtype, color in LISA_COLORS.items():
        mask = valid[type_col].fillna("ns") == qtype
        sub  = valid[mask]
        if len(sub) == 0:
            continue
        ax.scatter(
            sub["经度"], sub["纬度"],
            c=color, s=110,
            edgecolors="#333333" if qtype != "ns" else "#aaaaaa",
            linewidths=0.7,
            label=f"{LISA_LABEL[qtype]} (n={len(sub)})",
            zorder=3 if qtype != "ns" else 2,
            alpha=1.0 if qtype != "ns" else 0.45
        )
    sig_mask = valid[type_col].fillna("ns") != "ns"
    for _, row in valid[sig_mask].iterrows():
        ax.annotate(
            row["街道名称"],
            xy=(row["经度"], row["纬度"]),
            xytext=(5, 5), textcoords="offset points",
            fontsize=7, color="#111111",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.75, ec="none")
        )
    ax.set_title(title, fontsize=11, fontweight="bold", pad=8)
    ax.set_xlabel("经度", fontsize=9)
    ax.set_ylabel("纬度", fontsize=9)
    ax.tick_params(labelsize=8)
    ax.grid(True, alpha=0.15, linestyle="--")
    ax.legend(fontsize=7.5, loc="lower right", framealpha=0.9, edgecolor="#cccccc")

fig.suptitle(
    "公交站点/线路供给密度 × 房价双变量LISA（机制验证）\n"
    "（OSM数据，500m/800m步行缓冲区，天津市中心六区）",
    fontsize=13, fontweight="bold", y=0.995
)
plt.tight_layout(rect=[0, 0, 1, 0.97])
out_mech = BASE / "map_osm_supply_lisa.png"
fig.savefig(str(out_mech), dpi=200, bbox_inches="tight", facecolor="white")
plt.close()
print(f"✅ 机制验证图：{out_mech.name}")

# ── 散点图
fig2, axes2 = plt.subplots(1, 2, figsize=(12, 5))
for ax, (col, label) in zip(axes2, [
    ("stops_800m", "800m内公交站点数"),
    ("lines_800m", "800m内公交线路数")
]):
    rho, p = spearmanr(valid["均价中位数"], valid[col])
    ax.scatter(valid[col], valid["均价中位数"],
               c="#4575b4", alpha=0.7, s=60,
               edgecolors="white", linewidths=0.5)
    for _, row in valid.iterrows():
        ax.annotate(row["街道名称"], (row[col], row["均价中位数"]),
                    fontsize=6.5, alpha=0.6,
                    xytext=(3, 3), textcoords="offset points")
    ax.set_xlabel(label, fontsize=11)
    ax.set_ylabel("均价中位数（元/㎡）", fontsize=11)
    ax.set_title(f"ρ={rho:.3f}, p={p:.3f}", fontsize=11)
    ax.grid(True, alpha=0.2, linestyle="--")

fig2.suptitle("公交供给密度 vs 街道房价散点图", fontsize=13, fontweight="bold")
plt.tight_layout()
out_scatter = BASE / "map_osm_supply_scatter.png"
fig2.savefig(str(out_scatter), dpi=200, bbox_inches="tight", facecolor="white")
plt.close()
print(f"✅ 散点图：{out_scatter.name}")
print("\n✅ 全部完成")
