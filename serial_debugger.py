#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
桌面串口调试软件
功能：串口通信、数据收发、参数配置
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import serial
import serial.tools.list_ports
import threading
import time
import datetime
import json
import os

class SerialDebugger:
    def __init__(self, root):
        self.root = root
        self.root.title("串口调试助手 v1.0")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        # 串口对象
        self.serial_port = None
        self.is_connected = False
        self.receive_thread = None
        self.stop_thread = False
        
        # 数据统计
        self.tx_count = 0
        self.rx_count = 0
        
        # 创建界面
        self.create_widgets()
        self.update_port_list()
        
        # 绑定关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 左侧控制面板
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        
        # 右侧数据显示区域
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self.create_control_panel(left_frame)
        self.create_data_panel(right_frame)
        
    def create_control_panel(self, parent):
        """创建控制面板"""
        # 串口配置组
        config_group = ttk.LabelFrame(parent, text="串口配置")
        config_group.pack(fill=tk.X, pady=(0, 10))
        
        # 串口选择
        ttk.Label(config_group, text="串口:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(config_group, textvariable=self.port_var, width=15)
        self.port_combo.grid(row=0, column=1, padx=5, pady=2)
        
        # 刷新按钮
        ttk.Button(config_group, text="刷新", command=self.update_port_list, width=8).grid(row=0, column=2, padx=5, pady=2)
        
        # 波特率
        ttk.Label(config_group, text="波特率:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.baudrate_var = tk.StringVar(value="9600")
        baudrate_combo = ttk.Combobox(config_group, textvariable=self.baudrate_var, width=15)
        baudrate_combo['values'] = ('1200', '2400', '4800', '9600', '19200', '38400', '57600', '115200', '230400', '460800', '921600')
        baudrate_combo.grid(row=1, column=1, columnspan=2, padx=5, pady=2, sticky=tk.W)
        
        # 数据位
        ttk.Label(config_group, text="数据位:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        self.databits_var = tk.StringVar(value="8")
        databits_combo = ttk.Combobox(config_group, textvariable=self.databits_var, width=15)
        databits_combo['values'] = ('5', '6', '7', '8')
        databits_combo.grid(row=2, column=1, columnspan=2, padx=5, pady=2, sticky=tk.W)
        
        # 停止位
        ttk.Label(config_group, text="停止位:").grid(row=3, column=0, sticky=tk.W, padx=5, pady=2)
        self.stopbits_var = tk.StringVar(value="1")
        stopbits_combo = ttk.Combobox(config_group, textvariable=self.stopbits_var, width=15)
        stopbits_combo['values'] = ('1', '1.5', '2')
        stopbits_combo.grid(row=3, column=1, columnspan=2, padx=5, pady=2, sticky=tk.W)
        
        # 校验位
        ttk.Label(config_group, text="校验位:").grid(row=4, column=0, sticky=tk.W, padx=5, pady=2)
        self.parity_var = tk.StringVar(value="None")
        parity_combo = ttk.Combobox(config_group, textvariable=self.parity_var, width=15)
        parity_combo['values'] = ('None', 'Even', 'Odd', 'Mark', 'Space')
        parity_combo.grid(row=4, column=1, columnspan=2, padx=5, pady=2, sticky=tk.W)
        
        # 连接按钮
        self.connect_btn = ttk.Button(config_group, text="连接", command=self.toggle_connection)
        self.connect_btn.grid(row=5, column=0, columnspan=3, padx=5, pady=10, sticky=tk.EW)
        
        # 发送配置组
        send_group = ttk.LabelFrame(parent, text="发送配置")
        send_group.pack(fill=tk.X, pady=(0, 10))
        
        # 发送格式
        self.send_format_var = tk.StringVar(value="ASCII")
        ttk.Radiobutton(send_group, text="ASCII", variable=self.send_format_var, value="ASCII").pack(anchor=tk.W, padx=5)
        ttk.Radiobutton(send_group, text="HEX", variable=self.send_format_var, value="HEX").pack(anchor=tk.W, padx=5)
        
        # 自动换行
        self.auto_newline_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(send_group, text="自动换行", variable=self.auto_newline_var).pack(anchor=tk.W, padx=5)
        
        # 接收配置组
        recv_group = ttk.LabelFrame(parent, text="接收配置")
        recv_group.pack(fill=tk.X, pady=(0, 10))
        
        # 接收格式
        self.recv_format_var = tk.StringVar(value="ASCII")
        ttk.Radiobutton(recv_group, text="ASCII", variable=self.recv_format_var, value="ASCII").pack(anchor=tk.W, padx=5)
        ttk.Radiobutton(recv_group, text="HEX", variable=self.recv_format_var, value="HEX").pack(anchor=tk.W, padx=5)
        
        # 显示时间戳
        self.show_timestamp_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(recv_group, text="显示时间戳", variable=self.show_timestamp_var).pack(anchor=tk.W, padx=5)
        
        # 统计信息组
        stats_group = ttk.LabelFrame(parent, text="统计信息")
        stats_group.pack(fill=tk.X, pady=(0, 10))
        
        self.tx_label = ttk.Label(stats_group, text="发送: 0 字节")
        self.tx_label.pack(anchor=tk.W, padx=5, pady=2)
        
        self.rx_label = ttk.Label(stats_group, text="接收: 0 字节")
        self.rx_label.pack(anchor=tk.W, padx=5, pady=2)
        
        # 清零按钮
        ttk.Button(stats_group, text="清零", command=self.clear_stats).pack(padx=5, pady=5)
        
        # 操作按钮组
        ops_group = ttk.LabelFrame(parent, text="操作")
        ops_group.pack(fill=tk.X)
        
        ttk.Button(ops_group, text="清空接收区", command=self.clear_receive).pack(fill=tk.X, padx=5, pady=2)
        ttk.Button(ops_group, text="保存日志", command=self.save_log).pack(fill=tk.X, padx=5, pady=2)
        ttk.Button(ops_group, text="加载配置", command=self.load_config).pack(fill=tk.X, padx=5, pady=2)
        ttk.Button(ops_group, text="保存配置", command=self.save_config).pack(fill=tk.X, padx=5, pady=2)
        
    def create_data_panel(self, parent):
        """创建数据显示面板"""
        # 接收数据区域
        recv_frame = ttk.LabelFrame(parent, text="接收数据")
        recv_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.receive_text = scrolledtext.ScrolledText(recv_frame, height=20, state=tk.DISABLED)
        self.receive_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 发送数据区域
        send_frame = ttk.LabelFrame(parent, text="发送数据")
        send_frame.pack(fill=tk.X)
        
        # 发送输入框和按钮
        input_frame = ttk.Frame(send_frame)
        input_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.send_entry = ttk.Entry(input_frame)
        self.send_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.send_entry.bind('<Return>', lambda e: self.send_data())
        
        self.send_btn = ttk.Button(input_frame, text="发送", command=self.send_data)
        self.send_btn.pack(side=tk.RIGHT)
        
        # 常用命令
        cmd_frame = ttk.Frame(send_frame)
        cmd_frame.pack(fill=tk.X, padx=5, pady=(0, 5))
        
        ttk.Button(cmd_frame, text="AT", command=lambda: self.quick_send("AT")).pack(side=tk.LEFT, padx=2)
        ttk.Button(cmd_frame, text="AT+GMR", command=lambda: self.quick_send("AT+GMR")).pack(side=tk.LEFT, padx=2)
        ttk.Button(cmd_frame, text="清空", command=lambda: self.send_entry.delete(0, tk.END)).pack(side=tk.RIGHT, padx=2)
        
    def update_port_list(self):
        """更新串口列表"""
        ports = [port.device for port in serial.tools.list_ports.comports()]
        self.port_combo['values'] = ports
        if ports and not self.port_var.get():
            self.port_var.set(ports[0])
            
    def toggle_connection(self):
        """切换连接状态"""
        if not self.is_connected:
            self.connect_serial()
        else:
            self.disconnect_serial()
            
    def connect_serial(self):
        """连接串口"""
        try:
            port = self.port_var.get()
            if not port:
                messagebox.showerror("错误", "请选择串口")
                return
                
            baudrate = int(self.baudrate_var.get())
            databits = int(self.databits_var.get())
            
            stopbits_map = {'1': serial.STOPBITS_ONE, '1.5': serial.STOPBITS_ONE_POINT_FIVE, '2': serial.STOPBITS_TWO}
            stopbits = stopbits_map[self.stopbits_var.get()]
            
            parity_map = {'None': serial.PARITY_NONE, 'Even': serial.PARITY_EVEN, 'Odd': serial.PARITY_ODD, 
                         'Mark': serial.PARITY_MARK, 'Space': serial.PARITY_SPACE}
            parity = parity_map[self.parity_var.get()]
            
            self.serial_port = serial.Serial(
                port=port,
                baudrate=baudrate,
                bytesize=databits,
                stopbits=stopbits,
                parity=parity,
                timeout=0.1
            )
            
            self.is_connected = True
            self.connect_btn.config(text="断开")
            
            # 启动接收线程
            self.stop_thread = False
            self.receive_thread = threading.Thread(target=self.receive_data, daemon=True)
            self.receive_thread.start()
            
            self.log_message(f"串口 {port} 连接成功")
            
        except Exception as e:
            messagebox.showerror("连接失败", f"无法连接串口: {str(e)}")
            
    def disconnect_serial(self):
        """断开串口"""
        try:
            self.stop_thread = True
            if self.receive_thread and self.receive_thread.is_alive():
                self.receive_thread.join(timeout=1)
                
            if self.serial_port and self.serial_port.is_open:
                port_name = self.serial_port.port
                self.serial_port.close()
                self.log_message(f"串口 {port_name} 已断开")
                
            self.is_connected = False
            self.connect_btn.config(text="连接")
            
        except Exception as e:
            messagebox.showerror("断开失败", f"断开串口时出错: {str(e)}")
            
    def receive_data(self):
        """接收数据线程"""
        while not self.stop_thread and self.serial_port and self.serial_port.is_open:
            try:
                if self.serial_port.in_waiting > 0:
                    data = self.serial_port.read(self.serial_port.in_waiting)
                    if data:
                        self.rx_count += len(data)
                        self.process_received_data(data)
                        
                time.sleep(0.01)  # 避免CPU占用过高
                
            except Exception as e:
                self.log_message(f"接收数据错误: {str(e)}")
                break
                
    def process_received_data(self, data):
        """处理接收到的数据"""
        try:
            timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3] if self.show_timestamp_var.get() else ""
            
            if self.recv_format_var.get() == "ASCII":
                try:
                    text = data.decode('utf-8', errors='replace')
                except:
                    text = data.decode('gbk', errors='replace')
            else:  # HEX
                text = ' '.join([f'{b:02X}' for b in data])
                
            display_text = f"[{timestamp}] RX: {text}" if timestamp else f"RX: {text}"
            
            # 在主线程中更新UI
            self.root.after(0, self.update_receive_display, display_text)
            self.root.after(0, self.update_stats)
            
        except Exception as e:
            self.root.after(0, self.log_message, f"处理接收数据错误: {str(e)}")
            
    def update_receive_display(self, text):
        """更新接收显示区域"""
        self.receive_text.config(state=tk.NORMAL)
        self.receive_text.insert(tk.END, text + "\n")
        self.receive_text.see(tk.END)
        self.receive_text.config(state=tk.DISABLED)
        
    def send_data(self):
        """发送数据"""
        if not self.is_connected or not self.serial_port:
            messagebox.showwarning("警告", "请先连接串口")
            return
            
        text = self.send_entry.get()
        if not text:
            return
            
        try:
            if self.send_format_var.get() == "ASCII":
                data = text.encode('utf-8')
                if self.auto_newline_var.get():
                    data += b'\r\n'
            else:  # HEX
                # 移除空格并转换为字节
                hex_str = text.replace(' ', '')
                if len(hex_str) % 2 != 0:
                    messagebox.showerror("错误", "HEX数据长度必须为偶数")
                    return
                data = bytes.fromhex(hex_str)
                
            self.serial_port.write(data)
            self.tx_count += len(data)
            
            # 显示发送的数据
            timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3] if self.show_timestamp_var.get() else ""
            display_text = f"[{timestamp}] TX: {text}" if timestamp else f"TX: {text}"
            self.update_receive_display(display_text)
            
            self.send_entry.delete(0, tk.END)
            self.update_stats()
            
        except Exception as e:
            messagebox.showerror("发送失败", f"发送数据时出错: {str(e)}")
            
    def quick_send(self, command):
        """快速发送命令"""
        self.send_entry.delete(0, tk.END)
        self.send_entry.insert(0, command)
        self.send_data()
        
    def update_stats(self):
        """更新统计信息"""
        self.tx_label.config(text=f"发送: {self.tx_count} 字节")
        self.rx_label.config(text=f"接收: {self.rx_count} 字节")
        
    def clear_stats(self):
        """清零统计"""
        self.tx_count = 0
        self.rx_count = 0
        self.update_stats()
        
    def clear_receive(self):
        """清空接收区"""
        self.receive_text.config(state=tk.NORMAL)
        self.receive_text.delete(1.0, tk.END)
        self.receive_text.config(state=tk.DISABLED)
        
    def log_message(self, message):
        """记录日志消息"""
        timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
        log_text = f"[{timestamp}] {message}"
        self.update_receive_display(log_text)
        
    def save_log(self):
        """保存日志"""
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
            )
            if filename:
                content = self.receive_text.get(1.0, tk.END)
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(content)
                messagebox.showinfo("成功", "日志保存成功")
        except Exception as e:
            messagebox.showerror("错误", f"保存日志失败: {str(e)}")
            
    def save_config(self):
        """保存配置"""
        try:
            config = {
                'port': self.port_var.get(),
                'baudrate': self.baudrate_var.get(),
                'databits': self.databits_var.get(),
                'stopbits': self.stopbits_var.get(),
                'parity': self.parity_var.get(),
                'send_format': self.send_format_var.get(),
                'recv_format': self.recv_format_var.get(),
                'auto_newline': self.auto_newline_var.get(),
                'show_timestamp': self.show_timestamp_var.get()
            }
            
            filename = filedialog.asksaveasfilename(
                defaultextension=".json",
                filetypes=[("配置文件", "*.json"), ("所有文件", "*.*")]
            )
            if filename:
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(config, f, indent=2, ensure_ascii=False)
                messagebox.showinfo("成功", "配置保存成功")
        except Exception as e:
            messagebox.showerror("错误", f"保存配置失败: {str(e)}")
            
    def load_config(self):
        """加载配置"""
        try:
            filename = filedialog.askopenfilename(
                filetypes=[("配置文件", "*.json"), ("所有文件", "*.*")]
            )
            if filename:
                with open(filename, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    
                # 应用配置
                self.port_var.set(config.get('port', ''))
                self.baudrate_var.set(config.get('baudrate', '9600'))
                self.databits_var.set(config.get('databits', '8'))
                self.stopbits_var.set(config.get('stopbits', '1'))
                self.parity_var.set(config.get('parity', 'None'))
                self.send_format_var.set(config.get('send_format', 'ASCII'))
                self.recv_format_var.set(config.get('recv_format', 'ASCII'))
                self.auto_newline_var.set(config.get('auto_newline', True))
                self.show_timestamp_var.set(config.get('show_timestamp', True))
                
                messagebox.showinfo("成功", "配置加载成功")
        except Exception as e:
            messagebox.showerror("错误", f"加载配置失败: {str(e)}")
            
    def on_closing(self):
        """程序关闭时的处理"""
        if self.is_connected:
            self.disconnect_serial()
        self.root.destroy()

def main():
    root = tk.Tk()
    app = SerialDebugger(root)
    root.mainloop()

if __name__ == "__main__":
    main()