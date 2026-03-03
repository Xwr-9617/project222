"""
天津老年人公共服务步行可达性 —— 老年人口加权 2SFCA
需求权重：各街道 65岁以上老年人口数（绝对值）
四类设施：基层医疗 / 三甲医院 / 公园 / 菜市场
阈值：875m（3.5km/h × 15min）
输出：覆盖原有结果文件 + 汇总到 street_analysis_main_elder.csv
"""

import pandas as pd
import numpy as np
import osmnx as ox
import networkx as nx
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

# ============================================================
# 参数配置
# ============================================================
BASE_DIR = Path(r"D:\project222")

STREET_FILE  = BASE_DIR / "street_with_coords.csv"
NETWORK_FILE = BASE_DIR / "tianjin_main_walk.graphml"

WALK_SPEED_KMH = 3.5
THRESHOLD_MIN  = 15
THRESHOLD_M    = WALK_SPEED_KMH * 1000 / 60 * THRESHOLD_MIN  # 875m

DEMAND_COL = "65岁以上"   # ← 核心修改：绝对老年人口数
LON_COL    = "经度"
LAT_COL    = "纬度"

# 供给点权重（设施能力）
CLINIC_WEIGHTS = {"中心": 1.0, "站": 0.5}   # 基层医疗分级权重
HOSPITAL_W     = 3.0   # 三甲医院
PARK_W         = 1.0   # 公园（等权）
MARKET_W       = 1.0   # 菜市场（等权）

# 四类设施配置
FACILITIES = [
    {
        "name":     "基层医疗",
        "file":     BASE_DIR / "poi_clinic_clean.csv",
        "weighted": True,   # 需要按名称赋权
        "out_col":  "基层医疗_Ai",
        "out_file": BASE_DIR / "result_2sfca_clinic_elder.csv",
    },
    {
        "name":     "三甲医院",
        "file":     BASE_DIR / "poi_sanjia_final.csv",
        "weighted": False,
        "fixed_w":  HOSPITAL_W,
        "out_col":  "三甲医院_Ai",
        "out_file": BASE_DIR / "result_2sfca_hospital_elder.csv",
    },
    {
        "name":     "公园",
        "file":     BASE_DIR / "poi_park_clean.csv",
        "weighted": False,
        "fixed_w":  PARK_W,
        "out_col":  "公园_Ai",
        "out_file": BASE_DIR / "result_2sfca_park_elder.csv",
    },
    {
        "name":     "菜市场",
        "file":     BASE_DIR / "poi_market.csv",
        "weighted": False,
        "fixed_w":  MARKET_W,
        "out_col":  "菜市场_Ai",
        "out_file": BASE_DIR / "result_2sfca_market_elder.csv",
    },
]

# ============================================================
# 工具函数
# ============================================================

def standardize_cols(df):
    """统一经纬度列名"""
    col_map = {}
    for c in df.columns:
        if c in ["lng", "lon", "longitude", "x", "经度"]:
            col_map[c] = LON_COL
        if c in ["lat", "latitude", "y", "纬度"]:
            col_map[c] = LAT_COL
    return df.rename(columns=col_map)


def get_nodes_within(G, origin_node, threshold_m):
    """返回从origin_node出发threshold_m米内可达的所有节点集合"""
    lengths = nx.single_source_dijkstra_path_length(
        G, origin_node, cutoff=threshold_m, weight="length"
    )
    return set(lengths.keys())


def run_2sfca_elder(G, streets_df, supply_df, threshold_m, label):
    """
    老年人口加权标准2SFCA
    streets_df：需求点（街道质心），含 DEMAND_COL（65岁以上人口数）
    supply_df ：供给点，含 经度/纬度/权重
    返回：与streets_df等长的Ai Series
    """
    print(f"\n{'─'*55}")
    print(f"  [{label}] 开始2SFCA计算")
    print(f"  需求点：{len(streets_df)}个街道 | 供给点：{len(supply_df)}个 | 阈值：{threshold_m:.0f}m")

    streets_df = streets_df.reset_index(drop=True)
    supply_df  = supply_df.reset_index(drop=True)

    # 映射到路网节点
    print("  映射需求点到路网节点...")
    demand_nodes = ox.distance.nearest_nodes(
        G,
        streets_df[LON_COL].tolist(),
        streets_df[LAT_COL].tolist()
    )

    print("  映射供给点到路网节点...")
    supply_nodes = ox.distance.nearest_nodes(
        G,
        supply_df[LON_COL].tolist(),
        supply_df[LAT_COL].tolist()
    )

    # ── Step 1：计算每个供给点的服务能力 Rj ──────────────────
    print(f"  Step 1：计算供给点服务能力 Rj（共{len(supply_df)}个）...")
    Rj = np.zeros(len(supply_df))

    for j in range(len(supply_df)):
        if (j + 1) % 10 == 0 or j == len(supply_df) - 1:
            print(f"    供给点 {j+1}/{len(supply_df)}", end="\r")

        reachable = get_nodes_within(G, supply_nodes[j], threshold_m)

        # 阈值内老年人口总量（分母）
        elder_sum = 0.0
        for i in range(len(streets_df)):
            if demand_nodes[i] in reachable:
                elder_sum += streets_df.iloc[i][DEMAND_COL]

        # Rj = 供给能力Sj / 覆盖范围内老年人口数
        Sj = supply_df.iloc[j]["权重"]
        Rj[j] = Sj / elder_sum if elder_sum > 0 else 0.0

    print(f"\n  Step 1 完成，Rj > 0 的供给点：{(Rj > 0).sum()}/{len(supply_df)}")

    # ── Step 2：计算每个街道的可达性 Ai ──────────────────────
    print(f"  Step 2：计算街道可达性 Ai（共{len(streets_df)}个街道）...")
    Ai = np.zeros(len(streets_df))

    for i in range(len(streets_df)):
        if (i + 1) % 10 == 0 or i == len(streets_df) - 1:
            print(f"    街道 {i+1}/{len(streets_df)}", end="\r")

        reachable = get_nodes_within(G, demand_nodes[i], threshold_m)

        for j in range(len(supply_df)):
            if supply_nodes[j] in reachable and Rj[j] > 0:
                Ai[i] += Rj[j]

    print(f"\n  Step 2 完成，Ai > 0 的街道：{(Ai > 0).sum()}/{len(streets_df)}")
    print(f"  [{label}] ✅ 完成  均值={Ai.mean():.6f}  最大={Ai.max():.6f}")

    return pd.Series(Ai, index=streets_df.index)


