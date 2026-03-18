#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 通道控制器 V2 - 简化版
直接控制 Qt 模拟器，无需 Ollama
"""

import sys
import re
import subprocess
import time
import json

try:
    import pyautogui
    import pygetwindow as gw
except ImportError:
    print("正在安装必要的依赖...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pyautogui", "pygetwindow"])
    import pyautogui
    import pygetwindow as gw

# 安全配置
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1

# 通道复选框的相对位置（基于 486x610 的窗口大小）
# 这些坐标对应 tkinter 模拟器中的复选框位置
CHANNEL_POSITIONS = {
    1: (65, 130),    # ch1
    2: (125, 130),   # ch2
    3: (185, 130),   # ch3
    4: (245, 130),   # ch4
    5: (65, 220),    # ch5
    6: (125, 220),   # ch6
    7: (185, 220),   # ch7
    8: (245, 220),   # ch8
}

# 按钮位置
OK_BUTTON_POS = (180, 520)      # 确定按钮
CANCEL_BUTTON_POS = (280, 520)  # 取消按钮

SIMULATOR_PATH = r"G:\qtlearning\aichanselect\qt_simulator.py"


class QtController:
    """Qt 应用控制器"""
    
    def __init__(self):
        self.window = None
    
    def find_window(self):
        """查找 Qt 对话框窗口"""
        possible_titles = ['AI通道选择器', 'Dialog', 'AichanDialog', 'aichanDialog']
        
        for title in possible_titles:
            try:
                windows = gw.getWindowsWithTitle(title)
                if windows:
                    self.window = windows[0]
                    return True
            except:
                pass
        
        # 模糊匹配
        all_windows = gw.getAllWindows()
        for win in all_windows:
            try:
                if any(keyword in win.title for keyword in ['通道', 'Channel', 'AI']):
                    self.window = win
                    return True
            except:
                pass
        
        return False
    
    def launch_app(self, exe_path=SIMULATOR_PATH):
        """启动 Qt 模拟器"""
        try:
            subprocess.Popen([sys.executable, exe_path])
            print(f"✓ 启动应用: {exe_path}")
            time.sleep(2)
            return True
        except Exception as e:
            print(f"✗ 启动应用失败: {e}")
            return False
    
    def ensure_window(self, launch_if_not_found=True):
        """确保窗口存在"""
        if self.find_window():
            return True
        
        if launch_if_not_found:
            print("窗口未找到，尝试启动应用...")
            if self.launch_app():
                # 等待窗口出现
                for i in range(10):
                    if self.find_window():
                        return True
                    time.sleep(0.5)
        
        return False
    
    def activate_window(self):
        """激活窗口"""
        if self.window:
            try:
                self.window.activate()
                time.sleep(0.2)
                return True
            except:
                pass
        return False
    
    def click_channel(self, channel, check=True):
        """点击通道复选框"""
        if channel not in CHANNEL_POSITIONS:
            print(f"✗ 无效通道: {channel}")
            return False
        
        if not self.window:
            print("✗ 窗口未找到")
            return False
        
        rel_x, rel_y = CHANNEL_POSITIONS[channel]
        abs_x = self.window.left + rel_x
        abs_y = self.window.top + rel_y
        
        pyautogui.click(abs_x, abs_y)
        print(f"✓ {'勾选' if check else '点击'} 通道 {channel}")
        return True
    
    def click_ok(self):
        """点击确定按钮"""
        if not self.window:
            return False
        
        abs_x = self.window.left + OK_BUTTON_POS[0]
        abs_y = self.window.top + OK_BUTTON_POS[1]
        pyautogui.click(abs_x, abs_y)
        print("✓ 点击确定按钮")
        return True
    
    def click_cancel(self):
        """点击取消按钮"""
        if not self.window:
            return False
        
        abs_x = self.window.left + CANCEL_BUTTON_POS[0]
        abs_y = self.window.top + CANCEL_BUTTON_POS[1]
        pyautogui.click(abs_x, abs_y)
        print("✓ 点击取消按钮")
        return True
    
    def select_channels(self, channels, confirm=False):
        """选择指定通道"""
        self.activate_window()
        
        for ch in channels:
            self.click_channel(ch, True)
            time.sleep(0.2)
        
        if confirm:
            time.sleep(0.3)
            self.click_ok()
    
    def deselect_channels(self, channels, confirm=False):
        """取消选择指定通道"""
        self.activate_window()
        
        for ch in channels:
            self.click_channel(ch, False)
            time.sleep(0.2)
        
        if confirm:
            time.sleep(0.3)
            self.click_ok()


def parse_command_simple(command):
    """简单命令解析"""
    command = command.lower()
    
    result = {
        "action": "select",
        "channels": [],
        "confirm": False
    }
    
    # 检测操作类型
    if any(word in command for word in ['取消', '不选', '关闭', 'deselect', '关']):
        result["action"] = "deselect"
    elif any(word in command for word in ['切换', 'toggle']):
        result["action"] = "toggle"
    
    # 检测确认
    if any(word in command for word in ['确定', '确认', 'ok', '好的', '并']):
        result["confirm"] = True
    
    # 检测通道
    if any(word in command for word in ['全部', '所有', 'all', '全选']):
        result["channels"] = list(range(1, 9))
    else:
        # 提取数字
        numbers = re.findall(r'(?:ch|通道)?(\d+)', command, re.IGNORECASE)
        result["channels"] = [int(n) for n in numbers if 1 <= int(n) <= 8]
    
    return result


def print_help():
    """打印帮助信息"""
    print("""
