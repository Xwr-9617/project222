import osmnx as ox
import matplotlib.pyplot as plt

# 下载天津六区步行路网
G = ox.graph_from_place("和平区, 天津市, 中国", network_type="walk")

fig, ax = ox.plot_graph(G, figsize=(12, 12), node_size=0, edge_linewidth=0.5)
plt.savefig(r"D:\project222\osm_walk_heping.png", dpi=150)
print(f"节点数：{G.number_of_nodes()}")
print(f"边数：{G.number_of_edges()}")
