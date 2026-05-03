#!/usr/bin/env python3
"""调试脚本：检查目录扫描问题"""

import os
import sys
import subprocess
import time

def run_command(cmd):
    """运行shell命令"""
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr

def set_file_time(filepath, days_ago):
    """设置文件的atime和mtime为指定天数前"""
    cmd = f"touch -a -m -d '{days_ago} days ago' '{filepath}'"
    return_code, stdout, stderr = run_command(cmd)
    if return_code != 0:
        print(f"警告: 设置时间失败: {stderr}")
    return return_code == 0

def get_file_age_in_days(file_path):
    """计算文件的未访问天数"""
    try:
        stat_info = os.stat(file_path)
        atime = stat_info.st_atime
        mtime = stat_info.st_mtime
        last_access = max(atime, mtime)
        age_seconds = time.time() - last_access
        age_days = age_seconds / (24 * 60 * 60)
        return age_days, atime, mtime
    except (OSError, PermissionError):
        return None, None, None

def main():
    test_base_dir = '/home/ubuntu/debug_test'
    
    # 清理并创建测试目录
    if os.path.exists(test_base_dir):
        import shutil
        shutil.rmtree(test_base_dir)
    
    os.makedirs(test_base_dir, exist_ok=True)
    
    # 创建 old_dir_1 及其内容
    old_dir_1 = os.path.join(test_base_dir, 'old_dir_1')
    os.makedirs(os.path.join(old_dir_1, 'subdir'), exist_ok=True)
    
    with open(os.path.join(old_dir_1, 'file_1.txt'), 'w') as f:
        f.write("Test file\n")
    
    with open(os.path.join(old_dir_1, 'subdir', 'nested.txt'), 'w') as f:
        f.write("Nested file\n")
    
    # 设置时间戳
    print("设置时间戳...")
    set_file_time(old_dir_1, 30)
    set_file_time(os.path.join(old_dir_1, 'file_1.txt'), 30)
    set_file_time(os.path.join(old_dir_1, 'subdir'), 30)
    set_file_time(os.path.join(old_dir_1, 'subdir', 'nested.txt'), 30)
    
    print("\n检查时间戳:")
    print("-" * 60)
    
    # 检查目录
    for path in [old_dir_1, os.path.join(old_dir_1, 'subdir')]:
        age_days, atime, mtime = get_file_age_in_days(path)
        print(f"\n目录: {path}")
        print(f"  atime: {time.ctime(atime)}")
        print(f"  mtime: {time.ctime(mtime)}")
        print(f"  age_days: {age_days:.2f}")
        print(f"  is_old (age > 25): {age_days > 25}")
    
    # 检查文件
    for path in [os.path.join(old_dir_1, 'file_1.txt'), os.path.join(old_dir_1, 'subdir', 'nested.txt')]:
        age_days, atime, mtime = get_file_age_in_days(path)
        print(f"\n文件: {path}")
        print(f"  atime: {time.ctime(atime)}")
        print(f"  mtime: {time.ctime(mtime)}")
        print(f"  age_days: {age_days:.2f}")
        print(f"  is_old (age > 25): {age_days > 25}")
    
    # 测试 os.walk 是否会影响时间戳
    print("\n\n测试 os.walk 对时间戳的影响:")
    print("-" * 60)
    
    # 先记录原始时间戳
    original_age, original_atime, original_mtime = get_file_age_in_days(old_dir_1)
    print(f"\n遍历前:")
    print(f"  atime: {time.ctime(original_atime)}")
    print(f"  mtime: {time.ctime(original_mtime)}")
    print(f"  age_days: {original_age:.2f}")
    
    # 使用 os.walk 遍历
    print(f"\n执行 os.walk 遍历...")
    for dirpath, dirnames, filenames in os.walk(test_base_dir):
        print(f"  遍历: {dirpath}")
    
    # 检查遍历后的时间戳
    after_age, after_atime, after_mtime = get_file_age_in_days(old_dir_1)
    print(f"\n遍历后:")
    print(f"  atime: {time.ctime(after_atime)}")
    print(f"  mtime: {time.ctime(after_mtime)}")
    print(f"  age_days: {after_age:.2f}")
    
    # 检查是否有变化
    if original_atime == after_atime:
        print(f"\n✅ atime 没有变化")
    else:
        print(f"\n❌ atime 发生了变化！")
        print(f"   原始: {time.ctime(original_atime)}")
        print(f"   遍历后: {time.ctime(after_atime)}")
    
    # 清理
    import shutil
    if os.path.exists(test_base_dir):
        shutil.rmtree(test_base_dir)

if __name__ == '__main__':
    main()
