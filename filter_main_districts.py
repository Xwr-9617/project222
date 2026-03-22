import pandas as pd


def filter_tianjin_main_districts():
    """筛选天津主城六区的菜市场"""

    # 天津主城六区
    main_districts = ["和平区", "河东区", "河西区", "南开区", "河北区", "红桥区"]
    main_districts_short = ["和平", "河东", "河西", "南开", "河北", "红桥"]

    def is_main_district(district):
        """判断是否属于主城六区"""
        if pd.isna(district):
            return False

        district_str = str(district).strip()

        # 精确匹配
        if district_str in main_districts:
            return True

        # 模糊匹配
        for short_name in main_districts_short:
            if short_name in district_str:
                return True

        return False

    # 读取文件
    input_file = "market_list_dual_api.xlsx"

    try:
        df = pd.read_excel(input_file)
        print(f"成功读取文件: {input_file}")
        print(f"原始数据: {len(df)} 条记录\n")
    except FileNotFoundError:
        print(f"错误: 找不到文件 {input_file}")
        return
    except Exception as e:
        print(f"读取文件时出错: {str(e)}")
        return

    # 显示所有区域分布
    print("原始数据区域分布:")
    if '所在区' in df.columns:
        district_counts = df['所在区'].value_counts()
        for district, count in district_counts.items():
            is_main = "✓ 主城区" if is_main_district(district) else ""
            print(f"  {district}: {count} 个 {is_main}")
    else:
        print("  警告: 未找到'所在区'列")
        return

    # 筛选主城六区
    df_filtered = df[df['所在区'].apply(is_main_district)].copy()

    print(f"\n筛选后数据: {len(df_filtered)} 条记录")

    # 显示筛选后的区域分布
    print("\n主城六区分布:")
    district_counts_filtered = df_filtered['所在区'].value_counts()
    for district, count in district_counts_filtered.items():
        print(f"  {district}: {count} 个")

    # 数据质量分析（如果有匹配分数列）
    if '匹配分数' in df_filtered.columns:
        df_filtered['匹配分数_数值'] = pd.to_numeric(
            df_filtered['匹配分数'], errors='coerce'
        )

        high_quality = len(df_filtered[df_filtered['匹配分数_数值'] >= 70])
        medium_quality = len(df_filtered[
                                 (df_filtered['匹配分数_数值'] >= 50) &
                                 (df_filtered['匹配分数_数值'] < 70)
                                 ])
        low_quality = len(df_filtered[
                              (df_filtered['匹配分数_数值'] >= 40) &
                              (df_filtered['匹配分数_数值'] < 50)
                              ])
        very_low = len(df_filtered[df_filtered['匹配分数_数值'] < 40])

        print(f"\n数据质量分析:")
        print(f"  高质量 (≥70分): {high_quality} 个")
        print(f"  中等质量 (50-69分): {medium_quality} 个")
        print(f"  低质量 (40-49分): {low_quality} 个")
        print(f"  极低质量 (<40分): {very_low} 个")

    # 验证状态统计（如果有验证状态列）
    if '验证状态' in df_filtered.columns:
        validated = len(df_filtered[df_filtered['验证状态'] == '双API验证✓'])
        single_source = len(df_filtered) - validated

        print(f"\n验证状态:")
        print(f"  双API验证通过: {validated} 个")
        print(f"  单一来源: {single_source} 个")

    # 保存筛选结果
    output_file = "tianjin_main_districts.xlsx"
    df_filtered.to_excel(output_file, index=False, engine='openpyxl')
    print(f"\n✓ 主城六区数据已保存到: {output_file}")

    # 保存高质量数据（匹配分数≥60分）
    if '匹配分数' in df_filtered.columns:
        df_high_quality = df_filtered[df_filtered['匹配分数_数值'] >= 60]
        if len(df_high_quality) > 0:
            high_quality_file = "tianjin_main_districts_high_quality.xlsx"
            df_high_quality.to_excel(high_quality_file, index=False, engine='openpyxl')
            print(f"✓ 高质量数据 (≥60分) 已保存到: {high_quality_file} ({len(df_high_quality)} 条)")

        # 保存需要人工审核的数据（匹配分数<50分）
        df_need_review = df_filtered[df_filtered['匹配分数_数值'] < 50]
        if len(df_need_review) > 0:
            review_file = "tianjin_main_districts_need_review.xlsx"
            df_need_review.to_excel(review_file, index=False, engine='openpyxl')
            print(f"✓ 需人工审核数据 (<50分) 已保存到: {review_file} ({len(df_need_review)} 条)")

    # 统计摘要
    print(f"\n{'=' * 60}")
    print(f"统计摘要:")
    print(f"  原始总数: {len(df)} 个菜市场")
    print(f"  主城六区: {len(df_filtered)} 个菜市场")
    print(f"  其他区域: {len(df) - len(df_filtered)} 个菜市场")
    print(f"  主城六区占比: {len(df_filtered) / len(df) * 100:.1f}%")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    filter_tianjin_main_districts()