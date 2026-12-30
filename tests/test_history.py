import sqlite3
import time
from contextlib import closing
from dataclasses import replace

from pironman5.history import HistoryStore
from pironman5.metrics import Sample


def _sample(ts, cpu=10.0, temp=40.0):
    return Sample(time=ts, cpu_percent=cpu, cpu_temperature=temp, memory_percent=30.0, disk_percent=5.0)


def _rows(path):
    with closing(sqlite3.connect(path)) as conn:
        return conn.execute("SELECT ts, cpu_percent FROM samples ORDER BY ts").fetchall()


def test_recent_samples_come_from_memory(tmp_path):
    store = HistoryStore(tmp_path / "h.db")
    now = time.time()
    for i in range(5):
        store.add(_sample(now - 4 + i, cpu=float(i)))
    samples = store.query(range_seconds=60)
    assert [s["cpu_percent"] for s in samples] == [0.0, 1.0, 2.0, 3.0, 4.0]
    store.close()


def test_one_averaged_row_per_minute_on_disk(tmp_path):
    store = HistoryStore(tmp_path / "h.db")
    start = time.time() // 60 * 60 - 180
    for i in range(180):
        store.add(_sample(start + i, cpu=float(i // 60)))
    assert [cpu for _, cpu in _rows(tmp_path / "h.db")] == [0.0, 1.0]
    store.close()
    assert [cpu for _, cpu in _rows(tmp_path / "h.db")] == [0.0, 1.0, 2.0]


def test_query_reads_disk_rows_after_restart(tmp_path):
    store = HistoryStore(tmp_path / "h.db")
    now = time.time()
    store.add(_sample(now - 10000))
    store.add(_sample(now - 300, cpu=50.0))
    store.close()
    store = HistoryStore(tmp_path / "h.db")
    store.add(_sample(now, cpu=70.0))
    assert [s["cpu_percent"] for s in store.query(range_seconds=3600)] == [50.0, 70.0]
    store.close()


def test_query_caps_points(tmp_path):
    store = HistoryStore(tmp_path / "h.db")
    now = time.time()
    for i in range(1000):
        store.add(_sample(now - 999 + i))
    assert len(store.query(range_seconds=3600, max_points=100)) <= 100
    store.close()


def test_retention_removes_old_rows(tmp_path):
    store = HistoryStore(tmp_path / "h.db")
    now = time.time()
    store.add(_sample(now - 3 * 86400))
    store.add(_sample(now - 120), retention_days=1)
    store.add(_sample(now), retention_days=1)
    assert len(_rows(tmp_path / "h.db")) == 1
    store.close()


def test_a_file_of_an_old_version_gets_the_new_columns(tmp_path):
    now = time.time()
    with closing(sqlite3.connect(tmp_path / "h.db")) as conn:
        names = "cpu_percent REAL, cpu_temperature REAL, memory_percent REAL, disk_percent REAL"
        conn.execute(f"CREATE TABLE samples (ts REAL NOT NULL PRIMARY KEY, {names})")
        conn.execute("INSERT INTO samples VALUES (?, 1, 2, 3, 4)", (now - 300,))
        conn.commit()
    store = HistoryStore(tmp_path / "h.db")
    store.add(replace(_sample(now), power_watts=3.0))
    old, new = store.query(range_seconds=3600)
    assert (old["cpu_percent"], old["power_watts"], old["undervoltage"]) == (1, None, None)
    assert new["power_watts"] == 3.0
    store.close()


def test_a_short_event_stays_visible_in_a_long_range(tmp_path):
    store = HistoryStore(tmp_path / "h.db")
    start = time.time() // 60 * 60 - 7200
    for i in range(180):
        store.add(replace(_sample(start + i), events=["undervoltage"] if i == 70 else []))
    store.close()
    store = HistoryStore(tmp_path / "h.db")
    hit = [s for s in store.query(range_seconds=30 * 86400) if s["undervoltage"]]
    assert len(hit) == 1 and not hit[0]["throttled"]
    store.close()


def test_missing_values_become_null(tmp_path):
    store = HistoryStore(tmp_path / "h.db")
    store.add(_sample(time.time(), cpu=5.0, temp=None))
    sample = store.query(range_seconds=60)[0]
    assert sample["cpu_percent"] == 5.0
    assert sample["cpu_temperature"] is None
    store.close()


def test_failed_write_does_not_stop_the_samples(tmp_path):
    store = HistoryStore(tmp_path / "h.db")
    now = time.time()
    store._conn.execute("PRAGMA query_only=1")
    store.add(_sample(now - 120, cpu=1.0))
    store.add(_sample(now - 60, cpu=2.0))
    store._conn.execute("PRAGMA query_only=0")
    store.add(_sample(now, cpu=3.0))
    assert [s["cpu_percent"] for s in store.query(range_seconds=600)] == [1.0, 2.0, 3.0]
    store.close()
    assert [cpu for _, cpu in _rows(tmp_path / "h.db")] == [2.0, 3.0]
