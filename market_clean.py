import pandas as pd
import numpy as np

df = pd.read_csv(r"D:\project222\poi_market_extended.csv", encoding="utf-8-sig")

print("各类别数量：")
print(df["类别"].value_counts().to_string())

# 检查坐标重复（同一位置不同名称）
df["坐标key"] = df["经度"].round(4).astype(str) + "_" + df["纬度"].round(4).astype(str)
dup = df[df.duplicated(subset=["坐标key"], keep=False)].sort_values("坐标key")
print(f"\n坐标重叠条数：{len(dup)}")
print(dup[["名称", "所属区", "类别", "坐标key"]].to_string())

# ── 版本A：主分析（仅菜市场）──
df_A = df[df["类别"] == "菜市场"].copy()
df_A["权重"] = 1.0
df_A.to_csv(r"D:\project222\poi_market_A.csv", index=False, encoding="utf-8-sig")
print(f"\n版本A（主分析）：{len(df_A)}条 → poi_market_A.csv")

# ── 版本B：稳健性（全业态，坐标去重）──
df_B = df.copy()
# 同一坐标保留优先级：菜市场 > 惠民平价站 > 社区生鲜 > 超市生鲜
priority = {"菜市场": 0, "惠民平价站": 1, "社区生鲜": 2, "超市生鲜": 3}
df_B["优先级"] = df_B["类别"].map(priority)
df_B = df_B.sort_values("优先级").drop_duplicates(subset=["坐标key"], keep="first")
df_B["权重"] = 1.0
df_B = df_B.drop(columns=["优先级", "坐标key"])
df_B.to_csv(r"D:\project222\poi_market_B.csv", index=False, encoding="utf-8-sig")
print(f"版本B（稳健性）：{len(df_B)}条 → poi_market_B.csv")

print(f"\n版本B各类别：")
print(df_B["类别"].value_counts().to_string())
