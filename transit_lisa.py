# transit_lisa.py
import pandas as pd
import numpy as np
from pathlib import Path
from libpysal.weights import KNN
from esda.moran import Moran_BV
from esda import Moran_Local_BV
import warnings
warnings.filterwarnings("ignore")

BASE = Path(r"D:\project222")
df = pd.read_csv(BASE / "transit_analysis_merged.csv", encoding="utf-8-sig")
df = df.dropna(subset=["均价中位数"]).reset_index(drop=True)

print(f"有效街道：{len(df)} 个")

# 空间权重矩阵
coords = list(zip(df["经度"], df["纬度"]))
w = KNN.from_array(coords, k=5)
w.transform = "r"

# 标准化
def standardize(x):
    return (x - x.mean()) / x.std()

price_z = standardize(df["均价中位数"].values)

transit_cols = {
    "公交_基层医疗_Ai": "基层医疗",
    "公交_三甲医院_Ai": "三甲医院",
    "公交_公园_Ai":     "公园",
    "公交_菜市场_Ai":   "菜市场",
    "公交_综合可达性":  "综合可达性",
}

for col, name in transit_cols.items():
    acc_z = standardize(df[col].values)

    # 全局双变量Moran's I
    bv = Moran_BV(price_z, acc_z, w, permutations=999)
    print(f"{name}：全局I={bv.I:.3f}, p={bv.p_sim:.3f}")

    # 局部LISA
    lbv = Moran_Local_BV(price_z, acc_z, w, permutations=999)
    sig = lbv.p_sim < 0.05
    quad = lbv.q
    quad_labels = {1: "HH", 2: "LH", 3: "LL", 4: "HL"}
    types = [quad_labels.get(q, "ns") if sig[i] else "ns" for i, q in enumerate(quad)]
    df[f"公交_{name}_type"] = types

    counts = pd.Series(types).value_counts()
    print(f"  HH={counts.get('HH',0)} HL={counts.get('HL',0)} "
          f"LH={counts.get('LH',0)} LL={counts.get('LL',0)} ns={counts.get('ns',0)}")

df.to_csv(BASE / "transit_lisa_results.csv", index=False, encoding="utf-8-sig")
print("\n✅ 保存至 transit_lisa_results.csv")
