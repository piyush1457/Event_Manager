CREATE TABLE Colleges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
);

CREATE TABLE Students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    college_id INTEGER,
    FOREIGN KEY (college_id) REFERENCES Colleges(id)
);

CREATE TABLE Events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    event_type TEXT CHECK(event_type IN ('Workshop','Fest','Seminar')),
    date TEXT NOT NULL,
    college_id INTEGER,
    FOREIGN KEY (college_id) REFERENCES Colleges(id)
);

CREATE TABLE Registrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER,
    event_id INTEGER,
    attended BOOLEAN DEFAULT 0,
    feedback INTEGER CHECK(feedback BETWEEN 1 AND 5),
    UNIQUE(student_id, event_id),
    FOREIGN KEY (student_id) REFERENCES Students(id),
    FOREIGN KEY (event_id) REFERENCES Events(id)
);
