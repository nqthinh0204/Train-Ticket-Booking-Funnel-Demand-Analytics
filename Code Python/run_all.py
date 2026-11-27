"""Chạy toàn bộ: python run_all.py   (đặt CSV gốc cùng thư mục; kết quả vào thư mục output/)"""
import subprocess, sys
for s in ['01_audit.py', '02_clean.py', '03_marts.py']:
    print(f'\n===== {s} ====='); subprocess.run([sys.executable, s], check=True)
