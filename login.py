#!/usr/bin/env python3

import streamlit as st
import bcrypt
import psycopg
import app as main

st.title("Login")
email=st.text_input("email",max_chars=20,key='email_log')
mdp=st.text_input("password",type='password',key='paswd_log')

#hashing

pswd_bytes=mdp.encode('utf-8')
salt=bcrypt.gensalt()
passwordhash=bcrypt.hashpw(pswd_bytes,salt)
passwordhash = passwordhash.decode('utf-8')
#db connection
def storing():
    with psycopg.connect('dbname=login user=zayd') as conn:
            with conn.cursor() as curr:
                if not email or not passwordhash:
                    st.error("Please enter a valid email and password")
                curr.execute(
                    '''
                    INSERT INTO auth (email ,passwordhash) VALUES(%s,%s)
                    ''',
                    (email,passwordhash)
                )


submit_and_redirect=st.button(
                            "Submit",
                              key=2,
                              on_click=storing
)
