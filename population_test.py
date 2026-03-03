import pandas as pd

df = pd.read_csv(r"D:\project222\population_tianjin_street.csv", encoding="utf-8-sig")
df.columns = ["名称", "总人口", "0_14岁", "15_59岁", "60岁以上", "65岁以上", "户籍人口"]

SIX_DISTRICTS = ["和平区", "河东区", "河西区", "南开区", "河北区", "红桥区"]

# 直接按区名行切片，六区是第2-72行
df_six = df.iloc[2:73].copy()  # 索引2(和平区)到72(红桥区最后一条街道)

# 打标签
current_district = None
results = []

for _, row in df_six.iterrows():
    name = row["名称"]
    if name in SIX_DISTRICTS:
        current_district = name
        continue  # 区级汇总行不要
    results.append({
        "街道名称": name,
        "所属区":  current_district,
        "总人口":  row["总人口"],
        "65岁以上": row["65岁以上"],
        "60岁以上": row["60岁以上"],
    })

df_out = pd.DataFrame(results)
df_out["老龄化比例_65"] = df_out["65岁以上"] / df_out["总人口"]
df_out["老龄化比例_60"] = df_out["60岁以上"] / df_out["总人口"]

print(f"六区街道总数：{len(df_out)}")
print(df_out["所属区"].value_counts().to_string())
print(f"\n老龄化最高10条：")
print(df_out.nlargest(10, "老龄化比例_65")[["街道名称", "所属区", "老龄化比例_65"]].to_string())

df_out.to_csv(r"D:\project222\street_elderly_ratio.csv", index=False, encoding="utf-8-sig")
print("✅ 保存至 street_elderly_ratio.csv")
