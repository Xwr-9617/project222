import pandas as pd


def check_duplicates_only(file_path: str):
    """
    只检查重复数据，不进行去重操作

    Args:
        file_path: 文件路径
    """
    print("=" * 70)
    print("重复数据检查")
    print("=" * 70)

    # 读取文件
    try:
        df = pd.read_excel(file_path)
        print(f"✓ 成功读取文件: {file_path}")
        print(f"总记录数: {len(df)} 条\n")
    except Exception as e:
        print(f"✗ 读取文件失败: {str(e)}")
        return

    # 检查1: 按原始名称检查重复
    print("【检查1】按原始菜市场名称检查重复")
    print("-" * 70)

    if '名称' in df.columns:
        name_duplicates = df[df.duplicated(subset=['名称'], keep=False)]
        if len(name_duplicates) > 0:
            unique_names = name_duplicates['名称'].nunique()
            print(f"✗ 发现 {unique_names} 个名称有重复，共 {len(name_duplicates)} 条记录\n")

            # 按名称分组显示
            for name, group in name_duplicates.groupby('名称'):
                print(f"【{name}】出现 {len(group)} 次:")
                for idx, row in group.iterrows():
                    print(f"  行{idx}: 所在区={row.get('所在区', 'N/A')} | "
                          f"精确名称={row.get('精确名称', 'N/A')}")
                print()
        else:
            print("✓ 未发现按原始名称的重复\n")

    print()

    # 检查2: 按精确名称检查重复
    print("【检查2】按精确名称检查重复")
    print("-" * 70)

    if '精确名称' in df.columns:
        # 过滤掉空值
        df_with_exact_name = df[
            df['精确名称'].notna() &
            (df['精确名称'].astype(str).str.strip() != '')
            ]

        exact_name_duplicates = df_with_exact_name[
            df_with_exact_name.duplicated(subset=['精确名称'], keep=False)
        ]

        if len(exact_name_duplicates) > 0:
            unique_exact_names = exact_name_duplicates['精确名称'].nunique()
            print(f"✗ 发现 {unique_exact_names} 个精确名称有重复，共 {len(exact_name_duplicates)} 条记录\n")

            # 按精确名称分组显示
            for exact_name, group in exact_name_duplicates.groupby('精确名称'):
                print(f"【{exact_name}】出现 {len(group)} 次:")
                for idx, row in group.iterrows():
                    print(f"  行{idx}:")
                    print(f"    原始名称: {row.get('名称', 'N/A')}")
                    print(f"    所在区: {row.get('所在区', 'N/A')}")
                    print(f"    详细地址: {row.get('详细地址', 'N/A')}")

                    if '匹配分数' in row:
                        print(f"    匹配分数: {row.get('匹配分数', 'N/A')}")
                    if '验证状态' in row:
                        print(f"    验证状态: {row.get('验证状态', 'N/A')}")
                    if '数据来源' in row:
                        print(f"    数据来源: {row.get('数据来源', 'N/A')}")

                    print()
        else:
            print("✓ 未发现按精确名称的重复\n")

    print()

    # 检查3: 按经纬度检查重复（同一位置）
    print("【检查3】按经纬度检查重复（同一位置）")
    print("-" * 70)

    if '经度' in df.columns and '纬度' in df.columns:
        # 过滤掉空值
        df_with_location = df[
            df['经度'].notna() & df['纬度'].notna() &
            (df['经度'].astype(str).str.strip() != '') &
            (df['纬度'].astype(str).str.strip() != '')
            ]

        location_duplicates = df_with_location[
            df_with_location.duplicated(subset=['经度', '纬度'], keep=False)
        ]

        if len(location_duplicates) > 0:
            unique_locations = location_duplicates.groupby(['经度', '纬度']).ngroups
            print(f"✗ 发现 {unique_locations} 个位置有重复，共 {len(location_duplicates)} 条记录\n")

            # 按经纬度分组显示
            for (lng, lat), group in location_duplicates.groupby(['经度', '纬度']):
                print(f"【位置: {lng}, {lat}】有 {len(group)} 条记录:")
                for idx, row in group.iterrows():
                    print(f"  行{idx}: {row.get('名称', 'N/A')} -> {row.get('精确名称', 'N/A')}")
                print()
        else:
            print("✓ 未发现相同位置的重复\n")

    print()

    # 检查4: 完全重复的记录
    print("【检查4】完全重复的记录")
    print("-" * 70)

    full_duplicates = df[df.duplicated(keep=False)]
    if len(full_duplicates) > 0:
        print(f"✗ 发现 {len(full_duplicates)} 条完全重复的记录")

        # 显示前几条
        print("\n前5组完全重复的记录:")
        shown = 0
        for _, group in full_duplicates.groupby(list(df.columns)):
            if shown >= 5:
                break
            if len(group) > 1:
                print(f"\n重复 {len(group)} 次:")
                print(f"  名称: {group.iloc[0].get('名称', 'N/A')}")
                print(f"  精确名称: {group.iloc[0].get('精确名称', 'N/A')}")
                print(f"  行号: {list(group.index)}")
                shown += 1
    else:
        print("✓ 未发现完全重复的记录")

    print("\n" + "=" * 70)
    print("检查完成")
    print("=" * 70)

    # 统计摘要
    print("\n统计摘要:")

    if '名称' in df.columns:
        name_dup_count = len(df[df.duplicated(subset=['名称'], keep=False)])
        print(f"  按原始名称重复: {name_dup_count} 条")

    if '精确名称' in df.columns:
        df_with_exact = df[df['精确名称'].notna() & (df['精确名称'].astype(str).str.strip() != '')]
        exact_dup_count = len(df_with_exact[df_with_exact.duplicated(subset=['精确名称'], keep=False)])
        print(f"  按精确名称重复: {exact_dup_count} 条")

    if '经度' in df.columns and '纬度' in df.columns:
        df_with_loc = df[
            df['经度'].notna() & df['纬度'].notna() &
            (df['经度'].astype(str).str.strip() != '') &
            (df['纬度'].astype(str).str.strip() != '')
            ]
        loc_dup_count = len(df_with_loc[df_with_loc.duplicated(subset=['经度', '纬度'], keep=False)])
        print(f"  按经纬度重复: {loc_dup_count} 条")

    full_dup_count = len(df[df.duplicated(keep=False)])
    print(f"  完全重复: {full_dup_count} 条")

    print()


