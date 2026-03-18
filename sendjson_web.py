#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JSON 命令发送器 - Web界面版
- 提供HTML界面控制
- 支持TCP服务器功能
- 集成AI解析
"""

import json
import http.client
import re
import socket
import threading
from flask import Flask, render_template_string, request, jsonify
from config import config

# 配置
OLLAMA_MODEL = "llama3.1:8b-instruct-q4_0"
TCP_HOST = config["TCP_HOST"]
TCP_PORT = config["TCP_PORT"]
SERVER_IP = config["SERVER_IP"]

# 控制模式关键词
CONTROL_KEYWORDS = [
    'aistart', 'aistop', '开始采集', '停止采集', '结束采集', '启动', '停止',
    '设备', 'devname', '通道', 'channels', '模式', 'mode',
    '采样', '点数', 'smpcnt', 'smp cnt', '采样率', 'rate',
    '打开板卡', '板卡', '关闭板卡'  # 添加板卡相关关键词
]

# 全局客户端列表
clients = []
# 全局消息历史
message_history = []
# 上一次的参数（用于保留设置）
last_params = {
    "devName": "devpxi2",
    "channels": "ai0",
    "mode": 1,
    "smpCnt": 1000,
    "rate": 100000
}

# Flask应用
app = Flask(__name__)


def is_control_command(command):
    """判断是否为控制命令"""
    cmd = command.lower()
    for keyword in CONTROL_KEYWORDS:
        if keyword in cmd:
            return True
    return False


def ollama_chat(command):
    """普通对话模式"""
    system_prompt = """你是一个友好的AI助手。
用户正在使用一个JSON命令发送器，但你现在处于对话模式。
如果用户想发送命令，请提醒他们使用类似"设置模式为2，启动采集"的指令。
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
        return data.get("message", {}).get("content", "").strip()
    except Exception as e:
        return f"[对话出错: {e}]"


