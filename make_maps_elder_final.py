"""
天津老年人公共服务可达性地图（老年人口加权版）
输出1：map_interactive_elder.html     folium交互式地图
输出2：map_static_accessibility_elder.png  四类设施可达性静态图（论文用）
输出3：map_static_lisa_elder.png      LISA分类静态图（论文用）
输出4：map_static_lisa_park_elder.png 公园LISA单独大图（论文重点图）
"""

import pandas as pd
import numpy as np
import folium
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.colors as mcolors
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

plt.rcParams["font.family"] = ["SimHei", "Microsoft YaHei", "Arial Unicode MS", "sans-serif"]
plt.rcParams["axes.unicode_minus"] = False

BASE_DIR = Path(r"D:\project222")

# ============================================================
# 读取数据
# ============================================================
street_elder = pd.read_csv(BASE_DIR / "street_analysis_elder.csv", encoding="utf-8-sig")
lisa_elder   = pd.read_csv(BASE_DIR / "bivariate_lisa_elder_results.csv", encoding="utf-8-sig")

# 合并LISA类型列到主表
lisa_type_cols = [c for c in lisa_elder.columns if "_type" in c]
df = street_elder.merge(
    lisa_elder[["街道名称", "所属区", "均价中位数"] + lisa_type_cols],
    on=["街道名称", "所属区"], how="left"
)

print(f"数据加载：{len(df)} 个街道")
print(f"列名：{df.columns.tolist()}")

# ============================================================
# 可达性沙漠街道（老年人口加权版，四类全为0）
# 坐标直接从数据文件确认，不再硬编码估计值
# ============================================================
DESERT_STREETS = [
    {"name": "华苑街道",   "dist": "南开区", "lon": 117.126661, "lat": 39.085784,
     "pop": 10366, "note": "四类设施可达性均为0"},
    {"name": "双环村街道", "dist": "红桥区", "lon": 117.130096, "lat": 39.194909,
     "pop": 8957,  "note": "四类设施可达性均为0"},
]

# ============================================================
# LISA颜色
# ============================================================
LISA_COLORS = {
    "HH": "#d7191c",
    "HL": "#fdae61",
    "LH": "#abd9e9",
    "LL": "#2c7bb6",
    "ns": "#cccccc",
}

LISA_LABEL = {
    "HH": "HH：高房价－高可达（正向集聚）",
    "HL": "HL：高房价－低可达（空间错位）",
    "LH": "LH：低房价－高可达（公平分布）",
    "LL": "LL：低房价－低可达（双重剥夺）",
    "ns": "ns：不显著",
}

# ============================================================
# 1. folium 交互式地图（四图层）
# ============================================================
print("\n生成 folium 交互式地图...")

CENTER = [df["纬度"].mean(), df["经度"].mean()]
m = folium.Map(location=CENTER, zoom_start=12, tiles="CartoDB positron")

# ── 图层1：综合可达性气泡（颜色+大小双编码）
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
    <div style='font-family:SimHei,sans-serif;width:220px'>
    <b>{row['街道名称']}</b>（{row['所属区']}）<br>
    综合可达性：{val:.4f}<br>
    基层医疗：{row.get('基层医疗_Ai', 0):.6f}<br>
    三甲医院：{row.get('三甲医院_Ai', 0):.6f}<br>
    公园绿地：{row.get('公园_Ai', 0):.6f}<br>
    菜市场：{row.get('菜市场_Ai', 0):.6f}<br>
    65岁以上：{int(row.get('65岁以上', 0)):,} 人<br>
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
        popup=folium.Popup(popup_html, max_width=250),
        tooltip=row["街道名称"]
    ).add_to(fg_acc)

fg_acc.add_to(m)

# ── 图层2：双变量LISA分类（均价×综合可达性）
fg_lisa = folium.FeatureGroup(name="双变量LISA（均价×综合可达性）", show=False)

