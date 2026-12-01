from flask import render_template, request, jsonify, redirect, url_for
from app.routes import bp
from app.services.crypto import CryptoService
from app.services.history import HistoryService
from app import db
from config import Config
from app.modules import MODULES, get_nav_structure, get_module
import json
import os
from datetime import datetime


# 全局配置变量
current_config = {
    'sm4_key': Config.DEFAULT_SM4_KEY,
    'sm2_public_key': Config.DEFAULT_SM2_PUBLIC_KEY,
    'sm4_mode': Config.DEFAULT_SM4_MODE,
    'sm4_iv': ''
}

def get_config():
    """获取当前配置"""
    return current_config.copy()

@bp.route('/')
def index():
    """主页 - 跳转到 CIPHERDESK 密钥台"""
    return redirect('/cipherdesk')


@bp.route('/projects')
def projects_list():
    """旧版项目管理页面"""
    from app.models import Project
    projects = Project.query.order_by(Project.updated_at.desc()).all()
    return render_template('modules/projects.html', projects=projects)


@bp.route('/project/<int:project_id>')
def project_detail(project_id):
    """项目详情页"""
    from app.models import Project, CryptoConfig
    project = Project.query.get_or_404(project_id)
    configs = CryptoConfig.query.filter_by(project_id=project_id).order_by(CryptoConfig.is_default.desc(), CryptoConfig.created_at.asc()).all()

    # 聚合所有配置的算法
    all_algorithms = set()
    for c in configs:
        all_algorithms.update(c.get_algorithms())

    nav_sections = get_nav_structure(project_id, list(all_algorithms))
    return render_template('modules/project_detail.html', project=project, configs=configs, nav_sections=nav_sections, current_module='project_detail')

@bp.route('/project/<int:project_id>/module/<module_id>')
def module_page(project_id, module_id):
    """模块页面"""
    from app.models import Project, CryptoConfig
    project = Project.query.get_or_404(project_id)

    module = get_module(module_id)
    if not module:
        return '模块不存在', 404

    # 获取项目所有配置的算法
    configs = CryptoConfig.query.filter_by(project_id=project_id).all()
    all_algorithms = set()
    for c in configs:
        all_algorithms.update(c.get_algorithms())

    nav_sections = get_nav_structure(project_id, list(all_algorithms))
    config = get_config()

    # 如果有默认配置，使用默认配置
    default_config = next((c for c in configs if c.is_default), configs[0] if configs else None)
    if default_config:
        config = {
            'sm4_key': default_config.sm4_key or Config.DEFAULT_SM4_KEY,
            'sm2_public_key': default_config.sm2_public_key or Config.DEFAULT_SM2_PUBLIC_KEY,
            'sm4_mode': default_config.sm4_mode or 'ECB',
            'sm4_iv': default_config.sm4_iv or ''
        }

    return render_template(
        module.template,
        nav_sections=nav_sections,
        current_module=module_id,
        config=config,
        project=project
    )

@bp.route('/api/decrypt', methods=['POST'])
def api_decrypt():
    """解密 API"""
    try:
        data = request.get_json()
        cipher = data.get('cipher', '').strip()

        if not cipher:
            return jsonify({'success': False, 'error': '密文为空'})

        plaintext = CryptoService.sm4_decrypt(cipher, current_config['sm4_key'])
        HistoryService.save_record(
            'decrypt', cipher, plaintext,
            current_config['sm4_mode'],
            current_config['sm4_key'],
            current_config['sm2_public_key'],
            raw_request=data.get('raw_request'),
            raw_response=data.get('raw_response'),
            http_url=data.get('http_url'),
            http_method=data.get('http_method'),
            http_headers=data.get('http_headers'),
            http_body=data.get('http_body'),
            api_name=data.get('api_name'),
            api_path=data.get('api_path'),
            api_description=data.get('api_description'),
            project_id=data.get('project_id')
        )

        return jsonify({'success': True, 'plaintext': plaintext})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/encrypt', methods=['POST'])
def api_encrypt():
    """加密 API"""
    try:
        data = request.get_json()
        plaintext = data.get('plaintext', '').strip()

        if not plaintext:
            return jsonify({'success': False, 'error': '明文为空'})

        ciphertext = CryptoService.sm4_encrypt(plaintext, current_config['sm4_key'])
        HistoryService.save_record(
            'encrypt', plaintext, ciphertext,
            current_config['sm4_mode'],
            current_config['sm4_key'],
            current_config['sm2_public_key'],
            raw_request=data.get('raw_request'),
            raw_response=data.get('raw_response'),
            http_url=data.get('http_url'),
            http_method=data.get('http_method'),
            http_headers=data.get('http_headers'),
            http_body=data.get('http_body'),
            api_name=data.get('api_name'),
            api_path=data.get('api_path'),
            api_description=data.get('api_description'),
            project_id=data.get('project_id')
        )

        return jsonify({'success': True, 'ciphertext': ciphertext})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/build-request', methods=['POST'])
