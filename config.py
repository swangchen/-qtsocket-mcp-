#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网络配置文件
- LOCAL_MODE: 本地模式（单机使用）
- REMOTE_MODE: 远程模式（两台计算机直连）
"""

# 运行模式
MODE = "REMOTE"  # "LOCAL" 或 "REMOTE"

# 本地模式配置
LOCAL_CONFIG = {
    "TCP_HOST": "127.0.0.1",
    "TCP_PORT": 8000,
    "WEB_HOST": "0.0.0.0",
    "WEB_PORT": 5000,
    "OLLAMA_HOST": "localhost",
    "OLLAMA_PORT": 11434,
    "SERVER_IP": "localhost"
}

# 远程模式配置
REMOTE_CONFIG = {
    "TCP_HOST": "0.0.0.0",  # 允许外部连接
    "TCP_PORT": 8000,
    "WEB_HOST": "0.0.0.0",
    "WEB_PORT": 6666,
    "OLLAMA_HOST": "localhost",
    "OLLAMA_PORT": 11434,
    "SERVER_IP": "192.168.1.100"  # 服务器端的IP地址
}

def get_config():
    """获取当前配置"""
    if MODE == "REMOTE":
        return REMOTE_CONFIG
    return LOCAL_CONFIG

# 便捷访问
config = get_config()
