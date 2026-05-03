#!/usr/bin/env python3
"""验证僵尸文件清除器的删除功能"""

import os
import sys
sys.path.insert(0, '/home/ubuntu')

from zombie_cleaner import scan_directory, delete_item

def test_delete():
    test_dir = '/home/ubuntu/test_zombie_final'
    days = 7
    
    print('=== 步骤1：扫描目录 ===')
    old_files, old_dirs = scan_directory(test_dir, days)
    
    print(f'找到 {len(old_files)} 个旧文件')
    print(f'找到 {len(old_dirs)} 个旧目录')
    
    # 记录要删除的文件
    files_to_delete = [f['path'] for f in old_files]
    print(f'要删除的文件: {files_to_delete}')
    
    # 验证删除前文件存在
    print('\n=== 步骤2：验证删除前文件存在 ===')
    for f in files_to_delete:
        exists = os.path.exists(f)
        print(f'  {f}: 存在={exists}')
    
    # 执行删除
    print('\n=== 步骤3：执行删除 ===')
    for item in old_files:
        delete_item(item, is_dir=False)
    
    # 验证删除后文件不存在
    print('\n=== 步骤4：验证删除后文件不存在 ===')
    all_deleted = True
    for f in files_to_delete:
        exists = os.path.exists(f)
        print(f'  {f}: 存在={exists}')
        if exists:
            all_deleted = False
    
    # 验证新文件仍然存在
    recent_file = os.path.join(test_dir, 'recent.txt')
    print(f'\n=== 步骤5：验证新文件仍然存在 ===')
    recent_exists = os.path.exists(recent_file)
    print(f'  {recent_file}: 存在={recent_exists}')
    
    # 总结
    print('\n=== 测试总结 ===')
    if all_deleted and recent_exists:
        print('✅ 所有测试通过！')
        print('   - 旧文件已成功删除')
        print('   - 新文件保持不变')
        return 0
    else:
        print('❌ 部分测试失败')
        return 1

if __name__ == '__main__':
    sys.exit(test_delete())
