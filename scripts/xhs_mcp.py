#!/usr/bin/env python3
"""xiaohongshu-mcp 本地服务客户端（替代拿不到源码的 xhsfetch 二进制）。

服务：http://127.0.0.1:18060/mcp（MCP streamable HTTP，JSON-RPC 2.0）。
只用读取类工具：check_login_status / get_login_qrcode / search_feeds /
list_feeds / get_feed_detail / get_user_profile / delete_cookies。
不做任何写操作（发布/评论/点赞/收藏一律不用），降低账号风控风险。

CLI（PoC 用）：python xhs_mcp.py <tool> ['{"arg": "value"}']
"""
import json
import sys
import urllib.request

BASE = 'http://127.0.0.1:18060/mcp'


class XhsMcp:
    def __init__(self, base=BASE, timeout=180):
        self.base = base
        self.timeout = timeout
        self.session = None
        self._id = 0

    def _post(self, payload, expect_response=True):
        headers = {'Content-Type': 'application/json',
                   'Accept': 'application/json, text/event-stream'}
        if self.session:
            headers['Mcp-Session-Id'] = self.session
        req = urllib.request.Request(self.base, data=json.dumps(payload).encode('utf-8'), headers=headers)
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            sid = resp.headers.get('Mcp-Session-Id')
            if sid:
                self.session = sid
            ctype = resp.headers.get('Content-Type', '')
            body = resp.read().decode('utf-8', 'replace')
        if not expect_response:
            return None
        if 'text/event-stream' in ctype:
            for line in body.splitlines():
                if line.startswith('data:'):
                    try:
                        data = json.loads(line[5:].strip())
                    except ValueError:
                        continue
                    if data.get('id') == payload.get('id'):
                        return data
            raise RuntimeError('MCP SSE 响应里没有对应 id 的结果')
        return json.loads(body)

    def initialize(self):
        self._id += 1
        result = self._post({'jsonrpc': '2.0', 'id': self._id, 'method': 'initialize',
                             'params': {'protocolVersion': '2025-03-26', 'capabilities': {},
                                        'clientInfo': {'name': 'pingbear', 'version': '1.0'}}})
        self._post({'jsonrpc': '2.0', 'method': 'notifications/initialized'}, expect_response=False)
        return result

    def call_text(self, tool, **arguments):
        """调工具，返回 content 里的文本列表（工具结果通常是 JSON 文本）。"""
        if not self.session:
            self.initialize()
        self._id += 1
        data = self._post({'jsonrpc': '2.0', 'id': self._id, 'method': 'tools/call',
                           'params': {'name': tool, 'arguments': arguments}})
        if 'error' in data:
            raise RuntimeError(f'MCP 错误: {data["error"]}')
        result = data.get('result') or {}
        texts = [c.get('text', '') for c in result.get('content', []) if c.get('type') == 'text']
        if result.get('isError'):
            raise RuntimeError('MCP 工具错误: ' + ' '.join(texts)[:400])
        return texts

    def call_json(self, tool, **arguments):
        """调工具并把第一个文本块解析成 JSON；解析不了就原样返回文本。"""
        texts = self.call_text(tool, **arguments)
        for text in texts:
            try:
                return json.loads(text)
            except ValueError:
                continue
        return '\n'.join(texts)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    tool = sys.argv[1]
    args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    client = XhsMcp()
    result = client.call_json(tool, **args)
    sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2) if isinstance(result, (dict, list)) else result)
    return 0


if __name__ == '__main__':
    sys.exit(main())
