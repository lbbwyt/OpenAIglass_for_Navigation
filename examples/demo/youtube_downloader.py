
import yt_dlp
import tkinter as tk
from tkinter import messagebox, ttk, filedialog
from threading import Thread
import os
import subprocess
import shutil

class YouTubeDownloader:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Downloader Pro")
        self.root.geometry("600x450")

        self.cookie_file = tk.StringVar(value="cookies.txt")
        self.download_path = tk.StringVar(value=os.getcwd())
        self.format_var = tk.StringVar(value="Auto (Best)")

        self.setup_ui()

    def setup_ui(self):
        # URL
        tk.Label(self.root, text="YouTube URL:", font=('Arial', 10, 'bold')).pack(pady=5)
        self.url_entry = tk.Entry(self.root, width=70)
        self.url_entry.pack(pady=5)

        # 配置
        config_frame = tk.LabelFrame(self.root, text="Settings", padx=10, pady=10)
        config_frame.pack(pady=10, fill=tk.X, padx=20)

        # Cookie
        tk.Label(config_frame, text="Cookie:").grid(row=0, column=0, sticky=tk.W)
        tk.Entry(config_frame, textvariable=self.cookie_file, width=35).grid(row=0, column=1, padx=5)
        tk.Button(config_frame, text="Browse", command=self.browse_cookie).grid(row=0, column=2)

        # 保存路径
        tk.Label(config_frame, text="Save To:").grid(row=1, column=0, sticky=tk.W, pady=5)
        tk.Entry(config_frame, textvariable=self.download_path, width=35).grid(row=1, column=1, padx=5)
        tk.Button(config_frame, text="Browse", command=self.browse_path).grid(row=1, column=2)

        # 格式选择 - 关键修复：使用灵活格式
        tk.Label(config_frame, text="Format:").grid(row=2, column=0, sticky=tk.W)
        self.format_combo = ttk.Combobox(
            config_frame,
            textvariable=self.format_var,
            values=[
                "Auto (Best)",           # bestvideo*+bestaudio/best
                "Best Video+Audio",      # bestvideo+bestaudio
                "1080p or lower",        # bestvideo[height<=1080]+bestaudio/best[height<=1080]
                "720p or lower",         # bestvideo[height<=720]+bestaudio/best[height<=720]
                "480p or lower",         # bestvideo[height<=480]+bestaudio/best[height<=480]
                "Audio Only (MP3)",      # bestaudio/best -x --audio-format mp3
            ],
            width=25,
            state="readonly"
        )
        self.format_combo.grid(row=2, column=1, sticky=tk.W)

        # 按钮
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=15)

        tk.Button(
            btn_frame,
            text="List Formats",
            command=self.list_formats_gui,
            width=15
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            btn_frame,
            text="Download",
            command=self.start_download,
            bg="#4CAF50",
            fg="white",
            width=15,
            font=('Arial', 10, 'bold')
        ).pack(side=tk.LEFT, padx=5)

        # 进度
        self.progress = ttk.Progressbar(self.root, length=550, mode='determinate')
        self.progress.pack(pady=10)

        self.status = tk.Label(self.root, text="Ready", fg="blue")
        self.status.pack()

        # 日志框
        self.log = tk.Text(self.root, height=8, width=70, state=tk.DISABLED)
        self.log.pack(pady=10)

    def browse_cookie(self):
        file = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
        if file:
            self.cookie_file.set(file)

    def browse_path(self):
        path = filedialog.askdirectory()
        if path:
            self.download_path.set(path)

    def log_message(self, msg):
        self.log.config(state=tk.NORMAL)
        self.log.insert(tk.END, msg + "\n")
        self.log.see(tk.END)
        self.log.config(state=tk.DISABLED)

    def update_status(self, text, color="blue"):
        self.status.config(text=text, fg=color)

    def get_format_string(self):
        """
        关键：将用户选择转换为 yt-dlp 格式字符串
        使用 / 作为降级分隔符，避免格式不存在错误
        """
        choice = self.format_var.get()

        format_map = {
            "Auto (Best)": 'bestvideo*+bestaudio/best',
            "Best Video+Audio": 'bestvideo+bestaudio/best',
            "1080p or lower": 'bestvideo[height<=1080]+bestaudio/best[height<=1080]/best',
            "720p or lower": 'bestvideo[height<=720]+bestaudio/best[height<=720]/best',
            "480p or lower": 'bestvideo[height<=480]+bestaudio/best[height<=480]/best',
            "Audio Only (MP3)": 'bestaudio/best',
        }

        return format_map.get(choice, 'bestvideo*+bestaudio/best')

    def list_formats_gui(self):
        """列出可用格式"""
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Warning", "Enter URL first")
            return

        self.update_status("Fetching formats...")

        def fetch():
            try:
                ydl_opts = {
                    'listformats': True,
                    'cookiefile': self.cookie_file.get(),
                    'quiet': True,
                }

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=False)

                formats = info.get('formats', [])
                self.log_message(f"\n--- Available Formats for: {info.get('title', 'Unknown')} ---")

                for f in formats:
                    f_id = f.get('format_id', 'N/A')
                    ext = f.get('ext', 'N/A')
                    res = f.get('resolution', 'N/A')
                    fps = f.get('fps', 'N/A')
                    note = f.get('format_note', '')
                    self.log_message(f"ID: {f_id:4} | {res:10} | {ext:4} | {fps:4}fps | {note}")

                self.update_status(f"Found {len(formats)} formats", "green")

            except Exception as e:
                self.log_message(f"Error: {str(e)}")
                self.update_status("Failed to list formats", "red")

        Thread(target=fetch, daemon=True).start()

    def start_download(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Warning", "Enter URL first")
            return

        if not os.path.exists(self.cookie_file.get()):
            messagebox.showerror("Error", "Cookie file not found!")
            return

        self.update_status("Starting download...", "blue")
        Thread(target=self.download, args=(url,), daemon=True).start()

    def download(self, url):
        try:
            format_str = self.get_format_string()
            self.log_message(f"Using format: {format_str}")

            ydl_opts = {
                'format': format_str,
                'outtmpl': os.path.join(self.download_path.get(), '%(title)s.%(ext)s'),
                'cookiefile': self.cookie_file.get(),

                # 合并视频音频
                'merge_output_format': 'mp4',

                # 后处理：音频转码（如果选 Audio Only）
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }] if "Audio Only" in self.format_var.get() else [],

                # 进度
                'progress_hooks': [self.progress_hook],
                'quiet': False,
                'no_warnings': False,
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # 先获取信息
                info = ydl.extract_info(url, download=False)
                self.log_message(f"Title: {info.get('title')}")
                self.log_message(f"Duration: {info.get('duration_string')}")

                # 检查格式是否可用
                if info.get('formats'):
                    best_format = info.get('format_id')
                    self.log_message(f"Selected format: {best_format}")

                # 下载
                self.update_status("Downloading...")
                ydl.download([url])

            self.update_status("Download completed!", "green")
            messagebox.showinfo("Success", "Download finished!")

        except Exception as e:
            error_str = str(e)
            self.log_message(f"\nERROR: {error_str}")

            # 针对性提示
            if "format is not available" in error_str:
                hint = "Requested format not available.\nClick 'List Formats' to see available options."
            elif "Requested format" in error_str:
                hint = "Format not found. Try 'Auto (Best)' option."
            else:
                hint = error_str

            self.update_status("Download failed", "red")
            messagebox.showerror("Error", hint)

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            percent_str = d.get('_percent_str', '0%')
            speed_str = d.get('_speed_str', 'unknown')

            try:
                percent = float(percent_str.replace('%', ''))
                self.root.after(0, lambda: self.progress.config(value=percent))
                self.root.after(0, lambda: self.update_status(
                    f"Downloading: {percent_str} at {speed_str}"
                ))
            except:
                pass