def ollama_parse_json(command):
    """解析JSON命令"""
    system_prompt = """你是JSON命令解析助手。解析用户指令，返回JSON。

如果是采集相关指令，返回：
{"mode": "control", "commands": 
    {
        "cmd": "aistart|aistop",
        "params": [
            {"devName": "devpxi2"},
            {"channels": "ai0"},
            {"mode": 1},
            {"smpCnt": 1000},
            {"rate": 100000}
        ]
    }
}

如果不是采集指令，返回：
{"mode": "chat"}

规则：
- "启动采集" → 生成 aistart 命令
- "停止采集" → 生成 aistop 命令
- "设置模式为2" → mode: 2
- "采样点数1000" → smpCnt: 1000
- "采样率100000" → rate: 100000
- "通道ai1" → channels: "ai1"
- "设备devpxi3" → devName: "devpxi3"
- 中文数字：一→1, 二→2, 三→3, 四→4, 五→5, 六→6, 七→7, 八→8, 九→9, 十→10

默认值：
- devName: "devpxi2"
- channels: "ai0"
- mode: 1
- smpCnt: 1000
- rate: 100000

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
    cmd = command.lower()
    
    # 检查是否包含停止命令
    if any(w in cmd for w in ['停止', 'aistop', '结束', '关闭板卡']):
        return {
            "mode": "control",
            "commands": [{
                "cmd": "aistop",
                "params": []
            }]
        }
    
    # 检查是否包含控制命令
    if any(w in cmd for w in ['启动', '开始', '打开板卡', '板卡', '设备', '通道', '模式', '采样', 'rate', 'smpcnt']):
        # 使用上一次的参数作为基础
        params = last_params.copy()
        
        # 提取设备名
        dev_match = re.search(r'设备.*?([a-zA-Z0-9_]+)', cmd)
        if dev_match:
            params["devName"] = dev_match.group(1)
        
        # 提取通道（支持多个通道，如 ai0, ai1, ai4）
        ch_matches = re.findall(r'ai\d+', cmd)
        if ch_matches:
            if len(ch_matches) == 1:
                params["channels"] = ch_matches[0]
            else:
                # 多个通道，用逗号分隔
                params["channels"] = ",".join(ch_matches)
        
        # 提取模式
        mode_match = re.search(r'模式.*?([0-9]+)', cmd)
        if mode_match:
            params["mode"] = int(mode_match.group(1))
        
        # 提取采样点数
        smp_match = re.search(r'采样点数?.*?(\d+)', cmd)
        if smp_match:
            params["smpCnt"] = int(smp_match.group(1))
        
        # 提取采样率（支持9k这样的格式）
        rate_match = re.search(r'采样率.*?(\d+)([kK]?)', cmd)
        if rate_match:
            rate = int(rate_match.group(1))
            if rate_match.group(2).lower() == 'k':
                rate *= 1000
            params["rate"] = rate
        
        # 转换为要求的格式
        param_list = [{k: v} for k, v in params.items()]
        
        return {
            "mode": "control",
            "commands": [{
                "cmd": "aistart",
                "params": param_list
            }],
            "params": params
        }
    
    # 默认返回聊天模式
    return {"mode": "chat"}


def send_to_clients(message):
    """发送JSON消息给所有连接的客户端"""
    global clients
    data = json.dumps(message, ensure_ascii=False) + "\n"
    
    disconnected = []
    for client in clients:
        try:
            client.sendall(data.encode('utf-8'))
            log_message(f"[TCP] 已发送给客户端: {client.getpeername()}")
        except Exception as e:
            log_message(f"[TCP] 发送失败: {e}")
            disconnected.append(client)
    
    for client in disconnected:
        clients.remove(client)
        try:
            client.close()
        except:
            pass


def handle_client(conn, addr):
    """处理客户端连接"""
    global clients
    log_message(f"[TCP] 客户端连接: {addr}")
    clients.append(conn)
    
    try:
        while True:
            data = conn.recv(1024)
            if not data:
                break
    except:
        pass
    finally:
        if conn in clients:
            clients.remove(conn)
        conn.close()
        log_message(f"[TCP] 客户端断开: {addr}")


def start_tcp_server():
    """启动TCP服务器"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((TCP_HOST, TCP_PORT))
    server.listen(5)
    server.settimeout(1)
    
    log_message(f"[TCP] 服务器启动: {TCP_HOST}:{TCP_PORT}")
    
    while True:
        try:
            conn, addr = server.accept()
            thread = threading.Thread(target=handle_client, args=(conn, addr))
            thread.daemon = True
            thread.start()
        except socket.timeout:
            continue
        except Exception as e:
            log_message(f"[TCP] 服务器错误: {e}")
            break

def log_message(message):
    """记录消息"""
    global message_history
    message_history.append(message)
    # 限制历史记录长度
    if len(message_history) > 100:
        message_history = message_history[-100:]
    print(message)

