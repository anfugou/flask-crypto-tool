from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from config import config

db = SQLAlchemy()
migrate = Migrate()

def create_app(config_name='default'):
    """应用工厂函数"""
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    # 初始化扩展
    db.init_app(app)
    migrate.init_app(app, db)

    # 注册路由
    from app.routes import main_routes
    app.register_blueprint(main_routes.bp)

    # 注册 CIPHERDESK 蓝图
    from app.cipherdesk_routes import bp as cipherdesk_bp
    app.register_blueprint(cipherdesk_bp)

    # 创建数据库表
    with app.app_context():
        from app.models import CryptoHistory, OperationLog, Project, CryptoConfig, QuickCryptoHistory
        db.create_all()

        # 创建 CIPHERDESK 表
        from app.cipherdesk_models import (
            User, Role, CryptoRule, CryptoRecord,
            HttpRequestRecord, DbConnection, BackupRecord,
            ProjectCategory, CipherdeskProject
        )
        db.create_all()

    return app
