"""
Spearman相关分析
主分析：街道级（65个街道，均价=辖内小区均价中位数）
稳健性：小区级（2377个小区，可达性=街道下推）
输出：spearman_street.csv / spearman_xiaoqu.csv / spearman_summary.csv
"""

import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path

BASE_DIR = Path(r"D:\project222")

# ============================================================
# 读取数据
# ============================================================
street_main = pd.read_csv(BASE_DIR / "street_analysis_main.csv", encoding="utf-8-sig")
xiaoqu_main = pd.read_csv(BASE_DIR / "xiaoqu_analysis_main.csv", encoding="utf-8-sig")

ACC_COLS = ["基层医疗_Ai", "三甲医院_Ai", "公园_Ai", "菜市场_Ai", "综合可达性"]
PRICE_COL = "参考均价"

# ============================================================
# 街道级：聚合均价（中位数）
# ============================================================
print("=" * 60)
print("【主分析】街道级 Spearman")
print("=" * 60)

# 小区均价聚合到街道
price_by_street = (
    xiaoqu_main
    .dropna(subset=[PRICE_COL, "街道", "所属区"])
    .groupby(["街道", "所属区"])[PRICE_COL]
    .agg(
        街道均价中位数="median",
        街道均价均值="mean",
        小区样本数="count"
    )
    .reset_index()
)

print(f"有均价数据的街道：{len(price_by_street)} / 65")

# 合并到街道主表
street_price = street_main.merge(
    price_by_street,
    left_on=["街道名称", "所属区"],
    right_on=["街道", "所属区"],
    how="left"
)

# 删除无均价街道（不参与相关）
street_valid = street_price.dropna(subset=["街道均价中位数"]).copy()
print(f"有效街道数（有均价）：{len(street_valid)}")
print(f"各区均价中位数（万元/㎡）：")
print(street_valid.groupby("所属区")["街道均价中位数"].median().sort_values(ascending=False).round(0).to_string())

# 计算Spearman相关
results_street = []
for acc_col in ACC_COLS:
    valid = street_valid.dropna(subset=[acc_col, "街道均价中位数"])
    n = len(valid)
    rho, p = stats.spearmanr(valid["街道均价中位数"], valid[acc_col])
    results_street.append({
        "设施类型": acc_col.replace("_Ai", "").replace("_", ""),
        "分析层级": "街道级",
        "有效观测数": n,
        "Spearman_ρ": round(rho, 4),
        "p值": round(p, 4),
        "显著性": "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "†" if p < 0.1 else "ns",
        "解读": "正相关（均价高→可达性高）" if rho > 0 else "负相关（均价高→可达性低）"
    })

df_street = pd.DataFrame(results_street)
print("\n街道级Spearman结果：")
print(df_street.to_string(index=False))

# ============================================================
# 置换检验（bootstrap Spearman，弥补n=65样本量不足）
# ============================================================
print("\n--- 置换检验（999次置换）---")
np.random.seed(42)
N_PERM = 999

perm_results = []
for acc_col in ACC_COLS:
    valid = street_valid.dropna(subset=[acc_col, "街道均价中位数"])
    x = valid["街道均价中位数"].values
    y = valid[acc_col].values
    obs_rho, _ = stats.spearmanr(x, y)

    # 置换y，统计|rho_perm| >= |obs_rho|的比例
    perm_rhos = []
    for _ in range(N_PERM):
        y_perm = np.random.permutation(y)
        r, _ = stats.spearmanr(x, y_perm)
        perm_rhos.append(r)
    perm_rhos = np.array(perm_rhos)
    p_perm = (np.abs(perm_rhos) >= np.abs(obs_rho)).mean()

    perm_results.append({
        "设施类型": acc_col.replace("_Ai", ""),
        "观测ρ": round(obs_rho, 4),
        "置换p值": round(p_perm, 4),
        "显著性": "***" if p_perm < 0.001 else "**" if p_perm < 0.01 else "*" if p_perm < 0.05 else "†" if p_perm < 0.1 else "ns"
    })

df_perm = pd.DataFrame(perm_results)
print(df_perm.to_string(index=False))

# ============================================================
# 小区级：稳健性检验
# ============================================================
print("\n" + "=" * 60)
print("【稳健性】小区级 Spearman（注意：可达性为街道下推）")
print("=" * 60)

xiaoqu_valid = xiaoqu_main.dropna(subset=[PRICE_COL]).copy()
print(f"有均价小区数：{len(xiaoqu_valid)} / 2377")

results_xiaoqu = []
for acc_col in ACC_COLS:
    valid = xiaoqu_valid.dropna(subset=[acc_col, PRICE_COL])
    n = len(valid)
    rho, p = stats.spearmanr(valid[PRICE_COL], valid[acc_col])
    results_xiaoqu.append({
        "设施类型": acc_col.replace("_Ai", ""),
        "分析层级": "小区级（稳健性）",
        "有效观测数": n,
        "Spearman_ρ": round(rho, 4),
        "p值": round(p, 4),
        "显著性": "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "†" if p < 0.1 else "ns",
        "解读": "正相关" if rho > 0 else "负相关",
        "备注": "可达性为街道下推，谨慎解释"
    })

df_xiaoqu = pd.DataFrame(results_xiaoqu)
print("\n小区级Spearman结果：")
print(df_xiaoqu.to_string(index=False))

# ============================================================
# 输出
# ============================================================
df_street_out = pd.DataFrame(results_street)
df_perm_out = pd.DataFrame(perm_results)
df_xiaoqu_out = pd.DataFrame(results_xiaoqu)

df_street_out.to_csv(BASE_DIR / "spearman_street.csv", index=False, encoding="utf-8-sig")
df_perm_out.to_csv(BASE_DIR / "spearman_permutation.csv", index=False, encoding="utf-8-sig")
df_xiaoqu_out.to_csv(BASE_DIR / "spearman_xiaoqu.csv", index=False, encoding="utf-8-sig")

print("\n✅ 输出文件：")
print("  spearman_street.csv       - 街道级主分析")
print("  spearman_permutation.csv  - 置换检验结果")
print("  spearman_xiaoqu.csv       - 小区级稳健性")
