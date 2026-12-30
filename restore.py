#!/usr/bin/env python3
"""将本目录的 index.html 和 slides/ 还原成单文件公开版复习册。"""

import argparse
import base64
import hashlib
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent
EXPECTED = "885f239c7a40f7b383077fd0acacd98052f8130f7ceb891126cfa61f16acf9a5"
IMAGE = re.compile(rb'src="(slides/[0-9]{2}/[0-9]{3}\.(jpg|png|svg))"')
MIME = {b"jpg": b"jpeg", b"png": b"png", b"svg": b"svg+xml"}


def restore(output=None):
    html = (ROOT / "index.html").read_bytes()
    digest = hashlib.sha256()

    def emit(data):
        digest.update(data)
        if output is not None:
            output.write(data)

    count = pos = 0
    for match in IMAGE.finditer(html):
        emit(html[pos:match.start()])
        emit(b'src="data:image/' + MIME[match[2]] + b';base64,')
        with (ROOT / match[1].decode("ascii")).open("rb") as image:
            # 非末尾块的长度为 3 的倍数，避免在 Base64 中间插入填充符。
            for chunk in iter(lambda: image.read(3 * 65536), b""):
                emit(base64.b64encode(chunk))
        emit(b'"')
        pos = match.end()
        count += 1
    emit(html[pos:])
    actual = digest.hexdigest()
    if count != 1426 or actual != EXPECTED:
        raise ValueError(f"复习册与公开版校验值不符。匹配到 {count} 张图片，SHA-256 为 {actual}")
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="仅校验，不创建文件")
    args = parser.parse_args()
    if args.check:
        digest = restore()
    else:
        target = ROOT / "review.html"
        output = target.open("xb")
        try:
            with output:
                digest = restore(output)
        except BaseException:
            target.unlink()
            raise
        print(f"已还原至 {target}")
    print(f"校验通过，SHA-256 为 {digest}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"操作失败，{error}")