def api_build_request():
    """构造完整请求 API"""
    try:
        data = request.get_json()
        plaintext = data.get('plaintext', '').strip()

        if not plaintext:
            return jsonify({'success': False, 'error': '明文为空'})

        sm4_mode = data.get('sm4_mode', current_config['sm4_mode'])
        iv = data.get('iv', None)

        request_obj = CryptoService.build_full_request(
            plaintext,
            current_config['sm4_key'],
            current_config['sm2_public_key'],
            sm4_mode,
            iv
        )

        output = json.dumps(request_obj, ensure_ascii=False)
        HistoryService.save_record(
            'build-request', plaintext, output,
            sm4_mode,
            current_config['sm4_key'],
            current_config['sm2_public_key']
        )

        return jsonify({'success': True, 'request': request_obj})
    except json.JSONDecodeError as e:
        return jsonify({'success': False, 'error': f'JSON 格式错误：{str(e)}'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/sm2-decrypt', methods=['POST'])
def api_sm2_decrypt():
    """SM2 解密 API"""
    try:
        data = request.get_json()
        ciphertext = data.get('ciphertext', '').strip()
        private_key = data.get('private_key', '').strip()

        if not ciphertext:
            return jsonify({'success': False, 'error': '密文为空'})

        if not private_key:
            return jsonify({'success': False, 'error': '私钥为空'})

        plaintext = CryptoService.sm2_decrypt(ciphertext, private_key)

        return jsonify({'success': True, 'plaintext': plaintext})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/sm2-encrypt', methods=['POST'])
def api_sm2_encrypt():
    """SM2 加密 API"""
    try:
        data = request.get_json()
        plaintext = data.get('plaintext', '').strip()
        public_key = data.get('public_key', '').strip()

        if not plaintext:
            return jsonify({'success': False, 'error': '明文为空'})

        if not public_key:
            return jsonify({'success': False, 'error': '公钥为空'})

        ciphertext = CryptoService.sm2_encrypt(plaintext, public_key)

        return jsonify({'success': True, 'ciphertext': ciphertext})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/rsa-encrypt', methods=['POST'])
def api_rsa_encrypt():
    """RSA 加密 API"""
    try:
        data = request.get_json()
        plaintext = data.get('plaintext', '').strip()
        public_key = data.get('public_key', '').strip()

        if not plaintext:
            return jsonify({'success': False, 'error': '明文为空'})

        if not public_key:
            return jsonify({'success': False, 'error': '公钥为空'})

        ciphertext = CryptoService.rsa_encrypt(plaintext, public_key)

        return jsonify({'success': True, 'ciphertext': ciphertext})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/rsa-decrypt', methods=['POST'])
def api_rsa_decrypt():
    """RSA 解密 API"""
    try:
        data = request.get_json()
        ciphertext = data.get('ciphertext', '').strip()
        private_key = data.get('private_key', '').strip()

        if not ciphertext:
            return jsonify({'success': False, 'error': '密文为空'})

        if not private_key:
            return jsonify({'success': False, 'error': '私钥为空'})

        plaintext = CryptoService.rsa_decrypt(ciphertext, private_key)

        return jsonify({'success': True, 'plaintext': plaintext})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@bp.route('/api/aes-encrypt', methods=['POST'])
def api_aes_encrypt():
    """AES 加密 API"""
    try:
        data = request.get_json()
        plaintext = data.get('plaintext', '').strip()
        key = data.get('key', '').strip()
        mode = data.get('mode', 'ECB')
        iv = data.get('iv', '')

        if not plaintext:
            return jsonify({'success': False, 'error': '明文为空'})
        if not key:
            return jsonify({'success': False, 'error': '密钥为空'})

        ciphertext = CryptoService.aes_encrypt(plaintext, key, mode, iv)
        HistoryService.save_record('aes-encrypt', plaintext, ciphertext, mode, key, '')

        return jsonify({'success': True, 'ciphertext': ciphertext})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/aes-decrypt', methods=['POST'])
def api_aes_decrypt():
    """AES 解密 API"""
    try:
        data = request.get_json()
        ciphertext = data.get('ciphertext', '').strip()
        key = data.get('key', '').strip()
        mode = data.get('mode', 'ECB')
        iv = data.get('iv', '')

        if not ciphertext:
            return jsonify({'success': False, 'error': '密文为空'})
        if not key:
            return jsonify({'success': False, 'error': '密钥为空'})

        plaintext = CryptoService.aes_decrypt(ciphertext, key, mode, iv)
        HistoryService.save_record('aes-decrypt', ciphertext, plaintext, mode, key, '')

        return jsonify({'success': True, 'plaintext': plaintext})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/sm3-hash', methods=['POST'])
def api_sm3_hash():
    """SM3 哈希 API"""
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        salt = data.get('salt', '').strip()

        if not text:
            return jsonify({'success': False, 'error': '数据为空'})

        hash_result = CryptoService.sm3_hash(text, salt)
        HistoryService.save_record('sm3-hash', text, hash_result, 'SM3', '', '')

        return jsonify({'success': True, 'hash': hash_result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/forward', methods=['POST'])
def api_forward():
    """请求转发 API - 发送加密请求到目标服务器"""
    import requests as http_requests

    try:
        data = request.get_json()
        target_url = data.get('url', '').strip()
        encrypt_body = data.get('encryptBody', '').strip()
        key = data.get('key', '').strip()

        if not target_url:
            return jsonify({'success': False, 'error': '目标 URL 为空'})

        # 发送请求
        response = http_requests.post(
            target_url,
            json={'key': key, 'encryptBody': encrypt_body},
            headers={'Content-Type': 'application/json'},
            timeout=30
        )

        # 记录历史
        HistoryService.save_record(
            'forward',
            f'POST {target_url}',
            response.text[:500],
            current_config['sm4_mode'],
            current_config['sm4_key'],
            current_config['sm2_public_key']
        )

        return jsonify({
            'success': True,
            'status_code': response.status_code,
            'response': response.text,
            'headers': dict(response.headers)
        })
    except http_requests.exceptions.Timeout:
        return jsonify({'success': False, 'error': '请求超时'})
    except http_requests.exceptions.ConnectionError:
        return jsonify({'success': False, 'error': '连接失败'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/batch-encrypt', methods=['POST'])
def api_batch_encrypt():
    """批量加密 API"""
    try:
        data = request.get_json()
        plaintexts = data.get('plaintexts', [])

        if not plaintexts:
            return jsonify({'success': False, 'error': '明文列表为空'})

        results = []
        for plaintext in plaintexts:
            ciphertext = CryptoService.sm4_encrypt(plaintext, current_config['sm4_key'])
            results.append({
                'plaintext': plaintext,
                'ciphertext': ciphertext
            })
            HistoryService.save_record(
                'encrypt', plaintext, ciphertext,
                current_config['sm4_mode'],
                current_config['sm4_key'],
                current_config['sm2_public_key']
            )

        return jsonify({'success': True, 'results': results, 'total': len(results)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/batch-decrypt', methods=['POST'])
def api_batch_decrypt():
    """批量解密 API"""
    try:
        data = request.get_json()
        ciphertexts = data.get('ciphertexts', [])

        if not ciphertexts:
            return jsonify({'success': False, 'error': '密文列表为空'})

        results = []
        for ciphertext in ciphertexts:
            plaintext = CryptoService.sm4_decrypt(ciphertext, current_config['sm4_key'])
            results.append({
                'ciphertext': ciphertext,
                'plaintext': plaintext
            })
            HistoryService.save_record(
                'decrypt', ciphertext, plaintext,
                current_config['sm4_mode'],
                current_config['sm4_key'],
                current_config['sm2_public_key']
            )

        return jsonify({'success': True, 'results': results, 'total': len(results)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/history', methods=['GET'])
def api_history():
    """获取历史记录"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        operation_type = request.args.get('type', 'all')
        keyword = request.args.get('keyword', '').strip()
        project_id = request.args.get('project_id', '').strip() or None

        result = HistoryService.get_history(
            page=page,
            per_page=per_page,
            operation_type=operation_type,
            keyword=keyword,
            project_id=project_id
        )

        return jsonify({'success': True, **result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/history', methods=['DELETE'])
def api_history_delete_by_project():
    """按项目删除历史记录"""
    try:
        project_id = request.args.get('project_id', '').strip()
        if not project_id:
            return jsonify({'success': False, 'error': '缺少 project_id 参数'})

        from app.models import CryptoHistory
        deleted = CryptoHistory.query.filter_by(project_id=project_id).delete(synchronize_session=False)
        db.session.commit()
        return jsonify({'success': True, 'message': f'已删除 {deleted} 条记录'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/history/<int:record_id>')
def api_history_detail(record_id):
    """获取历史记录详情"""
    try:
        record = HistoryService.get_by_id(record_id)
        if record:
            return jsonify({'success': True, 'record': record})
        else:
            return jsonify({'success': False, 'error': '记录不存在'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/history/<int:record_id>/http', methods=['POST'])
def api_history_http(record_id):
    """更新 HTTP 请求/响应"""
    try:
        data = request.get_json()
        raw_request = data.get('raw_request', '').strip()
        raw_response = data.get('raw_response', '').strip()

        if HistoryService.update_http(record_id, raw_request, raw_response):
            return jsonify({'success': True, 'message': 'HTTP 记录已保存'})
        else:
            return jsonify({'success': False, 'error': '记录不存在'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/history/<int:record_id>/tags', methods=['POST'])
def api_history_tags(record_id):
    """更新标签"""
    try:
        data = request.get_json()
        tags = data.get('tags', [])

        if HistoryService.update_tags(record_id, tags):
            return jsonify({'success': True, 'tags': tags})
        else:
            return jsonify({'success': False, 'error': '记录不存在'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/history/batch-delete', methods=['POST'])
def api_batch_delete():
    """批量删除历史记录"""
    try:
        data = request.get_json()
        ids = data.get('ids', [])

        if not ids:
            return jsonify({'success': False, 'error': '请选择要删除的记录'})

        HistoryService.delete_by_ids(ids)
        return jsonify({'success': True, 'message': f'已删除 {len(ids)} 条记录'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/history/clear', methods=['POST'])
def api_history_clear():
    """清空历史记录"""
    try:
        HistoryService.clear_all()
        return jsonify({'success': True, 'message': '历史记录已清空'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/history/cleanup', methods=['POST'])
def api_history_cleanup():
    """清理旧记录"""
    try:
        from app.models import CryptoHistory
        from datetime import datetime, timedelta

        data = request.get_json()
        days = data.get('days', 30)

        cutoff_date = datetime.now() - timedelta(days=days)
        deleted = CryptoHistory.query.filter(CryptoHistory.created_at < cutoff_date).delete()
        db.session.commit()

        return jsonify({'success': True, 'message': f'已清理 {deleted} 条 {days} 天前的记录'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/logs', methods=['GET'])
def api_logs():
    """获取操作日志"""
    try:
        from app.models import OperationLog

        page = int(request.args.get('page', 1))
        per_page = 50

        logs = OperationLog.query.order_by(OperationLog.id.desc())\
                                .offset((page - 1) * per_page)\
                                .limit(per_page)\
                                .all()

        total = OperationLog.query.count()

        return jsonify({
            'success': True,
            'logs': [log.to_dict() for log in logs],
            'total': total,
            'page': page
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/backup', methods=['POST'])
def api_backup():
    """备份数据库"""
    import shutil
    try:
        from config import basedir
        db_path = os.path.join(basedir, 'crypto_tool.db')
        backup_path = db_path + f'.backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}'

        shutil.copy2(db_path, backup_path)

        return jsonify({'success': True, 'message': f'数据库已备份到 {backup_path}'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/history/export')
def api_history_export():
    """导出历史记录"""
    try:
        operation_type = request.args.get('type', 'all')
        keyword = request.args.get('keyword', '').strip()

        # 获取所有记录
        result = HistoryService.get_history(
            page=1,
            per_page=99999,
            operation_type=operation_type,
            keyword=keyword
        )

        records = result['records']
        export_data = []

        for record in records:
            id, type, input, output, sm4_mode, sm4_key, sm2_key, tags, raw_req, raw_rsp, time = record
            export_data.append({
                'id': id,
                'type': type,
                'input': input,
                'output': output,
                'sm4_mode': sm4_mode,
                'sm4_key': sm4_key,
                'sm2_public_key': sm2_key,
                'tags': json.loads(tags) if tags else [],
                'raw_request': raw_req,
                'raw_response': raw_rsp,
                'created_at': time
            })

        return jsonify({'success': True, 'data': export_data, 'total': len(export_data)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/history/import', methods=['POST'])
def api_history_import():
    """导入历史记录"""
    try:
        data = request.get_json()
        records = data.get('records', [])

        count = 0
        for record in records:
            HistoryService.save_record(
                operation_type=record.get('type', 'unknown'),
                input_value=record.get('input', ''),
                output_value=record.get('output', ''),
                sm4_mode=record.get('sm4_mode'),
                sm4_key=record.get('sm4_key'),
                sm2_public_key=record.get('sm2_public_key'),
                tags=json.dumps(record.get('tags', []), ensure_ascii=False),
                raw_request=record.get('raw_request'),
                raw_response=record.get('raw_response')
            )
            count += 1

        return jsonify({'success': True, 'message': f'已导入 {count} 条记录'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/stats')
def api_stats():
    """获取统计数据"""
    try:
        stats = HistoryService.get_stats()
        return jsonify({'success': True, 'stats': stats})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/config', methods=['GET', 'POST'])
def api_config():
    """配置管理"""
    global current_config

    try:
        if request.method == 'GET':
            # 支持按项目获取配置
            project_id = request.args.get('project', 'default')

            if project_id and project_id != 'default':
                from app.models import Project
                project = Project.query.get(int(project_id))
                if project:
                    return jsonify({
                        'success': True,
                        'config': {
                            'sm4_key': project.sm4_key or Config.DEFAULT_SM4_KEY,
                            'sm2_public_key': project.sm2_public_key or Config.DEFAULT_SM2_PUBLIC_KEY,
                            'sm4_mode': project.sm4_mode or Config.DEFAULT_SM4_MODE,
                            'sm4_iv': project.sm4_iv
                        }
                    })

            return jsonify({
                'success': True,
                'config': current_config
            })
        else:
            data = request.get_json()
            project_id = data.get('project', 'default')

            # 更新全局配置
            new_config = {
                'sm4_key': data.get('sm4_key', Config.DEFAULT_SM4_KEY),
                'sm2_public_key': data.get('sm2_public_key', Config.DEFAULT_SM2_PUBLIC_KEY),
                'sm4_mode': data.get('sm4_mode', Config.DEFAULT_SM4_MODE),
                'sm4_iv': data.get('sm4_iv', '')
            }

            if project_id and project_id != 'default':
                # 保存到项目配置
                from app.models import Project
                project = Project.query.get(int(project_id))
                if project:
                    project.sm4_key = new_config['sm4_key']
                    project.sm2_public_key = new_config['sm2_public_key']
                    project.sm4_mode = new_config['sm4_mode']
                    project.sm4_iv = new_config['sm4_iv']
                    db.session.commit()
            else:
                # 保存到全局配置
                current_config = new_config

            return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# ==================== 项目管理 API ====================

@bp.route('/api/projects', methods=['GET'])
def api_get_projects():
    """获取项目列表"""
    try:
        from app.models import Project
        projects = Project.query.order_by(Project.created_at.desc()).all()

        return jsonify({
            'success': True,
            'projects': [p.to_dict() for p in projects]
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@bp.route('/api/projects/<int:project_id>', methods=['GET'])
def api_get_project(project_id):
    """获取单个项目详情"""
    try:
        from app.models import Project
        project = Project.query.get(project_id)
        if not project:
            return jsonify({'success': False, 'error': '项目不存在'})

        return jsonify({
            'success': True,
            'project': project.to_dict()
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/projects', methods=['POST'])
def api_create_project():
    """创建新项目"""
    try:
        from app.models import Project

        data = request.get_json()
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()

        if not name:
            return jsonify({'success': False, 'error': '项目名称不能为空'})

        # 检查名称是否重复
        existing = Project.query.filter_by(name=name).first()
        if existing:
            return jsonify({'success': False, 'error': '项目名称已存在'})

        project = Project(name=name, description=description)

        # 设置算法组合
        algorithms = data.get('algorithms', ['SM4'])
        project.set_algorithms(algorithms)

        # SM4 配置
        if 'SM4' in algorithms:
            project.sm4_key = data.get('sm4_key', Config.DEFAULT_SM4_KEY)
            project.sm4_mode = data.get('sm4_mode', Config.DEFAULT_SM4_MODE)
            project.sm4_iv = data.get('sm4_iv', '')

        # SM2 配置
        if 'SM2' in algorithms:
            project.sm2_public_key = data.get('sm2_public_key', Config.DEFAULT_SM2_PUBLIC_KEY)
            project.sm2_private_key = data.get('sm2_private_key', '')

        # SM3 配置
        if 'SM3' in algorithms:
            project.sm3_salt = data.get('sm3_salt', '')

        # AES 配置
        if 'AES' in algorithms:
            project.aes_key = data.get('aes_key', '')
            project.aes_mode = data.get('aes_mode', 'ECB')
            project.aes_iv = data.get('aes_iv', '')

        db.session.add(project)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'项目 {name} 创建成功',
            'project_id': project.id
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/projects/<int:project_id>', methods=['PUT'])
def api_update_project(project_id):
    """更新项目"""
    try:
        from app.models import Project

        project = Project.query.get(project_id)
        if not project:
            return jsonify({'success': False, 'error': '项目不存在'})

        data = request.get_json()

        if 'name' in data:
            new_name = data['name'].strip()
            if new_name:
                # 检查名称是否重复（排除自身）
                existing = Project.query.filter(
                    Project.name == new_name,
                    Project.id != project_id
                ).first()
                if existing:
                    return jsonify({'success': False, 'error': '项目名称已存在'})
                project.name = new_name

        if 'description' in data:
            project.description = data['description']

        # 更新算法组合
        if 'algorithms' in data:
            project.set_algorithms(data['algorithms'])

        # SM4 配置
        if 'sm4_key' in data:
            project.sm4_key = data['sm4_key']
        if 'sm4_mode' in data:
            project.sm4_mode = data['sm4_mode']
        if 'sm4_iv' in data:
            project.sm4_iv = data['sm4_iv']

        # SM2 配置
        if 'sm2_public_key' in data:
            project.sm2_public_key = data['sm2_public_key']
        if 'sm2_private_key' in data:
            project.sm2_private_key = data['sm2_private_key']

        # SM3 配置
        if 'sm3_salt' in data:
            project.sm3_salt = data['sm3_salt']

        # AES 配置
        if 'aes_key' in data:
            project.aes_key = data['aes_key']
        if 'aes_mode' in data:
            project.aes_mode = data['aes_mode']
        if 'aes_iv' in data:
            project.aes_iv = data['aes_iv']

        db.session.commit()

        return jsonify({
            'success': True,
            'message': '项目已更新',
            'project': project.to_dict()
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/projects/<int:project_id>', methods=['DELETE'])
def api_delete_project(project_id):
    """删除项目"""
    try:
        from app.models import Project

        project = Project.query.get(project_id)
        if not project:
            return jsonify({'success': False, 'error': '项目不存在'})

        project_name = project.name
        db.session.delete(project)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'项目 {project_name} 已删除'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


# ==================== 加密配置方案 API ====================

@bp.route('/api/projects/<int:project_id>/configs', methods=['GET'])
def api_get_configs(project_id):
    """获取项目的所有加密配置"""
    try:
        from app.models import CryptoConfig

        configs = CryptoConfig.query.filter_by(project_id=project_id).order_by(CryptoConfig.is_default.desc(), CryptoConfig.created_at.asc()).all()

        return jsonify({
            'success': True,
            'configs': [c.to_dict() for c in configs]
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@bp.route('/api/projects/<int:project_id>/configs', methods=['POST'])
def api_create_config(project_id):
    """创建新的加密配置"""
    try:
        from app.models import Project, CryptoConfig

        project = Project.query.get(project_id)
        if not project:
            return jsonify({'success': False, 'error': '项目不存在'})

        data = request.get_json()
        name = data.get('name', '').strip()

        if not name:
            return jsonify({'success': False, 'error': '配置名称不能为空'})

        # 检查是否是该项目的第一个配置
        existing_count = CryptoConfig.query.filter_by(project_id=project_id).count()
        is_default = data.get('is_default', existing_count == 0)

        config = CryptoConfig(
            project_id=project_id,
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
            CryptoConfig.query.filter_by(project_id=project_id, is_default=True).update({'is_default': False})

        db.session.add(config)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'配置 {name} 创建成功',
            'config': config.to_dict()
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@bp.route('/api/configs/<int:config_id>', methods=['GET'])
def api_get_config(config_id):
    """获取单个配置详情"""
    try:
        from app.models import CryptoConfig

        config = CryptoConfig.query.get(config_id)
        if not config:
            return jsonify({'success': False, 'error': '配置不存在'})

        return jsonify({
            'success': True,
            'config': config.to_dict()
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@bp.route('/api/configs/<int:config_id>', methods=['PUT'])
def api_update_config(config_id):
    """更新加密配置"""
    try:
        from app.models import CryptoConfig

        config = CryptoConfig.query.get(config_id)
        if not config:
            return jsonify({'success': False, 'error': '配置不存在'})

        data = request.get_json()

        if 'name' in data:
            config.name = data['name'].strip()

        if 'is_default' in data:
            # 如果设为默认，取消其他配置的默认状态
            if data['is_default']:
                CryptoConfig.query.filter_by(project_id=config.project_id, is_default=True).update({'is_default': False})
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
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@bp.route('/api/configs/<int:config_id>', methods=['DELETE'])
def api_delete_config(config_id):
    """删除加密配置"""
    try:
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
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


# ==================== 数字信封 API ====================

@bp.route('/api/digital-envelope/create', methods=['POST'])
def api_create_digital_envelope():
    """创建数字信封"""
    try:
        data = request.get_json()
        plaintext = data.get('plaintext', '').strip()
        public_key = data.get('public_key', '').strip()
        key_type = data.get('key_type', 'sm4')  # sm4 或 aes
        mode = data.get('mode', 'ECB')
        iv = data.get('iv', '') or None
        signature_private_key = data.get('signature_private_key', '').strip() or None
        signature_algorithm = data.get('signature_algorithm', 'sm3')
        expire_hours = data.get('expire_hours', None)  # 有效期 (小时)
        enable_hmac = data.get('enable_hmac', True)  # 启用 HMAC

        if not plaintext:
            return jsonify({'success': False, 'error': '明文不能为空'})
        if not public_key:
            return jsonify({'success': False, 'error': '接收方公钥不能为空'})

        envelope = CryptoService.create_digital_envelope(
            plaintext=plaintext,
            recipient_public_key=public_key,
            key_type=key_type,
            mode=mode,
            iv=iv,
            signature_private_key=signature_private_key,
            signature_algorithm=signature_algorithm,
            expire_hours=expire_hours,
            enable_hmac=enable_hmac
        )

        # 记录历史
        HistoryService.save_record(
            'digital-envelope-create',
            plaintext[:100] + '...' if len(plaintext) > 100 else plaintext,
            json.dumps(envelope, ensure_ascii=False),
            envelope.get('algorithm', ''),
            '',
            public_key[:50] + '...' if len(public_key) > 50 else public_key
        )

        return jsonify({'success': True, 'envelope': envelope})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@bp.route('/api/digital-envelope/parse', methods=['POST'])
def api_parse_digital_envelope():
    """解析数字信封"""
    try:
        data = request.get_json()
        envelope = data.get('envelope', {})
        private_key = data.get('private_key', '').strip()
        signature_public_key = data.get('signature_public_key', '').strip() or None
        signature_algorithm = data.get('signature_algorithm', 'sm3')
        check_expire = data.get('check_expire', True)  # 检查有效期

        if not envelope:
            return jsonify({'success': False, 'error': '信封数据不能为空'})
        if not private_key:
            return jsonify({'success': False, 'error': '接收方私钥不能为空'})

        result = CryptoService.parse_digital_envelope(
            envelope=envelope,
            recipient_private_key=private_key,
            signature_public_key=signature_public_key,
            signature_algorithm=signature_algorithm,
            check_expire=check_expire
        )

        # 记录历史
        if result.get('success'):
            HistoryService.save_record(
                'digital-envelope-parse',
                '加密数据',
                result.get('plaintext', '')[:100] + '...' if len(result.get('plaintext', '')) > 100 else result.get('plaintext', ''),
                result.get('algorithm', ''),
                '',
                ''
            )

        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@bp.route('/api/digital-envelope/sm4-sm2', methods=['POST'])
def api_digital_envelope_sm4_sm2():
    """SM4+SM2 数字信封 (银行常用)"""
    try:
        data = request.get_json()
        action = data.get('action', 'create')  # create 或 parse
        plaintext = data.get('plaintext', '').strip()
        sm4_key = data.get('sm4_key', '').strip()
        sm2_public_key = data.get('sm2_public_key', '').strip()
        sm2_private_key = data.get('sm2_private_key', '').strip()
        mode = data.get('mode', 'ECB')
        iv = data.get('iv', '') or None
        envelope = data.get('envelope', {})

        if action == 'create':
            if not plaintext:
                return jsonify({'success': False, 'error': '明文不能为空'})
            if not sm4_key:
                return jsonify({'success': False, 'error': 'SM4 密钥不能为空'})
            if not sm2_public_key:
                return jsonify({'success': False, 'error': 'SM2 公钥不能为空'})

            result = CryptoService.create_envelope_with_sm4_sm2(
                plaintext=plaintext,
                sm4_key=sm4_key,
                sm2_public_key=sm2_public_key,
                mode=mode,
                iv=iv
            )

            HistoryService.save_record(
                'envelope-sm4-sm2-create',
                plaintext[:100] + '...' if len(plaintext) > 100 else plaintext,
                json.dumps(result, ensure_ascii=False),
                'SM4+SM2',
                sm4_key,
                sm2_public_key[:50] + '...' if len(sm2_public_key) > 50 else sm2_public_key
            )

            return jsonify({'success': True, 'envelope': result})

        else:  # parse
            if not envelope:
                return jsonify({'success': False, 'error': '信封数据不能为空'})
            if not sm2_private_key:
                return jsonify({'success': False, 'error': 'SM2 私钥不能为空'})

            result = CryptoService.parse_envelope_with_sm4_sm2(
                envelope=envelope,
                sm2_private_key=sm2_private_key,
                iv=iv
            )

            if result.get('success'):
                HistoryService.save_record(
                    'envelope-sm4-sm2-parse',
                    '加密数据',
                    result.get('plaintext', '')[:100] + '...' if len(result.get('plaintext', '')) > 100 else result.get('plaintext', ''),
                    'SM4+SM2',
                    '',
                    ''
                )

            return jsonify(result)

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@bp.route('/api/digital-envelope/aes-rsa', methods=['POST'])
def api_digital_envelope_aes_rsa():
    """AES+RSA 数字信封 (国际银行标准)"""
    try:
        data = request.get_json()
        action = data.get('action', 'create')  # create 或 parse
        plaintext = data.get('plaintext', '').strip()
        aes_key = data.get('aes_key', '').strip()
        rsa_public_key = data.get('rsa_public_key', '').strip()
        rsa_private_key = data.get('rsa_private_key', '').strip()
        mode = data.get('mode', 'ECB')
        iv = data.get('iv', '') or None
        envelope = data.get('envelope', {})

        if action == 'create':
            if not plaintext:
                return jsonify({'success': False, 'error': '明文不能为空'})
            if not aes_key:
                return jsonify({'success': False, 'error': 'AES 密钥不能为空'})
            if not rsa_public_key:
                return jsonify({'success': False, 'error': 'RSA 公钥不能为空'})

            result = CryptoService.create_envelope_with_aes_rsa(
                plaintext=plaintext,
                aes_key=aes_key,
                rsa_public_key_pem=rsa_public_key,
                mode=mode,
                iv=iv
            )

            HistoryService.save_record(
                'envelope-aes-rsa-create',
                plaintext[:100] + '...' if len(plaintext) > 100 else plaintext,
                json.dumps(result, ensure_ascii=False),
                'AES+RSA',
                aes_key,
                rsa_public_key[:50] + '...' if len(rsa_public_key) > 50 else rsa_public_key
            )

            return jsonify({'success': True, 'envelope': result})

        else:  # parse
            if not envelope:
                return jsonify({'success': False, 'error': '信封数据不能为空'})
            if not rsa_private_key:
                return jsonify({'success': False, 'error': 'RSA 私钥不能为空'})

            result = CryptoService.parse_envelope_with_aes_rsa(
                envelope=envelope,
                rsa_private_key_pem=rsa_private_key,
                iv=iv
            )

            if result.get('success'):
                HistoryService.save_record(
                    'envelope-aes-rsa-parse',
                    '加密数据',
                    result.get('plaintext', '')[:100] + '...' if len(result.get('plaintext', '')) > 100 else result.get('plaintext', ''),
                    'AES+RSA',
                    '',
                    ''
                )

            return jsonify(result)

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@bp.route('/api/digital-envelope/generate-key', methods=['POST'])
def api_generate_envelope_key():
    """生成数字信封随机会话密钥"""
    try:
        data = request.get_json()
        key_type = data.get('key_type', 'sm4')  # sm4, aes128, aes256

        session_key = CryptoService.generate_random_key(key_type)

        return jsonify({
            'success': True,
            'key': session_key,
            'keyType': key_type,
            'length': len(session_key) * 4  # 位数
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@bp.route('/api/digital-envelope/sign', methods=['POST'])
def api_digital_envelope_sign():
    """数字签名"""
    try:
        data = request.get_json()
        content = data.get('content', '').strip()
        private_key = data.get('private_key', '').strip()
        algorithm = data.get('algorithm', 'sm3')  # sm3 或 rsa

        if not content:
            return jsonify({'success': False, 'error': '签名内容不能为空'})
        if not private_key:
            return jsonify({'success': False, 'error': '私钥不能为空'})

        if algorithm == 'sm3':
            signature = CryptoService.sm2_sign(content, private_key)
        else:
            signature = CryptoService.rsa_sign(content, private_key)

        return jsonify({
            'success': True,
            'signature': signature,
            'algorithm': algorithm.upper()
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@bp.route('/api/digital-envelope/verify', methods=['POST'])
def api_digital_envelope_verify():
    """验证数字签名"""
    try:
        data = request.get_json()
        content = data.get('content', '').strip()
        signature = data.get('signature', '').strip()
        public_key = data.get('public_key', '').strip()
        algorithm = data.get('algorithm', 'sm3')  # sm3 或 rsa

        if not content:
            return jsonify({'success': False, 'error': '验证内容不能为空'})
        if not signature:
            return jsonify({'success': False, 'error': '签名不能为空'})
        if not public_key:
            return jsonify({'success': False, 'error': '公钥不能为空'})

        if algorithm == 'sm3':
            valid = CryptoService.sm2_verify(content, signature, public_key)
        else:
            valid = CryptoService.rsa_verify(content, signature, public_key)

        return jsonify({
            'success': True,
            'valid': valid,
            'message': '签名验证通过' if valid else '签名验证失败'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})
