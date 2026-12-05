import os
import time
from contextlib import contextmanager

import pymysql
# for executing the whole transaction in queries.py (in one go)
from pymysql.constants import CLIENT
import streamlit as st
from google.cloud.sql.connector import Connector

from queries import queries

# --------------------------------------------------------------------------
# Database helpers - connect + interface with GCP DB (health)
# --------------------------------------------------------------------------

# get gcloud Connector (for gcp)
@st.cache_resource
def get_cloudsql_connector():
    return Connector()


# app's current UTC offset as MySQL expects it (e.g. CST -> '-06:00')
# timestamps are stored as unix epoch seconds; fmt_ts displays them in the app's local time, so
# the db session uses the same offset -> FROM_UNIXTIME (visit history search) matches the display.
# note: offset is read at connect time, so times from before a DST switch are 1 hr off
def _utc_offset():
    secs = time.localtime().tm_gmtoff
    sign = "+" if secs >= 0 else "-"
    hours, mins = divmod(abs(secs) // 60, 60)
    return f"{sign}{hours:02d}:{mins:02d}"


# connect to database health using user-input db username, password, instance connection name (optional)
# requires export DB_USER=... for at least USER, PASSWORD, HOST
def _connect(multi_statements=False):
    database_name = os.environ.get("DB_NAME", "health")

    # user, password, database_name needed whether
    common = {
        "user": os.environ["DB_USER"],
        "password": os.environ.get("DB_PASSWORD", ""),
        "database": database_name,
        "client_flag": CLIENT.MULTI_STATEMENTS if multi_statements else 0,
        # match the db session time zone to the app's (see _utc_offset)
        "init_command": f"SET time_zone = '{_utc_offset()}'",
    }

    instance = os.environ.get("INSTANCE_CONNECTION_NAME") # gcp db id (from console)
    
    # we always use this for now (does not need you to expose IP)
    if instance:
        conn = get_cloudsql_connector().connect(instance, "pymysql", **common)
        # obj to interact with the db. returns query results as dict
        conn.cursorclass = pymysql.cursors.DictCursor
        return conn
    

    return pymysql.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", 3306)),
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=10,
        **common,
    )


@contextmanager
def database(multi_statements=False):
    conn = _connect(multi_statements)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

# execute the given sql query
def query(sql, params=None):
    with database() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        # return selected rows as a list of tuples
        return cur.fetchall()

# get one row or val using the given sql query
def query_one(sql, params=None):
    rows = query(sql, params)
    try: # if multiple rows (forgot to LIMIT)
        return rows[0]
    except: # one val returned
        return rows

# execute (insert only) query, return record #
def execute(sql, params=None):
    with database() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.lastrowid
    return None

# for running transaction in queries.py (queries["safe_booking"])
# rolls back if any statement fails (see database())
# returns one row from the last statement
def transaction(sql, params=None):
    rows = ()
    with database(multi_statements=True) as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        # step through each statement's result; errors in later statements are raised here
        while True:
            if cur.description: # statement returned rows (SELECT)
                rows = cur.fetchall()
            if not cur.nextset():
                break
    try: # if multiple rows (forgot to LIMIT)
        return rows[0]
    except: # no rows returned
        return rows

# find the next id (for adding new users or healthcare requests)
def next_id(table):
    if table == 'user':
        # query returns dict where attribute is COUNT(col_name)+1, val is what we want
        id_count_dict = query_one(queries["next_id_user"]) 
    else:
        id_count_dict = query_one(queries["next_id_req"])
    return int(list(id_count_dict.values())[0]) # TODO opt - lazy fix to ^