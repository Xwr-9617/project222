import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import geopandas as gpd
from scipy import stats
import warnings
warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

BASE = r'D:\project222'

# ── 读取数据 ──────────────────────────────────────────────────────────────────
df = pd.read_csv(f'{BASE}/combined_results.csv')
housing_geo = pd.read_csv(f'{BASE}/housing_2sfca_network.csv')
districts = gpd.read_file(f'{BASE}/tianjin_districts.geojson')
transit_hp = pd.read_csv(f'{BASE}/transit_heping.csv', encoding='utf-8-sig')

# 补充坐标
df = df.merge(housing_geo[['小区名称', 'longitude', 'latitude']], on='小区名称', how='left')

COL_DISTRICT = '所属区'
COL_LNG      = 'longitude'
COL_LAT      = 'latitude'
COL_PRICE    = '单价(元/㎡)'
COL_CLINIC   = 'clinic_acc'
COL_PARK     = 'park_accessibility'

df = df.dropna(subset=[COL_PRICE, COL_CLINIC, COL_PARK])
df[COL_PRICE] = pd.to_numeric(df[COL_PRICE], errors='coerce')

# 区级聚合
district_summary = df.groupby(COL_DISTRICT).agg(
    avg_price  = (COL_PRICE,  'mean'),
    avg_clinic = (COL_CLINIC, 'mean'),
    avg_park   = (COL_PARK,   'mean'),
    count      = (COL_PRICE,  'count')
).reset_index()

DISTRICT_ORDER = ['和平区','河西区','南开区','河东区','红桥区','河北区']
district_summary[COL_DISTRICT] = pd.Categorical(
    district_summary[COL_DISTRICT], categories=DISTRICT_ORDER, ordered=True
)
district_summary = district_summary.sort_values(COL_DISTRICT)

print(district_summary)

# ── 图1：各区双Y轴柱线图 ──────────────────────────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(16, 6))
fig.suptitle('天津主城区各区公共服务可达性与房价对比（预实验）',
             fontsize=14, fontweight='bold')

x = np.arange(len(district_summary))
w = 0.5
colors_acc = ['#2196F3', '#4CAF50']

for ax, agg_col, label, color in zip(
    axes,
    ['avg_clinic', 'avg_park'],
    ['诊所步行可达性', '公园步行可达性'],
    colors_acc
):
    ax2 = ax.twinx()
    bars = ax.bar(x, district_summary[agg_col], w, color=color,
                  alpha=0.75, label=label, zorder=3)
    line, = ax2.plot(x, district_summary['avg_price'] / 10000, 'o--',
                     color='#E53935', linewidth=2, markersize=8,
                     label='平均房价（万元/㎡）', zorder=4)

    ax.set_xticks(x)
    ax.set_xticklabels(district_summary[COL_DISTRICT], fontsize=11)
    ax.set_ylabel(label, fontsize=11, color=color)
    ax2.set_ylabel('平均单价（万元/㎡）', fontsize=11, color='#E53935')
    ax.tick_params(axis='y', labelcolor=color)
    ax2.tick_params(axis='y', labelcolor='#E53935')
    ax.set_title(f'{label} vs 房价', fontsize=12)
    ax.grid(axis='y', alpha=0.3, zorder=0)
    ax.legend([bars, line], [label, '平均房价'], loc='upper right', fontsize=9)

plt.tight_layout()
plt.savefig(f'{BASE}/fig1_district_comparison.png', dpi=150, bbox_inches='tight')
plt.show()
print('✅ 图1完成')

# ── 图2：散点图（房价 vs 可达性）─────────────────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(16, 6))
fig.suptitle('小区层面房价与可达性散点图', fontsize=14, fontweight='bold')

district_colors = {
    '和平区': '#E53935', '河西区': '#8E24AA', '南开区': '#1E88E5',
    '河东区': '#43A047', '红桥区': '#FB8C00', '河北区': '#6D4C41'
}

for ax, col, label in zip(
    axes,
    [COL_CLINIC, COL_PARK],
    ['诊所步行可达性', '公园步行可达性']
):
    for dist, grp in df.groupby(COL_DISTRICT):
        c = district_colors.get(dist, '#999999')
        ax.scatter(grp[COL_PRICE] / 10000, grp[col],
                   color=c, alpha=0.75, s=60, label=dist,
                   edgecolors='white', linewidth=0.4)

    # 趋势线
    valid = df[[COL_PRICE, col]].dropna()
    z = np.polyfit(valid[COL_PRICE] / 10000, valid[col], 1)
    xr = np.linspace(valid[COL_PRICE].min() / 10000, valid[COL_PRICE].max() / 10000, 100)
    ax.plot(xr, np.poly1d(z)(xr), 'k--', linewidth=1.2, alpha=0.5)

    r, pval = stats.spearmanr(valid[COL_PRICE], valid[col])
    ax.set_xlabel('二手房均价（万元/㎡）', fontsize=11)
    ax.set_ylabel(label, fontsize=11)
    ax.set_title(f'{label}（Spearman r={r:.3f}, p={pval:.3f}）', fontsize=11)
    ax.legend(fontsize=8, ncol=2, loc='upper right')
    ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig(f'{BASE}/fig2_scatter_price_acc.png', dpi=150, bbox_inches='tight')
plt.show()
print('✅ 图2完成')

