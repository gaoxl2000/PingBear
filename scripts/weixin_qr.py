#!/usr/bin/env python3
"""把微信绑定二维码渲染成 PNG（跨平台替代 weixin_qr.swift 的 CoreImage 版）。

用法: python weixin_qr.py <qr.json> <out.png>
与原 swift 版契约一致：读 qr.json 的 qrcode_img_content，纠错级别 M，放大 8 倍。
"""
import json
import sys
from pathlib import Path


def main():
    if len(sys.argv) < 3:
        print('usage: python weixin_qr.py <qr.json> <out.png>', file=sys.stderr)
        return 2
    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    content = data['qrcode_img_content']
    import qrcode
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=4)
    qr.add_data(content)
    qr.make(fit=True)
    img = qr.make_image(fill_color='black', back_color='white')
    img.save(sys.argv[2])
    return 0


if __name__ == '__main__':
    sys.exit(main())
