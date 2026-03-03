"""
2SFCA可达性计算
- 标准2SFCA：15分钟步行阈值
- 四类设施：医疗（三甲+基层）、公园、菜市场
医疗设施等级权重：

三甲医院：权重3

社区卫生服务中心：权重1

社区卫生服务站：权重0.5

公园面积权重： 先用等权=1（面积数据需要OSM polygon单独获取，作为后续优化）

步行时间阈值： 15分钟 = 900秒
"""

import osmnx as ox
import networkx as nx
import pandas as pd
import numpy as np
from shapely.geometry import Point
import warnings
warnings.filterwarnings("ignore")

# ── 参数设定 ──────────────────────────────────────────
THRESHOLD  = 900          # 15分钟 = 900秒
WALK_SPEED = 1.4          # 步行速度 m/s（标准值）
DATA_DIR   = r"D:\project222"
GRAPH_PATH = rf"{DATA_DIR}\osm_networks\tianjin_6dist_walk.graphml"

# 设施权重
CLINIC_WEIGHT = {
    "中心": 1.0,    # 社区卫生服务中心
    "站":   0.5,    # 社区卫生服务站
}
HOSPITAL_WEIGHT = 3.0    # 三甲医院
PARK_WEIGHT     = 1.0    # 公园（等权）
MARKET_WEIGHT   = 1.0    # 菜市场（等权）

# ── 读取路网 ──────────────────────────────────────────
print("读取路网...")
G = ox.load_graphml(GRAPH_PATH)

# 添加边权重（行驶时间，单位：秒）
for u, v, k, data in G.edges(data=True, keys=True):
    length = data.get("length", 0)
    data["travel_time"] = length / WALK_SPEED

print(f"路网节点：{G.number_of_nodes()}，边：{G.number_of_edges()}")

# ── 读取需求点（小区） ────────────────────────────────
print("读取小区数据...")
df_xiaoqu = pd.read_csv(rf"{DATA_DIR}\xiaoqu_final_v2.csv", encoding="utf-8-sig")
df_xiaoqu = df_xiaoqu[df_xiaoqu["经度"].notna() & df_xiaoqu["纬度"].notna()].copy()
df_xiaoqu = df_xiaoqu.reset_index(drop=True)
print(f"小区数：{len(df_xiaoqu)}")

# ── 读取设施数据 ──────────────────────────────────────
print("读取设施数据...")

# 基层医疗
df_clinic = pd.read_csv(rf"{DATA_DIR}\poi_clinic_clean.csv", encoding="utf-8-sig")
df_clinic = df_clinic[df_clinic["经度"].notna()].copy()
df_clinic["权重"] = df_clinic["名称"].apply(
    lambda x: 1.0 if "中心" in str(x) else 0.5
)

# 三甲医院
df_hospital = pd.read_csv(rf"{DATA_DIR}\poi_sanjia_final.csv", encoding="utf-8-sig")
df_hospital = df_hospital[df_hospital["经度"].notna()].copy()
df_hospital["权重"] = HOSPITAL_WEIGHT

# 合并医疗设施
df_medical = pd.concat([df_clinic, df_hospital], ignore_index=True)

# 公园
df_park = pd.read_csv(rf"{DATA_DIR}\poi_park_clean.csv", encoding="utf-8-sig")
df_park = df_park[df_park["经度"].notna()].copy()
df_park["权重"] = PARK_WEIGHT

# 菜市场
df_market = pd.read_csv(rf"{DATA_DIR}\poi_market.csv", encoding="utf-8-sig")
df_market = df_market[df_market["经度"].notna()].copy()
df_market["权重"] = MARKET_WEIGHT

print(f"  基层医疗：{len(df_clinic)}个（中心+站）")
print(f"  三甲医院：{len(df_hospital)}个")
print(f"  医疗合计：{len(df_medical)}个")
print(f"  公园：{len(df_park)}个")
print(f"  菜市场：{len(df_market)}个")


# ── 核心函数 ──────────────────────────────────────────
def get_nearest_node(G, lat, lng):
    """获取坐标最近的路网节点"""
    return ox.distance.nearest_nodes(G, lng, lat)


