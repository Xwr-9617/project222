import pandas as pd

# 读取三个文件
df_manual  = pd.read_csv(r"D:\project222\poi_market_manual.csv",  encoding="utf-8-sig")
df_stores  = pd.read_csv(r"D:\project222\poi_stores_geocoded.csv", encoding="utf-8-sig")

# 统一列名
# poi_market_manual 的列：名称/所属区/地址/返回地址/经度/纬度/方法
# poi_stores_geocoded 的列：名称/所属区/类别/地址/解析精度/经度/纬度

df_manual["类别"] = "菜市场"
df_manual = df_manual[["名称", "所属区", "类别", "地址", "经度", "纬度"]]
df_stores  = df_stores[["名称", "所属区", "类别", "地址", "经度", "纬度"]]

# 合并
df_all = pd.concat([df_manual, df_stores], ignore_index=True)

print(f"合并总条数：{len(df_all)}")
print(f"\n各区各类别：")
print(df_all.groupby(["所属区", "类别"])["名称"].count().unstack(fill_value=0).to_string())

# ── 版本A：主分析（仅菜市场43条）──
df_A = df_all[df_all["类别"] == "菜市场"].copy()
df_A.to_csv(r"D:\project222\final_market_A.csv", index=False, encoding="utf-8-sig")
print(f"\n版本A（主分析/仅菜市场）：{len(df_A)}条 → final_market_A.csv")

# ── 版本B：稳健性（全业态）──
df_B = df_all.copy()
df_B.to_csv(r"D:\project222\final_market_B.csv", index=False, encoding="utf-8-sig")
print(f"版本B（稳健性/全业态）：{len(df_B)}条 → final_market_B.csv")

# 各版本各区分布
print(f"\n版本A各区数量：")
print(df_A["所属区"].value_counts().sort_index().to_string())

print(f"\n版本B各区数量：")
print(df_B["所属区"].value_counts().sort_index().to_string())

print(f"\n版本B各类别数量：")
print(df_B["类别"].value_counts().to_string())
