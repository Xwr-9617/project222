# aging_accessibility_correlation.py
"""
老龄化比例与公交综合可达性的相关分析
验证"老年人集中的地方反而可达性更低"
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from scipy import stats
from pathlib import Path

BASE = Path(r"D:\project222")

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

# ============================================================
# 1. 加载数据
# ============================================================
# 公交综合可达性（含老龄化比例）
transit = pd.read_csv(BASE / "transit_2sfca_results.csv", encoding="utf-8-sig")

# 补充老龄化比例（从任意一个有该列的文件获取）
aging = pd.read_csv(BASE / "result_2sfca_clinic.csv", encoding="utf-8-sig")[
    ["街道名称", "所属区", "老龄化比例_65"]
]

df = transit.merge(aging, on=["街道名称", "所属区"], how="left")

print(f"合并后街道数：{len(df)}")
print(f"列名：{df.columns.tolist()}")
print(f"\n老龄化比例缺失值：{df['老龄化比例_65'].isna().sum()}")
print(df[["街道名称", "所属区", "老龄化比例_65", "公交_综合可达性"]].head(10))

# ============================================================
# 2. Pearson & Spearman 相关检验
# ============================================================
x = df["老龄化比例_65"].dropna()
y = df.loc[x.index, "公交_综合可达性"]

pearson_r, pearson_p  = stats.pearsonr(x, y)
spearman_r, spearman_p = stats.spearmanr(x, y)

print("\n" + "="*50)
print("【相关分析结果】")
print(f"Pearson  r = {pearson_r:.4f},  p = {pearson_p:.4f}")
print(f"Spearman ρ = {spearman_r:.4f},  p = {spearman_p:.4f}")

if pearson_p < 0.05:
    direction = "负相关" if pearson_r < 0 else "正相关"
    print(f"→ 结论：老龄化比例与公交综合可达性存在显著{direction}（p<0.05）")
else:
    print("→ 结论：相关性不显著（p≥0.05）")

# 分设施相关
print("\n【各类设施公交可达性与老龄化比例的相关系数】")
facility_cols = {
    "基层医疗": "公交_基层医疗_Ai_norm",
    "三甲医院": "公交_三甲医院_Ai_norm",
    "公园":    "公交_公园_Ai_norm",
    "菜市场":  "公交_菜市场_Ai_norm",
}

corr_rows = []
for fname, col in facility_cols.items():
    if col in df.columns:
        xi = df["老龄化比例_65"].dropna()
        yi = df.loc[xi.index, col]
        r, p = stats.spearmanr(xi, yi)
        sig = "***" if p < 0.001 else ("**" if p < 0.01 else ("*" if p < 0.05 else "ns"))
        corr_rows.append({"设施类型": fname, "Spearman_ρ": round(r, 4), "p值": round(p, 4), "显著性": sig})
        print(f"  {fname}：ρ = {r:.4f}, p = {p:.4f} {sig}")

# ============================================================
# 3. 散点图（综合可达性 vs 老龄化比例）
# ============================================================
fig, axes = plt.subplots(1, 2, figsize=(14, 6))

# 左图：综合可达性
ax = axes[0]
sc = ax.scatter(
    df["老龄化比例_65"] * 100,
    df["公交_综合可达性"],
    c=df["公交_综合可达性"],
    cmap="RdYlGn",
    alpha=0.7, s=60, edgecolors="white", linewidths=0.5
)

# 回归线
xi_fit = df["老龄化比例_65"].dropna() * 100
yi_fit = df.loc[xi_fit.index, "公交_综合可达性"]
m, b = np.polyfit(xi_fit, yi_fit, 1)
x_line = np.linspace(xi_fit.min(), xi_fit.max(), 100)
ax.plot(x_line, m * x_line + b, color="red", linewidth=1.5, linestyle="--", label=f"趋势线")

# 标注可达性沙漠街道
desert = ["中山门街道", "和苑街道", "上杭路街道", "向阳路街道", "桃园街道", "二号桥街道"]
for _, r in df[df["街道名称"].isin(desert)].iterrows():
    ax.annotate(
        r["街道名称"],
        xy=(r["老龄化比例_65"] * 100, r["公交_综合可达性"]),
        xytext=(5, 3), textcoords="offset points",
        fontsize=7.5, color="darkred"
    )

ax.set_xlabel("65岁以上人口比例 (%)", fontsize=11)
ax.set_ylabel("公交综合可达性", fontsize=11)
ax.set_title(
    f"老龄化比例与公交综合可达性\nPearson r={pearson_r:.3f}, p={pearson_p:.3f}  |  Spearman ρ={spearman_r:.3f}, p={spearman_p:.3f}",
    fontsize=10
)
ax.legend(fontsize=9)
plt.colorbar(sc, ax=ax, label="综合可达性")

# 右图：四类设施小散点图（2×2）
fig2, axes2 = plt.subplots(2, 2, figsize=(12, 10))
axes2 = axes2.flatten()

colors = {"基层医疗": "#e74c3c", "三甲医院": "#3498db", "公园": "#2ecc71", "菜市场": "#f39c12"}

for idx, (fname, col) in enumerate(facility_cols.items()):
    ax2 = axes2[idx]
    if col not in df.columns:
        ax2.set_visible(False)
        continue

    xi = df["老龄化比例_65"] * 100
    yi = df[col]

    ax2.scatter(xi, yi, color=colors[fname], alpha=0.6, s=50, edgecolors="white", linewidths=0.5)

    # 回归线
    valid = df[["老龄化比例_65", col]].dropna()
    xf = valid["老龄化比例_65"] * 100
    yf = valid[col]
    m2, b2 = np.polyfit(xf, yf, 1)
    x2_line = np.linspace(xf.min(), xf.max(), 100)
    ax2.plot(x2_line, m2 * x2_line + b2, color="black", linewidth=1.2, linestyle="--")

    r2, p2 = stats.spearmanr(xf, yf)
    sig2 = "***" if p2 < 0.001 else ("**" if p2 < 0.01 else ("*" if p2 < 0.05 else "ns"))
    ax2.set_title(f"{fname}\nρ={r2:.3f} {sig2}", fontsize=11)
    ax2.set_xlabel("65岁以上人口比例 (%)", fontsize=9)
    ax2.set_ylabel("公交可达性（标准化）", fontsize=9)

fig2.suptitle("各类设施公交可达性与老龄化比例的相关关系", fontsize=13, fontweight="bold")
fig2.tight_layout()

# ============================================================
# 4. 保存
# ============================================================
fig.tight_layout()
fig.savefig(BASE / "aging_accessibility_scatter.png", dpi=150, bbox_inches="tight")
fig2.savefig(BASE / "aging_accessibility_by_facility.png", dpi=150, bbox_inches="tight")

# 保存相关系数表
df_corr = pd.DataFrame(corr_rows)
df_corr.to_csv(BASE / "aging_accessibility_correlation.csv", index=False, encoding="utf-8-sig")

print("\n✅ 已保存：")
print("  aging_accessibility_scatter.png（综合可达性散点图）")
print("  aging_accessibility_by_facility.png（四类设施分图）")
print("  aging_accessibility_correlation.csv（相关系数表）")