import pandas as pd
import numpy as np
from scipy import stats

BASE = r'D:\project222'

# 读取两个2SFCA结果
clinic_df = pd.read_csv(f'{BASE}/housing_2sfca_network.csv')
park_df   = pd.read_csv(f'{BASE}/park_2sfca_network.csv')

# 合并（按小区名称）
merged = clinic_df[['小区名称', '所属区', '单价(元/㎡)', 'accessibility']].copy()
merged = merged.rename(columns={'accessibility': 'clinic_acc'})
merged = merged.merge(
    park_df[['小区名称', 'park_accessibility']],
    on='小区名称', how='inner'
)

merged = merged.dropna(subset=['单价(元/㎡)', 'clinic_acc', 'park_accessibility'])
print(f"有效样本数：{len(merged)}")

# Spearman相关
r1, p1 = stats.spearmanr(merged['单价(元/㎡)'], merged['clinic_acc'])
r2, p2 = stats.spearmanr(merged['单价(元/㎡)'], merged['park_accessibility'])
r3, p3 = stats.spearmanr(merged['clinic_acc'], merged['park_accessibility'])

print("\n=== Spearman相关系数 ===")
print(f"房价 vs 诊所可达性：r = {r1:.3f}, p = {p1:.4f}")
print(f"房价 vs 公园可达性：r = {r2:.3f}, p = {p2:.4f}")
print(f"诊所可达性 vs 公园可达性：r = {r3:.3f}, p = {p3:.4f}")

# 按区输出汇总表
summary = merged.groupby('所属区').agg(
    avg_price=('单价(元/㎡)', 'mean'),
    avg_clinic=('clinic_acc', 'mean'),
    avg_park=('park_accessibility', 'mean'),
    n=('小区名称', 'count')
).round(3)
print("\n=== 各区汇总 ===")
print(summary.sort_values('avg_price', ascending=False))

merged.to_csv(f'{BASE}/combined_results.csv', index=False, encoding='utf-8-sig')
print("\n✅ 合并结果保存至 combined_results.csv")
