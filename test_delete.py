#!/usr/bin/env python3
"""测试僵尸文件清除器的删除功能"""

import os
import sys

# 添加父目录到路径
sys.path.insert(0, '/home/ubuntu')
from zombie_cleaner import scan_directory, print_summary, print_details, delete_item

def test_auto_delete():
    test_dir = '/home/ubuntu/test_zombie'
    days = 7
    
    print('=== 扫描测试目录 ===')
    old_files, old_dirs = scan_directory(test_dir, days)
    
    print_summary(old_files, old_dirs)
    print_details(old_files, old_dirs)
    
    # 记录要删除的文件路径
    files_to_delete = [f['path'] for f in old_files]
    dirs_to_delete = [d['path'] for d in old_dirs]
    
    # 先删除文件，再删除目录
    print('\n=== 执行自动删除 ===')
    for item in old_files:
        delete_item(item, is_dir=False)
    for item in old_dirs:
        delete_item(item, is_dir=True)
    
    # 验证删除
    print('\n=== 验证删除结果 ===')
    all_deleted = True
    for file_path in files_to_delete:
        if os.path.exists(file_path):
            print(f'错误: 文件 {file_path} 仍然存在')
            all_deleted = False
        else:
            print(f'正确: 文件 {file_path} 已删除')
    
    for dir_path in dirs_to_delete:
        if os.path.exists(dir_path):
            print(f'错误: 目录 {dir_path} 仍然存在')
            all_deleted = False
        else:
            print(f'正确: 目录 {dir_path} 已删除')
    
    # 验证 recent_file.txt 仍然存在
    recent_file = '/home/ubuntu/test_zombie/recent_file.txt'
    if os.path.exists(recent_file):
        print(f'\n正确: 新文件 {recent_file} 仍然存在')
    else:
        print(f'\n错误: 新文件 {recent_file} 被错误删除了')
        all_deleted = False
    
    if all_deleted:
        print('\n=== 所有测试通过！ ===')
    else:
        print('\n=== 部分测试失败 ===')
        sys.exit(1)

if __name__ == '__main__':
    test_auto_delete()
