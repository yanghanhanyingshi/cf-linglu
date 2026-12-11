"""抓取 vps789.com CF优选CNAME域名列表，测速后生成 vps789.txt / vps789-50.txt / vps789-100.txt。

修复要点（2026-12-11）：
- 表格是前端 JS 异步渲染且分页（每页 200 条），旧版只抓第一页且等待不稳；新版等行渲染完成并逐页抓全。
- 用 JS 一次提取每行第一个单元格文本，并用域名正则过滤，避免抓到表头/杂项文本。
- 抓取或测速结果异常（域名过少/测速全失败）时直接失败退出，不覆盖已有列表文件。
- 测速用流式 GET（只建连读头、不下载正文），任何 HTTP 响应都算可达，与旧版口径一致。
"""

import concurrent.futures
import os
import re
import sys
import time

import requests
import urllib3
from playwright.sync_api import sync_playwright

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

URL = "https://vps789.com/cfip/?remarks=domain"
TIMEOUT = 3
MAX_WORKERS = 50
MIN_DOMAINS = 100  # 抓到的域名少于这个数视为抓取异常，不覆盖旧文件
SUFFIX = ":443#☆灵鹿优选☆"
DOMAIN_RE = re.compile(r"^(?=.{4,253}$)([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}$")

EXTRACT_JS = """
() => {
  const rows = document.querySelectorAll('.el-table__body tbody tr, table tbody tr');
  const out = [];
  rows.forEach(tr => {
    const td = tr.querySelector('td');
    if (!td) return;
    const cell = td.querySelector('.cell') || td;
    const text = (cell.innerText || '').trim().split('\\n')[0].trim();
    if (text) out.push(text);
  });
  return out;
}
"""

TOTAL_JS = """
() => {
  const el = document.querySelector('.el-pagination__total');
  return el ? el.innerText : '';
}
"""


def test_domain(domain):
    try:
        start = time.perf_counter()
        with requests.get(
            f"https://{domain}:443",
            timeout=TIMEOUT,
            verify=False,
            allow_redirects=False,
            stream=True,
            headers={"User-Agent": "Mozilla/5.0"},
        ):
            pass
        return domain, time.perf_counter() - start
    except Exception:
        return domain, None


def clean_domains(raw_list):
    domains = []
    seen = set()
    for raw in raw_list:
        d = raw.strip().lower()
        d = re.sub(r":\d+$", "", d)  # 去掉可能带上的端口
        d = d.strip("[]")
        if d and d not in seen and DOMAIN_RE.match(d):
            seen.add(d)
            domains.append(d)
    return domains


def wait_rows(page, timeout_ms=30000):
    page.wait_for_function(
        """() => {
          const rows = document.querySelectorAll('.el-table__body tbody tr, table tbody tr');
          if (!rows.length) return false;
          const td = rows[0].querySelector('td');
          return td && td.innerText.trim().length > 0;
        }""",
        timeout=timeout_ms,
    )


def first_domain(page):
    try:
        items = page.evaluate(EXTRACT_JS)
        return items[0] if items else ""
    except Exception:
        return ""


def scrape_all_pages(page):
    all_raw = []
    page_no = 1
    while True:
        wait_rows(page)
        raw = page.evaluate(EXTRACT_JS)
        print(f"第 {page_no} 页抓到 {len(raw)} 行")
        all_raw.extend(raw)

        next_btn = page.query_selector(".el-pagination .btn-next")
        if not next_btn:
            break
        disabled = next_btn.get_attribute("disabled") is not None or (
            "disabled" in (next_btn.get_attribute("class") or "")
        )
        if disabled:
            break

        before = first_domain(page)
        next_btn.click()
        try:
            page.wait_for_function(
                "(prev) => {"
                "  const tr = document.querySelector('.el-table__body tbody tr, table tbody tr');"
                "  if (!tr) return false;"
                "  const td = tr.querySelector('td');"
                "  const t = td ? td.innerText.trim().split('\\n')[0].trim() : '';"
                "  return t && t !== prev;"
                "}",
                arg=before,
                timeout=15000,
            )
        except Exception:
            time.sleep(2)
        page_no += 1
        if page_no > 50:  # 防御：分页异常时不死循环
            break
    return all_raw


def ensure_domain_mode(page):
    """确保显示设置选中的是「优选CNAME域名」，不是「CF优选IP」。"""
    try:
        labels = page.query_selector_all("label.el-radio")
        for label in labels:
            text = label.inner_text().strip()
            if "优选CNAME域名" in text:
                if "is-checked" not in (label.get_attribute("class") or ""):
                    label.click()
                    wait_rows(page)
                    time.sleep(1)
                return
    except Exception as e:
        print(f"检查域名模式时出错（忽略，继续抓取）: {e}")


def save_list(filename, domains):
    with open(filename, "w", encoding="utf-8") as f:
        for d in domains:
            f.write(f"{d}{SUFFIX}\n")
    print(f"已保存 {len(domains)} 个到 {filename}")


def run():
    with sync_playwright() as p:
        launch_kwargs = {"headless": True}
        proxy_server = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
        if proxy_server:
            launch_kwargs["proxy"] = {"server": proxy_server}
        browser = p.chromium.launch(**launch_kwargs)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        try:
            print("正在打开页面...")
            last_err = None
            for attempt in range(1, 4):
                try:
                    page.goto(URL, wait_until="domcontentloaded", timeout=30000)
                    wait_rows(page)
                    last_err = None
                    break
                except Exception as e:
                    last_err = e
                    print(f"第 {attempt} 次打开失败: {e}")
                    time.sleep(3)
            if last_err is not None:
                raise last_err

            total_text = page.evaluate(TOTAL_JS)
            if total_text:
                print(f"页面分页信息: {total_text}")

            ensure_domain_mode(page)

            print("开始逐页抓取...")
            domains = clean_domains(scrape_all_pages(page))
            print(f"共抓取到 {len(domains)} 个域名。")
            if len(domains) < MIN_DOMAINS:
                raise RuntimeError(
                    f"只抓到 {len(domains)} 个域名（少于 {MIN_DOMAINS}），判定抓取异常，不覆盖旧文件。"
                )

            print("开始测速...")
            results = []
            with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                for domain, delay in executor.map(test_domain, domains):
                    if delay is not None:
                        results.append((domain, delay))
            results.sort(key=lambda x: x[1])
            print(f"成功测速 {len(results)} 个域名。")
            if not results:
                raise RuntimeError("测速全部失败，不覆盖旧文件。")

            save_list("vps789.txt", domains)
            save_list("vps789-50.txt", [d for d, _ in results[:50]])
            save_list("vps789-100.txt", [d for d, _ in results[:100]])
            print(f"最快 5 个: {[(d, round(t, 3)) for d, t in results[:5]]}")
        except Exception as e:
            print(f"❌ 运行失败: {e}")
            try:
                page.screenshot(path="error.png")
            except Exception:
                pass
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    try:
        run()
    except Exception:
        sys.exit(1)
