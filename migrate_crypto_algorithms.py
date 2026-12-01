#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
迁移脚本：为 crypto_configs 表添加新的加密算法字段
"""
import pymysql

DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'damao',
    'password': 'damao123456',
    'database': 'cryptjs',
    'charset': 'utf8mb4'
}

def run_migration():
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # 检查表是否存在
    cursor.execute("SHOW TABLES LIKE 'crypto_configs'")
    if not cursor.fetchone():
        print("crypto_configs 表不存在，跳过迁移")
        return

    # 添加新字段
    new_columns = [
        # DES
        ("des_key", "VARCHAR(32)"),
        ("des_mode", "VARCHAR(10) DEFAULT 'ECB'"),
        ("des_iv", "VARCHAR(32)"),
        # 3DES
        ("des3_key", "VARCHAR(64)"),
        ("des3_mode", "VARCHAR(10) DEFAULT 'ECB'"),
        ("des3_iv", "VARCHAR(32)"),
        # RC4
        ("rc4_key", "VARCHAR(64)"),
        # Blowfish
        ("blowfish_key", "VARCHAR(64)"),
        ("blowfish_mode", "VARCHAR(10) DEFAULT 'ECB'"),
        ("blowfish_iv", "VARCHAR(32)"),
        # RSA
        ("rsa_public_key", "TEXT"),
        ("rsa_private_key", "TEXT"),
        # Base64
        ("base64_enabled", "TINYINT(1) DEFAULT 0"),
        # Hash
        ("hash_type", "VARCHAR(20) DEFAULT 'MD5'"),
        ("hash_salt", "VARCHAR(64)"),
    ]

    for col_name, col_type in new_columns:
        try:
            # 检查字段是否已存在
            cursor.execute(f"SHOW COLUMNS FROM crypto_configs LIKE '{col_name}'")
            if not cursor.fetchone():
                cursor.execute(f"ALTER TABLE crypto_configs ADD COLUMN {col_name} {col_type}")
                print(f"  添加字段: {col_name}")
            else:
                print(f"  字段已存在: {col_name}")
        except Exception as e:
            print(f"  添加 {col_name} 失败: {e}")

    conn.commit()
    cursor.close()
    conn.close()
    print("迁移完成!")

if __name__ == '__main__':
    run_migration()
