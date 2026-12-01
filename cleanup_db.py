"""
数据库清理脚本 - 清除所有测试数据
用法: python cleanup_db.py [选项]

选项:
  --all         清理所有表
  --history     只清理加密历史记录
  --cipherdesk  只清理 CIPHERDESK 种子数据
  --projects    只清理项目数据
  --logs        只清理操作日志
"""
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db


def clear_history():
    """清理加密历史记录"""
    from app.models import CryptoHistory
    count = CryptoHistory.query.count()
    if count > 0:
        CryptoHistory.query.delete()
        db.session.commit()
        print(f"[OK] 已清理 {count} 条加密历史记录")
    else:
        print("[--] 加密历史记录为空")


def clear_logs():
    """清理操作日志"""
    from app.models import OperationLog
    count = OperationLog.query.count()
    if count > 0:
        OperationLog.query.delete()
        db.session.commit()
        print(f"[OK] 已清理 {count} 条操作日志")
    else:
        print("[--] 操作日志为空")


def clear_projects():
    """清理项目数据"""
    from app.models import Project
    count = Project.query.count()
    if count > 0:
        Project.query.delete()
        db.session.commit()
        print(f"[OK] 已清理 {count} 个项目")
    else:
        print("[--] 项目数据为空")


def clear_cipherdesk_seed():
    """清理 CIPHERDESK 数据"""
    from app.cipherdesk_models import (
        User, Role, ProjectCategory, CipherdeskProject,
        CryptoRule, CryptoRecord, DbConnection, BackupRecord
    )

    # 清理所有 CIPHERDESK 数据
    tables = [
        (CryptoRecord, "操作记录"),
        (CryptoRule, "加解密规则"),
        (CipherdeskProject, "项目"),
        (User, "用户"),
        (Role, "角色"),
        (ProjectCategory, "项目分类"),
        (DbConnection, "数据库连接"),
        (BackupRecord, "备份记录"),
    ]

    for model, name in tables:
        count = model.query.count()
        if count > 0:
            model.query.delete()
            print(f"[OK] 已清理 {count} 条{name}")
        else:
            print(f"[--] {name}为空")

    db.session.commit()


def clear_all():
    """清理所有测试数据"""
    print("\n=== 清理所有测试数据 ===\n")

    clear_history()
    clear_logs()
    clear_projects()
    clear_cipherdesk_seed()

    print("\n[OK] 数据库清理完成\n")


def main():
    app = create_app()

    with app.app_context():
        if len(sys.argv) < 2:
            print("用法: python cleanup_db.py [选项]")
            print("\n选项:")
            print("  --all         清理所有表")
            print("  --history     只清理加密历史记录")
            print("  --cipherdesk  只清理 CIPHERDESK 数据")
            print("  --projects    只清理项目数据")
            print("  --logs        只清理操作日志")
            sys.exit(1)

        option = sys.argv[1]

        if option == '--all':
            clear_all()
        elif option == '--history':
            clear_history()
        elif option == '--cipherdesk':
            clear_cipherdesk_seed()
        elif option == '--projects':
            clear_projects()
        elif option == '--logs':
            clear_logs()
        else:
            print(f"未知选项: {option}")
            sys.exit(1)


if __name__ == '__main__':
    main()
