import sqlite3

connection = sqlite3.connect("student.db")
print("Database connected!" )

cursor = connection.cursor()

cursor.execute("""
CREATE TABLE students(
    Id INTEGER,
    Name TEXT,
    Age INTERGER
    Marks REAL
    )
    """)