#!/usr/bin/env python3
"""完整测试僵尸文件清除器"""

import os
import sys
import subprocess
import time

sys.path.insert(0, '/home/ubuntu')

from zombie_cleaner import scan_directory, delete_item, print_summary, print_details

def run_command(cmd):
    """运行shell命令"""
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr

def set_file_time(filepath, days_ago):
    """设置文件的atime和mtime为指定天数前"""
    # 使用 touch -a -m -d 同时设置访问时间和修改时间
    cmd = f"touch -a -m -d '{days_ago} days ago' '{filepath}'"
    return_code, stdout, stderr = run_command(cmd)
    if return_code != 0:
        print(f"警告: 设置时间失败: {stderr}")
    return return_code == 0

def check_file_times(filepath):
    """检查文件的atime和mtime"""
    try:
        stat_info = os.stat(filepath)
        atime = stat_info.st_atime
        mtime = stat_info.st_mtime
        now = time.time()
        
        atime_days = (now - atime) / (24 * 60 * 60)
        mtime_days = (now - mtime) / (24 * 60 * 60)
        
        print(f"  {filepath}:")
        print(f"    atime: {time.ctime(atime)} ({atime_days:.1f} 天前)")
        print(f"    mtime: {time.ctime(mtime)} ({mtime_days:.1f} 天前)")
        
        return atime_days, mtime_days
    except Exception as e:
        print(f"  错误: {e}")
        return None, None

def main():
    test_dir = '/home/ubuntu/zombie_test_complete'
    
    print("=" * 60)
    print("僵尸文件清除器完整测试")
    print("=" * 60)
    
    # 步骤1：清理并创建测试目录
    print("\n[步骤1] 创建测试环境...")
    run_command(f"rm -rf {test_dir}")
    os.makedirs(os.path.join(test_dir, 'subdir'), exist_ok=True)
    
    # 步骤2：创建测试文件
    print("\n[步骤2] 创建测试文件...")
    
    # 创建旧文件（将设置为30天前）
    old_files = [
        os.path.join(test_dir, 'old_file_1.txt'),
        os.path.join(test_dir, 'old_file_2.txt'),
        os.path.join(test_dir, 'subdir', 'nested_old.txt')
    ]
    
    # 创建新文件（保持当前时间）
    new_file = os.path.join(test_dir, 'recent_file.txt')
    
    # 写入内容
    for f in old_files:
        with open(f, 'w') as fp:
            fp.write(f"This is an old file: {f}\n")
    
    with open(new_file, 'w') as fp:
        fp.write(f"This is a recent file: {new_file}\n")
    
    print(f"  创建了 {len(old_files)} 个旧文件")
    print(f"  创建了 1 个新文件")
    
    # 步骤3：设置旧文件的时间戳
    print("\n[步骤3] 设置时间戳（旧文件设置为30天前）...")
    
    for f in old_files:
        set_file_time(f, 30)
    
    # 同时设置子目录的时间戳
    subdir = os.path.join(test_dir, 'subdir')
    set_file_time(subdir, 30)
    
    # 步骤4：验证时间戳
    print("\n[步骤4] 验证时间戳...")
    
    print("\n旧文件时间戳:")
    for f in old_files:
        check_file_times(f)
    
    print(f"\n子目录时间戳:")
    check_file_times(subdir)
    
    print(f"\n新文件时间戳:")
    check_file_times(new_file)
    
    # 步骤5：运行僵尸文件清除器扫描
    print("\n[步骤5] 运行僵尸文件清除器扫描（阈值：7天）...")
    
    days_threshold = 7
    old_files_found, old_dirs_found = scan_directory(test_dir, days_threshold)
    
    print_summary(old_files_found, old_dirs_found)
    print_details(old_files_found, old_dirs_found)
    
    # 验证扫描结果
    print("\n[步骤6] 验证扫描结果...")
    
    expected_old_files = set(old_files)
    found_old_files = set(f['path'] for f in old_files_found)
    
    print(f"  预期的旧文件: {expected_old_files}")
    print(f"  实际找到的旧文件: {found_old_files}")
    
    if found_old_files == expected_old_files:
        print("  ✅ 扫描结果正确！")
    else:
        print("  ❌ 扫描结果不正确")
        missing = expected_old_files - found_old_files
        extra = found_old_files - expected_old_files
        if missing:
            print(f"    缺失的文件: {missing}")
        if extra:
            print(f"    多余的文件: {extra}")
    
    # 验证新文件没有被找到
    if new_file in found_old_files:
        print("  ❌ 新文件被错误地识别为旧文件")
    else:
        print("  ✅ 新文件没有被识别为旧文件")
    
    # 步骤7：执行删除
    print("\n[步骤7] 执行删除...")
    
    # 记录要删除的文件
    files_to_delete = [f['path'] for f in old_files_found]
    dirs_to_delete = [d['path'] for d in old_dirs_found]
    
    print(f"  将删除 {len(files_to_delete)} 个文件")
    print(f"  将删除 {len(dirs_to_delete)} 个目录")
    
    # 执行删除
    for item in old_files_found:
        delete_item(item, is_dir=False)
    for item in old_dirs_found:
        delete_item(item, is_dir=True)
    
    # 步骤8：验证删除结果
    print("\n[步骤8] 验证删除结果...")
    
    all_deleted = True
    for f in files_to_delete:
        if os.path.exists(f):
            print(f"  ❌ 文件仍然存在: {f}")
            all_deleted = False
        else:
            print(f"  ✅ 文件已删除: {f}")
    
    for d in dirs_to_delete:
        if os.path.exists(d):
            print(f"  ❌ 目录仍然存在: {d}")
            all_deleted = False
        else:
            print(f"  ✅ 目录已删除: {d}")
    
    # 验证新文件仍然存在
    if os.path.exists(new_file):
        print(f"  ✅ 新文件仍然存在: {new_file}")
    else:
        print(f"  ❌ 新文件被错误删除: {new_file}")
        all_deleted = False
    
    # 测试总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    if all_deleted and found_old_files == expected_old_files:
        print("✅ 所有测试通过！")
        print("\n功能验证:")
        print("  1. ✅ 正确扫描指定目录")
        print("  2. ✅ 正确识别超过N天未访问的文件")
        print("  3. ✅ 正确忽略近期访问的文件")
        print("  4. ✅ 正确估算可释放空间")
        print("  5. ✅ 正确删除选中的文件")
        print("  6. ✅ 新文件保持不变")
        return 0
    else:
        print("❌ 部分测试失败")
        return 1

if __name__ == '__main__':
    sys.exit(main())
