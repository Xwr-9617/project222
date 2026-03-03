import pandas as pd
import requests
import time

API_KEY = 'dd68cbb1f89a85e7e069c97c56db5ec4'
BASE    = r'D:\project222'
THRESHOLD = 1800  # 30分钟

housing = pd.read_csv(f'{BASE}/housing_clean.csv')
clinic  = pd.read_csv(f'{BASE}/clinic_clean.csv')

housing_hp  = housing[housing['所属区'] == '和平区'].copy()
clinic_main = clinic[clinic['所属区'].isin(
    ['和平区','河东区','河西区','南开区','河北区','红桥区'])].copy()

print(f"和平区小区：{len(housing_hp)} 个")
print(f"主城区诊所：{len(clinic_main)} 个")
print(f"预计API调用：{len(housing_hp) * len(clinic_main) * 2} 次")

# 第一步：诊所服务压力
clinic_main = clinic_main.copy()
clinic_main['demand'] = 0.0

for ci, cl in clinic_main.iterrows():
    count = 0
    for _, h in housing_hp.iterrows():
        try:
            r = requests.get(
                'https://restapi.amap.com/v3/direction/transit/integrated',
                params={
                    'origin':      f"{h['longitude']},{h['latitude']}",
                    'destination': f"{cl['经度']},{cl['纬度']}",
                    'city':        '天津',
                    'cityd':       '天津',
                    'strategy':    '0',
                    'key':         API_KEY,
                },
                timeout=8
            )
            data = r.json()
            transits = data.get('route', {}).get('transits', [])
            if transits and int(transits[0]['duration']) <= THRESHOLD:
                count += 1
        except:
            pass
        time.sleep(0.3)
    clinic_main.at[ci, 'demand'] = count
    if ci % 50 == 0:
        print(f"诊所进度：{ci}/{len(clinic_main)}")

clinic_main['supply_ratio'] = clinic_main['demand'].apply(
    lambda x: 1/x if x > 0 else 0
)

# 第二步：小区公交可达性
housing_hp = housing_hp.copy()
housing_hp['transit_accessibility'] = 0.0

for hi, h in housing_hp.iterrows():
    score = 0
    for _, cl in clinic_main.iterrows():
        try:
            r = requests.get(
                'https://restapi.amap.com/v3/direction/transit/integrated',
                params={
                    'origin':      f"{h['longitude']},{h['latitude']}",
                    'destination': f"{cl['经度']},{cl['纬度']}",
                    'city':        '天津',
                    'cityd':       '天津',
                    'strategy':    '0',
                    'key':         API_KEY,
                },
                timeout=8
            )
            data = r.json()
            transits = data.get('route', {}).get('transits', [])
            if transits and int(transits[0]['duration']) <= THRESHOLD:
                score += cl['supply_ratio']
        except:
            pass
        time.sleep(0.3)
    housing_hp.at[hi, 'transit_accessibility'] = score
    print(f"小区：{h['小区名称']}，公交可达性：{score:.4f}")

print("\n=== 和平区公交可达性得分 ===")
print(housing_hp[['小区名称', '单价(元/㎡)', 'transit_accessibility']])

housing_hp.to_csv(f'{BASE}/transit_heping.csv', index=False, encoding='utf-8-sig')
print("\n✅ 结果保存至 transit_heping.csv")
