#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
monitor_gov.py

功能：
1. 抓取中国政府网“最新政策”页面：https://www.gov.cn/zhengce/zuixin.htm
2. 读取本地历史记录文件，识别“新发布的政策”（避免重复通知）
3. 对于新政策，使用飞书机器人 Webhook 发送通知消息

使用说明：
- 运行前，请先将下面的 WEBHOOK_URL 替换为你自己的飞书机器人地址
- 脚本会在当前目录读写 history.txt，用于记录已经通知过的政策链接
"""

import os
import sys
import re
from typing import List, Dict, Set
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


# =========================
# 配置区域（请按需修改）
# =========================

# 飞书机器人 Webhook 地址
# 优先从环境变量 FEISHU_WEBHOOK_URL 读取（用于 GitHub Actions 等，避免泄露）
# 若未设置环境变量，则使用下面这行作为本地运行时的默认值（请替换为你自己的地址）
def _get_webhook_url() -> str:
    url = os.environ.get(
        "FEISHU_WEBHOOK_URL",
        "https://open.feishu.cn/open-apis/bot/v2/hook/你的webhook编号",  # 仅本地运行时用到，可改成你的地址
    )
    if not url.strip() or "你的webhook" in url:
        print(
            "[错误] 未配置飞书 Webhook。请在 GitHub 仓库 Settings → Secrets 里添加 FEISHU_WEBHOOK_URL，"
            "或本地运行时在代码里填写真实 Webhook 地址。",
            file=sys.stderr,
        )
        sys.exit(1)
    return url


WEBHOOK_URL: str = _get_webhook_url()

# 历史记录文件名（用于去重）
HISTORY_FILE: str = "history.txt"

# 基础域名 & 目标页面地址：中国政府网 - “政策”频道首页（其中包含“最新政策”模块）
BASE_URL: str = "https://www.gov.cn"
TARGET_URL: str = "https://www.gov.cn/zhengce/index.htm"

# 请求头，伪装为 Chrome 浏览器，防止被简单反爬
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    )
}


def ensure_history_file(path: str) -> None:
    """
    确保历史记录文件存在。
    - 如果文件不存在，则创建一个空文件。
    """
    if not os.path.exists(path):
        # 以追加模式打开，若文件不存在会自动创建，然后立刻关闭
        open(path, "a", encoding="utf-8").close()


def load_history(path: str) -> Set[str]:
    """
    从历史记录文件中读取已经通知过的政策链接，返回一个集合用于快速去重。

    :param path: 历史记录文件路径
    :return: 已通知链接的集合
    """
    ensure_history_file(path)

    history_urls: Set[str] = set()
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                url = line.strip()
                if url:
                    history_urls.add(url)
    except Exception as e:
        # 读取异常时，仅打印日志，不中断程序
        print(f"[错误] 读取历史记录文件失败：{e}", file=sys.stderr)

    return history_urls


def append_history(path: str, urls: List[str]) -> None:
    """
    将新抓取到的政策链接追加写入历史记录文件。

    :param path: 历史记录文件路径
    :param urls: 需要追加的链接列表
    """
    if not urls:
        return

    try:
        with open(path, "a", encoding="utf-8") as f:
            for url in urls:
                f.write(url + "\n")
    except Exception as e:
        print(f"[错误] 写入历史记录文件失败：{e}", file=sys.stderr)


def normalize_url(href: str) -> str:
    """
    将相对链接转换为完整的 https://www.gov.cn/... 形式。

    规则：
    - 若 href 以 http 开头，认为已经是绝对链接，直接返回
    - 若 href 以 / 开头，则补全为 https://www.gov.cn + href
    - 其他情况，则补全为 https://www.gov.cn/ + href 去掉前导的 ./ 等
    """
    if not href:
        return ""

    href = href.strip()
    if href.startswith("http://") or href.startswith("https://"):
        return href

    base = "https://www.gov.cn"
    if href.startswith("/"):
        return base + href

    # 去掉前导的 ./ 等
    href = href.lstrip("./")
    return f"{base}/{href}"


def fetch_policies(url: str, limit: int = 10) -> List[Dict[str, str]]:
    """
    抓取“中国政府网 - 政策频道首页”，解析出“最新政策”列表。

    解析策略（参考你之前跑通的 gov_spider.py）：
    - 遍历页面中的所有 a 标签
    - 只保留疑似政策正文的链接：路径中带 /zhengce/content/ 或 以 ./20xx/ 开头
    - 在链接附近（父节点 / 祖先节点）文本中用正则提取发布日期（YYYY-MM-DD）
    - 返回包含 title, url, date 的字典列表

    :param url: 目标页面 URL
    :param limit: 最多返回多少条政策（默认 10 条）
    :return: 每条政策构成一个 dict，包含 title, url, date 三个字段
    """
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
    except Exception as e:
        print(f"[错误] 请求页面失败：{e}", file=sys.stderr)
        return []

    # 打印基础调试信息，方便看出有没有被重定向或拦截
    print(f"[调试] HTTP 状态码：{resp.status_code}")
    print(f"[调试] 最终访问 URL：{resp.url}")

    if resp.status_code != 200:
        print(f"[错误] 请求失败，状态码：{resp.status_code}", file=sys.stderr)
        return []

    # 如果网站声明了编码，会自动识别；如果没声明，就回退到 utf-8
    if resp.encoding is None or resp.encoding == "ISO-8859-1":
        resp.encoding = "utf-8"

    html = resp.text
    print(f"[调试] 返回内容长度：{len(html)} 字符")

    soup = BeautifulSoup(html, "html.parser")

    # 去掉脚本和样式，减少干扰
    for tag in soup(["script", "style"]):
        tag.decompose()

    policies: List[Dict[str, str]] = []

    # 用正则匹配日期（如 2024-01-02）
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
        if any(item["url"] == full_url for item in policies):
            continue

        policies.append({"title": title, "url": full_url, "date": date_text})

        if len(policies) >= limit:
            break

    return policies


def send_feishu_notification(policy: Dict[str, str]) -> bool:
    """
    向飞书机器人发送通知消息。

    安全要求：
    - 消息内容中必须包含“通知”二字，否则发不出去（题目要求）

    消息内容包含：
    - 标题
    - 日期
    - 链接

    :param policy: 包含 title, url, date 的字典
    :return: 发送是否成功（根据 HTTP 状态码 200 简单判断）
    """
    title = policy.get("title", "")
    url = policy.get("url", "")
    date = policy.get("date", "")

    # 构造文本内容，注意包含“通知”
    text_content = (
        "【通知】检测到一条新的政策发布：\n"
        f"标题：{title}\n"
        f"日期：{date}\n"
        f"链接：{url}"
    )

    payload = {
        "msg_type": "text",
        "content": {
            "text": text_content
        }
    }

    try:
        resp = requests.post(WEBHOOK_URL, json=payload, timeout=10)
    except Exception as e:
        print(f"[错误] 发送飞书通知失败（网络异常）：{e}", file=sys.stderr)
        return False

    if resp.status_code != 200:
        print(f"[错误] 发送飞书通知失败，状态码：{resp.status_code}，响应：{resp.text}", file=sys.stderr)
        return False

    print(f"[信息] 飞书通知发送成功：{title}")
    return True


def main() -> None:
    """
    主流程：
    1. 读取历史记录（history.txt），得到已通知过的链接集合
    2. 抓取最新政策列表
    3. 针对每一条政策，若链接不在历史集合中，则认为是“新政策”
       - 按顺序执行：发送飞书通知 -> 将链接写入 history.txt -> 打印日志
    """
    print("[信息] 开始执行中国政府网最新政策监控脚本...")

    # 1. 读取历史记录
    history_urls = load_history(HISTORY_FILE)
    print(f"[信息] 已有历史记录数量：{len(history_urls)}")

    # 2. 抓取最新政策列表
    policies = fetch_policies(TARGET_URL)
    print(f"[信息] 本次抓取到的政策数量：{len(policies)}")

    if not policies:
        print("[警告] 未获取到任何政策，可能是页面结构变化或网络问题。")
        return

    # 用于收集本次新发现的政策链接，最终一次性写入 history.txt
    new_urls_to_save: List[str] = []

    # 3. 遍历政策，判断是否为新政策
    for policy in policies:
        url = policy.get("url", "")
        title = policy.get("title", "")

        if not url:
            continue

        if url in history_urls:
            # 已经记录过的，跳过
            print(f"[跳过] 已存在的政策：{title} | {url}")
            continue

        # 走到这里说明是“新政策”
        print(f"[发现新政策] {title} | {url}")

        # 发送飞书通知
        success = send_feishu_notification(policy)

        # 按题目要求的顺序：发送 -> 写入历史 -> 打印日志
        # 这里无论 success 与否，都将链接记录到历史中，以避免无限重试
        history_urls.add(url)
        new_urls_to_save.append(url)

        if success:
            print(f"[记录] 已通知并记录新政策：{title}")
        else:
            print(f"[记录] 通知失败但仍记录链接，避免重复：{title}")

    # 将本次新发现的链接追加写入历史文件
    if not new_urls_to_save:
        # 如果本次没有任何新链接，给出明确提示
        print("[信息] 没有发现新政策。")
    else:
        append_history(HISTORY_FILE, new_urls_to_save)
        print(f"[信息] 本次新增 {len(new_urls_to_save)} 条政策记录到历史文件。")

    print("[信息] 脚本执行完毕。")


if __name__ == "__main__":
    main()

