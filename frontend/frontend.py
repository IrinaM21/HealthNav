import os
import time
import pymysql
import streamlit as st

# --------------------------------------------------------------------------
# import helpers
# --------------------------------------------------------------------------

# import query strings from queries.py file (edit + store in 1 place)
# - hospital info adv query to create facilities table (backend only) 
# queries -> a dict where key = query name, value = string w SQL
from queries import queries

# GCP + queries
from db import database, query, query_one, execute, next_id

# misc
from utils import to_df, hash_password, fmt_ts, MINUTES_PER_VISIT, METERS_PER_MILE, FACILITY_TYPES, INSURANCE_OPTIONS

# auth
from auth import sidebar_auth

# --------------------------------------------------------------------------
# Requests & recommendations - helpers
# --------------------------------------------------------------------------

# get the user's latest request (for use in recommendations, allocations)
def latest_request(user_id):
    return query_one(queries["user_latest_req"], (user_id,))

# get limit # (from select box) of recommended facilities, per user-input healthcare request
# sorted by descending # preferences (facility type, max distance, required care), distance:
# facility id, name, type, subtype, address, latitude, longitude, and distance
def get_recommendations(request_id, limit):
    """
    Get Recommendation List advanced query 
    (combines Filter Facilities and Get Rec List from doc/DatabaseDesign.md)
    """
    return to_df(query(queries["filtered_rec_list"], (request_id, request_id, request_id, request_id, int(limit))))


def get_wait_times(request_id, limit):
    return to_df(query(queries["wait_times"],(request_id, request_id, request_id, request_id, int(limit))))

# get the one (and only one - user cannot be in 2 places @ once) active visit for the user
def active_visit(user_id):
    return query_one(queries["user_active_visit"], (user_id,))

# once the facility is selected from the rec list by user, create an allocation with that facility,
# then start the visit (create a new visit log)
def start_visit(request_id, facility_id):
    now = time.time()
    with database() as conn, conn.cursor() as cur:
        cur.execute(queries["insert_allocation"], (request_id, facility_id, now))
        cur.execute(queries["insert_visit"], (cur.lastrowid, now))


