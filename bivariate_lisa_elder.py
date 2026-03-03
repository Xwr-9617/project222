"""
基于老年人口加权2SFCA重跑双变量LISA
输入：street_analysis_elder.csv（含房价列）
输出：bivariate_lisa_elder_global.csv / bivariate_lisa_elder_results.csv
      table2_bivariate_lisa_summary_elder.csv / table3_key_streets_elder.csv
"""

import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

BASE_DIR = Path(r"D:\project222")

# ── 读取数据 ────────────────────────────────────────────────
df = pd.read_csv(BASE_DIR / "street_analysis_elder.csv", encoding="utf-8-sig")

# 合并房价（如果elder表没有）
price_col = None
for c in df.columns:
    if "均价" in c or "price" in c.lower() or "房价" in c:
        price_col = c
        break

if price_col is None:
    main = pd.read_csv(BASE_DIR / "street_analysis_main.csv", encoding="utf-8-sig")
    for c in main.columns:
        if "均价" in c or "price" in c.lower() or "房价" in c:
            price_col = c
            break
    df = df.merge(main[["街道名称", "所属区", price_col]], on=["街道名称","所属区"], how="left")

print(f"房价列：{price_col}，有效：{df[price_col].notna().sum()}条")
print(f"街道数：{len(df)}")

# ── 空间权重矩阵（基于经纬度的k近邻，k=4）─────────────────
from sklearn.neighbors import BallTree

coords = df[["纬度","经度"]].values
coords_rad = np.radians(coords)

# k=5（含自身），取4个邻居
tree = BallTree(coords_rad, metric="haversine")
distances, indices = tree.query(coords_rad, k=5)

n = len(df)
W = np.zeros((n, n))
for i in range(n):
    for j_idx in indices[i][1:]:   # 排除自身
        W[i, j_idx] = 1.0

# 行标准化
row_sums = W.sum(axis=1, keepdims=True)
row_sums[row_sums == 0] = 1
W_std = W / row_sums

# ── 双变量LISA函数 ──────────────────────────────────────────
def bivariate_lisa(x, y, W, n_perm=999, seed=42):
    """
    双变量局部Moran's I：Li = zi * sum(wij * zj_y)
    x：变量1（房价），y：变量2（可达性）
    返回：(global_I, p_global, local_I_array, p_local_array, quadrant_array)
    """
    x_std = (x - x.mean()) / x.std()
    y_std = (y - y.mean()) / y.std()

    # 全局双变量Moran's I
    Wy = W @ y_std
    global_I = (x_std * Wy).mean()

    # 置换检验（全局）
    np.random.seed(seed)
    I_perm = []
    for _ in range(n_perm):
        y_shuf = np.random.permutation(y_std)
        Wy_shuf = W @ y_shuf
        I_perm.append((x_std * Wy_shuf).mean())
    p_global = (np.sum(np.abs(I_perm) >= np.abs(global_I)) + 1) / (n_perm + 1)

    # 局部双变量Moran's I
    local_I = x_std * (W @ y_std)

    # 局部置换检验
    p_local = np.ones(len(x))
    for _ in range(n_perm):
        y_shuf = np.random.permutation(y_std)
        local_shuf = x_std * (W @ y_shuf)
        p_local += (np.abs(local_shuf) >= np.abs(local_I)).astype(float)
    p_local = p_local / (n_perm + 1)

    # 象限分类（p<0.05显著）
    quadrant = np.array(["ns"] * len(x))
    sig = p_local < 0.05
    quadrant[sig & (x_std > 0) & (Wy > 0)] = "HH"
    quadrant[sig & (x_std > 0) & (Wy <= 0)] = "HL"
    quadrant[sig & (x_std <= 0) & (Wy > 0)] = "LH"
    quadrant[sig & (x_std <= 0) & (Wy <= 0)] = "LL"

    return global_I, p_global, local_I, p_local, quadrant


# ── 对各类可达性跑双变量LISA ────────────────────────────────
ACC_COLS = {
    "基层医疗": "基层医疗_Ai",
    "三甲医院": "三甲医院_Ai",
    "公园":     "公园_Ai",
    "菜市场":   "菜市场_Ai",
    "综合可达性": "综合可达性",
}

