import sqlite3

# Connect (this will create events.db if it doesn’t exist)
conn = sqlite3.connect("events.db")
cur = conn.cursor()

# Create Events table
cur.execute("""
CREATE TABLE IF NOT EXISTS Events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    event_type TEXT NOT NULL,
    date TEXT NOT NULL,
    college_id INTEGER NOT NULL
);
""")

# Create Students table
cur.execute("""
CREATE TABLE IF NOT EXISTS Students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    college_id INTEGER NOT NULL
);
""")

# Create Registrations table
cur.execute("""
CREATE TABLE IF NOT EXISTS Registrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    event_id INTEGER NOT NULL,
    attended INTEGER DEFAULT 0,
    feedback INTEGER,
    FOREIGN KEY(student_id) REFERENCES Students(id),
    FOREIGN KEY(event_id) REFERENCES Events(id)
);
""")

conn.commit()
conn.close()
print(" Database initialized successfully!")
