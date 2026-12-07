import sqlite3
import uuid
import bcrypt
from config import DB_PATH, SEED_PROFESSOR_EMAIL, SEED_PROFESSOR_PASS, SEED_STUDENTS


def _uid():
    return str(uuid.uuid4())


def _hash(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


def _verify(pw: str, hashed: str) -> bool:
    return bcrypt.checkpw(pw.encode(), hashed.encode())


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    c = conn.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        id TEXT PRIMARY KEY,
        email TEXT UNIQUE,
        collegeId TEXT UNIQUE,
        name TEXT,
        contact TEXT,
        batch TEXT,
        section TEXT,
        role TEXT CHECK(role IN ('professor','student')),
        passwordHash TEXT
    );
    CREATE TABLE IF NOT EXISTS groups(
        id TEXT PRIMARY KEY,
        subject TEXT,
        classYear TEXT,
        batch TEXT,
        section TEXT,
        professorId TEXT REFERENCES users(id)
    );
    CREATE TABLE IF NOT EXISTS enrollments(
        groupId TEXT REFERENCES groups(id),
        studentId TEXT REFERENCES users(id),
        PRIMARY KEY(groupId, studentId)
    );
    CREATE TABLE IF NOT EXISTS topics(
        id TEXT PRIMARY KEY,
        groupId TEXT REFERENCES groups(id),
        title TEXT,
        description TEXT,
        status TEXT DEFAULT 'pending' CHECK(status IN ('pending','taught')),
        taughtOn TEXT
    );
    CREATE TABLE IF NOT EXISTS subtopics(
        id TEXT PRIMARY KEY,
        topicId TEXT REFERENCES topics(id),
        title TEXT,
        approved INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS aiJobs(
        id TEXT PRIMARY KEY,
        groupId TEXT,
        kind TEXT,
        inputJson TEXT,
        status TEXT DEFAULT 'running',
        outputJson TEXT,
        createdAt TEXT,
        finishedAt TEXT
    );
    CREATE TABLE IF NOT EXISTS vivas(
        id TEXT PRIMARY KEY,
        groupId TEXT REFERENCES groups(id),
        difficulty TEXT,
        status TEXT DEFAULT 'active'
    );
    CREATE TABLE IF NOT EXISTS vivaQueue(
        id TEXT PRIMARY KEY,
        vivaId TEXT REFERENCES vivas(id),
        studentId TEXT REFERENCES users(id),
        position INTEGER,
        status TEXT DEFAULT 'waiting' CHECK(status IN ('waiting','inProgress','done'))
    );
    CREATE TABLE IF NOT EXISTS vivaTopics(
        vivaId TEXT REFERENCES vivas(id),
        topicId TEXT REFERENCES topics(id)
    );
    CREATE TABLE IF NOT EXISTS vivaQuestions(
        id TEXT PRIMARY KEY,
        vivaId TEXT REFERENCES vivas(id),
        question TEXT,
        suggestedAnswer TEXT,
        followUp TEXT
    );
    CREATE TABLE IF NOT EXISTS vivaScores(
        id TEXT PRIMARY KEY,
        vivaId TEXT,
        studentId TEXT,
        questionId TEXT,
        score REAL,
        remarks TEXT
    );
    CREATE TABLE IF NOT EXISTS quizzes(
        id TEXT PRIMARY KEY,
        groupId TEXT REFERENCES groups(id),
        difficulty TEXT,
        durationSeconds INTEGER,
        status TEXT DEFAULT 'draft' CHECK(status IN ('draft','published','closed')),
        resultsReleased INTEGER DEFAULT 0,
        publishedAt TEXT
    );
    CREATE TABLE IF NOT EXISTS quizQuestions(
        id TEXT PRIMARY KEY,
        quizId TEXT REFERENCES quizzes(id),
        body TEXT,
        optionA TEXT,
        optionB TEXT,
        optionC TEXT,
        optionD TEXT,
        correctOption TEXT,
        explanation TEXT,
        selected INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS quizAttempts(
        id TEXT PRIMARY KEY,
        quizId TEXT REFERENCES quizzes(id),
        studentId TEXT REFERENCES users(id),
        startedAt TEXT,
        deadlineAt TEXT,
        answersJson TEXT,
        score INTEGER,
        submittedAt TEXT,
        UNIQUE(quizId, studentId)
    );
    CREATE TABLE IF NOT EXISTS attendance(
        id TEXT PRIMARY KEY,
        groupId TEXT,
        studentId TEXT,
        date TEXT,
        present INTEGER,
        UNIQUE(groupId, studentId, date)
    );
    CREATE TABLE IF NOT EXISTS projects(
        id TEXT PRIMARY KEY,
        groupId TEXT,
        title TEXT,
        description TEXT,
        domain TEXT
    );
    CREATE TABLE IF NOT EXISTS projectMembers(
        projectId TEXT REFERENCES projects(id),
        studentId TEXT REFERENCES users(id),
        PRIMARY KEY(projectId, studentId)
    );
    """)

    prof_id = _uid()
    c.execute(
        "INSERT OR IGNORE INTO users VALUES(?,?,?,?,?,?,?,?,?)",
        (prof_id, SEED_PROFESSOR_EMAIL, None, "Sayan", "7000000000",
         "3rd Year", "A", "professor", _hash(SEED_PROFESSOR_PASS))
    )
    for cid, name, pw in SEED_STUDENTS:
        c.execute(
            "INSERT OR IGNORE INTO users VALUES(?,?,?,?,?,?,?,?,?)",
            (_uid(), None, cid, name, None, "3rd Year", "A", "student", _hash(pw))
        )
    conn.commit()
    conn.close()
    print("[db] initialised + seeded at", DB_PATH)


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn
