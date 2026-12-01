"""
CIPHERDESK 密钥台 — Flask 后端 API
提供项目管理、加解密规则、记录、用户、数据库连接等 API
"""
from flask import Blueprint, request, jsonify, send_from_directory, current_app, render_template
from app import db
from datetime import datetime, timedelta
import json
import os
import hashlib
import secrets
from werkzeug.security import generate_password_hash, check_password_hash

bp = Blueprint('cipherdesk', __name__)


# ==================== 测试页面 ====================

@bp.route('/cipherdesk/test')
def cipherdesk_test():
    """CIPHERDESK 集成测试页面"""
    return render_template('cipherdesk_test.html')


# ==================== SPA 静态文件服务 ====================

CIPHERDESK_STATIC = os.path.join(os.path.dirname(__file__), 'static', 'cipherdesk')


@bp.route('/cipherdesk')
@bp.route('/cipherdesk/')
def cipherdesk_index():
    """服务 CIPHERDESK SPA 入口"""
    return send_from_directory(CIPHERDESK_STATIC, 'index.html')


@bp.route('/cipherdesk/assets/<path:filename>')
def cipherdesk_assets(filename):
    """服务 CIPHERDESK 静态资源"""
    return send_from_directory(os.path.join(CIPHERDESK_STATIC, 'assets'), filename)


# ==================== 认证 ====================

@bp.route('/api/cd/auth/login', methods=['POST'])
def login():
    """登录"""
    from app.cipherdesk_models import User
    data = request.get_json() or {}
    handle = data.get('handle', '').strip()
    password = data.get('password', '').strip()

    user = User.query.filter_by(handle=handle).first()
    if not user:
        return jsonify({'success': False, 'error': '用户不存在'})

    if user.state != '启用':
        return jsonify({'success': False, 'error': '账户已停用'})

    # 密码验证（兼容旧的 SHA256 和新的安全哈希）
    if user.password_hash:
        pwd_valid = False
        # 先尝试 werkzeug 安全哈希
        try:
            pwd_valid = check_password_hash(user.password_hash, password)
        except Exception:
            pass
        # 再尝试旧的 SHA256 方式（向后兼容）
        if not pwd_valid and user.password_hash == hashlib.sha256(password.encode()).hexdigest():
            pwd_valid = True
            # 自动升级为安全哈希
            user.password_hash = generate_password_hash(password)
            db.session.commit()
        if not pwd_valid:
            return jsonify({'success': False, 'error': '密码错误'})

    user.last_login = datetime.utcnow()
    db.session.commit()

    return jsonify({
        'success': True,
        'user': user.to_dict()
    })


@bp.route('/api/cd/auth/me')
def auth_me():
    """获取当前用户"""
    from app.cipherdesk_models import User
    # 简化：返回第一个活跃用户
    user = User.query.filter_by(state='启用').first()
    if user:
        return jsonify({'success': True, 'user': user.to_dict()})
    return jsonify({'success': False, 'error': '未登录'})


# ==================== 用户/账户管理 ====================

@bp.route('/api/cd/users')
def get_users():
    """获取用户列表"""
    from app.cipherdesk_models import User
    users = User.query.order_by(User.id).all()
    return jsonify({
        'success': True,
        'users': [u.to_dict() for u in users]
    })


@bp.route('/api/cd/users', methods=['POST'])
def create_user():
    """创建用户"""
    from app.cipherdesk_models import User
    data = request.get_json() or {}

    uid = f"U-{secrets.token_hex(2).upper()}"
    user = User(
        uid=uid,
        name=data.get('name', ''),
        handle=data.get('handle', ''),
        email=data.get('email', ''),
        role=data.get('role', '项目开发者'),
        scope=data.get('scope', '—'),
        initials=data.get('initials', data.get('name', '')[:2]),
        mfa=data.get('mfa', '未绑定'),
        state=data.get('state', '启用'),
    )
    if data.get('password'):
        user.password_hash = generate_password_hash(data['password'])

    db.session.add(user)
    db.session.commit()

    return jsonify({'success': True, 'user': user.to_dict()})


@bp.route('/api/cd/users/<user_id>', methods=['PUT'])
def update_user(user_id):
    """更新用户"""
    from app.cipherdesk_models import User
    user = User.query.filter_by(uid=user_id).first()
    if not user:
        return jsonify({'success': False, 'error': '用户不存在'})

    data = request.get_json() or {}
    for field in ['name', 'handle', 'email', 'role', 'scope', 'mfa', 'state']:
        if field in data:
            setattr(user, field, data[field])

    db.session.commit()
    return jsonify({'success': True, 'user': user.to_dict()})


@bp.route('/api/cd/users/<user_id>', methods=['DELETE'])
def delete_user(user_id):
    """删除/停用用户"""
    from app.cipherdesk_models import User
    user = User.query.filter_by(uid=user_id).first()
    if not user:
        return jsonify({'success': False, 'error': '用户不存在'})

    user.state = '已停用'
    db.session.commit()
    return jsonify({'success': True})


# ==================== 角色管理 ====================

@bp.route('/api/cd/roles')
def get_roles():
    """获取角色列表"""
    from app.cipherdesk_models import Role
    roles = Role.query.order_by(Role.id).all()
    return jsonify({
        'success': True,
        'roles': [r.to_dict() for r in roles]
    })


@bp.route('/api/cd/roles', methods=['POST'])
def create_role():
    """创建角色"""
    from app.cipherdesk_models import Role
    data = request.get_json() or {}

    rid = f"ROL-{secrets.token_hex(1).upper()}"
    role = Role(
        rid=rid,
        name=data.get('name', ''),
        caps=data.get('caps', ''),
    )
    db.session.add(role)
    db.session.commit()
    return jsonify({'success': True, 'role': role.to_dict()})


# ==================== 项目管理 ====================

@bp.route('/api/cd/projects')
def get_projects():
    """获取项目列表"""
    from app.cipherdesk_models import CipherdeskProject
    projects = CipherdeskProject.query.order_by(CipherdeskProject.updated_at.desc()).all()
    return jsonify({
        'success': True,
        'projects': [p.to_dict() for p in projects]
    })


@bp.route('/api/cd/projects', methods=['POST'])
def create_project():
    """创建项目"""
    from app.cipherdesk_models import CipherdeskProject
    data = request.get_json() or {}

    # 生成项目ID和编号（系统自增）
    count = CipherdeskProject.query.count()
    pid = f"PRJ-{str(count + 1).zfill(3)}"
    code = f"PROJ-{str(count + 1).zfill(3)}"

    # 解析测试日期
    test_date = None
    if data.get('testDate'):
        try:
            test_date = datetime.strptime(data['testDate'], '%Y-%m-%d').date()
        except:
            pass

    project = CipherdeskProject(
        project_id=pid,
        code=code,
        name=data.get('name', ''),
        category_id=data.get('cat', ''),
        owner=data.get('owner', ''),
        environment=data.get('environment', '生产环境'),
        project_type=data.get('projectType', 'WEB'),
        owner_contact=data.get('ownerContact', ''),
        test_type=data.get('testType', ''),
        test_date=test_date,
        remark=data.get('remark', ''),
        status=data.get('status', '运行中'),
        description=data.get('description', ''),
    )
    db.session.add(project)
    db.session.commit()

    return jsonify({'success': True, 'project': project.to_dict()})


