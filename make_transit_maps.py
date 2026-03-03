# make_transit_maps.py
"""
公交可达性地图（对比步行版）
输出1：map_transit_interactive.html       folium交互式地图
输出2：map_transit_lisa_compare.png       公交vs步行LISA对比静态图（论文用）
输出3：map_transit_accessibility.png      四类公交可达性分布图
"""

import pandas as pd
import numpy as np
import folium
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

plt.rcParams["font.family"] = ["SimHei", "Microsoft YaHei", "Arial Unicode MS", "sans-serif"]
plt.rcParams["axes.unicode_minus"] = False

BASE = Path(r"D:\project222")

# ============================================================
# 读取数据
# ============================================================
transit = pd.read_csv(BASE / "transit_lisa_results.csv", encoding="utf-8-sig")
elder   = pd.read_csv(BASE / "bivariate_lisa_elder_results.csv", encoding="utf-8-sig")

# 步行LISA类型列合并进来
walk_type_cols = ["街道名称","所属区","综合可达性_type","公园_type","基层医疗_type","菜市场_type"]
walk_cols_exist = [c for c in walk_type_cols if c in elder.columns]
df = transit.merge(elder[walk_cols_exist], on=["街道名称","所属区"], how="left")

print(f"合并后街道数：{len(df)}")
print(f"列名：{[c for c in df.columns if 'type' in c]}")

# ============================================================
# LISA颜色与标签
# ============================================================
LISA_COLORS = {
    "HH": "#d7191c",
    "HL": "#fdae61",
    "LH": "#abd9e9",
    "LL": "#2c7bb6",
    "ns": "#cccccc",
}
LISA_LABEL = {
    "HH": "HH：高房价－高可达",
    "HL": "HL：高房价－低可达（空间错位）",
    "LH": "LH：低房价－高可达（公平分布）",
    "LL": "LL：低房价－低可达（双重剥夺）",
    "ns": "ns：不显著",
}

# ============================================================
# 1. folium 交互式地图（公交版，多图层）
# ============================================================
print("\n生成 folium 交互式地图...")

CENTER = [df["纬度"].mean(), df["经度"].mean()]
m = folium.Map(location=CENTER, zoom_start=12, tiles="CartoDB positron")

# ── 图层1：公交综合可达性气泡
fg_acc = folium.FeatureGroup(name="公交综合可达性（气泡）", show=True)
acc_max = df["公交_综合可达性"].max()
CMAP = plt.cm.RdYlGn

for _, row in df.iterrows():
    val = row["公交_综合可达性"] if pd.notna(row["公交_综合可达性"]) else 0
    norm_val = val / acc_max if acc_max > 0 else 0
    color = mcolors.to_hex(CMAP(norm_val))
    radius = 6 + norm_val * 14

    popup_html = f"""
    <div style='font-family:SimHei,sans-serif;width:230px'>
    <b>{row['街道名称']}</b>（{row['所属区']}）<br>
    公交综合可达性：{val:.4f}<br>
    公交基层医疗：{row.get('公交_基层医疗_Ai', 0):.6f}<br>
    公交三甲医院：{row.get('公交_三甲医院_Ai', 0):.6f}<br>
    公交公园：{row.get('公交_公园_Ai', 0):.6f}<br>
    公交菜市场：{row.get('公交_菜市场_Ai', 0):.6f}<br>
    均价中位数：{row.get('均价中位数', 'N/A'):,.0f} 元/㎡
    </div>
    """
    folium.CircleMarker(
        location=[row["纬度"], row["经度"]],
        radius=radius,
        color=color,
        fill=True,
        fill_color=color,
        fill_opacity=0.75,
        popup=folium.Popup(popup_html, max_width=260),
        tooltip=row["街道名称"]
    ).add_to(fg_acc)

fg_acc.add_to(m)

# ── 图层2：公交综合LISA
fg_lisa_transit = folium.FeatureGroup(name="公交LISA（均价×综合可达性）", show=False)
for _, row in df.iterrows():
    lisa_type = row.get("公交_综合可达性_type", "ns")
    if pd.isna(lisa_type):
        lisa_type = "ns"
    color = LISA_COLORS.get(lisa_type, "#cccccc")
    popup_html = f"""
    <div style='font-family:SimHei,sans-serif;width:230px'>
    <b>{row['街道名称']}</b>（{row['所属区']}）<br>
    公交LISA类型：<b>{lisa_type}</b><br>
    公交综合可达性：{row.get('公交_综合可达性', 0):.4f}<br>
    步行LISA类型：{row.get('综合可达性_type', 'N/A')}<br>
    均价中位数：{row.get('均价中位数', 'N/A'):,.0f} 元/㎡
    </div>
    """
    folium.CircleMarker(
        location=[row["纬度"], row["经度"]],
        radius=9,
        color="#333333",
        weight=0.8,
        fill=True,
        fill_color=color,
        fill_opacity=0.85,
        popup=folium.Popup(popup_html, max_width=260),
        tooltip=f"{row['街道名称']} 公交[{lisa_type}]"
    ).add_to(fg_lisa_transit)