type_col = "综合可达性_type"
for _, row in df.iterrows():
    lisa_type = row.get(type_col, "ns")
    if pd.isna(lisa_type):
        lisa_type = "ns"
    color = LISA_COLORS.get(lisa_type, "#cccccc")

    popup_html = f"""
    <div style='font-family:SimHei,sans-serif;width:220px'>
    <b>{row['街道名称']}</b>（{row['所属区']}）<br>
    LISA类型：<b>{lisa_type}</b><br>
    综合可达性：{row.get('综合可达性', 0):.4f}<br>
    均价中位数：{row.get('均价中位数', 'N/A'):,.0f} 元/㎡<br>
    65岁以上：{int(row.get('65岁以上', 0)):,} 人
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
        popup=folium.Popup(popup_html, max_width=250),
        tooltip=f"{row['街道名称']} [{lisa_type}]"
    ).add_to(fg_lisa)

fg_lisa.add_to(m)

# ── 图层3：公园LISA（核心发现）
fg_park = folium.FeatureGroup(name="双变量LISA（均价×公园可达性）", show=False)

park_type_col = "公园_type"
for _, row in df.iterrows():
    lisa_type = row.get(park_type_col, "ns")
    if pd.isna(lisa_type):
        lisa_type = "ns"
    color = LISA_COLORS.get(lisa_type, "#cccccc")

    popup_html = f"""
    <div style='font-family:SimHei,sans-serif;width:220px'>
    <b>{row['街道名称']}</b>（{row['所属区']}）<br>
    公园LISA类型：<b>{lisa_type}</b><br>
    公园可达性：{row.get('公园_Ai', 0):.6f}<br>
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
        popup=folium.Popup(popup_html, max_width=250),
        tooltip=f"{row['街道名称']} 公园[{lisa_type}]"
    ).add_to(fg_park)

fg_park.add_to(m)

# ── 图层4：可达性沙漠（2个街道，坐标已修正）
fg_desert = folium.FeatureGroup(name="⚠ 可达性沙漠街道（2个）", show=True)

for d in DESERT_STREETS:
    popup_html = f"""
    <div style='font-family:SimHei,sans-serif;width:240px'>
    <b>⚠ 可达性沙漠：{d['name']}</b><br>
    所属区：{d['dist']}<br>
    65岁以上老年人：{d['pop']:,} 人<br>
    {d['note']}<br>
    <i>（老年人口加权2SFCA，875m步行阈值）</i>
    </div>
    """
    folium.Marker(
        location=[d["lat"], d["lon"]],
        popup=folium.Popup(popup_html, max_width=280),
        tooltip=f"⚠ {d['name']}",
        icon=folium.Icon(color="black", icon="exclamation-sign", prefix="glyphicon")
    ).add_to(fg_desert)

fg_desert.add_to(m)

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
  <span style="background:#cccccc;width:14px;height:14px;display:inline-block;border-radius:50%;margin-right:4px"></span> ns：不显著<br>
  <hr style="margin:6px 0;">
  ⚠ 可达性沙漠街道（2个）
