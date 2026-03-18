#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 通道控制器 - 命令行版本
通过调用 exe 的命令行参数控制通道
"""

import subprocess
import re
import sys

# exe 路径
EXE_PATH = r"G:\qtlearning\aichanselect\build\unknown-Debug\aichanselect.exe"


def run_exe(args):
    """运行 exe 并传递参数"""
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


def parse_command(command):
    """解析自然语言命令"""
    command = command.lower().strip()
    
    # 全选
    if any(word in command for word in ['全部', '所有', 'all', '全选']):
        return ['--all']
    
    # 清除
    if any(word in command for word in ['清除', '清空', 'clear', '取消全部']):
        return ['--clear']
    
    # 选择特定通道
    # 提取数字
    numbers = re.findall(r'(?:ch|通道)?(\d+)', command, re.IGNORECASE)
    channels = [int(n) for n in numbers if 1 <= int(n) <= 8]
    
    if channels:
        channels_str = ','.join(map(str, channels))
        return ['--select', channels_str]
    
    return None


def print_help():
    """打印帮助"""
    print("""
┌─────────────────────────────────────────────────┐
│         AI 通道控制器 - 命令行版本               │
│         通过调用 exe 控制通道                   │
├─────────────────────────────────────────────────┤
│  支持命令:                                       │
│    选择通道4          →  aichanselect.exe --select 4    │
│    打开ch1和ch3       →  aichanselect.exe --select 1,3  │
│    勾选所有通道       →  aichanselect.exe --all         │
│    清除所有选择       →  aichanselect.exe --clear       │
├─────────────────────────────────────────────────┤
│  输入 'quit' 或 'exit' 退出                     │
└─────────────────────────────────────────────────┘
""")


def main():
    print_help()
    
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
            args = parse_command(command)
            
            if args is None:
                print("✗ 未能识别命令")
                print("提示: 输入 'help' 查看支持的命令")
                continue
            
            # 执行命令
            run_exe(args)
            
        except KeyboardInterrupt:
            print("\n再见!")
            break
        except Exception as e:
            print(f"✗ 错误: {e}")


if __name__ == '__main__':
    main()
