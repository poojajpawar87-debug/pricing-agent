import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "logs", "runs.db")


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY,
            product_name TEXT,
            seed INTEGER,
            final_state TEXT,
            report TEXT,
            messages TEXT,
            tool_calls TEXT,
            transitions TEXT,
            metrics TEXT,
            curve_data TEXT,
            optimization TEXT,
            started_at TEXT,
            completed_at TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_run(result):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (
        result.run_id, result.product_name, result.seed,
        result.final_state, result.report,
        json.dumps([m.dict() for m in result.messages]),
        json.dumps([t.dict() for t in result.tool_calls]),
        json.dumps([t.dict() for t in result.transitions]),
        json.dumps(result.metrics.dict()),
        json.dumps(result.curve_data),
        json.dumps(result.optimization),
        result.started_at, result.completed_at,
    ))
    conn.commit()
    conn.close()


def get_all_runs():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM runs ORDER BY started_at DESC")
    rows = c.fetchall()
    conn.close()
    result = []
    for row in rows:
        d = dict(row)
        for field in ["messages", "tool_calls", "transitions", "metrics", "curve_data", "optimization"]:
            if d.get(field):
                d[field] = json.loads(d[field])
        result.append(d)
    return result
