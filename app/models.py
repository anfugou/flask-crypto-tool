from app import db
from datetime import datetime


class CryptoConfig(db.Model):
    """加密配置方案模型 - 一个项目可以有多个配置"""
    __tablename__ = 'crypto_configs'

    id = db.Column(db.Integer, primary_key=True)
    # 支持关联旧版 Project (整数ID) 或 CIPHERDESK Project (字符串ID)
    project_id = db.Column(db.Integer, nullable=True)
    cipherdesk_project_id = db.Column(db.String(20), nullable=True)  # 关联 CipherdeskProject.project_id
    name = db.Column(db.String(100), nullable=False)  # 配置名称，如"生产配置"、"测试配置"
    purpose = db.Column(db.String(20), default='general')  # 用途: encrypt/decrypt/sign/general
    is_default = db.Column(db.Boolean, default=False)  # 是否默认配置

    # 加密算法组合 (JSON数组, 如 ["SM2", "SM4", "SM3", "AES", "DES", "RSA"])
    algorithms = db.Column(db.Text, default='["SM4"]')

    # 编码组合 (JSON数组, 如 ["Base64", "HEX", "URL", "Unicode"])
    encodings = db.Column(db.Text, default='[]')

    # SM4 配置
    sm4_key = db.Column(db.String(64))
    sm4_mode = db.Column(db.String(10), default='ECB')
    sm4_iv = db.Column(db.String(32))

    # SM2 配置
    sm2_public_key = db.Column(db.String(256))
    sm2_private_key = db.Column(db.String(256))

    # SM3 配置
    sm3_salt = db.Column(db.String(64))

    # AES 配置
    aes_key = db.Column(db.String(64))
    aes_mode = db.Column(db.String(10), default='ECB')
    aes_iv = db.Column(db.String(32))

    # DES 配置
    des_key = db.Column(db.String(32))
    des_mode = db.Column(db.String(10), default='ECB')
    des_iv = db.Column(db.String(32))

    # 3DES 配置
    des3_key = db.Column(db.String(64))
    des3_mode = db.Column(db.String(10), default='ECB')
    des3_iv = db.Column(db.String(32))

    # RC4 配置
    rc4_key = db.Column(db.String(64))

    # Blowfish 配置
    blowfish_key = db.Column(db.String(64))
    blowfish_mode = db.Column(db.String(10), default='ECB')
    blowfish_iv = db.Column(db.String(32))

    # RSA 配置
    rsa_public_key = db.Column(db.Text)
    rsa_private_key = db.Column(db.Text)

    # Base64 配置
    base64_enabled = db.Column(db.Boolean, default=False)

    # Hash 配置 (MD5, SHA1, SHA256, SHA512)
    hash_type = db.Column(db.String(20), default='MD5')
    hash_salt = db.Column(db.String(64))

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def get_algorithms(self):
        """获取算法列表"""
        import json
        try:
            return json.loads(self.algorithms) if self.algorithms else ["SM4"]
        except:
            return ["SM4"]

    def set_algorithms(self, algo_list):
        """设置算法列表"""
        import json
        self.algorithms = json.dumps(algo_list, ensure_ascii=False)

    def get_encodings(self):
        """获取编码列表"""
        import json
        try:
            return json.loads(self.encodings) if self.encodings else []
        except:
            return []

    def set_encodings(self, encoding_list):
        """设置编码列表"""
        import json
        self.encodings = json.dumps(encoding_list, ensure_ascii=False)

    def to_dict(self):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'cipherdesk_project_id': self.cipherdesk_project_id,
            'name': self.name,
            'purpose': self.purpose or 'general',
            'is_default': self.is_default,
            'algorithms': self.get_algorithms(),
            'encodings': self.get_encodings(),
            'sm4_key': self.sm4_key,
            'sm4_mode': self.sm4_mode,
            'sm4_iv': self.sm4_iv,
            'sm2_public_key': self.sm2_public_key,
            'sm2_private_key': self.sm2_private_key,
            'sm3_salt': self.sm3_salt,
            'aes_key': self.aes_key,
            'aes_mode': self.aes_mode,
            'aes_iv': self.aes_iv,
            'des_key': self.des_key,
            'des_mode': self.des_mode,
            'des_iv': self.des_iv,
            'des3_key': self.des3_key,
            'des3_mode': self.des3_mode,
            'des3_iv': self.des3_iv,
            'rc4_key': self.rc4_key,
            'blowfish_key': self.blowfish_key,
            'blowfish_mode': self.blowfish_mode,
            'blowfish_iv': self.blowfish_iv,
            'rsa_public_key': self.rsa_public_key,
            'rsa_private_key': self.rsa_private_key,
            'base64_enabled': self.base64_enabled,
            'hash_type': self.hash_type,
            'hash_salt': self.hash_salt,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }


