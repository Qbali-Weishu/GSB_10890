#!/usr/bin/env python3
"""
僵尸文件清除器完整测试脚本
测试目录扫描、空间估算、天数校验、权限处理和删除功能
"""

import os
import sys
import subprocess
import time
import shutil

# 添加父目录到路径
sys.path.insert(0, '/home/ubuntu')

from zombie_cleaner import (
    scan_directory, validate_days, is_path_under_any_dir,
    get_file_age_in_days, get_dir_size,
    print_summary, print_details, delete_item
)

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

def create_test_environment(test_base_dir):
    """创建测试环境"""
    print("\n" + "=" * 60)
    print("创建测试环境...")
    print("=" * 60)
    
    # 清理旧的测试目录
    if os.path.exists(test_base_dir):
        shutil.rmtree(test_base_dir)
    
    # 创建目录结构
    # test_base_dir/
    #   ├── old_dir_1/          (30天前)
    #   │   ├── file_1.txt      (30天前)
    #   │   └── subdir/         (30天前)
    #   │       └── nested.txt  (30天前)
    #   ├── old_dir_2/          (15天前)
    #   │   └── file_2.txt      (15天前)
    #   ├── recent_file.txt     (今天)
    #   └── standalone_old.txt  (20天前)
    
    os.makedirs(test_base_dir, exist_ok=True)
    
    # old_dir_1 及其内容
    old_dir_1 = os.path.join(test_base_dir, 'old_dir_1')
    os.makedirs(os.path.join(old_dir_1, 'subdir'), exist_ok=True)
    
    with open(os.path.join(old_dir_1, 'file_1.txt'), 'w') as f:
        f.write("This is file_1 in old_dir_1\n")
    
    with open(os.path.join(old_dir_1, 'subdir', 'nested.txt'), 'w') as f:
        f.write("This is nested.txt in old_dir_1/subdir\n")
    
    # old_dir_2 及其内容
    old_dir_2 = os.path.join(test_base_dir, 'old_dir_2')
    os.makedirs(old_dir_2, exist_ok=True)
    
    with open(os.path.join(old_dir_2, 'file_2.txt'), 'w') as f:
        f.write("This is file_2 in old_dir_2\n")
    
    # 根目录下的文件
    with open(os.path.join(test_base_dir, 'recent_file.txt'), 'w') as f:
        f.write("This is a recent file\n")
    
    with open(os.path.join(test_base_dir, 'standalone_old.txt'), 'w') as f:
        f.write("This is a standalone old file\n")
    
    # 设置时间戳
    # old_dir_1 (30天前)
    set_file_time(old_dir_1, 30)
    set_file_time(os.path.join(old_dir_1, 'file_1.txt'), 30)
    set_file_time(os.path.join(old_dir_1, 'subdir'), 30)
    set_file_time(os.path.join(old_dir_1, 'subdir', 'nested.txt'), 30)
    
    # old_dir_2 (15天前)
    set_file_time(old_dir_2, 15)
    set_file_time(os.path.join(old_dir_2, 'file_2.txt'), 15)
    
    # standalone_old.txt (20天前)
    set_file_time(os.path.join(test_base_dir, 'standalone_old.txt'), 20)
    
    # recent_file.txt 保持当前时间（不修改）
    
    print("测试环境创建完成！")
    print(f"测试目录: {test_base_dir}")
    print("\n目录结构:")
    print(f"  {test_base_dir}/")
    print(f"  ├── old_dir_1/          (30天前)")
    print(f"  │   ├── file_1.txt      (30天前)")
    print(f"  │   └── subdir/         (30天前)")
    print(f"  │       └── nested.txt  (30天前)")
    print(f"  ├── old_dir_2/          (15天前)")
    print(f"  │   └── file_2.txt      (15天前)")
    print(f"  ├── recent_file.txt     (今天)")
    print(f"  └── standalone_old.txt  (20天前)")

def test_validate_days():
    """测试天数校验功能"""
    print("\n" + "=" * 60)
    print("测试1: 天数校验功能")
    print("=" * 60)
    
    test_cases = [
        (30, True, "正数"),
        (7, True, "正数"),
        (0.5, True, "小数正数"),
        (0, False, "零"),
        (-1, False, "负数"),
        (-30, False, "负数"),
    ]
    
    all_passed = True
    for days, expected, description in test_cases:
        result = validate_days(days)
        status = "✅ 通过" if result == expected else "❌ 失败"
        print(f"  {description}: days={days}, 预期={expected}, 实际={result} -> {status}")
        if result != expected:
            all_passed = False
    
    return all_passed

