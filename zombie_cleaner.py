#!/usr/bin/env python3
"""
僵尸文件清除器 - 扫描并清理长期未访问的文件
"""

import os
import sys
import time
import stat
import argparse
import shutil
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
    """计算文件的未修改天数（使用mtime，避免扫描过程更新atime的问题）
    
    注意: 使用mtime而不是atime，因为:
    1. os.walk等操作会更新目录的atime，导致判断不准确
    2. mtime只有在文件内容被修改时才会改变，更可靠
    """
    try:
        stat_info = os.stat(file_path)
        mtime = stat_info.st_mtime
        age_seconds = time.time() - mtime
        age_days = age_seconds / (24 * 60 * 60)
        return age_days
    except (OSError, PermissionError):
        return None

def get_dir_size(dir_path):
    """计算目录的总大小（递归计算所有文件）"""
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

def is_path_under_any_dir(path, dirs):
    """检查路径是否在任何给定目录之下"""
    path = os.path.abspath(path)
    for d in dirs:
        d = os.path.abspath(d)
        # 检查 path 是否是 d 的子路径
        if path == d:
            return True
        try:
            relative = os.path.relpath(path, d)
            if not relative.startswith('..'):
                return True
        except ValueError:
            pass
    return False

def scan_directory(directory, days):
    """
    扫描目录，查找超过指定天数未访问的文件和目录
    
    策略：
    1. 先找出所有"旧"目录
    2. 对于这些旧目录，不再单独扫描其内部的文件（避免重复）
    3. 只扫描不在任何旧目录下的文件
    
    返回:
    - old_files: 不在旧目录下的旧文件列表
    - old_dirs: 旧目录列表
    - skipped_paths: 因权限问题跳过的路径列表
    """
    old_files = []
    old_dirs = []
    skipped_paths = []
    
    if not os.path.exists(directory):
        print(f"错误: 目录不存在 - {directory}")
        return old_files, old_dirs, skipped_paths
    
    if not os.path.isdir(directory):
        print(f"错误: 不是目录 - {directory}")
        return old_files, old_dirs, skipped_paths
    
    # 第一步：找出所有旧目录
    all_dirs = []
    try:
        for dirpath, dirnames, filenames in os.walk(directory):
            all_dirs.append(dirpath)
    except (OSError, PermissionError) as e:
        skipped_paths.append({
            'path': directory,
            'reason': str(e)
        })
        return old_files, old_dirs, skipped_paths
    
    # 检查每个目录是否是旧目录
    temp_old_dirs = []
    for dir_path in all_dirs:
        try:
            dir_age = get_file_age_in_days(dir_path)
            if dir_age is not None and dir_age > days:
                dir_size = get_dir_size(dir_path)
                temp_old_dirs.append({
                    'path': dir_path,
                    'age_days': dir_age,
                    'size': dir_size
                })
        except (OSError, PermissionError) as e:
            skipped_paths.append({
                'path': dir_path,
                'reason': str(e)
            })
    
    # 第二步：过滤旧目录，只保留最顶层的旧目录
    # 如果一个目录在另一个旧目录之下，则移除它（因为父目录会包含它）
    temp_old_dirs.sort(key=lambda x: len(x['path']))  # 按路径长度排序（短路径在前）
    
    for i, dir_info in enumerate(temp_old_dirs):
        # 检查这个目录是否在任何已添加的旧目录之下
        is_contained = False
        for existing_dir in old_dirs:
            if is_path_under_any_dir(dir_info['path'], [existing_dir['path']]):
                is_contained = True
                break
        
        if not is_contained:
            old_dirs.append(dir_info)
    
    # 第三步：扫描不在旧目录下的文件
    old_dir_paths = [d['path'] for d in old_dirs]
    
    try:
        for dirpath, dirnames, filenames in os.walk(directory):
            # 检查当前目录是否在任何旧目录之下
            if is_path_under_any_dir(dirpath, old_dir_paths):
                # 如果是，跳过这个目录及其内容
                continue
            
            # 检查文件
            for filename in filenames:
                file_path = os.path.join(dirpath, filename)
                try:
                    file_age = get_file_age_in_days(file_path)
                    if file_age is not None and file_age > days:
                        file_size = os.path.getsize(file_path)
                        old_files.append({
                            'path': file_path,
                            'age_days': file_age,
                            'size': file_size
                        })
                except (OSError, PermissionError) as e:
                    skipped_paths.append({
                        'path': file_path,
                        'reason': str(e)
                    })
    except (OSError, PermissionError) as e:
        skipped_paths.append({
            'path': directory,
            'reason': str(e)
        })
    
    return old_files, old_dirs, skipped_paths

