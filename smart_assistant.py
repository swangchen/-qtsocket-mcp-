#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能采集控制助手 - 客户端
- 连接到远程服务器
- 提供现代化AI对话界面
- 集成多模型选择
"""

import json
import http.client
import re
import socket
import threading
from flask import Flask, render_template_string, request, jsonify
from datetime import datetime

# 运行模式: "LOCAL" 或 "REMOTE"
MODE = "REMOTE"

# 本地模式配置
LOCAL_CONFIG = {
    "SERVER_IP": "127.0.0.1",
    "SERVER_PORT": 6666
}

# 远程模式配置
REMOTE_CONFIG = {
    "SERVER_IP": "192.168.10.159",
    "SERVER_PORT": 6666
}

# 根据模式选择配置
if MODE == "LOCAL":
    SERVER_IP = LOCAL_CONFIG["SERVER_IP"]
    SERVER_PORT = LOCAL_CONFIG["SERVER_PORT"]
else:
    SERVER_IP = REMOTE_CONFIG["SERVER_IP"]
    SERVER_PORT = REMOTE_CONFIG["SERVER_PORT"]

# 可用模型列表
AVAILABLE_MODELS = [
    {"id": "llama3.1:8b-instruct-q4_0", "name": "Llama 3.1 8B (推荐)", "size": "4.7GB"},
    {"id": "qwen2.5:14b", "name": "Qwen 2.5 14B", "size": "9.0GB"},
    {"id": "deepseek-r1:7b", "name": "DeepSeek R1 7B", "size": "4.7GB"},
]

# 当前选择的模型
CURRENT_MODEL = "llama3.1:8b-instruct-q4_0"

# 控制模式关键词
CONTROL_KEYWORDS = [
    'aistart', 'aistop', 'aostart', 'aostop',
    '开始采集', '停止采集', '结束采集', '启动采集',
    '使能输出', '关闭输出', '启动输出', '停止输出',
    '设备', 'devname', '通道', 'channels', '模式', 'mode',
    '采样', '点数', 'smpcnt', 'smp cnt', '采样率', 'rate',
    '输出', '频率', 'freq', '电压', 'volt',
    '板卡', '采集板卡', '输出板卡'
]

# 全局消息历史
message_history = []

# AI采集参数
last_ai_params = {
    "devName": "devpxi5",
    "channels": "ai0",
    "mode": 1,
    "smpCnt": 1000,
    "rate": 100000
}

# AO输出参数
last_ao_params = {
    "devName": "devpxi7",
    "channels": "ao0",
    "mode": 1,
    "freq": 1,
    "volt": 5
}

# Flask应用
app = Flask(__name__)

# 静态文件处理
app.static_folder = '.'


def is_control_command(command):
    """判断是否为控制命令"""
    cmd = command.lower()
    for keyword in CONTROL_KEYWORDS:
        if keyword in cmd:
            return True
    return False


def ollama_chat(command, system_prompt=None):
    """AI对话"""
    default_prompt = """你是智能采集控制助手，一个专业、友好的AI助手。

你的职责：
1. 帮助用户控制数据采集设备(AI)和输出设备(AO)
2. 解答关于采集和输出参数的问题
3. 提供专业的建议和引导

回复风格：
- 简洁明了，避免冗长
- 专业但友好
- 适时提供操作建议
- 如果用户说的内容与设备控制无关，温和地引导回正题

支持的命令类型：

【AI采集设备】
- 开始采集/启动采集：开始数据采集
- 结束采集/停止采集：停止数据采集
- 设置采样模式：设置采集模式(1-3)
- 设置采样率：设置采样频率(如8k, 16k, 48k)
- 设置采样通道：选择采集通道(如ai0, ai1, ai0,ai2,ai4)
- 设置采样点数：设置采集点数
- 采样设备：设置采集设备名(如devpxi5)

