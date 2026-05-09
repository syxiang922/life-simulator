# -*- coding: utf-8 -*-
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus

pw = 'FTCEJ3^bPDkC6p%p'
uri = 'mysql+pymysql://root:' + quote_plus(pw) + '@localhost:3306/life_simulator?charset=utf8mb4'
engine = create_engine(uri)

with engine.connect() as conn:
    # Fix 学业 with spaces
    r1 = conn.execute(text("UPDATE events SET category='学业' WHERE category=' 学业 '"))
    # Merge 友情 into 友谊
    r2 = conn.execute(text("UPDATE events SET category='友谊' WHERE category='友情'"))
    conn.commit()
    print('Fixed 学业 (spaces):', r1.rowcount, 'rows')
    print('Merged 友情 into 友谊:', r2.rowcount, 'rows')
    print()

    # Verify
    cats = conn.execute(text('SELECT category, COUNT(*) FROM events GROUP BY category ORDER BY COUNT(*) DESC')).fetchall()
    total = conn.execute(text('SELECT COUNT(*) FROM events')).scalar()
    combos = conn.execute(text('SELECT COUNT(DISTINCT age_min, age_max, category) FROM events')).scalar()
    print('Total events:', total)
    print('Total combinations:', combos)
    print()
    print('各分类统计:')
    for r in cats:
        print(f'  {r[0]}: {r[1]}条')
