"""
可视化地图生成
输出1：map_interactive.html  folium交互式地图
输出2：map_static_accessibility.png  matplotlib静态图（论文用）
"""

import pandas as pd
import numpy as np
import folium
from folium.plugins import MarkerCluster
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.colors as mcolors
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

BASE_DIR = Path(r"D:\project222")

# ============================================================
# 读取数据
# ============================================================
street_main  = pd.read_csv(BASE_DIR / "street_analysis_main.csv",  encoding="utf-8-sig")
lisa_results = pd.read_csv(BASE_DIR / "bivariate_lisa_results.csv", encoding="utf-8-sig")

# 合并到一张工作表
df = street_main.merge(
    lisa_results[["街道名称","所属区"] + [c for c in lisa_results.columns if "_type" in c]],
    on=["街道名称","所属区"], how="left"
)

# 6个可达性沙漠街道（1500m阈值版本B仍为0）
DESERT_STREETS = [
    {"name": "和苑街道",    "dist": "红桥区", "lon": 117.1706, "lat": 39.1521, "pop": 5216,  "dist_km": 2.62},
    {"name": "上杭路街道",  "dist": "河东区", "lon": 117.2388, "lat": 39.1295, "pop": 13144, "dist_km": 2.33},
    {"name": "中山门街道",  "dist": "河东区", "lon": 117.2554, "lat": 39.1201, "pop": 17916, "dist_km": 1.80},
    {"name": "铁东路街道",  "dist": "河北区", "lon": 117.2106, "lat": 39.1601, "pop": 13918, "dist_km": 1.74},
    {"name": "双环村街道",  "dist": "红桥区", "lon": 117.1602, "lat": 39.1381, "pop": 8957,  "dist_km": 1.72},
    {"name": "二号桥街道",  "dist": "河东区", "lon": 117.2451, "lat": 39.1072, "pop": 12976, "dist_km": 1.52},
]

# ============================================================
# 1. folium 交互式地图
# ============================================================
print("生成 folium 交互式地图...")

CENTER = [39.13, 117.20]
m = folium.Map(location=CENTER, zoom_start=12, tiles="CartoDB positron")

# ── 图层1：综合可达性气泡（颜色=得分高低）
fg_acc = folium.FeatureGroup(name="综合可达性（气泡大小/颜色）", show=True)

acc_vals = df["综合可达性"].fillna(0)
acc_max  = acc_vals.max() if acc_vals.max() > 0 else 1

CMAP = plt.cm.RdYlGn
for _, row in df.iterrows():
    val = row["综合可达性"] if pd.notna(row["综合可达性"]) else 0
    norm_val = val / acc_max
    color = mcolors.to_hex(CMAP(norm_val))
    radius = 6 + norm_val * 14   # 6~20px

    popup_html = f"""
    <b>{row['街道名称']}</b>（{row['所属区']}）<br>
    综合可达性：{val:.3f}<br>
    菜市场：{row.get('菜市场_Ai', 0):.6f}<br>
    基层医疗：{row.get('基层医疗_Ai', 0):.3f}<br>
    三甲医院：{row.get('三甲医院_Ai', 0):.3f}<br>
    公园：{row.get('公园_Ai', 0):.3f}
    """
    folium.CircleMarker(
        location=[row["纬度"], row["经度"]],
        radius=radius,
        color=color,
        fill=True,
        fill_color=color,
        fill_opacity=0.75,
        popup=folium.Popup(popup_html, max_width=250),
        tooltip=row["街道名称"]
    ).add_to(fg_acc)

fg_acc.add_to(m)

# ── 图层2：双变量LISA分类（均价×综合可达性）
fg_lisa = folium.FeatureGroup(name="双变量LISA分类（均价×综合可达性）", show=False)

LISA_COLORS = {
    "HH": "#d7191c",   # 红：高房价-高可达
    "HL": "#fdae61",   # 橙：高房价-低可达（错位）
    "LH": "#abd9e9",   # 浅蓝：低房价-高可达（反马太）
    "LL": "#2c7bb6",   # 蓝：低房价-低可达
    "ns": "#cccccc",   # 灰：不显著
}

