import tkinter as tk
from tkinter import ttk, scrolledtext
from threading import Thread
from typing import Callable, Optional


class CrawlerGUI:
    """爬虫启动界面类"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("互联网内容爬虫与分类系统")
        self.root.geometry("600x500")
        self.root.resizable(True, True)

        self._on_start_callback: Optional[Callable] = None
        self._result_text: Optional[scrolledtext.ScrolledText] = None
        self._start_button: Optional[ttk.Button] = None
        self._url_entry: Optional[ttk.Entry] = None

        self._setup_ui()

    def _setup_ui(self):
        """设置UI界面"""
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(4, weight=1)

        title_label = ttk.Label(
            main_frame,
            text="互联网内容爬虫与分类系统",
            font=("Arial", 16, "bold")
        )
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))

        description = ttk.Label(
            main_frame,
            text="请输入您想要爬取的网站名或网址，系统将自动分析并爬取内容。",
            wraplength=500,
            justify="center"
        )
        description.grid(row=1, column=0, columnspan=2, pady=(0, 15))

        url_label = ttk.Label(main_frame, text="网站名或网址：")
        url_label.grid(row=2, column=0, sticky=tk.W, pady=(0, 5))

        self._url_entry = ttk.Entry(main_frame, width=50)
        self._url_entry.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=(0, 5), padx=(5, 0))
        self._url_entry.insert(0, "新华网")
        self._url_entry.bind('<Return>', lambda e: self._on_start_click())

        example_label = ttk.Label(
            main_frame,
            text="示例：新华网、人民网、https://www.baidu.com、科技新闻网站",
            font=("Arial", 9),
            foreground="gray"
        )
        example_label.grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=(0, 10))

        self._start_button = ttk.Button(
            main_frame,
            text="开始爬取",
            command=self._on_start_click
        )
        self._start_button.grid(row=4, column=0, columnspan=2, pady=(0, 15))

        result_label = ttk.Label(main_frame, text="运行日志：")
        result_label.grid(row=5, column=0, columnspan=2, sticky=tk.W, pady=(0, 5))

        self._result_text = scrolledtext.ScrolledText(
            main_frame,
            wrap=tk.WORD,
            width=60,
            height=15,
            state=tk.DISABLED
        )
        self._result_text.grid(row=6, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))

        self._progress = ttk.Progressbar(
            main_frame,
            mode='indeterminate'
        )
        self._progress.grid(row=7, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))

    def _on_start_click(self):
        """开始按钮点击事件"""
        if self._on_start_callback and self._url_entry:
            url_or_name = self._url_entry.get().strip()
            if not url_or_name:
                self.show_message("请输入网站名或网址！")
                return

            self._start_button.config(state=tk.DISABLED)
            self._progress.start()
            self.clear_output()

            def run_task():
                try:
                    self._on_start_callback(url_or_name)
                finally:
                    self.root.after(0, self._on_task_complete)

            thread = Thread(target=run_task, daemon=True)
            thread.start()

    def _on_task_complete(self):
        """任务完成回调"""
        self._start_button.config(state=tk.NORMAL)
        self._progress.stop()

    def set_start_callback(self, callback: Callable):
        """设置开始按钮回调函数"""
        self._on_start_callback = callback

    def show_message(self, message: str):
        """在输出区域显示消息"""
        if self._result_text:
            self._result_text.config(state=tk.NORMAL)
            self._result_text.insert(tk.END, message + "\n")
            self._result_text.see(tk.END)
            self._result_text.config(state=tk.DISABLED)

    def clear_output(self):
        """清空输出区域"""
        if self._result_text:
            self._result_text.config(state=tk.NORMAL)
            self._result_text.delete(1.0, tk.END)
            self._result_text.config(state=tk.DISABLED)

    def run(self):
        """启动GUI界面"""
        self.root.mainloop()

    def close(self):
        """关闭GUI界面"""
        self.root.destroy()
