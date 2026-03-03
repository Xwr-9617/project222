# check_desert.py
import pandas as pd
df = pd.read_csv(r"D:\project222\street_analysis_elder.csv", encoding="utf-8-sig")
streets = ["和苑街道","上杭路街道","中山门街道","铁东路街道","双环村街道","二号桥街道"]
cols = ["街道名称","基层医疗_Ai","三甲医院_Ai","公园_Ai","菜市场_Ai","综合可达性"]
print(df[df["街道名称"].isin(streets)][cols].to_string())
