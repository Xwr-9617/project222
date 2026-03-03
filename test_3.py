import pandas as pd

df = pd.read_csv(r"D:\project222\street_with_coords.csv", encoding="utf-8-sig")
df.columns = df.columns.str.strip()

# 天塔街道：天津电视塔坐标，位于河西区天塔街道核心
# 实际坐标：117.2065, 39.0902（天津电视塔）
df.loc[df["街道名称"] == "天塔街道", "经度"] = 117.2065
df.loc[df["街道名称"] == "天塔街道", "纬度"] = 39.0902
df.loc[df["街道名称"] == "天塔街道", "解析精度"] = "手动修正"

# 验证
df["坐标key"] = df["经度"].round(4).astype(str) + "_" + df["纬度"].round(4).astype(str)
dup = df[df.duplicated(subset=["坐标key"], keep=False)]
print(f"修正后坐标重叠：{len(dup)}条")

# 打印天塔和东海坐标确认
check = df[df["街道名称"].isin(["天塔街道", "东海街道"])][["街道名称", "经度", "纬度"]]
print(check.to_string())

df = df.drop(columns=["坐标key"])
df.to_csv(r"D:\project222\street_with_coords.csv", index=False, encoding="utf-8-sig")
print("\n✅ 已更新 street_with_coords.csv")
