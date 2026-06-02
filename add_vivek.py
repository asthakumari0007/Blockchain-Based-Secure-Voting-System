import sqlite3
import os
from blockchain import Blockchain

DB_PATH = os.path.join(os.path.dirname(__file__), 'voting.db')
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Insert candidate Vivek Kumar Shandilya
cursor.execute("INSERT INTO candidates (candidate_name, party_name, status, bio) VALUES (?, ?, ?, ?)",
               ('Vivek Kumar Shandilya', 'Independent', 'approved', 'Dedicated to the progress and welfare of the people.'))
candidate_id = cursor.lastrowid
conn.commit()

print(f"Candidate added with ID: {candidate_id}")

# Add him to the blockchain with some votes to make him the TOP candidate
bc = Blockchain()

# Give him 500 votes
for i in range(500):
    bc.add_vote(voter_id=9000+i, candidate_id=candidate_id)

print(f"Added 500 votes for Vivek Kumar Shandilya. He should now be the top candidate.")
conn.close()
