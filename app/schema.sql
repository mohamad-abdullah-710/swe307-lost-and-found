-- Database schema for the Smart Lost-and-Found Management System (SQLite)

DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS matches;
DROP TABLE IF EXISTS items;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name     TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    role          TEXT    NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'staff')),
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- One table for both lost and found reports ("kind" tells them apart).
CREATE TABLE items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    kind        TEXT    NOT NULL CHECK (kind IN ('lost', 'found')),
    title       TEXT    NOT NULL,
    category    TEXT    NOT NULL,
    color       TEXT    NOT NULL,
    location    TEXT    NOT NULL,
    event_date  TEXT    NOT NULL,          -- date the item was lost / found (YYYY-MM-DD)
    description TEXT    NOT NULL DEFAULT '',
    status      TEXT    NOT NULL DEFAULT 'open'
                CHECK (status IN ('open', 'matched', 'returned', 'closed')),
    reporter_id INTEGER NOT NULL REFERENCES users (id),
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- A suggested or confirmed link between one lost item and one found item.
CREATE TABLE matches (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    lost_id        INTEGER NOT NULL REFERENCES items (id),
    found_id       INTEGER NOT NULL REFERENCES items (id),
    score          INTEGER NOT NULL,
    status         TEXT    NOT NULL DEFAULT 'suggested'
                   CHECK (status IN ('suggested', 'claimed', 'approved', 'rejected', 'completed')),
    proof          TEXT    NOT NULL DEFAULT '',   -- owner's ownership proof (e.g. what is inside the wallet)
    handover_code  TEXT,                          -- 6-digit code shown to the owner after approval
    created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (lost_id, found_id)
);

-- In-app messages for a user (the bell icon), e.g. "your lost item was found".
CREATE TABLE IF NOT EXISTS notifications (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users (id),
    item_id    INTEGER REFERENCES items (id),
    message    TEXT    NOT NULL,
    is_read    INTEGER NOT NULL DEFAULT 0,
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
