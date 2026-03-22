import pandas as pd


class TianjinMainDistrictsChecker:
    def __init__(self):
        """初始化天津主城六区检查器"""
        self.main_districts = ["和平区", "河东区", "河西区", "南开区", "河北区", "红桥区"]

    def check_duplicates(self, file_path: str):
        """
        检查天津主城六区的重复数据

        Args:
            file_path: 文件路径
        """
        print("=" * 80)
        print("天津主城六区 - 重复数据检查")
        print("=" * 80)

        # 读取文件
        try:
            df = pd.read_excel(file_path)
            print(f"✓ 成功读取文件: {file_path}")
            print(f"总记录数: {len(df)} 条\n")
        except Exception as e:
            print(f"✗ 读取文件失败: {str(e)}")
            return

        # 筛选主城六区
        df_main = df[df['所在区'].isin(self.main_districts)].copy()
        print(f"主城六区记录数: {len(df_main)} 条")

        # 显示各区分布
        print("\n各区分布:")
        for district in self.main_districts:
            count = len(df_main[df_main['所在区'] == district])
            print(f"  {district}: {count} 条")

        print("\n" + "=" * 80)

        # 提取名称相似度
        if '匹配原因' in df_main.columns:
            df_main['名称相似度'] = df_main['匹配原因'].str.extract(r'名称(\d+\.\d+)').astype(float)

        # 检查1: 按原始名称检查重复
        print("\n【检查1】按原始菜市场名称检查重复")
        print("-" * 80)

        name_duplicates = df_main[df_main.duplicated(subset=['名称'], keep=False)]

        if len(name_duplicates) > 0:
            unique_names = name_duplicates['名称'].nunique()
            print(f"✗ 发现 {unique_names} 个名称有重复，共 {len(name_duplicates)} 条记录\n")

            for name, group in name_duplicates.groupby('名称'):
                print(f"【{name}】出现 {len(group)} 次:")
                for idx, row in group.iterrows():
                    print(f"  行{idx}: {row['所在区']} | 精确名称={row.get('精确名称', 'N/A')}")
                print()
        else:
            print("✓ 未发现按原始名称的重复\n")

        # 检查2: 按精确名称检查重复
        print("\n【检查2】按精确名称检查重复")
        print("-" * 80)

        df_with_exact = df_main[
            df_main['精确名称'].notna() &
            (df_main['精确名称'].astype(str).str.strip() != '')
            ].copy()

        exact_duplicates = df_with_exact[
            df_with_exact.duplicated(subset=['精确名称'], keep=False)
        ]

        if len(exact_duplicates) > 0:
            unique_exact = exact_duplicates['精确名称'].nunique()
            print(f"✗ 发现 {unique_exact} 个精确名称有重复，共 {len(exact_duplicates)} 条记录\n")

            # 按重复次数排序
            exact_counts = exact_duplicates.groupby('精确名称').size().sort_values(ascending=False)

            print(f"重复次数排名 (Top 10):")
            for i, (exact_name, count) in enumerate(exact_counts.head(10).items(), 1):
                print(f"  {i}. {exact_name}: {count} 次")
            print()

            # 详细显示每个重复的精确名称
            print("详细信息:\n")
            for exact_name, group in exact_duplicates.groupby('精确名称'):
                print(f"【{exact_name}】出现 {len(group)} 次:")

                for idx, row in group.iterrows():
                    similarity = row.get('名称相似度', 'N/A')
                    score = row.get('匹配分数', 'N/A')

                    print(f"  行{idx}:")
                    print(f"    原始名称: {row['名称']}")
                    print(f"    所在区: {row['所在区']}")
                    print(f"    详细地址: {row.get('详细地址', 'N/A')}")
                    print(f"    名称相似度: {similarity} | 匹配分数: {score}")
                    print(f"    数据来源: {row.get('数据来源', 'N/A')} | 验证状态: {row.get('验证状态', 'N/A')}")
                    print()

                print("-" * 80)
                print()
        else:
            print("✓ 未发现按精确名称的重复\n")

        # 检查3: 按经纬度检查重复（同一位置）
        print("\n【检查3】按经纬度检查重复（同一位置）")
        print("-" * 80)

        df_with_loc = df_main[
            df_main['经度'].notna() & df_main['纬度'].notna() &
            (df_main['经度'].astype(str).str.strip() != '') &
            (df_main['纬度'].astype(str).str.strip() != '')
            ].copy()

        location_duplicates = df_with_loc[
            df_with_loc.duplicated(subset=['经度', '纬度'], keep=False)
        ]

        if len(location_duplicates) > 0:
            unique_locations = location_duplicates.groupby(['经度', '纬度']).ngroups
            print(f"✗ 发现 {unique_locations} 个位置有重复，共 {len(location_duplicates)} 条记录\n")

            # 按位置分组显示
            for (lng, lat), group in location_duplicates.groupby(['经度', '纬度']):
                print(f"【位置: {lng}, {lat}】有 {len(group)} 条记录:")

                for idx, row in group.iterrows():
                    similarity = row.get('名称相似度', 'N/A')
                    print(f"  行{idx}: {row['名称']} -> {row['精确名称']} (相似度: {similarity})")

                print()
        else:
            print("✓ 未发现相同位置的重复\n")

        # 检查4: 名称相似度分析
        print("\n【检查4】名称相似度分析")
        print("-" * 80)

        if '名称相似度' in df_main.columns:
            print("名称相似度分布:")

            ranges = [
                ("完全匹配 (1.0)", 1.0, 1.0),
                ("高度相似 (0.8-0.99)", 0.8, 0.99),
                ("中度相似 (0.6-0.79)", 0.6, 0.79),
                ("低度相似 (0.4-0.59)", 0.4, 0.59),
                ("极低相似 (<0.4)", 0.0, 0.39)
            ]

            for label, min_val, max_val in ranges:
                if min_val == max_val:
                    count = len(df_main[df_main['名称相似度'] == min_val])
                else:
                    count = len(df_main[
                                    (df_main['名称相似度'] >= min_val) &
                                    (df_main['名称相似度'] <= max_val)
                                    ])
                percentage = count / len(df_main) * 100 if len(df_main) > 0 else 0
                print(f"  {label}: {count} 条 ({percentage:.1f}%)")

            # 显示低相似度的记录
            low_similarity = df_main[df_main['名称相似度'] < 0.6]
            if len(low_similarity) > 0:
                print(f"\n⚠ 发现 {len(low_similarity)} 条名称相似度 < 0.6 的记录，建议重点关注:\n")

                for idx, row in low_similarity.head(15).iterrows():
                    print(f"  行{idx}: {row['名称']} -> {row['精确名称']}")
                    print(f"         相似度: {row['名称相似度']} | 所在区: {row['所在区']}")
                    print()

                if len(low_similarity) > 15:
                    print(f"  ... 还有 {len(low_similarity) - 15} 条")

        # 检查5: 按区域统计重复情况
        print("\n【检查5】各区重复情况统计")
        print("-" * 80)

        for district in self.main_districts:
            df_district = df_main[df_main['所在区'] == district]

            if len(df_district) == 0:
                continue

            # 统计该区的重复情况
            name_dup = len(df_district[df_district.duplicated(subset=['名称'], keep=False)])

            df_district_exact = df_district[
                df_district['精确名称'].notna() &
                (df_district['精确名称'].astype(str).str.strip() != '')
                ]
            exact_dup = len(df_district_exact[
                                df_district_exact.duplicated(subset=['精确名称'], keep=False)
                            ])

            df_district_loc = df_district[
                df_district['经度'].notna() & df_district['纬度'].notna() &
                (df_district['经度'].astype(str).str.strip() != '') &
                (df_district['纬度'].astype(str).str.strip() != '')
                ]
            loc_dup = len(df_district_loc[
                              df_district_loc.duplicated(subset=['经度', '纬度'], keep=False)
                          ])

            print(f"{district} (共 {len(df_district)} 条):")
            print(f"  原始名称重复: {name_dup} 条")
            print(f"  精确名称重复: {exact_dup} 条")
            print(f"  经纬度重复: {loc_dup} 条")
            print()

        # 统计摘要
        print("\n" + "=" * 80)
        print("统计摘要")
        print("=" * 80)

        print(f"主城六区总记录: {len(df_main)} 条")
        print(f"按原始名称重复: {len(name_duplicates)} 条")
        print(f"按精确名称重复: {len(exact_duplicates)} 条")
        print(f"按经纬度重复: {len(location_duplicates)} 条")

        if '名称相似度' in df_main.columns:
            low_sim = len(df_main[df_main['名称相似度'] < 0.6])
            print(f"名称相似度 < 0.6: {low_sim} 条 (建议人工审核)")

        print("\n" + "=" * 80)


def main():
    """主函数"""
    checker = TianjinMainDistrictsChecker()

    # 检查重复
    checker.check_duplicates("tianjin_main_districts.xlsx")


if __name__ == "__main__":
    main()