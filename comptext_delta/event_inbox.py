"""Offline event inbox. No transport, commands, URLs or implicit actions."""
import hashlib
import hmac
import re
import sqlite3

from .contracts import ContractError, fields, key, load

KINDS = frozenset({
    "experiment.completed", "validation.failed", "checkpoint.created",
    "colab.status", "ci.completed", "runtime.available", "research.finding",
})
DOMAIN = b"comptext.delta.inbox.v1\0"
HEX = re.compile(r"[0-9a-f]{64}")
FIELDS = ("publisher", "key_id", "audience", "id", "kind", "issued",
          "expires", "artifact", "sha256")


def signature(secret, body):
    """HMAC of exact UTF-8 bytes, not of reparsed JSON."""
    if type(secret) is not bytes or len(secret) < 32:
        raise ValueError("secret must be at least 32 bytes")
    return hmac.digest(secret, DOMAIN + body, "sha256").hex()


def check_kind(value):
    if type(value) is not str or value not in KINDS:
        raise ContractError("unsupported event kind")


class Inbox:
    """Single local audience per database. Keys are injected, never persisted."""

    def __init__(self, path, audience, keys):
        self.audience = key(audience)
        self.keys = dict(keys)
        self.db = sqlite3.connect(path)
        try:
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS domain (
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1), audience TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS subscriptions (
                    id TEXT PRIMARY KEY NOT NULL, kind TEXT NOT NULL, enabled INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS events (
                    seq INTEGER PRIMARY KEY, publisher TEXT NOT NULL, id TEXT NOT NULL,
                    digest TEXT NOT NULL, kind TEXT NOT NULL, artifact TEXT NOT NULL,
                    sha256 TEXT NOT NULL, UNIQUE(publisher,id));
                CREATE TABLE IF NOT EXISTS deliveries (
                    seq INTEGER NOT NULL REFERENCES events(seq),
                    sub TEXT NOT NULL REFERENCES subscriptions(id),
                    PRIMARY KEY(seq,sub));
            """)
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO domain VALUES (1,?)", (self.audience,))
                if self.db.execute("SELECT audience FROM domain").fetchone()[0] != self.audience:
                    raise ContractError("database audience mismatch")
        except Exception:
            self.close()
            raise

    def close(self):
        self.db.close()

    def subscribe(self, subscriber, kind, *, enabled=True):
        """One exact kind per ID. Changes apply only to newly accepted events."""
        key(subscriber)
        check_kind(kind)
        with self.db:
            row = self.db.execute("SELECT kind FROM subscriptions WHERE id=?", (subscriber,)).fetchone()
            if row is not None and row != (kind,):
                raise ContractError("subscription kind is immutable")
            self.db.execute("""
                INSERT INTO subscriptions VALUES (?,?,?)
                ON CONFLICT(id) DO UPDATE SET enabled=excluded.enabled
            """, (subscriber, kind, int(bool(enabled))))

    def ingest(self, body, mac, *, now):
        if type(body) is not bytes or len(body) > 4096:
            raise ContractError("oversized or invalid envelope")
        event = load(body)
        fields(event, FIELDS)
        for field in ("publisher", "key_id", "audience", "id", "artifact"):
            key(event[field])
        check_kind(event["kind"])
        digest = event["sha256"]
        if type(digest) is not str or HEX.fullmatch(digest) is None:
            raise ContractError("invalid artifact digest")
        start, end = event["issued"], event["expires"]
        if any(type(x) is not int or not 0 <= x <= 2**53-1 for x in (start, end, now)):
            raise ContractError("invalid timestamp")
        if not (0 < end-start <= 300 and start <= now+10 and now < end):
            raise ContractError("invalid event window")
        secret = self.keys.get((event["publisher"], event["key_id"]))
        if (event["audience"] != self.audience or secret is None or
            type(mac) is not str or HEX.fullmatch(mac) is None or
            not hmac.compare_digest(signature(secret, body), mac)):
            raise ContractError("unauthenticated event")
        exact_digest = hashlib.sha256(body).hexdigest()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute(
                "SELECT seq,digest FROM events WHERE publisher=? AND id=?",
                (event["publisher"], event["id"]),
            ).fetchone()
            if row:
                if row[1] != exact_digest:
                    raise ContractError("conflicting duplicate")
                return row[0], False
            seq = self.db.execute("INSERT INTO events VALUES (NULL,?,?,?,?,?,?)",
                (event["publisher"], event["id"], exact_digest, event["kind"], event["artifact"], digest)
            ).lastrowid
            self.db.execute("""
                INSERT INTO deliveries SELECT ?,id FROM subscriptions WHERE enabled=1 AND kind=?
            """, (seq, event["kind"]))
            return seq, True

    def deliveries(self, subscriber):
        """For manual review only. No enqueue-on-read, execution, or delivery claim."""
        return self.db.execute("""
            SELECT seq,publisher,id,kind,artifact,sha256 FROM deliveries JOIN events USING(seq)
            WHERE sub=? ORDER BY seq LIMIT 100
        """, (key(subscriber),)).fetchall()
