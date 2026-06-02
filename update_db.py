import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'voting.db')

def update_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    print("Dropping old candidates table...")
    cursor.execute("DROP TABLE IF EXISTS candidates")
    
    print("Creating new candidates table with advanced fields...")
    cursor.execute('''
        CREATE TABLE candidates (
            candidate_id INTEGER PRIMARY KEY AUTOINCREMENT,
            voter_id INTEGER,
            candidate_name TEXT NOT NULL,
            party_name TEXT NOT NULL,
            age INTEGER,
            bio TEXT,
            photo_url TEXT,
            manifesto_url TEXT,
            id_proof_url TEXT,
            status TEXT DEFAULT 'pending',
            FOREIGN KEY (voter_id) REFERENCES voters (voter_id)
        )
    ''')
    
    print("Resetting votes and blocks to prevent conflicts...")
    cursor.execute("DELETE FROM blocks")
    cursor.execute("UPDATE voters SET has_voted = 0")
    
    # Re-insert Genesis block (mocked via logic, but we need to let blockchain.py handle it)
    # Actually, if we delete blocks, we should just let blockchain.py generate genesis on next boot.
    
    conn.commit()
    conn.close()
    print("Database updated successfully!")

if __name__ == "__main__":
    update_db()