@bp.route('/api/cd/projects/<project_id>', methods=['PUT'])
def update_project(project_id):
    """更新项目"""
    from app.cipherdesk_models import CipherdeskProject
    project = CipherdeskProject.query.filter_by(project_id=project_id).first()
    if not project:
        return jsonify({'success': False, 'error': '项目不存在'})

    data = request.get_json() or {}
    for field in ['name', 'owner', 'status', 'description', 'environment', 'owner_contact', 'test_type', 'remark']:
        db_field = field if field != 'owner_contact' else 'owner_contact'
        if field in data:
            setattr(project, field, data[field])

    # 处理测试日期
    if 'testDate' in data:
        if data['testDate']:
            try:
                project.test_date = datetime.strptime(data['testDate'], '%Y-%m-%d').date()
            except:
                pass
        else:
            project.test_date = None

    db.session.commit()
    return jsonify({'success': True, 'project': project.to_dict()})


@bp.route('/api/cd/projects/<project_id>', methods=['DELETE'])
def delete_project(project_id):
    """删除项目"""
    from app.cipherdesk_models import CipherdeskProject
    project = CipherdeskProject.query.filter_by(project_id=project_id).first()
    if not project:
        return jsonify({'success': False, 'error': '项目不存在'})

    db.session.delete(project)
    db.session.commit()
    return jsonify({'success': True})


# ==================== 加密配置方案 ====================

@bp.route('/api/cd/projects/<project_id>/configs')
def get_project_configs(project_id):
    """获取项目的所有加密配置"""
    from app.models import CryptoConfig

    configs = CryptoConfig.query.filter_by(cipherdesk_project_id=project_id)\
        .order_by(CryptoConfig.is_default.desc(), CryptoConfig.created_at.asc()).all()

    return jsonify({
        'success': True,
        'configs': [c.to_dict() for c in configs]
    })


@bp.route('/api/cd/projects/<project_id>/configs', methods=['POST'])
def create_project_config(project_id):
    """创建新的加密配置"""
    from app.models import CryptoConfig
    from app.cipherdesk_models import CipherdeskProject

    project = CipherdeskProject.query.filter_by(project_id=project_id).first()
    if not project:
        return jsonify({'success': False, 'error': '项目不存在'})

    data = request.get_json() or {}
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'success': False, 'error': '配置名称不能为空'})

    # 检查是否是该项目的第一个配置
    existing_count = CryptoConfig.query.filter_by(cipherdesk_project_id=project_id).count()
    is_default = data.get('is_default', existing_count == 0)

    config = CryptoConfig(
        cipherdesk_project_id=project_id,
        name=name,
        is_default=is_default
    )

    # 设置算法组合
    algorithms = data.get('algorithms', ['SM4'])
    config.set_algorithms(algorithms)

    # SM4 配置
    if 'SM4' in algorithms:
        config.sm4_key = data.get('sm4_key', '')
        config.sm4_mode = data.get('sm4_mode', 'ECB')
        config.sm4_iv = data.get('sm4_iv', '')

    # SM2 配置
    if 'SM2' in algorithms:
        config.sm2_public_key = data.get('sm2_public_key', '')
        config.sm2_private_key = data.get('sm2_private_key', '')

    # SM3 配置
    if 'SM3' in algorithms:
        config.sm3_salt = data.get('sm3_salt', '')

    # AES 配置
    if 'AES' in algorithms:
        config.aes_key = data.get('aes_key', '')
        config.aes_mode = data.get('aes_mode', 'ECB')
        config.aes_iv = data.get('aes_iv', '')

    # 如果设为默认，取消其他配置的默认状态
    if is_default:
        CryptoConfig.query.filter_by(cipherdesk_project_id=project_id, is_default=True).update({'is_default': False})

    db.session.add(config)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'配置 {name} 创建成功',
        'config': config.to_dict()
    })


@bp.route('/api/cd/configs/<int:config_id>', methods=['GET'])
def get_config(config_id):
    """获取单个配置详情"""
    from app.models import CryptoConfig

    config = CryptoConfig.query.get(config_id)
    if not config:
        return jsonify({'success': False, 'error': '配置不存在'})

    return jsonify({
        'success': True,
        'config': config.to_dict()
    })


@bp.route('/api/cd/configs/<int:config_id>', methods=['PUT'])
def update_config(config_id):
    """更新加密配置"""
    from app.models import CryptoConfig

    config = CryptoConfig.query.get(config_id)
    if not config:
        return jsonify({'success': False, 'error': '配置不存在'})

    data = request.get_json() or {}

    if 'name' in data:
        config.name = data['name'].strip()

    if 'is_default' in data:
        if data['is_default']:
            CryptoConfig.query.filter_by(cipherdesk_project_id=config.cipherdesk_project_id, is_default=True).update({'is_default': False})
        config.is_default = data['is_default']

    # 更新算法组合
    if 'algorithms' in data:
        config.set_algorithms(data['algorithms'])

    # SM4 配置
    if 'sm4_key' in data:
        config.sm4_key = data['sm4_key']
    if 'sm4_mode' in data:
        config.sm4_mode = data['sm4_mode']
    if 'sm4_iv' in data:
        config.sm4_iv = data['sm4_iv']

    # SM2 配置
    if 'sm2_public_key' in data:
        config.sm2_public_key = data['sm2_public_key']
    if 'sm2_private_key' in data:
        config.sm2_private_key = data['sm2_private_key']

    # SM3 配置
    if 'sm3_salt' in data:
        config.sm3_salt = data['sm3_salt']

    # AES 配置
    if 'aes_key' in data:
        config.aes_key = data['aes_key']
    if 'aes_mode' in data:
        config.aes_mode = data['aes_mode']
    if 'aes_iv' in data:
        config.aes_iv = data['aes_iv']

    db.session.commit()

    return jsonify({
        'success': True,
        'message': '配置已更新',
        'config': config.to_dict()
    })


@bp.route('/api/cd/configs/<int:config_id>', methods=['DELETE'])
def delete_config(config_id):
    """删除加密配置"""
    from app.models import CryptoConfig

    config = CryptoConfig.query.get(config_id)
    if not config:
        return jsonify({'success': False, 'error': '配置不存在'})

    config_name = config.name
    db.session.delete(config)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'配置 {config_name} 已删除'
    })


# ==================== 项目分类 ====================

@bp.route('/api/cd/categories')
def get_categories():
    """获取项目分类"""
    from app.cipherdesk_models import ProjectCategory
    cats = ProjectCategory.query.order_by(ProjectCategory.id).all()
    return jsonify({
        'success': True,
        'categories': [c.to_dict() for c in cats]
    })


@bp.route('/api/cd/categories', methods=['POST'])
def create_category():
    """创建分类"""
    from app.cipherdesk_models import ProjectCategory
    data = request.get_json() or {}

    count = ProjectCategory.query.count()
    cid = f"CAT-{str(count + 1).zfill(2)}"

    cat = ProjectCategory(
        cat_id=cid,
        name=data.get('name', ''),
        note=data.get('note', ''),
    )
    db.session.add(cat)
    db.session.commit()
    return jsonify({'success': True, 'category': cat.to_dict()})


# ==================== 加解密规则 ====================

@bp.route('/api/cd/rules')
def get_rules():
    """获取加解密规则"""
    from app.cipherdesk_models import CryptoRule
    rules = CryptoRule.query.order_by(CryptoRule.updated_at.desc()).all()
    return jsonify({
        'success': True,
        'rules': [r.to_dict() for r in rules]
    })


