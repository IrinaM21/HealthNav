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
from db import query, query_one, execute, next_id, transaction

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

# get the one (and only one - user cannot be in 2 places @ once) active visit for the user
def active_visit(user_id):
    return query_one(queries["user_active_visit"], (user_id))

# once the facility is selected from the rec list by user, create an allocation with that facility,
# then start the visit (create a new visit log).
# safe concurrent booking transaction (Stage 4.2, see queries["safe_booking"]): only books if the
# user has no active visit and the facility's est. wait is under the limit.
# returns the transaction's final row: booked (1 if the allocation + visit were created, else 0),
# active (user's active visit count), wait (facility's est. wait, minutes)
# concurrent bookings: under SERIALIZABLE, MySQL may roll back one of two overlapping bookings
# (deadlock 1213, or lock wait timeout 1205). nothing is written for the rolled-back one, so we
# retry once - the retry sees the other booking's committed visit (e.g. updated wait time).
# returns None if it still conflicts after the retry.
LOCK_CONFLICT_ERRORS = (1213, 1205)

def start_visit(request_id, facility_id):
    for attempt in range(2):
        now = time.time()
        try:
            return transaction(queries["safe_booking"], (request_id, facility_id, request_id, facility_id, now, now))
        except pymysql.err.OperationalError as e:
            # only handle lock conflicts; anything else is a real error
            if e.args[0] not in LOCK_CONFLICT_ERRORS:
                raise
    return None


# helper function for find care page: user inputs preferences + location (healthcare request),
# using those recommended facility list is generated + displayed. finally, user selects a facility
# from the list + the visit starts
def page_find_care(user):
    st.header("Find care")

    # start a new active visit if there is not an ongoing one
    visit = active_visit(user["user_id"])
    if visit:
        st.info("You have an active visit. Finish or cancel it on the **My Visit** page before starting another.")

    else:
        if st.button("Use defaults"):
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
            # new search: drop the previous request's rec list, so it isn't shown again
            # if this search fails validation (e.g. invalid zip)
            st.session_state.pop("current_request", None)
            st.session_state.pop("recs", None)

            # validate zip code
            zip_code = zip_code.strip()

            if not (len(zip_code) == 5 and zip_code.isdigit()):
                st.error("Enter a valid 5-digit ZIP code.")
                return

            # handled by stored procedure in GCP (req for Stage 4.2) 
            # if not query_one(queries["validate_zip"], (zip_code,)):
            #     st.error("ZIP code not found. Please enter a supported ZIP code.")
            #     return

            # validate coordinates - both must be input for distance calculations to work
            # (0 is treated as "not entered"; lat/long 0 is never in the US)
            if lat_override and lon_override:
                coords = (lat_override, lon_override)
            else:
                st.error("Please input both your latitude and longitude")
                return
                
            rid = next_id("healthcare_request")
            requested_at = time.time()
            # stored procedure: validates zip, inserts the request, returns the rec list
            # (or a single row with an error message, e.g. invalid zip code)
            rec_rows = query(
                queries["request_and_recommend"],
                (rid,user["user_id"],max_dist, zip_code, ftype, insurance, care.strip(),coords[0], coords[1], requested_at,),)

            if rec_rows and "message" in rec_rows[0]:
                st.error(rec_rows[0]["message"])
                return

            st.session_state.current_request = rid
            # keep the procedure's rec list across reruns (e.g. when the slider changes)
            st.session_state.recs = rec_rows

        # make sure the current request exists (required to generate recommendations)
        rid = st.session_state.get("current_request")
        if not rid:
            return
        req = query_one(queries["request_by_id"], (rid,))
        if not req:
            return

        st.subheader("Recommendations")
        limit = st.slider("Number of results", 1, 50, 10)
        # rec list returned by the stored procedure on form submit (kept in session state)
        # (includes each facility's active visits + est wait time)
        recs = to_df(st.session_state.get("recs", [])).head(limit)

        if recs.empty:
            st.warning("No facilities found within your distance. Try increasing the max distance.")
            return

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
            row.id: f"{row.facility_name} — {row.distance_miles} mi, ~{int(row.est_wait_minutes)} min wait"
            for row in recs.itertuples()
        }

        choice = st.selectbox("Select a facility", list(labels), format_func=labels.get)
        sel = recs[recs["id"] == choice].iloc[0]

        if st.button(
            "Confirm & Start Visit",
            type="primary",
            disabled=bool(visit)
        ):
            # the transaction decides whether to book (booked); active + wait say why it didn't
            booking = start_visit(rid, int(choice))
            if booking is None:
                st.error("Someone else was booking at the same time. Please try again.")
            elif booking["booked"]:
                st.session_state.pop("current_request", None)
                st.session_state.pop("recs", None)
                st.success(f"Visit started at {sel['facility_name']}, ~{booking['wait']} min wait. See **My Visit**.")
                st.rerun()
            elif booking["active"]:
                st.error("You already have an active visit. Finish or cancel it on the **My Visit** page first.")
            else:
                st.error(f"The wait at {sel['facility_name']} is now ~{booking['wait']} min. Please pick another facility.")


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
    # (allocation status is set to 'completed' by the AllocateTrig trigger in GCP)
    if c2.button("End visit", type="primary"):
        execute(queries["complete_visit"], (time.time(), visit["visit_id"]))
        st.session_state.feedback_alloc = visit["allocation_id"]
        st.rerun()
    # cancel incomplete visit: delete the visit, then mark its allocation cancelled
    if c3.button("Cancel visit"):
        execute(queries["delete_visit"], (visit["visit_id"],))
        execute(queries["set_allocation_status"], ("cancelled", visit["allocation_id"]))
        st.rerun()