def compute_2sfca(G, df_demand, df_supply, threshold, tag):
    """
    标准2SFCA计算
    Step 1：对每个供给点j，找阈值内所有需求点k，计算Rj = Sj / sum(Pk)
    Step 2：对每个需求点i，累加阈值内所有供给点j的Rj
    """
    print(f"\n── {tag} 2SFCA计算 ──")
    print(f"  需求点：{len(df_demand)}，供给点：{len(df_supply)}")

    # 预计算所有点的最近路网节点
    print("  映射需求点到路网节点...")
    demand_nodes = ox.distance.nearest_nodes(
        G,
        df_demand["经度"].tolist(),
        df_demand["纬度"].tolist()
    )
    df_demand = df_demand.copy()
    df_demand["node"] = demand_nodes

    print("  映射供给点到路网节点...")
    supply_nodes = ox.distance.nearest_nodes(
        G,
        df_supply["经度"].tolist(),
        df_supply["纬度"].tolist()
    )
    df_supply = df_supply.copy()
    df_supply["node"] = supply_nodes

    # 需求点人口权重（老龄化比例）
    # Pk = 小区挂牌套数 × 老龄化比例（如果有），否则用1
    if "老龄化比例_65_final" in df_demand.columns:
        df_demand["Pk"] = df_demand["老龄化比例_65_final"]
    else:
        df_demand["Pk"] = 1.0

    # Step 1：计算每个供给点的Rj
    print("  Step 1：计算供给点可达比Rj...")
    Rj_list = []

    for idx, supply_row in df_supply.iterrows():
        j_node = supply_row["node"]
        Sj     = supply_row["权重"]

        # 从供给点出发，找阈值内所有路网节点
        try:
            subgraph = nx.ego_graph(
                G, j_node, radius=threshold,
                distance="travel_time"
            )
            reachable_nodes = set(subgraph.nodes())
        except Exception:
            Rj_list.append(0)
            continue

        # 阈值内的需求点
        mask = df_demand["node"].isin(reachable_nodes)
        Pk_sum = df_demand.loc[mask, "Pk"].sum()

        Rj = Sj / Pk_sum if Pk_sum > 0 else 0
        Rj_list.append(Rj)

        if (idx + 1) % 50 == 0:
            print(f"    供给点进度：{idx+1}/{len(df_supply)}")

    df_supply = df_supply.copy()
    df_supply["Rj"] = Rj_list

    # Step 2：计算每个需求点的可达性得分Ai
    print("  Step 2：计算需求点可达性Ai...")
    Ai_list = []

    for idx, demand_row in df_demand.iterrows():
        i_node = demand_row["node"]

        try:
            subgraph = nx.ego_graph(
                G, i_node, radius=threshold,
                distance="travel_time"
            )
            reachable_nodes = set(subgraph.nodes())
        except Exception:
            Ai_list.append(0)
            continue

        # 阈值内供给点的Rj之和
        mask = df_supply["node"].isin(reachable_nodes)
        Ai   = df_supply.loc[mask, "Rj"].sum()
        Ai_list.append(Ai)

        if (idx + 1) % 200 == 0:
            print(f"    需求点进度：{idx+1}/{len(df_demand)}")

    print(f"  ✅ {tag} 完成")
    return Ai_list


# ── 执行计算 ──────────────────────────────────────────
results = df_xiaoqu.copy()

# 医疗可达性
results["acc_medical"] = compute_2sfca(
    G, df_xiaoqu, df_medical, THRESHOLD, "医疗设施"
)

# 公园可达性
results["acc_park"] = compute_2sfca(
    G, df_xiaoqu, df_park, THRESHOLD, "公园绿地"
)

# 菜市场可达性
results["acc_market"] = compute_2sfca(
    G, df_xiaoqu, df_market, THRESHOLD, "菜市场"
)

# ── 标准化（Min-Max到0-1） ────────────────────────────
for col in ["acc_medical", "acc_park", "acc_market"]:
    col_norm = col + "_norm"
    vmin = results[col].min()
    vmax = results[col].max()
    results[col_norm] = (results[col] - vmin) / (vmax - vmin) if vmax > vmin else 0

# 综合可达性（等权平均）
results["acc_composite"] = results[
    ["acc_medical_norm", "acc_park_norm", "acc_market_norm"]
].mean(axis=1)

# ── 保存 ──────────────────────────────────────────────
out_path = rf"{DATA_DIR}\xiaoqu_accessibility.csv"
results.to_csv(out_path, index=False, encoding="utf-8-sig")

print(f"""
{'='*50}
计算完成！
{'='*50}
医疗可达性  acc_medical：均值{results['acc_medical'].mean():.4f}，std{results['acc_medical'].std():.4f}
公园可达性  acc_park：  均值{results['acc_park'].mean():.4f}，std{results['acc_park'].std():.4f}
菜市场可达性 acc_market：均值{results['acc_market'].mean():.4f}，std{results['acc_market'].std():.4f}
综合可达性  acc_composite：均值{results['acc_composite'].mean():.4f}

结果保存至：{out_path}
{'='*50}
""")
