CREATE TABLE IF NOT EXISTS videos (
	rowid INTEGER PRIMARY KEY,
	id TEXT NOT NULL UNIQUE,
	title TEXT NOT NULL,
	duration INTEGER NOT NULL,
	upload_date TEXT NOT NULL,
	stream_title TEXT,
	stream_date TEXT,
	-- when it was streamed if known, otherwise when it was uploaded
	date TEXT NOT NULL,
	subtitle_filename TEXT NOT NULL,
	hash TEXT NOT NULL,
	transcript TEXT NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS transcripts USING fts5 (
	text,
	content = '',
	contentless_delete = 1,
	tokenize = "unicode61 remove_diacritics 2 tokenchars '$%'"
);

CREATE VIRTUAL TABLE IF NOT EXISTS terms USING fts5vocab (transcripts, row);

-- which videos are in the Vectorize index, and the seconds their segments start at
CREATE TABLE IF NOT EXISTS embedded (
	id TEXT PRIMARY KEY,
	hash TEXT NOT NULL,
	starts TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS searches (
	id INTEGER PRIMARY KEY,
	date TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ')),
	-- `words` or `vector`
	mode TEXT NOT NULL,
	query TEXT NOT NULL,
	-- JSON object, e.g. `{"kind":"stream","years":"2018-2020"}`
	filters TEXT NOT NULL,
	-- number of videos found, an upper limit if there's a wildcard in the query
	videos INTEGER NOT NULL,
	-- milliseconds, empty if the results were cached
	duration INTEGER
);
