#!/usr/bin/env python3
"""本地 OCR：把论文截图里的文字取出来（RapidOCR/onnxruntime，离线、不调云服务）。

用法: python ocr.py <图片> [语言,逗号分隔]
与 macOS Vision 版 ocr.swift 的命令行契约一致（图片、语言 → stdout 文本）。
RapidOCR 默认模型即中英混排，languages 参数仅为兼容保留。
"""
import sys


def main():
    if len(sys.argv) < 2:
        print('usage: python ocr.py <image> [languages]', file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding='utf-8')
    from rapidocr_onnxruntime import RapidOCR
    engine = RapidOCR()
    result, _ = engine(sys.argv[1])
    lines = [item[1] for item in (result or [])]
    print('\n'.join(lines))
    return 0


if __name__ == '__main__':
    sys.exit(main())
