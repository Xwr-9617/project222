"""
匹配脚本 v2：提高模糊匹配阈值，减少错误匹配
"""

import pandas as pd
from rapidfuzz import fuzz, process

PATH_2026        = r"D:\project222\tj_lianjia_xiaoqu.csv"
PATH_2023        = r"D:\project222\tj_xiaoqu_2023.xlsx"
OUTPUT_MATCHED   = r"D:\project222\xiaoqu_matched.csv"
OUTPUT_UNMATCHED = r"D:\project222\xiaoqu_unmatched.csv"

df26 = pd.read_csv(PATH_2026, encoding="utf-8-sig")
df23 = pd.read_excel(PATH_2023)

def norm_name(s):
    if pd.isna(s):
        return ""
    s = str(s).strip()
    s = s.replace(" ", "").replace("\u3000", "")
    s = s.replace("（", "(").replace("）", ")")
    # 去掉末尾"小区"两字，减少因此导致的不匹配
    s = s.rstrip("小区") if s.endswith("小区") else s
    return s

def norm_district(s):
    if pd.isna(s):
        return ""
    return str(s).strip().replace("区", "")

df26["_name"] = df26["小区名称"].apply(norm_name)
df26["_dist"] = df26["所属区"].apply(norm_district)
df23["_name"] = df23["小区名称"].apply(norm_name)
df23["_dist"] = df23["区县"].apply(norm_district)

SIX_DISTRICTS = ["和平", "河东", "河西", "南开", "河北", "红桥"]
df23_tj = df23[df23["_dist"].isin(SIX_DISTRICTS)].copy()

COLS_FROM_23 = ["_name", "_dist", "经度", "纬度", "建造年代",
                "物业类型", "总户数", "容积率", "绿地率", "物业费", "小区地址"]

# ── 第一轮：精确匹配 ──────────────────────────────────
print("── 第一轮：精确匹配 ──")
merged = df26.merge(df23_tj[COLS_FROM_23], on=["_name", "_dist"], how="left")
exact_ok    = merged["经度"].notna()
df_exact_ok = merged[exact_ok].copy()
df_need     = merged[~exact_ok].copy()
print(f"精确匹配：{exact_ok.sum()}条（{exact_ok.sum()/len(df26)*100:.1f}%）")

# ── 第二轮：模糊匹配，阈值85 ─────────────────────────
print("── 第二轮：模糊匹配（阈值85）──")

FUZZY_THRESHOLD = 85
fuzzy_results = []

for dist in SIX_DISTRICTS:
    sub26 = df_need[df_need["_dist"] == dist]
    sub23 = df23_tj[df23_tj["_dist"] == dist]
    if sub26.empty or sub23.empty:
        continue

    candidates = sub23["_name"].tolist()

    for _, row in sub26.iterrows():
        query = row["_name"]
        match = process.extractOne(
            query, candidates,
            scorer=fuzz.ratio,
            score_cutoff=FUZZY_THRESHOLD
        )
        if match:
            matched_name, score, _ = match
            m = sub23[sub23["_name"] == matched_name].iloc[0]
            fuzzy_results.append({
                "index":      row.name,
                "score":      score,
                "fuzzy_name": matched_name,
                "经度":       m["经度"],
                "纬度":       m["纬度"],
                "建造年代":   m.get("建造年代"),
                "物业类型":   m.get("物业类型"),
                "总户数":     m.get("总户数"),
                "容积率":     m.get("容积率"),
                "绿地率":     m.get("绿地率"),
                "物业费":     m.get("物业费"),
                "小区地址":   m.get("小区地址"),
            })
        else:
            fuzzy_results.append({"index": row.name, "score": 0, "fuzzy_name": None})

fuzzy_df = pd.DataFrame(fuzzy_results).set_index("index")

for col in ["经度", "纬度", "建造年代", "物业类型", "总户数", "容积率", "绿地率", "物业费", "小区地址"]:
    if col in fuzzy_df.columns:
        df_need.loc[fuzzy_df.index, col] = fuzzy_df[col].values

df_need["模糊匹配名称"] = fuzzy_df["fuzzy_name"].values
df_need["匹配相似度"]   = fuzzy_df["score"].values

fuzzy_ok    = df_need["经度"].notna()
df_fuzzy_ok = df_need[fuzzy_ok].copy()
df_failed   = df_need[~fuzzy_ok].copy()

print(f"模糊匹配：{fuzzy_ok.sum()}条（{fuzzy_ok.sum()/len(df26)*100:.1f}%）")
print(f"未匹配（调高德）：{(~fuzzy_ok).sum()}条")

# ── 合并保存 ──────────────────────────────────────────
df_exact_ok["模糊匹配名称"] = ""
df_exact_ok["匹配相似度"]   = 100

df_matched = pd.concat([df_exact_ok, df_fuzzy_ok], ignore_index=True)
df_matched  = df_matched.drop(columns=["_name", "_dist"])
df_failed   = df_failed.drop(columns=["_name", "_dist"])

df_matched.to_csv(OUTPUT_MATCHED,   index=False, encoding="utf-8-sig")
df_failed.to_csv(OUTPUT_UNMATCHED,  index=False, encoding="utf-8-sig")

total   = len(df26)
matched = len(df_matched)
print(f"""
{'='*50}
匹配汇总
{'='*50}
精确匹配：  {len(df_exact_ok)}条（{len(df_exact_ok)/total*100:.1f}%）
模糊匹配：  {len(df_fuzzy_ok)}条（{len(df_fuzzy_ok)/total*100:.1f}%）
合计匹配：  {matched}条（{matched/total*100:.1f}%）
未匹配：    {len(df_failed)}条（{len(df_failed)/total*100:.1f}%）
{'='*50}
✅ 已保存至：{OUTPUT_MATCHED}
⚠️  未匹配：{OUTPUT_UNMATCHED}
""")

# 模糊匹配样例核查
print("模糊匹配样例（相似度85-95，建议抽查）：")
sample = df_fuzzy_ok[df_fuzzy_ok["匹配相似度"] < 95][
    ["小区名称", "所属区", "模糊匹配名称", "匹配相似度"]
].head(20)
print(sample.to_string())
