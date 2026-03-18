#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 通道控制器 - 智能双模式版
- 控制模式：检测到通道指令时执行操作
- 对话模式：其他内容正常聊天
"""

import subprocess
import json
import http.client
import re
import os

# 配置
EXE_PATH = r"G:\qtlearning\aichanselect\release\aichanselect.exe"
OLLAMA_MODEL = "llama3.1:8b-instruct-q4_0"

# 控制模式关键词
CONTROL_KEYWORDS = ['通道', 'channel', 'ch', '选择', '打开', '关闭', '取消', 
                    '全选', '清除', '重置', '通道号', '第.*个']


def check_exe_exists():
    if not os.path.exists(EXE_PATH):
        print(f"错误：EXE文件不存在 - {EXE_PATH}")
        return False
    return True


def is_control_command(command):
    """判断是否为控制命令"""
    cmd = command.lower()
    for keyword in CONTROL_KEYWORDS:
        if re.search(keyword, cmd):
            return True
    # 检查是否包含数字1-8（可能是通道号）
    if re.search(r'[1-8]', cmd):
        # 且包含操作相关词
        if any(w in cmd for w in ['开', '关', '选', '用', '要', '号']):
            return True
    return False


def ollama_chat(command):
    """普通对话模式"""
    system_prompt = """你是一个友好的AI助手。
用户正在使用一个通道控制程序，但你现在处于对话模式。
如果用户想控制通道，请提醒他们使用类似"打开通道4"的指令。
请用中文简洁回复。"""

    try:
        conn = http.client.HTTPConnection("localhost", 11434, timeout=30)
        payload = {
            "model": OLLAMA_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": command}
            ],
            "stream": False
        }
        conn.request("POST", "/api/chat", json.dumps(payload), {"Content-Type": "application/json"})
        response = conn.getresponse()
        data = json.loads(response.read().decode())
        conn.close()

        content = data.get("message", {}).get("content", "")
        return content.strip()
    except Exception as e:
        return f"[对话出错: {e}]"


def ollama_parse_control(command):
    """解析控制命令"""
    system_prompt = """你是通道控制助手。解析用户指令，返回JSON。

如果是指令相关的，返回：
{"mode": "control", "action": "select|deselect|clear", "channels": [1,2,3...]}

如果不是通道控制指令，返回：
{"mode": "chat"}

规则：
- "选择通道4" / "打开第四个" / "我要用4号" → mode: "control", action: "select", channels: [4]
- "选择1,3,5" / "打开1号3号5号" → mode: "control", action: "select", channels: [1,3,5]
- "全选" / "全部打开" → mode: "control", action: "select", channels: [1,2,3,4,5,6,7,8]
- "关闭通道2" / "取消3号" → mode: "control", action: "deselect", channels: [2]或[3]
- "清除全部" / "重置" → mode: "control", action: "clear", channels: []
- 中文数字：一→1, 二→2, 两→2, 三→3, 四→4, 五→5, 六→6, 七→7, 八→8
- 其他无关内容 → mode: "chat"

只返回JSON，不要其他文字。"""

    try:
        conn = http.client.HTTPConnection("localhost", 11434, timeout=30)
        payload = {
            "model": OLLAMA_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": command}
            ],
            "stream": False
        }
        conn.request("POST", "/api/chat", json.dumps(payload), {"Content-Type": "application/json"})
        response = conn.getresponse()
        data = json.loads(response.read().decode())
        conn.close()

        content = data.get("message", {}).get("content", "")
        match = re.search(r'\{[^}]+\}', content)
        if match:
            return json.loads(match.group())
    except Exception as e:
        print(f"Ollama 错误: {e}")

    return None


def simple_parse(command):
    """简单解析（备用）"""
    cmd = command.lower()
    result = {"mode": "control", "action": "select", "channels": []}

    if any(w in cmd for w in ['清除', '重置', '清空', '全部取消']):
        result["action"] = "clear"
        return result
    if any(w in cmd for w in ['取消', '关', '不要']):
        result["action"] = "deselect"

    if any(w in cmd for w in ['全部', '所有', '全选']):
        result["channels"] = list(range(1, 9))
        return result

    chinese = {'一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8}
    for c, n in chinese.items():
        cmd = cmd.replace(c, str(n))

    numbers = re.findall(r'\d+', cmd)
    result["channels"] = [int(n) for n in numbers if 1 <= int(n) <= 8]
    
    if not result["channels"]:
        result["mode"] = "chat"
    
    return result


def run_exe(action, channels):
    channels = [c for c in channels if isinstance(c, int) and 1 <= c <= 8]
    
    args = []
    if action == "clear":
        args = ["--clear"]
    elif action == "deselect":
        if channels:
            others = list(set(range(1, 9)) - set(channels))
            args = ["--select", ",".join(map(str, others))] if others else ["--clear"]
    elif channels:
        args = ["--select", ",".join(map(str, channels))]
    
    if not args:
        print("无效命令：没有指定有效的通道")
        return False

    cmd = [EXE_PATH] + args
    print(f"执行: {' '.join(cmd)}")

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            print("执行成功")
            return True
        else:
            print(f"执行失败 (返回码: {result.returncode})")
            return False
    except Exception as e:
        print(f"执行异常: {e}")
        return False


def main():
    print("=" * 50)
    print("AI 通道控制器 - 智能双模式")
    print("=" * 50)
    print("控制模式: '打开通道4'、'全选'、'清除'")
    print("对话模式: 其他内容直接聊天")
    print("输入 'quit' 退出")
    print("-" * 50)

    if not check_exe_exists():
        return

    while True:
        command = input("\n你: ").strip()
        if command.lower() in ['quit', 'exit', 'q']:
            print("再见！")
            break
        if not command:
            continue

        # 先判断是否可能是控制命令
        if is_control_command(command):
            # 控制模式
            parsed = ollama_parse_control(command)
            if not parsed:
                parsed = simple_parse(command)

            if parsed.get("mode") == "chat":
                # AI判断不是控制命令，切换到对话
                reply = ollama_chat(command)
                print(f"AI: {reply}")
            else:
                # 执行控制
                channels = parsed.get("channels", [])
                action = parsed.get("action", "select")
                
                if channels or action == "clear":
                    print(f"[控制] {action} 通道 {channels if channels else '全部'}")
                    run_exe(action, channels)
                else:
                    reply = ollama_chat(command)
                    print(f"AI: {reply}")
        else:
            # 对话模式
            reply = ollama_chat(command)
            print(f"AI: {reply}")


if __name__ == '__main__':
    main()
