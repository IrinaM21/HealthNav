import os
from contextlib import contextmanager

import pymysql
import streamlit as st
from google.cloud.sql.connector import Connector

from queries import queries

# --------------------------------------------------------------------------
# Database helpers
# --------------------------------------------------------------------------

@st.cache_resource
def get_cloudsql_connector():
    return Connector()


def _connect():
    database_name = os.environ.get("DB_NAME", "health")
    common = dict(
        user=os.environ["DB_USER"],
        password=os.environ.get("DB_PASSWORD", ""),
        database=database_name,
    )
    instance = os.environ.get("INSTANCE_CONNECTION_NAME")
    if instance:
        conn = get_cloudsql_connector().connect(instance, "pymysql", **common)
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
def database():
    conn = _connect()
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
        return cur.fetchall()

# get one row using the given sql query
def query_one(sql, params=None):
    rows = query(sql, params)
    return rows[0] if rows else None

# execute (insert only) query
def execute(sql, params=None):
    with database() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.lastrowid

def next_id(table, column):
    row = query(queries["next_id"])
    return int(row["nid"])