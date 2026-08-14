"""EXM FILE CHANGER - GUI 主入口。

使用方法:
- 选择文件类型
- 添加文件(可多选)
- 选择输出格式
- 选择输出文件夹
- 点击"开始转换"
"""
from __future__ import annotations

import os
import sys
import threading
import queue
import time
import traceback
from pathlib import Path
from typing import Optional

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# 允许从 PyInstaller 冻结目录导入
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from converters import dispatcher
from converters.base import (
    LogFn, UnsupportedConversion, CancelToken, get_ffmpeg_path,
    get_resource_dir, change_ext, ensure_dir,
)


APP_NAME = "EXM FILE CHANGER"
APP_VERSION = "1.0.0"


CATEGORIES = [
    ("image",        "图片",       "png, jpg, bmp, gif, tiff, webp, avif, heic, RAW..."),
    ("text",         "文本",       "txt, md, html, json, csv, xml, yaml, epub..."),
    ("document",     "文档(WPS/Word)", "docx, odt, rtf -> pdf, html, md..."),
    ("spreadsheet",  "表格(Excel/WPS)", "xlsx, xls, ods, csv -> pdf, html..."),
    ("presentation", "演示(PPT/WPS)", "pptx, odp -> pdf, html, png..."),
    ("pdf",          "PDF",        "pdf -> xlsx, txt, html, docx, png, jpg..."),
    ("audio",        "音频",       "mp3, wav, flac, m4a, ogg, aac, opus, wma..."),
    ("video",        "视频",       "mp4, webm, mkv, mov, gif..."),
    ("zip",          "任意 -> ZIP", "任何文件 -> .zip"),
]

