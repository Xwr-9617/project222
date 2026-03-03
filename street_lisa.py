"""
局部Moran's I（LISA）：识别可达性热点/冷点
使用1500m阈值版本A（最显著的空间聚集）
"""
import pandas as pd
import numpy as np
from libpysal.weights import KNN
from esda.moran import Moran_Local
import warnings
warnings.filterwarnings('ignore')

df = pd.read_csv(r"D:\project222\result_sensitivity.csv", encoding="utf-8-sig")
df.columns = df.columns.str.strip()

coords = df[["经度", "纬度"]].values
w = KNN.from_array(coords, k=5)
w.transform = 'r'

# 对1500m版本A做LISA
y = df["Ai_1500m"].values
lisa = Moran_Local(y, w)

df["LISA_I"] = lisa.Is          # 局部Moran's I
df["LISA_p"] = lisa.p_sim       # p值（置换检验）
df["LISA_q"] = lisa.q           # 象限（1=HH, 2=LH, 3=LL, 4=HL）

# 象限解读
quadrant_map = {
    1: "HH(热点)",    # 高值被高值包围
    2: "LH(低值孤岛)", # 低值被高值包围
    3: "LL(冷点)",    # 低值被低值包围
    4: "HL(高值孤岛)", # 高值被低值包围
}
df["LISA_类型"] = df["LISA_q"].map(quadrant_map)
df["LISA_显著"] = df["LISA_p"] < 0.05

# 筛选显著聚集区
sig = df[df["LISA_显著"]][["街道名称", "所属区", "Ai_1500m", "LISA_类型", "LISA_I", "LISA_p"]]
sig = sig.sort_values("LISA_I", ascending=False)

print("="*70)
print("局部Moran's I（1500m版本A）显著聚集区：")
print(sig.to_string(index=False))

print(f"\n热点（HH）：{len(sig[sig['LISA_类型']=='HH(热点)'])}个街道")
print(f"冷点（LL）：{len(sig[sig['LISA_类型']=='LL(冷点)'])}个街道")
print(f"孤岛（LH/HL）：{len(sig[sig['LISA_类型'].isin(['LH(低值孤岛)', 'HL(高值孤岛)'])])}个街道")

# 各区聚集类型分布
print("\n各区LISA类型分布（仅显著）：")
print(sig.groupby(["所属区", "LISA_类型"]).size().unstack(fill_value=0).to_string())

df.to_csv(r"D:\project222\result_lisa.csv", index=False, encoding="utf-8-sig")
print("\n✅ 保存至 result_lisa.csv")
