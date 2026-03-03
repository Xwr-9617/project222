"""
双变量 LISA 分析
X = 街道均价中位数（链家数据聚合）
Y = 各类设施可达性 Ai（基层医疗 / 三甲医院 / 公园 / 菜市场 / 综合可达性）
空间权重：KNN(K=5)，行标准化
输出：
  bivariate_lisa_results.csv   全部街道 × 全部设施的 LISA 分类
  bivariate_lisa_summary.csv   各设施显著聚集类型统计
"""

import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path

# ── libpysal / esda ──────────────────────────────────────────
from libpysal.weights import KNN
from esda.moran import Moran_BV, Moran_BV_matrix
from esda import Moran_Local_BV

BASE_DIR = Path(r"D:\project222")

# ============================================================
# 1. 读取数据
# ============================================================
street_main = pd.read_csv(BASE_DIR / "street_analysis_main.csv", encoding="utf-8-sig")
xiaoqu_main = pd.read_csv(BASE_DIR / "xiaoqu_analysis_main.csv", encoding="utf-8-sig")

ACC_COLS = {
    "基层医疗": "基层医疗_Ai",
    "三甲医院": "三甲医院_Ai",
    "公园":    "公园_Ai",
    "菜市场":  "菜市场_Ai",
    "综合可达性": "综合可达性",
}

# ============================================================
# 2. 聚合街道均价（中位数）
# ============================================================
price_agg = (
    xiaoqu_main
    .dropna(subset=["参考均价", "街道", "所属区"])
    .groupby(["街道", "所属区"])["参考均价"]
    .median()
    .reset_index()
    .rename(columns={"街道": "街道名称", "参考均价": "街道均价中位数"})
)

df = street_main.merge(price_agg, on=["街道名称", "所属区"], how="left")
print(f"街道总数：{len(df)}，有均价：{df['街道均价中位数'].notna().sum()}")

# 有均价才参与 LISA
df_valid = df.dropna(subset=["街道均价中位数"]).copy().reset_index(drop=True)
print(f"参与 LISA 的街道数：{len(df_valid)}")

# ============================================================
# 3. 构建空间权重矩阵 KNN(K=5)
# ============================================================
coords = list(zip(df_valid["经度"], df_valid["纬度"]))
W = KNN.from_array(coords, k=5)
W.transform = "r"   # 行标准化
print(f"空间权重矩阵：KNN(K=5)，{len(W.neighbors)} 个单元")

# ============================================================
# 4. 辅助：z-score 标准化
# ============================================================
def zscore(arr):
    a = np.array(arr, dtype=float)
    return (a - a.mean()) / (a.std(ddof=0) + 1e-12)

# X 固定为均价 z-score
zx = zscore(df_valid["街道均价中位数"].values)

# ============================================================
# 5. 双变量全局 Moran's I（对每类可达性）
# ============================================================
print("\n--- 双变量全局 Moran's I（均价 × 各类可达性）---")
global_rows = []
for label, col in ACC_COLS.items():
    zy = zscore(df_valid[col].values)
    bv = Moran_BV(zx, zy, W, permutations=999)
    sig = "***" if bv.p_sim < 0.001 else "**" if bv.p_sim < 0.01 else "*" if bv.p_sim < 0.05 else "†" if bv.p_sim < 0.1 else "ns"
    print(f"  {label:8s}  I={bv.I:.4f}  p={bv.p_sim:.4f} {sig}")
    global_rows.append({
        "设施": label, "双变量全局I": round(bv.I, 4),
        "p值(置换)": round(bv.p_sim, 4), "显著性": sig
    })

global_df = pd.DataFrame(global_rows)

# ============================================================
# 6. 局部双变量 LISA（Moran_Local_BV）
# ============================================================
# LISA 类型定义（基于 z-score 符号 + 显著性）
# quad: 1=HH 2=LH 3=LL 4=HL
QUAD_LABELS = {1: "HH", 2: "LH", 3: "LL", 4: "HL"}

all_results = []
summary_rows = []

for label, col in ACC_COLS.items():
    zy = zscore(df_valid[col].values)
    lisa = Moran_Local_BV(zx, zy, W, permutations=999, seed=42)

    sig_mask = lisa.p_sim < 0.05   # 显著阈值
    quad_labels = np.array([QUAD_LABELS.get(q, "ns") for q in lisa.q])
    quad_labels[~sig_mask] = "ns"

    for i, row in df_valid.iterrows():
        all_results.append({
            "街道名称": row["街道名称"],
            "所属区":   row["所属区"],
            "均价中位数": row["街道均价中位数"],
            f"{label}_Ai": row[col],
            f"{label}_LisaI": round(lisa.Is[i], 4),
            f"{label}_p":    round(lisa.p_sim[i], 4),
            f"{label}_quad": lisa.q[i],
            f"{label}_type": quad_labels[i],
        })

    # 统计各类型
    for t in ["HH", "LL", "HL", "LH", "ns"]:
        n = (quad_labels == t).sum()
        summary_rows.append({"设施": label, "LISA类型": t, "街道数": int(n)})

    print(f"\n{label} 显著街道（p<0.05）：")
    sig_df = df_valid[sig_mask][["街道名称", "所属区"]].copy()
    sig_df["类型"] = quad_labels[sig_mask]
    sig_df[f"{label}_Ai"] = df_valid.loc[sig_mask, col].values
    sig_df["均价中位数"] = df_valid.loc[sig_mask, "街道均价中位数"].values
    print(sig_df.to_string(index=False))

# ============================================================
# 7. 整理输出
# ============================================================
# 宽表：每街道一行，各设施 LISA 结果横向展开
base_cols = ["街道名称", "所属区", "均价中位数"]

# 先建一个索引对齐的基础 df
base_df = df_valid[["街道名称", "所属区", "街道均价中位数"]].rename(
    columns={"街道均价中位数": "均价中位数"}
).reset_index(drop=True)

# 逐设施追加列
for label, col in ACC_COLS.items():
    zy = zscore(df_valid[col].values)
    lisa = Moran_Local_BV(zx, zy, W, permutations=999, seed=42)
    sig_mask = lisa.p_sim < 0.05
    quad_labels = np.array([QUAD_LABELS.get(q, "ns") for q in lisa.q])
    quad_labels[~sig_mask] = "ns"

    base_df[f"{label}_Ai"]   = df_valid[col].values
    base_df[f"{label}_p"]    = lisa.p_sim.round(4)
    base_df[f"{label}_type"] = quad_labels

out_results = BASE_DIR / "bivariate_lisa_results.csv"
out_summary = BASE_DIR / "bivariate_lisa_summary.csv"
out_global  = BASE_DIR / "bivariate_lisa_global.csv"

base_df.to_csv(out_results, index=False, encoding="utf-8-sig")
pd.DataFrame(summary_rows).to_csv(out_summary, index=False, encoding="utf-8-sig")
global_df.to_csv(out_global, index=False, encoding="utf-8-sig")

print("\n✅ 输出文件：")
print(f"  {out_results.name}   — 街道级详细 LISA 分类")
print(f"  {out_summary.name}   — 各设施 LISA 类型统计")
print(f"  {out_global.name}    — 双变量全局 Moran's I")

# 最终汇总打印
print("\n=== 各设施 LISA 类型统计 ===")
print(pd.DataFrame(summary_rows).pivot(index="设施", columns="LISA类型", values="街道数").fillna(0).astype(int).to_string())