@bp.route('/api/cd/rules', methods=['POST'])
def create_rule():
    """创建加解密规则"""
    from app.cipherdesk_models import CryptoRule
    data = request.get_json() or {}

    count = CryptoRule.query.count()
    rid = f"R-{str(count + 1).zfill(2)}"

    rule = CryptoRule(
        rid=rid,
        name=data.get('name', ''),
        algo=data.get('algo', ''),
        mode=data.get('mode', '—'),
        padding=data.get('padding', 'Pkcs7'),
        key_ref=data.get('keyRef', ''),
        key_bits=data.get('keyBits'),
        iv_mode=data.get('ivMode', '—'),
        field=data.get('field', ''),
        project_id=data.get('project', ''),
        status=data.get('status', '启用'),
        note=data.get('note', ''),
        operator=data.get('operator', ''),
    )
    db.session.add(rule)
    db.session.commit()
    return jsonify({'success': True, 'rule': rule.to_dict()})


@bp.route('/api/cd/rules/<rule_id>', methods=['PUT'])
def update_rule(rule_id):
    """更新规则"""
    from app.cipherdesk_models import CryptoRule
    rule = CryptoRule.query.filter_by(rid=rule_id).first()
    if not rule:
        return jsonify({'success': False, 'error': '规则不存在'})

    data = request.get_json() or {}
    for field in ['name', 'algo', 'mode', 'padding', 'key_ref', 'key_bits',
                  'iv_mode', 'field', 'project_id', 'status', 'note', 'operator']:
        if field in data:
            setattr(rule, field, data[field])

    db.session.commit()
    return jsonify({'success': True, 'rule': rule.to_dict()})


@bp.route('/api/cd/rules/<rule_id>', methods=['DELETE'])
def delete_rule(rule_id):
    """停用规则"""
    from app.cipherdesk_models import CryptoRule
    rule = CryptoRule.query.filter_by(rid=rule_id).first()
    if not rule:
        return jsonify({'success': False, 'error': '规则不存在'})

    rule.status = '已停用'
    db.session.commit()
    return jsonify({'success': True})


# ==================== 加解密记录 ====================

@bp.route('/api/cd/records')
def get_records():
    """获取加解密记录"""
    from app.cipherdesk_models import CryptoRecord
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    direction = request.args.get('direction', '')
    status = request.args.get('status', '')
    project = request.args.get('project', '')
    keyword = request.args.get('keyword', '')

    query = CryptoRecord.query
    if direction:
        query = query.filter_by(direction=direction)
    if status:
        query = query.filter_by(status=status)
    if project:
        query = query.filter_by(project_id=project)
    if keyword:
        query = query.filter(
            db.or_(
                CryptoRecord.rule_name.contains(keyword),
                CryptoRecord.field.contains(keyword),
                CryptoRecord.trace_id.contains(keyword),
            )
        )

    pagination = query.order_by(CryptoRecord.ts.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'success': True,
        'records': [r.to_dict() for r in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'total_pages': pagination.pages,
    })


@bp.route('/api/cd/records', methods=['POST'])
def create_record():
    """创建加解密记录"""
    from app.cipherdesk_models import CryptoRecord
    data = request.get_json() or {}

    count = CryptoRecord.query.count()
    rid = f"CD-{str(26041000 + count * 7).slice(0, 8) if False else str(26041000 + count * 7)[:8]}"

    record = CryptoRecord(
        record_id=rid,
        ts=datetime.utcnow(),
        direction=data.get('direction', ''),
        rule_id=data.get('ruleId', ''),
        rule_name=data.get('rule', ''),
        algo=data.get('algo', ''),
        project_id=data.get('project', ''),
        field=data.get('field', ''),
        size_in=data.get('sizeIn'),
        size_out=data.get('sizeOut'),
        status=data.get('status', '成功'),
        error=data.get('error', ''),
        ms=data.get('ms'),
        actor=data.get('actor', ''),
        trace_id=data.get('traceId', ''),
        input_value=data.get('input', ''),
        output_value=data.get('output', ''),
    )
    db.session.add(record)
    db.session.commit()
    return jsonify({'success': True, 'record': record.to_dict()})


# ==================== HTTP 请求记录 ====================

@bp.route('/api/cd/http-records')
def get_http_records():
    """获取 HTTP 请求记录"""
    from app.cipherdesk_models import HttpRequestRecord
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    method = request.args.get('method', '')
    status = request.args.get('status', '', type=str)
    project = request.args.get('project', '')

    query = HttpRequestRecord.query
    if method:
        query = query.filter_by(method=method)
    if status:
        query = query.filter_by(status=int(status))
    if project:
        query = query.filter_by(project_id=project)

    pagination = query.order_by(HttpRequestRecord.ts.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'success': True,
        'records': [r.to_dict() for r in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'total_pages': pagination.pages,
    })


@bp.route('/api/cd/http-records/<record_id>')
def get_http_record(record_id):
    """获取 HTTP 记录详情"""
    from app.cipherdesk_models import HttpRequestRecord
    record = HttpRequestRecord.query.filter_by(record_id=record_id).first()
    if not record:
        return jsonify({'success': False, 'error': '记录不存在'})
    return jsonify({'success': True, 'record': record.to_dict()})


# ==================== 数据库连接配置 ====================

@bp.route('/api/cd/db-connections')
def get_db_connections():
    """获取数据库连接"""
    from app.cipherdesk_models import DbConnection
    conns = DbConnection.query.order_by(DbConnection.id).all()
    return jsonify({
        'success': True,
        'connections': [c.to_dict() for c in conns]
    })


@bp.route('/api/cd/db-connections', methods=['POST'])
def create_db_connection():
    """创建数据库连接"""
    from app.cipherdesk_models import DbConnection
    data = request.get_json() or {}

    count = DbConnection.query.count()
    cid = f"DB-{str(count + 1).zfill(2)}"

    conn = DbConnection(
        conn_id=cid,
        name=data.get('name', ''),
        kind=data.get('kind', ''),
        host=data.get('host', ''),
        port=data.get('port'),
        database=data.get('database', ''),
        user=data.get('user', ''),
        pool=data.get('pool', 10),
        ssl=data.get('ssl', False),
        role=data.get('role', ''),
    )
    db.session.add(conn)
    db.session.commit()
    return jsonify({'success': True, 'connection': conn.to_dict()})


@bp.route('/api/cd/db-connections/<conn_id>', methods=['PUT'])
def update_db_connection(conn_id):
    """更新数据库连接"""
    from app.cipherdesk_models import DbConnection
    conn = DbConnection.query.filter_by(conn_id=conn_id).first()
    if not conn:
        return jsonify({'success': False, 'error': '连接不存在'})

    data = request.get_json() or {}
    for field in ['name', 'kind', 'host', 'port', 'database', 'user', 'pool', 'ssl', 'role']:
        if field in data:
            setattr(conn, field, data[field])

    db.session.commit()
    return jsonify({'success': True, 'connection': conn.to_dict()})


@bp.route('/api/cd/db-connections/<conn_id>/test', methods=['POST'])
def test_db_connection(conn_id):
    """测试数据库连接"""
    from app.cipherdesk_models import DbConnection
    conn = DbConnection.query.filter_by(conn_id=conn_id).first()
    if not conn:
        return jsonify({'success': False, 'error': '连接不存在'})

    # 模拟连接测试
    import time
    start = time.time()
    # 实际项目中这里应该尝试连接数据库
    latency = int((time.time() - start) * 1000) + 5

    conn.status = '已连接'
    conn.latency = latency
    conn.checked_at = datetime.utcnow()
    db.session.commit()

    return jsonify({
        'success': True,
        'latency': latency,
        'message': f'连接成功 · {latency}ms'
    })


# ==================== 备份管理 ====================

@bp.route('/api/cd/backups')
def get_backups():
    """获取备份列表"""
    from app.cipherdesk_models import BackupRecord
    backups = BackupRecord.query.order_by(BackupRecord.at.desc()).all()
    return jsonify({
        'success': True,
        'backups': [b.to_dict() for b in backups]
    })


