"""
生成论文级汇总表
表1：Spearman相关 + 双变量全局Moran's I 合并表
表2：双变量LISA类型统计透视表
"""

import pandas as pd
from pathlib import Path

BASE_DIR = Path(r"D:\project222")

# ============================================================
# 读取已有结果文件
# ============================================================
spearman_s = pd.read_csv(BASE_DIR / "spearman_street.csv",       encoding="utf-8-sig")
spearman_p = pd.read_csv(BASE_DIR / "spearman_permutation.csv",  encoding="utf-8-sig")
spearman_x = pd.read_csv(BASE_DIR / "spearman_xiaoqu.csv",       encoding="utf-8-sig")
lisa_global = pd.read_csv(BASE_DIR / "bivariate_lisa_global.csv", encoding="utf-8-sig")
lisa_summary= pd.read_csv(BASE_DIR / "bivariate_lisa_summary.csv",encoding="utf-8-sig")

# ============================================================
# 表1：Spearman + 双变量全局 Moran's I
# ============================================================

# 统一设施名称映射
NAME_MAP = {
    "基层医疗": "基层医疗",
    "三甲医院": "三甲医院",
    "公园":    "公园",
    "菜市场":  "菜市场",
    "综合可达性": "综合可达性",
}

# Spearman街道级
sp_s = spearman_s[["设施类型", "有效观测数", "Spearman_ρ", "p值", "显著性"]].copy()
sp_s.columns = ["设施", "n(街道)", "ρ(街道)", "p(街道)", "sig(街道)"]

# 置换检验p值并入
sp_p = spearman_p[["设施类型", "置换p值", "显著性"]].copy()
sp_p.columns = ["设施", "p(置换)", "sig(置换)"]

# Spearman小区级
sp_x = spearman_x[["设施类型", "有效观测数", "Spearman_ρ", "p值", "显著性"]].copy()
sp_x.columns = ["设施", "n(小区)", "ρ(小区)", "p(小区)", "sig(小区)"]

# 双变量全局 Moran's I
lisa_g = lisa_global[["设施", "双变量全局I", "p值(置换)", "显著性"]].copy()
lisa_g.columns = ["设施", "BV_I", "p(BV_I)", "sig(BV_I)"]

# 合并
table1 = (
    sp_s
    .merge(sp_p,  on="设施", how="left")
    .merge(sp_x,  on="设施", how="left")
    .merge(lisa_g, on="设施", how="left")
)

# 排序：菜市场/公园/综合/基层医疗/三甲医院
order = ["菜市场", "公园", "综合可达性", "基层医疗", "三甲医院"]
table1["设施"] = pd.Categorical(table1["设施"], categories=order, ordered=True)
table1 = table1.sort_values("设施").reset_index(drop=True)

# 格式化数值
for col in ["ρ(街道)", "ρ(小区)", "BV_I"]:
    table1[col] = table1[col].map(lambda x: f"{x:.4f}")
for col in ["p(街道)", "p(置换)", "p(小区)", "p(BV_I)"]:
    table1[col] = table1[col].map(lambda x: f"{x:.4f}")

print("=" * 80)
print("表1：Spearman相关系数 + 双变量全局Moran's I")
print("=" * 80)
print(table1.to_string(index=False))

out1 = BASE_DIR / "table1_spearman_moranI.csv"
table1.to_csv(out1, index=False, encoding="utf-8-sig")
print(f"\n✅ 已输出：{out1.name}")

# ============================================================
# 表2：双变量LISA类型统计
# ============================================================
lisa_pivot = (
    lisa_summary
    .pivot(index="设施", columns="LISA类型", values="街道数")
    .fillna(0).astype(int)
    .reset_index()
)

# 确保列顺序
for col in ["HH", "HL", "LH", "LL", "ns"]:
    if col not in lisa_pivot.columns:
        lisa_pivot[col] = 0
lisa_pivot = lisa_pivot[["设施", "HH", "HL", "LH", "LL", "ns"]]

# 计算显著街道合计
lisa_pivot["显著合计"] = lisa_pivot[["HH","HL","LH","LL"]].sum(axis=1)
lisa_pivot["总计"]    = lisa_pivot[["HH","HL","LH","LL","ns"]].sum(axis=1)

# 排序
lisa_pivot["设施"] = pd.Categorical(lisa_pivot["设施"], categories=order, ordered=True)
lisa_pivot = lisa_pivot.sort_values("设施").reset_index(drop=True)

# 添加含义列
meaning = {
    "HH": "高房价-高可达聚集",
    "HL": "高房价-低可达（错位）",
    "LH": "低房价-高可达（反马太）",
    "LL": "低房价-低可达聚集",
    "ns": "不显著",
}

print("\n" + "=" * 80)
print("表2：双变量LISA类型统计（均价 × 各类可达性）")
print("=" * 80)
print(lisa_pivot.to_string(index=False))
print("\nLISA类型含义：")
for k, v in meaning.items():
    print(f"  {k}：{v}")

out2 = BASE_DIR / "table2_bivariate_lisa_summary.csv"
lisa_pivot.to_csv(out2, index=False, encoding="utf-8-sig")
print(f"\n✅ 已输出：{out2.name}")

# ============================================================
# 表3：关键街道清单（HL错位 + HH垄断）
# ============================================================
lisa_results = pd.read_csv(BASE_DIR / "bivariate_lisa_results.csv", encoding="utf-8-sig")

key_streets = []
facilities_type_cols = {
    "菜市场":   "菜市场_type",
    "公园":    "公园_type",
    "基层医疗": "基层医疗_type",
    "三甲医院": "三甲医院_type",
    "综合可达性": "综合可达性_type",
}

for label, col in facilities_type_cols.items():
    if col not in lisa_results.columns:
        continue
    for t in ["HL", "HH", "LL", "LH"]:
        subset = lisa_results[lisa_results[col] == t][
            ["街道名称", "所属区", "均价中位数"]
        ].copy()
        subset["设施"] = label
        subset["LISA类型"] = t
        subset["含义"] = meaning[t]
        key_streets.append(subset)

if key_streets:
    key_df = pd.concat(key_streets, ignore_index=True)
    key_df = key_df.sort_values(["LISA类型", "设施", "所属区"])
    key_df["均价中位数"] = key_df["均价中位数"].map(lambda x: f"{x:,.0f}")

    print("\n" + "=" * 80)
    print("表3：关键街道清单（显著聚集类型）")
    print("=" * 80)

    for t in ["HL", "HH", "LL", "LH"]:
        sub = key_df[key_df["LISA类型"] == t]
        if len(sub) > 0:
            print(f"\n── {t}（{meaning[t]}）──")
            print(sub[["街道名称","所属区","均价中位数","设施"]].to_string(index=False))

    out3 = BASE_DIR / "table3_key_streets.csv"
    key_df.to_csv(out3, index=False, encoding="utf-8-sig")
    print(f"\n✅ 已输出：{out3.name}")

print("\n全部完成！共输出3张表：")
print("  table1_spearman_moranI.csv    — Spearman + 全局BV Moran's I")
print("  table2_bivariate_lisa_summary.csv — LISA类型统计")
print("  table3_key_streets.csv        — 关键街道清单")