def print_skipped_paths(skipped_paths):
    """打印因权限问题跳过的路径"""
    if skipped_paths:
        print("\n" + "=" * 60)
        print("因权限问题跳过的路径:")
        print("=" * 60)
        for i, path_info in enumerate(skipped_paths, 1):
            print(f"{i}. 路径: {path_info['path']}")
            print(f"   原因: {path_info['reason']}")
        print("=" * 60)
        print(f"共跳过 {len(skipped_paths)} 个路径")
        print("建议: 使用 sudo 运行或检查权限后重试")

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
    if total_dirs > 0:
        print("  注意: 旧目录的大小已包含其内部所有文件和子目录")
        print("        删除旧目录将同时删除其内部所有内容")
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
            print(f"   警告: 删除此目录将同时删除其内部所有文件和子目录")
    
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

def confirm_dir_deletion(dir_info):
    """确认是否删除目录（明确警告用户）"""
    dir_path = dir_info['path']
    dir_size = dir_info['size']
    dir_age = dir_info['age_days']
    
    print("\n" + "!" * 60)
    print("! 警告: 您选择删除一个目录")
    print("!" * 60)
    print(f"! 目录路径: {dir_path}")
    print(f"! 未访问天数: {dir_age:.1f} 天")
    print(f"! 大小: {human_readable_size(dir_size)}")
    print("!")
    print("! 删除此目录将同时删除:")
    print("!   - 目录内的所有文件")
    print("!   - 目录内的所有子目录及其内容")
    print("!")
    print("! 此操作不可撤销！")
    print("!" * 60)
    
    print("\n请选择操作:")
    print("  1. 列出目录内容后再决定")
    print("  2. 确认删除此目录")
    print("  3. 取消删除此目录")
    
    while True:
        choice = input("\n请输入选项 (1/2/3): ").strip()
        
        if choice == '1':
            # 列出目录内容
            print(f"\n目录 {dir_path} 的内容:")
            try:
                for root, dirs, files in os.walk(dir_path):
                    level = root.replace(dir_path, '').count(os.sep)
                    indent = ' ' * 2 * level
                    print(f"{indent}[目录] {os.path.basename(root)}/")
                    subindent = ' ' * 2 * (level + 1)
                    for file in files:
                        file_path = os.path.join(root, file)
                        try:
                            file_size = os.path.getsize(file_path)
                            print(f"{subindent}[文件] {file} ({human_readable_size(file_size)})")
                        except:
                            print(f"{subindent}[文件] {file} (无法访问)")
            except Exception as e:
                print(f"无法列出目录内容: {e}")
            
            # 再次询问
            print("\n现在请选择:")
            print("  2. 确认删除此目录")
            print("  3. 取消删除此目录")
            continue
            
        elif choice == '2':
            confirm = input("\n最后确认: 确定要删除此目录及其所有内容吗？(y/n): ").strip().lower()
            if confirm == 'y':
                return True
            else:
                print("取消删除")
                return False
                
        elif choice == '3':
            print("取消删除")
            return False
            
        else:
            print("无效的选项，请输入 1, 2 或 3")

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
    print("注意: 删除目录将同时删除其内部所有内容")
    print("=" * 60)
    
    while True:
        choice = input("\n请选择操作: ").strip().lower()
        
        if choice == 'quit':
            print("退出交互式删除")
            break
        
        elif choice == 'list':
            print_details(old_files, old_dirs)
        
        elif choice == 'all':
            # 先检查是否有目录需要删除
            if old_dirs:
                print(f"\n警告: 您选择删除所有项目，其中包含 {len(old_dirs)} 个目录")
                print("删除目录将同时删除其内部所有内容！")
                
                confirm = input("确定要删除所有项目吗？(输入 'yes' 确认): ").strip().lower()
                if confirm != 'yes':
                    print("取消删除")
                    continue
            else:
                confirm = input("确定要删除所有文件吗？(y/n): ").strip().lower()
                if confirm != 'y':
                    print("取消删除")
                    continue
            
            # 先删除文件，再删除目录
            for item in old_files[:]:
                delete_item(item, is_dir=False)
                old_files.remove(item)
            for item in old_dirs[:]:
                delete_item(item, is_dir=True)
                old_dirs.remove(item)
            print("已删除所有项目")
            
            # 更新 all_items
            all_items = old_dirs + old_files
        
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
                    # 检查是否包含目录
                    has_dirs = any(idx <= len(old_dirs) for idx in valid_items)
                    
                    if has_dirs:
                        print(f"\n注意: 您选择的项目中包含目录")
                    
                    # 逐个处理
                    for idx in sorted(valid_items, reverse=True):
                        item = all_items[idx - 1]
                        is_dir = idx <= len(old_dirs)
                        
                        if is_dir:
                            # 目录删除需要特别确认
                            confirmed = confirm_dir_deletion(item)
                            if confirmed:
                                delete_item(item, is_dir)
                                old_dirs.pop(idx - 1)
                        else:
                            # 文件删除直接确认
                            file_idx = idx - len(old_dirs)
                            confirm = input(f"确定要删除文件 {item['path']} 吗？(y/n): ").strip().lower()
                            if confirm == 'y':
                                delete_item(item, is_dir)
                                old_files.pop(file_idx - 1)
                    
                    # 更新 all_items
                    all_items = old_dirs + old_files
            
            except ValueError:
                print(f"无效的输入: {choice}")

