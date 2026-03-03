# D:\project222\bivariate_lisa_elder.py
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.neighbors import BallTree
import warnings
warnings.filterwarnings("ignore")

BASE_DIR = Path(r"D:\project222")

df = pd.read_csv(BASE_DIR / "street_analysis_elder.csv", encoding="utf-8-sig")
price_src = pd.read_csv(BASE_DIR / "bivariate_lisa_results.csv", encoding="utf-8-sig")
df = df.merge(price_src[["街道名称","所属区","均价中位数"]], on=["街道名称","所属区"], how="left")
price_col = "均价中位数"
print(f"街道数：{len(df)}  房价有效：{df[price_col].notna().sum()}")

# k=4近邻空间权重矩阵
coords_rad = np.radians(df[["纬度","经度"]].values)
tree = BallTree(coords_rad, metric="haversine")
_, indices = tree.query(coords_rad, k=5)
n = len(df)
W = np.zeros((n, n))
for i in range(n):
    for j in indices[i][1:]:
        W[i, j] = 1.0
row_sums = W.sum(axis=1, keepdims=True)
row_sums[row_sums == 0] = 1
W_std = W / row_sums

def bivariate_lisa(x, y, W, n_perm=999, seed=42):
    x_std = (x - x.mean()) / x.std()
    y_std = (y - y.mean()) / y.std()
    Wy = W @ y_std
    global_I = (x_std * Wy).mean()
    np.random.seed(seed)
    I_perm = [(x_std * (W @ np.random.permutation(y_std))).mean() for _ in range(n_perm)]
    p_global = (np.sum(np.abs(I_perm) >= np.abs(global_I)) + 1) / (n_perm + 1)
    local_I = x_std * Wy
    p_local = np.ones(n)
    for _ in range(n_perm):
        local_shuf = x_std * (W @ np.random.permutation(y_std))
        p_local += (np.abs(local_shuf) >= np.abs(local_I)).astype(float)
    p_local /= (n_perm + 1)
    quadrant = np.array(["ns"] * n)
    sig = p_local < 0.05
    quadrant[sig & (x_std > 0) & (Wy > 0)] = "HH"
    quadrant[sig & (x_std > 0) & (Wy <= 0)] = "HL"
    quadrant[sig & (x_std <= 0) & (Wy > 0)] = "LH"
    quadrant[sig & (x_std <= 0) & (Wy <= 0)] = "LL"
    return global_I, p_global, local_I, p_local, quadrant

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
    acc = df[col].fillna(0).values
    gI, gp, lI, lp, quad = bivariate_lisa(price, acc, W_std)
    global_rows.append({
        "设施类型": label,
        "全局I": round(gI, 4),
        "p值": round(gp, 4),
        "显著性": "***" if gp<0.001 else ("**" if gp<0.01 else ("*" if gp<0.05 else ("†" if gp<0.1 else "ns")))
    })
    lisa_df[f"{label}_type"] = quad
    lisa_df[f"{label}_localI"] = lI
    lisa_df[f"{label}_p"] = lp
    print(f"[{label}]  I={gI:.4f}  p={gp:.4f}  {pd.Series(quad).value_counts().to_dict()}")

global_df = pd.DataFrame(global_rows)
global_df.to_csv(BASE_DIR / "bivariate_lisa_elder_global.csv", index=False, encoding="utf-8-sig")

lisa_full = df.merge(lisa_df, on=["街道名称","所属区"])
lisa_full.to_csv(BASE_DIR / "bivariate_lisa_elder_results.csv", index=False, encoding="utf-8-sig")

# Table 2
summary_rows = []
for label, col in ACC_COLS.items():
    tc = f"{label}_type"
    counts = lisa_df[tc].value_counts()
    summary_rows.append({
        "设施类型": label,
        "HH": counts.get("HH",0), "HL": counts.get("HL",0),
        "LH": counts.get("LH",0), "LL": counts.get("LL",0),
        "ns": counts.get("ns",0),
        "显著合计": counts.drop("ns",errors="ignore").sum()
    })
summary_df = pd.DataFrame(summary_rows)
summary_df.to_csv(BASE_DIR / "table2_lisa_summary_elder.csv", index=False, encoding="utf-8-sig")
print("\nTable 2 LISA类型统计：")
print(summary_df.to_string(index=False))

# Table 3
key_rows = []
for label, qtype in [("三甲医院","HL"),("公园","HH"),("菜市场","LL"),("综合可达性","LL"),("基层医疗","LH")]:
    tc = f"{label}_type"
    sub = lisa_full[lisa_full[tc]==qtype][["街道名称","所属区",price_col,ACC_COLS[label],f"{label}_localI",f"{label}_p"]].copy()
    sub["设施类型"]=label; sub["LISA类型"]=qtype
    sub.columns = ["街道名称","所属区","均价","可达性Ai","局部I","p值","设施类型","LISA类型"]
    key_rows.append(sub)

if key_rows:
    key_df = pd.concat(key_rows)[["设施类型","LISA类型","街道名称","所属区","均价","可达性Ai","局部I","p值"]]
    key_df.to_csv(BASE_DIR / "table3_key_streets_elder.csv", index=False, encoding="utf-8-sig")
    print(f"\nTable 3 关键街道：\n{key_df.to_string(index=False)}")

print("\n✅ 全部完成")
