import osmnx as ox
import matplotlib.pyplot as plt
import networkx as nx

print("下载路网中...")
G = ox.graph_from_place("和平区, 天津市, 中国", network_type="walk")

print(f"节点数：{G.number_of_nodes()}")
print(f"边数：{G.number_of_edges()}")

largest = max(nx.weakly_connected_components(G), key=len)
ratio = len(largest) / G.number_of_nodes()
print(f"最大连通分量：{len(largest)}/{G.number_of_nodes()} = {ratio:.2%}")

# 关键：show=False，不弹窗，直接保存
fig, ax = ox.plot_graph(G, figsize=(12, 12), node_size=0, edge_linewidth=0.5, show=False, close=False)
fig.savefig(r"D:\project222\osm_walk_heping.png", dpi=150, bbox_inches="tight")
plt.close()
print("✅ 路网图保存至 osm_walk_heping.png")
