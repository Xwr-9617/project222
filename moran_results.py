"""
全局Moran's I：检验可达性空间自相关
使用Queen邻接（共享边界或顶点）
"""
import pandas as pd
import numpy as np
from libpysal.weights import Queen
from esda.moran import Moran
import warnings
warnings.filterwarnings('ignore')

# 读取结果
df = pd.read_csv(r"D:\project222\result_sensitivity.csv", encoding="utf-8-sig")
df.columns = df.columns.str.strip()

# 需要街道边界shapefile来构建空间权重矩阵
# 如果没有shapefile，用距离权重矩阵（K近邻）代替
from libpysal.weights import KNN

# 构建坐标矩阵
coords = df[["经度", "纬度"]].values

# K=5近邻权重（每个街道与最近5个街道相邻）
w = KNN.from_array(coords, k=5)
w.transform = 'r'  # 行标准化

# 对4个阈值 × 2个版本分别计算Moran's I
results = []
for thresh in ["875m(基准)", "1000m", "1250m", "1500m"]:
    for version, col in [("A(菜市场)", f"Ai_{thresh}"), ("B(全业态)", f"AiB_{thresh}")]:
        y = df[col].values
        moran = Moran(y, w)
        results.append({
            "阈值": thresh,
            "版本": version,
            "Moran's I": moran.I,
            "期望值": moran.EI,
            "方差": moran.VI_norm,
            "Z得分": moran.z_norm,
            "p值": moran.p_norm,
            "显著性": "***" if moran.p_norm < 0.01 else ("**" if moran.p_norm < 0.05 else ("*" if moran.p_norm < 0.1 else "ns")),
        })

result_df = pd.DataFrame(results)
print("="*80)
print("全局Moran's I（空间自相关检验）：")
print(result_df.to_string(index=False))

print("\n解读：")
print("- Moran's I > 0：正相关（高值聚集/低值聚集）")
print("- Moran's I ≈ 0：随机分布")
print("- Moran's I < 0：负相关（高低交错）")
print("- p < 0.05：拒绝随机分布假设")

result_df.to_csv(r"D:\project222\moran_results.csv", index=False, encoding="utf-8-sig")
print("\n✅ 保存至 moran_results.csv")