# ── 图3：空间地图（三图并排）─────────────────────────────────────────────────
df_geo = df.dropna(subset=[COL_LNG, COL_LAT])
gdf = gpd.GeoDataFrame(
    df_geo,
    geometry=gpd.points_from_xy(df_geo[COL_LNG], df_geo[COL_LAT]),
    crs='EPSG:4326'
)

fig, axes = plt.subplots(1, 3, figsize=(20, 7))
fig.suptitle('天津主城区小区层面空间分布（预实验）',
             fontsize=14, fontweight='bold')

plot_configs = [
    (COL_CLINIC, '诊所步行可达性', 'Blues'),
    (COL_PARK,   '公园步行可达性', 'Greens'),
    (COL_PRICE,  '二手房单价（元/㎡）', 'Reds'),
]

for ax, (col, title, cmap) in zip(axes, plot_configs):
    districts.to_crs('EPSG:4326').boundary.plot(
        ax=ax, color='gray', linewidth=0.8, alpha=0.6)
    gdf.plot(column=col, ax=ax, cmap=cmap, markersize=30, alpha=0.8,
             legend=True, legend_kwds={'shrink': 0.6, 'label': title})
    ax.set_title(title, fontsize=12)
    ax.set_axis_off()

plt.tight_layout()
plt.savefig(f'{BASE}/fig3_spatial_maps.png', dpi=150, bbox_inches='tight')
plt.show()
print('✅ 图3完成')

# ── 图4：和平区公交可达性条形图 ───────────────────────────────────────────────
transit_hp = transit_hp[~transit_hp['小区名称'].str.contains('塘沽', na=False)]
transit_hp = transit_hp.sort_values('transit_accessibility')

fig, ax = plt.subplots(figsize=(10, 7))
norm = plt.Normalize(transit_hp['transit_accessibility'].min(),
                     transit_hp['transit_accessibility'].max())
colors = [plt.cm.RdYlGn(norm(v)) for v in transit_hp['transit_accessibility']]

ax.barh(transit_hp['小区名称'], transit_hp['transit_accessibility'],
        color=colors, edgecolor='white', linewidth=0.5)

for i, (_, row) in enumerate(transit_hp.iterrows()):
    ax.text(row['transit_accessibility'] + 0.05, i,
            f"¥{int(row['单价(元/㎡)']):,}", va='center', fontsize=9, color='#333')

ax.set_xlabel('公交可达性得分（30分钟阈值）', fontsize=11)
ax.set_title('和平区各小区公交可达性（含房价标注）', fontsize=13, fontweight='bold')
ax.grid(axis='x', alpha=0.3)

sm = plt.cm.ScalarMappable(cmap=plt.cm.RdYlGn, norm=norm)
sm.set_array([])
plt.colorbar(sm, ax=ax, label='可达性得分', shrink=0.6)

plt.tight_layout()
plt.savefig(f'{BASE}/fig4_transit_heping.png', dpi=150, bbox_inches='tight')
plt.show()
print('✅ 图4完成')

# ── 图5：步行 vs 公交对比（和平区）──────────────────────────────────────────
walk_hp = df[df[COL_DISTRICT] == '和平区'][['小区名称', COL_CLINIC, COL_PRICE]].copy()
transit_hp2 = transit_hp[['小区名称', 'transit_accessibility']].copy()
compare = pd.merge(walk_hp, transit_hp2, on='小区名称')

if len(compare) > 0:
    def norm01(s):
        return (s - s.min()) / (s.max() - s.min() + 1e-9)

    fig, ax = plt.subplots(figsize=(11, 6))
    x = np.arange(len(compare))
    w = 0.38
    ax.bar(x - w/2, norm01(compare[COL_CLINIC]),
           w, label='步行可达性（归一化）', color='#1E88E5', alpha=0.8)
    ax.bar(x + w/2, norm01(compare['transit_accessibility']),
           w, label='公交可达性（归一化）', color='#43A047', alpha=0.8)

    ax2 = ax.twinx()
    ax2.plot(x, compare[COL_PRICE] / 10000, 'o--',
             color='#E53935', linewidth=2, markersize=7, label='房价（万元/㎡）')

    ax.set_xticks(x)
    ax.set_xticklabels(compare['小区名称'], rotation=45, ha='right', fontsize=9)
    ax.set_ylabel('可达性得分（归一化）', fontsize=11)
    ax2.set_ylabel('单价（万元/㎡）', fontsize=11, color='#E53935')
    ax2.tick_params(axis='y', labelcolor='#E53935')
    ax.set_title('和平区：步行 vs 公交可达性对比', fontsize=13, fontweight='bold')

    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=9)
    ax.grid(axis='y', alpha=0.3)

    plt.tight_layout()
    plt.savefig(f'{BASE}/fig5_walk_vs_transit_heping.png', dpi=150, bbox_inches='tight')
    plt.show()
    print('✅ 图5完成')
else:
    print('⚠️ 和平区步行与公交数据无重叠小区（小区名称不匹配），图5跳过')
    print('步行数据小区：', walk_hp['小区名称'].tolist())
    print('公交数据小区：', transit_hp2['小区名称'].tolist())

print('\n🎉 全部完成，输出文件：')
print('  fig1_district_comparison.png')
print('  fig2_scatter_price_acc.png')
print('  fig3_spatial_maps.png')
print('  fig4_transit_heping.png')
print('  fig5_walk_vs_transit_heping.png')