# helper function for find care page: user inputs preferences + location (healthcare request),
# using those recommended facility list is generated + displayed. finally, user selects a facility
# from the list + the visit starts
def page_find_care(user):
    st.header("Find care")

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

    # TODO: consider deleting this. streamlit lets us autofill with default values and/or previous
    # if they exist, so this is more work than necessary for the user
    if st.button("Use defaults"): # TODO delete this when ^ uncommented
        st.session_state.update(f_type="Hospital", f_ins=INSURANCE_OPTIONS[0], f_care="", f_dist=25.0)

    # healthcare request form
    with st.form("request_form"):
        a, b, c = st.columns(3)
        zip_code = a.text_input("ZIP code", max_chars=5, key="f_zip")
        ftype = b.selectbox("Preferred facility type", FACILITY_TYPES, key="f_type")
        # for now, only active + inactive until we add more detailed insurance data to our database
        insurance = c.selectbox("Insurance status", INSURANCE_OPTIONS, key="f_ins")
        care = a.text_input("Required care (e.g. urgent, pediatric, cancer)", key="f_care")
        max_dist = b.number_input("Max travel distance (miles)", 1.0, 500.0, step=5.0, key="f_dist")
        # for now, user inputs their coordinates. TODO get user's location i.e. from IP address, autofill
        # and/or - autofill based on zip code OR make a new home address user attribute
        # (getting current location is optimal for certain types of care e.g. urgent, but for non-urgent
        # care requests, it's faster + more accurate to stick to home address)
        with st.expander("Coordinates"):
            o1, o2 = st.columns(2)
            lat_override = o1.number_input("Latitude", value=0.0, format="%.6f")
            lon_override = o2.number_input("Longitude", value=0.0, format="%.6f")
        submitted = st.form_submit_button("Search facilities", type="primary")

    if submitted:
        # validate zip code
        zip_code = zip_code.strip()

        if not (len(zip_code) == 5 and zip_code.isdigit()):
            st.error("Enter a valid 5-digit ZIP code.")
            return

        if not query_one(queries["validate_zip"], (zip_code,)):
            st.error("ZIP code not found. Please enter a supported ZIP code.")
            return
        # validate coordinates - they must be input for distance calculations to work
        if lat_override or lon_override:
            coords = (lat_override, lon_override)
        else:
            st.error("Please input your coordinates")
            return
        # save new request's id for easy use later (i.e. for allocations)
        rid = next_id("healthcare_request")
        # TODO implement healthcare_request INSERT
        execute(
            queries["insert_request"],
            (rid, user["user_id"], max_dist, time.time(), zip_code, ftype, insurance,
             care.strip(), coords[0], coords[1]),
        )
        st.session_state.current_request = rid

    # make sure the current request exists (required to generate recommendations)
    rid = st.session_state.get("current_request")
    if not rid:
        return
    req = query_one(queries["request_by_id"], (rid,))
    if not req:
        return

    st.subheader("Recommendations")
    limit = st.slider("Number of results", 1, 50, 10)
    recs = get_recommendations(rid, limit)
    waits = get_wait_times(rid, limit)

    if recs.empty:
        st.warning("No facilities found within your distance. Try increasing the max distance.")
        return

    # Merge wait-time information using facility ID
    recs = recs.merge(
        waits[["id", "active_visits", "est_wait_minutes"]],
        on="id",
        how="left"
    )

    recs["active_visits"] = recs["active_visits"].fillna(0).astype(int)
    recs["est_wait_minutes"] = recs["est_wait_minutes"].fillna(0).astype(int)
    recs["distance_miles"] = recs["d"].round(1)

    # streamlit visualization of recommended facilities' locations on map
    st.map(recs[["latitude", "longitude"]], size=200)
    st.dataframe(
        recs[["facility_name", "facility_type", "facility_subtype", "address",
            "distance_miles", "active_visits", "num_prefs_met", "est_wait_minutes"]],
        hide_index=True,
        column_config={
            "facility_name": "Facility",
            "facility_type": "Type",
            "facility_subtype": "Subtype",
            "distance_miles": "Distance (mi)",
            "active_visits": "Active Visits",
            "num_prefs_met": "Prefs met",
            "address": "Address",
            "est_wait_minutes": "Est Wait Time (min)"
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

    # start a new active visit if there is not an ongoing one
    visit = active_visit(user["user_id"])

    if visit:
        st.info(
            "You already have an active visit. "
            "End or cancel it on the My Visit page first."
        )

    if st.button(
        "Confirm & Start Visit",
        type="primary",
        disabled=bool(visit)
    ):
        start_visit(rid, int(choice))
        st.session_state.pop("current_request", None)
        st.success(f"Visit started at {sel['facility_name']}. See **My Visit**.")
        st.rerun()


# --------------------------------------------------------------------------
# Visit - helpers
# --------------------------------------------------------------------------

# feedback form - when a visit ends, rate the recommendations 1-5, option
# to write details in text box. stored in feedback relation.
# TODO: feedback INSERT query, double check: health.feedback(comments) constraints / char limit
# then update below acc (validation)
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

# TODO: integrate visit log, feedback queries (see README)
def page_my_visit(user):
    st.header("My visit")
    # if there is an allocation corresponding to completed visit,
    # display the feedbacak form
    if st.session_state.get("feedback_alloc"):
        feedback_form()
        return
    
    visit = active_visit(user["user_id"])
    
    # handles no currently active visit
    if not visit:
        st.info("No active visit. Start one from **Find care**.")
        return

    # display for currently active visit:
    st.success("VISIT ACTIVE")
    # TODO: double check facility_id points to PK facility.id, rather than facility_id
    # (overlaps between facility_types)
    st.subheader(visit["facility_name"] or f"Facility #{visit['facility_id']}")
    st.write(f"{visit['address'] or ''} {visit['zip_code'] or ''}")
    elapsed = int(time.time() - float(visit["start_timestamp"]))
    st.metric("Time elapsed", f"{elapsed // 60}:{elapsed % 60:02d}")
    st.caption(f"Started {fmt_ts(visit['start_timestamp'])}")

    c1, c2, c3 = st.columns(3)
    # TODO: auto refresh timer, so the user doesn't have to click the button?
    # tradeoff: could slow down page. user probably will focus on visit, not be on
    # visit page long enough to refresh it frequently.
    if c1.button("Refresh timer"):
        st.rerun()
    # end completed visit
    if c2.button("End visit", type="primary"):
        with database() as conn, conn.cursor() as cur:
            cur.execute(queries["complete_visit"], (time.time(), visit["visit_id"]))
            cur.execute(queries["set_allocation_status"], ("completed", visit["allocation_id"]))
        st.session_state.feedback_alloc = visit["allocation_id"]
        st.rerun()
    # cancel incomplete visit
    if c3.button("Cancel visit"):
        with database() as conn, conn.cursor() as cur:
            cur.execute(queries["delete_visit"], (visit["visit_id"],))
            cur.execute(queries["set_allocation_status"], ("cancelled", visit["allocation_id"]))
        st.rerun()

# --------------------------------------------------------------------------
# App starts here!
# --------------------------------------------------------------------------

if __name__ == "__main__":
    st.set_page_config(page_title="HealthNav", page_icon="🏥", layout="wide")
    # check for valid user, host, instance connection name (connecting to GCP)
    missing = [v for v in ("DB_USER",) if not os.environ.get(v)]
    if not os.environ.get("DB_HOST") and not os.environ.get("INSTANCE_CONNECTION_NAME"):
        missing.append("DB_HOST or INSTANCE_CONNECTION_NAME")
    if missing:
        st.error("Missing environment variables: " + ", ".join(missing))
        st.code(__doc__.split("\n\n", 1)[1], language="bash")
        st.stop()
    # attempt to connect
    try:
        user = sidebar_auth()
    except pymysql.MySQLError as e:
        st.error(f"Could not connect to the database: {e}")
        st.stop()
    # navigation
    page = st.sidebar.radio("Navigate", ["Find care", "My visit"])
    # if user info is not cached, prompt to sign in or up
    if not user:
        st.title("Welcome to HealthNav")
        st.write("Sign in or create an account in the sidebar to find nearby care.")
    # navigate to find care page if signed in/up
    elif page == "Find care":
        page_find_care(user)
    # display current visit
    else:
        page_my_visit(user)