# --------------------------------------------------------------------------
# Visit history - helpers
# --------------------------------------------------------------------------

# keyword search over the user's previous visits (facility, address, feedback, etc. - see
# queries["visit_history"]). a blank keyword lists every previous visit.
def page_visit_history(user):
    st.header("Visit history")

    # visit_history query not written yet -> don't run an empty query
    if not queries["visit_history"].strip():
        st.warning("Visit history search isn't available yet.")
        return

    keyword = st.text_input(
        "Search your visits",
        placeholder="e.g. facility name, type, address, or feedback comments",
    ).strip()

    # keyword search runs in the db (queries["visit_history"])
    # params: user_id, then the keyword once per %s in the OR'd search conditions (10)
    rows = query(queries["visit_history"], (user["user_id"],) + (keyword,) * 10)

    if not rows:
        st.info(f"No visits match \"{keyword}\"." if keyword else "No previous visits yet. Start one from **Find care**.")
        return

    # timestamps are stored as decimal epoch seconds -> readable dates
    # (end_timestamp is NULL for an active visit; fmt_ts returns "" for it)
    for row in rows:
        row["start_timestamp"] = fmt_ts(row["start_timestamp"])
        row["end_timestamp"] = fmt_ts(row["end_timestamp"])
    history = to_df(rows)

    st.caption(f"{len(history)} visit(s)")
    st.dataframe(
        history[["facility_name", "facility_type", "address", "start_timestamp",
                 "end_timestamp", "status", "ratings", "comments"]],
        hide_index=True,
        column_config={
            "facility_name": "Facility",
            "facility_type": "Type",
            "address": "Address",
            "start_timestamp": "Started",
            "end_timestamp": "Ended",
            "status": "Status",
            "ratings": "Rating",
            "comments": "Feedback",
        },
    )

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
    page = st.sidebar.radio("Navigate", ["Find care", "My visit", "Visit history"])
    # if user info is not cached, prompt to sign in or up
    if not user:
        st.title("Welcome to HealthNav")
        st.write("Sign in or create an account in the sidebar to find nearby care.")
    # navigate to find care page if signed in/up
    elif page == "Find care":
        page_find_care(user)
    # display current visit
    elif page == "My visit":
        page_my_visit(user)
    # search previous visits
    else:
        page_visit_history(user)
