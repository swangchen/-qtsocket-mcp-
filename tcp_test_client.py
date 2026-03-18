#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单TCP客户端 - 用于测试
接收服务器发来的控制消息，不做任何响应
"""

import socket
import json

HOST = "127.0.0.1"
PORT = 8888


def main():
    print(f"连接服务器 {HOST}:{PORT}...")
    
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        client.connect((HOST, PORT))
        print("已连接，等待消息...")
        print("-" * 40)
        
        buffer = ""
        while True:
            data = client.recv(1024)
            if not data:
                print("服务器断开连接")
                break
            
            buffer += data.decode('utf-8')
            
            while '\n' in buffer:
                line, buffer = buffer.split('\n', 1)
                if line:
                    try:
                        msg = json.loads(line)
                        print(f"\n收到消息:")
                        print(f"  类型: {msg.get('type')}")
                        print(f"  动作: {msg.get('action')}")
                        print(f"  通道: {msg.get('channels')}")
                        print(f"  成功: {msg.get('success')}")
                        print(f"  时间: {msg.get('timestamp')}")
                        print("-" * 40)
                    except json.JSONDecodeError:
                        print(f"原始数据: {line}")
    
    except ConnectionRefusedError:
        print("无法连接服务器，请先启动 ai_controller_tcp.py")
    except KeyboardInterrupt:
        print("\n断开连接")
    finally:
        client.close()


if __name__ == '__main__':
    main()