for _, row in df.iterrows():
    lisa_type = row.get("综合可达性_type", "ns")
    if pd.isna(lisa_type):
        lisa_type = "ns"
    color = LISA_COLORS.get(lisa_type, "#cccccc")

    popup_html = f"""
    <b>{row['街道名称']}</b>（{row['所属区']}）<br>
    LISA类型：<b>{lisa_type}</b><br>
    综合可达性：{row.get('综合可达性', 0):.3f}<br>
    均价（中位数）：{row.get('均价中位数', 'N/A')}
    """ if "均价中位数" in df.columns else f"""
    <b>{row['街道名称']}</b>（{row['所属区']}）<br>
    LISA类型：<b>{lisa_type}</b>
    """

    folium.CircleMarker(
        location=[row["纬度"], row["经度"]],
        radius=9,
        color="#333333",
        weight=0.8,
        fill=True,
        fill_color=color,
        fill_opacity=0.85,
        popup=folium.Popup(popup_html, max_width=250),
        tooltip=f"{row['街道名称']} [{lisa_type}]"
    ).add_to(fg_lisa)

fg_lisa.add_to(m)

# ── 图层3：6个可达性沙漠（特殊标注）
fg_desert = folium.FeatureGroup(name="⚠ 可达性沙漠街道（6个）", show=True)

for d in DESERT_STREETS:
    popup_html = f"""
    <b>⚠ 可达性沙漠：{d['name']}</b><br>
    所属区：{d['dist']}<br>
    65岁以上老年人：{d['pop']:,}人<br>
    距最近供给点：{d['dist_km']} km<br>
    <i>在1500m扩展阈值下，四类设施可达性均为0</i>
    """
    folium.Marker(
        location=[d["lat"], d["lon"]],
        popup=folium.Popup(popup_html, max_width=280),
        tooltip=f"⚠ {d['name']}",
        icon=folium.Icon(color="black", icon="exclamation-sign", prefix="glyphicon")
    ).add_to(fg_desert)

fg_desert.add_to(m)

# ── 图例（HTML插入）
legend_html = """
<div style="position:fixed; bottom:30px; left:30px; z-index:9999;
     background:white; padding:12px 16px; border-radius:8px;
     border:1px solid #ccc; font-size:13px; line-height:1.8;">
  <b>LISA 类型（均价 × 综合可达性）</b><br>
  <span style="background:#d7191c;width:14px;height:14px;display:inline-block;border-radius:50%;"></span> HH：高房价-高可达<br>
  <span style="background:#fdae61;width:14px;height:14px;display:inline-block;border-radius:50%;"></span> HL：高房价-低可达（错位）<br>
  <span style="background:#abd9e9;width:14px;height:14px;display:inline-block;border-radius:50%;"></span> LH：低房价-高可达<br>
  <span style="background:#2c7bb6;width:14px;height:14px;display:inline-block;border-radius:50%;"></span> LL：低房价-低可达<br>
  <span style="background:#cccccc;width:14px;height:14px;display:inline-block;border-radius:50%;"></span> ns：不显著<br>
  <hr style="margin:6px 0;">
  <span>⚠</span> 可达性沙漠街道（6个）
</div>
"""
m.get_root().html.add_child(folium.Element(legend_html))

folium.LayerControl(collapsed=False).add_to(m)

out_html = BASE_DIR / "map_interactive.html"
m.save(str(out_html))
print(f"✅ folium地图已输出：{out_html}")

# ============================================================
# 2. matplotlib 静态图（论文用，2×2分图）
# ============================================================
print("\n生成 matplotlib 静态地图...")

plt.rcParams["font.family"] = ["SimHei", "Microsoft YaHei", "Arial Unicode MS", "sans-serif"]
plt.rcParams["axes.unicode_minus"] = False

PANELS = [
    ("菜市场_Ai",   "菜市场可达性"),
    ("公园_Ai",     "公园可达性"),
    ("基层医疗_Ai", "基层医疗可达性"),
    ("三甲医院_Ai", "三甲医院可达性"),
]

fig, axes = plt.subplots(2, 2, figsize=(14, 12))
axes = axes.flatten()