def analyze_specific_duplicate(file_path: str, exact_name: str):
    """
    分析特定的重复案例

    Args:
        file_path: 文件路径
        exact_name: 要分析的精确名称
    """
    print("\n" + "=" * 70)
    print(f"详细分析: {exact_name}")
    print("=" * 70 + "\n")

    df = pd.read_excel(file_path)

    # 找出所有匹配的记录
    matches = df[df['精确名称'] == exact_name]

    if len(matches) == 0:
        print(f"未找到精确名称为 '{exact_name}' 的记录")
        return

    print(f"找到 {len(matches)} 条记录:\n")

    for i, (idx, row) in enumerate(matches.iterrows(), 1):
        print(f"【记录 {i}】(行号: {idx})")
        print(f"  原始名称: {row.get('名称', 'N/A')}")
        print(f"  所在区: {row.get('所在区', 'N/A')}")
        print(f"  精确名称: {row.get('精确名称', 'N/A')}")
        print(f"  详细地址: {row.get('详细地址', 'N/A')}")
        print(f"  经纬度: ({row.get('经度', 'N/A')}, {row.get('纬度', 'N/A')})")

        if '匹配分数' in row:
            print(f"  匹配分数: {row.get('匹配分数', 'N/A')}")
        if '匹配原因' in row:
            print(f"  匹配原因: {row.get('匹配原因', 'N/A')}")
        if '验证状态' in row:
            print(f"  验证状态: {row.get('验证状态', 'N/A')}")
        if '数据来源' in row:
            print(f"  数据来源: {row.get('数据来源', 'N/A')}")

        print()


def main():
    """主函数"""
    file_path = "tianjin_main_districts.xlsx"

    # 1. 全面检查重复
    check_duplicates_only(file_path)

    # 2. 分析永丰楼菜市场的重复情况
    analyze_specific_duplicate(file_path, "永丰楼菜市场")


if __name__ == "__main__":
    main()