import os
import time
import pymysql
import streamlit as st

# --------------------------------------------------------------------------
# Utils
# --------------------------------------------------------------------------

# import query strings from queries.py file (edit + store in 1 place)
# - hospital info adv query to create facilities table (backend only) 
# queries -> a dict where key = query name, value = string w SQL
from queries import queries

# GCP utils
from db import database, query, query_one, execute, next_id

# misc utils
from utils import to_df, hash_password, fmt_ts, MINUTES_PER_VISIT, METERS_PER_MILE, FACILITY_TYPES, INSURANCE_OPTIONS

from auth import sidebar_auth

# --------------------------------------------------------------------------
# App starts here!
# --------------------------------------------------------------------------

st.set_page_config(page_title="HealthNav", page_icon="🏥", layout="wide")


# --------------------------------------------------------------------------
# Requests & recommendations
# --------------------------------------------------------------------------

def latest_request(user_id):
    return query_one(
        queries["user_latest_req"],
        (user_id,),
    )

def get_recommendations(request_id, limit):
    """
    Get Recommendation List advanced query 
    (combines Filter Facilities and Get Rec List from doc/DatabaseDesign.md)
    """

    return to_df(query(queries["filtered_rec_list"], (request_id, request_id, request_id, request_id, int(limit))))


def active_visit(user_id):
    return query_one(queries["user_active_visit"], (user_id,))


def start_visit(request_id, facility_id):
    now = time.time()
    with database() as conn, conn.cursor() as cur:
        cur.execute(queries["insert_allocation"], (request_id, facility_id, now))
        cur.execute(queries["insert_visit"], (cur.lastrowid, now))


def page_find_care(user):
    st.header("Find care")


    # TODO Uncomment when empty queries are implemented (see README)
    #if active_visit(user["user_id"]):
    #    st.info("You have an active visit. Finish or cancel it on the **My Visit** page before starting another.")

    # prev = latest_request(user["user_id"])
    # for k, v in dict(f_zip="", f_type="Hospital", f_ins=INSURANCE_OPTIONS[0], f_care="", f_dist=25.0).items():
    #     st.session_state.setdefault(k, v)
    # c1, c2 = st.columns([1, 5])
    # if c1.button("Reuse previous request", disabled=prev is None):
    #     st.session_state.update(
    #         f_zip=prev["zip_code"],
    #         f_type=prev["preferred_facility_type"] or FACILITY_TYPES[0],
    #         f_ins=prev["insurance_status"] or INSURANCE_OPTIONS[0],
    #         f_care=prev["required_care"] or "",
    #         f_dist=float(prev["max_distance"] or 25),
    #     )

    # if c2.button("Use defaults"):

    if st.button("Use defaults"): # TODO delete this when ^ uncommented
        st.session_state.update(f_type="Hospital", f_ins=INSURANCE_OPTIONS[0], f_care="", f_dist=25.0)

    with st.form("request_form"):
        a, b, c = st.columns(3)
        zip_code = a.text_input("ZIP code", max_chars=5, key="f_zip")
        ftype = b.selectbox("Preferred facility type", FACILITY_TYPES, key="f_type")
        insurance = c.selectbox("Insurance status", INSURANCE_OPTIONS, key="f_ins")
        care = a.text_input("Required care (e.g. urgent, pediatric, cancer)", key="f_care")
        max_dist = b.number_input("Max travel distance (miles)", 1.0, 500.0, step=5.0, key="f_dist")
        with st.expander("Coordinates"):
            o1, o2 = st.columns(2)
            lat_override = o1.number_input("Latitude", value=0.0, format="%.6f")
            lon_override = o2.number_input("Longitude", value=0.0, format="%.6f")
        submitted = st.form_submit_button("Search facilities", type="primary")

    if submitted:
        zip_code = zip_code.strip()
        if not (len(zip_code) == 5 and zip_code.isdigit()):
            st.error("Enter a valid 5-digit ZIP code.")
            return
        if lat_override or lon_override:
            coords = (lat_override, lon_override)
        else:
            st.error("Please input your coordinates")
            return
        rid = next_id("healthcare_request", "request_id")
        execute(
            queries["insert_request"],
            (rid, user["user_id"], max_dist, time.time(), zip_code, ftype, insurance,
             care.strip(), coords[0], coords[1]),
        )
        st.session_state.current_request = rid

    rid = st.session_state.get("current_request")
    if not rid:
        return
    req = query_one(queries["request_by_id"], (rid,))
    if not req:
        return

    st.subheader("Recommendations")
    limit = st.slider("Number of results", 1, 50, 10)
    recs = get_recommendations(rid, limit)
    if recs.empty:
        st.warning("No facilities found within your distance. Try increasing the max distance.")
        return

    recs["d"] = recs["d"].round(1)
    st.map(recs[["latitude", "longitude"]], size=200)
    st.dataframe(
        recs[["facility_name", "facility_type", "facility_subtype", "address",
              "d", "num_prefs_met", "est_wait_minutes"]],
        hide_index=True,
        column_config={
            "facility_name": "Facility",
            "facility_type": "Type",
            "facility_subtype": "Subtype",
            "d": "Distance (mi)",
            "num_prefs_met": "Prefs met",
            "address":"Address",
            "est_wait_minutes":"Est Wait Time (min)" # just 0 returned by rec list for now. get from wait time adv query
        },
    )

    labels = {
        row.id: f"{row.facility_name} — {row.d} mi, ~{int(row.est_wait_minutes)} min wait"
        for row in recs.itertuples()
    }
    choice = st.selectbox("Select a facility", list(labels), format_func=labels.get)
    sel = recs[recs["id"] == choice].iloc[0]
    # add to allocations here
    # add to visit log here ?

    if st.button("Confirm & Start Visit", type="primary", disabled=active_visit(user["user_id"]) is not None):
        start_visit(rid, int(choice))
        st.session_state.pop("current_request", None)
        st.success(f"Visit started at {sel['facility_name']}. See **My Visit**.")
        st.rerun()


