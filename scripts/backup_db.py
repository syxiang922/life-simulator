import pymysql
import json
from datetime import datetime

conn = pymysql.connect(host='localhost', port=3306, user='root', password='FTCEJ3^bPDkC6p%p', database='life_simulator')
cursor = conn.cursor(pymysql.cursors.DictCursor)

ts = datetime.now().strftime('%Y%m%d_%H%M%S')
sql_file = f'db_backup_{ts}.sql'

with open(sql_file, 'w', encoding='utf-8') as f:
    f.write('USE life_simulator;\n\n')
    
    cursor.execute('SELECT * FROM events')
    rows = cursor.fetchall()
    f.write(f'-- Events ({len(rows)} rows)\n')
    
    for row in rows:
        cols = ', '.join('`' + k + '`' for k in row.keys())
        vals = []
        for v in row.values():
            if v is None:
                vals.append('NULL')
            elif isinstance(v, (dict, list)):
                s = json.dumps(v, ensure_ascii=False).replace("'", "\\'")
                vals.append("'" + s + "'")
            elif isinstance(v, str):
                vals.append("'" + v.replace("'", "\\'") + "'")
            else:
                vals.append(str(v))
        val_str = ', '.join(vals)
        f.write('INSERT INTO events (' + cols + ') VALUES (' + val_str + ');\n')

print(f'SQL backup: {sql_file}')
print(f'Events: {len(rows)}')
conn.close()