【AO输出设备】
- 使能输出/启动输出：开始信号输出
- 关闭输出/停止输出：停止信号输出
- 设置输出模式：设置输出模式(1-3)
- 设置输出频率：设置输出频率
- 设置输出电压：设置输出电压
- 设置输出通道：选择输出通道(如ao0, ao1)
- 输出设备：设置输出设备名"""

    try:
        conn = http.client.HTTPConnection("localhost", 11434, timeout=30)
        payload = {
            "model": CURRENT_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt or default_prompt},
                {"role": "user", "content": command}
            ],
            "stream": False
        }
        conn.request("POST", "/api/chat", json.dumps(payload), {"Content-Type": "application/json"})
        response = conn.getresponse()
        data = json.loads(response.read().decode())
        conn.close()
        return data.get("message", {}).get("content", "").strip()
    except Exception as e:
        return f"抱歉，AI服务暂时不可用：{str(e)}"


def ollama_parse_json(command):
    """解析JSON命令"""
    system_prompt = """你是JSON命令解析助手。解析用户指令，返回JSON。

【AI采集命令】
如果是采集相关指令，返回：
{"mode": "control", "device": "ai", "commands": [{"cmd": "aistart|aistop|aiset", "params": [...]}]}

【AO输出命令】
如果是输出相关指令，返回：
{"mode": "control", "device": "ao", "commands": [{"cmd": "aostart|aostop|aoset", "params": [...]}]}

如果不是控制指令，返回：
{"mode": "chat"}

规则：

【AI采集】
- "开始采集"/"启动采集" → aistart（启动设备）
- "结束采集"/"停止采集" → aistop（停止设备）
- "设置采集板卡为devpxi9"/"设置采样设备为devpxi3" → aiset（只设置参数，不启动）
- "设置采样模式为2" → aiset, mode: 2
- "采样点数1000" → smpCnt: 1000
- "采样率100000" → rate: 100000
- "采样通道ai1" → channels: "ai1"
- "采样设备devpxi3"/"采集板卡devpxi3" → devName: "devpxi3"

【AO输出】
- "使能输出"/"启动输出" → aostart（启动设备）
- "关闭输出"/"停止输出" → aostop（停止设备）
- "设置输出板卡为devpxi9"/"设置输出设备为devpxi3" → aoset（只设置参数，不启动）
- "设置输出模式为2" → aoset, mode: 2
- "输出频率1" → freq: 1
- "输出电压5" → volt: 5
- "输出通道ao1" → channels: "ao1"
- "输出设备devpxi3"/"输出板卡devpxi3" → devName: "devpxi3"

重要：如果用户只是设置参数（如"设置采集板卡为devpxi9"），使用aiset/aoset，不要使用aistart/aostart。

