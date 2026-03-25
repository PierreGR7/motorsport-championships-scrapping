-- motorsport-data-pipeline v0.1.1
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS championships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    type TEXT,
    category TEXT,
    level TEXT,
    country TEXT,
    website TEXT,
    source_url TEXT,
    wiki_url TEXT
);

CREATE INDEX IF NOT EXISTS idx_championships_name ON championships(name);

CREATE TABLE IF NOT EXISTS teams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    championship_id INTEGER,
    country TEXT,
    website TEXT,
    FOREIGN KEY (championship_id) REFERENCES championships(id)
);

CREATE INDEX IF NOT EXISTS idx_teams_championship ON teams(championship_id);

CREATE TABLE IF NOT EXISTS circuits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    country TEXT,
    city TEXT,
    length_km REAL,
    latitude REAL,
    longitude REAL,
    source_url TEXT
);

CREATE INDEX IF NOT EXISTS idx_circuits_name ON circuits(name);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    championship_id INTEGER,
    circuit_id INTEGER,
    event_date TEXT,
    name TEXT,
    FOREIGN KEY (championship_id) REFERENCES championships(id),
    FOREIGN KEY (circuit_id) REFERENCES circuits(id)
);

CREATE INDEX IF NOT EXISTS idx_events_champ_date ON events(championship_id, event_date);