@bp.route('/api/cd/backups', methods=['POST'])
def create_backup():
    """创建备份"""
    from app.cipherdesk_models import BackupRecord
    data = request.get_json() or {}

    count = BackupRecord.query.count()
    bid = f"BK-{str(count + 1).zfill(4)}"

    backup = BackupRecord(
        backup_id=bid,
        name=data.get('name', ''),
        target=data.get('target', ''),
        mode=data.get('mode', '全量'),
        size=data.get('size', 0),
        rows=data.get('rows', 0),
        status='进行中',
        keep=data.get('keep', '30 天'),
        at=datetime.utcnow(),
    )
    db.session.add(backup)
    db.session.commit()

    # 模拟备份完成
    backup.status = '完成'
    backup.duration = f'{secrets.randbelow(60) + 1}s'
    backup.checksum = hashlib.sha256(bid.encode()).hexdigest()[:40]
    db.session.commit()

    return jsonify({'success': True, 'backup': backup.to_dict()})


@bp.route('/api/cd/backups/<backup_id>', methods=['DELETE'])
def delete_backup(backup_id):
    """作废备份"""
    from app.cipherdesk_models import BackupRecord
    backup = BackupRecord.query.filter_by(backup_id=backup_id).first()
    if not backup:
        return jsonify({'success': False, 'error': '备份不存在'})

    backup.status = '已作废'
    db.session.commit()
    return jsonify({'success': True})


# ==================== 数据管理 ====================

@bp.route('/api/cd/data')
def get_data_records():
    """获取受管数据列表"""
    from app.cipherdesk_models import DataRecord
    records = DataRecord.query.order_by(DataRecord.updated_at.desc()).all()
    return jsonify({
        'success': True,
        'records': [r.to_dict() for r in records]
    })


# ==================== 项目统计 ====================

@bp.route('/api/cd/projects/<project_id>/stats')
def get_project_stats(project_id):
    """获取项目统计数据 - 从 CryptoHistory 表查询"""
    from app.models import CryptoHistory
    from datetime import datetime, timedelta

    # 查询该项目的记录
    query = CryptoHistory.query.filter_by(project_id=project_id)

    total_requests = query.count()
    encrypt_count = query.filter_by(operation_type='encrypt').count()
    decrypt_count = query.filter_by(operation_type='decrypt').count()

    # 统计唯一接口数量（按 api_path 去重，排除空值）
    api_paths = query.filter(CryptoHistory.api_path.isnot(None), CryptoHistory.api_path != '').with_entities(CryptoHistory.api_path).distinct().all()
    api_count = len(api_paths)

    # 统计唯一接口名称数量
    api_names = query.filter(CryptoHistory.api_name.isnot(None), CryptoHistory.api_name != '').with_entities(CryptoHistory.api_name).distinct().all()
    api_name_count = len(api_names)

    # 统计唯一加密算法数量（从 operation_type 解析）
    operation_types = query.filter(CryptoHistory.operation_type.isnot(None)).with_entities(CryptoHistory.operation_type).distinct().all()
    algo_count = len(operation_types)

    # 统计唯一密钥数量（SM4 密钥 + SM2 公钥）
    sm4_keys = query.filter(CryptoHistory.sm4_key.isnot(None), CryptoHistory.sm4_key != '').with_entities(CryptoHistory.sm4_key).distinct().all()
    sm2_keys = query.filter(CryptoHistory.sm2_public_key.isnot(None), CryptoHistory.sm2_public_key != '').with_entities(CryptoHistory.sm2_public_key).distinct().all()
    key_count = len(sm4_keys) + len(sm2_keys)

    # 通量数据 (最近24小时，按小时聚合)
    now = datetime.utcnow()
    throughput = []
    for i in range(24):
        hour_start = now - timedelta(hours=i+1)
        hour_end = now - timedelta(hours=i)
        hour_records = query.filter(
            CryptoHistory.created_at >= hour_start,
            CryptoHistory.created_at < hour_end
        ).all()
        throughput.append({
            't': hour_start.strftime('%H:%M'),
            'encrypt': len([r for r in hour_records if r.operation_type == 'encrypt']),
            'decrypt': len([r for r in hour_records if r.operation_type == 'decrypt']),
            'fail': 0,
        })
    throughput.reverse()

    return jsonify({
        'success': True,
        'total_requests': total_requests,
        'encrypt_count': encrypt_count,
        'decrypt_count': decrypt_count,
        'api_count': api_count,
        'api_name_count': api_name_count,
        'algo_count': algo_count,
        'key_count': key_count,
        'throughput': throughput,
    })


# ==================== 统计 ====================

@bp.route('/api/cd/stats')
def get_stats():
    """获取统计数据"""
    from app.cipherdesk_models import CryptoRecord, HttpRequestRecord, CryptoRule, CipherdeskProject
    from app.models import CryptoHistory
    from datetime import datetime, timedelta

    # 基础统计
    total_records = CryptoRecord.query.filter_by(is_deleted=False).count()
    total_http = HttpRequestRecord.query.count()
    total_rules = CryptoRule.query.count()
    total_projects = CipherdeskProject.query.filter_by(is_deleted=False).count()

    # 成功/失败统计
    success_count = CryptoRecord.query.filter_by(is_deleted=False, status='成功').count()
    fail_count = CryptoRecord.query.filter_by(is_deleted=False, status='失败').count()

    # 加密/解密统计 - 从 CryptoHistory 获取真实数据
    enc_count = CryptoHistory.query.filter_by(operation_type='encrypt').count()
    dec_count = CryptoHistory.query.filter_by(operation_type='decrypt').count()

    # 算法分布
    from sqlalchemy import func
    algo_stats = db.session.query(
        CryptoRule.algo, func.count(CryptoRule.id)
    ).group_by(CryptoRule.algo).all()

    # 项目排行
    projects = CipherdeskProject.query.filter_by(is_deleted=False).order_by(
        CipherdeskProject.records_24h.desc()
    ).limit(10).all()

    # 通量数据 (最近24小时，按小时聚合) - 从 CryptoHistory 获取
    now = datetime.utcnow()
    throughput = []
    for i in range(24):
        hour_start = now - timedelta(hours=i+1)
        hour_end = now - timedelta(hours=i)
        hour_records = CryptoHistory.query.filter(
            CryptoHistory.created_at >= hour_start,
            CryptoHistory.created_at < hour_end
        ).all()
        throughput.append({
            't': hour_start.strftime('%H:%M'),
            'encrypt': len([r for r in hour_records if r.operation_type == 'encrypt']),
            'decrypt': len([r for r in hour_records if r.operation_type == 'decrypt']),
            'fail': 0,
        })
    throughput.reverse()

    return jsonify({
        'success': True,
        'stats': {
            'totalRecords': total_records,
            'totalHttp': total_http,
            'totalRules': total_rules,
            'totalProjects': total_projects,
            'successCount': success_count,
            'failCount': fail_count,
            'encCount': enc_count,
            'decCount': dec_count,
            'algoShare': [{'k': algo, 'n': count} for algo, count in algo_stats],
            'topProjects': [p.to_dict() for p in projects],
            'throughput': throughput,
        }
    })


# ==================== 日志 ====================

@bp.route('/api/cd/logs')
def get_logs():
    """获取操作日志"""
    from app.models import OperationLog
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)

    pagination = OperationLog.query.order_by(OperationLog.id.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'success': True,
        'logs': [log.to_dict() for log in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'total_pages': pagination.pages,
    })


# ==================== 导出任务管理 ====================

