import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize, LinearSegmentedColormap
from matplotlib.cm import ScalarMappable
from matplotlib.gridspec import GridSpec
import matplotlib.patheffects as pe
import numpy as np
import warnings
warnings.filterwarnings('ignore')

BASE  = r'D:\project222'
MAIN  = ['和平区', '河东区', '河西区', '南开区', '河北区', '红桥区']

# ============================================================
# 读取数据
# ============================================================
combined  = pd.read_csv(f'{BASE}/combined_results.csv')
districts = gpd.read_file(f'{BASE}/tianjin_districts.geojson')
clinic    = pd.read_csv(f'{BASE}/clinic_clean.csv')
park      = pd.read_csv(f'{BASE}/park_clean.csv')

districts_main = districts[districts['name'].isin(MAIN)].copy()

# 按区聚合
agg = combined.groupby('所属区').agg(
    avg_price  = ('单价(元/㎡)',       'mean'),
    avg_clinic = ('clinic_acc',        'mean'),
    avg_park   = ('park_accessibility','mean'),
    n          = ('小区名称',           'count')
).reset_index().rename(columns={'所属区': 'name'})

districts_main = districts_main.merge(agg, on='name', how='left')

# POI GeoDataFrame
clinic_main = clinic[clinic['所属区'].isin(MAIN)]
park_main   = park[park['所属区'].isin(MAIN)]

clinic_gdf = gpd.GeoDataFrame(
    clinic_main,
    geometry=gpd.points_from_xy(clinic_main['经度'], clinic_main['纬度']),
    crs='EPSG:4326'
)
park_gdf = gpd.GeoDataFrame(
    park_main,
    geometry=gpd.points_from_xy(park_main['经度'], park_main['纬度']),
    crs='EPSG:4326'
)

# ============================================================
# 配色
# ============================================================
cmap_clinic = LinearSegmentedColormap.from_list('clinic', ['#fff7ec','#fc8d59','#7f0000'], N=256)
cmap_park   = LinearSegmentedColormap.from_list('park',   ['#f7fcf5','#74c476','#00441b'], N=256)
cmap_price  = LinearSegmentedColormap.from_list('price',  ['#f0f4ff','#6baed6','#08306b'], N=256)

plt.rcParams.update({
    'font.family':        ['SimHei', 'DejaVu Sans'],
    'axes.unicode_minus': False,
})

# ============================================================
# 画布：1行3列
# ============================================================
fig = plt.figure(figsize=(21, 8), facecolor='white')
gs  = GridSpec(1, 3, figure=fig,
               wspace=0.06, left=0.02, right=0.98,
               top=0.88, bottom=0.06)

axes   = [fig.add_subplot(gs[i]) for i in range(3)]
cmaps  = [cmap_clinic, cmap_park, cmap_price]
cols   = ['avg_clinic', 'avg_park', 'avg_price']
titles = ['社区卫生服务中心\n步行可达性', '公园绿地\n步行可达性', '二手房均价\n（SES代理指标）']
clabels= ['可达性得分（2SFCA）', '可达性得分（2SFCA）', '均价（元/㎡）']

def fmt_label(row, col):
    name = row['name'].replace('区','')
    val  = row[col]
    if np.isnan(val):
        return f"{name}区"
    if col == 'avg_price':
        return f"{name}区\n{val/10000:.1f}万"
    return f"{name}区\n{val:.2f}"

for i, (ax, cmap, col, title, clabel) in enumerate(
        zip(axes, cmaps, cols, titles, clabels)):

    ax.set_facecolor('#eef2f7')
    for sp in ax.spines.values():
        sp.set_linewidth(0.5)
        sp.set_color('#aaa')
    ax.tick_params(labelsize=6.5, color='#777', length=2.5)

    vmin = districts_main[col].min()
    vmax = districts_main[col].max()
    norm = Normalize(vmin=vmin, vmax=vmax)

    # 底色 + 填色
    districts_main.plot(color='#dde8f0', linewidth=0, ax=ax)
    districts_main.plot(column=col, cmap=cmap, linewidth=0,
                        ax=ax, norm=norm,
                        missing_kwds={'color':'#ccc'})

    # 区边界
    districts_main.boundary.plot(ax=ax, linewidth=1.6,
                                  edgecolor='white', zorder=4)
    districts_main.boundary.plot(ax=ax, linewidth=0.5,
                                  edgecolor='#444', zorder=5)

    # POI散点
    if i == 0:
        clinic_gdf.plot(ax=ax, color='#1a6eb5', markersize=7,
                        alpha=0.5, zorder=6, marker='o',
                        label=f'诊所（n={len(clinic_main)}）')
        ax.legend(loc='lower right', fontsize=7, framealpha=0.85,
                  edgecolor='#ccc', facecolor='white')
    elif i == 1:
        park_gdf.plot(ax=ax, color='#2d6a2d', markersize=7,
                      alpha=0.5, zorder=6, marker='^',
                      label=f'公园（n={len(park_main)}）')
        ax.legend(loc='lower right', fontsize=7, framealpha=0.85,
                  edgecolor='#ccc', facecolor='white')

    # 区名标注
    for _, row in districts_main.iterrows():
        if row.geometry is None:
            continue
        cx, cy = row.geometry.centroid.x, row.geometry.centroid.y
        ax.text(cx, cy, fmt_label(row, col),
                ha='center', va='center', fontsize=8,
                color='#111', fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.2', facecolor='white',
                          edgecolor='none', alpha=0.6))

    # 色条
    sm = ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax, shrink=0.48, pad=0.025,
                        orientation='vertical', aspect=18)
    cbar.outline.set_linewidth(0.4)
    cbar.ax.tick_params(labelsize=6.5, length=2)
    cbar.set_label(clabel, fontsize=7.5, labelpad=6, color='#333')

    ax.set_title(title, fontsize=10.5, fontweight='bold',
                 color='#111', pad=9)
    ax.set_xlabel('经度', fontsize=7, color='#666', labelpad=3)
    ax.set_ylabel('纬度', fontsize=7, color='#666', labelpad=3)

# ============================================================
# 总标题 + 数据说明
# ============================================================
fig.suptitle(
    '天津主城区 — 公共服务步行可达性与社会经济地位空间格局对比',
    fontsize=13, fontweight='bold', color='#111', y=0.96
)
fig.text(
    0.5, 0.005,
    '数据来源：OpenStreetMap路网 | 高德POI | 链家二手房    方法：两步移动搜寻法（2SFCA）路网版 | 步行阈值：1000m',
    ha='center', fontsize=7, color='#888'
)

# ============================================================
# 保存
# ============================================================
out = f'{BASE}/tianjin_3panel_map.png'
plt.savefig(out, dpi=300, bbox_inches='tight', facecolor='white')
print(f'✅ 地图已保存至：{out}')
plt.show()
