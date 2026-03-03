# check_desert2.py
import pandas as pd
df = pd.read_csv(r"D:\project222\street_analysis_elder.csv", encoding="utf-8-sig")
cols = ["街道名称","所属区","基层医疗_Ai","三甲医院_Ai","公园_Ai","菜市场_Ai","综合可达性"]

print("=== 综合可达性为0的街道 ===")
zero = df[df["综合可达性"]==0][cols]
print(zero.to_string())

print("\n=== 四类设施均为0的街道 ===")
all_zero = df[
    (df["基层医疗_Ai"]==0) &
    (df["三甲医院_Ai"]==0) &
    (df["公园_Ai"]==0) &
    (df["菜市场_Ai"]==0)
][cols]
print(all_zero.to_string())

print("\n=== 综合可达性最低10个街道 ===")
print(df.nsmallest(10,"综合可达性")[cols].to_string())

print("\n=== 各类设施可达性为0的街道数 ===")
for c in ["基层医疗_Ai","三甲医院_Ai","公园_Ai","菜市场_Ai","综合可达性"]:
    print(f"  {c}=0：{(df[c]==0).sum()}个街道")