# --------------------------------------------------------------------------
# Visit
# --------------------------------------------------------------------------

def feedback_form():
    """Shown right after a visit ends; allocation id is kept in session state
    since the visit is no longer active on the rerun."""
    alloc = st.session_state.get("feedback_alloc")
    st.success("Visit completed.")
    st.subheader("How was your visit?")
    with st.form("feedback"):
        rating = st.slider("Were the recommendations helpful? (1–5)", 1, 5, 4)
        comments = st.text_area("Why? (optional)", max_chars=500)
        c1, c2 = st.columns(2)
        submit = c1.form_submit_button("Submit feedback", type="primary")
        skip = c2.form_submit_button("Skip")
    if submit:
        execute(queries["insert_feedback"], (alloc, rating, time.time(), comments.strip()))
        st.session_state.pop("feedback_alloc")
        st.toast("Thanks for your feedback!")
        st.rerun()
    if skip:
        st.session_state.pop("feedback_alloc")
        st.rerun()


def page_my_visit(user):
    st.header("My visit")
    if st.session_state.get("feedback_alloc"):
        feedback_form()
        return
    visit = active_visit(user["user_id"])
    if not visit:
        st.info("No active visit. Start one from **Find care**.")
        return

    st.success("VISIT ACTIVE")
    st.subheader(visit["facility_name"] or f"Facility #{visit['facility_id']}")
    st.write(f"{visit['address'] or ''} {visit['zip_code'] or ''}")
    elapsed = int(time.time() - float(visit["start_timestamp"]))
    st.metric("Time elapsed", f"{elapsed // 60}:{elapsed % 60:02d}")
    st.caption(f"Started {fmt_ts(visit['start_timestamp'])}")

    c1, c2, c3 = st.columns(3)
    if c1.button("Refresh timer"):
        st.rerun()
    if c2.button("End visit", type="primary"):
        with database() as conn, conn.cursor() as cur:
            cur.execute(queries["complete_visit"], (time.time(), visit["visit_id"]))
            cur.execute(queries["set_allocation_status"], ("completed", visit["allocation_id"]))
        st.session_state.feedback_alloc = visit["allocation_id"]
        st.rerun()
    if c3.button("Cancel visit"):
        with database() as conn, conn.cursor() as cur:
            cur.execute(queries["delete_visit"], (visit["visit_id"],))
            cur.execute(queries["set_allocation_status"], ("cancelled", visit["allocation_id"]))
        st.rerun()

# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

if __name__ == "__main__":
    missing = [v for v in ("DB_USER",) if not os.environ.get(v)]
    if not os.environ.get("DB_HOST") and not os.environ.get("INSTANCE_CONNECTION_NAME"):
        missing.append("DB_HOST or INSTANCE_CONNECTION_NAME")
    if missing:
        st.error("Missing environment variables: " + ", ".join(missing))
        st.code(__doc__.split("\n\n", 1)[1], language="bash")
        st.stop()

    try:
        user = sidebar_auth()
    except pymysql.MySQLError as e:
        st.error(f"Could not connect to the database: {e}")
        st.stop()

    page = st.sidebar.radio("Navigate", ["Find care", "My visit"])
    if not user:
        st.title("Welcome to HealthNav")
        st.write("Sign in or create an account in the sidebar to find nearby care.")
    elif page == "Find care":
        page_find_care(user)
    else:
        page_my_visit(user)