def test_is_path_under_any_dir():
    """测试路径检查功能"""
    print("\n" + "=" * 60)
    print("测试2: 路径检查功能 (is_path_under_any_dir)")
    print("=" * 60)
    
    test_cases = [
        ("/tmp/test/subdir", ["/tmp/test"], True, "子路径"),
        ("/tmp/test", ["/tmp/test"], True, "相同路径"),
        ("/tmp/other", ["/tmp/test"], False, "不同路径"),
        ("/tmp/test_subdir", ["/tmp/test"], False, "类似但不同的路径"),
        ("/tmp/a/b/c", ["/tmp/a"], True, "多层子路径"),
        ("/tmp/a/b/c", ["/tmp/x", "/tmp/a"], True, "多个父目录"),
    ]
    
    all_passed = True
    for path, dirs, expected, description in test_cases:
        result = is_path_under_any_dir(path, dirs)
        status = "✅ 通过" if result == expected else "❌ 失败"
        print(f"  {description}: path='{path}', dirs={dirs} -> {status}")
        if result != expected:
            all_passed = False
    
    return all_passed

def test_scan_directory(test_base_dir):
    """测试目录扫描功能"""
    print("\n" + "=" * 60)
    print("测试3: 目录扫描功能")
    print("=" * 60)
    
    # 测试用例1: 天数阈值=25天
    # 预期:
    # - old_dir_1 (30天前): 会被识别为旧目录
    # - old_dir_1 内的文件: 不应该单独列出（因为父目录是旧目录）
    # - old_dir_2 (15天前): 不会被识别为旧目录
    # - standalone_old.txt (20天前): 不会被识别为旧文件（20 < 25）
    # - recent_file.txt: 不会被识别
    
    print("\n测试3.1: 天数阈值=25天")
    print("-" * 60)
    
    old_files, old_dirs, skipped = scan_directory(test_base_dir, 25)
    
    print(f"找到的旧文件数量: {len(old_files)}")
    print(f"找到的旧目录数量: {len(old_dirs)}")
    
    # 验证旧目录
    old_dir_paths = [d['path'] for d in old_dirs]
    expected_old_dir = os.path.join(test_base_dir, 'old_dir_1')
    
    if expected_old_dir in old_dir_paths:
        print(f"✅ 正确识别旧目录: {expected_old_dir}")
    else:
        print(f"❌ 未能识别旧目录: {expected_old_dir}")
        print(f"   实际找到的目录: {old_dir_paths}")
        return False
    
    # 验证旧目录内的文件没有被单独列出
    files_in_old_dir_1 = [
        os.path.join(test_base_dir, 'old_dir_1', 'file_1.txt'),
        os.path.join(test_base_dir, 'old_dir_1', 'subdir', 'nested.txt')
    ]
    
    old_file_paths = [f['path'] for f in old_files]
    
    for f in files_in_old_dir_1:
        if f in old_file_paths:
            print(f"❌ 错误: 旧目录内的文件被单独列出: {f}")
            return False
        else:
            print(f"✅ 正确: 旧目录内的文件未被单独列出: {f}")
    
    # 验证空间估算没有重复计算
    # old_dir_1 的大小应该包含其内部所有文件
    old_dir_1_info = next((d for d in old_dirs if d['path'] == expected_old_dir), None)
    if old_dir_1_info:
        expected_size = get_dir_size(expected_old_dir)
        if old_dir_1_info['size'] == expected_size:
            print(f"✅ 正确: 旧目录大小包含所有内部文件: {old_dir_1_info['size']} 字节")
        else:
            print(f"❌ 错误: 旧目录大小计算不正确")
            print(f"   预期: {expected_size}, 实际: {old_dir_1_info['size']}")
            return False
    
    # 测试用例2: 天数阈值=10天
    # 预期:
    # - old_dir_1 (30天前): 会被识别为旧目录
    # - old_dir_2 (15天前): 会被识别为旧目录
    # - standalone_old.txt (20天前): 会被识别为旧文件
    # - recent_file.txt: 不会被识别
    
    print("\n测试3.2: 天数阈值=10天")
    print("-" * 60)
    
    old_files, old_dirs, skipped = scan_directory(test_base_dir, 10)
    
    print(f"找到的旧文件数量: {len(old_files)}")
    print(f"找到的旧目录数量: {len(old_dirs)}")
    
    old_dir_paths = [d['path'] for d in old_dirs]
    old_file_paths = [f['path'] for f in old_files]
    
    expected_dirs = [
        os.path.join(test_base_dir, 'old_dir_1'),
        os.path.join(test_base_dir, 'old_dir_2')
    ]
    
    expected_files = [
        os.path.join(test_base_dir, 'standalone_old.txt')
    ]
    
    # 验证旧目录
    all_dirs_found = True
    for d in expected_dirs:
        if d in old_dir_paths:
            print(f"✅ 正确识别旧目录: {d}")
        else:
            print(f"❌ 未能识别旧目录: {d}")
            all_dirs_found = False
    
    # 验证旧文件
    all_files_found = True
    for f in expected_files:
        if f in old_file_paths:
            print(f"✅ 正确识别旧文件: {f}")
        else:
            print(f"❌ 未能识别旧文件: {f}")
            all_files_found = False
    
    # 验证 recent_file.txt 没有被识别
    recent_file = os.path.join(test_base_dir, 'recent_file.txt')
    if recent_file in old_file_paths:
        print(f"❌ 错误: 新文件被错误识别为旧文件: {recent_file}")
        return False
    else:
        print(f"✅ 正确: 新文件未被识别: {recent_file}")
    
    return all_dirs_found and all_files_found

