import osmnx as ox

# 下载天津主城区公交路网（包含公交线路和站点）
G_transit = ox.graph_from_place('天津市, 中国', network_type='drive', retain_all=True)

# 或者直接获取公交站点
tags = {'highway': 'bus_stop', 'public_transport': 'stop_position'}
bus_stops = ox.features_from_place('天津市, 中国', tags=tags)
print(bus_stops.shape)
bus_stops.to_file(r'D:\project222\bus_stops_osm.geojson', driver='GeoJSON')
