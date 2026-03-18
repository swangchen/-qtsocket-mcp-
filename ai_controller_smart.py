#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 通道控制器 - 智能版本 (Ollama + 命令行)
支持模糊、口语化的自然语言指令
"""

import subprocess
import json
import http.client
import sys
import re

# 配置
EXE_PATH = r"G:\qtlearning\aichanselect\build\unknown-Debug\aichanselect.exe"
OLLAMA_HOST = "localhost"
OLLAMA_PORT = 11434
OLLAMA_MODEL = "qwen2.5:14b"  # 可以换成其他模型


class OllamaClient:
    """Ollama API 客户端"""
    
    def __init__(self, host=OLLAMA_HOST, port=OLLAMA_PORT, model=OLLAMA_MODEL):
        self.host = host
        self.port = port
        self.model = model
        self.available = self._check_connection()
    
    def _check_connection(self):
        """检查 Ollama 是否可用"""
        try:
            conn = http.client.HTTPConnection(self.host, self.port, timeout=2)
            conn.request("GET", "/api/tags")
            response = conn.getresponse()
            conn.close()
            return response.status == 200
        except:
            return False
    
    def chat(self, message, system_prompt=None):
        """发送聊天请求到 Ollama"""
        try:
            conn = http.client.HTTPConnection(self.host, self.port, timeout=10)
            
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt or self._get_system_prompt()},
                    {"role": "user", "content": message}
                ],
                "stream": False,
                "options": {
                    "temperature": 0.3,  # 低温度，更确定性的输出
                    "num_predict": 100   # 限制输出长度
                }
            }
            
            headers = {"Content-Type": "application/json"}
            conn.request("POST", "/api/chat", json.dumps(payload), headers)
            
            response = conn.getresponse()
            data = json.loads(response.read().decode())
            conn.close()
            
            return data.get("message", {}).get("content", "")
        except Exception as e:
            print(f"⚠ Ollama 请求失败: {e}")
            return None
    
    def _get_system_prompt(self):
        """获取系统提示词 - 这是关键！"""
        return """你是一个智能通道控制助手。用户会用自然语言、口语化、甚至模糊的方式描述他们想要控制的通道。

你的任务是理解用户的意图，提取以下信息并以 JSON 格式返回：
{
    "action": "select|deselect|clear|list",
    "channels": [1, 2, 3, ...],  // 通道号列表 1-8，如果没有具体通道则为空数组
    "reasoning": "你的理解过程"
}

理解规则：
1. **选择通道**：
   - "选择通道4" → action: "select", channels: [4]
   - "打开ch1和ch3" → action: "select", channels: [1,3]
   - "我要用1号3号5号" → action: "select", channels: [1,3,5]
   - "帮我开一下第四个" → action: "select", channels: [4]
   - "把2,4,6打开" → action: "select", channels: [2,4,6]

2. **全选**：
   - "勾选所有通道" → action: "select", channels: [1,2,3,4,5,6,7,8]
   - "全部给我打开" → action: "select", channels: [1,2,3,4,5,6,7,8]
   - "全选" → action: "select", channels: [1,2,3,4,5,6,7,8]
   - "所有通道都要" → action: "select", channels: [1,2,3,4,5,6,7,8]

3. **取消选择**：
   - "取消选择通道2" → action: "deselect", channels: [2]
   - "把第2个关掉" → action: "deselect", channels: [2]
   - "关闭ch4" → action: "deselect", channels: [4]
   - "不要3号了" → action: "deselect", channels: [3]

4. **清除全部**：
   - "清除所有选择" → action: "clear", channels: []
   - "全部取消" → action: "clear", channels: []
   - "重置" → action: "clear", channels: []

5. **查询状态**：
   - "查看当前状态" → action: "list", channels: []
   - "现在选了哪些" → action: "list", channels: []

重要提示：
- 用户可能有口误、语序混乱，抓住关键词（数字、"开"/"关"/"选"/"取消"/"全部"等）
- 中文数字也要识别："一"→1, "二"→2, "两"→2, "三"→3, "四"→4 等
- 如果用户说"除了3号都要"，解析为 channels: [1,2,4,5,6,7,8]