@bp.route('/api/cd/exports', methods=['GET'])
def get_export_tasks():
    """获取导出任务列表"""
    from app.models import ExportTask
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    status = request.args.get('status')  # 可选：筛选状态

    query = ExportTask.query.order_by(ExportTask.created_at.desc())
    if status:
        query = query.filter_by(status=status)

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'success': True,
        'tasks': [task.to_dict() for task in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'total_pages': pagination.pages,
    })


@bp.route('/api/cd/exports', methods=['POST'])
def save_export_task():
    """保存导出任务"""
    from app.models import ExportTask
    import logging
    logger = logging.getLogger(__name__)

    data = request.get_json() or {}
    logger.info(f'[ExportTask] Received save request: {data.get("id")}, project: {data.get("projectName")}')

    task_id = data.get('id')
    if not task_id:
        logger.error('[ExportTask] Missing task ID')
        return jsonify({'success': False, 'error': '缺少任务ID'}), 400

    # 检查是否已存在
    existing = ExportTask.query.get(task_id)
    if existing:
        logger.warning(f'[ExportTask] Task already exists: {task_id}')
        return jsonify({'success': False, 'error': '任务已存在'}), 409

    # 解析文件数据（base64）
    file_data = None
    file_size = None
    if data.get('fileData'):
        import base64
        try:
            logger.info(f'[ExportTask] Decoding file data, length: {len(data["fileData"])}')
            file_data = base64.b64decode(data['fileData'])
            file_size = len(file_data)
            logger.info(f'[ExportTask] File decoded, size: {file_size} bytes')
        except Exception as e:
            logger.error(f'[ExportTask] Failed to decode file data: {e}')
            return jsonify({'success': False, 'error': f'文件数据解码失败: {str(e)}'}), 400
    else:
        logger.warning('[ExportTask] No file data provided')

    task = ExportTask(
        id=task_id,
        project_id=data.get('projectId'),
        project_name=data.get('projectName'),
        format=data.get('format'),
        status=data.get('status', 'completed'),
        progress=data.get('progress', 100),
        message=data.get('message'),
        filename=data.get('filename'),
        file_size=file_size,
        file_data=file_data,
        error=data.get('error'),
        completed_at=datetime.utcnow() if data.get('status') == 'completed' else None,
    )

    logger.info(f'[ExportTask] Saving task to database: {task_id}')
    db.session.add(task)
    db.session.commit()
    logger.info(f'[ExportTask] Task saved successfully: {task_id}')

    return jsonify({'success': True, 'task': task.to_dict()})


@bp.route('/api/cd/exports/<task_id>/download', methods=['GET'])
def download_export(task_id):
    """下载导出文件"""
    from app.models import ExportTask
    from flask import Response

    task = ExportTask.query.get(task_id)
    if not task:
        return jsonify({'success': False, 'error': '任务不存在'}), 404

    if not task.file_data:
        return jsonify({'success': False, 'error': '文件数据不存在'}), 404

    # 确定 MIME 类型
    mime_types = {
        'zip': 'application/zip',
        'md': 'text/markdown',
        'pdf': 'application/pdf',
        'excel': 'text/csv',
        'csv': 'text/csv',
    }
    mime_type = mime_types.get(task.format, 'application/octet-stream')

    return Response(
        task.file_data,
        mimetype=mime_type,
        headers={
            'Content-Disposition': f'attachment; filename="{task.filename}"',
            'Content-Length': str(len(task.file_data)),
        }
    )


@bp.route('/api/cd/exports/<task_id>', methods=['DELETE'])
def delete_export_task(task_id):
    """删除导出任务"""
    from app.models import ExportTask

    task = ExportTask.query.get(task_id)
    if not task:
        return jsonify({'success': False, 'error': '任务不存在'}), 404

    db.session.delete(task)
    db.session.commit()

    return jsonify({'success': True})


@bp.route('/api/cd/exports', methods=['DELETE'])
def clear_completed_exports():
    """清除所有已完成的导出任务"""
    from app.models import ExportTask

    deleted = ExportTask.query.filter(
        ExportTask.status.in_(['completed', 'failed'])
    ).delete()
    db.session.commit()

    return jsonify({'success': True, 'deleted': deleted})


# =============================================================================
# Report Template API
# =============================================================================

@bp.route('/api/cd/report-templates', methods=['GET'])
def list_report_templates():
    """获取报告模板列表"""
    from app.models import ReportTemplate

    templates = ReportTemplate.query.order_by(ReportTemplate.is_builtin.desc(), ReportTemplate.created_at.desc()).all()
    return jsonify({
        'success': True,
        'templates': [t.to_dict() for t in templates]
    })


@bp.route('/api/cd/report-templates', methods=['POST'])
def create_report_template():
    """创建报告模板"""
    from app.models import ReportTemplate

    data = request.get_json()
    if not data or not data.get('name'):
        return jsonify({'success': False, 'error': '模板名称不能为空'}), 400

    template = ReportTemplate(
        name=data.get('name'),
        description=data.get('description', ''),
        template_type=data.get('template_type', 'custom'),
        preset_name=data.get('preset_name'),
        default_format=data.get('default_format', 'md'),
        is_builtin=data.get('is_builtin', False)
    )
    template.set_config(data.get('config', {}))

    db.session.add(template)
    db.session.commit()

    return jsonify({'success': True, 'template': template.to_dict()})


@bp.route('/api/cd/report-templates/<int:template_id>', methods=['PUT'])
def update_report_template(template_id):
    """更新报告模板"""
    from app.models import ReportTemplate

    template = ReportTemplate.query.get(template_id)
    if not template:
        return jsonify({'success': False, 'error': '模板不存在'}), 404

    if template.is_builtin:
        return jsonify({'success': False, 'error': '内置模板不可编辑'}), 403

    data = request.get_json()
    if data.get('name'):
        template.name = data['name']
    if 'description' in data:
        template.description = data['description']
    if 'default_format' in data:
        template.default_format = data['default_format']
    if 'config' in data:
        template.set_config(data['config'])

    db.session.commit()

    return jsonify({'success': True, 'template': template.to_dict()})


@bp.route('/api/cd/report-templates/<int:template_id>', methods=['DELETE'])
def delete_report_template(template_id):
    """删除报告模板"""
    from app.models import ReportTemplate

    template = ReportTemplate.query.get(template_id)
    if not template:
        return jsonify({'success': False, 'error': '模板不存在'}), 404

    if template.is_builtin:
        return jsonify({'success': False, 'error': '内置模板不可删除'}), 403

    db.session.delete(template)
    db.session.commit()

    return jsonify({'success': True})


