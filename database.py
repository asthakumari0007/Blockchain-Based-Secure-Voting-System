import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'voting.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create Voters Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS voters (
            voter_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            has_voted BOOLEAN NOT NULL DEFAULT 0,
            is_admin BOOLEAN NOT NULL DEFAULT 0
        )
    ''')
    
    # Create Candidates Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS candidates (
            candidate_id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_name TEXT NOT NULL,
            party_name TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            photo_url TEXT,
            bio TEXT,
            manifesto_url TEXT
        )
    ''')
    
    # Create Blocks (Votes) Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS blocks (
            block_index INTEGER PRIMARY KEY,
            timestamp TEXT NOT NULL,
            voter_id INTEGER NOT NULL,
            candidate_id INTEGER NOT NULL,
            previous_hash TEXT NOT NULL,
            current_hash TEXT NOT NULL
        )
    ''')
    
    # Insert a default Admin if not exists
    cursor.execute("SELECT * FROM voters WHERE is_admin = 1")
    admin = cursor.fetchone()
    if not admin:
        from flask_bcrypt import Bcrypt
        bcrypt = Bcrypt()
        # default admin password: admin
        hashed_password = bcrypt.generate_password_hash('admin').decode('utf-8')
        cursor.execute("INSERT INTO voters (name, email, password, is_admin) VALUES (?, ?, ?, ?)",
                       ('Admin', 'admin@gmail.com', hashed_password, 1))

    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Database initialized successfully.")
