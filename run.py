#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
蜂箱认养 - 加解密测试工具
启动后访问 http://127.0.0.1
"""

import os
import signal
import subprocess

def kill_existing_flask():
    """杀掉已存在的 Flask 进程"""
    try:
        # 使用 netstat 找到占用端口 80 的进程
        result = subprocess.run(
            'netstat -ano | findstr ":80 " | findstr "LISTENING"',
            capture_output=True, text=True, shell=True
        )
        if result.stdout:
            for line in result.stdout.strip().split('\n'):
                parts = line.split()
                if parts:
                    pid = parts[-1]
                    if pid.isdigit() and int(pid) != os.getpid():
                        try:
                            os.kill(int(pid), signal.SIGTERM)
                            print(f"已终止旧进程 PID: {pid}")
                        except:
                            pass
    except:
        pass

if __name__ == '__main__':
    kill_existing_flask()

    from app import create_app
    app = create_app('development')

    print("=" * 70)
    print("蜂箱认养 - 加解密测试工具（Flask 项目）")
    print("=" * 70)
    print("访问地址：http://127.0.0.1")
    print("数据库：crypto_tool.db")
    print("按 Ctrl+C 停止")
    print("=" * 70)
    app.run(host='127.0.0.1', port=80, debug=True, use_reloader=False)