for ax, (col, title) in zip(axes, PANELS):
    vals = df[col].fillna(0).values
    vmax = np.percentile(vals[vals > 0], 95) if (vals > 0).sum() > 0 else 1

    sc = ax.scatter(
        df["经度"], df["纬度"],
        c=vals,
        cmap="RdYlGn",
        s=80,
        vmin=0, vmax=vmax,
        edgecolors="#555555",
        linewidths=0.4,
        alpha=0.9,
        zorder=3
    )

    # 可达性=0街道用"×"标注
    zero_mask = vals == 0
    ax.scatter(
        df.loc[zero_mask, "经度"],
        df.loc[zero_mask, "纬度"],
        marker="x", s=40, c="gray", linewidths=1.2,
        zorder=4, label="可达性=0"
    )

    # 6个沙漠街道标注
    for d in DESERT_STREETS:
        ax.plot(d["lon"], d["lat"], "v", ms=10, color="#222222", zorder=5)
        ax.annotate(
            d["name"].replace("街道", ""),
            xy=(d["lon"], d["lat"]),
            xytext=(4, 4), textcoords="offset points",
            fontsize=7, color="#222222",
            zorder=6
        )

    plt.colorbar(sc, ax=ax, shrink=0.7, label="可达性得分")
    ax.set_title(title, fontsize=13, fontweight="bold", pad=8)
    ax.set_xlabel("经度", fontsize=9)
    ax.set_ylabel("纬度", fontsize=9)
    ax.tick_params(labelsize=8)

    # 图例
    legend_handles = [
        mpatches.Patch(color="gray", label="可达性=0"),
        plt.Line2D([0],[0], marker="v", color="#222222",
                   markersize=8, linestyle="None", label="可达性沙漠（6个）"),
    ]
    ax.legend(handles=legend_handles, fontsize=8, loc="lower right")

fig.suptitle("天津市中心六区老年人公共服务步行可达性空间分布", fontsize=15, fontweight="bold", y=1.01)
plt.tight_layout()

out_png = BASE_DIR / "map_static_accessibility.png"
fig.savefig(str(out_png), dpi=200, bbox_inches="tight")
plt.close()
print(f"✅ 静态地图已输出：{out_png}")

# ── 额外：LISA分类静态图（综合可达性，论文Fig.X）
print("\n生成 LISA 分类静态地图...")
fig2, ax2 = plt.subplots(figsize=(9, 8))

LISA_COLORS_MPL = {
    "HH": "#d7191c",
    "HL": "#fdae61",
    "LH": "#abd9e9",
    "LL": "#2c7bb6",
    "ns": "#cccccc",
}

for lisa_type, color in LISA_COLORS_MPL.items():
    mask = df.get("综合可达性_type", pd.Series(["ns"]*len(df))) == lisa_type
    sub = df[mask]
    label_map = {
        "HH": "HH：高房价-高可达",
        "HL": "HL：高房价-低可达（错位）",
        "LH": "LH：低房价-高可达（反马太）",
        "LL": "LL：低房价-低可达",
        "ns": "ns：不显著",
    }
    ax2.scatter(sub["经度"], sub["纬度"],
                c=color, s=100, edgecolors="#333333",
                linewidths=0.6, label=label_map[lisa_type],
                zorder=3, alpha=0.9)

# 沙漠街道
for d in DESERT_STREETS:
    ax2.plot(d["lon"], d["lat"], "v", ms=12, color="#111111", zorder=5)
    ax2.annotate(
        d["name"].replace("街道",""),
        xy=(d["lon"], d["lat"]),
        xytext=(5, 5), textcoords="offset points",
        fontsize=8, fontweight="bold", color="#111111", zorder=6
    )

ax2.set_title("双变量LISA分类（均价 × 综合可达性）\n含可达性沙漠街道标注",
              fontsize=13, fontweight="bold")
ax2.set_xlabel("经度", fontsize=10)
ax2.set_ylabel("纬度", fontsize=10)
ax2.legend(fontsize=9, loc="lower right", framealpha=0.9)
plt.tight_layout()

out_lisa_png = BASE_DIR / "map_static_lisa.png"
fig2.savefig(str(out_lisa_png), dpi=200, bbox_inches="tight")
plt.close()
print(f"✅ LISA静态地图已输出：{out_lisa_png}")

print("\n全部完成！输出文件：")
print(f"  {out_html.name}           — folium交互式地图")
print(f"  {out_png.name}  — 四类设施可达性静态图（论文用）")
print(f"  {out_lisa_png.name}       — LISA分类静态图（论文用）")