CATEGORY_OUTPUTS = {
    "image":        ["png", "jpg", "jpeg", "bmp", "gif", "tif", "tiff",
                     "webp", "avif", "heic", "heif", "pdf"],
    "text":         ["txt", "md", "html", "json", "csv", "epub", "pdf", "docx"],
    "document":     ["pdf", "docx", "odt", "rtf", "txt", "html", "md"],
    "spreadsheet":  ["xlsx", "xls", "ods", "csv", "html", "pdf"],
    "presentation": ["pdf", "pptx", "odp", "html", "png", "jpg"],
    "pdf":          ["xlsx", "txt", "html", "docx", "png", "jpg", "pdf"],
    "audio":        ["mp3", "wav", "flac", "m4a", "ogg", "aac", "opus", "wma"],
    "video":        ["mp4", "webm", "mkv", "mov", "gif", "mp3", "wav",
                     "flac", "m4a", "ogg", "aac", "opus", "wma"],
    "zip":          ["zip"],
}


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(f"{APP_NAME} v{APP_VERSION}")
        self.root.geometry("960x680")
        self.root.minsize(800, 560)
        self.log_q: "queue.Queue[tuple[str,str]]" = queue.Queue()
        self.worker: Optional[threading.Thread] = None
        self.cancel_token: Optional[CancelToken] = None
        self._build_ui()
        self._check_ffmpeg()
        self.root.after(100, self._drain_log)

    # ---------------- UI ----------------
    def _build_ui(self) -> None:
        try:
            style = ttk.Style()
            if "vista" in style.theme_names():
                style.theme_use("vista")
            elif "clam" in style.theme_names():
                style.theme_use("clam")
        except Exception:
            pass

        # 顶部标题
        title = tk.Frame(self.root, bg="#1c46a0", height=64)
        title.pack(fill="x")
        title.pack_propagate(False)
        tk.Label(title, text="EXM  FILE  CHANGER",
                 font=("Segoe UI", 22, "bold"),
                 bg="#1c46a0", fg="white").pack(side="left", padx=24, pady=8)
        tk.Label(title, text=f"v{APP_VERSION} · 多格式文件转换器",
                 font=("Segoe UI", 10),
                 bg="#1c46a0", fg="#cce0ff").pack(side="right", padx=20)

        body = ttk.Frame(self.root)
        body.pack(fill="both", expand=True, padx=8, pady=8)

        # 左侧:类别
        left = ttk.Frame(body)
        left.pack(side="left", fill="y", padx=(0, 8))
        ttk.Label(left, text="文件类型", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 4))
        self.cat_var = tk.StringVar(value="image")
        self.cat_btns = {}
        for key, label, desc in CATEGORIES:
            rb = ttk.Radiobutton(
                left, text=f"{label}", value=key, variable=self.cat_var,
                command=self._on_category_change,
            )
            rb.pack(anchor="w", fill="x", pady=2)
            ttk.Label(left, text=desc, foreground="#666",
                      font=("Segoe UI", 8), wraplength=200).pack(anchor="w", padx=(20, 0))
            self.cat_btns[key] = rb
        # 状态
        self.status_var = tk.StringVar(value="就绪")
        ttk.Separator(left, orient="horizontal").pack(fill="x", pady=8)
        self.ffmpeg_var = tk.StringVar(value="")
        ttk.Label(left, textvariable=self.ffmpeg_var, foreground="#888",
                  font=("Segoe UI", 8), wraplength=220).pack(anchor="w")

        # 右侧
        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)

        # 文件列表
        file_frame = ttk.LabelFrame(right, text="待转换文件")
        file_frame.pack(fill="both", expand=True, pady=(0, 6))
        self.file_list = tk.Listbox(file_frame, selectmode=tk.EXTENDED, height=8)
        self.file_list.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        sb = ttk.Scrollbar(file_frame, command=self.file_list.yview)
        sb.pack(side="right", fill="y")
        self.file_list.config(yscrollcommand=sb.set)
        bf = ttk.Frame(file_frame)
        bf.pack(side="right", fill="y", padx=4, pady=4)
        ttk.Button(bf, text="添加文件", command=self._add_files).pack(fill="x", pady=2)
        ttk.Button(bf, text="添加文件夹", command=self._add_dir).pack(fill="x", pady=2)
        ttk.Button(bf, text="清空", command=self._clear_files).pack(fill="x", pady=2)

        # 输出设置
        opt = ttk.LabelFrame(right, text="输出设置")
        opt.pack(fill="x", pady=(0, 6))
        ttk.Label(opt, text="输出格式:").grid(row=0, column=0, sticky="w", padx=6, pady=4)
        self.fmt_var = tk.StringVar()
        self.fmt_combo = ttk.Combobox(opt, textvariable=self.fmt_var,
                                      state="readonly", width=14)
        self.fmt_combo.grid(row=0, column=1, padx=6, pady=4, sticky="w")
        ttk.Label(opt, text="输出文件夹:").grid(row=0, column=2, sticky="w", padx=6, pady=4)
        self.outdir_var = tk.StringVar(value=str(Path.home() / "EXM_Output"))
        ttk.Entry(opt, textvariable=self.outdir_var).grid(row=0, column=3, padx=6, pady=4, sticky="we")
        ttk.Button(opt, text="选择…", command=self._pick_outdir).grid(row=0, column=4, padx=6, pady=4)
        opt.columnconfigure(3, weight=1)
        self.overwrite_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(opt, text="覆盖已存在文件",
                        variable=self.overwrite_var).grid(row=1, column=0, columnspan=3,
                                                            sticky="w", padx=6, pady=2)

        # 按钮
        btnf = ttk.Frame(right)
        btnf.pack(fill="x", pady=(0, 6))
        self.start_btn = ttk.Button(btnf, text="开始转换", command=self._start)
        self.start_btn.pack(side="left")
        self.cancel_btn = ttk.Button(btnf, text="取消", command=self._cancel, state="disabled")
        self.cancel_btn.pack(side="left", padx=6)
        ttk.Button(btnf, text="清空日志", command=self._clear_log).pack(side="right")
        ttk.Button(btnf, text="打开输出目录", command=self._open_outdir).pack(side="right", padx=6)

        # 日志
        log_frame = ttk.LabelFrame(right, text="日志")
        log_frame.pack(fill="both", expand=True)
        self.log_text = tk.Text(log_frame, height=10, wrap="word", font=("Consolas", 9))
        self.log_text.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        ls = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        ls.pack(side="right", fill="y")
        self.log_text.config(yscrollcommand=ls.set, state="disabled")
        self.log_text.tag_config("INFO", foreground="#333")
        self.log_text.tag_config("OK",   foreground="#1c8a1c", font=("Consolas", 9, "bold"))
        self.log_text.tag_config("WARN", foreground="#b86a00")
        self.log_text.tag_config("ERR",  foreground="#b80000", font=("Consolas", 9, "bold"))

        # 底部状态栏
        sb2 = ttk.Frame(self.root)
        sb2.pack(fill="x", side="bottom")
        ttk.Label(sb2, textvariable=self.status_var, font=("Segoe UI", 9)).pack(side="left", padx=8, pady=2)

        self._on_category_change()

    # ---------------- handlers ----------------
    def _on_category_change(self) -> None:
        cat = self.cat_var.get()
        outs = CATEGORY_OUTPUTS.get(cat, [])
        self.fmt_combo["values"] = outs
        if outs:
            self.fmt_var.set(outs[0])
        else:
            self.fmt_var.set("")

    def _add_files(self) -> None:
        cat = self.cat_var.get()
        if cat == "zip":
            filetypes = [("所有文件", "*.*")]
        elif cat == "image":
            filetypes = [
                ("所有支持图片",
                 "*.png *.jpg *.jpeg *.bmp *.gif *.tif *.tiff *.webp *.avif *.heic *.heif "
                 "*.3fr *.arw *.cr2 *.cr3 *.crw *.dng *.erf *.fff *.iiq *.kdc *.mef *.mrw "
                 "*.nef *.orf *.pef *.raf *.rw2 *.srw *.x3f"),
                ("所有文件", "*.*"),
            ]
        elif cat == "text":
            filetypes = [("文本", "*.txt *.md *.markdown *.html *.htm *.json *.csv *.xml *.yaml *.yml *.epub *.mobi *.log"),
                         ("所有文件", "*.*")]
        elif cat == "document":
            filetypes = [("文档", "*.docx *.odt *.rtf *.doc *.wps *.wpt *.wpd"),
                         ("所有文件", "*.*")]
        elif cat == "spreadsheet":
            filetypes = [("表格", "*.xlsx *.xls *.xlsm *.ods *.csv *.tsv *.et *.ett"),
                         ("所有文件", "*.*")]
        elif cat == "presentation":
            filetypes = [("演示", "*.pptx *.ppt *.odp *.dps *.dpt"), ("所有文件", "*.*")]
        elif cat == "pdf":
            filetypes = [("PDF", "*.pdf"), ("所有文件", "*.*")]
        elif cat == "audio":
            filetypes = [("音频", "*.mp3 *.wav *.flac *.m4a *.ogg *.opus *.aac *.wma "
                                    "*.kgg *.kgma *.mflac *.mgg *.mmp4 *.ncm"),
                         ("所有文件", "*.*")]
        elif cat == "video":
            filetypes = [("视频", "*.mp4 *.webm *.mkv *.mov *.avi *.flv *.m4v *.wmv"),
                         ("所有文件", "*.*")]
        else:
            filetypes = [("所有文件", "*.*")]
        paths = filedialog.askopenfilenames(filetypes=filetypes)
        for p in paths:
            self.file_list.insert("end", p)

    def _add_dir(self) -> None:
        d = filedialog.askdirectory()
        if not d:
            return
        for root, _, files in os.walk(d):
            for f in files:
                self.file_list.insert("end", os.path.join(root, f))

    def _clear_files(self) -> None:
        self.file_list.delete(0, "end")

    def _pick_outdir(self) -> None:
        d = filedialog.askdirectory()
        if d:
            self.outdir_var.set(d)

    def _open_outdir(self) -> None:
        d = self.outdir_var.get()
        if not d:
            return
        Path(d).mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(d)  # type: ignore[attr-defined]
        except Exception as e:
            messagebox.showerror("错误", str(e))

    def _check_ffmpeg(self) -> None:
        p = get_ffmpeg_path()
        if p:
            self.ffmpeg_var.set(f"✓ ffmpeg: {p.name}")
        else:
            self.ffmpeg_var.set("⚠ ffmpeg 未检测到,音视频转换将被跳过")

    def _start(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        items = list(self.file_list.get(0, "end"))
        if not items:
            messagebox.showinfo("提示", "请先添加文件。")
            return
        out_fmt = self.fmt_var.get()
        if not out_fmt:
            messagebox.showinfo("提示", "请选择输出格式。")
            return
        out_dir = Path(self.outdir_var.get())
        try:
            ensure_dir(out_dir)
        except Exception as e:
            messagebox.showerror("错误", f"无法创建输出目录: {e}")
            return
        self.cancel_token = CancelToken()
        self.start_btn.config(state="disabled")
        self.cancel_btn.config(state="normal")
        self._log("INFO", f"开始: {len(items)} 个文件 -> .{out_fmt}")
        self.worker = threading.Thread(
            target=self._run_batch,
            args=(items, out_dir, out_fmt, self.cancel_token),
            daemon=True,
        )
        self.worker.start()

    def _cancel(self) -> None:
        if self.cancel_token:
            self.cancel_token.cancel()
            self._log("WARN", "已请求取消,等待当前任务结束…")

    def _run_batch(self, items, out_dir, out_fmt, cancel) -> None:
        total = len(items)
        ok = fail = skip = 0
        t0 = time.time()
        for i, item in enumerate(items, 1):
            if cancel.is_cancelled():
                self._qlog("WARN", f"已取消,完成 {i-1}/{total}")
                break
            src = Path(item)
            if not src.exists():
                self._qlog("ERR", f"[{i}/{total}] 不存在: {src}")
                fail += 1
                continue
            stem = src.stem
            if out_fmt == "zip":
                dst = out_dir / f"{stem}.zip"
            else:
                dst = out_dir / f"{stem}.{out_fmt.lower()}"
            if dst.exists() and not self.overwrite_var.get():
                # 自动改名
                n = 1
                while True:
                    cand = dst.with_name(f"{stem}_{n}.{out_fmt.lower()}")
                    if not cand.exists():
                        dst = cand
                        break
                    n += 1
            self._qlog("INFO", f"[{i}/{total}] {src.name} -> {dst.name}")
            try:
                if out_fmt == "zip":
                    from converters import zip_converter
                    zip_converter.convert(src, dst, log=self._qlog_thunk(), cancel=cancel)
                else:
                    dispatcher.convert(src, dst, log=self._qlog_thunk(), cancel=cancel)
                self._qlog("OK", f"  ✓ {dst.name}")
                ok += 1
            except UnsupportedConversion as e:
                self._qlog("WARN", f"  跳过: {e}")
                skip += 1
            except Exception as e:  # noqa
                self._qlog("ERR", f"  失败: {e}")
                self._qlog("ERR", traceback.format_exc().splitlines()[-1])
                fail += 1
        dt = time.time() - t0
        self._qlog("OK", f"完成: 成功 {ok} / 跳过 {skip} / 失败 {fail} (用时 {dt:.1f}s)")
        self.root.after(0, self._on_done)

    def _on_done(self) -> None:
        self.start_btn.config(state="normal")
        self.cancel_btn.config(state="disabled")
        self.status_var.set("就绪")

    # ---------------- log plumbing ----------------
    def _log(self, level: str, msg: str) -> None:
        self.log_q.put((level, msg))

    def _qlog(self, level: str, msg: str) -> None:
        self.log_q.put((level, msg))

    def _qlog_thunk(self) -> LogFn:
        return self._qlog

    def _drain_log(self) -> None:
        try:
            while True:
                level, msg = self.log_q.get_nowait()
                self._append_log(level, msg)
        except queue.Empty:
            pass
        self.root.after(100, self._drain_log)

    def _append_log(self, level: str, msg: str) -> None:
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"[{level}] {msg}\n", level)
        self.log_text.see("end")
        self.log_text.config(state="disabled")
        self.status_var.set(msg[:120])

    def _clear_log(self) -> None:
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")


def main():
    root = tk.Tk()
    # 尝试设置窗口图标
    try:
        from PIL import Image, ImageTk
        ico = ROOT / "assets" / "exm.ico"
        png = ROOT / "assets" / "exm-256.png"
        if not png.exists():
            from make_icon import make
            png.parent.mkdir(parents=True, exist_ok=True)
            make(256).save(png)
        if png.exists():
            img = Image.open(png)
            root.iconphoto(True, ImageTk.PhotoImage(img))
    except Exception:
        pass
    app = App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
