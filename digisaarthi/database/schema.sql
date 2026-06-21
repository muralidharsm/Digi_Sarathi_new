-- DigiSaarthi database schema (SQLite)

CREATE TABLE IF NOT EXISTS users (
    user_id        TEXT PRIMARY KEY,
    name           TEXT NOT NULL,
    age            INTEGER,
    city           TEXT,
    language       TEXT DEFAULT 'en',
    segment        TEXT,                 -- rural | semi_urban | urban | senior
    monthly_income INTEGER,
    created_at     TEXT DEFAULT (datetime('now'))
);

-- Which digital services a customer has used and how often.
-- usage_count = 0 means "available but never adopted" (an adoption gap).
CREATE TABLE IF NOT EXISTS usage_history (
    user_id      TEXT NOT NULL,
    service      TEXT NOT NULL,
    usage_count  INTEGER DEFAULT 0,
    last_used    TEXT,
    PRIMARY KEY (user_id, service),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

-- Every meaningful adoption event the agents log (for the analytics dashboard).
CREATE TABLE IF NOT EXISTS adoption_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     TEXT NOT NULL,
    service     TEXT,
    event_type  TEXT NOT NULL,          -- nudge_shown | flow_started | flow_completed | dropped_off | recommended
    detail      TEXT,
    created_at  TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS chat_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     TEXT NOT NULL,
    role        TEXT NOT NULL,          -- user | assistant
    agent       TEXT,                   -- which agent produced an assistant turn
    message     TEXT NOT NULL,
    created_at  TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
