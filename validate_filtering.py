import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import rcParams

# 设置中文字体
rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
rcParams['axes.unicode_minus'] = False


class MarketDataValidator:
    def __init__(self):
        """初始化验证器"""
        self.main_districts = ["和平区", "河东区", "河西区", "南开区", "河北区", "红桥区"]
        self.main_districts_short = ["和平", "河东", "河西", "南开", "河北", "红桥"]

    def is_main_district(self, district):
        """判断是否属于主城六区"""
        if pd.isna(district):
            return False

        district_str = str(district).strip()

        if district_str in self.main_districts:
            return True

        for short_name in self.main_districts_short:
            if short_name in district_str:
                return True

        return False

    def validate_filtering(self, original_file: str, filtered_file: str):
        """
        验证筛选结果的准确性

        Args:
            original_file: 原始文件路径
            filtered_file: 筛选后的文件路径
        """
        print("=" * 70)
        print("开始验证筛选结果")
        print("=" * 70)

        # 读取文件
        try:
            df_original = pd.read_excel(original_file)
            df_filtered = pd.read_excel(filtered_file)
            print(f"✓ 成功读取原始文件: {original_file} ({len(df_original)} 条)")
            print(f"✓ 成功读取筛选文件: {filtered_file} ({len(df_filtered)} 条)\n")
        except Exception as e:
            print(f"✗ 读取文件失败: {str(e)}")
            return

        # 验证1: 检查筛选后的数据是否都属于主城六区
        print("【验证1】检查筛选结果是否都属于主城六区")
        print("-" * 70)

        non_main_districts = []
        for idx, row in df_filtered.iterrows():
            district = row.get('所在区', '')
            if not self.is_main_district(district):
                non_main_districts.append({
                    '行号': idx,
                    '名称': row.get('名称', ''),
                    '所在区': district
                })

        if len(non_main_districts) == 0:
            print("✓ 通过: 所有记录都属于主城六区")
        else:
            print(f"✗ 失败: 发现 {len(non_main_districts)} 条非主城六区记录:")
            for item in non_main_districts[:10]:  # 只显示前10条
                print(f"  行{item['行号']}: {item['名称']} - {item['所在区']}")
            if len(non_main_districts) > 10:
                print(f"  ... 还有 {len(non_main_districts) - 10} 条")

        print()

        # 验证2: 检查是否有主城六区的数据被遗漏
        print("【验证2】检查是否有主城六区数据被遗漏")
        print("-" * 70)

        # 从原始数据中找出所有主城六区的记录
        df_original_main = df_original[df_original['所在区'].apply(self.is_main_district)]

        # 比较数量
        original_main_count = len(df_original_main)
        filtered_count = len(df_filtered)

        print(f"原始文件中主城六区记录: {original_main_count} 条")
        print(f"筛选文件中的记录: {filtered_count} 条")

        if original_main_count == filtered_count:
            print("✓ 通过: 数量完全匹配")
        else:
            diff = original_main_count - filtered_count
            if diff > 0:
                print(f"✗ 警告: 可能遗漏了 {diff} 条记录")

                # 找出遗漏的记录
                original_names = set(df_original_main['名称'].astype(str))
                filtered_names = set(df_filtered['名称'].astype(str))
                missing_names = original_names - filtered_names

                if missing_names:
                    print(f"\n可能遗漏的菜市场 (前10个):")
                    for i, name in enumerate(list(missing_names)[:10]):
                        district = df_original_main[df_original_main['名称'].astype(str) == name]['所在区'].values[0]
                        print(f"  {i + 1}. {name} ({district})")
            else:
                print(f"✗ 警告: 筛选结果比预期多了 {-diff} 条记录")

        print()

        # 验证3: 区域分布对比
        print("【验证3】区域分布对比")
        print("-" * 70)

        print("原始文件中主城六区分布:")
        original_dist = df_original_main['所在区'].value_counts()
        for district, count in original_dist.items():
            print(f"  {district}: {count} 个")

        print("\n筛选文件中的区域分布:")
        filtered_dist = df_filtered['所在区'].value_counts()
        for district, count in filtered_dist.items():
            print(f"  {district}: {count} 个")

        print("\n差异对比:")
        all_districts = set(original_dist.index) | set(filtered_dist.index)
        has_difference = False
        for district in sorted(all_districts):
            orig_count = original_dist.get(district, 0)
            filt_count = filtered_dist.get(district, 0)
            diff = filt_count - orig_count
            if diff != 0:
                has_difference = True
                symbol = "+" if diff > 0 else ""
                print(f"  {district}: {symbol}{diff}")

        if not has_difference:
            print("  ✓ 各区域数量完全一致")

        print()

        # 验证4: 数据完整性检查
        print("【验证4】数据完整性检查")
        print("-" * 70)

        required_columns = ['名称', '所在区']
        optional_columns = ['精确名称', '详细地址', '经度', '纬度', '匹配分数']

        print("必需字段检查:")
        for col in required_columns:
            if col in df_filtered.columns:
                null_count = df_filtered[col].isna().sum()
                empty_count = (df_filtered[col].astype(str).str.strip() == '').sum()
                total_invalid = null_count + empty_count

                if total_invalid == 0:
                    print(f"  ✓ {col}: 完整")
                else:
                    print(f"  ✗ {col}: {total_invalid} 条记录为空")
            else:
                print(f"  ✗ {col}: 字段不存在")

        print("\n可选字段检查:")
        for col in optional_columns:
            if col in df_filtered.columns:
                null_count = df_filtered[col].isna().sum()
                empty_count = (df_filtered[col].astype(str).str.strip() == '').sum()
                total_invalid = null_count + empty_count
                valid_rate = (len(df_filtered) - total_invalid) / len(df_filtered) * 100

                print(f"  {col}: {valid_rate:.1f}% 完整 ({len(df_filtered) - total_invalid}/{len(df_filtered)})")
            else:
                print(f"  {col}: 字段不存在")

        print()

        # 验证5: 数据质量检查
        if '匹配分数' in df_filtered.columns:
            print("【验证5】数据质量检查")
            print("-" * 70)

            df_filtered['匹配分数_数值'] = pd.to_numeric(
                df_filtered['匹配分数'], errors='coerce'
            )

            score_ranges = [
                ("优秀 (≥80分)", 80, 100),
                ("良好 (70-79分)", 70, 80),
                ("中等 (60-69分)", 60, 70),
                ("及格 (50-59分)", 50, 60),
                ("较差 (40-49分)", 40, 50),
                ("很差 (<40分)", 0, 40)
            ]

            for label, min_score, max_score in score_ranges:
                count = len(df_filtered[
                                (df_filtered['匹配分数_数值'] >= min_score) &
                                (df_filtered['匹配分数_数值'] < max_score)
                                ])
                percentage = count / len(df_filtered) * 100
                print(f"  {label}: {count} 个 ({percentage:.1f}%)")

            avg_score = df_filtered['匹配分数_数值'].mean()
            print(f"\n  平均匹配分数: {avg_score:.1f}")

            # 找出低分记录
            low_score = df_filtered[df_filtered['匹配分数_数值'] < 50]
            if len(low_score) > 0:
                print(f"\n  ⚠ 建议人工审核 {len(low_score)} 条低分记录")

            print()

        # 验证6: 验证状态检查
        if '验证状态' in df_filtered.columns:
            print("【验证6】验证状态检查")
            print("-" * 70)

            validation_counts = df_filtered['验证状态'].value_counts()
            for status, count in validation_counts.items():
                percentage = count / len(df_filtered) * 100
                print(f"  {status}: {count} 个 ({percentage:.1f}%)")

            print()

        # 生成验证报告
        self._generate_report(df_original, df_original_main, df_filtered)

    def _generate_report(self, df_original, df_original_main, df_filtered):
        """生成验证报告"""
        print("=" * 70)
        print("验证报告摘要")
        print("=" * 70)

        print(f"原始数据总数: {len(df_original)} 条")
        print(f"原始数据中主城六区: {len(df_original_main)} 条")
        print(f"筛选后数据: {len(df_filtered)} 条")

        if len(df_original_main) == len(df_filtered):
            print("\n✓ 筛选结果正确: 数量完全匹配")
        else:
            diff = len(df_original_main) - len(df_filtered)
            if diff > 0:
                print(f"\n⚠ 筛选结果可能有遗漏: 少了 {diff} 条")
            else:
                print(f"\n⚠ 筛选结果可能有误: 多了 {-diff} 条")

        # 数据质量评估
        if '匹配分数' in df_filtered.columns:
            df_filtered['匹配分数_数值'] = pd.to_numeric(
                df_filtered['匹配分数'], errors='coerce'
            )
            avg_score = df_filtered['匹配分数_数值'].mean()
            high_quality = len(df_filtered[df_filtered['匹配分数_数值'] >= 60])

            print(f"\n数据质量:")
            print(f"  平均匹配分数: {avg_score:.1f}")
            print(f"  高质量数据 (≥60分): {high_quality} 条 ({high_quality / len(df_filtered) * 100:.1f}%)")

        print("\n" + "=" * 70)

    def spot_check(self, filtered_file: str, sample_size: int = 10):
        """
        随机抽查验证

        Args:
            filtered_file: 筛选后的文件路径
            sample_size: 抽查样本数量
        """
        print("=" * 70)
        print(f"随机抽查 {sample_size} 条记录")
        print("=" * 70)

        df = pd.read_excel(filtered_file)

        # 随机抽取样本
        if len(df) < sample_size:
            sample = df
        else:
            sample = df.sample(n=sample_size, random_state=42)

        print("\n请人工验证以下记录是否准确:\n")

        for idx, row in sample.iterrows():
            print(f"【记录 {idx + 1}】")
            print(f"  菜市场名称: {row.get('名称', 'N/A')}")
            print(f"  所在区: {row.get('所在区', 'N/A')}")
            print(f"  精确名称: {row.get('精确名称', 'N/A')}")
            print(f"  详细地址: {row.get('详细地址', 'N/A')}")

            if '匹配分数' in row:
                print(f"  匹配分数: {row.get('匹配分数', 'N/A')}")
            if '验证状态' in row:
                print(f"  验证状态: {row.get('验证状态', 'N/A')}")

            print()


def main():
    """主函数"""
    validator = MarketDataValidator()

    # 完整验证
    print("\n")
    validator.validate_filtering(
        original_file="market_list_dual_api.xlsx",
        filtered_file="tianjin_main_districts.xlsx"
    )

    # 随机抽查
    print("\n\n")
    validator.spot_check(
        filtered_file="tianjin_main_districts.xlsx",
        sample_size=10
    )


if __name__ == "__main__":
    main()