def test_cookie():
    ydl_opts = {
        'cookiefile': 'cookies.txt',
        'quiet': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # 测试获取订阅列表（需要登录）
            info = ydl.extract_info("https://www.youtube.com/feed/subscriptions",
                                    download=False, process=False)
            print("Cookie is valid and logged in")
            return True
    except Exception as e:
        print(f"Cookie invalid: {e}")
        return False

def test(url):

    print("=== 测试不同配置 ===")

    configs = [
        {"name": "无 Cookie", "opts": {}},
        {"name": "有 Cookie", "opts": {"cookiefile": "cookies.txt"}},
        {"name": "Cookie + Web",
         "opts": {"cookiefile": "cookies.txt", "extractor_args": {"youtube": {"player_client": ["web"]}}}},
        {"name": "Cookie + Android",
         "opts": {"cookiefile": "cookies.txt", "extractor_args": {"youtube": {"player_client": ["android"]}}}},
    ]

    for cfg in configs:
        print(f"\n--- {cfg['name']} ---")
        try:
            opts = {**cfg['opts'], 'quiet': True}
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
                formats = info.get('formats', [])

                # 过滤掉 storyboard
                video_formats = [f for f in formats if
                                 f.get('vcodec') != 'none' and 'storyboard' not in f.get('format_note', '').lower()]

                print(f"总格式数: {len(formats)}")
                print(f"视频格式数: {len(video_formats)}")

                if video_formats:
                    print("可用视频格式:")
                    for f in video_formats[:3]:
                        print(f"  {f['format_id']}: {f.get('resolution', 'unknown')} - {f.get('ext', 'unknown')}")
                else:
                    print("警告: 只有 Storyboard 格式！")

        except Exception as e:
            print(f"错误: {e}")

def diagnose():
    print("=== 诊断 yt-dlp 环境 ===\n")

    # 检查 Node.js
    node_path = shutil.which('node')
    print(f"1. Node.js 路径: {node_path}")

    if node_path:
        try:
            result = subprocess.run(['node', '--version'],
                                    capture_output=True, text=True, check=True)
            print(f"   版本: {result.stdout.strip()}")
        except Exception as e:
            print(f"   错误: {e}")

    # 检查 yt-dlp 版本
    import yt_dlp
    print(f"\n2. yt-dlp 版本: {yt_dlp.version.__version__}")

    # 测试 yt-dlp 能否找到 JS 运行时
    print("\n3. 测试 yt-dlp JS 运行时检测...")

    ydl_opts = {
        'quiet': True,
        'verbose': True,  # 显示详细信息
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # 只提取信息，不下载
            info = ydl.extract_info("https://www.youtube.com/watch?v=qbao3zceRDQ",
                                    download=False)
    except Exception as e:
        print(f"   错误: {str(e)[:200]}")

    print("\n=== 诊断完成 ===")
if __name__ == "__main__":
    test_cookie()
    # test("https://www.youtube.com/watch?v=qbao3zceRDQ")
    diagnose()
    root = tk.Tk()
    app = YouTubeDownloader(root)
    root.mainloop()