"""
数据库迁移脚本
更新表结构以适配新的模型设计
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text, inspect
from database import engine, Base, SessionLocal
from models.game import Game, GameRecord, Event, Talent, Diary, Relationship, Statistic


def migrate_database():
    """执行数据库迁移"""
    print("开始数据库迁移...")
    
    # 创建所有表（如果不存在）
    Base.metadata.create_all(bind=engine)
    print("表结构已创建/更新")
    
    db = SessionLocal()
    inspector = inspect(engine)
    
    try:
        # 检查并重命名 life_games 表为 games
        existing_tables = inspector.get_table_names()
        print(f"现有表: {existing_tables}")
        
        if 'life_games' in existing_tables and 'games' not in existing_tables:
            print("重命名 life_games -> games")
            db.execute(text("ALTER TABLE life_games RENAME TO games"))
            db.commit()
        
        # 检查 games 表的字段并添加缺失的字段
        if 'games' in existing_tables:
            columns = [col['name'] for col in inspector.get_columns('games')]
            print(f"games 表字段: {columns}")
            
            # 添加缺失的字段
            if 'created_at' not in columns:
                print("添加 created_at 字段")
                db.execute(text("ALTER TABLE games ADD COLUMN created_at DATETIME DEFAULT CURRENT_TIMESTAMP"))
            
            if 'updated_at' not in columns:
                print("添加 updated_at 字段")
                db.execute(text("ALTER TABLE games ADD COLUMN updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"))
            
            db.commit()
        
        # 创建新表
        new_tables = ['game_records', 'diaries', 'relationships', 'statistics']
        for table in new_tables:
            if table not in existing_tables:
                print(f"创建表: {table}")
        
        # 确保 events 和 talents 表存在
        if 'events' not in existing_tables:
            print("创建 events 表")
        
        if 'talents' not in existing_tables:
            print("创建 talents 表")
        
        db.commit()
        print("数据库迁移完成!")
        
    except Exception as e:
        print(f"迁移出错: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    migrate_database()
