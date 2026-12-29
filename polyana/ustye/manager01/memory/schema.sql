PRAGMA foreign_keys=ON;
PRAGMA user_version=1;
CREATE TABLE threads(
    alias INTEGER PRIMARY KEY, source TEXT NOT NULL, host TEXT NOT NULL,
    uuid TEXT NOT NULL, title TEXT NOT NULL, role TEXT NOT NULL, root TEXT NOT NULL,
    section TEXT, archived INTEGER NOT NULL, registered INTEGER NOT NULL,
    updated INTEGER, revision TEXT, checked TEXT, error TEXT,
    UNIQUE(source,host,uuid));
CREATE TABLE observations(
    seq INTEGER PRIMARY KEY, t INTEGER REFERENCES threads, at TEXT NOT NULL,
    what TEXT NOT NULL, value TEXT NOT NULL);
CREATE TABLE turns(
    t INTEGER REFERENCES threads, n INTEGER, uid TEXT NOT NULL,
    started INTEGER, ended INTEGER, state TEXT NOT NULL,
    seen TEXT NOT NULL, read_at TEXT, reviewed TEXT, receipt TEXT, digest TEXT,
    gap TEXT, PRIMARY KEY(t,n), UNIQUE(t,uid),
    CHECK(reviewed IS NULL OR read_at IS NOT NULL));
-- Payloads are never stored. Each item retains a locator, timestamp and digest.
CREATE TABLE items(
    t INTEGER, n INTEGER, k INTEGER, uid TEXT NOT NULL,
    role TEXT NOT NULL, moment INTEGER, size INTEGER, digest TEXT NOT NULL,
    flags TEXT NOT NULL, PRIMARY KEY(t,n,k), FOREIGN KEY(t,n) REFERENCES turns);
CREATE TABLE reads(
    id INTEGER PRIMARY KEY, t INTEGER REFERENCES threads, n INTEGER, at TEXT,
    pages INTEGER, items INTEGER, chars INTEGER, bytes INTEGER, again INTEGER, outcome TEXT);
CREATE TABLE branches(
    name TEXT PRIMARY KEY, tip TEXT, inspected TEXT, warning TEXT);
CREATE TABLE docs(
    id INTEGER PRIMARY KEY, branch TEXT, rev TEXT, path TEXT, blob TEXT,
    active INTEGER, inspected TEXT, UNIQUE(branch,rev,path));
CREATE TABLE sections(
    id INTEGER PRIMARY KEY, doc INTEGER REFERENCES docs, line INTEGER,
    until INTEGER, heading TEXT, UNIQUE(doc,line));
CREATE VIRTUAL TABLE paragraphs USING fts5(title, body, tokenize='unicode61');
CREATE TABLE changes(
    id INTEGER PRIMARY KEY, at TEXT NOT NULL, stamp TEXT UNIQUE, payload TEXT NOT NULL);
CREATE TABLE domains(
    id TEXT PRIMARY KEY, name TEXT NOT NULL, goal TEXT NOT NULL, aliases TEXT NOT NULL);
CREATE TABLE facts(
    id TEXT PRIMARY KEY, domain TEXT REFERENCES domains, subject TEXT NOT NULL,
    rev INTEGER NOT NULL, kind TEXT NOT NULL, status TEXT NOT NULL, scope TEXT NOT NULL,
    title TEXT NOT NULL, why TEXT, follow TEXT, at TEXT NOT NULL, level TEXT NOT NULL,
    version TEXT, owner INTEGER REFERENCES threads, other INTEGER REFERENCES threads,
    extra TEXT NOT NULL, change INTEGER REFERENCES changes,
    UNIQUE(subject,rev));
CREATE TABLE evidence(
    fact TEXT REFERENCES facts, src TEXT NOT NULL, role TEXT NOT NULL, moment TEXT,
    PRIMARY KEY (fact,src));
CREATE TABLE links(
    fact TEXT REFERENCES facts, relation TEXT NOT NULL, target TEXT REFERENCES facts,
    PRIMARY KEY(fact,relation,target), CHECK(fact<>target));
CREATE TABLE reviews(
    t INTEGER, n INTEGER, change INTEGER REFERENCES changes,
    PRIMARY KEY(t,n), FOREIGN KEY(t,n) REFERENCES turns);
CREATE VIRTUAL TABLE words USING fts5(label, body, scope, tokenize='unicode61');
CREATE INDEX backrefs ON links(target);
CREATE INDEX proofs ON evidence(src);
CREATE INDEX doc_version ON docs(branch,path,active);
CREATE INDEX topic ON facts(domain,subject);
CREATE INDEX progress ON turns(t,reviewed,read_at);
CREATE VIEW current_facts AS SELECT f.* FROM facts f WHERE NOT EXISTS(
  SELECT 1 FROM links l WHERE l.target=f.id AND l.relation IN ('замена','отмена','переход','уточнение'));
