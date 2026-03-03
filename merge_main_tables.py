"""
合并四类设施2SFCA结果
输出1：street_analysis_main.csv  街道级主表（65行）
输出2：xiaoqu_analysis_main.csv  小区级主表（2377行）
"""

import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(r"D:\project222")

# ============================================================
# 读取数据
# ============================================================
streets  = pd.read_csv(BASE_DIR / "street_with_coords.csv",    encoding="utf-8-sig")
clinic   = pd.read_csv(BASE_DIR / "result_2sfca_clinic.csv",   encoding="utf-8-sig")
hospital = pd.read_csv(BASE_DIR / "result_2sfca_hospital.csv", encoding="utf-8-sig")
park     = pd.read_csv(BASE_DIR / "result_2sfca_park.csv",     encoding="utf-8-sig")
market   = pd.read_csv(BASE_DIR / "result_2sfca_B.csv",        encoding="utf-8-sig")
xiaoqu   = pd.read_csv(BASE_DIR / "xiaoqu_final_v2.csv",       encoding="utf-8-sig")

# ============================================================
# 街道级主表
# ============================================================
KEY = ["街道名称", "所属区"]

# 基础表
base = streets[KEY + ["总人口", "65岁以上", "老龄化比例_65", "老龄化比例_60", "经度", "纬度"]].copy()

# 各设施只取可达性得分列
def extract(df, raw_col, std_col, new_raw, new_std):
    return df[KEY + [raw_col, std_col]].rename(columns={raw_col: new_raw, std_col: new_std})

clinic_s   = extract(clinic,   "可达性_基层医疗",  "可达性_基层医疗_标准化",  "基层医疗_Ai",  "基层医疗_Ai_std")
hospital_s = extract(hospital, "可达性_三甲医院",  "可达性_三甲医院_标准化",  "三甲医院_Ai",  "三甲医院_Ai_std")
park_s     = extract(park,     "可达性_公园",      "可达性_公园_标准化",      "公园_Ai",      "公园_Ai_std")
market_s   = extract(market,   "可达性_2SFCA_B",   "可达性_标准化_B",         "菜市场_Ai",    "菜市场_Ai_std")

street_main = base.copy()
for df in [clinic_s, hospital_s, park_s, market_s]:
    street_main = street_main.merge(df, on=KEY, how="left")

# 综合可达性得分（四类标准化均值）
street_main["综合可达性"] = street_main[
    ["基层医疗_Ai_std", "三甲医院_Ai_std", "公园_Ai_std", "菜市场_Ai_std"]
].mean(axis=1)

out_street = BASE_DIR / "street_analysis_main.csv"
street_main.to_csv(out_street, index=False, encoding="utf-8-sig")
print(f"街道级主表已输出：{out_street}")
print(f"  行数：{len(street_main)}，列数：{len(street_main.columns)}")
print(f"  列名：{street_main.columns.tolist()}")

# 各区各类均值汇总（快速预览）
print("\n--- 各区各类可达性均值 ---")
summary = street_main.groupby("所属区")[
    ["基层医疗_Ai", "三甲医院_Ai", "公园_Ai", "菜市场_Ai", "综合可达性"]
].mean().round(6)
summary.columns = ["基层医疗", "三甲医院", "公园", "菜市场", "综合(标准化均值)"]
print(summary.sort_values("综合(标准化均值)", ascending=False).to_string())

# ============================================================
# 小区级主表
# ============================================================
# 将街道级可达性映射到小区
# xiaoqu 里街道列名是 "街道"，street_main 里是 "街道名称"，需对齐
score_cols = ["基层医疗_Ai", "基层医疗_Ai_std",
              "三甲医院_Ai", "三甲医院_Ai_std",
              "公园_Ai",     "公园_Ai_std",
              "菜市场_Ai",   "菜市场_Ai_std",
              "综合可达性"]

street_lookup = street_main[["街道名称", "所属区"] + score_cols].copy()
street_lookup = street_lookup.rename(columns={"街道名称": "街道"})

# 小区主表只保留核心分析列
xiaoqu_core = xiaoqu[[
    "小区名称", "所属区", "参考均价", "经度", "纬度",
    "建造年代", "物业类型", "总户数", "容积率",
    "街道", "老龄化比例_65_final", "老龄化比例_60_final"
]].copy()

xiaoqu_main = xiaoqu_core.merge(street_lookup, on=["街道", "所属区"], how="left")

# 检查匹配情况
matched = xiaoqu_main["基层医疗_Ai"].notna().sum()
print(f"\n小区级：匹配到街道可达性 {matched}/{len(xiaoqu_main)} 条（{matched/len(xiaoqu_main)*100:.1f}%）")

# 均价缺失情况
price_miss = xiaoqu_main["参考均价"].isna().sum()
print(f"均价缺失：{price_miss} 条（{price_miss/len(xiaoqu_main)*100:.1f}%）")

out_xiaoqu = BASE_DIR / "xiaoqu_analysis_main.csv"
xiaoqu_main.to_csv(out_xiaoqu, index=False, encoding="utf-8-sig")
print(f"\n小区级主表已输出：{out_xiaoqu}")
print(f"  行数：{len(xiaoqu_main)}，列数：{len(xiaoqu_main.columns)}")
print(f"  列名：{xiaoqu_main.columns.tolist()}")
