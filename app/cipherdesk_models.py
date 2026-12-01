from app import db
from datetime import datetime


class User(db.Model):
    """系统用户模型"""
    __tablename__ = 'cipherdesk_users'

    id = db.Column(db.Integer, primary_key=True)
    uid = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(50), nullable=False)
    handle = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(200))
    role = db.Column(db.String(50), default='项目开发者')
    scope = db.Column(db.String(200), default='—')
    initials = db.Column(db.String(4))
    mfa = db.Column(db.String(20), default='未绑定')
    state = db.Column(db.String(20), default='启用')
    password_hash = db.Column(db.String(256))
    last_login = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.uid,
            'name': self.name,
            'handle': self.handle,
            'email': self.email,
            'role': self.role,
            'scope': self.scope,
            'initials': self.initials or self.name[:2],
            'mfa': self.mfa,
            'state': self.state,
            'last': self.last_login.strftime('%Y-%m-%d %H:%M:%S') if self.last_login else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
        }


class Role(db.Model):
    """角色模型"""
    __tablename__ = 'cipherdesk_roles'

    id = db.Column(db.Integer, primary_key=True)
    rid = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(50), nullable=False)
    members = db.Column(db.Integer, default=0)
    caps = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.rid,
            'name': self.name,
            'members': self.members,
            'caps': self.caps,
        }


class CryptoRule(db.Model):
    """加解密规则模型"""
    __tablename__ = 'cipherdesk_rules'

    id = db.Column(db.Integer, primary_key=True)
    rid = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    algo = db.Column(db.String(50), nullable=False)
    mode = db.Column(db.String(20), default='—')
    padding = db.Column(db.String(20), default='Pkcs7')
    key_ref = db.Column(db.String(200))
    key_bits = db.Column(db.Integer)
    iv_mode = db.Column(db.String(100), default='—')
    field = db.Column(db.String(100))
    project_id = db.Column(db.String(20))
    status = db.Column(db.String(20), default='启用')
    note = db.Column(db.Text)
    hits = db.Column(db.Integer, default=0)
    fail_rate = db.Column(db.Float, default=0.0)
    operator = db.Column(db.String(50))
    is_seed = db.Column(db.Boolean, default=False)
    is_deleted = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.rid,
            'name': self.name,
            'algo': self.algo,
            'mode': self.mode,
            'padding': self.padding,
            'keyRef': self.key_ref,
            'keyBits': self.key_bits,
            'ivMode': self.iv_mode,
            'field': self.field,
            'project': self.project_id,
            'status': self.status,
            'note': self.note,
            'hits': self.hits,
            'failRate': self.fail_rate,
            'operator': self.operator,
            'updated': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None,
        }


class CryptoRecord(db.Model):
    """加解密记录模型"""
    __tablename__ = 'cipherdesk_records'

    id = db.Column(db.Integer, primary_key=True)
    record_id = db.Column(db.String(20), unique=True, nullable=False)
    ts = db.Column(db.DateTime, default=datetime.utcnow)
    direction = db.Column(db.String(10), nullable=False)
    rule_id = db.Column(db.String(20))
    rule_name = db.Column(db.String(200))
    algo = db.Column(db.String(100))
    project_id = db.Column(db.String(20))
    field = db.Column(db.String(100))
    size_in = db.Column(db.Integer)
    size_out = db.Column(db.Integer)
    status = db.Column(db.String(20), default='成功')
    error = db.Column(db.Text)
    ms = db.Column(db.Float)
    actor = db.Column(db.String(50))
    trace_id = db.Column(db.String(64))
    requested_by = db.Column(db.String(100))
    input_value = db.Column(db.Text)
    output_value = db.Column(db.Text)
    # HTTP 请求/响应
    http_url = db.Column(db.String(500))
    http_method = db.Column(db.String(10))
    http_desc = db.Column(db.String(200))
    http_request = db.Column(db.Text)
    http_response = db.Column(db.Text)
    # 逻辑删除
    is_deleted = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.record_id,
            'ts': self.ts.strftime('%Y-%m-%d %H:%M:%S') if self.ts else None,
            'direction': self.direction,
            'ruleId': self.rule_id,
            'rule': self.rule_name,
            'algo': self.algo,
            'project': self.project_id,
            'field': self.field,
            'sizeIn': self.size_in,
            'sizeOut': self.size_out,
            'status': self.status,
            'error': self.error,
            'ms': self.ms,
            'actor': self.actor,
            'traceId': self.trace_id,
            'requestedBy': self.requested_by,
        }


