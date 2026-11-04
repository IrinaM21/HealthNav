import os
from contextlib import contextmanager

import pymysql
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


# connect to database health using user-input db username, password, instance connection name (optional)
# requires export DB_USER=... for at least USER, PASSWORD, HOST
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
        # return selected rows as a list of tuples
        return cur.fetchall()

# get one row using the given sql query
def query_one(sql, params=None):
    rows = query(sql, params)
    return rows[0] if rows else None

# execute (insert only) query, return record #
def execute(sql, params=None):
    with database() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.lastrowid

# TODO update when implemented
def next_id(table, column):
    row = query(queries["next_id"])
    return int(row["nid"])