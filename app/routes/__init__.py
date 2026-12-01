from flask import Blueprint
import os

# 获取模板目录
template_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'templates')
print(f"Blueprint template dir: {template_dir}")

bp = Blueprint('main', __name__, template_folder=template_dir)

# 路由在 main_routes.py 中定义