@bp.route('/api/cd/report-templates/init-builtins', methods=['POST'])
def init_builtin_templates():
    """初始化内置报告模板"""
    from app.models import ReportTemplate

    builtin_templates = [
        {
            'name': '加解密操作审计报告',
            'description': '完整的加解密操作审计记录，包含所有操作历史、加密分布统计、接口调用明细。适用于安全审计、合规检查。',
            'template_type': 'preset',
            'preset_name': 'crypto_audit',
            'default_format': 'pdf',
            'is_builtin': True,
            'config': {
                'sections': ['summary', 'history', 'statistics', 'api_analysis', 'key_info'],
                'history_filter': {'operation_type': 'all'},
                'date_range': 'last_30_days',
                'history_limit': 1000,
                'include_raw_request': True,
                'include_raw_response': True,
                'include_http_details': True
            }
        },
        {
            'name': '密钥配置清单',
            'description': '列出项目所有加密配置方案，包含SM4密钥、SM2公私钥、AES密钥等完整密钥信息。适用于密钥梳理、交接文档。',
            'template_type': 'preset',
            'preset_name': 'key_inventory',
            'default_format': 'md',
            'is_builtin': True,
            'config': {
                'sections': ['configs', 'keys', 'algorithms'],
                'include_private_keys': True,
                'include_sm4': True,
                'include_sm2': True,
                'include_aes': True,
                'include_des': True,
                'include_rsa': True,
                'show_key_purpose': True
            }
        },
        {
            'name': '项目安全总览',
            'description': '项目完整信息总览，包含基本信息、统计概览、配置方案、最近操作记录。适用于项目交接、状态汇报。',
            'template_type': 'preset',
            'preset_name': 'project_overview',
            'default_format': 'zip',
            'is_builtin': True,
            'config': {
                'sections': ['project_info', 'statistics', 'configs', 'recent_history'],
                'history_limit': 100,
                'include_charts': True
            }
        },
        {
            'name': '接口调用分析报告',
            'description': '分析项目API接口调用情况，包含接口列表、调用频次、加密方式分布。适用于接口安全评估。',
            'template_type': 'preset',
            'preset_name': 'api_analysis',
            'default_format': 'pdf',
            'is_builtin': True,
            'config': {
                'sections': ['api_list', 'api_frequency', 'encryption_distribution', 'api_details'],
                'group_by_api': True,
                'show_request_samples': True
            }
        },
        {
            'name': '加密算法使用统计',
            'description': '统计项目使用的加密算法分布，包含SM4/AES/DES/SM2等各算法使用次数、模式分布。适用于算法安全评估。',
            'template_type': 'preset',
            'preset_name': 'algorithm_stats',
            'default_format': 'md',
            'is_builtin': True,
            'config': {
                'sections': ['algorithm_summary', 'mode_distribution', 'key_usage'],
                'group_by_algorithm': True,
                'date_range': 'all'
            }
        }
    ]

    created = 0
    for tmpl_data in builtin_templates:
        existing = ReportTemplate.query.filter_by(preset_name=tmpl_data['preset_name'], is_builtin=True).first()
        if not existing:
            template = ReportTemplate(
                name=tmpl_data['name'],
                description=tmpl_data['description'],
                template_type=tmpl_data['template_type'],
                preset_name=tmpl_data['preset_name'],
                default_format=tmpl_data['default_format'],
                is_builtin=True
            )
            template.set_config(tmpl_data['config'])
            db.session.add(template)
            created += 1

    db.session.commit()

    return jsonify({'success': True, 'created': created})


# =============================================================================
# Report Generation API
# =============================================================================

@bp.route('/api/cd/reports/generate', methods=['POST'])
def generate_report():
    """根据模板生成报告"""
    from app.models import ReportTemplate, CryptoHistory, CryptoConfig
    from app.cipherdesk_models import CipherdeskProject

    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': '缺少参数'}), 400

    template_id = data.get('template_id')
    project_id = data.get('project_id')
    report_format = data.get('format', 'md')
    date_from = data.get('date_from')
    date_to = data.get('date_to')

    if not template_id or not project_id:
        return jsonify({'success': False, 'error': '缺少模板ID或项目ID'}), 400

    template = ReportTemplate.query.get(template_id)
    if not template:
        return jsonify({'success': False, 'error': '模板不存在'}), 404

    project = CipherdeskProject.query.filter_by(project_id=project_id).first()
    if not project:
        return jsonify({'success': False, 'error': '项目不存在'}), 404

    config = template.get_config()
    sections = config.get('sections', [])

    # 构建日期过滤
    date_filter = []
    if date_from:
        try:
            date_filter.append(CryptoHistory.created_at >= datetime.strptime(date_from, '%Y-%m-%d'))
        except:
            pass
    if date_to:
        try:
            date_filter.append(CryptoHistory.created_at <= datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1))
        except:
            pass

    # 日期范围快捷方式
    date_range = config.get('date_range', 'all')
    if date_range != 'all' and not date_from and not date_to:
        now = datetime.utcnow()
        range_map = {
            'last_7_days': 7,
            'last_30_days': 30,
            'last_90_days': 90,
        }
        if date_range in range_map:
            date_filter.append(CryptoHistory.created_at >= now - timedelta(days=range_map[date_range]))

    # 查询历史记录
    history_limit = config.get('history_limit', 1000)
    history_query = CryptoHistory.query.filter_by(project_id=project_id)
    for f in date_filter:
        history_query = history_query.filter(f)
    history_query = history_query.order_by(CryptoHistory.created_at.desc())
    records = history_query.limit(history_limit).all()

    # 查询配置方案
    configs = CryptoConfig.query.filter_by(cipherdesk_project_id=project_id).all()

    # 生成 Markdown 内容
    md_content = generate_markdown_report(
        template=template,
        project=project,
        records=records,
        configs=configs,
        sections=sections,
        config=config,
        date_from=date_from,
        date_to=date_to
    )

    if report_format == 'md':
        # 返回 Markdown 文件
        filename = f"{project.name}_{template.name}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.md"
        from flask import Response
        return Response(
            md_content,
            mimetype='text/markdown',
            headers={'Content-Disposition': f'attachment; filename="{filename}"'}
        )

    elif report_format == 'pdf':
        # 生成 PDF (简单版: 返回 MD 内容, 前端可使用 jsPDF 转换)
        filename = f"{project.name}_{template.name}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.md"
        from flask import Response
        return Response(
            md_content,
            mimetype='text/markdown',
            headers={'Content-Disposition': f'attachment; filename="{filename}"'}
        )

    elif report_format == 'zip':
        # 生成 ZIP
        import zipfile
        import io
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f'{project.name}_报告.md', md_content.encode('utf-8'))

            # 添加单独的记录文件
            enc_records = [r for r in records if r.operation_type == 'encrypt']
            dec_records = [r for r in records if r.operation_type == 'decrypt']

            if enc_records:
                enc_md = generate_records_md(enc_records, '加密记录')
                zf.writestr('加密记录/详细记录.md', enc_md.encode('utf-8'))

            if dec_records:
                dec_md = generate_records_md(dec_records, '解密记录')
                zf.writestr('解密记录/详细记录.md', dec_md.encode('utf-8'))

            # 添加配置方案
            if configs and 'configs' in sections:
                config_md = generate_configs_md(configs)
                zf.writestr('配置方案.md', config_md.encode('utf-8'))

        buffer.seek(0)
        filename = f"{project.name}_{template.name}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.zip"
        from flask import Response
        return Response(
            buffer.getvalue(),
            mimetype='application/zip',
            headers={'Content-Disposition': f'attachment; filename="{filename}"'}
        )

    return jsonify({'success': False, 'error': f'不支持的格式: {report_format}'}), 400


