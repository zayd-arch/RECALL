import bcrypt
import psycopg
import streamlit as st

DB_DSN = "dbname=login user=zayd"


def _check_credentials(email: str, password: str) -> str:
    """Returns 'recall', 'register', or 'invalid'."""
    with psycopg.connect(DB_DSN) as conn:
        with conn.cursor() as curr:
            curr.execute(
                "SELECT passwordhash FROM auth WHERE email = %s",
                (email.strip(),),
            )
            row = curr.fetchone()

    if row is None:
        return "register"

    stored_hash = row[0]
    if isinstance(stored_hash, memoryview):
        stored_hash = stored_hash.tobytes()
    if isinstance(stored_hash, str):
        stored_hash = stored_hash.encode("utf-8")

    if bcrypt.checkpw(password.encode("utf-8"), stored_hash):
        return "recall"
    return "invalid"


def login_page():
    st.title("Login")
    email = st.text_input("email", key="email_auth")
    password = st.text_input("password", type="password", key="password_auth")

    if st.button("Log in", key="btn_login"):
        if not email or not password:
            st.error("Please enter both email and password.")
            return
        try:
            outcome = _check_credentials(email, password)
            if outcome == "recall":
                st.session_state.page = "recall"
                st.session_state.user_email = email.strip()
                st.rerun()
            elif outcome == "register":
                st.info("Account not found—redirecting to registration.")
                st.session_state.page = "register"
                st.rerun()
            else:
                st.error("Incorrect Password")
        except Exception as e:
            st.error(f"Database error: {e}")

    if st.button("Create an account", key="btn_go_register"):
        st.session_state.page = "register"
        st.rerun()