class CryptoHistory(db.Model):
    """加密操作历史记录模型"""
    __tablename__ = 'crypto_history'

    id = db.Column(db.Integer, primary_key=True)
    operation_type = db.Column(db.String(50), nullable=False)
    input_value = db.Column(db.Text, nullable=False)
    output_value = db.Column(db.Text, nullable=False)
    sm4_mode = db.Column(db.String(10))
    sm4_key = db.Column(db.String(64))
    sm2_public_key = db.Column(db.String(512))
    tags = db.Column(db.Text)
    raw_request = db.Column(db.Text)
    raw_response = db.Column(db.Text)
    # HTTP 请求信息
    http_url = db.Column(db.String(500))
    http_method = db.Column(db.String(10))
    http_headers = db.Column(db.Text)
    http_body = db.Column(db.Text)
    # API 接口信息
    api_name = db.Column(db.String(200))
    api_path = db.Column(db.String(500))
    api_description = db.Column(db.Text)
    # 项目关联
    project_id = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'operation_type': self.operation_type,
            'input_value': self.input_value,
            'output_value': self.output_value,
            'sm4_mode': self.sm4_mode,
            'sm4_key': self.sm4_key,
            'sm2_public_key': self.sm2_public_key,
            'tags': self.tags,
            'raw_request': self.raw_request,
            'raw_response': self.raw_response,
            'http_url': self.http_url,
            'http_method': self.http_method,
            'http_headers': self.http_headers,
            'http_body': self.http_body,
            'api_name': self.api_name,
            'api_path': self.api_path,
            'api_description': self.api_description,
            'project_id': self.project_id,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }

    def to_tuple(self):
        """转换为元组 (用于兼容前端)"""
        return (
            self.id,
            self.operation_type,
            self.input_value,
            self.output_value,
            self.sm4_mode,
            self.sm4_key,
            self.sm2_public_key,
            self.tags,
            self.raw_request,
            self.raw_response,
            self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            # HTTP 请求信息
            self.http_url,
            self.http_method,
            self.http_headers,
            self.http_body,
            # API 接口信息
            self.api_name,
            self.api_path,
            self.api_description,
            # 项目关联
            self.project_id,
        )


class OperationLog(db.Model):
    """操作日志模型"""
    __tablename__ = 'operation_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_action': self.user_action,
            'details': self.details,
            'ip_address': self.ip_address,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class ExportTask(db.Model):
    """导出任务记录模型"""
    __tablename__ = 'export_tasks'

    id = db.Column(db.String(50), primary_key=True)
    project_id = db.Column(db.String(20))
    project_name = db.Column(db.String(100))
    format = db.Column(db.String(20))  # zip, md, pdf, excel
    status = db.Column(db.String(20), default='completed')
    progress = db.Column(db.Integer, default=100)
    message = db.Column(db.String(200))
    filename = db.Column(db.String(200))
    file_size = db.Column(db.Integer)  # 文件大小（字节）
    file_data = db.Column(db.LargeBinary)  # 文件二进制数据
    error = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)

    def to_dict(self):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'project_name': self.project_name,
            'format': self.format,
            'status': self.status,
            'progress': self.progress,
            'message': self.message,
            'filename': self.filename,
            'file_size': self.file_size,
            'error': self.error,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'completed_at': self.completed_at.strftime('%Y-%m-%d %H:%M:%S') if self.completed_at else None,
            'has_file': self.file_data is not None,
        }


