#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Qt 通道选择器模拟器
用 tkinter 模拟 Qt 界面，用于测试 AI 控制器
"""

import tkinter as tk
from tkinter import ttk
import datetime

class QtSimulator:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AI通道选择器")
        self.root.geometry("486x610")
        self.root.resizable(False, False)
        
        # 通道复选框
        self.checkboxes = {}
        self.channel_vars = {}
        
        self.setup_ui()
        
    def setup_ui(self):
        # 状态标签
        self.status_label = tk.Label(
            self.root, 
            text="等待操作...", 
            font=("Arial", 14, "bold"),
            fg="gray"
        )
        self.status_label.pack(pady=20)
        
        # 第一组通道 (CH1-CH4)
        group1 = tk.LabelFrame(self.root, text="GroupBox", font=("Arial", 10))
        group1.pack(pady=10, padx=20, fill="x")
        
        frame1 = tk.Frame(group1)
        frame1.pack(pady=10)
        
        for i in range(1, 5):
            var = tk.BooleanVar()
            self.channel_vars[i] = var
            cb = tk.Checkbutton(
                frame1, 
                text=f"ch{i}", 
                variable=var,
                command=lambda ch=i: self.on_channel_changed(ch)
            )
            cb.pack(side=tk.LEFT, padx=10)
            self.checkboxes[i] = cb
        
        # 第二组通道 (CH5-CH8)
        group2 = tk.LabelFrame(self.root, text="GroupBox", font=("Arial", 10))
        group2.pack(pady=10, padx=20, fill="x")
        
        frame2 = tk.Frame(group2)
        frame2.pack(pady=10)
        
        for i in range(5, 9):
            var = tk.BooleanVar()
            self.channel_vars[i] = var
            cb = tk.Checkbutton(
                frame2, 
                text=f"ch{i}", 
                variable=var,
                command=lambda ch=i: self.on_channel_changed(ch)
            )
            cb.pack(side=tk.LEFT, padx=10)
            self.checkboxes[i] = cb
        
        # 输出文本框
        output_frame = tk.Frame(self.root)
        output_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        tk.Label(output_frame, text="输出日志:", font=("Arial", 10)).pack(anchor="w")
        
        self.output_text = tk.Text(
            output_frame, 
            height=8, 
            width=50,
            state="disabled",
            bg="#f0f0f0"
        )
        self.output_text.pack(fill="both", expand=True)
        
        # 按钮
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=20)
        
        tk.Button(
            button_frame, 
            text="确定", 
            width=10,
            command=self.on_ok
        ).pack(side=tk.LEFT, padx=10)
        
        tk.Button(
            button_frame, 
            text="取消", 
            width=10,
            command=self.on_cancel
        ).pack(side=tk.LEFT, padx=10)
        
    def on_channel_changed(self, channel):
        """通道状态变化时调用"""
        is_checked = self.channel_vars[channel].get()
        action = "打开" if is_checked else "关闭"
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        
        log_message = f"[{timestamp}] {action}了 CH{channel}"
        self.append_output(log_message)
        self.update_status()
        
    def update_status(self):
        """更新状态标签"""
        selected = [f"CH{i}" for i in range(1, 9) if self.channel_vars[i].get()]
        
        if not selected:
            self.status_label.config(text="未选择任何通道", fg="gray")
        else:
            self.status_label.config(
                text=f"当前选择: {', '.join(selected)}", 
                fg="green"
            )
    
    def append_output(self, message):
        """添加输出日志"""
        self.output_text.config(state="normal")
        self.output_text.insert("end", message + "\n")
        self.output_text.see("end")
        self.output_text.config(state="disabled")
        
    def on_ok(self):
        """确定按钮"""
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        selected = [f"CH{i}" for i in range(1, 9) if self.channel_vars[i].get()]
        
        if selected:
            self.append_output(f"[{timestamp}] 点击确定 - 选择了: {', '.join(selected)}")
        else:
            self.append_output(f"[{timestamp}] 点击确定 - 未选择任何通道")
            
    def on_cancel(self):
        """取消按钮"""
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.append_output(f"[{timestamp}] 点击取消")
        self.root.quit()
        
    def get_window_position(self):
        """获取窗口位置"""
        self.root.update_idletasks()
        x = self.root.winfo_x()
        y = self.root.winfo_y()
        return (x, y)
    
    def is_channel_checked(self, channel):
        """检查通道是否被选中"""
        return self.channel_vars.get(channel, tk.BooleanVar()).get()
    
    def check_channel(self, channel, check=True):
        """设置通道状态"""
        if channel in self.channel_vars:
            self.channel_vars[channel].set(check)
            self.on_channel_changed(channel)
    
    def run(self):
        """运行应用"""
        self.root.mainloop()


def main():
    app = QtSimulator()
    app.run()


if __name__ == '__main__':
    main()
