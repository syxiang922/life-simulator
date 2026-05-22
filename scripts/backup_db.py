import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'server'))
from database import engine
from sqlalchemy import text
from datetime import datetime

backup_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'backup')
os.makedirs(backup_dir, exist_ok=True)
ts = datetime.now().strftime('%Y%m%d_%H%M%S')

sql_lines = ['-- Life Simulator DB Backup', f'-- Generated: {datetime.now()}', '']

with engine.connect() as conn:
    result = conn.execute(text('SHOW TABLES'))
    tables = [row[0] for row in result]
    
    for table in tables:
        result = conn.execute(text(f'SELECT * FROM `{table}`'))
        columns = list(result.keys())
        rows = result.fetchall()
        if rows:
            col_str = ', '.join(f'`{c}`' for c in columns)
            for row in rows:
                vals = []
                for v in row:
                    if v is None:
                        vals.append('NULL')
                    elif isinstance(v, (int, float)):
                        vals.append(str(v))
                    else:
                        escaped = str(v).replace('\\', '\\\\').replace("'", "\\'")
                        vals.append(f"'{escaped}'")
                sql_lines.append(f'INSERT INTO `{table}` ({col_str}) VALUES ({", ".join(vals)});')

filepath = os.path.join(backup_dir, f'life_simulator_{ts}.sql')
with open(filepath, 'w', encoding='utf-8') as f:
    f.write('\n'.join(sql_lines))

size_kb = os.path.getsize(filepath) // 1024
print(f'Backup OK: {os.path.basename(filepath)} ({size_kb} KB, {len(sql_lines)} lines)')
