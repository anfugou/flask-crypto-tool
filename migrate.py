from app import create_app, db
from sqlalchemy import text

app = create_app()
with app.app_context():
    sqls = [
        'ALTER TABLE projects ADD COLUMN algorithms TEXT',
        'ALTER TABLE projects ADD COLUMN sm2_private_key VARCHAR(256)',
        'ALTER TABLE projects ADD COLUMN sm3_salt VARCHAR(64)',
        'ALTER TABLE projects ADD COLUMN aes_key VARCHAR(64)',
        'ALTER TABLE projects ADD COLUMN aes_mode VARCHAR(10)',
        'ALTER TABLE projects ADD COLUMN aes_iv VARCHAR(32)',
    ]
    for sql in sqls:
        try:
            db.session.execute(text(sql))
            print(f'OK: {sql}')
        except Exception as e:
            print(f'SKIP: {e}')
    db.session.commit()
    print('Done!')
