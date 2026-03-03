"""
天津老年人公共服务可达性研究
对基层医疗、三甲医院、公园绿地三类设施运行2SFCA
参数：步行速度3.5 km/h，阈值875m，标准0/1衰减
需求权重：街道65岁以上老龄化比例
"""

import pandas as pd
import numpy as np
import osmnx as ox
import networkx as nx
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# ============================================================
# 配置区（如需修改只改这里）
# ============================================================
BASE_DIR = Path(r"D:\project222")

STREET_FILE  = BASE_DIR / "street_with_coords.csv"
NETWORK_FILE = BASE_DIR / "tianjin_main_walk.graphml"

FACILITIES = [
    {
        "name":    "基层医疗",
        "file":    BASE_DIR / "poi_clinic_clean.csv",
        "out_col": "可达性_基层医疗",
        "out_file": BASE_DIR / "result_2sfca_clinic.csv",
    },
    {
        "name":    "三甲医院",
        "file":    BASE_DIR / "poi_sanjia_final.csv",
        "out_col": "可达性_三甲医院",
        "out_file": BASE_DIR / "result_2sfca_hospital.csv",
    },
    {
        "name":    "公园绿地",
        "file":    BASE_DIR / "poi_park_clean.csv",
        "out_col": "可达性_公园",
        "out_file": BASE_DIR / "result_2sfca_park.csv",
    },
]

WALK_SPEED_KMH  = 3.5
THRESHOLD_MIN   = 15
THRESHOLD_M     = WALK_SPEED_KMH * 1000 / 60 * THRESHOLD_MIN   # 875m
DEMAND_COL      = "65岁以上"
LON_COL         = "经度"
LAT_COL         = "纬度"

# ============================================================
# 工具函数
# ============================================================

def load_network(path):
    print(f"[路网] 加载 {path} ...")
    G = ox.load_graphml(path)
    print(f"[路网] 节点 {len(G.nodes):,}  边 {len(G.edges):,}")
    return G


def nearest_node(G, lon, lat):
    """返回图中距 (lon, lat) 最近的节点ID"""
    return ox.distance.nearest_nodes(G, X=lon, Y=lat)


def get_nodes_within(G, origin_node, threshold_m):
    """
    从origin_node出发，返回threshold_m内可达的所有节点集合。
    用 nx.single_source_dijkstra_path_length，权重=length(米)
    """
    lengths = nx.single_source_dijkstra_path_length(
        G, origin_node, cutoff=threshold_m, weight="length"
    )
    return set(lengths.keys())


def run_2sfca(G, streets_df, supply_df, threshold_m, demand_col):
    """
    标准2SFCA，0/1衰减。
    streets_df：需求点（街道质心），含 经度/纬度/demand_col
    supply_df ：供给点（设施），含 经度/纬度
    返回：与streets_df等长的Series，索引对齐
    """
    n_supply = len(supply_df)
    n_demand = len(streets_df)
    print(f"  供给点 {n_supply}  需求点 {n_demand}  阈值 {threshold_m:.0f}m")

    # --- Step 1：计算每个供给点的 Rj ---
    supply_df = supply_df.reset_index(drop=True)
    streets_df = streets_df.reset_index(drop=True)

    # 供给点最近节点
    supply_nodes = [
        nearest_node(G, row[LON_COL], row[LAT_COL])
        for _, row in supply_df.iterrows()
    ]

    # 需求点最近节点
    demand_nodes = [
        nearest_node(G, row[LON_COL], row[LAT_COL])
        for _, row in streets_df.iterrows()
    ]

    Rj = np.zeros(n_supply)
    print(f"  Step1: 计算供给点吸引力 Rj ...")
    for j in range(n_supply):
        if (j + 1) % 20 == 0 or j == n_supply - 1:
            print(f"    供给点 {j+1}/{n_supply}")
        reachable_nodes = get_nodes_within(G, supply_nodes[j], threshold_m)
        for i in range(n_demand):
            if demand_nodes[i] in reachable_nodes:
                Rj[j] += streets_df.iloc[i][demand_col]

    # 避免除零
    Rj_safe = np.where(Rj > 0, Rj, np.nan)

    # --- Step 2：汇总每个需求点的 Ai ---
    Ai = np.zeros(n_demand)
    print(f"  Step2: 计算需求点可达性 Ai ...")
    for i in range(n_demand):
        if (i + 1) % 20 == 0 or i == n_demand - 1:
            print(f"    需求点 {i+1}/{n_demand}")
        reachable_nodes = get_nodes_within(G, demand_nodes[i], threshold_m)
        for j in range(n_supply):
            if supply_nodes[j] in reachable_nodes and not np.isnan(Rj_safe[j]):
                Ai[i] += 1.0 / Rj_safe[j]

    return pd.Series(Ai, index=streets_df.index)


# ============================================================
# 主流程
# ============================================================

def main():
    # 加载街道数据
    streets = pd.read_csv(STREET_FILE, encoding="utf-8-sig")
    print(f"[街道] 共 {len(streets)} 条，需求列='{DEMAND_COL}'")
    print(f"  需求缺失：{streets[DEMAND_COL].isna().sum()} 条")

    # 加载路网（只加载一次，复用）
    G = load_network(NETWORK_FILE)

    # 逐设施计算
    for fac in FACILITIES:
        print(f"\n{'='*60}")
        print(f"[{fac['name']}] 开始计算 ...")

        # 读取供给点
        if not fac["file"].exists():
            print(f"  ⚠️  文件不存在，跳过：{fac['file']}")
            continue

        supply = pd.read_csv(fac["file"], encoding="utf-8-sig")
        print(f"  供给文件：{fac['file'].name}，共 {len(supply)} 条")
        print(f"  列名：{list(supply.columns)}")

        # 列名容错：统一经纬度列名
        col_map = {}
        for col in supply.columns:
            if col in ["lng", "lon", "longitude", "x", "经度"]:
                col_map[col] = LON_COL
            if col in ["lat", "latitude", "y", "纬度"]:
                col_map[col] = LAT_COL
        if col_map:
            supply = supply.rename(columns=col_map)

        # 删除坐标缺失行
        supply = supply.dropna(subset=[LON_COL, LAT_COL])
        print(f"  清洗后供给点：{len(supply)} 条")

        # 运行2SFCA
        scores = run_2sfca(G, streets, supply, THRESHOLD_M, DEMAND_COL)

        # 写出结果
        result = streets.copy()
        result[fac["out_col"]] = scores
        # 标准化（0-1）
        max_val = result[fac["out_col"]].max()
        if max_val > 0:
            result[fac["out_col"] + "_标准化"] = result[fac["out_col"]] / max_val
        else:
            result[fac["out_col"] + "_标准化"] = 0

        result.to_csv(fac["out_file"], index=False, encoding="utf-8-sig")
        print(f"\n[{fac['name']}] 完成 ✅")
        print(f"  可达性>0街道数：{(result[fac['out_col']] > 0).sum()} / {len(result)}")
        print(f"  各区均值：")
        print(result.groupby("所属区")[fac["out_col"]].mean().sort_values(ascending=False).to_string())
        print(f"  输出文件：{fac['out_file']}")

    print(f"\n{'='*60}")
    print("全部完成！")


if __name__ == "__main__":
    main()
