# 项目流程核对版

本文档用于对照两类信息来源：

- `D:\project222` 下的实际代码与输出文件
- `工作小结.docx` 中的完整工作记录及后续总结层

目标不是把这个仓库包装成一条完全整洁的流水线，而是尽量明确：

- 这个项目到底在做什么
- 哪些流程更可信
- 哪些脚本属于主流程
- 哪些脚本属于历史版本、实验稿或检查脚本
- 应该如何阅读 `docx`，而不是只信其中某一段

## 1. 这个项目是什么

这是一个研究型工作台，不是常规的软件应用项目。

核心主题：

- 天津主城六区老年人公共服务可达性与房价 / SES 的空间错位

研究区域：

- 天津中心六区
- 和平
- 河东
- 河西
- 南开
- 河北
- 红桥

核心需求群体：

- 65 岁及以上人口

设施类型：

- 基层医疗
- 三甲医院
- 公园
- 菜市场

核心方法：

- 2SFCA
- Spearman 相关
- 双变量 LISA
- Moran's I
- 公交可达性扩展
- 可达性沙漠机制诊断

## 2. 一个重要现实

这个仓库混合了多个研究阶段的成果。

更准确的理解方式是：

1. 早期菜市场专题线
2. 扩展到多设施的步行分析线
3. 老年加权重跑与公交扩展线
4. 机制解释与论文产出线

不要把整个仓库理解成一条单一、干净、统一的端到端流程。

## 3. 如何阅读 Docx

这份 `docx` 不是单层文档，后半部分也很重要，但不能都用同一种方式理解。

### 3.1 第 1-292 行：按时间推进的工作日志

这部分就是前 12 段编号工作小结。

最适合用于：

- 看前中期的真实时间线
- 看菜市场分支是如何逐步形成的
- 看关键数据文件在什么阶段出现
- 看具体问题是怎样一步步暴露和修复的

局限：

- 不能完整代表整个项目当前的最终状态

### 3.2 第 294-402 行：过渡期交接文档

这一段主要反映的是“前 12 段工作日志整理完成后的项目状态”。

最适合用于：

- 理解那个过渡时点项目做到了哪里
- 看当时还有哪些步骤仍被视为待完成

局限：

- 它低估了后续已经完成的分支工作

### 3.3 第 403-687 行：后期项目总结

这一段已经超出了前 12 段工作日志，纳入了更后期的工作。

最适合用于：

- 识别步行、公交、机制解释这些后期分支确实已经进入项目
- 理解论文层面的整体叙事框架

局限：

- 里面有些脚本名是概念化命名，不是仓库里的真实文件名
- 有些参数表述与当前代码不完全一致

### 3.4 第 688-849 行：Research OS / 当前状态总结

这一段最能反映项目当前后期状态。

最适合用于：

- 判断当前已经产出的结果与结论
- 判断公交、可达性沙漠诊断、老龄化相关分析、区级统计是否已完成
- 判断项目已经进入论文整合阶段

局限：

- 里面的“脚本系统图”更像概念模块图，不是当前 repo 的逐文件映射

### 3.5 实际核对时的优先级

当 `docx` 与代码不完全一致时，建议按下面的顺序判断：

1. 仓库里已经存在的输出文件与当前代码
2. 前 12 段工作日志，用于还原前中期真实过程
3. 后期项目总结与 Research OS，用于判断当前后期状态，但要先和 repo 互相印证
4. 过渡期交接文档，用作历史背景补充

简化成一句话就是：

- 不能只看前 12 段
- 也不能把后面每一句总结都当成字面真相
- 必须把整份 `docx` 分层阅读

## 4. 综合核对后的当前状态结论

在把整份 `docx` 而不是只看前 12 段一起纳入后，当前最合理的结论是：

- 数据准备已经完成
- 菜市场专题线已经完成
- 多设施步行分析线在 repo 中已经基本完成
- 老年加权重跑线已经存在且大体完成
- 公交分析线已经完成
- 机制解释线已经完成
- 目前剩余工作主要是论文整合、图表整理和写作

