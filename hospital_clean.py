"""
POI数据清洗：
1. hospital去掉社区卫生服务类条目
2. clinic去掉噪声条目
3. 去除坐标异常（不在天津范围内的）
"""

import pandas as pd

# 天津六区经纬度范围（粗略边界）
LNG_MIN, LNG_MAX = 116.9, 117.5
LAT_MIN, LAT_MAX = 38.9, 39.3

def filter_coords(df):
    """过滤掉坐标不在天津范围内的记录"""
    before = len(df)
    mask = (
        df["经度"].between(LNG_MIN, LNG_MAX) &
        df["纬度"].between(LAT_MIN, LAT_MAX)
    )
    df = df[mask].copy()
    removed = before - len(df)
    if removed > 0:
        print(f"  ⚠️ 坐标异常，移除{removed}条")
    return df

# ── 清洗 hospital ─────────────────────────────────────
print("── 清洗 poi_hospital.csv ──")
df_hosp = pd.read_csv(r"D:\project222\poi_hospital.csv", encoding="utf-8-sig")
print(f"原始：{len(df_hosp)}条")

# 只保留真正的医院：类型中含"三级甲等医院"或"综合医院"，但不含"卫生院"
is_clinic = df_hosp["类型"].str.contains("卫生院", na=False)
is_hospital = df_hosp["类型"].str.contains("三级甲等医院|综合医院", na=False)
df_hosp_clean = df_hosp[is_hospital & ~is_clinic].copy()
print(f"去掉clinic后：{len(df_hosp_clean)}条（移除{len(df_hosp)-len(df_hosp_clean)}条）")

# 过滤坐标异常
df_hosp_clean = filter_coords(df_hosp_clean)

# 按类型统计
sanjia = df_hosp_clean["类型"].str.contains("三级甲等", na=False).sum()
print(f"其中三甲医院：{sanjia}条")
print(f"其中普通医院：{len(df_hosp_clean)-sanjia}条")
df_hosp_clean.to_csv(r"D:\project222\poi_hospital_clean.csv", index=False, encoding="utf-8-sig")
print(f"✅ 保存至 poi_hospital_clean.csv\n")

# 顺便输出三甲列表核查
print("三甲医院列表：")
sanjia_list = df_hosp_clean[df_hosp_clean["类型"].str.contains("三级甲等", na=False)][
    ["名称", "所属区", "经度", "纬度"]
]
print(sanjia_list.to_string())

# ── 清洗 clinic ───────────────────────────────────────
print("\n── 清洗 poi_clinic.csv ──")
df_clinic = pd.read_csv(r"D:\project222\poi_clinic.csv", encoding="utf-8-sig")
print(f"原始：{len(df_clinic)}条")

# 去掉明显噪声（名称不含"卫生"、"医院"、"诊所"、"门诊"的）
is_medical = df_clinic["名称"].str.contains("卫生|医院|诊所|门诊|卫生站|医疗", na=False)
df_clinic_clean = df_clinic[is_medical].copy()
print(f"去噪后：{len(df_clinic_clean)}条（移除{len(df_clinic)-len(df_clinic_clean)}条）")

# 过滤坐标
df_clinic_clean = filter_coords(df_clinic_clean)

# 统计中心 vs 站
is_center = df_clinic_clean["名称"].str.contains("中心$|中心（|中心\(", na=False, regex=True)
print(f"其中服务中心：{is_center.sum()}条")
print(f"其中服务站：{len(df_clinic_clean)-is_center.sum()}条")

df_clinic_clean.to_csv(r"D:\project222\poi_clinic_clean.csv", index=False, encoding="utf-8-sig")
print(f"✅ 保存至 poi_clinic_clean.csv")

# ── 清洗 park ─────────────────────────────────────────
print("\n── 清洗 poi_park.csv ──")
df_park = pd.read_csv(r"D:\project222\poi_park.csv", encoding="utf-8-sig")
print(f"原始：{len(df_park)}条")
df_park_clean = filter_coords(df_park)
df_park_clean.to_csv(r"D:\project222\poi_park_clean.csv", index=False, encoding="utf-8-sig")
print(f"清洗后：{len(df_park_clean)}条 → poi_park_clean.csv")

print(f"""
{'='*50}
清洗汇总：
  医院（去clinic后）：{len(df_hosp_clean)}条（三甲{sanjia}条）
  社区卫生服务：     {len(df_clinic_clean)}条
  公园绿地：         {len(df_park_clean)}条
{'='*50}
""")
