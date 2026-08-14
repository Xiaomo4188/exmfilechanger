"""基础测试 - 不依赖大文件,只验证导入和 dispatch。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

print("== EXM FILE CHANGER 基础测试 ==")

# 1. 导入所有 converter
from converters import (
    dispatcher, image_converter, text_converter, document_converter,
    spreadsheet_converter, presentation_converter, pdf_converter,
    audio_converter, video_converter, zip_converter,
)
print("✓ 全部 converter 导入成功")

# 2. dispatcher 应该能识别
test_files = [
    "test.png", "test.jpg", "test.tif", "test.cr2", "test.dng",
    "test.txt", "test.md", "test.html", "test.json", "test.csv", "test.epub",
    "test.docx", "test.odt", "test.rtf",
    "test.xlsx", "test.xls", "test.ods",
    "test.pptx", "test.odp",
    "test.pdf",
    "test.mp3", "test.wav", "test.flac",
    "test.mp4", "test.mkv", "test.mov",
    "no_ext_file",
]
for f in test_files:
    p = Path(f)
    kind = dispatcher.detect_kind(p)
    outs = dispatcher.list_outputs(p)
    print(f"  {f:20s} -> kind={kind:14s} outs={','.join(outs[:6])}")

# 3. 测试基础转换 - txt <-> md
import tempfile
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "hello.txt"
    src.write_text("# 你好\n这是一个测试。\n\n第二段。", encoding="utf-8")
    dst = td / "hello.md"
    text_converter.convert(src, dst)
    assert dst.exists()
    print(f"✓ txt -> md: {dst.read_text(encoding='utf-8')[:50]}...")

    # md -> html
    dst2 = td / "hello.html"
    text_converter.convert(src, dst2)
    assert dst2.exists()
    print(f"✓ txt -> html: {len(dst2.read_text(encoding='utf-8'))} bytes")

    # json -> md
    src3 = td / "data.json"
    src3.write_text('{"name":"EXM","version":1}', encoding="utf-8")
    dst3 = td / "data.md"
    text_converter.convert(src3, dst3)
    assert dst3.exists()
    print(f"✓ json -> md")

    # csv -> xlsx
    src4 = td / "t.csv"
    src4.write_text("a,b,c\n1,2,3\n4,5,6", encoding="utf-8")
    dst4 = td / "t.xlsx"
    spreadsheet_converter.convert(src4, dst4)
    assert dst4.exists()
    print(f"✓ csv -> xlsx: {dst4.stat().st_size} bytes")

    # zip
    dst5 = td / "bundle.zip"
    zip_converter.convert(src, dst5)
    assert dst5.exists()
    print(f"✓ txt -> zip: {dst5.stat().st_size} bytes")

print("\n基础测试通过。")