class HttpRequestRecord(db.Model):
    """HTTP 请求记录模型"""
    __tablename__ = 'cipherdesk_http_records'

    id = db.Column(db.Integer, primary_key=True)
    record_id = db.Column(db.String(20), unique=True, nullable=False)
    ts = db.Column(db.DateTime, default=datetime.utcnow)
    method = db.Column(db.String(10))
    path = db.Column(db.String(500))
    status = db.Column(db.Integer)
    ms = db.Column(db.Integer)
    size = db.Column(db.Integer)
    ip = db.Column(db.String(50))
    actor = db.Column(db.String(50))
    project_id = db.Column(db.String(20))
    source = db.Column(db.String(100))
    trace_id = db.Column(db.String(64))
    req_headers = db.Column(db.Text)
    req_body = db.Column(db.Text)
    res_headers = db.Column(db.Text)
    res_body = db.Column(db.Text)
    phases = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        import json
        return {
            'id': self.record_id,
            'ts': self.ts.strftime('%Y-%m-%d %H:%M:%S') if self.ts else None,
            'method': self.method,
            'path': self.path,
            'status': self.status,
            'ms': self.ms,
            'size': self.size,
            'ip': self.ip,
            'actor': self.actor,
            'project': self.project_id,
            'source': self.source,
            'traceId': self.trace_id,
            'reqHeaders': json.loads(self.req_headers) if self.req_headers else {},
            'reqBody': self.req_body,
            'resHeaders': json.loads(self.res_headers) if self.res_headers else {},
            'resBody': self.res_body,
            'phases': json.loads(self.phases) if self.phases else [],
        }


class DbConnection(db.Model):
    """数据库连接配置模型"""
    __tablename__ = 'cipherdesk_db_connections'

    id = db.Column(db.Integer, primary_key=True)
    conn_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    kind = db.Column(db.String(50))
    host = db.Column(db.String(200))
    port = db.Column(db.Integer)
    database = db.Column(db.String(200))
    user = db.Column(db.String(100))
    pool = db.Column(db.Integer, default=10)
    ssl = db.Column(db.Boolean, default=False)
    role = db.Column(db.String(50))
    status = db.Column(db.String(20), default='未测试')
    latency = db.Column(db.Integer)
    storage = db.Column(db.Float, default=0)
    checked_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.conn_id,
            'name': self.name,
            'kind': self.kind,
            'host': self.host,
            'port': self.port,
            'database': self.database,
            'user': self.user,
            'pool': self.pool,
            'ssl': self.ssl,
            'role': self.role,
            'status': self.status,
            'latency': self.latency,
            'checked': self.checked_at.strftime('%Y-%m-%d %H:%M:%S') if self.checked_at else None,
            'storage': self.storage,
        }


class BackupRecord(db.Model):
    """备份记录模型"""
    __tablename__ = 'cipherdesk_backups'

    id = db.Column(db.Integer, primary_key=True)
    backup_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    target = db.Column(db.String(200))
    mode = db.Column(db.String(20))
    size = db.Column(db.Float)
    rows = db.Column(db.Integer)
    status = db.Column(db.String(20), default='完成')
    duration = db.Column(db.String(20))
    checksum = db.Column(db.String(100))
    keep = db.Column(db.String(20))
    at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.backup_id,
            'name': self.name,
            'target': self.target,
            'mode': self.mode,
            'size': self.size,
            'rows': self.rows,
            'status': self.status,
            'dur': self.duration,
            'checksum': self.checksum,
            'keep': self.keep,
            'at': self.at.strftime('%Y-%m-%d %H:%M:%S') if self.at else None,
        }


