import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / "data" / "campustrace.db"

class Database:
    def __init__(self, db_path=DB_PATH):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self):
        return sqlite3.connect(self.db_path)

    def initialize(self):
        with self.connect() as con:
            cur = con.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    role TEXT NOT NULL,
                    full_name TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS items (
                    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    report_type TEXT NOT NULL CHECK(report_type IN ('lost','found')),
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    location TEXT NOT NULL,
                    report_date TEXT NOT NULL,
                    contact_name TEXT NOT NULL,
                    contact_info TEXT NOT NULL,
                    image_path TEXT,
                    status TEXT NOT NULL DEFAULT 'Open',
                    created_at TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS matches (
                    match_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    lost_item_id INTEGER NOT NULL,
                    found_item_id INTEGER NOT NULL,
                    score REAL NOT NULL,
                    verified INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    UNIQUE(lost_item_id, found_item_id),
                    FOREIGN KEY(lost_item_id) REFERENCES items(item_id),
                    FOREIGN KEY(found_item_id) REFERENCES items(item_id)
                )
            """)
            # Backward-compatible migration for databases created by older versions.
            cur.execute("PRAGMA table_info(items)")
            item_columns = {row[1] for row in cur.fetchall()}
            if "image_path" not in item_columns:
                cur.execute("ALTER TABLE items ADD COLUMN image_path TEXT")
            cur.execute("SELECT COUNT(*) FROM users")
            if cur.fetchone()[0] == 0:
                cur.executemany(
                    "INSERT INTO users(username,password,role,full_name) VALUES(?,?,?,?)",
                    [
                        ("admin", "admin123", "admin", "Campus Administrator"),
                        ("student", "student123", "student", "Demo Student")
                    ]
                )
            con.commit()

    def authenticate(self, username, password):
        with self.connect() as con:
            row = con.execute(
                "SELECT username, role, full_name FROM users WHERE username=? AND password=?",
                (username.strip(), password)
            ).fetchone()
        return {"username": row[0], "role": row[1], "full_name": row[2]} if row else None

    def add_item(self, data):
        with self.connect() as con:
            cur = con.execute("""
                INSERT INTO items(report_type,title,category,description,location,
                report_date,contact_name,contact_info,image_path,status,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)
            """, (
                data["report_type"], data["title"], data["category"],
                data["description"], data["location"], data["report_date"],
                data["contact_name"], data["contact_info"], data.get("image_path"), "Open",
                datetime.now().isoformat(timespec="seconds")
            ))
            con.commit()
            return cur.lastrowid

    def get_items(self, report_type=None, status=None):
        query = "SELECT item_id,report_type,title,category,description,location,report_date,contact_name,contact_info,status,image_path FROM items"
        clauses, params = [], []
        if report_type:
            clauses.append("report_type=?")
            params.append(report_type)
        if status:
            clauses.append("status=?")
            params.append(status)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY item_id DESC"
        with self.connect() as con:
            rows = con.execute(query, params).fetchall()
        items = [dict(zip(
            ["item_id","report_type","title","category","description","location",
             "report_date","contact_name","contact_info","status","image_path"], row
        )) for row in rows]
        # Pictures saved on another computer are looked up in this project's folder.
        for item in items:
            path = item["image_path"]
            if path and not Path(path).is_file():
                name = path.replace("\\", "/").split("/")[-1]
                local = Path(self.db_path).parent / "uploads" / name
                if local.is_file():
                    item["image_path"] = str(local)
        return items

    def update_status(self, item_id, status):
        with self.connect() as con:
            con.execute("UPDATE items SET status=? WHERE item_id=?", (status, item_id))
            con.commit()

    def delete_item(self, item_id):
        with self.connect() as con:
            con.execute("DELETE FROM matches WHERE lost_item_id=? OR found_item_id=?",
                        (item_id, item_id))
            con.execute("DELETE FROM items WHERE item_id=?", (item_id,))
            con.commit()

    def save_match(self, lost_id, found_id, score):
        with self.connect() as con:
            con.execute("""
                INSERT INTO matches(lost_item_id,found_item_id,score,created_at)
                VALUES(?,?,?,?)
                ON CONFLICT(lost_item_id,found_item_id)
                DO UPDATE SET score=excluded.score, created_at=excluded.created_at
            """, (lost_id, found_id, score, datetime.now().isoformat(timespec="seconds")))
            con.commit()

    def get_matches(self):
        with self.connect() as con:
            rows = con.execute("""
                SELECT m.match_id,m.lost_item_id,m.found_item_id,m.score,m.verified,
                       l.title,l.description,l.location,l.report_date,
                       f.title,f.description,f.location,f.report_date
                FROM matches m
                JOIN items l ON l.item_id=m.lost_item_id
                JOIN items f ON f.item_id=m.found_item_id
                ORDER BY m.score DESC
            """).fetchall()
        keys = ["match_id","lost_item_id","found_item_id","score","verified",
                "lost_title","lost_description","lost_location","lost_date",
                "found_title","found_description","found_location","found_date"]
        return [dict(zip(keys, r)) for r in rows]

    def verify_match(self, match_id):
        with self.connect() as con:
            row = con.execute(
                "SELECT lost_item_id,found_item_id FROM matches WHERE match_id=?",
                (match_id,)
            ).fetchone()
            if row:
                con.execute("UPDATE matches SET verified=1 WHERE match_id=?", (match_id,))
                con.execute("UPDATE items SET status='Recovered' WHERE item_id IN (?,?)", row)
                con.commit()

    def dashboard_counts(self):
        with self.connect() as con:
            total = con.execute("SELECT COUNT(*) FROM items").fetchone()[0]
            lost = con.execute("SELECT COUNT(*) FROM items WHERE report_type='lost'").fetchone()[0]
            found = con.execute("SELECT COUNT(*) FROM items WHERE report_type='found'").fetchone()[0]
            recovered = con.execute("SELECT COUNT(*) FROM items WHERE status='Recovered'").fetchone()[0]
            matches = con.execute("SELECT COUNT(*) FROM matches").fetchone()[0]
        return {"total": total, "lost": lost, "found": found,
                "recovered": recovered, "matches": matches}

    def export_items(self):
        return self.get_items()
