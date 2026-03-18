#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地测试服务器
- 模拟远程服务器
- 接收JSON命令并打印
- 用于本地测试
"""

import socket
import json
import threading
from datetime import datetime

# 配置
LOCAL_HOST = "127.0.0.1"
LOCAL_PORT = 6666

# 全局变量
clients = []
message_log = []


def handle_client(conn, addr):
    """处理客户端连接"""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ 客户端连接: {addr}")
    clients.append(conn)
    
    buffer = ""
    try:
        while True:
            data = conn.recv(4096)
            if not data:
                break
            
            buffer += data.decode('utf-8')
            
            # 处理完整的JSON消息（以换行符分隔）
            while '\n' in buffer:
                line, buffer = buffer.split('\n', 1)
                if line.strip():
                    try:
                        message = json.loads(line)
                        handle_message(message, addr)
                    except json.JSONDecodeError as e:
                        print(f"[{datetime.now().strftime('%H:%M:%S')}] ❌ JSON解析错误: {e}")
    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ❌ 连接错误: {e}")
    finally:
        if conn in clients:
            clients.remove(conn)
        conn.close()
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 🔌 客户端断开: {addr}")


def handle_message(message, addr):
    """处理接收到的消息"""
    timestamp = datetime.now().strftime('%H:%M:%S')
    
    print(f"\n{'='*60}")
    print(f"[{timestamp}] 📩 收到来自 {addr} 的消息:")
    print(f"{'='*60}")
    
    if isinstance(message, list):
        for i, cmd in enumerate(message, 1):
            print(f"\n命令 {i}:")
            print(f"  类型: {cmd.get('cmd', '未知')}")
            if cmd.get('params'):
                print(f"  参数:")
                for param in cmd.get('params', []):
                    for key, value in param.items():
                        print(f"    • {key}: {value}")
    else:
        print(json.dumps(message, ensure_ascii=False, indent=2))
    
    print(f"{'='*60}\n")
    
    # 记录消息
    message_log.append({
        "time": timestamp,
        "from": str(addr),
        "message": message
    })


def start_server():
    """启动服务器"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((LOCAL_HOST, LOCAL_PORT))
    server.listen(5)
    
    print("=" * 60)
    print("🏠 本地测试服务器")
    print("=" * 60)
    print(f"📡 监听地址: {LOCAL_HOST}:{LOCAL_PORT}")
    print(f"⏰ 启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    print("\n💡 提示:")
    print("  - 此服务器用于本地测试")
    print("  - 接收到的JSON命令会打印在控制台")
    print("  - 按 Ctrl+C 停止服务器")
    print("\n等待连接...\n")
    
    try:
        while True:
            conn, addr = server.accept()
            thread = threading.Thread(target=handle_client, args=(conn, addr))
            thread.daemon = True
            thread.start()
    except KeyboardInterrupt:
        print("\n\n服务器已停止")
    finally:
        server.close()


if __name__ == '__main__':
    start_server()
