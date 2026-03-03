"""
链家天津小区抓取 - 接管已有Chrome版（均价修正）
"""

import asyncio
import random
import json
import pandas as pd
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

OUTPUT = r"D:\project222\tj_lianjia_xiaoqu.csv"

DISTRICTS = {
    "和平区": "heping",
    "河东区": "hedong",
    "河西区": "hexi",
    "南开区": "nankai",
    "河北区": "hebei",
    "红桥区": "hongqiao",
}


def get_total_pages(html):
    soup = BeautifulSoup(html, "html.parser")
    page_box = soup.select_one(".house-lst-page-box")
    if page_box:
        try:
            info = json.loads(page_box.get("page-data", "{}"))
            return int(info.get("totalPage", 1))
        except Exception:
            pass
    return 1


def is_blocked(html):
    if "xiaoquListItem" in html:
        return False
    blocked_signs = ["人机验证", "访问频率", "异常请求", "贝壳信息安全"]
    return any(kw in html for kw in blocked_signs)


def parse_page(html, dist_name):
    if is_blocked(html):
        return None

    soup = BeautifulSoup(html, "html.parser")
    results = []
    items = soup.select("li.xiaoquListItem")

    for item in items:
        try:
            # 小区名称
            name_el = item.select_one(".title a")
            name = name_el.get_text(strip=True) if name_el else ""

            # ── 均价：.xiaoquListItemPrice > .totalPrice > span ──
            price = None
            price_el = item.select_one(".xiaoquListItemPrice .totalPrice span")
            if price_el:
                raw = price_el.get_text(strip=True)
                digits = "".join(filter(str.isdigit, raw))
                if digits and 3000 < int(digits) < 200000:
                    price = int(digits)

            # 均价描述（如"1月二手房参考均价"）
            price_desc = ""
            desc_el = item.select_one(".xiaoquListItemPrice .priceDesc")
            if desc_el:
                price_desc = desc_el.get_text(strip=True)

            # 在售二手房数量
            sell_count = None
            sell_el = item.select_one(".xiaoquListItemSellCount .totalSellCount span")
            if sell_el:
                raw = sell_el.get_text(strip=True)
                if raw.isdigit():
                    sell_count = int(raw)

            # 地址（区 + 商圈）
            district_el = item.select_one(".positionInfo .district")
            bizcircle_el = item.select_one(".positionInfo .bizcircle")
            district = district_el.get_text(strip=True) if district_el else ""
            bizcircle = bizcircle_el.get_text(strip=True) if bizcircle_el else ""
            addr = f"{district} {bizcircle}".strip()

            # 90天成交套数
            chengjiao_el = item.select_one(".houseInfo a[href*='chengjiao']")
            chengjiao = chengjiao_el.get_text(strip=True) if chengjiao_el else ""

            # 出租套数
            zufang_el = item.select_one(".houseInfo a[href*='zufang']")
            zufang = zufang_el.get_text(strip=True) if zufang_el else ""

            # 标签（近地铁等）
            tags = [t.get_text(strip=True) for t in item.select(".tagList span")]
            tag_str = "，".join(tags)

            # 详情链接 & housecode
            link_el = item.select_one(".title a")
            href = link_el.get("href", "") if link_el else ""
            housecode = item.get("data-housecode", "")

            if name:
                results.append({
                    "小区名称":    name,
                    "所属区":      dist_name,
                    "参考均价":    price,
                    "均价描述":    price_desc,
                    "在售二手房":  sell_count,
                    "商圈":        bizcircle,
                    "板块":        district,
                    "90天成交":    chengjiao,
                    "出租情况":    zufang,
                    "标签":        tag_str,
                    "详情链接":    href,
                    "housecode":   housecode,
                })
        except Exception:
            continue

    return results


async def safe_goto(page, url):
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(random.randint(2000, 4000))
        await page.mouse.wheel(0, random.randint(200, 500))
        await page.wait_for_timeout(random.randint(500, 1500))

        html = await page.content()

        if is_blocked(html):
            print(f"\n  ⚠️ 触发拦截，等待自动恢复...")
            for _ in range(30):
                await page.wait_for_timeout(2000)
                html = await page.content()
                if not is_blocked(html):
                    print("  ✅ 已恢复，继续...")
                    break
            else:
                input("  ⏳ 手动处理完成后按 Enter... ")
                html = await page.content()

        return html

    except Exception as e:
        print(f"  异常：{e}")
        return None