fg_lisa_transit.add_to(m)

# ── 图层3：步行综合LISA（对比）
fg_lisa_walk = folium.FeatureGroup(name="步行LISA（均价×综合可达性）对比", show=False)
for _, row in df.iterrows():
    lisa_type = row.get("综合可达性_type", "ns")
    if pd.isna(lisa_type):
        lisa_type = "ns"
    color = LISA_COLORS.get(lisa_type, "#cccccc")
    popup_html = f"""
    <div style='font-family:SimHei,sans-serif;width:230px'>
    <b>{row['街道名称']}</b>（{row['所属区']}）<br>
    步行LISA类型：<b>{lisa_type}</b><br>
    公交LISA类型：{row.get('公交_综合可达性_type', 'N/A')}<br>
    均价中位数：{row.get('均价中位数', 'N/A'):,.0f} 元/㎡
    </div>
    """
    folium.CircleMarker(
        location=[row["纬度"], row["经度"]],
        radius=9,
        color="#333333",
        weight=0.8,
        fill=True,
        fill_color=color,
        fill_opacity=0.85,
        popup=folium.Popup(popup_html, max_width=260),
        tooltip=f"{row['街道名称']} 步行[{lisa_type}]"
    ).add_to(fg_lisa_walk)

fg_lisa_walk.add_to(m)

# ── 图层4：公交公园LISA
fg_park = folium.FeatureGroup(name="公交LISA（均价×公园可达性）", show=False)
for _, row in df.iterrows():
    lisa_type = row.get("公交_公园_type", "ns")
    if pd.isna(lisa_type):
        lisa_type = "ns"
    color = LISA_COLORS.get(lisa_type, "#cccccc")
    popup_html = f"""
    <div style='font-family:SimHei,sans-serif;width:230px'>
    <b>{row['街道名称']}</b>（{row['所属区']}）<br>
    公交公园LISA：<b>{lisa_type}</b><br>
    公交公园可达性：{row.get('公交_公园_Ai', 0):.6f}<br>
    步行公园LISA：{row.get('公园_type', 'N/A')}<br>
    均价中位数：{row.get('均价中位数', 'N/A'):,.0f} 元/㎡
    </div>
    """
    folium.CircleMarker(
        location=[row["纬度"], row["经度"]],
        radius=9,
        color="#333333",
        weight=0.8,
        fill=True,
        fill_color=color,
        fill_opacity=0.85,
        popup=folium.Popup(popup_html, max_width=260),
        tooltip=f"{row['街道名称']} 公交公园[{lisa_type}]"
    ).add_to(fg_park)

fg_park.add_to(m)

# ── 图例
legend_html = """
<div style="position:fixed; bottom:30px; left:30px; z-index:9999;
     background:white; padding:12px 16px; border-radius:8px;
     border:1px solid #ccc; font-size:13px; line-height:1.9;
     font-family:SimHei,sans-serif;">
  <b>LISA 类型（均价 × 可达性）</b><br>
  <span style="background:#d7191c;width:14px;height:14px;display:inline-block;border-radius:50%;margin-right:4px"></span> HH：高房价-高可达<br>
  <span style="background:#fdae61;width:14px;height:14px;display:inline-block;border-radius:50%;margin-right:4px"></span> HL：高房价-低可达<br>
  <span style="background:#abd9e9;width:14px;height:14px;display:inline-block;border-radius:50%;margin-right:4px"></span> LH：低房价-高可达<br>
  <span style="background:#2c7bb6;width:14px;height:14px;display:inline-block;border-radius:50%;margin-right:4px"></span> LL：低房价-低可达<br>
  <span style="background:#cccccc;width:14px;height:14px;display:inline-block;border-radius:50%;margin-right:4px"></span> ns：不显著
</div>
"""
m.get_root().html.add_child(folium.Element(legend_html))
folium.LayerControl(collapsed=False).add_to(m)

out_html = BASE / "map_transit_interactive.html"
m.save(str(out_html))
print(f"✅ folium交互地图：{out_html.name}")

# ============================================================
# 2. 静态对比图：公交vs步行 综合LISA（左右并排）
# ============================================================
print("\n生成公交vs步行LISA对比静态图...")

fig, axes = plt.subplots(1, 2, figsize=(16, 8))

