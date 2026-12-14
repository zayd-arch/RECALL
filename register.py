import bcrypt
import psycopg
import streamlit as st
from db import get_conn


def register_page():
    st.title("Register")
    email = st.text_input("email", max_chars=50, key="email_log2")
    mdp = st.text_input("password", type="password", key="paswd_log")

    if st.button("Submit", key="button_reg"):
        clean_email = email.strip()
        if not clean_email or not mdp:
            st.error("Enter a valid email and password.")
            return

        passwordhash = bcrypt.hashpw(mdp.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

        try:
            with get_conn() as conn:
                with conn.cursor() as curr:
                    curr.execute(
                        "INSERT INTO auth (email, passwordhash) VALUES (%s, %s) RETURNING id",
                        (clean_email, passwordhash),
                    )
                    new_user_id = curr.fetchone()[0]
        except psycopg.errors.UniqueViolation:
            st.error("That email is already registered. Try logging in.")
            return
        except Exception:
            st.error("Something went wrong, please try again.")
            return

        st.session_state["user_id"] = new_user_id
        st.session_state["user_email"] = clean_email
        st.session_state.page = "recall"
        st.rerun()

    if st.button("Back to login", key="btn_back_login"):
        st.session_state.page = "login"
        st.rerun()