# HTML模板
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>JSON 命令发送器</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            text-align: center;
        }
        .input-area {
            margin-bottom: 20px;
        }
        textarea {
            width: 100%;
            height: 100px;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 14px;
        }
        button {
            background-color: #4CAF50;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
            margin-right: 10px;
        }
        button:hover {
            background-color: #45a049;
        }
        .status {
            margin-top: 20px;
            padding: 10px;
            background-color: #f0f0f0;
            border-radius: 4px;
        }
        .history {
            margin-top: 20px;
            max-height: 300px;
            overflow-y: auto;
            border: 1px solid #ddd;
            border-radius: 4px;
            padding: 10px;
        }
        .message {
            margin-bottom: 5px;
            padding: 5px;
            border-bottom: 1px solid #eee;
        }
        .message:last-child {
            border-bottom: none;
        }
        .client-count {
            background-color: #e3f2fd;
            padding: 5px 10px;
            border-radius: 4px;
            margin-bottom: 10px;
        }
        .dropdown {
            margin-top: 20px;
            border: 1px solid #ddd;
            border-radius: 4px;
            overflow: hidden;
        }
        .dropdown-header {
            background-color: #f0f0f0;
            padding: 10px 15px;
            cursor: pointer;
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-weight: bold;
        }
        .dropdown-header:hover {
            background-color: #e0e0e0;
        }
        .dropdown-arrow {
            transition: transform 0.3s;
        }
        .dropdown.open .dropdown-arrow {
            transform: rotate(180deg);
        }
        .dropdown-content {
            max-height: 0;
            overflow: hidden;
            transition: max-height 0.3s ease-out;
            background-color: #f8f9fa;
        }
        .dropdown.open .dropdown-content {
            max-height: 500px;
        }
        .dropdown-content pre {
            margin: 0;
            padding: 15px;
            font-family: 'Consolas', 'Monaco', monospace;
            font-size: 13px;
            line-height: 1.5;
            color: #333;
            white-space: pre-wrap;
            word-wrap: break-word;
        }
        .quick-commands {
            margin-top: 15px;
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
        }
        .quick-btn {
            background-color: #4CAF50;
            color: white;
            border: none;
            padding: 8px 15px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 13px;
            transition: background-color 0.3s;
        }
        .quick-btn:hover {
            background-color: #45a049;
        }
        .quick-btn.stop {
            background-color: #f44336;
        }
        .quick-btn.stop:hover {
            background-color: #da190b;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>JSON 命令发送器</h1>
        
        <div class="client-count">
            <strong>TCP服务器:</strong> {{ tcp_host }}:{{ tcp_port }} | 
            <strong>客户端连接数:</strong> {{ client_count }}
        </div>
        
        <div class="input-area">
            <textarea id="command" placeholder="输入命令，例如：设置模式为2，启动采集"></textarea>
            <br>
            <button onclick="sendCommand()">发送命令</button>
            <button onclick="clearHistory()">清除历史</button>
        </div>
        
        <div class="quick-commands">
            <button class="quick-btn" onclick="quickCommand('打开板卡')">打开板卡</button>
            <button class="quick-btn" onclick="quickCommand('结束采集')">结束采集</button>
            <button class="quick-btn" onclick="quickCommand('关闭板卡')">关闭板卡</button>
            <button class="quick-btn" onclick="quickCommand('设置模式为1')">模式1</button>
            <button class="quick-btn" onclick="quickCommand('设置模式为2')">模式2</button>
            <button class="quick-btn" onclick="quickCommand('设置模式为3')">模式3</button>
            <button class="quick-btn" onclick="quickCommand('设置采样率为8k')">8k采样率</button>
            <button class="quick-btn" onclick="quickCommand('设置采样率为16k')">16k采样率</button>
            <button class="quick-btn" onclick="quickCommand('设置采样率为48k')">48k采样率</button>
            <button class="quick-btn" onclick="quickCommand('设置通道为ai0')">通道ai0</button>
            <button class="quick-btn" onclick="quickCommand('设置通道为ai0,ai1,ai2')">通道0-2</button>
            <button class="quick-btn" onclick="quickCommand('设置通道为ai0,ai2,ai4')">通道0,2,4</button>
        </div>
        
        <div class="status" id="status">
            就绪
        </div>
        
        <div class="dropdown" id="jsonDropdown" style="display: none;">
            <div class="dropdown-header" onclick="toggleDropdown()">
                <span>📋 查看发送的 JSON</span>
                <span class="dropdown-arrow">▼</span>
            </div>
            <div class="dropdown-content">
                <pre id="jsonContent"></pre>
            </div>
        </div>
        
        <div class="history" id="history">
            {% for msg in message_history %}
            <div class="message">{{ msg }}</div>
            {% endfor %}
        </div>
    </div>
    
    <script>
        function toggleDropdown() {
            const dropdown = document.getElementById('jsonDropdown');
            dropdown.classList.toggle('open');
        }
        
        function quickCommand(cmd) {
            document.getElementById('command').value = cmd;
            sendCommand();
        }
        
        function sendCommand() {
            const command = document.getElementById('command').value;
            if (!command) {
                alert('请输入命令');
                return;
            }
            
            document.getElementById('status').textContent = '处理中...';
            document.getElementById('jsonDropdown').style.display = 'none';
            document.getElementById('jsonDropdown').classList.remove('open');
            
            fetch('/api/send', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ command: command })
            })
            .then(response => response.json())
            .then(data => {
                document.getElementById('status').textContent = data.status;
                if (data.json) {
                    document.getElementById('jsonContent').textContent = data.json;
                    document.getElementById('jsonDropdown').style.display = 'block';
                } else {
                    document.getElementById('jsonDropdown').style.display = 'none';
                }
                updateHistory();
            })
            .catch(error => {
                document.getElementById('status').textContent = '错误: ' + error;
                document.getElementById('jsonDropdown').style.display = 'none';
            });
        }
        
        function updateHistory() {
            fetch('/api/history')
            .then(response => response.json())
            .then(data => {
                const historyDiv = document.getElementById('history');
                historyDiv.innerHTML = '';
                data.history.forEach(msg => {
                    const div = document.createElement('div');
                    div.className = 'message';
                    div.textContent = msg;
                    historyDiv.appendChild(div);
                });
                historyDiv.scrollTop = historyDiv.scrollHeight;
            });
        }
        
        function clearHistory() {
            fetch('/api/clear_history')
            .then(response => response.json())
            .then(data => {
                updateHistory();
            });
        }
        
        // 定时更新历史和状态
        setInterval(updateHistory, 2000);
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE, 
                               tcp_host=TCP_HOST, 
                               tcp_port=TCP_PORT, 
                               client_count=len(clients),
                               message_history=message_history)