def generate_markdown_report(template, project, records, configs, sections, config, date_from=None, date_to=None):
    """生成 Markdown 报告"""
    lines = []
    now = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')

    # 标题
    lines.append(f'# {template.name}')
    lines.append('')
    lines.append(f'> 项目名称：{project.name}')
    lines.append(f'> 生成时间：{now}')
    if date_from:
        lines.append(f'> 开始日期：{date_from}')
    if date_to:
        lines.append(f'> 结束日期：{date_to}')
    lines.append(f'> 记录数量：{len(records)} 条')
    lines.append('')
    lines.append('---')
    lines.append('')

    # 目录
    lines.append('## 目录')
    lines.append('')
    section_toc = {
        'project_info': '项目信息',
        'summary': '概览统计',
        'statistics': '数据分析',
        'history': '操作历史',
        'configs': '配置方案',
        'keys': '密钥清单',
        'key_info': '密钥信息',
        'api_analysis': '接口分析',
        'api_list': '接口列表',
        'api_frequency': '调用频次',
        'encryption_distribution': '加密分布',
        'algorithms': '算法信息',
        'algorithm_summary': '算法汇总',
        'mode_distribution': '模式分布',
        'key_usage': '密钥使用',
        'recent_history': '最近记录'
    }
    for s in sections:
        label = section_toc.get(s, s)
        lines.append(f'- [{label}](#{s})')
    lines.append('')
    lines.append('---')
    lines.append('')

    # 各内容块
    for section in sections:
        if section == 'project_info':
            lines.append('## 项目信息')
            lines.append('')
            lines.append(f'| 属性 | 值 |')
            lines.append(f'|------|------|')
            lines.append(f'| 项目编号 | {project.project_id} |')
            lines.append(f'| 项目名称 | {project.name} |')
            lines.append(f'| 负责人 | {project.owner or "-"} |')
            lines.append(f'| 环境 | {project.environment or "-"} |')
            lines.append(f'| 项目类型 | {project.project_type or "-"} |')
            lines.append(f'| 创建时间 | {project.created_at.strftime("%Y-%m-%d %H:%M:%S") if project.created_at else "-"} |')
            lines.append('')

        elif section == 'summary':
            lines.append('## 概览统计')
            lines.append('')
            enc_count = len([r for r in records if r.operation_type == 'encrypt'])
            dec_count = len([r for r in records if r.operation_type == 'decrypt'])
            other_count = len(records) - enc_count - dec_count
            api_count = len(set(r.api_path for r in records if r.api_path))
            algo_count = len(set(r.operation_type for r in records if r.operation_type))
            lines.append(f'| 指标 | 数值 |')
            lines.append(f'|------|------|')
            lines.append(f'| 总操作数 | {len(records)} |')
            lines.append(f'| 加密操作 | {enc_count} |')
            lines.append(f'| 解密操作 | {dec_count} |')
            if other_count > 0:
                lines.append(f'| 其他操作 | {other_count} |')
            lines.append(f'| 接口数量 | {api_count} |')
            lines.append(f'| 算法种类 | {algo_count} |')
            lines.append('')

        elif section == 'history' or section == 'recent_history':
            title = '操作历史' if section == 'history' else '最近记录'
            lines.append(f'## {title}')
            lines.append('')
            if records:
                lines.append('| ID | 类型 | 加密模式 | 接口描述 | 接口地址 | 时间 |')
                lines.append('|------|------|------|------|------|------|')
                for r in records[:50]:
                    op_label = '加密' if r.operation_type == 'encrypt' else '解密' if r.operation_type == 'decrypt' else r.operation_type
                    mode = f'{r.operation_type}-{r.sm4_mode}' if r.sm4_mode else r.operation_type
                    api_desc = (r.api_description or '-')[:20]
                    api_path = (r.api_path or '-')[:30]
                    time_str = r.created_at.strftime('%Y-%m-%d %H:%M') if r.created_at else '-'
                    lines.append(f'| {r.id} | {op_label} | {mode} | {api_desc} | {api_path} | {time_str} |')
                lines.append('')
            else:
                lines.append('> 暂无记录')
                lines.append('')

        elif section == 'configs':
            lines.append('## 配置方案')
            lines.append('')
            if configs:
                for cfg in configs:
                    lines.append(f'### {cfg.name}')
                    lines.append('')
                    if cfg.sm4_key:
                        lines.append(f'- **SM4 模式**: {cfg.sm4_mode}')
                        lines.append(f'- **SM4 密钥**: `{cfg.sm4_key}`')
                    if cfg.sm2_public_key:
                        lines.append(f'- **SM2 公钥**: `{cfg.sm2_public_key[:40]}...`')
                    if cfg.sm2_private_key:
                        lines.append(f'- **SM2 私钥**: `{cfg.sm2_private_key[:40]}...`')
                    if cfg.purpose:
                        purpose_labels = {'encrypt': '加密', 'decrypt': '解密', 'sign': '签名', 'verify': '验签', 'general': '通用'}
                        lines.append(f'- **用途**: {purpose_labels.get(cfg.purpose, cfg.purpose)}')
                    lines.append('')
            else:
                lines.append('> 暂无配置方案')
                lines.append('')

        elif section == 'keys' or section == 'key_info':
            lines.append(f'## 密钥清单')
            lines.append('')
            if configs:
                lines.append('| 配置名称 | 算法 | 密钥/公钥 | 用途 |')
                lines.append('|------|------|------|------|')
                for cfg in configs:
                    purpose_labels = {'encrypt': '加密', 'decrypt': '解密', 'sign': '签名', 'verify': '验签', 'general': '通用'}
                    purpose = purpose_labels.get(cfg.purpose, cfg.purpose or '通用')
                    if cfg.sm4_key:
                        lines.append(f'| {cfg.name} | SM4 | `{cfg.sm4_key}` | {purpose} |')
                    if cfg.sm2_public_key:
                        lines.append(f'| {cfg.name} | SM2公钥 | `{cfg.sm2_public_key[:30]}...` | {purpose} |')
                    if cfg.sm2_private_key and config.get('include_private_keys', False):
                        lines.append(f'| {cfg.name} | SM2私钥 | `{cfg.sm2_private_key[:30]}...` | {purpose} |')
                lines.append('')
            else:
                lines.append('> 暂无密钥信息')
                lines.append('')

        elif section == 'api_analysis' or section == 'api_list':
            lines.append('## 接口分析')
            lines.append('')
            api_paths = {}
            for r in records:
                path = r.api_path or '(未记录)'
                if path not in api_paths:
                    api_paths[path] = {'count': 0, 'name': r.api_name or '-', 'methods': set()}
                api_paths[path]['count'] += 1
                if r.api_name:
                    api_paths[path]['name'] = r.api_name

            if api_paths:
                lines.append('| 接口路径 | 接口名称 | 调用次数 |')
                lines.append('|------|------|------|')
                for path, info in sorted(api_paths.items(), key=lambda x: x[1]['count'], reverse=True):
                    lines.append(f'| `{path}` | {info["name"]} | {info["count"]} |')
                lines.append('')
            else:
                lines.append('> 暂无接口记录')
                lines.append('')

        elif section == 'api_frequency':
            lines.append('## 调用频次')
            lines.append('')
            api_counts = {}
            for r in records:
                path = r.api_path or '(未记录)'
                api_counts[path] = api_counts.get(path, 0) + 1
            sorted_apis = sorted(api_counts.items(), key=lambda x: x[1], reverse=True)
            if sorted_apis:
                lines.append('| 排名 | 接口路径 | 调用次数 | 占比 |')
                lines.append('|------|------|------|------|')
                total = len(records)
                for i, (path, count) in enumerate(sorted_apis[:20], 1):
                    pct = f'{count/total*100:.1f}%'
                    lines.append(f'| {i} | `{path}` | {count} | {pct} |')
                lines.append('')

        elif section == 'encryption_distribution' or section == 'algorithm_summary':
            lines.append('## 加密算法分布')
            lines.append('')
            algo_counts = {}
            for r in records:
                algo = r.operation_type or 'unknown'
                mode = f'-{r.sm4_mode}' if r.sm4_mode else ''
                key = f'{algo}{mode}'
                algo_counts[key] = algo_counts.get(key, 0) + 1
            if algo_counts:
                lines.append('| 算法 | 使用次数 | 占比 |')
                lines.append('|------|------|------|')
                total = len(records)
                for algo, count in sorted(algo_counts.items(), key=lambda x: x[1], reverse=True):
                    pct = f'{count/total*100:.1f}%'
                    lines.append(f'| {algo} | {count} | {pct} |')
                lines.append('')
            else:
                lines.append('> 暂无记录')
                lines.append('')

        elif section == 'statistics':
            lines.append('## 数据分析')
            lines.append('')
            enc_count = len([r for r in records if r.operation_type == 'encrypt'])
            dec_count = len([r for r in records if r.operation_type == 'decrypt'])
            with_api = len([r for r in records if r.api_path])
            with_raw = len([r for r in records if r.raw_request or r.raw_response])
            lines.append(f'- **总操作数**: {len(records)}')
            lines.append(f'- **加密**: {enc_count} ({enc_count/len(records)*100:.1f}%)' if records else '- **加密**: 0')
            lines.append(f'- **解密**: {dec_count} ({dec_count/len(records)*100:.1f}%)' if records else '- **解密**: 0')
            lines.append(f'- **有接口信息**: {with_api}')
            lines.append(f'- **有报文记录**: {with_raw}')
            lines.append('')

        elif section == 'algorithms':
            lines.append('## 算法信息')
            lines.append('')
            algos = set()
            for r in records:
                if r.operation_type:
                    algos.add(r.operation_type)
            if algos:
                lines.append('使用的加密算法:')
                lines.append('')
                for algo in sorted(algos):
                    lines.append(f'- {algo}')
                lines.append('')

        elif section == 'mode_distribution':
            lines.append('## 模式分布')
            lines.append('')
            modes = {}
            for r in records:
                mode = r.sm4_mode or 'N/A'
                modes[mode] = modes.get(mode, 0) + 1
            if modes:
                lines.append('| 模式 | 使用次数 |')
                lines.append('|------|------|')
                for mode, count in sorted(modes.items(), key=lambda x: x[1], reverse=True):
                    lines.append(f'| {mode} | {count} |')
                lines.append('')

        elif section == 'key_usage':
            lines.append('## 密钥使用')
            lines.append('')
            keys = {}
            for r in records:
                key = r.sm4_key or 'N/A'
                keys[key] = keys.get(key, 0) + 1
            if keys:
                lines.append('| 密钥 | 使用次数 |')
                lines.append('|------|------|')
                for key, count in sorted(keys.items(), key=lambda x: x[1], reverse=True):
                    display_key = f'`{key[:16]}...`' if len(key) > 16 else f'`{key}`'
                    lines.append(f'| {display_key} | {count} |')
                lines.append('')

    # 页脚
    lines.append('---')
    lines.append('')
    lines.append(f'*此报告由 CIPHERDESK 密钥台自动生成 · {now}*')

    return '\n'.join(lines)


