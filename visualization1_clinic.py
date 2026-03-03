"""
天津主城区 — 社区卫生服务可达性与社会经济地位空间对比
期刊级地图可视化（重制版）
目标风格：Cities / Landscape and Urban Planning 投稿图标准
"""

import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import Normalize, LinearSegmentedColormap
from matplotlib.cm import ScalarMappable
from matplotlib.gridspec import GridSpec
import matplotlib.ticker as ticker
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# ============================================================
# 配置路径
# ============================================================
BASE = r'D:\project222'
MAIN = ['和平区', '河东区', '河西区', '南开区', '河北区', '红桥区']

# ============================================================
# 读取数据
# ============================================================
housing   = pd.read_csv(f'{BASE}/housing_2sfca_network.csv')
clinic    = pd.read_csv(f'{BASE}/clinic_clean.csv')
park      = pd.read_csv(f'{BASE}/park_clean.csv')
districts = gpd.read_file(f'{BASE}/tianjin_districts.geojson')

housing_main   = housing[housing['所属区'].isin(MAIN)].copy()
clinic_main    = clinic[clinic['所属区'].isin(MAIN)].copy()
park_main      = park[park['所属区'].isin(MAIN)].copy()
districts_main = districts[districts['name'].isin(MAIN)].copy()

# 按区聚合
dist_acc   = housing_main.groupby('所属区')['accessibility'].mean().reset_index()
dist_acc.columns = ['name', 'avg_acc']
dist_price = housing_main.groupby('所属区')['单价(元/㎡)'].mean().reset_index()
dist_price.columns = ['name', 'avg_price']

districts_main = districts_main.merge(dist_acc,   on='name', how='left')
districts_main = districts_main.merge(dist_price, on='name', how='left')

# GeoDataFrame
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
# 自定义配色：学术刊物常用
# 左图（可达性）：cream → burnt orange → deep red（低→高）
# 右图（房价）：  light steel blue → dark teal（低→高）
# ============================================================
cmap_acc = LinearSegmentedColormap.from_list(
    'acc', ['#fffbe6', '#f4a261', '#c1121f'], N=256
)
cmap_ses = LinearSegmentedColormap.from_list(
    'ses', ['#e8f4f8', '#4da6c8', '#064273'], N=256
)

# ============================================================
# 全局字体设置（白色背景 / 出版级）
# ============================================================
plt.rcParams.update({
    'font.family':        ['SimHei', 'DejaVu Sans'],
    'axes.unicode_minus': False,
    'axes.linewidth':     0.8,
    'xtick.major.width':  0.6,
    'ytick.major.width':  0.6,
    'xtick.minor.width':  0.4,
    'ytick.minor.width':  0.4,
})

# ============================================================
# 画布布局
# ============================================================
fig = plt.figure(figsize=(17, 8.5), facecolor='white')
gs  = GridSpec(1, 2, figure=fig,
               wspace=0.08,
               left=0.03, right=0.97,
               top=0.88, bottom=0.06)
ax1 = fig.add_subplot(gs[0])
ax2 = fig.add_subplot(gs[1])

for ax in [ax1, ax2]:
    ax.set_facecolor('#f0f4f8')       # 浅灰背景模拟地图底色
    ax.tick_params(labelsize=7, color='#555', length=3)
    for sp in ax.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color('#aaa')

# ============================================================
# 左图：诊所步行可达性
# ============================================================
vmin_a = districts_main['avg_acc'].min()
vmax_a = districts_main['avg_acc'].max()
norm_a = Normalize(vmin=vmin_a, vmax=vmax_a)

# 背景底色（海河等水系视觉）
districts_main.plot(
    color='#dde8f0', linewidth=0, ax=ax1
)
districts_main.plot(
    column='avg_acc', cmap=cmap_acc, linewidth=0.8,
    edgecolor='white', ax=ax1, norm=norm_a,
)

# 诊所散点（小而密集，用空心圆区分）
clinic_gdf.plot(
    ax=ax1, color='#1a6eb5', markersize=10, alpha=0.55,
    zorder=5, marker='o', linewidths=0,
    label=f'诊所（n={len(clinic_main)}）'
)

# 区边界加粗描边
districts_main.boundary.plot(
    ax=ax1, linewidth=1.4, edgecolor='white', zorder=4
)
districts_main.boundary.plot(
    ax=ax1, linewidth=0.5, edgecolor='#333', zorder=5, linestyle='-'
)

# 区名标注 + 得分（精简风格）
for _, row in districts_main.iterrows():
    if row.geometry is None:
        continue
    cx, cy = row.geometry.centroid.x, row.geometry.centroid.y
    acc    = row['avg_acc']
    name   = row['name'].replace('区', '')
    label  = f"{name}区\n{acc:.2f}" if not np.isnan(acc) else f"{name}区"
    ax1.text(cx, cy, label,
             ha='center', va='center',
             fontsize=8, color='#1a1a1a', fontweight='bold',
             bbox=dict(boxstyle='round,pad=0.18', facecolor='white',
                       edgecolor='none', alpha=0.65))

