"""
小区街道数据清洗：
1. 去掉跨区异常街道
2. 双环邨街道从红桥区移除（现属北辰区）
3. 咸阳北路街道归红桥区
4. 无街道小区用所属区平均老龄化比例填补
"""

import pandas as pd

# ── 合法街道名单 ───────────────────────────────────────
VALID_STREETS = {
    "和平区": [
        "劝业场街道", "小白楼街道", "五大道街道",
        "新兴街道", "南营门街道", "南市街道",
    ],
    "河东区": [
        "大王庄街道", "大直沽街道", "中山门街道", "富民路街道", "二号桥街道",
        "春华街道", "唐家口街道", "向阳楼街道", "常州道街道", "上杭路街道",
        "东新街道", "鲁山道街道", "天津铁厂街道",
    ],
    "河西区": [
        "大营门街道", "下瓦房街道", "桃园街道", "挂甲寺街道", "马场街道",
        "越秀路街道", "友谊路街道", "天塔街道", "尖山街道", "东海街道",
        "梅江街道", "柳林街道", "太湖路街道", "陈塘庄街道",
    ],
    "南开区": [
        "长虹街道", "万兴街道", "向阳路街道", "王顶堤街道", "水上公园街道",
        "体育中心街道", "嘉陵道街道", "华苑街道", "学府街道", "广开街道",
        "鼓楼街道", "西营门街道",
    ],
    "河北区": [
        "望海楼街道", "鸿顺里街道", "建昌道街道", "江都路街道", "光复道街道",
        "王串场街道", "铁东路街道", "宁园街道", "月牙河街道", "新开河街道",
    ],
    "红桥区": [
        "西于庄街道", "丁字沽街道", "咸阳北路街道", "邵公庄街道", "西沽街道",
        "芥园街道", "铃铛阁街道", "三条石街道", "和苑街道",
    ],
}

SIX_DISTRICTS = list(VALID_STREETS.keys())

# ── 读取数据 ───────────────────────────────────────────
df = pd.read_csv(r"D:\project222\xiaoqu_with_street.csv", encoding="utf-8-sig")
elderly = pd.read_csv(r"D:\project222\street_elderly_ratio.csv", encoding="utf-8-sig")
print(f"小区总数：{len(df)}")
print(f"街道老龄化数据：{len(elderly)}条")

# ── Step 1：清洗跨区异常街道 ───────────────────────────
def validate_street(row):
    dist   = row.get("所属区", "")
    street = row.get("街道", "")
    if pd.isna(street) or street == "":
        return None
    valid = VALID_STREETS.get(dist, [])
    return street if street in valid else None

before = df["街道"].notna().sum()
df["街道"] = df.apply(validate_street, axis=1)
after  = df["街道"].notna().sum()

print(f"\n── Step 1：跨区街道清洗 ──")
print(f"清洗前有街道：{before}条")
print(f"清洗后有街道：{after}条")
print(f"置空（跨区异常）：{before - after}条")

# ── Step 2：关联街道老龄化比例 ─────────────────────────
print(f"\n── Step 2：关联老龄化比例 ──")

# 标准化街道名（去掉"街道"后缀用于模糊匹配备用）
elderly["街道名称_clean"] = elderly["街道名称"].str.replace("街道$", "", regex=True)

# 直接名称匹配
df = df.merge(
    elderly[["街道名称", "老龄化比例_65", "老龄化比例_60"]],
    left_on="街道",
    right_on="街道名称",
    how="left"
).drop(columns=["街道名称"])

matched = df["老龄化比例_65"].notna().sum()
print(f"街道名称匹配成功：{matched}条")

# ── Step 3：未匹配的用所属区平均值填补 ────────────────
print(f"\n── Step 3：缺失值填补 ──")

# 计算各区平均老龄化比例
district_avg = (
    elderly.merge(
        pd.DataFrame({"所属区": SIX_DISTRICTS}),
        left_on="所属区", right_on="所属区"
    )
    .groupby("所属区")[["老龄化比例_65", "老龄化比例_60"]]
    .mean()
    .rename(columns={
        "老龄化比例_65": "老龄化比例_65_区均值",
        "老龄化比例_60": "老龄化比例_60_区均值",
    })
)

print("各区平均老龄化比例（65岁以上）：")
print(district_avg["老龄化比例_65_区均值"].round(4).to_string())

df = df.merge(district_avg, on="所属区", how="left")

# 填补
df["老龄化比例_65_final"] = df["老龄化比例_65"].fillna(df["老龄化比例_65_区均值"])
df["老龄化比例_60_final"] = df["老龄化比例_60"].fillna(df["老龄化比例_60_区均值"])

filled = df["老龄化比例_65"].isna().sum()
print(f"用区均值填补：{filled}条")

# ── Step 4：验证 ───────────────────────────────────────
print(f"\n── Step 4：验证 ──")
print(f"老龄化比例_final 非空：{df['老龄化比例_65_final'].notna().sum()}条")
print(f"老龄化比例_final 缺失：{df['老龄化比例_65_final'].isna().sum()}条")

print("\n各区街道覆盖情况：")
for dist in SIX_DISTRICTS:
    sub       = df[df["所属区"] == dist]
    has_street = sub["街道"].notna().sum()
    no_street  = sub["街道"].isna().sum()
    streets    = sub["街道"].dropna().unique()
    print(f"  {dist}：{len(sub)}个小区，"
          f"{has_street}个有街道（{len(streets)}个不同街道），"
          f"{no_street}个用区均值填补")

# ── 保存 ──────────────────────────────────────────────
cols_keep = [c for c in df.columns if c not in ["老龄化比例_65_区均值", "老龄化比例_60_区均值"]]
df[cols_keep].to_csv(
    r"D:\project222\xiaoqu_final_v2.csv",
    index=False, encoding="utf-8-sig"
)
print(f"\n✅ 保存至 xiaoqu_final_v2.csv")
print(f"   新增字段：街道、老龄化比例_65、老龄化比例_60、老龄化比例_65_final、老龄化比例_60_final")