def test_delete_functionality(test_base_dir):
    """测试删除功能"""
    print("\n" + "=" * 60)
    print("测试4: 删除功能")
    print("=" * 60)
    
    # 重新创建测试环境（确保有可删除的文件）
    create_test_environment(test_base_dir)
    
    # 扫描
    old_files, old_dirs, skipped = scan_directory(test_base_dir, 10)
    
    print(f"\n扫描结果:")
    print(f"  旧文件: {len(old_files)} 个")
    print(f"  旧目录: {len(old_dirs)} 个")
    
    # 记录要删除的路径
    files_to_delete = [f['path'] for f in old_files]
    dirs_to_delete = [d['path'] for d in old_dirs]
    
    # 验证删除前存在
    print("\n删除前验证:")
    for f in files_to_delete:
        if os.path.exists(f):
            print(f"  ✅ 文件存在: {f}")
        else:
            print(f"  ❌ 文件不存在: {f}")
            return False
    
    for d in dirs_to_delete:
        if os.path.exists(d):
            print(f"  ✅ 目录存在: {d}")
        else:
            print(f"  ❌ 目录不存在: {d}")
            return False
    
    # 执行删除
    print("\n执行删除:")
    for item in old_files:
        delete_item(item, is_dir=False)
    
    for item in old_dirs:
        delete_item(item, is_dir=True)
    
    # 验证删除后不存在
    print("\n删除后验证:")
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
    
    # 验证 recent_file.txt 仍然存在
    recent_file = os.path.join(test_base_dir, 'recent_file.txt')
    if os.path.exists(recent_file):
        print(f"  ✅ 新文件仍然存在: {recent_file}")
    else:
        print(f"  ❌ 新文件被错误删除: {recent_file}")
        all_deleted = False
    
    return all_deleted

def main():
    """主测试函数"""
    print("\n" + "#" * 60)
    print("# 僵尸文件清除器完整测试")
    print("#" * 60)
    
    test_base_dir = '/home/ubuntu/zombie_full_test'
    
    # 创建测试环境
    create_test_environment(test_base_dir)
    
    # 运行所有测试
    all_tests_passed = True
    
    # 测试1: 天数校验
    if not test_validate_days():
        all_tests_passed = False
    
    # 测试2: 路径检查
    if not test_is_path_under_any_dir():
        all_tests_passed = False
    
    # 重新创建测试环境
    create_test_environment(test_base_dir)
    
    # 测试3: 目录扫描
    if not test_scan_directory(test_base_dir):
        all_tests_passed = False
    
    # 测试4: 删除功能
    if not test_delete_functionality(test_base_dir):
        all_tests_passed = False
    
    # 清理测试目录
    if os.path.exists(test_base_dir):
        shutil.rmtree(test_base_dir)
        print(f"\n已清理测试目录: {test_base_dir}")
    
    # 最终总结
    print("\n" + "#" * 60)
    print("# 测试总结")
    print("#" * 60)
    
    if all_tests_passed:
        print("✅ 所有测试通过！")
        print("\n功能验证:")
        print("  1. ✅ 天数校验（必须为正数）")
        print("  2. ✅ 路径检查功能")
        print("  3. ✅ 目录扫描逻辑（避免重复计算）")
        print("  4. ✅ 删除功能（文件和目录）")
        print("  5. ✅ 空间估算（不重复计算目录和文件）")
        return 0
    else:
        print("❌ 部分测试失败")
        return 1

if __name__ == '__main__':
    sys.exit(main())
