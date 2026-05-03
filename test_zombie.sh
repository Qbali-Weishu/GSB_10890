#!/bin/bash
# 测试脚本：设置旧文件时间并测试僵尸文件清除器

cd /home/ubuntu/test_zombie

# 同时修改 atime 和 mtime 为30天前
touch -a -m -d '30 days ago' old_file_1.txt
touch -a -m -d '30 days ago' old_file_2.txt
touch -a -m -d '30 days ago' old_directory
touch -a -m -d '30 days ago' old_directory/nested_file.txt

# 验证文件时间
echo "=== 验证文件时间 ==="
ls -la

echo ""
echo "=== 运行僵尸文件清除器 (仅列表模式) ==="
cd /home/ubuntu
python3 zombie_cleaner.py /home/ubuntu/test_zombie 7 --list-only
