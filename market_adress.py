import pandas as pd
import requests
import time
from typing import Dict, List, Optional, Tuple
from difflib import SequenceMatcher


class DualMapMarketLocator:
    def __init__(self, gaode_key: str, baidu_key: str):
        """初始化双地图API定位器"""
        self.gaode_key = gaode_key
        self.baidu_key = baidu_key

        # 高德API
        self.gaode_url = "https://restapi.amap.com/v3/place/text"

        # 百度API
        self.baidu_url = "https://api.map.baidu.com/place/v2/search"

        # 菜市场相关关键词
        self.market_keywords = [
            "菜市场", "农贸市场", "生鲜超市", "生鲜市场",
            "综合市场", "集贸市场", "便民市场"
        ]

    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """计算两个字符串的相似度"""
        return SequenceMatcher(None, str1, str2).ratio()

    def _is_market_related(self, name: str) -> bool:
        """判断是否与菜市场相关"""
        for keyword in self.market_keywords:
            if keyword in name:
                return True
        return False

    def search_gaode(self, market_name: str, district: str, city: str = "天津市") -> List[Dict]:
        """使用高德API搜索"""
        params = {
            "key": self.gaode_key,
            "keywords": market_name,
            "city": city,
            "citylimit": "true",
            "output": "json",
            "offset": 10,
            "extensions": "all"
        }

        try:
            response = requests.get(self.gaode_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            results = []
            if data.get("status") == "1" and data.get("pois"):
                for poi in data["pois"]:
                    location = poi.get("location", "").split(",")
                    results.append({
                        "来源": "高德",
                        "名称": poi.get("name", ""),
                        "地址": poi.get("address", ""),
                        "区域": poi.get("adname", ""),
                        "经度": location[0] if len(location) > 0 else "",
                        "纬度": location[1] if len(location) > 1 else "",
                        "电话": poi.get("tel", ""),
                        "类型": poi.get("type", ""),
                        "原始数据": poi
                    })

            return results

        except Exception as e:
            print(f"  高德API错误: {str(e)}")
            return []

    def search_baidu(self, market_name: str, district: str, city: str = "天津市") -> List[Dict]:
        """使用百度API搜索"""
        params = {
            "query": market_name,
            "region": city,
            "output": "json",
            "ak": self.baidu_key,
            "page_size": 10,
            "scope": 2  # 返回详细信息
        }

        try:
            response = requests.get(self.baidu_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            results = []
            if data.get("status") == 0 and data.get("results"):
                for poi in data["results"]:
                    location = poi.get("location", {})
                    results.append({
                        "来源": "百度",
                        "名称": poi.get("name", ""),
                        "地址": poi.get("address", ""),
                        "区域": poi.get("area", ""),
                        "经度": str(location.get("lng", "")),
                        "纬度": str(location.get("lat", "")),
                        "电话": poi.get("telephone", ""),
                        "类型": poi.get("detail_info", {}).get("tag", ""),
                        "原始数据": poi
                    })

            return results

        except Exception as e:
            print(f"  百度API错误: {str(e)}")
            return []

    def _score_result(self, result: Dict, market_name: str, district: str) -> Tuple[float, str]:
        """对搜索结果进行评分"""
        score = 0.0
        reasons = []

        name = result["名称"]
        address = result["地址"]
        area = result["区域"]

        # 1. 名称相似度 (40分)
        name_similarity = self._calculate_similarity(market_name, name)
        name_score = name_similarity * 40
        score += name_score
        reasons.append(f"名称{name_similarity:.2f}")

        # 2. 区域匹配 (30分)
        if district in area:
            score += 30
            reasons.append("区域✓")

        # 3. 类型匹配 (20分)
        if self._is_market_related(name):
            score += 20
            reasons.append("类型✓")

        # 4. 地址相关性 (10分)
        if any(keyword in address for keyword in ["菜市场", "市场", "农贸"]):
            score += 10
            reasons.append("地址✓")

        return score, "|".join(reasons)

    def search_and_compare(self, market_name: str, district: str, city: str = "天津市") -> Optional[Dict]:
        """
        同时使用高德和百度搜索，并交叉验证结果
        """
        print(f"  正在使用高德API搜索...")
        gaode_results = self.search_gaode(market_name, district, city)

        time.sleep(0.1)  # 短暂延迟

        print(f"  正在使用百度API搜索...")
        baidu_results = self.search_baidu(market_name, district, city)

        # 合并所有结果
        all_results = gaode_results + baidu_results

        if not all_results:
            return None

        # 对所有结果评分
        scored_results = []
        for result in all_results:
            score, reason = self._score_result(result, market_name, district)
            scored_results.append((score, reason, result))

        # 按分数排序
        scored_results.sort(key=lambda x: x[0], reverse=True)

        # 检查是否有高分结果
        if scored_results[0][0] < 40:
            return None

        best_score, best_reason, best_result = scored_results[0]

        # 检查两个API是否有相似的结果（交叉验证）
        validation_status = "单一来源"
        if len(scored_results) > 1:
            # 检查前几个结果中是否有来自不同API的相似结果
            top_results = scored_results[:3]
            gaode_names = [r[2]["名称"] for r in top_results if r[2]["来源"] == "高德"]
            baidu_names = [r[2]["名称"] for r in top_results if r[2]["来源"] == "百度"]

            # 检查是否有相似的名称
            for g_name in gaode_names:
                for b_name in baidu_names:
                    if self._calculate_similarity(g_name, b_name) > 0.8:
                        validation_status = "双API验证✓"
                        break

        return {
            "数据来源": best_result["来源"],
            "精确名称": best_result["名称"],
            "详细地址": best_result["地址"],
            "区域": best_result["区域"],
            "经度": best_result["经度"],
            "纬度": best_result["纬度"],
            "电话": best_result["电话"],
            "类型": best_result["类型"],
            "匹配分数": f"{best_score:.1f}",
            "匹配原因": best_reason,
            "验证状态": validation_status,
            "备选结果数": len(all_results)
        }

    def search_with_strategies(self, market_name: str, district: str, city: str = "天津市") -> Optional[Dict]:
        """使用多种策略搜索"""
        # 策略1: 原名称
        result = self.search_and_compare(market_name, district, city)
        if result and float(result["匹配分数"]) >= 60:
            return result

        # 策略2: 替换为农贸市场
        if "菜市场" in market_name:
            base_name = market_name.replace("菜市场", "")
            result2 = self.search_and_compare(f"{base_name}农贸市场", district, city)
            if result2 and float(result2["匹配分数"]) >= 60:
                return result2
            # 如果策略2比策略1好，使用策略2
            if result2 and (not result or float(result2["匹配分数"]) > float(result["匹配分数"])):
                result = result2

        # 策略3: 搜索生鲜
        if "菜市场" in market_name:
            base_name = market_name.replace("菜市场", "")
            result3 = self.search_and_compare(f"{base_name}生鲜", district, city)
            if result3 and float(result3["匹配分数"]) >= 60:
                return result3
            if result3 and (not result or float(result3["匹配分数"]) > float(result["匹配分数"])):
                result = result3

        # 返回最佳结果（如果有的话）
        return result if result and float(result["匹配分数"]) >= 40 else None

    def process_file(self, input_file: str, output_file: str, delay: float = 0.3):
        """处理输入文件"""
        # 读取CSV文件
        df = pd.read_csv(input_file, encoding='utf-8')

        print(f"读取到 {len(df)} 行原始数据")

        # 清理数据
        df = df.dropna(subset=['名称'])
        df = df[df['名称'].astype(str).str.strip() != '']

        print(f"清理后剩余 {len(df)} 行数据")

        # 添加新列
        new_columns = ["数据来源", "精确名称", "详细地址", "区域", "经度", "纬度",
                       "电话", "类型", "匹配分数", "匹配原因", "验证状态",
                       "备选结果数", "查询状态"]
        for col in new_columns:
            if col not in df.columns:
                df[col] = ""

        total = len(df)
        success_count = 0
        fail_count = 0
        validated_count = 0  # 双API验证通过的数量

        print(f"\n开始处理 {total} 个菜市场...\n")

        for idx, row in df.iterrows():
            market_name = str(row["名称"]).strip()
            district = str(row["所在区"]).strip() if pd.notna(row["所在区"]) else ""

            current = success_count + fail_count + 1
            print(f"[{current}/{total}] {market_name} ({district})")

            # 搜索菜市场
            result = self.search_with_strategies(market_name, district)

            if result:
                # 更新数据
                for key, value in result.items():
                    df.at[idx, key] = value
                df.at[idx, "查询状态"] = "成功"
                success_count += 1

                if result["验证状态"] == "双API验证✓":
                    validated_count += 1

                print(f"  ✓ {result['精确名称']}")
                print(f"    {result['详细地址']}")
                print(f"    来源:{result['数据来源']} | 分数:{result['匹配分数']} | {result['验证状态']}")
            else:
                df.at[idx, "查询状态"] = "未找到"
                fail_count += 1
                print(f"  ✗ 未找到匹配结果")

            print()
            time.sleep(delay)

        # 保存结果
        df.to_excel(output_file, index=False, engine='openpyxl')

        print(f"\n{'=' * 60}")
        print(f"处理完成！")
        print(f"成功: {success_count} 个 ({success_count / total * 100:.1f}%)")
        print(f"失败: {fail_count} 个 ({fail_count / total * 100:.1f}%)")
        print(f"双API验证: {validated_count} 个 ({validated_count / total * 100:.1f}%)")
        print(f"结果已保存到: {output_file}")
        print(f"{'=' * 60}")

        return df


def main():
    # 配置参数
    GAODE_KEY = "dd68cbb1f89a85e7e069c97c56db5ec4"
    BAIDU_KEY = "dMMSKnaAKSSh7FEBsivClxQAebRF01f5"  # 请替换为你的百度API密钥
    INPUT_FILE = "market_list_2021-2025.csv"
    OUTPUT_FILE = "market_list_dual_api.xlsx"

    # 创建定位器实例
    locator = DualMapMarketLocator(GAODE_KEY, BAIDU_KEY)

    # 处理文件
    locator.process_file(INPUT_FILE, OUTPUT_FILE, delay=0.3)


if __name__ == "__main__":
    main()