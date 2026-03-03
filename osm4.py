import osmnx as ox
import networkx as nx
import os

SAVE_DIR = r"D:\project222\osm_networks"

DISTRICTS = ["和平区", "河东区", "河西区", "南开区", "河北区", "红桥区"]

# 读取并合并六区路网
print("合并六区路网...")
graphs = []
for dist in DISTRICTS:
    path = os.path.join(SAVE_DIR, f"{dist}_walk.graphml")
    G = ox.load_graphml(path)
    print(f"  [{dist}] 节点{G.number_of_nodes()} 边{G.number_of_edges()}")
    graphs.append(G)

# compose合并
G_all = nx.compose_all(graphs)
print(f"\n合并后：节点{G_all.number_of_nodes()} 边{G_all.number_of_edges()}")

# 检查连通性
largest = max(nx.weakly_connected_components(G_all), key=len)
ratio = len(largest) / G_all.number_of_nodes()
print(f"最大连通分量：{len(largest)}/{G_all.number_of_nodes()} = {ratio:.2%}")

# 保存合并路网
save_path = os.path.join(SAVE_DIR, "tianjin_6dist_walk.graphml")
ox.save_graphml(G_all, save_path)
print(f"\n✅ 合并路网保存至 {save_path}")
