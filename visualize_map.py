import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
import numpy as np
import json
import urllib.request
import os

# ============================================================
# 读取数据
# ============================================================
BASE = r'D:\project222'

housing = pd.read_csv(os.path.join(BASE, 'housing_clean.csv'))
clinic  = pd.read_csv(os.path.join(BASE, 'clinic_clean.csv'))

# 主城区六区
MAIN = ['和平区', '河东区', '河西区', '南开区', '河北区', '红桥区']
housing_main = housing[housing['所属区'].isin(MAIN)].copy()

# 按区计算平均单价
district_price = housing_main.groupby('所属区')['单价(元/㎡)'].mean().reset_index()
district_price.columns = ['name', 'avg_price']
print("各区平均单价（元/㎡）：")
print(district_price.sort_values('avg_price', ascending=False).to_string(index=False))

# ============================================================
# 加载天津市行政区边界
# ============================================================
geojson_path = os.path.join(BASE, 'tianjin_districts.geojson')

if not os.path.exists(geojson_path):
    print("未找到 tianjin_districts.geojson，请先下载天津区级边界文件到 D:\\project222\\")
    print("下载地址：https://datav.aliyun.com/portal/school/atlas/area_selector")
    raise FileNotFoundError("缺少边界文件")

districts = gpd.read_file(geojson_path)
print("\n边界文件列名：", districts.columns.tolist())

# 只保留主城区
districts_main = districts[districts['name'].isin(MAIN)].copy()

# 合并房价数据
districts_main = districts_main.merge(district_price, on='name', how='left')

# ============================================================
# 诊所转为 GeoDataFrame
# ============================================================
clinic_main = clinic[clinic['所属区'].isin(MAIN)].copy()
clinic_gdf = gpd.GeoDataFrame(
    clinic_main,
    geometry=gpd.points_from_xy(clinic_main['经度'], clinic_main['纬度']),
    crs='EPSG:4326'
)

# ============================================================
# 绘图
# ============================================================
fig, ax = plt.subplots(1, 1, figsize=(12, 10))

# 颜色映射（房价：浅→深）
cmap = plt.cm.YlOrRd
vmin = districts_main['avg_price'].min()
vmax = districts_main['avg_price'].max()
norm = Normalize(vmin=vmin, vmax=vmax)

districts_main.plot(
    column='avg_price',
    cmap=cmap,
    linewidth=1.2,
    edgecolor='white',
    ax=ax,
    norm=norm,
    missing_kwds={'color': '#e0e0e0', 'label': '无数据'}
)

# 叠加诊所点
clinic_gdf.plot(
    ax=ax,
    color='#2166ac',
    markersize=18,
    alpha=0.75,
    zorder=5,
    label='社区卫生服务中心'
)

# 区名标注
for _, row in districts_main.iterrows():
    centroid = row.geometry.centroid
    price_str = f"{row['avg_price']/10000:.1f}万" if not np.isnan(row['avg_price']) else ''
    ax.annotate(
        f"{row['name']}\n{price_str}",
        xy=(centroid.x, centroid.y),
        ha='center', va='center',
        fontsize=9,
        fontproperties='SimHei',
        color='#222222',
        fontweight='bold'
    )

# 颜色条
sm = ScalarMappable(cmap=cmap, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax, shrink=0.6, pad=0.02)
cbar.set_label('平均二手房单价（元/㎡）', fontproperties='SimHei', fontsize=10)
tick_vals = np.linspace(vmin, vmax, 5)
cbar.set_ticks(tick_vals)
cbar.set_ticklabels([f'{int(v):,}' for v in tick_vals])

# 图例
legend_dot = mpatches.Patch(color='#2166ac', label=f'社区卫生服务中心（共{len(clinic_main)}个）')
ax.legend(handles=[legend_dot], loc='lower right', prop={'family': 'SimHei', 'size': 9})

# 标题和轴
ax.set_title('天津主城区社区卫生服务中心分布与二手房均价',
             fontproperties='SimHei', fontsize=14, pad=15, fontweight='bold')
ax.set_xlabel('经度', fontproperties='SimHei', fontsize=9)
ax.set_ylabel('纬度', fontproperties='SimHei', fontsize=9)
ax.tick_params(labelsize=8)

plt.tight_layout()
output_path = os.path.join(BASE, 'tianjin_clinic_price_map.png')
plt.savefig(output_path, dpi=150, bbox_inches='tight')
print(f"\n✅ 地图已保存至：{output_path}")
plt.show()
