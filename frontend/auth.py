import streamlit as st

from db import query_one, execute, next_id
from utils import hash_password

# --------------------------------------------------------------------------
# Authentication
# --------------------------------------------------------------------------

def sidebar_auth():
    st.sidebar.title("🏥 HealthNav")
    user = st.session_state.get("user")
    if user:
        st.sidebar.success(f"Signed in as {user['email']}")
        if st.sidebar.button("Sign out"):
            st.session_state.clear()
            st.rerun()
        return user

    signin_tab, signup_tab = st.sidebar.tabs(["Sign in", "Sign up"])
    with signin_tab.form("signin"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in"):
            row = query_one(
                "SELECT user_id, email FROM user WHERE email = %s AND password_hash = %s",
                (email.strip(), hash_password(password)),
            )
            if row:
                st.session_state.user = row
                st.rerun()
            else:
                st.error("Invalid email or password.")

    with signup_tab.form("signup"):
        email = st.text_input("Email", key="su_email")
        password = st.text_input("Password", type="password", key="su_pw")
        confirm = st.text_input("Confirm password", type="password", key="su_pw2")
        if st.form_submit_button("Create account"):
            email = email.strip()
            if not email or not password:
                st.error("Email and password are required.")
            elif password != confirm:
                st.error("Passwords do not match.")
            elif query_one("SELECT 1 FROM user WHERE email = %s", (email,)):
                st.error("An account with that email already exists.")
            else:
                uid = next_id("user", "user_id")
                execute(
                    "INSERT INTO user (user_id, email, password_hash) VALUES (%s, %s, %s)",
                    (uid, email, hash_password(password)),
                )
                st.session_state.user = {"user_id": uid, "email": email}
                st.rerun()
    return None