@app.route('/api/send', methods=['POST'])
def api_send():
    data = request.json
    command = data.get('command', '')
    
    if not command:
        return jsonify({"status": "错误：请输入命令"})
    
    log_message(f"[用户] {command}")
    
    if is_control_command(command):
        parsed = ollama_parse_json(command)
        if not parsed:
            log_message("使用简单解析...")
            parsed = simple_parse(command)

        if parsed.get("mode") == "chat":
            reply = ollama_chat(command)
            log_message(f"[AI] {reply}")
            return jsonify({"status": f"AI: {reply}"})
        else:
            commands = parsed.get("commands", [])
            if commands:
                log_message("[控制] 生成命令:")
                for cmd in commands:
                    log_message(f"  - {cmd.get('cmd')}")
                
                # 显示发送的JSON
                json_str = json.dumps(commands, ensure_ascii=False, indent=2)
                log_message(f"[JSON] 发送内容:\n{json_str}")
                
                # 更新上一次的参数
                if "params" in parsed:
                    global last_params
                    last_params = parsed["params"]
                
                send_to_clients(commands)
                log_message("✓ 发送成功")
                return jsonify({"status": "✓ 发送成功", "json": json_str})
            else:
                reply = ollama_chat(command)
                log_message(f"[AI] {reply}")
                return jsonify({"status": f"AI: {reply}"})
    else:
        reply = ollama_chat(command)
        log_message(f"[AI] {reply}")
        return jsonify({"status": f"AI: {reply}"})

@app.route('/api/history')
def api_history():
    return jsonify({"history": message_history})

@app.route('/api/clear_history')
def api_clear_history():
    global message_history
    message_history = []
    return jsonify({"status": "历史已清除"})

@app.route('/api/status')
def api_status():
    return jsonify({
        "tcp_server": f"{TCP_HOST}:{TCP_PORT}",
        "client_count": len(clients),
        "message_count": len(message_history)
    })


def main():
    # 启动TCP服务器线程
    tcp_thread = threading.Thread(target=start_tcp_server)
    tcp_thread.daemon = True
    tcp_thread.start()
    
    # 启动Flask服务器
    log_message(f"[Web] 服务器启动:")
    log_message(f"  - 本地访问: http://localhost:5000")
    log_message(f"  - 远程访问: http://{SERVER_IP}:5000")
    log_message(f"[TCP] 服务器监听: {TCP_HOST}:{TCP_PORT}")
    app.run(host='0.0.0.0', port=5000, debug=False)


if __name__ == '__main__':
    main()
