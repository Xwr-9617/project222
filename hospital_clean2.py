"""
三甲医院精确清洗：去重复院区、去非独立三甲
"""
import pandas as pd

df = pd.read_csv(r"D:\project222\poi_hospital_clean.csv", encoding="utf-8-sig")

# 只保留三甲
df_sanjia = df[df["类型"].str.contains("三级甲等", na=False)].copy()

# 明确剔除的条目（非独立三甲或重复院区）
EXCLUDE = [
    "天津医科大学教学医院(睦南道)",          # 教学楼非独立医院
    "中国人民解放军第四六四医院",             # 已撤编
    "天津市第一中心医院(C区学术报告厅)",      # 重复
    "天津市第一中心医院F区",                  # 重复
    "天津市中西医结合医院南开医院老院区",      # 重复
    "天津市中西医结合医院南开医院南区",        # 重复
    "天津市第三中心医院分院",                  # 分院非独立三甲
]

df_sanjia_clean = df_sanjia[~df_sanjia["名称"].isin(EXCLUDE)].copy()

print(f"三甲医院原始：{len(df_sanjia)}条")
print(f"清洗后：{len(df_sanjia_clean)}条")
print("\n最终三甲医院列表：")
print(df_sanjia_clean[["名称", "所属区", "经度", "纬度"]].to_string())

df_sanjia_clean.to_csv(
    r"D:\project222\poi_sanjia_final.csv",
    index=False, encoding="utf-8-sig"
)
print("\n✅ 保存至 poi_sanjia_final.csv")
