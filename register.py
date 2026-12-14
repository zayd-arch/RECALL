#!/usr/bin/env python3

import streamlit as st
import bcrypt
import psycopg

def register_page():

    st.title("Register")
    email=st.text_input("email",max_chars=20,key='email_log2')
    mdp=st.text_input("password",type='password',key='paswd_log')

    #hashing

    if st.button("Submit",key='button_reg'):
        clean_email=email.strip()
        if not clean_email and not mdp:
                st.error("Enter a valid email and pasword")
                return

        
        passwordhash=bcrypt.hashpw(mdp.encode('utf-8'),bcrypt.gensalt()).decode('utf-8')
        with psycopg.connect('dbname=login user=zayd')as conn:
            with conn.cursor() as curr:
                curr.execute(
                    '''INSERT INTO  auth (email,passwordhash)VALUES(%s,%s)''',
                    (email,passwordhash)
                    )
            new_user_id=curr.fetchone()[0]
        conn.commit()
        return new_user_id
