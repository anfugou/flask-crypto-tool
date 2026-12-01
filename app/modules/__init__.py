# 功能模块注册

class Module:
    """功能模块定义"""
    def __init__(self, id, name, icon, url, template, section='main', require_project=True):
        self.id = id
        self.name = name
        self.icon = icon
        self.url = url
        self.template = template
        self.section = section
        self.require_project = require_project

# 模块注册表
MODULES = [
    # 项目管理（不需要项目上下文）
    Module('projects', '项目管理', '📁', '/', 'modules/projects.html', '项目管理', require_project=False),
    Module('project_detail', '项目详情', '📂', '/project/<int:project_id>', 'modules/project_detail.html', '项目管理', require_project=True),

    # 加密操作（需要项目上下文）
    Module('sm4_decrypt', 'SM4 解密', '🔓', '/project/<int:project_id>/sm4_decrypt', 'modules/sm4_decrypt.html', '加密操作'),
    Module('sm4_encrypt', 'SM4 加密', '🔒', '/project/<int:project_id>/sm4_encrypt', 'modules/sm4_encrypt.html', '加密操作'),
    Module('sm2_decrypt', 'SM2 解密', '🔑', '/project/<int:project_id>/sm2_decrypt', 'modules/sm2_decrypt.html', '加密操作'),

    # 高级功能
    Module('batch', '批量处理', '⚡', '/project/<int:project_id>/batch', 'modules/batch.html', '高级功能'),
    Module('build', '构造请求', '📦', '/project/<int:project_id>/build', 'modules/build.html', '高级功能'),
    Module('forward', '请求转发', '🌐', '/project/<int:project_id>/forward', 'modules/forward.html', '高级功能'),

    # 其他算法
    Module('rsa', 'RSA', '🔐', '/project/<int:project_id>/rsa', 'modules/rsa.html', '其他算法'),
    Module('aes', 'AES', '🔏', '/project/<int:project_id>/aes', 'modules/aes.html', '其他算法'),
    Module('hash', 'Hash', '#️⃣', '/project/<int:project_id>/hash', 'modules/hash.html', '其他算法'),
]

# 导航栏配置
NAV_SECTIONS = [
    {'title': '加密操作', 'modules': ['sm4_decrypt', 'sm4_encrypt', 'sm2_decrypt']},
    {'title': '高级功能', 'modules': ['batch', 'build', 'forward']},
    {'title': '其他算法', 'modules': ['rsa', 'aes', 'hash']},
]

def get_nav_structure(project_id=None, project_algorithms=None):
    """获取导航栏结构，根据项目算法过滤"""
    module_map = {m.id: m for m in MODULES}
    sections = []

    # 根据算法过滤模块
    algo_filter = set()
    if project_algorithms:
        algo_filter = set(project_algorithms)

    for section in NAV_SECTIONS:
        nav_items = []
        for module_id in section['modules']:
            if module_id in module_map:
                m = module_map[module_id]

                # 按算法过滤
                if algo_filter:
                    if module_id == 'sm4_decrypt' and 'SM4' not in algo_filter:
                        continue
                    if module_id == 'sm4_encrypt' and 'SM4' not in algo_filter:
                        continue
                    if module_id == 'sm2_decrypt' and 'SM2' not in algo_filter:
                        continue
                    if module_id == 'aes' and 'AES' not in algo_filter:
                        continue

                url = m.url
                if project_id:
                    url = url.replace('<int:project_id>', str(project_id))
                nav_items.append({
                    'id': m.id,
                    'name': m.name,
                    'icon': m.icon,
                    'url': url,
                    'badge': None
                })

        if nav_items:  # 只显示有模块的分区
            sections.append({
                'title': section['title'],
                'nav_items': nav_items
            })

    return sections

def get_module(module_id):
    """获取模块信息"""
    for m in MODULES:
        if m.id == module_id:
            return m
    return None
