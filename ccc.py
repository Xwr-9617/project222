
# -*- coding: utf-8 -*-
"""
项目核查脚本
目的：确认两个问题
  1. 菜市场步行2SFCA分析结果是否被后续分析引用/整合
  2. 三甲医院最终使用的条数（精选 vs 全部182条）
运行方式：在PyCharm中直接运行，修改下方 PROJECT_DIR 为你的实际路径
"""

import os
import glob
import pandas as pd

# ============================================================
# ⚠️ 修改这里为你的实际项目路径
PROJECT_DIR = r"D:\project222"
# ============================================================

print("=" * 60)
print("项目核查脚本")
print("=" * 60)

# ─────────────────────────────────────────────
# 一、列出项目目录下所有文件（含子目录）
# ─────────────────────────────────────────────
print("\n【1】项目目录文件列表（CSV/XLSX/PY 文件）\n")
found_files = []
for ext in ["*.csv", "*.xlsx", "*.py", "*.graphml"]:
    found_files.extend(glob.glob(os.path.join(PROJECT_DIR, "**", ext), recursive=True))

for f in sorted(found_files):
    size_kb = os.path.getsize(f) / 1024
    print(f"  {os.path.relpath(f, PROJECT_DIR):<60} {size_kb:>8.1f} KB")

# ─────────────────────────────────────────────
# 二、确认菜市场步行2SFCA结果文件状态
# ─────────────────────────────────────────────
print("\n" + "=" * 60)
print("【2】菜市场步行2SFCA 结果文件核查")
print("=" * 60)

market_files = {
    "主分析版本A（43个传统农贸）": "result_2sfca_A.csv",
    "稳健性版本B（90条全业态）": "result_2sfca_B.csv",
    "敏感性分析（8组）": "result_sensitivity.csv",
    "LISA结果": "result_lisa.csv",
    "Moran's I结果": "moran_results.csv",
}

for label, fname in market_files.items():
    matches = glob.glob(os.path.join(PROJECT_DIR, "**", fname), recursive=True)
    if matches:
        for m in matches:
            try:
                df = pd.read_csv(m, encoding="utf-8-sig")
                print(f"\n  ✅ {label}")
                print(f"     路径: {os.path.relpath(m, PROJECT_DIR)}")
                print(f"     行数: {len(df)}  列: {list(df.columns)}")
                print(df.head(3).to_string(index=False))
            except Exception as e:
                print(f"\n  ⚠️  {label} 读取失败: {e}")
    else:
        print(f"\n  ❌ 未找到: {label}（{fname}）")

# ─────────────────────────────────────────────
# 三、公交2SFCA结果文件 —— 查看列名，确认是否包含菜市场
# ─────────────────────────────────────────────
print("\n" + "=" * 60)
print("【3】公交2SFCA结果核查（transit_2sfca_results.csv）")
print("=" * 60)

transit_files = glob.glob(os.path.join(PROJECT_DIR, "**", "transit_2sfca_results.csv"), recursive=True)
if transit_files:
    for tf in transit_files:
        try:
            df = pd.read_csv(tf, encoding="utf-8-sig")
            print(f"\n  路径: {os.path.relpath(tf, PROJECT_DIR)}")
            print(f"  行数: {len(df)}  列: {list(df.columns)}")
            print("\n  前5行预览：")
            print(df.head(5).to_string(index=False))
        except Exception as e:
            print(f"  读取失败: {e}")
else:
    print("  ❌ 未找到 transit_2sfca_results.csv")

# ─────────────────────────────────────────────
# 四、三甲医院POI文件核查
# ─────────────────────────────────────────────
print("\n" + "=" * 60)
print("【4】三甲医院POI文件核查")
print("=" * 60)

hospital_candidates = [
    "poi_sanjia_final.csv",
    "poi_hospital_clean.csv",
    "poi_sanjia_clean.csv",
    "poi_sanjia.csv",
]

for fname in hospital_candidates:
    matches = glob.glob(os.path.join(PROJECT_DIR, "**", fname), recursive=True)
    if matches:
        for m in matches:
            try:
                df = pd.read_csv(m, encoding="utf-8-sig")
                print(f"\n  ✅ {fname}")
                print(f"     路径: {os.path.relpath(m, PROJECT_DIR)}")
                print(f"     行数: {len(df)}  列: {list(df.columns)}")
                # 如果有名称列，打印前几行
                name_cols = [c for c in df.columns if "name" in c.lower() or "名称" in c or "名" in c]
                if name_cols:
                    print(f"\n  名称预览（{name_cols[0]}）：")
                    for v in df[name_cols[0]].head(10):
                        print(f"    {v}")
            except Exception as e:
                print(f"\n  ⚠️  {fname} 读取失败: {e}")
    else:
        print(f"\n  ❌ 未找到: {fname}")

# ─────────────────────────────────────────────
# 五、检查脚本中是否有对菜市场步行结果的引用
# ─────────────────────────────────────────────
print("\n" + "=" * 60)
print("【5】脚本文件中对菜市场步行结果的引用检查")
print("=" * 60)

keywords = ["result_2sfca_A", "result_2sfca_B", "result_sensitivity", "result_lisa"]
py_files = glob.glob(os.path.join(PROJECT_DIR, "**", "*.py"), recursive=True)

for kw in keywords:
    print(f"\n  关键词: {kw}")
    found_any = False
    for pf in py_files:
        try:
            with open(pf, encoding="utf-8", errors="ignore") as f:
                content = f.read()
            if kw in content:
                lines = [(i+1, l.strip()) for i, l in enumerate(content.splitlines()) if kw in l]
                print(f"    📄 {os.path.relpath(pf, PROJECT_DIR)}")
                for lineno, line in lines[:3]:
                    print(f"       行{lineno}: {line}")
                found_any = True
        except Exception:
            pass
    if not found_any:
        print(f"    （无脚本引用此文件）")

print("\n" + "=" * 60)
print("核查完成")
print("=" * 60)