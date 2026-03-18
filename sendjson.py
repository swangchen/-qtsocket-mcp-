#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JSON 命令发送器 - TCP服务器版
- 控制模式：生成JSON命令并发送给客户端
- 对话模式：正常聊天
"""

import json
import http.client
import re
import socket
import threading

# 配置
OLLAMA_MODEL = "llama3.1:8b-instruct-q4_0"
TCP_HOST = "127.0.0.1"
TCP_PORT = 8000

# 控制模式关键词
CONTROL_KEYWORDS = [
    'aistart', 'aistop', '开始采集', '停止采集', '结束采集', '启动', '停止',
    '设备', 'devname', '通道', 'channels', '模式', 'mode',
    '采样', '点数', 'smpcnt', 'smp cnt', '采样率', 'rate',
    '打开板卡', '板卡', '关闭板卡'  # 添加板卡相关关键词
]

# 全局客户端列表
clients = []
# 上一次的参数（用于保留设置）
last_params = {
    "devName": "devpxi2",
    "channels": "ai0",
    "mode": 1,
    "smpCnt": 1000,
    "rate": 100000
}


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
{"mode": "control", "commands": [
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
]}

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
        # 提取JSON，增加更robust的处理
        match = re.search(r'\{[^}]+\}', content)
        if match:
            json_str = match.group()
            # 清理可能的格式问题
            json_str = json_str.replace('\n', ' ').replace('\r', '')
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                # 静默处理，不显示错误
                pass
    except Exception:
        # 静默处理，不显示错误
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
            print(f"[TCP] 已发送给客户端: {client.getpeername()}")
        except Exception as e:
            print(f"[TCP] 发送失败: {e}")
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
    print(f"[TCP] 客户端连接: {addr}")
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
        print(f"[TCP] 客户端断开: {addr}")


def start_tcp_server():
    """启动TCP服务器"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((TCP_HOST, TCP_PORT))
    server.listen(5)
    server.settimeout(1)
    
    print(f"[TCP] 服务器启动: {TCP_HOST}:{TCP_PORT}")
    
    while True:
        try:
            conn, addr = server.accept()
            thread = threading.Thread(target=handle_client, args=(conn, addr))
            thread.daemon = True
            thread.start()
        except socket.timeout:
            continue
        except Exception as e:
            print(f"[TCP] 服务器错误: {e}")
            break


def main():
    print("=" * 60)
    print("JSON 命令发送器 - TCP服务器版")
    print("=" * 60)
    print(f"TCP服务器: {TCP_HOST}:{TCP_PORT}")
    print("控制模式: '启动采集'、'停止采集'、'设置模式为2'")
    print("对话模式: 其他内容直接聊天")
    print("输入 'quit' 退出")
    print("-" * 60)

    # 启动TCP服务器线程
    tcp_thread = threading.Thread(target=start_tcp_server)
    tcp_thread.daemon = True
    tcp_thread.start()

    while True:
        try:
            command = input("\n你: ").strip()
            if command.lower() in ['quit', 'exit', 'q']:
                print("再见！")
                break
            if not command:
                continue

            if is_control_command(command):
                parsed = ollama_parse_json(command)
                if not parsed:
                    print("使用简单解析...")
                    parsed = simple_parse(command)

                if parsed.get("mode") == "chat":
                    reply = ollama_chat(command)
                    print(f"AI: {reply}")
                else:
                    commands = parsed.get("commands", [])
                    if commands:
                        print("[控制] 生成命令:")
                        for cmd in commands:
                            print(f"  - {cmd.get('cmd')}")
                        
                        # 更新上一次的参数
                        if "params" in parsed:
                            global last_params
                            last_params = parsed["params"]
                        
                        # 发送给客户端
                        send_to_clients(commands)
                        print("✓ 发送成功")
                    else:
                        reply = ollama_chat(command)
                        print(f"AI: {reply}")
            else:
                reply = ollama_chat(command)
                print(f"AI: {reply}")

        except KeyboardInterrupt:
            print("\n再见！")
            break


if __name__ == '__main__':
    main()
