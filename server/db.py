import json
import sqlite3
import threading
from datetime import datetime, timedelta

SCHEMA = """
create table if not exists meals(
  id text primary key, created text not null, day text not null, stage text not null, error text, job_id text,
  result_json text, original_json text, kcal real, protein_g real, carb_g real, fat_g real, mass_g real);
create table if not exists items(
  meal_id text not null references meals(id) on delete cascade, item_id integer, name text,
  mass_g real, kcal real, protein_g real, carb_g real, fat_g real);
"""
TOTALS = ("kcal", "protein_g", "carb_g", "fat_g", "mass_g")


class DB:
    """One shared connection behind a lock (server thread + one worker thread)."""

    def __init__(self, path):
        self.c = sqlite3.connect(path, check_same_thread=False)
        self.c.row_factory = sqlite3.Row
        self.c.execute("pragma foreign_keys=on")
        self.c.executescript(SCHEMA)
        self.lock = threading.Lock()

    def q(self, sql, *args, write=False):
        with self.lock:
            rows = self.c.execute(sql, args).fetchall()
            if write:
                self.c.commit()
            return rows

    def add_meal(self, mid):
        now = datetime.now()
        self.q("insert into meals(id, created, day, stage) values(?,?,?, 'uploaded')",
               mid, now.isoformat(timespec="seconds"), now.date().isoformat(), write=True)

    def update(self, mid, **kw):
        self.q(f"update meals set {', '.join(k + '=?' for k in kw)} where id=?", *kw.values(), mid, write=True)

    def get(self, mid):
        r = self.q("select * from meals where id=?", mid)
        return r[0] if r else None

    def set_result(self, mid, result: dict):
        """Store the whole result plus extracted totals and item rows (a recompute replaces them)."""
        t = result.get("totals") or {}
        with self.lock:
            try:
                self.c.execute("update meals set result_json=?, kcal=?, protein_g=?, carb_g=?, fat_g=?, mass_g=? where id=?",
                               (json.dumps(result), *(t.get(k) for k in TOTALS), mid))
                self.c.execute("delete from items where meal_id=?", (mid,))
                self.c.executemany("insert into items values(?,?,?,?,?,?,?,?)",
                                   [(mid, i["id"], i["name"], i.get("mass_g"), i.get("kcal"), i.get("protein_g"), i.get("carb_g"),
                                     i.get("fat_g")) for i in result["items"]])
                self.c.commit()
            except Exception:
                self.c.rollback()
                raise

    def dashboard(self, days):
        since = (datetime.now().date() - timedelta(days=days - 1)).isoformat()
        rows = self.q("select day as date, sum(coalesce(kcal,0)) kcal, sum(coalesce(protein_g,0)) protein_g, "
                      "sum(coalesce(carb_g,0)) carb_g, sum(coalesce(fat_g,0)) fat_g, count(*) meals "
                      "from meals where stage='done' and day>=? group by day order by day", since)
        return [dict(r) for r in rows]
