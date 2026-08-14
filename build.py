"""打包 EXM FILE CHANGER 为单个 exe。

使用方法:
  1. 把 ffmpeg.exe / ffprobe.exe 放到 resources/ 下
  2. python build.py
  3. dist/EXMFileChanger.exe 就是单文件可执行
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    # 1. 确认 ffmpeg 在 resources/
    ffmpeg = ROOT / "resources" / "ffmpeg.exe"
    ffprobe = ROOT / "resources" / "ffprobe.exe"
    if not ffmpeg.exists():
        print(f"⚠ 未找到 {ffmpeg},音视频转换将被禁用。")
    if ffmpeg.exists() and not ffprobe.exists():
        # 从 ffmpeg 同级找 ffprobe(若 zip 解压完整)
        src_dir = ffmpeg.parent
        cand = list(src_dir.glob("ffprobe.exe"))
        if cand:
            shutil.copy(cand[0], ffprobe)
            print(f"✓ 复制 ffprobe.exe -> {ffprobe}")

    # 2. 资源清单
    datas = [
        ("assets/exm.ico", "assets"),
    ]
    if ffmpeg.exists():
        datas.append(("resources/ffmpeg.exe", "resources"))
    if ffprobe.exists():
        datas.append(("resources/ffprobe.exe", "resources"))

    # 3. 生成 spec
    spec_path = ROOT / "EXMFileChanger.spec"
    spec = SPEC_TEMPLATE.format(
        name="EXMFileChanger",
        datas="[" + ",\n            ".join(
            f"({d!r}, {p!r})" for d, p in datas
        ) + "]",
    )
    spec_path.write_text(spec, encoding="utf-8")
    print(f"✓ 写入 spec: {spec_path}")

    # 4. 调用 pyinstaller
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--clean", "-y", "--noconfirm",
        str(spec_path),
    ]
    print(">>>", " ".join(cmd))
    subprocess.check_call(cmd, cwd=str(ROOT))

    out = ROOT / "dist" / "EXMFileChanger.exe"
    if out.exists():
        size = out.stat().st_size / 1024 / 1024
        print(f"\n✓ 打包成功: {out} ({size:.1f} MB)")
    else:
        print("\n⚠ 打包完成但未找到 dist/EXMFileChanger.exe")


SPEC_TEMPLATE = """# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path
import os

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas={datas},
    hiddenimports=[
        'PIL._tkinter_finder',
        'PIL.Image',
        'PIL.ImageTk',
        'PIL.ImageDraw',
        'PIL.ImageFont',
    ],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='{name}',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/exm.ico',
)
"""


if __name__ == "__main__":
    main()