class ReportTemplate(db.Model):
    """报告模板模型"""
    __tablename__ = 'report_templates'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(500))
    template_type = db.Column(db.String(20), default='custom')  # preset/custom
    preset_name = db.Column(db.String(50))  # audit/key_inventory/project_overview

    # 模板配置 (JSON)
    # 包含：sections, date_range, project_filter, format_options 等
    config_json = db.Column(db.Text, default='{}')

    # 默认导出格式
    default_format = db.Column(db.String(20), default='md')  # md/pdf/zip/excel

    # 是否内置模板
    is_builtin = db.Column(db.Boolean, default=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def get_config(self):
        """获取配置"""
        import json
        try:
            return json.loads(self.config_json) if self.config_json else {}
        except:
            return {}

    def set_config(self, config_dict):
        """设置配置"""
        import json
        self.config_json = json.dumps(config_dict, ensure_ascii=False)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'template_type': self.template_type,
            'preset_name': self.preset_name,
            'config': self.get_config(),
            'default_format': self.default_format,
            'is_builtin': self.is_builtin,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None,
        }


class Project(db.Model):
    """项目分组模型"""
    __tablename__ = 'projects'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.String(200))
    # 加密算法组合 (JSON数组, 如 ["SM2", "SM4", "SM3"])
    algorithms = db.Column(db.Text, default='["SM4"]')
    # SM4 配置
    sm4_key = db.Column(db.String(64))
    sm4_mode = db.Column(db.String(10), default='ECB')
    sm4_iv = db.Column(db.String(32))
    # SM2 配置
    sm2_public_key = db.Column(db.String(256))
    sm2_private_key = db.Column(db.String(256))
    # SM3 配置
    sm3_salt = db.Column(db.String(64))
    # AES 配置
    aes_key = db.Column(db.String(64))
    aes_mode = db.Column(db.String(10), default='ECB')
    aes_iv = db.Column(db.String(32))

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def get_algorithms(self):
        """获取算法列表"""
        import json
        try:
            return json.loads(self.algorithms) if self.algorithms else ["SM4"]
        except:
            return ["SM4"]

    def set_algorithms(self, algo_list):
        """设置算法列表"""
        import json
        self.algorithms = json.dumps(algo_list, ensure_ascii=False)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'algorithms': self.get_algorithms(),
            'sm4_key': self.sm4_key,
            'sm4_mode': self.sm4_mode,
            'sm4_iv': self.sm4_iv,
            'sm2_public_key': self.sm2_public_key,
            'sm2_private_key': self.sm2_private_key,
            'sm3_salt': self.sm3_salt,
            'aes_key': self.aes_key,
            'aes_mode': self.aes_mode,
            'aes_iv': self.aes_iv,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }


class QuickCryptoHistory(db.Model):
    """快速排查历史记录模型"""
    __tablename__ = 'quick_crypto_history'

    id = db.Column(db.Integer, primary_key=True)
    algorithm = db.Column(db.String(20), nullable=False)  # sm4, aes, des, 3des, sm2, rsa
    operation_type = db.Column(db.String(20), nullable=False)  # encrypt, decrypt
    input_value = db.Column(db.Text, nullable=False)
    output_value = db.Column(db.Text, nullable=False)
    mode = db.Column(db.String(10))  # ECB, CBC, CTR, OFB, CFB
    key = db.Column(db.String(200))  # 密钥（脱敏存储）
    iv = db.Column(db.String(200))  # IV（脱敏存储）
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'algorithm': self.algorithm,
            'operation_type': self.operation_type,
            'input': self.input_value,
            'output': self.output_value,
            'mode': self.mode,
            'key': self.key,
            'iv': self.iv,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
