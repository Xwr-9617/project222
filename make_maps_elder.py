"""
基于老年人口加权2SFCA结果重新生成地图
输入：bivariate_lisa_elder_results.csv
输出：map_static_accessibility_elder.png
      map_static_lisa_elder.png
      map_interactive_elder.html
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
import json
import warnings
warnings.filterwarnings("ignore")

plt.rcParams["font.family"] = ["SimHei", "Microsoft YaHei", "sans-serif"]
plt.rcParams["axes.unicode_minus"] = False

from pathlib import Path
BASE_DIR = Path(r"D:\project222")

# ── 读取数据 ────────────────────────────────────────────────
df = pd.read_csv(BASE_DIR / "bivariate_lisa_elder_results.csv", encoding="utf-8-sig")
print(f"数据加载：{len(df)}个街道")
print(f"列名：{df.columns.tolist()}")

# 坐标列
LON, LAT = "经度", "纬度"

# 可达性列
ACC_COLS = {
    "基层医疗": "基层医疗_Ai",
    "三甲医院": "三甲医院_Ai",
    "公园":     "公园_Ai",
    "菜市场":   "菜市场_Ai",
}

# LISA类型列
LISA_COLS = {
    "基层医疗": "基层医疗_type",
    "三甲医院": "三甲医院_type",
    "公园":     "公园_type",
    "菜市场":   "菜市场_type",
}

# ── 颜色配置 ────────────────────────────────────────────────
LISA_COLORS = {
    "HH": "#d7191c",   # 红：高房价-高可达
    "HL": "#fdae61",   # 橙：高房价-低可达
    "LH": "#abd9e9",   # 浅蓝：低房价-高可达
    "LL": "#2c7bb6",   # 深蓝：低房价-低可达
    "ns": "#eeeeee",   # 灰：不显著
}

DISTRICT_COLORS = {
    "和平区": "#e41a1c",
    "河东区": "#ff7f00",
    "河西区": "#4daf4a",
    "南开区": "#984ea3",
    "河北区": "#377eb8",
    "红桥区": "#a65628",
}

# ============================================================
# 图1：四类设施可达性分布图（2×2）
# ============================================================
print("\n绘制图1：四类设施可达性分布图...")

fig, axes = plt.subplots(2, 2, figsize=(14, 12))
axes = axes.flatten()

fac_list = ["基层医疗", "三甲医院", "公园", "菜市场"]
fac_labels = ["(a) 基层医疗可达性", "(b) 三甲医院可达性",
              "(c) 公园绿地可达性", "(d) 菜市场可达性"]

for idx, (fac, label) in enumerate(zip(fac_list, fac_labels)):
    ax = axes[idx]
    col = ACC_COLS[fac]

    vals = df[col].values
    vmin, vmax = vals.min(), vals.max()
    norm = Normalize(vmin=vmin, vmax=vmax)
    cmap = plt.cm.YlOrRd

    # 按区分组绘制
    for district, grp in df.groupby("所属区"):
        ax.scatter(
            grp[LON], grp[LAT],
            c=grp[col].values,
            cmap=cmap, norm=norm,
            s=120, edgecolors="white", linewidths=0.5,
            zorder=3
        )

    # 添加街道名标注（只标注极值）
    top2 = df.nlargest(2, col)
    bot2 = df.nsmallest(2, col)
    for _, row in pd.concat([top2, bot2]).iterrows():
        ax.annotate(
            row["街道名称"],
            xy=(row[LON], row[LAT]),
            xytext=(4, 4), textcoords="offset points",
            fontsize=6, color="#333333",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.6, ec="none")
        )

    # 添加区标签
    for district, grp in df.groupby("所属区"):
        cx, cy = grp[LON].mean(), grp[LAT].mean()
        ax.text(cx, cy, district.replace("区",""), fontsize=7,
                ha="center", va="center", color=DISTRICT_COLORS.get(district,"gray"),
                fontweight="bold", alpha=0.4)

    # colorbar
    sm = ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, ax=ax, shrink=0.7, pad=0.02)
    cb.set_label("可达性 Ai", fontsize=8)
    cb.ax.tick_params(labelsize=7)

    ax.set_title(label, fontsize=12, fontweight="bold", pad=8)
    ax.set_xlabel("经度", fontsize=8)
    ax.set_ylabel("纬度", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.grid(True, alpha=0.2, linestyle="--")

    # 零可达性街道数注释
    n_zero = (df[col] == 0).sum()
    if n_zero > 0:
        ax.text(0.02, 0.02, f"不可达街道：{n_zero}个",
                transform=ax.transAxes, fontsize=7, color="gray",
                va="bottom")

fig.suptitle("天津六区老年人公共服务步行可达性分布\n（老年人口加权2SFCA，步行15分钟阈值）",
             fontsize=13, fontweight="bold", y=0.98)
plt.tight_layout(rect=[0, 0, 1, 0.96])
out1 = BASE_DIR / "map_static_accessibility_elder.png"
plt.savefig(out1, dpi=300, bbox_inches="tight", facecolor="white")
plt.close()
print(f"✅ {out1.name}")

# ============================================================
# 图2：双变量LISA分类图（2×2）
# ============================================================
print("\n绘制图2：双变量LISA分类图...")

fig, axes = plt.subplots(2, 2, figsize=(14, 12))
axes = axes.flatten()

for idx, (fac, label) in enumerate(zip(fac_list, fac_labels)):
    ax = axes[idx]
    type_col = f"{fac}_type"

    if type_col not in df.columns:
        ax.text(0.5, 0.5, f"{type_col}\n列不存在",
                transform=ax.transAxes, ha="center")
        continue

    # 按LISA类型分组绘制
    for qtype, color in LISA_COLORS.items():
        sub = df[df[type_col] == qtype]
        if len(sub) == 0:
            continue
        ax.scatter(
            sub[LON], sub[LAT],
            c=color, s=130,
            edgecolors="white" if qtype != "ns" else "#cccccc",
            linewidths=0.8,
            label=f"{qtype} (n={len(sub)})",
            zorder=3 if qtype != "ns" else 2,
            alpha=1.0 if qtype != "ns" else 0.6
        )

    # 显著街道标注
    sig = df[df[type_col] != "ns"]
    for _, row in sig.iterrows():
        ax.annotate(
            row["街道名称"],
            xy=(row[LON], row[LAT]),
            xytext=(4, 4), textcoords="offset points",
            fontsize=6.5, color="#222222",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.7, ec="none")
        )

    ax.set_title(label.replace("可达性", "双变量LISA"),
                 fontsize=12, fontweight="bold", pad=8)
    ax.set_xlabel("经度", fontsize=8)
    ax.set_ylabel("纬度", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.grid(True, alpha=0.2, linestyle="--")
    ax.legend(fontsize=7, loc="lower left",
              framealpha=0.8, edgecolor="#cccccc")

# 统一图例说明
legend_elements = [
    mpatches.Patch(color=LISA_COLORS["HH"], label="HH：高房价－高可达（正向集聚）"),
    mpatches.Patch(color=LISA_COLORS["HL"], label="HL：高房价－低可达（空间悖论）"),
    mpatches.Patch(color=LISA_COLORS["LH"], label="LH：低房价－高可达（公平分布）"),
    mpatches.Patch(color=LISA_COLORS["LL"], label="LL：低房价－低可达（双重剥夺）"),
    mpatches.Patch(color=LISA_COLORS["ns"], label="ns：不显著"),
]
fig.legend(handles=legend_elements,
           loc="lower center", ncol=3,
           fontsize=9, framealpha=0.9,
           bbox_to_anchor=(0.5, -0.02))

fig.suptitle("天津六区房价与老年人公共服务可达性双变量LISA分析\n（老年人口加权2SFCA）",
             fontsize=13, fontweight="bold", y=0.98)
plt.tight_layout(rect=[0, 0.06, 1, 0.96])
out2 = BASE_DIR / "map_static_lisa_elder.png"
plt.savefig(out2, dpi=300, bbox_inches="tight", facecolor="white")
plt.close()
print(f"✅ {out2.name}")

# ============================================================
# 图3：交互式HTML地图
# ============================================================
print("\n绘制图3：交互式HTML地图...")

try:
    import folium
    from folium.plugins import GroupedLayerControl

    center_lat = df[LAT].mean()
    center_lon = df[LON].mean()

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12,
        tiles="CartoDB positron"
    )

    # 颜色归一化函数
    def val_to_hex(val, vmin, vmax, cmap_name="YlOrRd"):
        import matplotlib.cm as cm
        import matplotlib.colors as mcolors
        cmap = cm.get_cmap(cmap_name)
        norm_val = (val - vmin) / (vmax - vmin) if vmax > vmin else 0
        rgba = cmap(norm_val)
        return mcolors.to_hex(rgba)

    # 四类可达性图层
    for fac in fac_list:
        col = ACC_COLS[fac]
        vmin, vmax = df[col].min(), df[col].max()
        fg = folium.FeatureGroup(name=f"可达性：{fac}", show=(fac=="综合可达性"))

        for _, row in df.iterrows():
            color = val_to_hex(row[col], vmin, vmax)
            popup_html = f"""
            <div style='font-family:SimHei,sans-serif;width:200px'>
            <b>{row['街道名称']}</b>（{row['所属区']}）<br>
            {fac}可达性：{row[col]:.6f}<br>
            均价中位数：{row.get('均价中位数', 'N/A'):,.0f} 元/㎡<br>
            老年人口：{row.get('65岁以上', 'N/A'):,} 人<br>
            LISA类型：{row.get(f'{fac}_type', 'N/A')}
            </div>
            """
            folium.CircleMarker(
                location=[row[LAT], row[LON]],
                radius=10,
                color="white",
                weight=1,
                fill=True,
                fill_color=color,
                fill_opacity=0.85,
                popup=folium.Popup(popup_html, max_width=220),
                tooltip=f"{row['街道名称']} | {fac}：{row[col]:.5f}"
            ).add_to(fg)
        fg.add_to(m)

    # LISA类型图层
    lisa_fg = folium.FeatureGroup(name="双变量LISA（综合可达性）", show=False)
    type_col = "综合可达性_type"
    if type_col not in df.columns:
        type_col = [c for c in df.columns if "type" in c][-1]

    for _, row in df.iterrows():
        qtype = row.get(type_col, "ns")
        color = LISA_COLORS.get(qtype, "#eeeeee")
        popup_html = f"""
        <div style='font-family:SimHei,sans-serif;width:200px'>
        <b>{row['街道名称']}</b>（{row['所属区']}）<br>
        LISA类型：<b style='color:{color}'>{qtype}</b><br>
        均价中位数：{row.get('均价中位数', 'N/A'):,.0f} 元/㎡<br>
        综合可达性：{row.get('综合可达性', 0):.5f}
        </div>
        """
        folium.CircleMarker(
            location=[row[LAT], row[LON]],
            radius=10,
            color="white",
            weight=1,
            fill=True,
            fill_color=color,
            fill_opacity=0.9,
            popup=folium.Popup(popup_html, max_width=220),
            tooltip=f"{row['街道名称']} | {qtype}"
        ).add_to(lisa_fg)
    lisa_fg.add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)

    out3 = BASE_DIR / "map_interactive_elder.html"
    m.save(str(out3))
    print(f"✅ {out3.name}")

except ImportError:
    print("⚠️  folium未安装，跳过交互地图。运行：pip install folium")

# ============================================================
# 完成
# ============================================================
print(f"""
{'='*50}
✅ 全部地图生成完成：
  {out1.name}  —— 四类设施可达性分布（论文图1）
  {out2.name}  —— 双变量LISA分类图（论文图2）
  map_interactive_elder.html  —— 交互地图
{'='*50}
""")