只返回 JSON，不要其他文字。"""


class ChannelController:
    """通道控制器"""
    
    def __init__(self):
        self.ollama = OllamaClient()
        if self.ollama.available:
            print(f"✓ Ollama 连接成功 (模型: {OLLAMA_MODEL})")
        else:
            print(f"⚠ Ollama 连接失败，将使用简单解析模式")
    
    def parse_with_ollama(self, command):
        """使用 Ollama 解析命令"""
        response = self.ollama.chat(command)
        
        if not response:
            return None
        
        try:
            # 提取 JSON
            json_match = re.search(r'\{[^}]+\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                result = json.loads(json_str)
                return result
        except Exception as e:
            print(f"解析 JSON 失败: {e}")
            print(f"原始响应: {response}")
        
        return None
    
    def parse_simple(self, command):
        """简单解析（备用）"""
        command = command.lower()
        
        result = {
            "action": "select",
            "channels": [],
            "reasoning": "简单解析"
        }
        
        # 检测操作类型
        if any(word in command for word in ['取消', '关', '不要', '清除', '清空']):
            if any(word in command for word in ['全部', '所有', 'all']):
                result["action"] = "clear"
            else:
                result["action"] = "deselect"
        elif any(word in command for word in ['查看', '查询', '状态', '哪些']):
            result["action"] = "list"
        
        # 检测全选
        if any(word in command for word in ['全部', '所有', 'all', '全选', '都要']):
            result["channels"] = list(range(1, 9))
            return result
        
        # 提取数字（包括中文数字）
        chinese_nums = {'一': 1, '二': 2, '两': 2, '三': 3, '四': 4, 
                       '五': 5, '六': 6, '七': 7, '八': 8, '1': 1, 
                       '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8}
        
        # 匹配 "第X个"、"X号"、"chX"、"通道X" 等
        patterns = [
            r'第\s*([12345678一二两三四五六七八])\s*个',
            r'([12345678一二两三四五六七八])\s*号',
            r'(?:ch|通道)\s*([12345678])',
            r'[^\d]([12345678])[^\d]',  # 单独的数字
        ]
        
        found_channels = set()
        for pattern in patterns:
            matches = re.findall(pattern, command, re.IGNORECASE)
            for m in matches:
                if m in chinese_nums:
                    found_channels.add(chinese_nums[m])
                elif m.isdigit():
                    found_channels.add(int(m))
        
        result["channels"] = sorted(list(found_channels))
        return result
    
    def execute(self, parsed):
        """执行命令"""
        action = parsed.get("action", "select")
        channels = parsed.get("channels", [])
        
        # 构建命令行参数
        if action == "clear":
            args = ["--clear"]
        elif action == "list":
            args = ["--list"]
        elif action == "deselect":
            # 先清除，再选择剩下的（简化处理）
            # 实际应该维护状态，这里先简单处理
            if channels:
                print(f"取消选择: {channels}")
                # 由于没有单独取消的接口，这里需要特殊处理
                # 暂时用 --select 选择其他通道来模拟
                all_channels = set(range(1, 9))
                remaining = all_channels - set(channels)
                if remaining:
                    args = ["--select", ",".join(map(str, sorted(remaining)))]
                else:
                    args = ["--clear"]
            else:
                args = ["--clear"]
        else:  # select
            if channels:
                args = ["--select", ",".join(map(str, channels))]
            else:
                print("✗ 没有指定通道")
                return False
        
        # 调用 exe
        return self._run_exe(args)
    
    def _run_exe(self, args):
        """运行 exe"""
        cmd = [EXE_PATH] + args
        print(f"执行: {' '.join(cmd)}")
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                print("✓ 执行成功")
                if result.stdout:
                    print(result.stdout)
            else:
                print(f"✗ 执行失败 (返回码: {result.returncode})")
                if result.stderr:
                    print(result.stderr)
            return result.returncode == 0
        except Exception as e:
            print(f"✗ 错误: {e}")
            return False
    
    def process_command(self, command):
        """处理用户命令"""
        print(f"\n用户输入: {command}")
        
        # 尝试用 Ollama 解析
        if self.ollama.available:
            print("使用 Ollama 解析...")
            parsed = self.parse_with_ollama(command)
            if parsed:
                print(f"AI 理解: {parsed.get('reasoning', '无解释')}")
        else:
            parsed = None
        
        # 如果 Ollama 失败，使用简单解析
        if not parsed:
            print("使用简单解析...")
            parsed = self.parse_simple(command)
        
        print(f"解析结果: {parsed}")
        
        # 执行
        return self.execute(parsed)


def print_help():
    """打印帮助"""
    print("""
┌─────────────────────────────────────────────────────────┐
│              AI 通道控制器 - 智能版本                    │
│         支持模糊、口语化的自然语言指令                   │
├─────────────────────────────────────────────────────────┤
│  示例指令:                                               │
│    "帮我开一下第四个"           → 选择通道4              │
│    "我要用1号3号5号"            → 选择通道1,3,5          │
│    "全部给我打开"               → 全选                   │
│    "把第2个关掉"                → 取消选择通道2          │
│    "除了3号都要"                → 选择1,2,4,5,6,7,8      │
│    "查看当前状态"               → 查询状态               │
│    "清除所有选择"               → 清空                   │
├─────────────────────────────────────────────────────────┤
│  输入 'quit' 或 'exit' 退出                             │
└─────────────────────────────────────────────────────────┘
""")


def main():
    print_help()
    
    controller = ChannelController()
    
    while True:
        try:
            command = input("\n请输入指令: ").strip()
            
            if command.lower() in ['quit', 'exit', '退出', 'q']:
                print("再见!")
                break
            
            if not command:
                continue
            
            if command in ['help', '帮助', '?']:
                print_help()
                continue
            
            # 处理命令
            controller.process_command(command)
            
        except KeyboardInterrupt:
            print("\n再见!")
            break
        except Exception as e:
            print(f"✗ 错误: {e}")


if __name__ == '__main__':
    main()
