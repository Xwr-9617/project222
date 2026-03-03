import osmnx as ox
import os

SAVE_DIR = r"D:\project222\osm_networks"
os.makedirs(SAVE_DIR, exist_ok=True)

DISTRICTS = {
    "和平区": "和平区, 天津市, 中国",
    "河东区": "河东区, 天津市, 中国",
    "河西区": "河西区, 天津市, 中国",
    "南开区": "南开区, 天津市, 中国",
    "河北区": "河北区, 天津市, 中国",
    "红桥区": "红桥区, 天津市, 中国",
}

for dist_name, query in DISTRICTS.items():
    save_path = os.path.join(SAVE_DIR, f"{dist_name}_walk.graphml")
    if os.path.exists(save_path):
        print(f"[{dist_name}] 已存在，跳过")
        continue
    print(f"[{dist_name}] 下载中...")
    G = ox.graph_from_place(query, network_type="walk")
    ox.save_graphml(G, save_path)
    print(f"[{dist_name}] ✅ 节点{G.number_of_nodes()} 边{G.number_of_edges()} → {save_path}")
