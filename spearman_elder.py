# D:\project222\spearman_elder.py
import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

BASE_DIR = Path(r"D:\project222")

df = pd.read_csv(BASE_DIR / "street_analysis_elder.csv", encoding="utf-8-sig")

# 合并房价
price_src = pd.read_csv(BASE_DIR / "bivariate_lisa_results.csv", encoding="utf-8-sig")
df = df.merge(price_src[["街道名称","所属区","均价中位数"]], on=["街道名称","所属区"], how="left")
price_col = "均价中位数"
print(f"房价有效数：{df[price_col].notna().sum()}")

ACC_COLS = {
    "基层医疗": "基层医疗_Ai",
    "三甲医院": "三甲医院_Ai",
    "公园":     "公园_Ai",
    "菜市场":   "菜市场_Ai",
    "综合可达性": "综合可达性",
}

rows = []
for label, col in ACC_COLS.items():
    if col not in df.columns:
        print(f"  跳过 {col}")
        continue
    valid = df[[price_col, col]].dropna()
    n = len(valid)
    rho, p = stats.spearmanr(valid[price_col], valid[col])
    np.random.seed(42)
    rho_perm = [stats.spearmanr(valid[price_col], np.random.permutation(valid[col].values))[0] for _ in range(999)]
    p_perm = (np.sum(np.abs(rho_perm) >= np.abs(rho)) + 1) / 1000
    rows.append({
        "设施类型": label,
        "n": n,
        "Spearman_rho": round(rho, 4),
        "p值": round(p, 4),
        "p_置换": round(p_perm, 4),
        "显著性": "***" if p<0.001 else ("**" if p<0.01 else ("*" if p<0.05 else ("†" if p<0.1 else "ns")))
    })

result = pd.DataFrame(rows)
print(result.to_string(index=False))
result.to_csv(BASE_DIR / "table1_spearman_elder.csv", index=False, encoding="utf-8-sig")
print("✅ table1_spearman_elder.csv")
