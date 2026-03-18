#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 通道控制器 - 集成 Ollama 和 OpenClaw 风格控制
通过自然语言控制 Qt 通道选择对话框
"""

import sys
import re
import subprocess
import time
import json
import http.client

try:
    import pyautogui
    import pygetwindow as gw
except ImportError:
    print("正在安装必要的依赖...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pyautogui", "pygetwindow"])
    import pyautogui
    import pygetwindow as gw

# 安全配置
pyautogui.FAILSAFE = True  # 鼠标移到左上角停止
pyautogui.PAUSE = 0.1

# 通道复选框的相对位置（基于 486x610 的窗口大小）
CHANNEL_POSITIONS = {
    1: (140, 200),   # ch1 - checkBox
    2: (190, 200),   # ch2 - checkBox_2
    3: (240, 200),   # ch3 - checkBox_3
    4: (300, 200),   # ch4 - checkBox_4
    5: (140, 300),   # ch5 - checkBox_5
    6: (190, 300),   # ch6 - checkBox_6
    7: (240, 300),   # ch7 - checkBox_7
    8: (300, 300),   # ch8 - checkBox_8
}

# 按钮位置
OK_BUTTON_POS = (290, 516)      # 确定按钮
CANCEL_BUTTON_POS = (390, 516)  # 取消按钮

QT_APP_PATH = r"g:\qtlearning\aichanselect\build\unknown-Debug\aichanselect.exe"


class OllamaClient:
    """Ollama API 客户端"""
    
    def __init__(self, host="localhost", port=11434, model="qwen2.5:14b"):
        self.host = host
        self.port = port
        self.model = model
    
    def chat(self, message, system_prompt=None):
        """发送聊天请求到 Ollama"""
        try:
            conn = http.client.HTTPConnection(self.host, self.port, timeout=30)
            
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt or self.get_system_prompt()},
                    {"role": "user", "content": message}
                ],
                "stream": False
            }
            
            headers = {"Content-Type": "application/json"}
            conn.request("POST", "/api/chat", json.dumps(payload), headers)
            
            response = conn.getresponse()
            data = json.loads(response.read().decode())
            conn.close()
            
            return data.get("message", {}).get("content", "")
        except Exception as e:
            print(f"Ollama 请求失败: {e}")
            return None
    
    def get_system_prompt(self):
        """获取系统提示词"""
        return """你是一个 Qt 通道选择控制助手。用户会用自然语言描述他们想要选择的通道。

请分析用户的指令，提取以下信息并以 JSON 格式返回：
{
    "action": "select|deselect|toggle",
    "channels": [1, 2, 3, ...],  // 通道号列表 1-8
    "confirm": true|false        // 是否点击确定
}

示例：
- "打开通道4" -> {"action": "select", "channels": [4], "confirm": false}
- "选择通道1、3、5并确定" -> {"action": "select", "channels": [1,3,5], "confirm": true}
- "勾选所有通道" -> {"action": "select", "channels": [1,2,3,4,5,6,7,8], "confirm": false}
- "取消选择通道2" -> {"action": "deselect", "channels": [2], "confirm": false}
- "全选并确认" -> {"action": "select", "channels": [1,2,3,4,5,6,7,8], "confirm": true}

只返回 JSON，不要其他文字。"""


class QtController:
    """Qt 应用控制器"""
    
    def __init__(self):
        self.window = None
    
    def find_window(self):
        """查找 Qt 对话框窗口"""
        possible_titles = ['Dialog', 'AichanDialog', 'aichanDialog', '通道选择']
        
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
                if any(keyword in win.title for keyword in ['Dialog', '通道', 'Channel']):
                    self.window = win
                    return True
            except:
                pass
        
        return False
    
    def launch_app(self, exe_path=QT_APP_PATH):
        """启动 Qt 应用"""
        try:
            subprocess.Popen(exe_path)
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
        print(f"✓ {'勾选' if check else '取消'} 通道 {channel}")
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
            time.sleep(0.1)
        
        if confirm:
            time.sleep(0.2)
            self.click_ok()
    
    def deselect_channels(self, channels, confirm=False):
        """取消选择指定通道"""
        self.activate_window()
        
        for ch in channels:
            self.click_channel(ch, False)
            time.sleep(0.1)
        
        if confirm:
            time.sleep(0.2)
            self.click_ok()


def parse_command_with_ollama(ollama_client, command):
    """使用 Ollama 解析自然语言命令"""
    response = ollama_client.chat(command)
    
    if not response:
        return None
    
    try:
        # 提取 JSON
        json_match = re.search(r'\{[^}]+\}', response)
        if json_match:
            json_str = json_match.group()
            result = json.loads(json_str)
            return result
    except:
        pass
    
    return None


def parse_command_simple(command):
    """简单命令解析（不使用 AI）"""
    command = command.lower()
    
    result = {
        "action": "select",
        "channels": [],
        "confirm": False
    }
    
    # 检测操作类型
    if any(word in command for word in ['取消', '不选', '关闭', 'deselect']):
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


def main():
    print("=" * 50)
    print("AI 通道控制器")
    print("支持命令: '选择通道4', '打开ch1和ch3', '全选并确定' 等")
    print("输入 'quit' 或 'exit' 退出")
    print("=" * 50)
    
    # 初始化
    controller = QtController()
    use_ollama = True
    
    # 尝试连接 Ollama
    try:
        ollama_client = OllamaClient(model="qwen2.5:14b")
        # 测试连接
        test_response = ollama_client.chat("测试", "你是一个助手。回复'OK'。")
        if test_response:
            print("✓ Ollama 连接成功 (使用模型: qwen2.5:14b)")
        else:
            print("⚠ Ollama 连接失败，将使用简单解析模式")
            use_ollama = False
    except Exception as e:
        print(f"⚠ Ollama 连接失败: {e}")
        print("  将使用简单解析模式")
        use_ollama = False
    
    # 确保 Qt 应用窗口存在
    print("\n正在查找 Qt 应用窗口...")
    if not controller.ensure_window(launch_if_not_found=True):
        print("✗ 无法找到或启动 Qt 应用")
        return
    
    print(f"✓ 找到窗口: {controller.window.title}")
    
    # 主循环
    while True:
        try:
            print("\n" + "-" * 50)
            command = input("请输入命令: ").strip()
            
            if command.lower() in ['quit', 'exit', '退出', 'q']:
                print("再见!")
                break
            
            if not command:
                continue
            
            # 解析命令
            if use_ollama:
                parsed = parse_command_with_ollama(ollama_client, command)
                if not parsed:
                    print("AI 解析失败，使用简单解析...")
                    parsed = parse_command_simple(command)
            else:
                parsed = parse_command_simple(command)
            
            print(f"解析结果: {parsed}")
            
            if not parsed or not parsed.get('channels'):
                print("✗ 未能识别通道号，请重试")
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
