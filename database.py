import sqlite3

class TaskDatabase:
    def __init__(self, db_file):
        self.connection = sqlite3.connect(db_file)
        self.create_tables()

    def create_tables(self):
        cursor = self.connection.cursor()
        
        # Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='tasks'")
        table_exists = cursor.fetchone()
        
        if not table_exists:
            # Create new table with all columns
            cursor.execute('''
                CREATE TABLE tasks (
                    id INTEGER PRIMARY KEY,
                    description TEXT NOT NULL,
                    status TEXT DEFAULT 'Pending',
                    due_date TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
        else:
            # Check existing columns
            cursor.execute("PRAGMA table_info(tasks)")
            columns = [column[1] for column in cursor.fetchall()]
            
            # Add missing columns
            if 'status' not in columns:
                cursor.execute('ALTER TABLE tasks ADD COLUMN status TEXT')
                cursor.execute('UPDATE tasks SET status = "Pending" WHERE status IS NULL')
            if 'due_date' not in columns:
                cursor.execute('ALTER TABLE tasks ADD COLUMN due_date TEXT')
            if 'created_at' not in columns:
                cursor.execute('ALTER TABLE tasks ADD COLUMN created_at TIMESTAMP')
                cursor.execute('UPDATE tasks SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL')
            if 'updated_at' not in columns:
                cursor.execute('ALTER TABLE tasks ADD COLUMN updated_at TIMESTAMP')
                cursor.execute('UPDATE tasks SET updated_at = CURRENT_TIMESTAMP WHERE updated_at IS NULL')
            
            # Migrate completed column to status
            if 'completed' in columns:
                cursor.execute('UPDATE tasks SET status = "Completed" WHERE completed = 1 AND status = "Pending"')
                cursor.execute('ALTER TABLE tasks DROP COLUMN completed')
        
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
            WHERE status NOT IN ('Completed', 'Archived')
            ORDER BY created_at DESC
        ''')
        return cursor.fetchall()

    def get_tasks_by_status(self, status):
        cursor = self.connection.cursor()
        cursor.execute('''
            SELECT id, description, status, due_date, created_at, updated_at 
            FROM tasks 
            WHERE status = ?
            ORDER BY created_at DESC
        ''', (status,))
        return cursor.fetchall()
    
    def get_all_tasks_with_status(self):
        cursor = self.connection.cursor()
        cursor.execute('''
            SELECT id, description, status, due_date, created_at, updated_at 
            FROM tasks 
            ORDER BY created_at DESC
        ''')
        return cursor.fetchall()

    def update_task_status(self, task_id, new_status):
        cursor = self.connection.cursor()
        cursor.execute('''
            UPDATE tasks SET status = ?, updated_at = CURRENT_TIMESTAMP 
            WHERE id = ?
        ''', (new_status, task_id))
        self.connection.commit()
    
    def update_task_due_date(self, task_id, due_date):
        cursor = self.connection.cursor()
        cursor.execute('''
            UPDATE tasks SET due_date = ?, updated_at = CURRENT_TIMESTAMP 
            WHERE id = ?
        ''', (due_date, task_id))
        self.connection.commit()

    def delete_task(self, task_id):
        cursor = self.connection.cursor()
        cursor.execute('''
            DELETE FROM tasks WHERE id = ?
        ''', (task_id,))
        self.connection.commit()
    
    def get_task_by_id(self, task_id):
        cursor = self.connection.cursor()
        cursor.execute('''
            SELECT id, description, status, due_date, created_at, updated_at 
            FROM tasks 
            WHERE id = ?
        ''', (task_id,))
        return cursor.fetchone()

    def close(self):
        self.connection.close()
