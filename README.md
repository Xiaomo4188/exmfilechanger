# EXM FILE CHANGER

多功能文件格式转换器(Windows 桌面应用)。

## 支持的格式

### 图片 (image)
- **输入**: 3fr, arw, avif, bmp, cr2, cr3, crw, dng, erf, fff, gif, heic, heif, iiq, jpeg, jpg, kdc, mef, mrw, nef, orf, pef, png, raf, rw2, srw, tif, tiff, webp, x3f
- **输出**: 同上(RAW 输出仅在系统中安装 exiftool 时支持;否则只能转到常规格式如 png/jpg/tif)

### 文本 (text)
- **输入**: csv, epub, htm, html, json, log, md, markdown, mobi, txt, xml, yaml, yml
- **输出**: txt, md, html, json, csv, epub, pdf, docx
- 注意: mobi 转纯文本需要 Calibre 工具链(目前有限支持)

### 文档 (document, WPS / Word)
- **输入**: docx, odt, rtf  ✓
  - doc (老 Word 二进制), wpd (WordPerfect), wps / wpt (WPS 二进制) — **不支持**,需要 WPS Office
- **输出**: pdf, docx, odt, rtf, txt, html, md

### 表格 (spreadsheet, Excel / WPS)
- **输入**: csv, tsv, xlsx, xlsm, xls, ods
  - et, ett (WPS 表格二进制) — **不支持**,需要 WPS Office
- **输出**: xlsx, xls, ods, csv, html, pdf

### 演示 (presentation, PPT / WPS)
- **输入**: pptx, odp
  - ppt (老 PPT 二进制), dps, dpt (WPS 演示) — **不支持**
- **输出**: pptx, odp, html, pdf, png, jpg (每页一张)

### PDF
- **输入**: pdf
- **输出**: xlsx, txt, html, docx, png, jpg, pdf

### 音频 (audio)
- **输入**: aac, flac, m4a, mp3, ogg, opus, wav, wma
  - kgg, kgma, mflac, mgg, mmp4 (酷狗加密) — **不支持**
  - ncm (网易云加密) — **不支持**
- **输出**: mp3, wav, flac, m4a, ogg, aac, opus, wma

### 视频 (video)
- **输入**: avi, flv, m4v, mkv, mov, mp4, webm, wmv
- **输出**: mp4, webm, mkv, mov, gif, mp3, wav, flac, m4a, ogg, aac, opus, wma
- 需 ffmpeg(已打包到 resources/ 中)

### 任意 -> ZIP
- 任何文件 -> .zip 压缩

## 安装运行

### 直接运行
需要 Python 3.10+,执行:
```
pip install -r requirements.txt
python main.py
```

### 单文件 EXE
1. 把 ffmpeg.exe + ffprobe.exe 放到 `resources/` 目录
2. 运行 `python build.py`
3. 产物在 `dist/EXMFileChanger.exe`

## 已知限制
1. **WPS 私有二进制格式**(et/ett/dps/dpt/wps/wpt)和 **Microsoft 旧二进制**(doc/ppt)无法用纯 Python 读取,需要安装 WPS Office 或 LibreOffice。
2. **音乐加密格式**(kgg/kgma/mflac/mgg/mmp4/ncm)无法用标准 ffmpeg 转换,需要专用解密工具。
3. **RAW 图片转 RAW** 需要系统装 exiftool,否则只能转到常规格式。
4. **mobi** 文本提取较简单,复杂排版会丢。

## 依赖
- Python 3.10+
- ffmpeg (已打包到 resources/)
- 见 `requirements.txt`