price = df[price_col].fillna(df[price_col].median()).values

global_rows = []
lisa_df = df[["街道名称","所属区"]].copy()

for label, col in ACC_COLS.items():
    if col not in df.columns:
        continue

    acc = df[col].fillna(0).values
    gI, gp, lI, lp, quad = bivariate_lisa(price, acc, W_std)

    global_rows.append({
        "设施类型": label,
        "全局双变量_I": round(gI, 4),
        "p值": round(gp, 4),
        "显著性": "***" if gp < 0.001 else ("**" if gp < 0.01 else ("*" if gp < 0.05 else ("†" if gp < 0.1 else "ns")))
    })

    lisa_df[f"{label}_type"]    = quad
    lisa_df[f"{label}_localI"]  = lI
    lisa_df[f"{label}_p"]       = lp

    print(f"[{label}]  全局I={gI:.4f}  p={gp:.4f}")
    counts = pd.Series(quad).value_counts()
    print(f"  {counts.to_dict()}")

# ── 保存全局结果 ──────────────────────────────────────────
global_df = pd.DataFrame(global_rows)
global_df.to_csv(BASE_DIR / "bivariate_lisa_elder_global.csv", index=False, encoding="utf-8-sig")
print(f"\n✅ 全局结果：bivariate_lisa_elder_global.csv")

# ── 合并到完整表 ───────────────────────────────────────────
lisa_full = df.merge(lisa_df, on=["街道名称","所属区"], how="left")
lisa_full.to_csv(BASE_DIR / "bivariate_lisa_elder_results.csv", index=False, encoding="utf-8-sig")
print(f"✅ 局部结果：bivariate_lisa_elder_results.csv")

# ── Table 2：LISA类型统计 ──────────────────────────────────
summary_rows = []
for label, col in ACC_COLS.items():
    type_col = f"{label}_type"
    if type_col not in lisa_df.columns:
        continue
    counts = lisa_df[type_col].value_counts()
    total_sig = counts.drop("ns", errors="ignore").sum()
    summary_rows.append({
        "设施类型": label,
        "HH": counts.get("HH", 0),
        "HL": counts.get("HL", 0),
        "LH": counts.get("LH", 0),
        "LL": counts.get("LL", 0),
        "ns": counts.get("ns", 0),
        "显著街道合计": total_sig,
    })

summary_df = pd.DataFrame(summary_rows)
summary_df.to_csv(BASE_DIR / "table2_bivariate_lisa_summary_elder.csv", index=False, encoding="utf-8-sig")
print(f"✅ Table2：table2_bivariate_lisa_summary_elder.csv")
print(summary_df.to_string(index=False))

# ── Table 3：关键街道清单 ──────────────────────────────────
key_rows = []
focus_pairs = [
    ("三甲医院", "HL"),
    ("公园", "HH"),
    ("菜市场", "LL"),
    ("综合可达性", "LL"),
    ("基层医疗", "LH"),
]

for label, qtype in focus_pairs:
    type_col = f"{label}_type"
    if type_col not in lisa_df.columns:
        continue
    sub = lisa_full[lisa_df[type_col] == qtype][
        ["街道名称","所属区", price_col, f"{ACC_COLS[label]}", f"{label}_localI", f"{label}_p"]
    ].copy()
    sub["设施类型"] = label
    sub["LISA类型"] = qtype
    sub = sub.rename(columns={
        price_col: "均价",
        ACC_COLS[label]: "可达性Ai",
        f"{label}_localI": "局部I",
        f"{label}_p": "p值",
    })
    key_rows.append(sub)

if key_rows:
    key_df = pd.concat(key_rows, ignore_index=True)
    key_df = key_df[["设施类型","LISA类型","街道名称","所属区","均价","可达性Ai","局部I","p值"]]
    key_df = key_df.sort_values(["设施类型","LISA类型","均价"], ascending=[True,True,False])
    key_df.to_csv(BASE_DIR / "table3_key_streets_elder.csv", index=False, encoding="utf-8-sig")
    print(f"✅ Table3：table3_key_streets_elder.csv（{len(key_df)}条）")
    print(key_df.to_string(index=False))

print(f"\n全部完成！")
