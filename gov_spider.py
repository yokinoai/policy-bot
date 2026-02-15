import requests
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup


BASE_URL = "https://www.gov.cn"
# 直接从“政策”频道首页抓取最新政策列表
# https://www.gov.cn/zhengce/index.htm 页面中包含“最新政策”模块
TARGET_URL = "https://www.gov.cn/zhengce/index.htm"


def fetch_page(url: str) -> str:
    """
    请求网页，返回 HTML 文本。
    """
    headers = {
        # 使用常见浏览器的 User-Agent，尽量模拟真实访问
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/122.0.0.0 Safari/537.36"
        )
    }

    resp = requests.get(url, headers=headers, timeout=10)

    # 打印基础调试信息，方便看出有没有被重定向或拦截
    print(f"HTTP 状态码：{resp.status_code}")
    print(f"最终访问 URL：{resp.url}")

    # 如果网站声明了编码，会自动识别；如果没声明，就回退到 utf-8
    if resp.encoding is None or resp.encoding == "ISO-8859-1":
        resp.encoding = "utf-8"

    print(f"返回内容长度：{len(resp.text)} 字符")
    return resp.text


def parse_policies(html: str, limit: int = 10):
    """
    解析网页 HTML，提取政策标题、链接、发布日期。

    返回一个列表，每个元素是 dict：
    {"title": "...", "url": "...", "date": "YYYY-MM-DD"}
    """
    results = []

    soup = BeautifulSoup(html, "html.parser")

    # 去掉脚本和样式，减少干扰
    for tag in soup(["script", "style"]):
        tag.decompose()

    date_re = re.compile(r"\d{4}-\d{2}-\d{2}")

    # 遍历所有链接，结合其父节点文本中的日期来识别“最新政策”条目
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href:
            continue

        # 只保留疑似政策正文的链接：路径中带 /zhengce/content/ 或 ./20xx/
        if (
            "/zhengce/content/" not in href
            and not href.startswith("./20")
            and "/zhengce/content/" not in urljoin(BASE_URL, href)
        ):
            continue

        title = a.get_text(strip=True)
        if not title:
            continue

        # 在父节点或祖先节点文本中查找日期
        date_text = ""
        containers = [a.parent, getattr(a.parent, "parent", None)]

        for container in containers:
            if not container:
                continue
            text = container.get_text(" ", strip=True)
            m = date_re.search(text)
            if m:
                date_text = m.group(0)
                break

        # 如果附近找不到日期，就跳过（避免把导航等链接误判为政策）
        if not date_text:
            continue

        full_url = urljoin(BASE_URL, href)

        # 去重：同一链接只保留一次
        if any(item["url"] == full_url for item in results):
            continue

        results.append({"title": title, "url": full_url, "date": date_text})

        if len(results) >= limit:
            break

    return results[:limit]


def main():
    print(f"正在抓取：{TARGET_URL}")
    html = fetch_page(TARGET_URL)
    policies = parse_policies(html, limit=10)

    if not policies:
        print("没有解析到任何政策条目，可能页面结构有变化。")
        # 增加一点调试输出，方便我们一起看网页到底返回了什么
        print("\n==== 调试：HTML 前 500 个字符（可能包含标签）====")
        print(html[:500])
        print("==== 调试结束（如需我继续分析，请把这段内容复制给我）====")
        return

    print(f"共抓取到 {len(policies)} 条政策（仅显示前 {len(policies)} 条）：\n")

    for idx, item in enumerate(policies, start=1):
        print(f"第 {idx} 条：")
        print(f"  标题：{item['title']}")
        print(f"  链接：{item['url']}")
        print(f"  日期：{item['date']}")
        print("-" * 60)


if __name__ == "__main__":
    main()