这个判断比“过渡期交接文档”更接近当前状态，也更符合后期总结和仓库现有输出。

## 5. 已核对的主流程

### 5.1 数据准备链

这是最可信的前期数据准备主链：

1. `tianchong_xiaoqu_location.py`
   输出：
   - `xiaoqu_unmatched_geocoded.csv`
   - `xiaoqu_final.csv`

2. `xiaoqu_street2.py`
   输出：
   - `xiaoqu_with_street.csv`
   - `xiaoqu_with_street_tmp.csv`

3. `street_clean_with_xiaoqu.py`
   输出：
   - `xiaoqu_final_v2.csv`

4. `street_with_coords.py`
   输出：
   - `street_with_coords.csv`

5. `hospital_clean.py`
   输出：
   - `poi_clinic_clean.csv`
   - `poi_hospital_clean.csv`
   - `poi_park_clean.csv`

6. 菜市场重建链：
   - `market_adress.py`
   - `filter_main_districts.py`
   - `validate_filtering.py`
   - `market_final.py`

   最终可信的菜市场输入：
   - `final_market_A.csv`
   - `final_market_B.csv`

### 5.2 菜市场专题线

这是一个真实存在、且相对闭环的独立分析分支。

1. `2sfca_3.py`
   输出：
   - `result_2sfca_A.csv`

2. `2sfca_4.py`
   输出：
   - `result_2sfca_B.csv`

3. `sensitivity.py`
   输出：
   - `result_sensitivity.csv`
   - `sensitivity_summary.csv`
   - `sensitivity_district_A.csv`
   - `sensitivity_district_B.csv`

4. `moran_results.py`
   输出：
   - `moran_results.csv`

5. `street_lisa.py`
   输出：
   - `result_lisa.csv`

这条线很重要，因为工作日志明确表明：菜市场可达性是最早被完整做深的一条主分析支线。

### 5.3 多设施步行分析线

这是在菜市场之外扩展出来的多设施步行分析分支。

需要特别说明：

- 过渡期交接文档里还把这条线的一部分写成“待完成”
- 但后期总结、Research OS、现有脚本和现有输出共同表明，这条线在仓库中已经基本完成

1. `run_2sfca_3facilities.py`
   预期输出：
   - `result_2sfca_clinic.csv`
   - `result_2sfca_hospital.csv`
   - `result_2sfca_park.csv`

2. 菜市场结果来自菜市场专题线：
   - 合并主表时使用 `result_2sfca_B.csv`

3. `merge_main_tables.py`
   输出：
   - `street_analysis_main.csv`
   - `xiaoqu_analysis_main.csv`

4. `spearman_analysis.py`
   输出：
   - `spearman_street.csv`
   - `spearman_permutation.csv`
   - `spearman_xiaoqu.csv`

5. `bivariate_lisa.py`
   输出：
   - `bivariate_lisa_results.csv`
   - `bivariate_lisa_summary.csv`
   - `bivariate_lisa_global.csv`

6. `make_summary_table.py`
   输出：
   - `table1_spearman_moranI.csv`
   - `table2_bivariate_lisa_summary.csv`
   - `table3_key_streets.csv`

7. `make_maps.py`
   输出：
   - `map_interactive.html`
   - `map_static_accessibility.png`
   - 其他步行分析图件

### 5.4 老年加权步行重跑线

这是后期加入的老年人口加权重跑分支。

1. `run_2sfca_elder.py`
   输出：
   - `result_2sfca_clinic_elder.csv`
   - `result_2sfca_hospital_elder.csv`
   - `result_2sfca_park_elder.csv`
   - `result_2sfca_market_elder.csv`
   - `street_analysis_elder.csv`

2. `bivariate_lisa_elder.py`
   输出：
   - `bivariate_lisa_elder_global.csv`
   - `bivariate_lisa_elder_results.csv`
   - `table2_bivariate_lisa_summary_elder.csv`
   - `table3_key_streets_elder.csv`

