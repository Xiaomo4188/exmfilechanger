"""生成 EXM 风格图标(exe ico)。"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import os

OUT = Path(__file__).resolve().parent / "assets" / "exm.ico"
OUT.parent.mkdir(parents=True, exist_ok=True)

# 多尺寸图标
SIZES = [16, 32, 48, 64, 128, 256]


def find_font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                continue
    return ImageFont.load_default()


def make(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # 圆角矩形背景 - 深蓝
    pad = max(1, size // 16)
    radius = size // 6
    d.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=radius,
        fill=(28, 70, 160, 255),
    )
    # 顶部亮条
    d.rectangle([pad + radius, pad, size - pad - radius, pad + max(2, size // 32)],
                fill=(80, 160, 240, 255))
    # EXM 文字
    if size >= 48:
        font = find_font(int(size * 0.40))
        text = "EXM"
        try:
            bbox = d.textbbox((0, 0), text, font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
        except AttributeError:
            tw, th = d.textsize(text, font=font)
        d.text(((size - tw) / 2 - 2, (size - th) / 2 - int(size * 0.07)),
               text, fill=(255, 255, 255, 255), font=font)
        # FILE 副标题
        sub = find_font(int(size * 0.18))
        st = "FILE CHANGER"
        try:
            sb = d.textbbox((0, 0), st, font=sub)
            sw = sb[2] - sb[0]
        except AttributeError:
            sw, _ = d.textsize(st, font=sub)
        d.text(((size - sw) / 2, size * 0.74),
               st, fill=(180, 220, 255, 255), font=sub)
    else:
        # 小尺寸只画 EXM
        font = find_font(int(size * 0.5))
        text = "E"
        try:
            bbox = d.textbbox((0, 0), text, font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
        except AttributeError:
            tw, th = d.textsize(text, font=font)
        d.text(((size - tw) / 2 - 2, (size - th) / 2 - 2),
               text, fill=(255, 255, 255, 255), font=font)
    # 装饰:小箭头表示"转换"
    if size >= 64:
        ax = size - int(size * 0.28)
        ay = int(size * 0.18)
        d.polygon(
            [(ax, ay), (ax + int(size * 0.16), ay + int(size * 0.08)),
             (ax, ay + int(size * 0.16))],
            fill=(255, 220, 60, 255),
        )
    return img


def main():
    images = [make(s) for s in SIZES]
    # Pillow 的 ICO save 实际上不直接支持多尺寸 append。
    # 用最简方案:把每个尺寸都保存为单独 png,然后用 imgs2ico 风格的 zip 打包。
    # 简单办法:每个尺寸单独生成 ico 文件,然后手动合并到 multi-ico。
    # 这里改用最实用方法:保存为 256x256 png,在 PyInstaller 打包时转 .ico;
    # 程序里给窗口直接用 png 图标。
    big = images[-1]
    big.save(str(OUT.with_suffix(".png")))
    # ico:用 256 + 48 + 32 + 16 多帧(直接 base64 / 手动 ico header)
    # Pillow 不支持 append 模式,所以单独保存几个 ico 然后拼接会很麻烦。
    # 这里改用手动 ico 格式生成:
    import struct
    png_data = []
    for img in images:
        from io import BytesIO
        buf = BytesIO()
        img.save(buf, format="PNG")
        png_data.append((img.size[0], buf.getvalue()))
    # ICONDIR (6 bytes) + ICONDIRENTRY (16 bytes each) + image data
    out = bytearray()
    out += struct.pack("<HHH", 0, 1, len(png_data))  # reserved, type=1 (icon), count
    offset = 6 + 16 * len(png_data)
    for w, data in png_data:
        # ico 里 256 用 0 表示
        ww = 0 if w >= 256 else w
        hh = 0 if w >= 256 else w
        out += struct.pack("<BBBBHHII", ww, hh, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    for _, data in png_data:
        out += data
    OUT.write_bytes(out)
    print(f"saved: {OUT}  ({len(out)} bytes)")


if __name__ == "__main__":
    main()
