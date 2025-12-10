import sqlite3
from datetime import datetime, timedelta

class TaskDatabase:
    def __init__(self, db_file):
        self.connection = sqlite3.connect(db_file)
        self.connection.row_factory = sqlite3.Row
        self.create_tables()

    def create_tables(self):
        cursor = self.connection.cursor()
        # 先备份旧数据
        cursor.execute('''SELECT name FROM sqlite_master WHERE type='table' AND name='tasks' ''')
        if cursor.fetchone():
            # 备份原有数据
            cursor.execute('''CREATE TABLE IF NOT EXISTS tasks_backup AS SELECT * FROM tasks''')
            
        # 创建新表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY,
                description TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                due_date TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 迁移旧数据
        cursor.execute('''SELECT name FROM sqlite_master WHERE type='table' AND name='tasks_backup' ''')
        if cursor.fetchone():
            # 检查表中是否有completed字段
            cursor.execute('''PRAGMA table_info(tasks_backup)''')
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'completed' in columns:
                cursor.execute('''
                    INSERT OR IGNORE INTO tasks (id, description, status)
                    SELECT id, description, CASE WHEN completed = 1 THEN 'Completed' ELSE 'Pending' END
                    FROM tasks_backup
                ''')
            else:
                cursor.execute('''
                    INSERT OR IGNORE INTO tasks (id, description, status)
                    SELECT id, description, status
                    FROM tasks_backup
                ''')
            cursor.execute('''DROP TABLE IF EXISTS tasks_backup''')
            
        self.connection.commit()

    def insert_task(self, description, due_date=None):
        cursor = self.connection.cursor()
        cursor.execute('''
            INSERT INTO tasks (description, due_date, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
        ''', (description, due_date))
        self.connection.commit()
        return cursor.lastrowid

    def get_all_tasks(self):
        cursor = self.connection.cursor()
        cursor.execute('''
            SELECT id, description, status, due_date, created_at, updated_at
            FROM tasks 
            WHERE status NOT IN ('Archived')
            ORDER BY CASE status 
                WHEN 'Overdue' THEN 0 
                WHEN 'Blocked' THEN 1
                WHEN 'In Progress' THEN 2 
                WHEN 'Pending' THEN 3 
                WHEN 'Completed' THEN 4 
            END, updated_at DESC
        ''')
        return cursor.fetchall()

    def get_tasks_by_status(self, status):
        cursor = self.connection.cursor()
        cursor.execute('''
            SELECT id, description, status, due_date, created_at, updated_at
            FROM tasks 
            WHERE status = ?
            ORDER BY updated_at DESC
        ''', (status,))
        return cursor.fetchall()

    def get_completed_tasks(self):
        return self.get_tasks_by_status('Completed')

    def get_archived_tasks(self):
        cursor = self.connection.cursor()
        cursor.execute('''
            SELECT id, description, status, due_date, created_at, updated_at
            FROM tasks 
            WHERE status = 'Archived'
            ORDER BY updated_at DESC
        ''')
        return cursor.fetchall()

    def update_task_status(self, task_id, new_status):
        cursor = self.connection.cursor()
        # Blocked状态不允许有截止时间
        if new_status == 'Blocked':
            cursor.execute('''
                UPDATE tasks SET status = ?, due_date = NULL, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (new_status, task_id))
        else:
            cursor.execute('''
                UPDATE tasks SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (new_status, task_id))
        self.connection.commit()

    def update_task_due_date(self, task_id, due_date):
        cursor = self.connection.cursor()
        cursor.execute('''
            UPDATE tasks SET due_date = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND status != 'Blocked'
        ''', (due_date, task_id))
        self.connection.commit()

    def update_task_description(self, task_id, description):
        cursor = self.connection.cursor()
        cursor.execute('''
            UPDATE tasks SET description = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND status != 'Archived'
        ''', (description, task_id))
        self.connection.commit()

    def check_overdue_tasks(self):
        cursor = self.connection.cursor()
        # 将超过截止时间的Pending和In Progress任务标记为Overdue
        cursor.execute('''
            UPDATE tasks SET status = 'Overdue', updated_at = CURRENT_TIMESTAMP
            WHERE status IN ('Pending', 'In Progress')
            AND due_date IS NOT NULL
            AND due_date < CURRENT_TIMESTAMP
        ''')
        self.connection.commit()

    def delete_task(self, task_id):
        cursor = self.connection.cursor()
        cursor.execute('''
            DELETE FROM tasks WHERE id = ?
        ''', (task_id,))
        self.connection.commit()

    def close(self):
        self.connection.close()
