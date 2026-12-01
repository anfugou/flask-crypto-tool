#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库迁移脚本 - 添加 crypto_configs 表 (MySQL版)
用于支持一个项目多个加密配置方案
"""

import pymysql
import os

DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'damao',
    'password': 'damao123456',
    'database': 'cryptjs',
    'charset': 'utf8mb4'
}

def migrate():
    """执行迁移"""
    print(f"[INFO] Connecting to MySQL {DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}")

    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()

        # 检查表是否已存在
        cursor.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = %s AND table_name = 'crypto_configs'", (DB_CONFIG['database'],))
        if cursor.fetchone()[0] > 0:
            print("[INFO] crypto_configs table already exists")
            conn.close()
            return True

        # 创建 crypto_configs 表
        create_table_sql = """
        CREATE TABLE crypto_configs (
            id INT PRIMARY KEY AUTO_INCREMENT,
            project_id INT NOT NULL,
            name VARCHAR(100) NOT NULL,
            is_default TINYINT(1) DEFAULT 0,
            algorithms TEXT,
            sm4_key VARCHAR(64),
            sm4_mode VARCHAR(10) DEFAULT 'ECB',
            sm4_iv VARCHAR(32),
            sm2_public_key VARCHAR(256),
            sm2_private_key VARCHAR(256),
            sm3_salt VARCHAR(64),
            aes_key VARCHAR(64),
            aes_mode VARCHAR(10) DEFAULT 'ECB',
            aes_iv VARCHAR(32),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """

        try:
            cursor.execute(create_table_sql)
            conn.commit()
            print("[OK] crypto_configs table created")
        except Exception as e:
            print(f"[ERROR] Failed to create table: {e}")
            conn.close()
            return False

        # 为现有项目创建默认配置
        try:
            cursor.execute("SELECT id, algorithms, sm4_key, sm4_mode, sm4_iv, sm2_public_key, sm2_private_key, sm3_salt, aes_key, aes_mode, aes_iv FROM projects")
            projects = cursor.fetchall()

            for p in projects:
                project_id = p[0]
                algorithms = p[1] or '["SM4"]'
                sm4_key = p[2] or ''
                sm4_mode = p[3] or 'ECB'
                sm4_iv = p[4] or ''
                sm2_public_key = p[5] or ''
                sm2_private_key = p[6] or ''
                sm3_salt = p[7] or ''
                aes_key = p[8] or ''
                aes_mode = p[9] or 'ECB'
                aes_iv = p[10] or ''

                cursor.execute("""
                    INSERT INTO crypto_configs (project_id, name, is_default, algorithms, sm4_key, sm4_mode, sm4_iv, sm2_public_key, sm2_private_key, sm3_salt, aes_key, aes_mode, aes_iv)
                    VALUES (%s, '默认配置', 1, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (project_id, algorithms, sm4_key, sm4_mode, sm4_iv, sm2_public_key, sm2_private_key, sm3_salt, aes_key, aes_mode, aes_iv))

            conn.commit()
            print(f"[OK] Migrated {len(projects)} projects to default configs")
        except Exception as e:
            print(f"[WARN] Could not migrate existing data: {e}")

        conn.close()
        print("[OK] Migration completed!")
        return True

    except Exception as e:
        print(f"[ERROR] Connection failed: {e}")
        return False


if __name__ == '__main__':
    migrate()
