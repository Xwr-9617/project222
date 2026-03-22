import pandas as pd

# 读取三甲医院清单
hospital_file = r"D:\project222\poi_sanjia_final.csv"
df = pd.read_csv(hospital_file, encoding="utf-8-sig")

print("=" * 80)
print("天津主城六区三甲医院清单")
print("=" * 80)
print(f"\n总计：{len(df)} 家\n")

# 按区分组显示
for district in df['所属区'].unique():
    district_hospitals = df[df['所属区'] == district]
    print(f"\n【{district}】（{len(district_hospitals)}家）")
    print("-" * 80)
    for idx, row in district_hospitals.iterrows():
        print(f"  {row['名称']}")
        print(f"    地址：{row['地址']}")
        print(f"    坐标：({row['经度']:.6f}, {row['纬度']:.6f})")
        print()

print("=" * 80)