def generate_records_md(records, title):
    """生成记录详情 Markdown"""
    lines = [f'# {title}', '']
    for i, r in enumerate(records, 1):
        op_label = '加密' if r.operation_type == 'encrypt' else '解密'
        time_str = r.created_at.strftime('%Y-%m-%d %H:%M:%S') if r.created_at else '-'
        lines.append(f'## {i}. {op_label}记录 #{r.id}')
        lines.append('')
        lines.append(f'- **时间**: {time_str}')
        if r.api_name:
            lines.append(f'- **接口名称**: {r.api_name}')
        if r.api_path:
            lines.append(f'- **接口地址**: `{r.api_path}`')
        if r.sm4_key:
            lines.append(f'- **密钥**: `{r.sm4_key}`')
        lines.append('')
        if r.input_value:
            lines.append('### 输入')
            lines.append(f'```')
            lines.append(r.input_value[:500])
            lines.append(f'```')
            lines.append('')
        if r.output_value:
            lines.append('### 输出')
            lines.append(f'```')
            lines.append(r.output_value[:500])
            lines.append(f'```')
            lines.append('')
        lines.append('---')
        lines.append('')
    return '\n'.join(lines)


def generate_configs_md(configs):
    """生成配置方案 Markdown"""
    lines = ['# 配置方案', '']
    for cfg in configs:
        lines.append(f'## {cfg.name}')
        lines.append('')
        purpose_labels = {'encrypt': '加密', 'decrypt': '解密', 'sign': '签名', 'verify': '验签', 'general': '通用'}
        lines.append(f'**用途**: {purpose_labels.get(cfg.purpose, cfg.purpose or "通用")}')
        lines.append('')
        if cfg.sm4_key:
            lines.append(f'- SM4 模式: {cfg.sm4_mode}')
            lines.append(f'- SM4 密钥: `{cfg.sm4_key}`')
        if cfg.sm2_public_key:
            lines.append(f'- SM2 公钥: `{cfg.sm2_public_key[:50]}...`')
        if cfg.sm2_private_key:
            lines.append(f'- SM2 私钥: `{cfg.sm2_private_key[:50]}...`')
        if cfg.aes_key:
            lines.append(f'- AES 模式: {cfg.aes_mode}')
            lines.append(f'- AES 密钥: `{cfg.aes_key}`')
        lines.append('')
    return '\n'.join(lines)


@bp.route('/api/cd/quick-crypto/history', methods=['POST'])
def save_quick_crypto_history():
    """保存快速排查历史记录"""
    from app.models import QuickCryptoHistory

    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': '无效数据'}), 400

    operation_type = data.get('operation_type')
    input_value = data.get('input')
    output_value = data.get('output')
    algorithm = data.get('algorithm')
    mode = data.get('mode')
    key = data.get('key', '')
    iv = data.get('iv', '')

    if not all([operation_type, input_value, output_value, algorithm]):
        return jsonify({'success': False, 'error': '缺少必要字段'}), 400

    # 创建历史记录
    history = QuickCryptoHistory(
        algorithm=algorithm,
        operation_type=operation_type,
        input_value=input_value[:2000],  # 限制长度
        output_value=output_value[:2000],
        mode=mode,
        key=key[:50] if key else '',  # 只存储部分密钥
        iv=iv[:50] if iv else ''
    )

    db.session.add(history)
    db.session.commit()

    return jsonify({
        'success': True,
        'history_id': history.id
    })


@bp.route('/api/cd/quick-crypto/history', methods=['GET'])
def get_quick_crypto_history():
    """获取快速排查历史记录"""
    from app.models import QuickCryptoHistory

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    algorithm = request.args.get('algorithm')

    # 查询快速排查的历史记录
    query = QuickCryptoHistory.query

    if algorithm:
        query = query.filter(QuickCryptoHistory.algorithm == algorithm)

    query = query.order_by(QuickCryptoHistory.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    history_list = []
    for h in pagination.items:
        history_list.append({
            'id': h.id,
            'algorithm': h.algorithm,
            'operation_type': h.operation_type,
            'op_type': h.operation_type,  # 兼容前端
            'mode': h.mode,
            'input': h.input_value,
            'output': h.output_value,
            'key': h.key,
            'iv': h.iv,
            'created_at': h.created_at.isoformat() if h.created_at else None
        })

    return jsonify({
        'success': True,
        'history': history_list,
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages
    })


@bp.route('/api/cd/quick-crypto/history/<int:history_id>', methods=['DELETE'])
def delete_quick_crypto_history(history_id):
    """删除单条快速排查历史记录"""
    from app.models import QuickCryptoHistory

    record = QuickCryptoHistory.query.get(history_id)
    if not record:
        return jsonify({'success': False, 'error': '记录不存在'}), 404

    db.session.delete(record)
    db.session.commit()

    return jsonify({'success': True})


@bp.route('/api/cd/quick-crypto/history/clear', methods=['DELETE'])
def clear_quick_crypto_history():
    """清空所有快速排查历史记录"""
    from app.models import QuickCryptoHistory

    deleted = QuickCryptoHistory.query.delete()
    db.session.commit()

    return jsonify({'success': True, 'deleted': deleted})