</div>
"""
m.get_root().html.add_child(folium.Element(legend_html))
folium.LayerControl(collapsed=False).add_to(m)

out_html = BASE_DIR / "map_interactive_elder.html"
m.save(str(out_html))
print(f"✅ folium交互地图：{out_html.name}")

# ============================================================
# 2. matplotlib 静态图：四类设施可达性（2×2）
# ============================================================
print("\n生成四类设施可达性静态图...")

PANELS = [
    ("基层医疗_Ai", "（a）基层医疗可达性"),
    ("三甲医院_Ai", "（b）三甲医院可达性"),
    ("公园_Ai",     "（c）公园绿地可达性"),
    ("菜市场_Ai",   "（d）菜市场可达性"),
]

fig, axes = plt.subplots(2, 2, figsize=(14, 12))
axes = axes.flatten()

for ax, (col, title) in zip(axes, PANELS):
    vals = df[col].fillna(0).values
    pos_vals = vals[vals > 0]
    vmax = np.percentile(pos_vals, 95) if len(pos_vals) > 0 else 1

    sc = ax.scatter(
        df["经度"], df["纬度"],
        c=vals,
        cmap="RdYlGn",
        s=90,
        vmin=0, vmax=vmax,
        edgecolors="#555555",
        linewidths=0.4,
        alpha=0.9,
        zorder=3
    )

    # 可达性=0的街道用×标注
    zero_mask = vals == 0
    if zero_mask.sum() > 0:
        ax.scatter(
            df.loc[zero_mask, "经度"],
            df.loc[zero_mask, "纬度"],
            marker="x", s=50, c="gray", linewidths=1.5,
            zorder=4, label=f"可达性=0（{zero_mask.sum()}个）"
        )

    # 2个沙漠街道用▼标注（使用修正后的坐标）
    for d in DESERT_STREETS:
        ax.plot(d["lon"], d["lat"], "v", ms=11, color="#111111",
                zorder=5, markeredgecolor="white", markeredgewidth=0.8)
        ax.annotate(
            d["name"].replace("街道", ""),
            xy=(d["lon"], d["lat"]),
            xytext=(5, 5), textcoords="offset points",
            fontsize=7, color="#111111", fontweight="bold", zorder=6
        )

    # 最高可达性街道标注（前3）
    top3 = df.nlargest(3, col)
    for _, row in top3.iterrows():
        if df.loc[row.name, col] > 0:
            ax.annotate(
                row["街道名称"].replace("街道", ""),
                xy=(row["经度"], row["纬度"]),
                xytext=(4, 4), textcoords="offset points",
                fontsize=6.5, color="#c00000",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.6, ec="none")
            )

    plt.colorbar(sc, ax=ax, shrink=0.7, label="可达性 Ai")
    ax.set_title(title, fontsize=12, fontweight="bold", pad=8)
    ax.set_xlabel("经度", fontsize=9)
    ax.set_ylabel("纬度", fontsize=9)
    ax.tick_params(labelsize=8)
    ax.grid(True, alpha=0.15, linestyle="--")

    legend_handles = []
    if zero_mask.sum() > 0:
        legend_handles.append(
            plt.Line2D([0],[0], marker="x", color="gray",
                       markersize=7, linestyle="None",
                       label=f"可达性=0（{zero_mask.sum()}个）")
        )
    legend_handles.append(
        plt.Line2D([0],[0], marker="v", color="#111111",
                   markersize=8, linestyle="None",
                   markeredgecolor="white",
                   label="可达性沙漠（2个）")
    )
    ax.legend(handles=legend_handles, fontsize=7.5, loc="lower right",
              framealpha=0.85, edgecolor="#cccccc")

fig.suptitle("天津市中心六区老年人公共服务步行可达性空间分布\n（老年人口加权2SFCA，步行15分钟阈值875m）",
             fontsize=13, fontweight="bold", y=0.995)
plt.tight_layout(rect=[0, 0, 1, 0.97])

out_acc = BASE_DIR / "map_static_accessibility_elder.png"
fig.savefig(str(out_acc), dpi=200, bbox_inches="tight", facecolor="white")
plt.close()
print(f"✅ 四类可达性静态图：{out_acc.name}")

# ============================================================
# 3. LISA分类静态图（综合可达性，单张大图）
# ============================================================
print("\n生成综合LISA分类静态图...")

fig2, ax2 = plt.subplots(figsize=(10, 9))

type_col = "综合可达性_type"
for qtype, color in LISA_COLORS.items():
    col_series = df.get(type_col, pd.Series(["ns"]*len(df)))
    mask = col_series == qtype
    sub = df[mask]
    if len(sub) == 0:
        continue
    ax2.scatter(
        sub["经度"], sub["纬度"],
        c=color, s=110,
        edgecolors="#333333" if qtype != "ns" else "#aaaaaa",
        linewidths=0.7,
        label=f"{LISA_LABEL[qtype]} (n={len(sub)})",
        zorder=3 if qtype != "ns" else 2,
        alpha=1.0 if qtype != "ns" else 0.55
    )

# 显著街道标注
sig = df[df.get(type_col, pd.Series(["ns"]*len(df))) != "ns"]
for _, row in sig.iterrows():
    ax2.annotate(
        row["街道名称"],
        xy=(row["经度"], row["纬度"]),
        xytext=(5, 5), textcoords="offset points",
        fontsize=8, color="#111111",
        bbox=dict(boxstyle="round,pad=0.25", fc="white", alpha=0.75, ec="none")
    )

# 2个沙漠街道（使用修正后的坐标）
for d in DESERT_STREETS:
    ax2.plot(d["lon"], d["lat"], "v", ms=13, color="#111111",
             zorder=5, markeredgecolor="white", markeredgewidth=0.9)
    ax2.annotate(
        f"⚠ {d['name']}",
        xy=(d["lon"], d["lat"]),
        xytext=(6, -14), textcoords="offset points",
        fontsize=8, fontweight="bold", color="#111111", zorder=6,
        bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.7, ec="none")
    )

ax2.set_title("双变量LISA分类：均价 × 综合可达性\n（老年人口加权2SFCA | 含可达性沙漠街道）",
              fontsize=13, fontweight="bold")
ax2.set_xlabel("经度", fontsize=10)
ax2.set_ylabel("纬度", fontsize=10)
ax2.tick_params(labelsize=9)
ax2.grid(True, alpha=0.15, linestyle="--")
ax2.legend(fontsize=9, loc="lower right", framealpha=0.9, edgecolor="#cccccc")

plt.tight_layout()
out_lisa = BASE_DIR / "map_static_lisa_elder.png"
fig2.savefig(str(out_lisa), dpi=200, bbox_inches="tight", facecolor="white")
plt.close()
print(f"✅ 综合LISA静态图：{out_lisa.name}")

# ============================================================
# 4. 公园LISA单独大图（核心发现，论文重点图）
# ============================================================
print("\n生成公园LISA单独图...")

fig3, ax3 = plt.subplots(figsize=(10, 9))

park_type_col = "公园_type"
for qtype, color in LISA_COLORS.items():
    col_series = df.get(park_type_col, pd.Series(["ns"]*len(df)))
    mask = col_series == qtype
    sub = df[mask]
    if len(sub) == 0:
        continue
    ax3.scatter(
        sub["经度"], sub["纬度"],
        c=color, s=110,
        edgecolors="#333333" if qtype != "ns" else "#aaaaaa",
        linewidths=0.7,
        label=f"{LISA_LABEL[qtype]} (n={len(sub)})",
        zorder=3 if qtype != "ns" else 2,
        alpha=1.0 if qtype != "ns" else 0.55
    )

# 显著街道标注
sig_park = df[df.get(park_type_col, pd.Series(["ns"]*len(df))) != "ns"]
for _, row in sig_park.iterrows():
    ax3.annotate(
        row["街道名称"],
        xy=(row["经度"], row["纬度"]),
        xytext=(5, 5), textcoords="offset points",
        fontsize=8.5, color="#111111",
        bbox=dict(boxstyle="round,pad=0.25", fc="white", alpha=0.8, ec="none")
    )

ax3.set_title("双变量LISA分类：均价 × 公园绿地可达性\n（老年人口加权2SFCA，全局I=0.447，p=0.001）",
              fontsize=13, fontweight="bold")
ax3.set_xlabel("经度", fontsize=10)
ax3.set_ylabel("纬度", fontsize=10)
ax3.tick_params(labelsize=9)
ax3.grid(True, alpha=0.15, linestyle="--")
ax3.legend(fontsize=9, loc="lower right", framealpha=0.9, edgecolor="#cccccc")

plt.tight_layout()
out_park = BASE_DIR / "map_static_lisa_park_elder.png"
fig3.savefig(str(out_park), dpi=200, bbox_inches="tight", facecolor="white")
plt.close()
print(f"✅ 公园LISA单独图：{out_park.name}")

# ============================================================
print(f"""
{'='*56}
✅ 全部地图生成完成：
  {out_html.name}        — 交互式地图（4图层）
  {out_acc.name}  — 四类可达性静态图（论文Fig.1）
  {out_lisa.name}       — 综合LISA分类图（论文Fig.2）
  {out_park.name}  — 公园LISA重点图（论文Fig.3）
{'='*56}
""")

