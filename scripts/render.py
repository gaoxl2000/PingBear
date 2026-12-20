#!/usr/bin/env python3
"""把任意 URL 的渲染后 DOM 落盘（替代 xhsfetch 的 dom 模式，供 ByteDance Seed 等 SPA 页面用）。

用法: python render.py <url> <out_base> [cookies_json]
写 <out_base>.html。用 Playwright 驱动本机已装 Chrome（channel='chrome'，headless），无需另下浏览器。
可选第三参数：小红书登录态 cookies.json（MCP 登录工具保存），注入后可抓关注流/收藏等登录页。
"""
import json
import sys
from pathlib import Path


def load_cookies(path):
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    entries = raw.get('cookies') if isinstance(raw, dict) else raw
    cookies = []
    for c in entries or []:
        item = {'name': c['name'], 'value': c['value'],
                'domain': c.get('domain') or '', 'path': c.get('path') or '/'}
        if c.get('expires') and c['expires'] > 0:
            item['expires'] = c['expires']
        if c.get('httpOnly'):
            item['httpOnly'] = True
        if c.get('secure'):
            item['secure'] = True
        cookies.append(item)
    return cookies


def main():
    if len(sys.argv) < 3:
        print('usage: python render.py <url> <out_base> [cookies_json]', file=sys.stderr)
        return 2
    url, base = sys.argv[1], Path(sys.argv[2])
    cookies_file = sys.argv[3] if len(sys.argv) > 3 else None
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='chrome', headless=True)
        try:
            context = browser.new_context()
            if cookies_file and Path(cookies_file).exists():
                cookies = load_cookies(cookies_file)
                if cookies:
                    context.add_cookies(cookies)
            page = context.new_page()
            page.goto(url, wait_until='domcontentloaded', timeout=60000)
            try:
                page.wait_for_load_state('networkidle', timeout=15000)
            except Exception:
                pass  # networkidle 超时也取已渲染的 DOM，SPA 常带长连接
            html = page.content()
        finally:
            browser.close()
    base.parent.mkdir(parents=True, exist_ok=True)
    Path(str(base) + '.html').write_text(html, encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
