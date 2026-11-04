import streamlit as st

from db import query_one, execute, next_id
from utils import hash_password
from queries import queries

# --------------------------------------------------------------------------
# Authentication
# --------------------------------------------------------------------------

# sign in/up currently located on sidebar. TODO: consider making it its own page (cleaner)
def sidebar_auth():
    st.sidebar.title("🏥 HealthNav")
    # retrieve cached user (no need to sign in / up)
    user = st.session_state.get("user")
    if user:
        st.sidebar.success(f"Signed in as {user['email']}")
        if st.sidebar.button("Sign out"):
            st.session_state.clear()
            st.rerun()
        return user
    # sign in (read existing user from health.user)
    signin_tab, signup_tab = st.sidebar.tabs(["Sign in", "Sign up"])
    with signin_tab.form("signin"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in"):
            row = query_one(
                queries["sign_in"],
                (email.strip(), hash_password(password)),
            )
            if row:
                st.session_state.user = row
                st.rerun()
            else:
                st.error("Invalid email or password.")
    # sign up new user (insert into health.user)
    with signup_tab.form("signup"):
        email = st.text_input("Email", key="su_email")
        password = st.text_input("Password", type="password", key="su_pw")
        confirm = st.text_input("Confirm password", type="password", key="su_pw2")
        if st.form_submit_button("Create account"):
            email = email.strip()
            # validate input, incl. second password input (confirmation), existing user check
            if not email or not password:
                st.error("Email and password are required.")
            elif password != confirm:
                st.error("Passwords do not match.")
            # only 1 email / account permitted
            # TODO needs a separate query, sign_in expects two args
            elif query_one(queries["sign_in"], (email,)):
                st.error("An account with that email already exists.")
            else:
                uid = next_id("user", "user_id")
                execute(
                    queries["sign_up"],
                    (uid, email, hash_password(password)),
                )
                st.session_state.user = {"user_id": uid, "email": email}
                st.rerun()
    return None