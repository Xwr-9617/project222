import osmnx as ox
import networkx as nx
import os

SAVE_DIR = r"D:\project222\osm_networks"

print("下载天津六区合并路网...")

# 用多边形列表一次性下载覆盖六区的路网
G_all = ox.graph_from_place(
    ["和平区, 天津市, 中国",
     "河东区, 天津市, 中国",
     "河西区, 天津市, 中国",
     "南开区, 天津市, 中国",
     "河北区, 天津市, 中国",
     "红桥区, 天津市, 中国"],
    network_type="walk"
)

print(f"节点数：{G_all.number_of_nodes()}")
print(f"边数：{G_all.number_of_edges()}")

largest = max(nx.weakly_connected_components(G_all), key=len)
ratio = len(largest) / G_all.number_of_nodes()
print(f"最大连通分量：{len(largest)}/{G_all.number_of_nodes()} = {ratio:.2%}")

save_path = os.path.join(SAVE_DIR, "tianjin_6dist_walk.graphml")
ox.save_graphml(G_all, save_path)
print(f"✅ 保存至 {save_path}")
