import pandas as pd
import numpy as np
from math import radians, sin, cos, sqrt, atan2

# 读取数据
housing = pd.read_csv(r'D:\project222\housing_clean.csv')
clinic = pd.read_csv(r'D:\project222\clinic_clean.csv')

# Haversine距离函数（米）
def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat/2)**2 + cos(lat1)*cos(lat2)*sin(dlon/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1-a))

# 步行阈值：1000米
THRESHOLD = 1500

# 第一步：计算每个诊所的服务人口压力（R_j）
# 用housing点数作为需求代理（每个小区=1个需求点）
clinic['demand'] = 0
for idx, cl in clinic.iterrows():
    count = 0
    for _, h in housing.iterrows():
        d = haversine(cl['纬度'], cl['经度'], h['latitude'], h['longitude'])
        if d <= THRESHOLD:
            count += 1
    clinic.at[idx, 'demand'] = count

clinic['supply_ratio'] = clinic.apply(
    lambda r: 1/r['demand'] if r['demand'] > 0 else 0, axis=1
)

# 第二步：计算每个小区的可达性得分（A_i）
housing['accessibility'] = 0
for idx, h in housing.iterrows():
    score = 0
    for _, cl in clinic.iterrows():
        d = haversine(h['latitude'], h['longitude'], cl['纬度'], cl['经度'])
        if d <= THRESHOLD:
            score += cl['supply_ratio']
    housing.at[idx, 'accessibility'] = score

# 输出结果
print("=== 各区平均步行可达性得分 ===")
print(housing.groupby('所属区')['accessibility'].mean().sort_values())
print("\n=== 可达性为0的小区数（完全无法步行到达诊所）===")
print(housing[housing['accessibility']==0]['所属区'].value_counts())

housing.to_csv(r'D:\project222\housing_2sfca.csv', index=False, encoding='utf-8-sig')
