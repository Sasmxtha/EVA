import sqlite3
from contextlib import closing
from utils.paths import DATA

def query(sql,args=()):
    with closing(sqlite3.connect(DATA/"history.sqlite")) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS history(stamp DEFAULT CURRENT_TIMESTAMP,command,intent,result,error)")
        return db.execute(sql,args).fetchall()