┌─────────────────────────────────────────────────┐
│              AI 通道控制器 V2                    │
│         无需 Ollama，直接控制界面               │
├─────────────────────────────────────────────────┤
│  支持命令:                                       │
│    选择通道4          - 勾选通道4               │
│    打开ch1和ch3       - 勾选通道1和3            │
│    勾选所有通道       - 勾选全部8个通道         │
│    选择通道1、3并确定 - 选择后自动点击确定      │
│    取消选择通道2      - 取消勾选通道2           │
│    关闭通道4          - 取消勾选通道4           │
│    全选并确认         - 选择所有通道并确定      │
├─────────────────────────────────────────────────┤
│  输入 'quit' 或 'exit' 退出                     │
└─────────────────────────────────────────────────┘
""")


def main():
    print_help()
    
    # 初始化
    controller = QtController()
    
    # 确保 Qt 应用窗口存在
    print("正在查找 Qt 应用窗口...")
    if not controller.ensure_window(launch_if_not_found=True):
        print("✗ 无法找到或启动 Qt 应用")
        return
    
    print(f"✓ 找到窗口: {controller.window.title}")
    print("-" * 50)
    
    # 主循环
    while True:
        try:
            command = input("\n请输入命令: ").strip()
            
            if command.lower() in ['quit', 'exit', '退出', 'q']:
                print("再见!")
                break
            
            if not command:
                continue
            
            if command in ['help', '帮助', '?']:
                print_help()
                continue
            
            # 解析命令
            parsed = parse_command_simple(command)
            print(f"解析结果: {parsed}")
            
            if not parsed or not parsed.get('channels'):
                print("✗ 未能识别通道号，请重试")
                print("提示: 输入 'help' 查看支持的命令")
                continue
            
            # 执行操作
            controller.activate_window()
            
            action = parsed.get('action', 'select')
            channels = parsed.get('channels', [])
            confirm = parsed.get('confirm', False)
            
            if action == 'select':
                controller.select_channels(channels, confirm)
            elif action == 'deselect':
                controller.deselect_channels(channels, confirm)
            else:
                # toggle - 简单处理为点击
                for ch in channels:
                    controller.click_channel(ch)
                if confirm:
                    controller.click_ok()
            
            print("✓ 操作完成")
            
        except KeyboardInterrupt:
            print("\n再见!")
            break
        except Exception as e:
            print(f"✗ 错误: {e}")


if __name__ == '__main__':
    main()
