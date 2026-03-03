import pandas as pd
import re

# ============================================================
# 1. 清洗 tianjin_housing_geo.csv
# ============================================================
housing = pd.read_csv(r'D:\project222\tianjin_housing_geo.csv')

print("=== housing 原始列名 ===")
print(housing.columns.tolist())
print(f"原始行数: {len(housing)}")

# 删除"小区名称"列，把"所属区域"重命名为"小区名称"
if '小区名称' in housing.columns:
    housing = housing.drop(columns=['小区名称'])
if '所属区域' in housing.columns:
    housing = housing.rename(columns={'所属区域': '小区名称'})

# 统一列名（应对可能的空格或编码问题）
housing.columns = housing.columns.str.strip()

# 过滤异常坐标
before = len(housing)
housing = housing[
    (housing['longitude'].between(116.9, 117.6)) &
    (housing['latitude'].between(38.8, 39.4))
]
print(f"坐标过滤：去除 {before - len(housing)} 条异常记录")

# 删除总价、单价、建筑面积为空或为0的行
for col in ['总价(万元)', '单价(元/㎡)', '建筑面积(㎡)']:
    if col in housing.columns:
        before = len(housing)
        housing = housing[housing[col].notna() & (housing[col] != 0)]
        print(f"{col} 过滤：去除 {before - len(housing)} 条")

# 建成年代：提取4位数字年份
def extract_year(val):
    if pd.isna(val):
        return None
    match = re.search(r'(19|20)\d{2}', str(val))
    return int(match.group()) if match else None

if '建成年代' in housing.columns:
    housing['建成年代'] = housing['建成年代'].apply(extract_year)

housing.to_csv(r'D:\project222\housing_clean.csv', index=False, encoding='utf-8-sig')

print(f"\n=== housing 清洗完成 ===")
print(f"有效记录数: {len(housing)}")
print("\n各区记录数分布:")
if '小区名称' in housing.columns:
    # 尝试从小区名中提取区信息，或直接按已有区列统计
    pass
# 检查是否有区域列
area_col = None
for col in housing.columns:
    if '区' in col or 'district' in col.lower():
        area_col = col
        break
if area_col:
    print(housing[area_col].value_counts())
else:
    print("（未找到行政区列，请手动检查CSV）")
    print(housing.head())

# ============================================================
# 2. 清洗 clinic_poi.csv
# ============================================================
clinic = pd.read_csv(r'D:\project222\clinic_poi.csv')
clinic.columns = clinic.columns.str.strip()

print(f"\n=== clinic 原始行数: {len(clinic)} ===")

# 删除重复名称
clinic = clinic.drop_duplicates(subset=['名称'])

# 过滤异常坐标
clinic = clinic[
    (clinic['经度'].between(116.9, 117.6)) &
    (clinic['纬度'].between(38.8, 39.4))
]

clinic.to_csv(r'D:\project222\clinic_clean.csv', index=False, encoding='utf-8-sig')

print(f"清洗后行数: {len(clinic)}")
print("\n各区设施数量:")
print(clinic['所属区'].value_counts())

# ============================================================
# 3. 清洗 park_poi.csv
# ============================================================
park = pd.read_csv(r'D:\project222\park_poi.csv')
park.columns = park.columns.str.strip()

print(f"\n=== park 原始行数: {len(park)} ===")

# 删除重复名称
park = park.drop_duplicates(subset=['名称'])

# 过滤异常坐标
park = park[
    (park['经度'].between(116.9, 117.6)) &
    (park['纬度'].between(38.8, 39.4))
]

park.to_csv(r'D:\project222\park_clean.csv', index=False, encoding='utf-8-sig')

print(f"清洗后行数: {len(park)}")
print("\n各区设施数量:")
print(park['所属区'].value_counts())

print("\n✅ 全部清洗完成！输出文件：housing_clean.csv / clinic_clean.csv / park_clean.csv")