3. `make_maps_elder_final.py`
   输出：
   - `map_interactive_elder.html`
   - `map_static_accessibility_elder.png`
   - `map_static_lisa_elder.png`
   - `map_static_lisa_park_elder.png`

### 5.5 公交可达性与机制解释线

这是后期的公交分析与机制解释分支。

需要特别说明：

- 这条线不是“未来计划”
- 后期 `docx` 总结和仓库现有输出都表明，它已经属于当前已完成的分析阶段

1. `transit_2sfca.py`
   输出：
   - `transit_2sfca_results.csv`
   - 根目录下的 `cache_*_step1.json` / `cache_*_step2.json` 等缓存文件

2. `transit_analysis.py`
   输出：
   - `transit_analysis_merged.csv`

3. `transit_lisa.py`
   输出：
   - `transit_lisa_results.csv`

4. `make_transit_maps.py`
   输出：
   - `map_transit_interactive.html`
   - `map_transit_lisa_compare.png`
   - 其他公交分析图件

5. 机制解释与补充分析脚本：
   - `accessibility_desert_diagnosis.py`
   - `aging_accessibility_correlation.py`
   - `district_accessibility_stats.py`
   - `amap_transit_supply.py`
   - `osm_transit_supply.py`

## 6. 脚本分类

### 6.1 主流程脚本

这些脚本最值得保留在可信项目地图里：

- `tianchong_xiaoqu_location.py`
- `xiaoqu_street2.py`
- `street_clean_with_xiaoqu.py`
- `street_with_coords.py`
- `hospital_clean.py`
- `market_final.py`
- `2sfca_3.py`
- `2sfca_4.py`
- `sensitivity.py`
- `moran_results.py`
- `street_lisa.py`
- `run_2sfca_3facilities.py`
- `merge_main_tables.py`
- `spearman_analysis.py`
- `bivariate_lisa.py`
- `make_summary_table.py`
- `make_maps.py`
- `run_2sfca_elder.py`
- `bivariate_lisa_elder.py`
- `make_maps_elder_final.py`
- `transit_2sfca.py`
- `transit_analysis.py`
- `transit_lisa.py`
- `make_transit_maps.py`
- `accessibility_desert_diagnosis.py`
- `aging_accessibility_correlation.py`
- `district_accessibility_stats.py`
- `amap_transit_supply.py`

### 6.2 一次性准备 / 人工整理型脚本

- `market_adress.py`
- `filter_main_districts.py`
- `validate_filtering.py`
- `poi_sanjia_final_v2.py`
- `poi_sanjia_final_v3.py`

这些脚本是有用的，但更偏数据整理而不是稳定复现链路。

### 6.3 历史版本 / 实验稿

这些更像较早版本、替代实现或部分被替换的脚本：

- `2sfca.py`
- `2sfca_1.py`
- `2sfca_2.py`
- `bivariate_lisa_elder_2.py`
- `hospital_clean2.py`
- `market_v2.py`
- `make_maps_elder.py`
- `sanjia_2sfca_final_v1_0305.py`
- `transit_heping.py`
- `osm1.py`
- `osm2.py`
- `osm3.py`
- `osm4.py`
- `osm5.py`
- `osmnx_1_bus.py`
- `park_2sfca_1000.py`

### 6.4 检查 / 调试 / 临时脚本

下面这些基本都应该视为辅助脚本，而不是正式主流程：

- 所有以 `check` 开头的文件
- 所有以 `test` 开头的文件
- 所有以 `debug` 开头的文件
- `bug.py`
- `ccc.py`
- `new_0301_check.py`
- `1500m_blank.py`

## 7. 必须记住的几个不一致点

### 7.1 仓库里并不存在一套完全统一的参数口径

不同脚本和不同总结中同时出现过：

- `875m`
- `1000m`
- `1200m`
- `1500m`
- 二元阈值
- 高斯衰减

