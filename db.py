#!/usr/bin/env python3
import os
import streamlit as st
import psycopg

def get_conn():
    try:
        url=st.secrets["DATABASE_URL"]
    except Exception:
        url=os.getenv("DATABASE_URL","postgresql://localhost/login")
    return psycopg.connect(url)
