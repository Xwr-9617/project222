import osmnx as ox
import networkx as nx
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point
import numpy as np

# ============================================================
# 1. 下载并合并天津主城区六区路网
# ============================================================
districts = ['和平区', '河东区', '河西区', '南开区', '河北区', '红桥区']
graphs = []

for d in districts:
    print(f"下载 {d} 路网...")
    G = ox.graph_from_place(f'{d}, 天津市, 中国', network_type='walk')
    graphs.append(G)

# 合并六区路网
G_combined = nx.compose_all(graphs)
print(f"\n合并后节点数: {len(G_combined.nodes)}")
print(f"合并后边数: {len(G_combined.edges)}")
ox.save_graphml(G_combined, filepath=r'D:\project222\tianjin_main_walk.graphml')
print("✅ 合并路网保存成功")

# ============================================================
# 2. 读取数据
# ============================================================
housing = pd.read_csv(r'D:\project222\housing_clean.csv')
clinic = pd.read_csv(r'D:\project222\clinic_clean.csv')

MAIN = ['和平区', '河东区', '河西区', '南开区', '河北区', '红桥区']
housing_main = housing[housing['所属区'].isin(MAIN)].copy()
clinic_main = clinic[clinic['所属区'].isin(MAIN)].copy()

# ============================================================
# 3. 把每个点snap到最近路网节点
# ============================================================
def get_nearest_node(G, lat, lon):
    return ox.nearest_nodes(G, X=lon, Y=lat)

print("为小区匹配最近路网节点...")
housing_main['node'] = housing_main.apply(
    lambda r: get_nearest_node(G_combined, r['latitude'], r['longitude']), axis=1
)

print("为诊所匹配最近路网节点...")
clinic_main['node'] = clinic_main.apply(
    lambda r: get_nearest_node(G_combined, r['纬度'], r['经度']), axis=1
)

# ============================================================
# 4. 2SFCA（路网距离版，步行阈值1000米）
# ============================================================
THRESHOLD = 1000

print("\n计算第一步：诊所服务压力...")
clinic_main = clinic_main.copy()
clinic_main['demand'] = 0.0

for ci, cl in clinic_main.iterrows():
    count = 0
    for _, h in housing_main.iterrows():
        try:
            dist = nx.shortest_path_length(
                G_combined, cl['node'], h['node'], weight='length'
            )
            if dist <= THRESHOLD:
                count += 1
        except nx.NetworkXNoPath:
            pass
    clinic_main.at[ci, 'demand'] = count

clinic_main['supply_ratio'] = clinic_main['demand'].apply(
    lambda x: 1/x if x > 0 else 0
)

print("计算第二步：小区可达性得分...")
housing_main = housing_main.copy()
housing_main['accessibility'] = 0.0

for hi, h in housing_main.iterrows():
    score = 0
    for _, cl in clinic_main.iterrows():
        try:
            dist = nx.shortest_path_length(
                G_combined, h['node'], cl['node'], weight='length'
            )
            if dist <= THRESHOLD:
                score += cl['supply_ratio']
        except nx.NetworkXNoPath:
            pass
    housing_main.at[hi, 'accessibility'] = score

print("\n=== 各区平均步行可达性（路网距离版）===")
print(housing_main.groupby('所属区')['accessibility'].mean().sort_values())

housing_main.to_csv(r'D:\project222\housing_2sfca_network.csv', index=False, encoding='utf-8-sig')
print("\n✅ 结果保存至 housing_2sfca_network.csv")