# ============================================================
# 主流程
# ============================================================

def main():
    # 加载街道数据
    streets = pd.read_csv(STREET_FILE, encoding="utf-8-sig")
    print(f"{'='*55}")
    print(f"街道数：{len(streets)}，需求列：'{DEMAND_COL}'")
    print(f"老年人口范围：{streets[DEMAND_COL].min():.0f} ~ {streets[DEMAND_COL].max():.0f}")
    print(f"阈值：{THRESHOLD_M:.0f}m（{WALK_SPEED_KMH}km/h × {THRESHOLD_MIN}min）")
    print(f"{'='*55}")

    # 加载路网（只加载一次）
    print(f"\n[路网] 加载 {NETWORK_FILE.name} ...")
    G = ox.load_graphml(str(NETWORK_FILE))
    print(f"[路网] 节点 {len(G.nodes):,}  边 {len(G.edges):,}")

    all_results = streets.copy()

    # 逐类设施计算
    for fac in FACILITIES:
        print(f"\n{'='*55}")
        print(f"设施：{fac['name']}  文件：{fac['file'].name}")

        if not fac["file"].exists():
            print(f"  ⚠️  文件不存在，跳过：{fac['file']}")
            all_results[fac["out_col"]] = 0.0
            continue

        # 读取供给点
        supply = pd.read_csv(fac["file"], encoding="utf-8-sig")
        supply = standardize_cols(supply)
        supply = supply.dropna(subset=[LON_COL, LAT_COL]).reset_index(drop=True)

        # 赋予供给权重
        if fac.get("weighted"):
            # 基层医疗：按名称区分中心/站
            name_col = None
            for c in supply.columns:
                if "名称" in c or "name" in c.lower():
                    name_col = c
                    break
            if name_col:
                supply["权重"] = supply[name_col].apply(
                    lambda x: 1.0 if "中心" in str(x) else 0.5
                )
            else:
                supply["权重"] = 1.0
        else:
            supply["权重"] = fac["fixed_w"]

        print(f"  供给点：{len(supply)}个  权重均值：{supply['权重'].mean():.2f}")

        # 运行2SFCA
        ai_scores = run_2sfca_elder(G, streets, supply, THRESHOLD_M, fac["name"])

        # 保存单设施结果
        result_single = streets[["街道名称", "所属区", LON_COL, LAT_COL, DEMAND_COL]].copy()
        result_single[fac["out_col"]] = ai_scores.values
        result_single.to_csv(fac["out_file"], index=False, encoding="utf-8-sig")
        print(f"  单设施结果已保存：{fac['out_file'].name}")

        # 汇入总表
        all_results[fac["out_col"]] = ai_scores.values

    # ── 综合可达性（Min-Max标准化后等权平均）────────────────
    print(f"\n{'='*55}")
    print("计算综合可达性...")

    cols_Ai = [f["out_col"] for f in FACILITIES]
    for col in cols_Ai:
        if col not in all_results.columns:
            all_results[col] = 0.0
        vmin = all_results[col].min()
        vmax = all_results[col].max()
        norm_col = col.replace("_Ai", "_norm")
        if vmax > vmin:
            all_results[norm_col] = (all_results[col] - vmin) / (vmax - vmin)
        else:
            all_results[norm_col] = 0.0

    norm_cols = [c.replace("_Ai", "_norm") for c in cols_Ai]
    all_results["综合可达性"] = all_results[norm_cols].mean(axis=1)

    # ── 保存汇总结果 ─────────────────────────────────────────
    out_main = BASE_DIR / "street_analysis_elder.csv"
    all_results.to_csv(out_main, index=False, encoding="utf-8-sig")

    # ── 打印汇总统计 ─────────────────────────────────────────
    print(f"\n{'='*55}")
    print("✅ 全部完成！各设施可达性统计：")
    print(f"{'='*55}")
    for fac in FACILITIES:
        col = fac["out_col"]
        if col in all_results.columns:
            vals = all_results[col]
            nonzero = (vals > 0).sum()
            print(f"\n  {fac['name']}（{col}）")
            print(f"    可达街道：{nonzero}/{len(all_results)}")
            print(f"    均值={vals.mean():.6f}  最大={vals.max():.6f}  最小={vals.min():.6f}")

    print(f"\n  综合可达性")
    print(f"    均值={all_results['综合可达性'].mean():.4f}")
    print(f"\n各区综合可达性均值排序：")
    print(all_results.groupby("所属区")["综合可达性"].mean()
          .sort_values(ascending=False).to_string())

    print(f"\n{'='*55}")
    print(f"输出文件：")
    print(f"  {out_main.name}           — 汇总主表（含四类Ai + 综合可达性）")
    for fac in FACILITIES:
        print(f"  {fac['out_file'].name}")
    print(f"{'='*55}")


if __name__ == "__main__":
    main()