# 色条
sm1   = ScalarMappable(cmap=cmap_acc, norm=norm_a)
sm1.set_array([])
cbar1 = fig.colorbar(sm1, ax=ax1, shrink=0.50, pad=0.025,
                     orientation='vertical', aspect=18)
cbar1.outline.set_linewidth(0.5)
cbar1.ax.tick_params(labelsize=7, length=2.5)
cbar1.set_label('步行可达性得分（路网2SFCA）', fontsize=8, labelpad=8, color='#333')
# 刻度方向标注
cbar1.ax.text(1.6, 0.02, '← 低', transform=cbar1.ax.transAxes,
              fontsize=6.5, color='#666', ha='left')
cbar1.ax.text(1.6, 0.95, '高 →', transform=cbar1.ax.transAxes,
              fontsize=6.5, color='#666', ha='left')

ax1.set_title('社区卫生服务中心\n步行可达性分布',
              fontsize=11, fontweight='bold', color='#1a1a1a', pad=10)
ax1.set_xlabel('经度', fontsize=7.5, color='#555', labelpad=4)
ax1.set_ylabel('纬度', fontsize=7.5, color='#555', labelpad=4)

leg1 = ax1.legend(loc='lower right', fontsize=7.5, framealpha=0.85,
                  edgecolor='#ccc', facecolor='white',
                  handlelength=1.2, handletextpad=0.6,
                  borderpad=0.6)

# ============================================================
# 右图：二手房均价（SES代理）
# ============================================================
vmin_p = districts_main['avg_price'].min()
vmax_p = districts_main['avg_price'].max()
norm_p = Normalize(vmin=vmin_p, vmax=vmax_p)

districts_main.plot(color='#dde8f0', linewidth=0, ax=ax2)
districts_main.plot(
    column='avg_price', cmap=cmap_ses, linewidth=0.8,
    edgecolor='white', ax=ax2, norm=norm_p,
)

# 公园散点（绿色三角）
park_gdf.plot(
    ax=ax2, color='#2d9c4a', markersize=11, alpha=0.6,
    zorder=5, marker='^', linewidths=0,
    label=f'公园（n={len(park_main)}）'
)

districts_main.boundary.plot(
    ax=ax2, linewidth=1.4, edgecolor='white', zorder=4
)
districts_main.boundary.plot(
    ax=ax2, linewidth=0.5, edgecolor='#333', zorder=5
)

for _, row in districts_main.iterrows():
    if row.geometry is None:
        continue
    cx, cy = row.geometry.centroid.x, row.geometry.centroid.y
    price  = row['avg_price']
    name   = row['name'].replace('区', '')
    label  = f"{name}区\n{price/10000:.1f}万/㎡" if not np.isnan(price) else f"{name}区"
    ax2.text(cx, cy, label,
             ha='center', va='center',
             fontsize=8, color='#1a1a1a', fontweight='bold',
             bbox=dict(boxstyle='round,pad=0.18', facecolor='white',
                       edgecolor='none', alpha=0.65))

sm2   = ScalarMappable(cmap=cmap_ses, norm=norm_p)
sm2.set_array([])
cbar2 = fig.colorbar(sm2, ax=ax2, shrink=0.50, pad=0.025,
                     orientation='vertical', aspect=18,
                     format=ticker.FuncFormatter(lambda x, _: f'{int(x/10000)}万'))
cbar2.outline.set_linewidth(0.5)
cbar2.ax.tick_params(labelsize=7, length=2.5)
cbar2.set_label('二手房均价（元/㎡，SES代理指标）', fontsize=8, labelpad=8, color='#333')
cbar2.ax.text(1.6, 0.02, '← 低', transform=cbar2.ax.transAxes,
              fontsize=6.5, color='#666', ha='left')
cbar2.ax.text(1.6, 0.95, '高 →', transform=cbar2.ax.transAxes,
              fontsize=6.5, color='#666', ha='left')

ax2.set_title('二手房均价分布\n（SES代理指标）',
              fontsize=11, fontweight='bold', color='#1a1a1a', pad=10)
ax2.set_xlabel('经度', fontsize=7.5, color='#555', labelpad=4)
ax2.set_ylabel('纬度', fontsize=7.5, color='#555', labelpad=4)

leg2 = ax2.legend(loc='lower right', fontsize=7.5, framealpha=0.85,
                  edgecolor='#ccc', facecolor='white',
                  handlelength=1.2, handletextpad=0.6,
                  borderpad=0.6)

# ============================================================
# 总标题 + 数据说明
# ============================================================
fig.suptitle(
    '天津主城区 — 社区卫生服务可达性与社会经济地位空间对比',
    fontsize=13.5, fontweight='bold', color='#111', y=0.96
)
fig.text(
    0.5, 0.005,
    '数据来源：OpenStreetMap路网 | 高德POI | 链家二手房价格    '
    '方法：两步移动搜寻法（2SFCA）路网版',
    ha='center', fontsize=7, color='#777'
)

# ============================================================
# 保存
# ============================================================
output = f'{BASE}/tianjin_2sfca_journal.png'
plt.savefig(output, dpi=300, bbox_inches='tight', facecolor='white')
print(f'✅ 地图已保存至：{output}')
plt.show()
