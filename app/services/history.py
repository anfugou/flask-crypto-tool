from app import db
from app.models import CryptoHistory
from datetime import datetime

class HistoryService:
    """历史记录服务"""

    @staticmethod
    def save_record(operation_type, input_value, output_value, sm4_mode=None,
                   sm4_key=None, sm2_public_key=None, tags=None,
                   raw_request=None, raw_response=None,
                   http_url=None, http_method=None, http_headers=None, http_body=None,
                   api_name=None, api_path=None, api_description=None, project_id=None):
        """保存历史记录"""
        record = CryptoHistory(
            operation_type=operation_type,
            input_value=input_value,
            output_value=output_value,
            sm4_mode=sm4_mode,
            sm4_key=sm4_key,
            sm2_public_key=sm2_public_key,
            tags=tags,
            raw_request=raw_request,
            raw_response=raw_response,
            http_url=http_url,
            http_method=http_method,
            http_headers=http_headers,
            http_body=http_body,
            api_name=api_name,
            api_path=api_path,
            api_description=api_description,
            project_id=project_id,
            created_at=datetime.now()
        )
        db.session.add(record)
        db.session.commit()
        return record

    @staticmethod
    def get_history(page=1, per_page=10, operation_type=None, keyword=None, project_id=None):
        """获取历史记录（分页+筛选）"""
        query = CryptoHistory.query

        if operation_type and operation_type != 'all':
            query = query.filter(CryptoHistory.operation_type == operation_type)

        if keyword:
            keyword_filter = f'%{keyword}%'
            query = query.filter(
                db.or_(
                    CryptoHistory.input_value.like(keyword_filter),
                    CryptoHistory.output_value.like(keyword_filter),
                    CryptoHistory.tags.like(keyword_filter)
                )
            )

        if project_id:
            query = query.filter(CryptoHistory.project_id == project_id)

        # 获取总数
        total = query.count()

        # 获取分页数据
        records = query.order_by(CryptoHistory.id.desc())\
                      .offset((page - 1) * per_page)\
                      .limit(per_page)\
                      .all()

        return {
            'records': [r.to_tuple() for r in records],
            'total': total,
            'page': page,
            'per_page': per_page,
            'total_pages': (total + per_page - 1) // per_page
        }

    @staticmethod
    def get_by_id(record_id):
        """根据 ID 获取单条记录"""
        record = CryptoHistory.query.get(record_id)
        if record:
            return record.to_tuple()
        return None

    @staticmethod
    def update_http(record_id, raw_request, raw_response):
        """更新 HTTP 请求/响应"""
        record = CryptoHistory.query.get(record_id)
        if not record:
            return False

        record.raw_request = raw_request if raw_request else None
        record.raw_response = raw_response if raw_response else None
        db.session.commit()
        return True

    @staticmethod
    def update_tags(record_id, tags):
        """更新标签"""
        import json
        record = CryptoHistory.query.get(record_id)
        if not record:
            return False

        record.tags = json.dumps(tags, ensure_ascii=False)
        db.session.commit()
        return True

    @staticmethod
    def delete_by_ids(ids):
        """批量删除记录"""
        CryptoHistory.query.filter(CryptoHistory.id.in_(ids)).delete()
        db.session.commit()

    @staticmethod
    def clear_all():
        """清空所有记录"""
        CryptoHistory.query.delete()
        db.session.commit()

    @staticmethod
    def get_stats():
        """获取统计数据"""
        total = CryptoHistory.query.count()
        encrypt_count = CryptoHistory.query.filter_by(operation_type='encrypt').count()
        decrypt_count = CryptoHistory.query.filter_by(operation_type='decrypt').count()
        build_count = CryptoHistory.query.filter_by(operation_type='build-request').count()
        http_count = CryptoHistory.query.filter_by(operation_type='http-record').count()

        return {
            'total': total,
            'encrypt': encrypt_count,
            'decrypt': decrypt_count,
            'build_request': build_count,
            'http_record': http_count
        }
