import sqlite3
conn = sqlite3.connect('voting.db')
cursor = conn.cursor()
cursor.execute("UPDATE candidates SET candidate_name = 'Vivek Singh' WHERE candidate_name LIKE '%Vivek Kumar Shandilya%'")
conn.commit()
print('Rows updated:', cursor.rowcount)
conn.close()
