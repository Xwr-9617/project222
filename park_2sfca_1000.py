import pandas as pd
import numpy as np
import osmnx as ox
import networkx as nx

BASE = r'D:\project222'
MAIN = ['和平区', '河东区', '河西区', '南开区', '河北区', '红桥区']
THRESHOLD = 1000

# 读取数据
housing = pd.read_csv(f'{BASE}/housing_clean.csv')
park    = pd.read_csv(f'{BASE}/park_clean.csv')

housing_main = housing[housing['所属区'].isin(MAIN)].copy()
park_main    = park[park['所属区'].isin(MAIN)].copy()

print(f"小区数：{len(housing_main)}，公园数：{len(park_main)}")

# 加载已保存的路网
G = ox.load_graphml(f'{BASE}/tianjin_main_walk.graphml')
print("路网加载完成")

# snap到最近节点
housing_main['node'] = housing_main.apply(
    lambda r: ox.nearest_nodes(G, X=r['longitude'], Y=r['latitude']), axis=1
)
park_main['node'] = park_main.apply(
    lambda r: ox.nearest_nodes(G, X=r['经度'], Y=r['纬度']), axis=1
)

# 第一步：公园服务压力
park_main = park_main.copy()
park_main['demand'] = 0.0

for ci, pk in park_main.iterrows():
    count = 0
    for _, h in housing_main.iterrows():
        try:
            dist = nx.shortest_path_length(G, pk['node'], h['node'], weight='length')
            if dist <= THRESHOLD:
                count += 1
        except nx.NetworkXNoPath:
            pass
    park_main.at[ci, 'demand'] = count

park_main['supply_ratio'] = park_main['demand'].apply(lambda x: 1/x if x > 0 else 0)

# 第二步：小区公园可达性
housing_main = housing_main.copy()
housing_main['park_accessibility'] = 0.0

for hi, h in housing_main.iterrows():
    score = 0
    for _, pk in park_main.iterrows():
        try:
            dist = nx.shortest_path_length(G, h['node'], pk['node'], weight='length')
            if dist <= THRESHOLD:
                score += pk['supply_ratio']
        except nx.NetworkXNoPath:
            pass
    housing_main.at[hi, 'park_accessibility'] = score

print("\n=== 各区平均公园步行可达性（路网版）===")
print(housing_main.groupby('所属区')['park_accessibility'].mean().sort_values())

print("\n=== 公园可达性为0的小区数 ===")
print(housing_main[housing_main['park_accessibility']==0]['所属区'].value_counts())

housing_main.to_csv(f'{BASE}/park_2sfca_network.csv', index=False, encoding='utf-8-sig')
print("\n✅ 结果保存至 park_2sfca_network.csv")
