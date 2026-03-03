import pandas as pd

df = pd.read_csv(r"D:\project222\xiaoqu_with_street.csv", encoding="utf-8-sig")

print(f"总行数：{len(df)}")
print(f"有街道信息：{df['街道'].notna().sum()}条")
print(f"无街道信息：{df['街道'].isna().sum()}条")

print("\n各区街道分布：")
for dist in ["和平区", "河东区", "河西区", "南开区", "河北区", "红桥区"]:
    sub = df[df["所属区"] == dist]
    streets = sub["街道"].dropna().unique()
    print(f"  {dist}：{len(streets)}个街道，{len(sub)}个小区")
    for s in sorted(streets):
        print(f"    {s}：{(sub['街道']==s).sum()}个小区")
