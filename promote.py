import sqlite3
conn = sqlite3.connect('voting.db')
cursor = conn.cursor()
cursor.execute("UPDATE voters SET is_admin = 1 WHERE email = 'astha@gmail.com' OR email = 'admin@gmail.com'")
conn.commit()
print("Updated Astha to admin")
conn.close()