async def scrape_district(page, dist_name, dist_code):
    results = []
    base_url = f"https://tj.lianjia.com/xiaoqu/{dist_code}/"

    print(f"\n  [{dist_name}] 第1页...")
    html = await safe_goto(page, base_url)
    if not html:
        return results

    total_pages = get_total_pages(html)
    page_results = parse_page(html, dist_name)
    if page_results is None:
        print(f"  ⚠️ 被拦截，跳过{dist_name}")
        return results

    results.extend(page_results)
    print(f"  第1/{total_pages}页：{len(page_results)}条  "
          f"均价样例：{[r['参考均价'] for r in page_results[:3]]}")

    for pg in range(2, total_pages + 1):
        url = f"https://tj.lianjia.com/xiaoqu/{dist_code}/pg{pg}/"
        print(f"  [{dist_name}] 第{pg}/{total_pages}页", end=" → ")

        html = await safe_goto(page, url)
        if not html:
            print("加载失败，跳过")
            continue

        page_results = parse_page(html, dist_name)
        if page_results is None:
            print("被拦截，跳过")
            continue

        results.extend(page_results)
        has_price = sum(1 for r in page_results if r["参考均价"])
        print(f"{len(page_results)}条（有均价{has_price}条），累计{len(results)}条")

        if pg % 10 == 0:
            rest = random.randint(15, 25)
            print(f"\n  ⏸ 已抓{pg}页，休息{rest}秒...")
            await page.wait_for_timeout(rest * 1000)

    return results


async def main():
    print("=" * 55)
    print("链家天津小区抓取 - 均价修正版")
    print("=" * 55)

    input("👉 确认Chrome调试模式已启动并登录链家，按 Enter 连接... ")

    all_results = []

    async with async_playwright() as p:
        try:
            browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
            print("✅ 成功连接到Chrome")
        except Exception as e:
            print(f"❌ 连接失败：{e}")
            return

        context = browser.contexts[0]
        page = context.pages[0]

        # 验证
        print("🔄 验证连接...")
        await page.goto(
            "https://tj.lianjia.com/xiaoqu/heping/",
            wait_until="domcontentloaded",
            timeout=30000
        )
        await page.wait_for_timeout(3000)

        html = await page.content()
        test_results = parse_page(html, "和平区")

        if not test_results:
            print("⚠️ 解析失败，请检查页面")
            return

        total_pages = get_total_pages(html)
        print(f"✅ 连接正常：第1页{len(test_results)}个小区，共{total_pages}页")
        print(f"均价样例：{[r['参考均价'] for r in test_results[:5]]}")
        print(f"名称样例：{[r['小区名称'] for r in test_results[:5]]}")

        input("\n👉 确认均价有数值后按 Enter 开始全量抓取... ")

        for dist_name, dist_code in DISTRICTS.items():
            print(f"\n{'='*50}")
            print(f"📍 抓取：{dist_name}")
            print(f"{'='*50}")

            dist_results = await scrape_district(page, dist_name, dist_code)
            all_results.extend(dist_results)

            valid_price = sum(1 for r in dist_results if r["参考均价"])
            print(f"\n✅ {dist_name}完成：{len(dist_results)}个小区，"
                  f"有均价{valid_price}个（{valid_price/max(len(dist_results),1)*100:.0f}%）")

            # 中间保存
            if all_results:
                df_tmp = pd.DataFrame(all_results)
                df_tmp.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
                print(f"💾 中间保存：{len(df_tmp)}条")

            rest = random.randint(8, 15)
            print(f"⏸ 换区休息{rest}秒...")
            await page.wait_for_timeout(rest * 1000)

    # 最终保存
    if not all_results:
        print("\n❌ 未抓到任何数据")
        return

    df = pd.DataFrame(all_results)
    df = df.drop_duplicates(subset=["小区名称", "所属区"])
    df.to_csv(OUTPUT, index=False, encoding="utf-8-sig")

    print(f"\n{'='*55}")
    print(f"🎉 全部完成！共{len(df)}个小区")
    print(df["所属区"].value_counts().to_string())

    valid = df["参考均价"].notna()
    print(f"\n有均价：{valid.sum()}个（{valid.sum()/len(df)*100:.1f}%）")
    if valid.sum() > 0:
        v = df["参考均价"].dropna()
        print(f"均价范围：{int(v.min()):,} ~ {int(v.max()):,} 元/㎡")
        print(f"均价中位数：{int(v.median()):,} 元/㎡")

    print(f"\n✅ 保存至：{OUTPUT}")
    print("\n样例（前10条有均价的）：")
    cols = ["小区名称", "所属区", "参考均价", "商圈", "在售二手房", "标签"]
    sample = df[df["参考均价"].notna()].head(10)
    print(sample[cols].to_string())


if __name__ == "__main__":
    asyncio.run(main())
