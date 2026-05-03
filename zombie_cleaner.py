#!/usr/bin/env python3
"""
僵尸文件清除器 - 扫描并清理长期未访问的文件
"""

import os
import sys
import time
import stat
import argparse
from pathlib import Path
from datetime import datetime, timedelta

def human_readable_size(size, decimal_places=2):
    """将字节转换为人类可读的格式"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB', 'PB']:
        if size < 1024.0:
            break
        size /= 1024.0
    return f"{size:.{decimal_places}f} {unit}"

def get_file_age_in_days(file_path):
    """计算文件的未访问天数"""
    try:
        stat_info = os.stat(file_path)
        atime = stat_info.st_atime
        mtime = stat_info.st_mtime
        last_access = max(atime, mtime)
        age_seconds = time.time() - last_access
        age_days = age_seconds / (24 * 60 * 60)
        return age_days
    except (OSError, PermissionError):
        return None

def get_dir_size(dir_path):
    """计算目录的总大小"""
    total_size = 0
    try:
        for dirpath, dirnames, filenames in os.walk(dir_path):
            for filename in filenames:
                file_path = os.path.join(dirpath, filename)
                try:
                    total_size += os.path.getsize(file_path)
                except (OSError, PermissionError):
                    pass
    except (OSError, PermissionError):
        pass
    return total_size

def scan_directory(directory, days):
    """扫描目录，查找超过指定天数未访问的文件和目录"""
    old_files = []
    old_dirs = []
    
    if not os.path.exists(directory):
        print(f"错误: 目录不存在 - {directory}")
        return old_files, old_dirs
    
    # 扫描文件
    try:
        for dirpath, dirnames, filenames in os.walk(directory):
            # 检查目录
            dir_age = get_file_age_in_days(dirpath)
            if dir_age is not None and dir_age > days:
                dir_size = get_dir_size(dirpath)
                old_dirs.append({
                    'path': dirpath,
                    'age_days': dir_age,
                    'size': dir_size
                })
            
            # 检查文件
            for filename in filenames:
                file_path = os.path.join(dirpath, filename)
                file_age = get_file_age_in_days(file_path)
                if file_age is not None and file_age > days:
                    try:
                        file_size = os.path.getsize(file_path)
                        old_files.append({
                            'path': file_path,
                            'age_days': file_age,
                            'size': file_size
                        })
                    except (OSError, PermissionError):
                        pass
    except (OSError, PermissionError) as e:
        print(f"警告: 无法完全扫描目录 - {e}")
    
    return old_files, old_dirs

def print_summary(old_files, old_dirs):
    """打印扫描结果摘要"""
    total_files = len(old_files)
    total_dirs = len(old_dirs)
    total_size = sum(f['size'] for f in old_files) + sum(d['size'] for d in old_dirs)
    
    print("\n" + "=" * 60)
    print("扫描结果摘要")
    print("=" * 60)
    print(f"找到的旧文件数量: {total_files}")
    print(f"找到的旧目录数量: {total_dirs}")
    print(f"可释放空间估算: {human_readable_size(total_size)}")
    print("=" * 60)
    
    return total_size

def print_details(old_files, old_dirs):
    """打印详细的文件和目录列表"""
    if old_dirs:
        print("\n旧目录列表:")
        print("-" * 60)
        for i, dir_info in enumerate(old_dirs, 1):
            print(f"{i}. [目录] {dir_info['path']}")
            print(f"   未访问天数: {dir_info['age_days']:.1f} 天")
            print(f"   大小: {human_readable_size(dir_info['size'])}")
    
    if old_files:
        print("\n旧文件列表:")
        print("-" * 60)
        for i, file_info in enumerate(old_files, 1):
            print(f"{i}. [文件] {file_info['path']}")
            print(f"   未访问天数: {file_info['age_days']:.1f} 天")
            print(f"   大小: {human_readable_size(file_info['size'])}")

def delete_item(item, is_dir=False):
    """删除文件或目录"""
    try:
        path = item['path']
        if is_dir:
            # 递归删除目录
            import shutil
            shutil.rmtree(path)
            print(f"已删除目录: {path}")
        else:
            # 删除文件
            os.remove(path)
            print(f"已删除文件: {path}")
        return True
    except Exception as e:
        print(f"删除失败: {e}")
        return False

def interactive_delete(old_files, old_dirs):
    """交互式删除"""
    all_items = old_dirs + old_files
    if not all_items:
        print("没有可删除的项目")
        return
    
    print("\n" + "=" * 60)
    print("交互式删除模式")
    print("=" * 60)
    print("可用命令:")
    print("  - 输入项目编号删除单个项目")
    print("  - 输入范围如 1-5 删除多个项目")
    print("  - 输入 'all' 删除所有项目")
    print("  - 输入 'list' 重新显示列表")
    print("  - 输入 'quit' 退出")
    print("=" * 60)
    
    while True:
        choice = input("\n请选择操作: ").strip().lower()
        
        if choice == 'quit':
            print("退出交互式删除")
            break
        
        elif choice == 'list':
            print_details(old_files, old_dirs)
        
        elif choice == 'all':
            confirm = input("确定要删除所有项目吗？(y/n): ").strip().lower()
            if confirm == 'y':
                # 先删除文件，再删除目录
                for item in old_files:
                    delete_item(item, is_dir=False)
                for item in old_dirs:
                    delete_item(item, is_dir=True)
                print("已删除所有项目")
            else:
                print("取消删除")
        
        else:
            # 尝试解析项目编号
            try:
                items_to_delete = []
                
                # 处理范围选择，如 1-5
                if '-' in choice:
                    start, end = map(int, choice.split('-'))
                    items_to_delete = list(range(start, end + 1))
                else:
                    # 单个项目
                    items_to_delete = [int(choice)]
                
                # 验证选择
                valid_items = []
                for idx in items_to_delete:
                    if 1 <= idx <= len(all_items):
                        valid_items.append(idx)
                    else:
                        print(f"无效的项目编号: {idx}")
                
                if valid_items:
                    confirm = input(f"确定要删除项目 {','.join(map(str, valid_items))} 吗？(y/n): ").strip().lower()
                    if confirm == 'y':
                        for idx in sorted(valid_items, reverse=True):
                            item = all_items[idx - 1]
                            is_dir = idx <= len(old_dirs)
                            delete_item(item, is_dir)
                            
                            # 从列表中移除已删除的项目
                            if is_dir:
                                old_dirs.pop(idx - 1)
                            else:
                                old_files.pop(idx - len(old_dirs) - 1)
                        
                        # 更新 all_items
                        all_items = old_dirs + old_files
                    else:
                        print("取消删除")
            
            except ValueError:
                print(f"无效的输入: {choice}")

def auto_delete(old_files, old_dirs):
    """自动删除符合条件的项目"""
    print("\n" + "=" * 60)
    print("自动删除模式")
    print("=" * 60)
    
    total_items = len(old_files) + len(old_dirs)
    total_size = sum(f['size'] for f in old_files) + sum(d['size'] for d in old_dirs)
    
    print(f"将删除 {total_items} 个项目")
    print(f"将释放 {human_readable_size(total_size)} 空间")
    
    confirm = input("\n确定要自动删除所有符合条件的项目吗？(y/n): ").strip().lower()
    if confirm == 'y':
        # 先删除文件，再删除目录
        for item in old_files:
            delete_item(item, is_dir=False)
        for item in old_dirs:
            delete_item(item, is_dir=True)
        print("自动删除完成")
    else:
        print("取消自动删除")

def main():
    parser = argparse.ArgumentParser(
        description='僵尸文件清除器 - 扫描并清理长期未访问的文件',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例:
  python zombie_cleaner.py /tmp 30           # 扫描/tmp目录下超过30天未访问的文件
  python zombie_cleaner.py /var/tmp 7 --auto # 自动删除/var/tmp目录下超过7天未访问的文件
        '''
    )
    
    parser.add_argument('directory', nargs='?', default='/tmp', help='要扫描的目录 (默认: /tmp)')
    parser.add_argument('days', nargs='?', type=float, default=30, help='未访问天数阈值 (默认: 30天)')
    parser.add_argument('--auto', action='store_true', help='自动删除符合条件的文件 (不交互)')
    parser.add_argument('--list-only', action='store_true', help='仅列出文件，不删除')
    
    args = parser.parse_args()
    
    # 规范化目录路径
    directory = os.path.abspath(args.directory)
    days = args.days
    
    print(f"正在扫描目录: {directory}")
    print(f"查找超过 {days} 天未访问的文件和目录...")
    
    # 执行扫描
    old_files, old_dirs = scan_directory(directory, days)
    
    # 打印摘要
    total_size = print_summary(old_files, old_dirs)
    
    if args.list_only:
        # 仅列出模式
        print_details(old_files, old_dirs)
    elif args.auto:
        # 自动删除模式
        if old_files or old_dirs:
            print_details(old_files, old_dirs)
            auto_delete(old_files, old_dirs)
        else:
            print("没有符合条件的文件需要删除")
    else:
        # 交互式模式
        if old_files or old_dirs:
            print_details(old_files, old_dirs)
            interactive_delete(old_files, old_dirs)
        else:
            print("没有符合条件的文件需要删除")

if __name__ == "__main__":
    main()
