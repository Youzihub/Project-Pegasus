"""浏览器控制服务 - 使用subprocess调用Chrome"""
import subprocess
import platform
import os
import math
from typing import List, Dict
from pathlib import Path
from utils.constants import BROWSER_WINDOW_WIDTH, BROWSER_WINDOW_HEIGHT


class BrowserService:
    """浏览器服务类 - 使用subprocess管理Chrome浏览器"""

    def __init__(self):
        """初始化浏览器服务"""
        self.processes: List[subprocess.Popen] = []
        self.opened_windows_count = 0  # 记录打开的窗口数量
        self.screen_width = 1920  # 默认屏幕宽度
        self.screen_height = 1080  # 默认屏幕高度
        self.chrome_path = self._find_chrome_path()

    def _find_chrome_path(self) -> str:
        """查找Chrome浏览器路径"""
        system = platform.system()

        if system == "Windows":
            # Windows常见Chrome安装路径
            possible_paths = [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
                os.path.expandvars(r"%PROGRAMFILES%\Google\Chrome\Application\chrome.exe"),
            ]
        elif system == "Darwin":  # macOS
            possible_paths = [
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            ]
        else:  # Linux
            possible_paths = [
                "/usr/bin/google-chrome",
                "/usr/bin/chromium-browser",
                "/usr/bin/chromium",
            ]

        # 查找第一个存在的路径
        for path in possible_paths:
            if os.path.exists(path):
                return path

        # 如果都不存在，返回默认命令（希望在PATH中）
        return "chrome" if system == "Windows" else "google-chrome"

    def calculate_window_positions(self, count: int) -> List[Dict[str, int]]:
        """计算窗口位置（左侧垂直排列，居中显示）

        Args:
            count: 窗口数量

        Returns:
            List[Dict]: 包含 x, y, width, height 的位置列表
        """
        if count == 0:
            return []

        # 固定窗口尺寸
        window_width = BROWSER_WINDOW_WIDTH
        window_height = BROWSER_WINDOW_HEIGHT

        # 计算总高度和起始Y坐标（垂直居中）
        total_height = window_height * count
        start_y = max(0, (self.screen_height - total_height) // 2)

        # 左侧固定位置（距离屏幕左边缘10像素）
        start_x = 10

        positions = []
        for i in range(count):
            y = start_y + (i * window_height)

            # 如果超出屏幕，调整Y坐标
            if y + window_height > self.screen_height:
                y = self.screen_height - window_height

            positions.append({
                'x': start_x,
                'y': y,
                'width': window_width,
                'height': window_height
            })

        return positions

    def open_browsers(self, urls: List[str]) -> bool:
        """打开多个浏览器窗口

        Args:
            urls: URL列表

        Returns:
            bool: 是否成功打开
        """
        try:
            # 计算窗口位置
            positions = self.calculate_window_positions(len(urls))

            # 打开每个浏览器窗口
            for i, url in enumerate(urls):
                pos = positions[i]

                # 构建Chrome命令行参数
                args = [
                    self.chrome_path,
                    f"--window-size={pos['width']},{pos['height']}",
                    f"--window-position={pos['x']},{pos['y']}",
                    "--new-window",
                    url
                ]

                # 启动进程（不等待，立即返回）
                process = subprocess.Popen(
                    args,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    shell=False
                )

                self.processes.append(process)

            # 增加打开窗口计数
            self.opened_windows_count += len(urls)
            return True

        except Exception as e:
            print(f"打开浏览器失败: {e}")
            # 如果失败，尝试关闭已打开的窗口
            self.close_all_browsers()
            return False

    def close_all_browsers(self):
        """关闭所有浏览器窗口

        注意：由于Chrome使用多进程架构，启动的子进程会立即退出，
        窗口由Chrome主进程管理。这个方法会关闭所有Chrome进程。
        """
        if self.opened_windows_count == 0:
            return

        system = platform.system()

        try:
            if system == "Windows":
                # Windows: 使用taskkill关闭Chrome
                subprocess.run(
                    ["taskkill", "/F", "/IM", "chrome.exe"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5
                )
            elif system == "Darwin":  # macOS
                # macOS: 使用killall
                subprocess.run(
                    ["killall", "Google Chrome"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5
                )
            else:  # Linux
                # Linux: 使用pkill
                subprocess.run(
                    ["pkill", "-f", "chrome|chromium"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5
                )
        except Exception as e:
            print(f"关闭浏览器失败: {e}")

        self.processes.clear()
        self.opened_windows_count = 0  # 重置计数器

    def get_opened_count(self) -> int:
        """获取已打开的浏览器窗口数量"""
        return self.opened_windows_count