只返回JSON，不要其他文字。"""

    try:
        conn = http.client.HTTPConnection("localhost", 11434, timeout=30)
        payload = {
            "model": CURRENT_MODEL,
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
            json_str = match.group()
            json_str = json_str.replace('\n', ' ').replace('\r', '')
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                pass
    except Exception:
        pass

    return None


def simple_parse(command):
    """简单解析（备用）"""
    global last_ai_params, last_ao_params
    cmd = command.lower()

    # 判断是AO输出还是AI采集
    is_ao = any(w in cmd for w in ['输出', 'ao', '使能', '频率', '电压', 'freq', 'volt'])
    is_ai = any(w in cmd for w in ['采集', 'ai', '采样', 'rate', 'smpcnt', '板卡'])

    # AO输出命令
    if is_ao:
        # 停止输出
        if any(w in cmd for w in ['关闭输出', '停止输出', 'aostop']):
            return {
                "mode": "control",
                "device": "ao",
                "commands": [{"cmd": "aostop", "params": []}],
                "params": last_ao_params
            }

        # 启动输出
        if any(w in cmd for w in ['使能输出', '启动输出', 'aostart']):
            params = last_ao_params.copy()
            parse_ao_params(cmd, params)
            param_list = [{k: v} for k, v in params.items()]
            return {
                "mode": "control",
                "device": "ao",
                "commands": [{"cmd": "aostart", "params": param_list}],
                "params": params
            }

        # 设置输出参数（不启动）
        if any(w in cmd for w in ['输出设备', '输出通道', '输出模式', '输出频率', '输出电压', '输出板卡']):
            params = last_ao_params.copy()
            parse_ao_params(cmd, params)
            param_list = [{k: v} for k, v in params.items()]
            return {
                "mode": "control",
                "device": "ao",
                "commands": [{"cmd": "aoset", "params": param_list}],
                "params": params
            }

    # AI采集命令
    elif is_ai:
        # 停止采集
        if any(w in cmd for w in ['结束采集', '停止采集', 'aistop']):
            return {
                "mode": "control",
                "device": "ai",
                "commands": [{"cmd": "aistop", "params": []}],
                "params": last_ai_params
            }

        # 启动采集
        if any(w in cmd for w in ['开始采集', '启动采集', 'aistart']):
            params = last_ai_params.copy()
            parse_ai_params(cmd, params)
            param_list = [{k: v} for k, v in params.items()]
            return {
                "mode": "control",
                "device": "ai",
                "commands": [{"cmd": "aistart", "params": param_list}],
                "params": params
            }

        # 设置采集参数（不启动）
        if any(w in cmd for w in ['采样设备', '采样通道', '采样模式', '采样率', '采样点数', '采集板卡', '采样板卡']):
            params = last_ai_params.copy()
            parse_ai_params(cmd, params)
            param_list = [{k: v} for k, v in params.items()]
            return {
                "mode": "control",
                "device": "ai",
                "commands": [{"cmd": "aiset", "params": param_list}],
                "params": params
            }

    return {"mode": "chat"}


def parse_ai_params(cmd, params):
    """解析AI采集参数"""
    # 采样设备/采集板卡
    dev_match = re.search(r'(?:采样设备|采集板卡|采样板卡)(?:为)?\s*([a-zA-Z0-9_]+)', cmd)
    if dev_match:
        params["devName"] = dev_match.group(1)

    # 采样通道
    ch_matches = re.findall(r'ai\d+', cmd)
    if ch_matches:
        params["channels"] = ch_matches[0] if len(ch_matches) == 1 else ",".join(ch_matches)

    # 采样模式
    mode_match = re.search(r'采样模式(?:为)?\s*([0-9]+)', cmd)
    if mode_match:
        params["mode"] = int(mode_match.group(1))

    # 采样点数
    smp_match = re.search(r'采样点数(?:为)?\s*(\d+)', cmd)
    if smp_match:
        params["smpCnt"] = int(smp_match.group(1))

    # 采样率
    rate_match = re.search(r'采样率(?:为)?\s*(\d+)([kK]?)', cmd)
    if rate_match:
        rate = int(rate_match.group(1))
        if rate_match.group(2).lower() == 'k':
            rate *= 1000
        params["rate"] = rate


def parse_ao_params(cmd, params):
    """解析AO输出参数"""
    # 输出设备/输出板卡
    dev_match = re.search(r'(?:输出设备|输出板卡)(?:为)?\s*([a-zA-Z0-9_]+)', cmd)
    if dev_match:
        params["devName"] = dev_match.group(1)

    # 输出通道
    ch_matches = re.findall(r'ao\d+', cmd)
    if ch_matches:
        params["channels"] = ch_matches[0] if len(ch_matches) == 1 else ",".join(ch_matches)

    # 输出模式
    mode_match = re.search(r'输出模式(?:为)?\s*([0-9]+)', cmd)
    if mode_match:
        params["mode"] = int(mode_match.group(1))

    # 输出频率
    freq_match = re.search(r'输出频率(?:为)?\s*(\d+)', cmd)
    if freq_match:
        params["freq"] = int(freq_match.group(1))

    # 输出电压
    volt_match = re.search(r'输出电压(?:为)?\s*(\d+)', cmd)
    if volt_match:
        params["volt"] = int(volt_match.group(1))


def send_to_server(message):
    """发送JSON消息给服务器"""
    try:
        print(f"\n📤 发送命令到服务器 {SERVER_IP}:{SERVER_PORT}")
        print(f"   命令: {json.dumps(message, ensure_ascii=False, indent=2)}")

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        sock.connect((SERVER_IP, SERVER_PORT))

        data = json.dumps(message, ensure_ascii=False) + "\n"
        print(f"   发送数据: {data.strip()}")

        sock.sendall(data.encode('utf-8'))
        sock.close()

        print("   ✅ 发送成功")
        return True
    except Exception as e:
        print(f"   ❌ 发送失败: {str(e)}")
        return False


def add_message(role, content):
    """添加消息到历史"""
    global message_history
    message_history.append({
        "role": role,
        "content": content,
        "time": datetime.now().strftime("%H:%M:%S")
    })
    if len(message_history) > 100:
        message_history = message_history[-100:]


# HTML模板 - 现代AI对话界面
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>智能采集控制助手</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        
        .main-container {
            width: 100%;
            max-width: 1400px;
            height: 90vh;
            background: #fff;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            display: flex;
            overflow: hidden;
        }
        
        .chat-panel {
            flex: 1;
            display: flex;
            flex-direction: column;
            border-right: 1px solid #e9ecef;
        }
        
        .json-panel {
            width: 400px;
            display: flex;
            flex-direction: column;
            background: #1e1e1e;
        }
        
        .chat-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px 30px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .chat-header h1 {
            font-size: 24px;
            font-weight: 600;
        }
        
        .chat-header .subtitle {
            font-size: 13px;
            opacity: 0.9;
            margin-top: 5px;
        }
        
        .model-selector {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .model-selector label {
            font-size: 14px;
            opacity: 0.9;
        }
        
        .model-selector select {
            padding: 8px 15px;
            border-radius: 8px;
            border: none;
            background: rgba(255,255,255,0.2);
            color: white;
            font-size: 14px;
            cursor: pointer;
        }
        
        .model-selector select option {
            color: #333;
        }
        
        .json-header {
            background: #2d2d2d;
            color: #fff;
            padding: 15px 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .json-header h2 {
            font-size: 16px;
            font-weight: 600;
        }
        
        .json-header .copy-btn {
            padding: 6px 12px;
            border-radius: 6px;
            border: none;
            background: #667eea;
            color: white;
            font-size: 12px;
            cursor: pointer;
        }
        
        .json-header .copy-btn:hover {
            background: #5a6fd6;
        }
        
        .chat-messages {
            flex: 1;
            overflow-y: auto;
            padding: 20px 30px;
            background: #f8f9fa;
        }
        
        .json-content {
            flex: 1;
            overflow-y: auto;
            padding: 20px;
            font-family: 'Consolas', 'Monaco', monospace;
            font-size: 13px;
            line-height: 1.6;
            color: #d4d4d4;
            white-space: pre-wrap;
            word-wrap: break-word;
        }
        
        .json-empty {
            flex: 1;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            color: #666;
        }
        
        .json-empty-icon {
            font-size: 48px;
            margin-bottom: 15px;
            opacity: 0.5;
        }
        
        .json-empty-text {
            font-size: 14px;
            opacity: 0.7;
        }
        
        .message {
            margin-bottom: 20px;
            display: flex;
            gap: 15px;
            animation: fadeIn 0.3s ease;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        .message.user {
            flex-direction: row-reverse;
        }
        
        .message-avatar {
            width: 40px;
            height: 40px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 18px;
            flex-shrink: 0;
        }
        
        .message.assistant .message-avatar {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        
        .message.user .message-avatar {
            background: #e9ecef;
            color: #495057;
        }
        
        .message-content {
            max-width: 70%;
            padding: 15px 20px;
            border-radius: 18px;
            line-height: 1.6;
            font-size: 15px;
        }
        
        .message.assistant .message-content {
            background: white;
            color: #333;
            box-shadow: 0 2px 10px rgba(0,0,0,0.08);
            border-bottom-left-radius: 5px;
        }
        
        .message.user .message-content {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-bottom-right-radius: 5px;
        }
        
        .message-time {
            font-size: 11px;
            opacity: 0.6;
            margin-top: 5px;
        }
        
        .chat-input-area {
            padding: 20px 30px;
            background: white;
            border-top: 1px solid #e9ecef;
        }
        
        .quick-actions {
            display: flex;
            gap: 8px;
            margin-bottom: 15px;
            flex-wrap: wrap;
        }
        
        .quick-btn {
            padding: 8px 16px;
            border: 1px solid #dee2e6;
            background: white;
            border-radius: 20px;
            font-size: 13px;
            cursor: pointer;
            transition: all 0.2s;
            color: #495057;
        }
        
        .quick-btn:hover {
            background: #667eea;
            color: white;
            border-color: #667eea;
        }
        
        .quick-btn.stop {
            border-color: #dc3545;
            color: #dc3545;
        }
        
        .quick-btn.stop:hover {
            background: #dc3545;
            color: white;
        }
        
        .input-wrapper {
            display: flex;
            gap: 10px;
            align-items: flex-end;
        }
        
        .chat-input {
            flex: 1;
            padding: 15px 20px;
            border: 2px solid #e9ecef;
            border-radius: 25px;
            font-size: 15px;
            resize: none;
            outline: none;
            font-family: inherit;
            max-height: 120px;
            transition: border-color 0.2s;
        }
        
        .chat-input:focus {
            border-color: #667eea;
        }
        
        .send-btn {
            width: 50px;
            height: 50px;
            border-radius: 50%;
            border: none;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            font-size: 20px;
            cursor: pointer;
            transition: transform 0.2s, box-shadow 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        
        .send-btn:hover {
            transform: scale(1.05);
            box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
        }
        
        .send-btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        
        .typing-indicator {
            display: none;
            padding: 15px 20px;
            background: white;
            border-radius: 18px;
            width: fit-content;
            box-shadow: 0 2px 10px rgba(0,0,0,0.08);
        }
        
        .typing-indicator.show {
            display: block;
        }
        
        .typing-dots {
            display: flex;
            gap: 5px;
        }
        
        .typing-dots span {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #667eea;
            animation: typing 1.4s infinite;
        }
        
        .typing-dots span:nth-child(2) { animation-delay: 0.2s; }
        .typing-dots span:nth-child(3) { animation-delay: 0.4s; }
        
        @keyframes typing {
            0%, 60%, 100% { transform: translateY(0); }
            30% { transform: translateY(-10px); }
        }
        
        .status-bar {
            padding: 8px 30px;
            background: #f8f9fa;
            border-top: 1px solid #e9ecef;
            font-size: 12px;
            color: #6c757d;
            display: flex;
            justify-content: space-between;
        }
        
        .status-indicator {
            display: flex;
            align-items: center;
            gap: 5px;
        }
        
        .status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #28a745;
        }
        
        .status-dot.error {
            background: #dc3545;
        }
    </style>
</head>
<body>
    <div class="main-container">
        <div class="chat-panel">
            <div class="chat-header">
                <div>
                    <h1>
                    <img src="/static/logo.jpg" alt="智能采集控制助手" style="height: 40px; vertical-align: middle; margin-right: 10px;">
                    智能采集控制助手
                </h1>
                    <div class="subtitle">AI驱动的数据采集控制系统</div>
                </div>
                <div class="model-selector">
                    <label>模型：</label>
                    <select id="modelSelect" onchange="changeModel()">
                        {% for model in models %}
                        <option value="{{ model.id }}" {% if model.id == current_model %}selected{% endif %}>
                            {{ model.name }}
                        </option>
                        {% endfor %}
                    </select>
                </div>
            </div>
            
            <div class="chat-messages" id="chatMessages">
                <div class="message assistant">
                    <div class="message-avatar">
                        <img src="/static/logo.jpg" alt="Assistant" style="width: 30px; height: 30px; border-radius: 50%; object-fit: cover;">
                    </div>
                    <div class="message-content">
                        您好！我是智能采集控制助手。我可以帮您控制采集和输出设备，支持以下操作：
                        <br><br>
                        📊 <strong>AI采集设备</strong><br>
                        • 开始采集 / 结束采集<br>
                        • 设置采样模式(1-3)<br>
                        • 设置采样率、采样点数<br>
                        • 设置采样通道(ai0, ai1...)<br>
                        • 采样设备(devpxi5)<br>
                        <br>
                        📤 <strong>AO输出设备</strong><br>
                        • 使能输出 / 关闭输出<br>
                        • 设置输出模式(1-3)<br>
                        • 设置输出频率、输出电压<br>
                        • 设置输出通道(ao0, ao1...)<br>
                        • 输出设备(devpxi5)<br>
                        <br>
                        请问有什么可以帮您的吗？
                    </div>
                </div>
            </div>
        
        <div class="chat-input-area">
            <div class="quick-actions">
                <button class="quick-btn" onclick="quickSend('开始采集')">开始采集</button>
                <button class="quick-btn stop" onclick="quickSend('结束采集')">结束采集</button>
                <button class="quick-btn" onclick="quickSend('设置采样模式为1')">采样模式1</button>
                <button class="quick-btn" onclick="quickSend('设置采样模式为2')">采样模式2</button>
                <button class="quick-btn" onclick="quickSend('设置采样率为8k')">8k采样率</button>
                <button class="quick-btn" onclick="quickSend('设置采样率为16k')">16k采样率</button>
            </div>
            <div class="quick-actions">
                <button class="quick-btn" onclick="quickSend('使能输出')">使能输出</button>
                <button class="quick-btn stop" onclick="quickSend('关闭输出')">关闭输出</button>
                <button class="quick-btn" onclick="quickSend('设置输出模式为1')">输出模式1</button>
                <button class="quick-btn" onclick="quickSend('设置输出模式为2')">输出模式2</button>
                <button class="quick-btn" onclick="quickSend('设置输出频率为1')">频率1Hz</button>
                <button class="quick-btn" onclick="quickSend('设置输出电压为5')">电压5V</button>
            </div>
            
            <div class="input-wrapper">
                <textarea class="chat-input" id="userInput" placeholder="输入您的指令或问题..." rows="1" onkeydown="handleKeyDown(event)"></textarea>
                <button class="send-btn" id="sendBtn" onclick="sendMessage()">
                    ➤
                </button>
            </div>
        </div>
        
        <div class="status-bar">
            <div class="status-indicator">
                <span class="status-dot" id="statusDot"></span>
                <span id="statusText">已连接到服务器 {{ server_ip }}:{{ server_port }}</span>
            </div>
            <div>
                <span id="messageCount">消息数: 0</span>
            </div>
        </div>
        </div>
        
        <div class="json-panel">
            <div class="json-header">
                <h2>📋 JSON 命令</h2>
                <button class="copy-btn" onclick="copyJson()">复制</button>
            </div>
            <div class="json-content" id="jsonContent">
                <div class="json-empty">
                    <div class="json-empty-icon">📄</div>
                    <div class="json-empty-text">发送命令后，JSON将显示在这里</div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        const chatMessages = document.getElementById('chatMessages');
        const userInput = document.getElementById('userInput');
        const sendBtn = document.getElementById('sendBtn');
        const jsonContent = document.getElementById('jsonContent');
        
        // 自动调整输入框高度
        userInput.addEventListener('input', function() {
            this.style.height = 'auto';
            this.style.height = Math.min(this.scrollHeight, 120) + 'px';
        });
        
        // 处理回车发送
        function handleKeyDown(event) {
            if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                sendMessage();
            }
        }
        
        // 快捷发送
        function quickSend(text) {
            userInput.value = text;
            sendMessage();
        }
        
        // 切换模型
        function changeModel() {
            const model = document.getElementById('modelSelect').value;
            fetch('/api/change_model', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({model: model})
            });
        }
        
        // 复制JSON
        function copyJson() {
            const text = jsonContent.innerText;
            navigator.clipboard.writeText(text).then(() => {
                const btn = document.querySelector('.copy-btn');
                btn.innerText = '已复制!';
                setTimeout(() => btn.innerText = '复制', 1500);
            });
        }
        
        // 添加消息到界面
        function addMessage(role, content) {
            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${role}`;
            
            const avatar = role === 'assistant' ? '<img src="/static/logo.jpg" alt="Assistant" style="width: 30px; height: 30px; border-radius: 50%; object-fit: cover;">' : '<span style="font-size: 24px;">👤</span>';
            const time = new Date().toLocaleTimeString('zh-CN', {hour: '2-digit', minute: '2-digit'});
            
            messageDiv.innerHTML = `
                <div class="message-avatar">${avatar}</div>
                <div class="message-content">
                    ${content}
                    <div class="message-time">${time}</div>
                </div>
            `;
            
            chatMessages.appendChild(messageDiv);
            chatMessages.scrollTop = chatMessages.scrollHeight;
            
            // 更新消息计数
            const count = chatMessages.querySelectorAll('.message').length;
            document.getElementById('messageCount').textContent = `消息数: ${count}`;
        }
        
        // 更新JSON面板
        function updateJsonPanel(jsonStr) {
            jsonContent.innerHTML = `<pre style="margin:0;white-space:pre-wrap;word-wrap:break-word;">${jsonStr}</pre>`;
        }
        
        // 显示/隐藏加载动画
        function showTyping(show) {
            const existing = document.querySelector('.typing-indicator');
            if (existing) existing.remove();
            
            if (show) {
                const typingDiv = document.createElement('div');
                typingDiv.className = 'message assistant';
                typingDiv.innerHTML = `
                    <div class="message-avatar">
                      <img src="/logo.jpg">
                    </div>
                    <div class="typing-indicator show">
                        <div class="typing-dots">
                            <span></span><span></span><span></span>
                        </div>
                    </div>
                `;
                chatMessages.appendChild(typingDiv);
                chatMessages.scrollTop = chatMessages.scrollHeight;
            }
        }
        
        // 发送消息
        async function sendMessage() {
            const message = userInput.value.trim();
            if (!message) return;
            
            // 添加用户消息
            addMessage('user', message);
            userInput.value = '';
            userInput.style.height = 'auto';
            
            // 禁用发送按钮
            sendBtn.disabled = true;
            showTyping(true);
            
            try {
                const response = await fetch('/api/chat', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({message: message})
                });
                
                const data = await response.json();
                
                showTyping(false);
                
                // 添加AI回复
                addMessage('assistant', data.reply);
                
                // 如果有JSON数据，显示在右侧面板
                if (data.json) {
                    updateJsonPanel(data.json);
                }
                
                // 更新状态
                if (data.success) {
                    document.getElementById('statusDot').classList.remove('error');
                } else {
                    document.getElementById('statusDot').classList.add('error');
                }
                
            } catch (error) {
                showTyping(false);
                addMessage('assistant', '抱歉，发生了错误：' + error.message);
                document.getElementById('statusDot').classList.add('error');
            }
            
            sendBtn.disabled = false;
            userInput.focus();
        }
        
        // 加载历史消息
        function loadHistory() {
            fetch('/api/history')
                .then(response => response.json())
                .then(data => {
                    chatMessages.innerHTML = '';
                    // 添加欢迎消息
                    addMessage('assistant', `您好！我是智能采集控制助手。我可以帮您控制采集和输出设备，支持以下操作：\n\n📊 AI采集设备\n• 开始采集 / 结束采集\n• 设置采样模式(1-3)\n• 设置采样率、采样点数\n• 设置采样通道(ai0, ai1...)\n• 采样设备(devpxi5)\n\n📤 AO输出设备\n• 使能输出 / 关闭输出\n• 设置输出模式(1-3)\n• 设置输出频率、输出电压\n• 设置输出通道(ao0, ao1...)\n• 输出设备(devpxi5)\n\n请问有什么可以帮您的吗？`);
                    
                    // 添加历史消息
                    data.history.forEach(msg => {
                        addMessage(msg.role, msg.content);
                    });
                });
        }
        
        // 初始化
        loadHistory();
        userInput.focus();
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE,
                               server_ip=SERVER_IP,
                               server_port=SERVER_PORT,
                               models=AVAILABLE_MODELS,
                               current_model=CURRENT_MODEL)

@app.route('/api/chat', methods=['POST'])
def api_chat():
    global last_ai_params, last_ao_params, CURRENT_MODEL

    data = request.json
    message = data.get('message', '')

    if not message:
        return jsonify({"reply": "请输入内容", "success": False})

    print(f"\n\n🔔 收到用户消息: {message}")

    add_message("user", message)

    if is_control_command(message):
        print("✅ 识别为控制命令")
        parsed = ollama_parse_json(message)
        print(f"📋 Ollama解析结果: {parsed}")

        if not parsed:
            print("⚠️  Ollama解析失败，使用备用解析")
            parsed = simple_parse(message)
            print(f"📋 备用解析结果: {parsed}")

        if parsed.get("mode") == "chat":
            print("💬 解析为对话模式")
            reply = ollama_chat(message)
            add_message("assistant", reply)
            return jsonify({"reply": reply, "success": True})
        else:
            commands = parsed.get("commands", [])
            device_type = parsed.get("device", "ai")
            print(f"📡 解析结果 - 命令: {commands}, 设备: {device_type}")

            if commands:
                cmd = commands[0]
                cmd_type = cmd.get("cmd", "")
                print(f"🚀 执行命令: {cmd_type}")

                # 更新参数
                if "params" in parsed:
                    if device_type == "ai":
                        last_ai_params = parsed["params"]
                        print(f"🔧 更新AI参数: {last_ai_params}")
                    else:
                        last_ao_params = parsed["params"]
                        print(f"🔧 更新AO参数: {last_ao_params}")

                # 生成友好的回复
                if cmd_type == "aistart":
                    params = last_ai_params
                    reply = f"✅ 已启动AI采集设备\n\n"
                    reply += f"📋 当前配置：\n"
                    reply += f"• 采样设备：{params['devName']}\n"
                    reply += f"• 采样通道：{params['channels']}\n"
                    reply += f"• 采样模式：{params['mode']}\n"
                    reply += f"• 采样点数：{params['smpCnt']}\n"
                    reply += f"• 采样率：{params['rate']} Hz\n\n"
                    reply += "命令已发送到服务器，设备正在启动中..."
                elif cmd_type == "aistop":
                    reply = "✅ 已发送停止采集命令\n\nAI采集设备正在停止中..."
                elif cmd_type == "aiset":
                    params = last_ai_params
                    reply = f"✅ 已更新AI采集参数\n\n"
                    reply += f"📋 当前配置：\n"
                    reply += f"• 采样设备：{params['devName']}\n"
                    reply += f"• 采样通道：{params['channels']}\n"
                    reply += f"• 采样模式：{params['mode']}\n"
                    reply += f"• 采样点数：{params['smpCnt']}\n"
                    reply += f"• 采样率：{params['rate']} Hz\n\n"
                    reply += "参数已保存，下次启动采集时生效。"
                elif cmd_type == "aostart":
                    params = last_ao_params
                    reply = f"✅ 已启动AO输出设备\n\n"
                    reply += f"📋 当前配置：\n"
                    reply += f"• 输出设备：{params['devName']}\n"
                    reply += f"• 输出通道：{params['channels']}\n"
                    reply += f"• 输出模式：{params['mode']}\n"
                    reply += f"• 输出频率：{params['freq']} Hz\n"
                    reply += f"• 输出电压：{params['volt']} V\n\n"
                    reply += "命令已发送到服务器，设备正在启动中..."
                elif cmd_type == "aostop":
                    reply = "✅ 已发送关闭输出命令\n\nAO输出设备正在停止中..."
                elif cmd_type == "aoset":
                    params = last_ao_params
                    reply = f"✅ 已更新AO输出参数\n\n"
                    reply += f"📋 当前配置：\n"
                    reply += f"• 输出设备：{params['devName']}\n"
                    reply += f"• 输出通道：{params['channels']}\n"
                    reply += f"• 输出模式：{params['mode']}\n"
                    reply += f"• 输出频率：{params['freq']} Hz\n"
                    reply += f"• 输出电压：{params['volt']} V\n\n"
                    reply += "参数已保存，下次启动输出时生效。"
                else:
                    reply = f"✅ 已执行命令：{cmd_type}"

                # 发送到服务器
                success = send_to_server(cmd)

                json_str = json.dumps(cmd, ensure_ascii=False, indent=2)
                add_message("assistant", reply)

                return jsonify({
                    "reply": reply,
                    "json": json_str,
                    "success": success
                })
            else:
                reply = ollama_chat(message)
                add_message("assistant", reply)
                return jsonify({"reply": reply, "success": True})
    else:
        # 非控制命令，进行对话
        reply = ollama_chat(message)
        add_message("assistant", reply)
        return jsonify({"reply": reply, "success": True})

@app.route('/api/change_model', methods=['POST'])
def api_change_model():
    global CURRENT_MODEL
    data = request.json
    model = data.get('model')
    if model:
        CURRENT_MODEL = model
        return jsonify({"success": True, "model": model})
    return jsonify({"success": False})

@app.route('/api/history')
def api_history():
    return jsonify({"history": message_history})

def main():
    print("=" * 60)
    print("🤖 智能采集控制助手 - 客户端")
    print("=" * 60)
    print(f"� 运行模式: {'🏠 本地测试' if MODE == 'LOCAL' else '🌐 远程连接'}")
    print(f"�📡 连接服务器: {SERVER_IP}:{SERVER_PORT}")
    print(f"🌐 Web界面: http://localhost:5000")
    print(f"🧠 当前模型: {CURRENT_MODEL}")
    print("=" * 60)

    if MODE == "LOCAL":
        print("\n💡 本地测试模式:")
        print("  1. 请先运行: python local_test_server.py")
        print("  2. 然后访问: http://localhost:5000")
        print("  3. 发送命令会在测试服务器控制台显示\n")

    app.run(host='0.0.0.0', port=5000, debug=False)


if __name__ == '__main__':
    main()