PANELS = [
    ("综合可达性_type",    "（a）步行综合可达性\n双变量LISA（Moran's I=0.284, p=0.013）"),
    ("公交_综合可达性_type","（b）公交综合可达性\n双变量LISA（Moran's I=0.356, p=0.001）"),
]

for ax, (type_col, title) in zip(axes, PANELS):
    for qtype, color in LISA_COLORS.items():
        col_series = df.get(type_col, pd.Series(["ns"]*len(df)))
        mask = col_series.fillna("ns") == qtype
        sub = df[mask]
        if len(sub) == 0:
            continue
        ax.scatter(
            sub["经度"], sub["纬度"],
            c=color, s=120,
            edgecolors="#333333" if qtype != "ns" else "#aaaaaa",
            linewidths=0.7,
            label=f"{LISA_LABEL[qtype]} (n={len(sub)})",
            zorder=3 if qtype != "ns" else 2,
            alpha=1.0 if qtype != "ns" else 0.5
        )

    # 显著街道标注
    sig_mask = df.get(type_col, pd.Series(["ns"]*len(df))).fillna("ns") != "ns"
    for _, row in df[sig_mask].iterrows():
        ax.annotate(
            row["街道名称"],
            xy=(row["经度"], row["纬度"]),
            xytext=(5, 5), textcoords="offset points",
            fontsize=7.5, color="#111111",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.75, ec="none")
        )

    ax.set_title(title, fontsize=12, fontweight="bold", pad=10)
    ax.set_xlabel("经度", fontsize=10)
    ax.set_ylabel("纬度", fontsize=10)
    ax.tick_params(labelsize=8)
    ax.grid(True, alpha=0.15, linestyle="--")
    ax.legend(fontsize=8, loc="lower right", framealpha=0.9, edgecolor="#cccccc")

fig.suptitle("步行 vs 公交出行：均价×综合可达性双变量LISA空间分布对比\n（老年人口加权2SFCA，天津市中心六区）",
             fontsize=13, fontweight="bold", y=1.01)
plt.tight_layout()

out_compare = BASE / "map_transit_lisa_compare.png"
fig.savefig(str(out_compare), dpi=200, bbox_inches="tight", facecolor="white")
plt.close()
print(f"✅ 对比静态图：{out_compare.name}")

# ============================================================
# 3. 静态图：四类公交LISA（2×2）
# ============================================================
print("\n生成四类公交LISA静态图...")

PANELS4 = [
    ("公交_基层医疗_type", "（a）基层医疗\n(I=0.092, ns)"),
    ("公交_三甲医院_type", "（b）三甲医院\n(I=0.265, p=0.004)"),
    ("公交_公园_type",     "（c）公园绿地\n(I=0.383, p=0.002)"),
    ("公交_菜市场_type",   "（d）菜市场\n(I=0.361, p=0.002)"),
]

fig2, axes2 = plt.subplots(2, 2, figsize=(14, 12))
axes2 = axes2.flatten()

for ax, (type_col, title) in zip(axes2, PANELS4):
    for qtype, color in LISA_COLORS.items():
        col_series = df.get(type_col, pd.Series(["ns"]*len(df)))
        mask = col_series.fillna("ns") == qtype
        sub = df[mask]
        if len(sub) == 0:
            continue
        ax.scatter(
            sub["经度"], sub["纬度"],
            c=color, s=110,
            edgecolors="#333333" if qtype != "ns" else "#aaaaaa",
            linewidths=0.7,
            label=f"{LISA_LABEL[qtype]} (n={len(sub)})",
            zorder=3 if qtype != "ns" else 2,
            alpha=1.0 if qtype != "ns" else 0.5
        )

    # 显著街道标注
    sig_mask = df.get(type_col, pd.Series(["ns"]*len(df))).fillna("ns") != "ns"
    for _, row in df[sig_mask].iterrows():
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

fig2.suptitle("公交出行可达性双变量LISA分类（均价×各类设施）\n（老年人口加权2SFCA，高德Transit API，30分钟阈值）",
              fontsize=13, fontweight="bold", y=0.995)
plt.tight_layout(rect=[0, 0, 1, 0.97])

out_4panel = BASE / "map_transit_lisa_4panel.png"
fig2.savefig(str(out_4panel), dpi=200, bbox_inches="tight", facecolor="white")
plt.close()
print(f"✅ 四类公交LISA图：{out_4panel.name}")

# ============================================================
print(f"""
{'='*56}
✅ 全部地图生成完成：
  {out_html.name}     — 交互式地图（4图层）
  {out_compare.name}  — 步行vs公交对比图（论文Fig.4）
  {out_4panel.name}   — 四类公交LISA图（论文Fig.5）
{'='*56}
""")