因此不能把整个仓库描述成“全程都采用同一套固定参数”。

### 7.2 老年加权重跑线中的菜市场输入口径可能仍是旧版

工作日志和后期总结都强烈支持：

- `final_market_A.csv`
- `final_market_B.csv`

才是最终可信的菜市场输入。

但 `run_2sfca_elder.py` 看起来仍然读取：

- `poi_market.csv`

这意味着老年加权重跑线里的菜市场部分，除非手动修正，否则不一定完全遵循最终菜市场定义。

### 7.3 Docx 后半部分很多脚本名是“概念模块名”，不是仓库真实文件名

例如：

- `get_districts.py`
- `get_pois.py`
- `calculate_accessibility_elder.py`

这些不能直接当成当前 repo 真实入口。

更准确的理解是：

- 它们描述的是逻辑模块
- 需要再映射回仓库里的实际脚本

### 7.4 这份 Docx 不是“两层”，而是“四层”

它包含：

- 按时间推进的工作日志
- 过渡期交接文档
- 后期项目总结
- Research OS 风格的当前状态总结

正确做法是分层阅读，而不是挑一块全文照单全收。

### 7.5 后期总结确实反映了后续直到当前的工作，但不能逐字照搬

后期部分有价值，因为它确实记录了后续已经完成的工作，例如：

- 公交可达性
- 可达性沙漠诊断
- 老龄化相关分析
- 区级统计
- 论文整合阶段判断

但它常常会用概念化模块名和更整齐的叙述方式来包装，所以必须先回映到当前 repo 文件后再使用。

## 8. 推荐复现顺序

### 8.1 基于当前清洗数据的快速复现顺序

如果目标是尽快复现当前主要结果，而不是从最原始数据重建，建议按这个顺序：

1. `run_2sfca_3facilities.py`
2. `2sfca_3.py`
3. `2sfca_4.py`
4. `merge_main_tables.py`
5. `spearman_analysis.py`
6. `bivariate_lisa.py`
7. `make_summary_table.py`
8. `make_maps.py`
9. `run_2sfca_elder.py`
10. `bivariate_lisa_elder.py`
11. `make_maps_elder_final.py`
12. `transit_2sfca.py`
13. `transit_analysis.py`
14. `transit_lisa.py`
15. `make_transit_maps.py`
16. `accessibility_desert_diagnosis.py`
17. `aging_accessibility_correlation.py`
18. `district_accessibility_stats.py`
19. `amap_transit_supply.py`

### 8.2 从更早数据准备阶段开始重建

如果目标是从更早的数据准备阶段开始恢复全流程，可以按这个顺序：

1. `tianchong_xiaoqu_location.py`
2. `xiaoqu_street2.py`
3. `street_clean_with_xiaoqu.py`
4. `street_with_coords.py`
5. `hospital_clean.py`
6. `market_adress.py`
7. `filter_main_districts.py`
8. `validate_filtering.py`
9. `market_final.py`
10. 然后再接上前面的快速复现顺序

## 9. 最终结论

对这个仓库最准确的描述是：

- 一个真实研究过程中不断迭代的工作台
- 先完成菜市场专题线
- 再扩展到四类设施步行分析
- 随后加入老年加权重跑、公交分析和机制诊断
- 目前已经进入论文整合与结果归并阶段

它不应该被理解为一个已经高度工程化的单体软件系统。

当前最准确的阶段标签是：

- 论文整合 / 结果归并阶段

这个判断更接近 `docx` 后半部分与仓库现状的共同结论，而不是停留在前中期状态。

## 10. 下一步最值得做的清理

如果后续要继续维护这个仓库，最值得做的清理是：

1. 新建一份统一的 `README.md`
2. 将脚本按功能拆到目录中：
   - `prep`
   - `walking`
   - `transit`
   - `plots`
   - `checks`
   - `archive`
3. 明确唯一权威的菜市场输入文件
4. 明确唯一权威的步行参数口径
5. 明确唯一权威的老年加权重跑入口