def auto_delete(old_files, old_dirs):
    """自动删除符合条件的项目"""
    print("\n" + "=" * 60)
    print("自动删除模式")
    print("=" * 60)
    
    total_items = len(old_files) + len(old_dirs)
    total_size = sum(f['size'] for f in old_files) + sum(d['size'] for d in old_dirs)
    
    print(f"将删除 {len(old_files)} 个文件")
    print(f"将删除 {len(old_dirs)} 个目录")
    if old_dirs:
        print("  注意: 目录的大小已包含其内部所有文件和子目录")
        print("        删除目录将同时删除其内部所有内容")
    print(f"将释放 {human_readable_size(total_size)} 空间")
    
    # 最终确认
    print("\n" + "!" * 60)
    print("! 警告: 自动删除模式")
    if old_dirs:
        print("! 这将删除 {len(old_dirs)} 个目录及其所有内容")
    print("! 此操作不可撤销！")
    print("!" * 60)
    
    confirm = input("\n确定要自动删除所有符合条件的项目吗？(输入 'yes' 确认): ").strip().lower()
    if confirm == 'yes':
        # 先删除文件，再删除目录
        for item in old_files:
            delete_item(item, is_dir=False)
        for item in old_dirs:
            delete_item(item, is_dir=True)
        print("自动删除完成")
    else:
        print("取消自动删除")

def validate_days(days):
    """验证天数是否为正数"""
    if days <= 0:
        print(f"错误: 天数必须为正数，当前值: {days}")
        print("请使用 --help 查看使用说明")
        return False
    return True

def main():
    parser = argparse.ArgumentParser(
        description='僵尸文件清除器 - 扫描并清理长期未访问的文件',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例:
  python zombie_cleaner.py /tmp 30           # 扫描/tmp目录下超过30天未访问的文件
  python zombie_cleaner.py /var/tmp 7 --auto # 自动删除/var/tmp目录下超过7天未访问的文件
  python zombie_cleaner.py /tmp 7 --list-only # 仅列出，不删除
        '''
    )
    
    parser.add_argument('directory', nargs='?', default='/tmp', help='要扫描的目录 (默认: /tmp)')
    parser.add_argument('days', nargs='?', type=float, default=30, help='未访问天数阈值 (默认: 30天)')
    parser.add_argument('--auto', action='store_true', help='自动删除符合条件的文件 (不交互)')
    parser.add_argument('--list-only', action='store_true', help='仅列出文件，不删除')
    
    args = parser.parse_args()
    
    # 验证天数
    if not validate_days(args.days):
        sys.exit(1)
    
    # 规范化目录路径
    directory = os.path.abspath(args.directory)
    days = args.days
    
    print(f"正在扫描目录: {directory}")
    print(f"查找超过 {days} 天未访问的文件和目录...")
    
    # 执行扫描
    old_files, old_dirs, skipped_paths = scan_directory(directory, days)
    
    # 打印因权限问题跳过的路径
    if skipped_paths:
        print_skipped_paths(skipped_paths)
    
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
