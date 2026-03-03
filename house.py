import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

# 读取数据
housing = pd.read_csv(r'D:\project222\housing_clean.csv')

# 转为GeoDataFrame
housing_gdf = gpd.GeoDataFrame(
    housing,
    geometry=gpd.points_from_xy(housing['longitude'], housing['latitude']),
    crs='EPSG:4326'
)

# 读取行政区边界
districts = gpd.read_file(r'D:\project222\tianjin_districts.geojson')
print("边界文件列名:", districts.columns.tolist())

# 空间连接
housing_joined = gpd.sjoin(housing_gdf, districts[['geometry', 'name']], how='left', predicate='within')
housing_joined = housing_joined.rename(columns={'name': '所属区'})

print("成功打上标签的记录数:", housing_joined['所属区'].notna().sum())
print(housing_joined['所属区'].value_counts())

# 只保留主城区六个区
main_districts = ['和平区', '河东区', '河西区', '南开区', '河北区', '红桥区']
housing_main = housing_joined[housing_joined['所属区'].isin(main_districts)]
print(f"\n主城区有效记录数: {len(housing_main)}")

housing_main.drop(columns='geometry').to_csv(r'D:\project222\housing_clean.csv', index=False, encoding='utf-8-sig')
