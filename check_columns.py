"""
合并四类设施2SFCA结果
输出1：街道级主表 street_analysis_main.csv（65行）
输出2：小区级主表 xiaoqu_analysis_main.csv（2377行）
"""

import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(r"D:\project222")

# ============================================================
# 读取各文件
# ============================================================

# 街道基础信息（坐标+老龄化）
streets = pd.read_csv(BASE_DIR / "street_with_coords.csv", encoding="utf-8-sig")
print(f"街道基础表：{streets.shape}，列：{streets.columns.tolist()}")

# 四类设施可达性结果
clinic  = pd.read_csv(BASE_DIR / "result_2sfca_clinic.csv",   encoding="utf-8-sig")
hospital= pd.read_csv(BASE_DIR / "result_2sfca_hospital.csv", encoding="utf-8-sig")
park    = pd.read_csv(BASE_DIR / "result_2sfca_park.csv",     encoding="utf-8-sig")
market  = pd.read_csv(BASE_DIR / "result_2sfca_B.csv",        encoding="utf-8-sig")

# 小区主表
xiaoqu  = pd.read_csv(BASE_DIR / "xiaoqu_final_v2.csv",       encoding="utf-8-sig")

print(f"基层医疗：{clinic.shape}")
print(f"三甲医院：{hospital.shape}")
print(f"公园绿地：{park.shape}")
print(f"菜市场B ：{market.shape}")
print(f"小区主表：{xiaoqu.shape}")

# ============================================================
# 确认各result文件的可达性列名
# ============================================================
print("\n--- 各结果文件列名 ---")
print("基层医疗：", clinic.columns.tolist())
print("三甲医院：", hospital.columns.tolist())
print("公园绿地：", park.columns.tolist())
print("菜市场B ：", market.columns.tolist())