class ProjectCategory(db.Model):
    """项目分类模型"""
    __tablename__ = 'cipherdesk_categories'

    id = db.Column(db.Integer, primary_key=True)
    cat_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        project_count = CipherdeskProject.query.filter_by(category_id=self.cat_id).count()
        rule_count = CryptoRule.query.filter_by(project_id=self.cat_id).count()
        return {
            'id': self.cat_id,
            'name': self.name,
            'projects': project_count,
            'rules': rule_count,
            'note': self.note,
        }


class CipherdeskProject(db.Model):
    """CIPHERDESK 项目模型"""
    __tablename__ = 'cipherdesk_projects'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.String(20), unique=True, nullable=False)
    code = db.Column(db.String(50), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    category_id = db.Column(db.String(20))
    owner = db.Column(db.String(50))
    # 新增字段
    environment = db.Column(db.String(50), default='生产环境')  # UAT/生产环境/测试环境/其他类型
    project_type = db.Column(db.String(50), default='WEB')  # 小程序/WEB/H5
    api_count = db.Column(db.Integer, default=0)  # 接口条数
    owner_contact = db.Column(db.String(100))  # 负责人联系方式
    test_type = db.Column(db.String(50))  # 渗透测试/漏洞复测
    test_date = db.Column(db.Date)  # 测试日期
    remark = db.Column(db.Text)  # 备注
    rules = db.Column(db.Integer, default=0)
    records_24h = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='运行中')
    description = db.Column(db.Text)
    is_seed = db.Column(db.Boolean, default=False)
    is_deleted = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.project_id,
            'code': self.code,
            'name': self.name,
            'cat': self.category_id,
            'owner': self.owner,
            'environment': self.environment,
            'projectType': self.project_type,
            'apiCount': self.api_count,
            'ownerContact': self.owner_contact,
            'testType': self.test_type,
            'testDate': self.test_date.strftime('%Y-%m-%d') if self.test_date else None,
            'remark': self.remark,
            'rules': self.rules,
            'records24h': self.records_24h,
            'status': self.status,
            'description': self.description,
            'createdAt': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None,
        }


class LogRecord(db.Model):
    """操作日志模型"""
    __tablename__ = 'cipherdesk_logs'

    id = db.Column(db.Integer, primary_key=True)
    log_id = db.Column(db.String(20), unique=True, nullable=False)
    ts = db.Column(db.DateTime, default=datetime.utcnow)
    actor = db.Column(db.String(50))
    action = db.Column(db.String(200))
    target = db.Column(db.String(200))
    detail = db.Column(db.Text)
    ip = db.Column(db.String(50))
    result = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.log_id,
            'ts': self.ts.strftime('%Y-%m-%d %H:%M:%S') if self.ts else None,
            'actor': self.actor,
            'action': self.action,
            'target': self.target,
            'detail': self.detail,
            'ip': self.ip,
            'result': self.result,
        }


class DataRecord(db.Model):
    """数据管理模型"""
    __tablename__ = 'cipherdesk_data'

    id = db.Column(db.Integer, primary_key=True)
    data_id = db.Column(db.String(20), unique=True, nullable=False)
    key = db.Column(db.String(200))
    project_id = db.Column(db.String(20))
    field = db.Column(db.String(100))
    algo = db.Column(db.String(100))
    cipher = db.Column(db.Text)
    rows = db.Column(db.Integer, default=0)
    size = db.Column(db.Float, default=0)
    masked = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.data_id,
            'key': self.key,
            'project': self.project_id,
            'field': self.field,
            'algo': self.algo,
            'cipher': self.cipher,
            'rows': self.rows,
            'size': self.size,
            'masked': self.masked,
            'updated': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None,
        }
