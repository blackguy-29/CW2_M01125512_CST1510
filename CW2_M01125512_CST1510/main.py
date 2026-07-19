from email.message import EmailMessage
import smtplib
import streamlit as st
from app_model.db import get_connection
import app_model.users as users_module
import bcrypt
import random
import os
import re
import time

create_user = users_module.add_user


def check_user_credentials(conn, username, password):
    user_data = users_module.get_user_by_name(conn, username)
    if not user_data:
        return False
    stored_hash = user_data[1]
    if not stored_hash:
        return False
    if isinstance(stored_hash, str):
        stored_hash_bytes = stored_hash.encode('utf-8')
    else:
        stored_hash_bytes = stored_hash
    try:
        return bcrypt.checkpw(password.encode('utf-8'), stored_hash_bytes)
    except Exception:
        return False


def send_real_email(target_email, verification_code):
    """Function sends a verification code to the user's email."""
    # I tried creating a professional email but the amounts of email registred to my number was already full.
    # email and app password can be changed
    SENDER_EMAIL = "adiyencournadin@gmail.com"
    APP_PASSWORD = "fotcbtevqzwknebq"

    msg = EmailMessage()
    msg["Subject"] = "🔐 Password Reset Verification Code"
    msg["From"] = SENDER_EMAIL
    msg["To"] = target_email

    msg.set_content(f"""
Hello,

You requested a password reset for your Secure Gatekeeper Portal account.
Your 6-digit verification code is:

👉 {verification_code}

If you did not request this code, please ignore this message. Else please contact your admin.
""")

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.ehlo()
            server.starttls()  # Secure the connection
            server.ehlo()
            server.login(SENDER_EMAIL, APP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"SMTP Error: {str(e)}")
        return False


st.set_page_config(page_title="Gateway Portal",
                   page_icon="🔐", layout="centered")

if "login" not in st.session_state:
    st.session_state["login"] = False
if "username" not in st.session_state:
    st.session_state["username"] = ""

# Password Recovery states
if "recovery_step" not in st.session_state:
    st.session_state["recovery_step"] = "auth"
if "reset_email" not in st.session_state:
    st.session_state["reset_email"] = None
if "reset_code" not in st.session_state:
    st.session_state["reset_code"] = None
try:
    conn = get_connection()
except Exception as db_err:
    st.error(f"❌ Database Connection Failure: {str(db_err)}")
    st.stop()
# Synchronise session state with the parameters of the URL
if not st.session_state["login"]:
    if st.query_params.get("logged_in") == "true" and "user" in st.query_params:
        st.session_state["login"] = True
        st.session_state["username"] = st.query_params["user"]

if st.session_state["login"]:
    st.query_params["logged_in"] = "true"
    st.query_params["user"] = st.session_state["username"]


# Log in UI
if st.session_state["login"]:
    st.title("🔐 Secure Gatekeeper Portal", anchor=False)
    st.success(
        f"🟢 Authenticated active session verified: **{st.session_state['username']}**")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🚀 Access Analytics Dashboard", type="primary", use_container_width=True):
            st.switch_page("pages/01_Dashboard.py")
    with col2:
        if st.button("🛑 Sign Out Safely", type="secondary", use_container_width=True):
            st.session_state["login"] = False
            st.session_state["username"] = ""
            st.session_state.pop("messages", None)
            st.query_params.clear()
            st.rerun()

# Felif for if password is forgotten
elif st.session_state["recovery_step"] == "forgot_password":
    st.title("🔑 Password Recovery Request", anchor=False)
    st.write(
        "Provide your verified email address to request an access verification code.")

    with st.form("forgot_password_form"):
        lookup_email = st.text_input(
            "Account Email Address", placeholder="Enter your registered email")
        submit_forgot = st.form_submit_button(
            "Request Reset Code", type="primary")

    if submit_forgot:
        if not lookup_email.strip():
            st.warning("⚠️ Please enter your email.")
        else:
            try:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT username FROM users WHERE email=?", (lookup_email.strip(),))
                user = cursor.fetchone()
                if user:
                    secret_token = str(random.randint(100000, 999999))
                    st.session_state["reset_email"] = lookup_email.strip()
                    st.session_state["reset_code"] = secret_token

                    # Write token code to local text log
                    send_real_email(lookup_email.strip(), secret_token)

                    st.success(
                        "📨 Verification code dispatched! Please check your email inbox to retrieve your access token.")
                    st.session_state["recovery_step"] = "verify_code"
                    st.rerun()
                else:
                    st.error("❌ No account exists with that email address.")
            except Exception:
                st.error("❌ No account exists with that email address.")

    if st.button("← Back to Login", use_container_width=True):
        st.session_state["recovery_step"] = "auth"
        st.rerun()

# Verify sent code from email
elif st.session_state["recovery_step"] == "verify_code":
    st.title("🛡️ Identity Token Verification", anchor=False)
    st.write(
        f"A validation token code has been routed to: **{st.session_state['reset_email']}**")

    with st.form("verify_code_form"):
        entered_code = st.text_input(
            "6-Digit Verification Code", max_chars=6, placeholder="Enter code")
        submit_code = st.form_submit_button("Verify Code", type="primary")

    if submit_code:
        if entered_code.strip() == st.session_state["reset_code"]:
            st.success("✅ Code verified successfully!")
            st.session_state["recovery_step"] = "change_password"
            st.rerun()
        else:
            st.error("❌ Invalid verification code. Try again.")

    if st.button("← Cancel", use_container_width=True):
        st.session_state["recovery_step"] = "auth"
        st.rerun()

# elif for password change
elif st.session_state["recovery_step"] == "change_password":
    st.title("🔄 Change Password", anchor=False)
    st.write(
        f"Configure a new password for account associated with: **{st.session_state['reset_email']}**")

    with st.form("change_password_form"):
        new_password = st.text_input(
            "New Password", type="password", placeholder="Enter new password")
        confirm_password = st.text_input(
            "Confirm New Password", type="password", placeholder="Repeat new password")
        submit_change = st.form_submit_button(
            "Update Password", type="primary")

    if submit_change:
        if not new_password:
            st.warning("⚠️ Password cannot be blank.")
        elif len(new_password) < 8:
            st.error(
                "⚠️ Password must be at least 8 characters long.")
        elif new_password != confirm_password:
            st.error("❌ Passwords do not match.")
        else:
            try:
                cursor = conn.cursor()

                # Hash password using bcrypt to match your secure system requirements
                hashed_pass = bcrypt.hashpw(new_password.encode(
                    'utf-8'), bcrypt.gensalt()).decode('utf-8')

                cursor.execute("UPDATE users SET password_hashed=? WHERE email=?",
                               (hashed_pass, st.session_state["reset_email"]))
                conn.commit()

                st.success(
                    "🎉 Password changed successfully! Redirecting you to the login page")

                st.session_state["reset_email"] = None
                st.session_state["reset_code"] = None
                st.session_state["recovery_step"] = "auth"

                time.sleep(3)
                st.rerun()

            except Exception as e:
                st.error(f"❌ Failed to update password in database: {str(e)}")
# Authentication tabs for login
else:
    st.title("🔐 Cyber Security Analysis Portal", anchor=False)
    st.write(
        "Please sign in or register an account to access the database.")

    auth_mode = st.tabs(["🔒 Secure Login", "📝 New Account Registration"])

    with auth_mode[0]:
        st.subheader("Login Credentials", anchor=False)
        with st.form("login_form", clear_on_submit=False):
            user_in = st.text_input(
                "Username", key="login_user", placeholder="Enter your username").strip()
            pass_in = st.text_input(
                "Password", type="password", key="login_pass", placeholder="Enter your secure password")
            submit_login = st.form_submit_button(
                "Authenticate Session", type="primary", use_container_width=True)

        if submit_login:
            if not user_in or not pass_in:
                st.warning(
                    "⚠️ Pls fill in both fields.")
            else:
                if check_user_credentials(conn, user_in, pass_in):
                    st.session_state["login"] = True
                    st.session_state["username"] = user_in
                    st.query_params["logged_in"] = "true"
                    st.query_params["user"] = user_in

                    st.balloons()
                    st.balloons()
                    st.balloons()
                    st.success("🎉 Authorization successful! Redirecting")
                    time.sleep(2)
                    st.switch_page("pages/01_Dashboard.py")
                else:
                    st.error(
                        "❌ Authentication Denied: Invalid matching username or security credentials.")

        if st.button("Forgot Password?", type="secondary", use_container_width=True):
            st.session_state["recovery_step"] = "forgot_password"
            st.rerun()

    with auth_mode[1]:
        st.subheader("Register New Account", anchor=False)
        with st.form("register_form"):
            reg_user = st.text_input(
                "Choose Username", key="reg_user", placeholder="Create a unique username").strip()
            reg_email = st.text_input(
                "Email Address", key="reg_email", placeholder="Enter valid email address").strip()
            reg_pass = st.text_input("Set Secure Password", type="password",
                                     key="reg_pass", placeholder="Choose a strong password")
            submit_reg = st.form_submit_button(
                "Create Profile Credentials", type="secondary", use_container_width=True)

        if submit_reg:
            email_pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"

            if not reg_user or not reg_email or not reg_pass:
                st.warning(
                    "⚠️ Please fill out all fields.")
            elif not re.match(email_pattern, reg_email):
                st.error(
                    "❌ Invalid Email Format: Please enter a valid email address.")
            elif len(reg_pass) < 8:
                st.error(
                    "⚠️ Password must be at least 8 characters long.")
            else:
                if create_user(conn, reg_user, reg_email, reg_pass, "User"):
                    st.success(
                        f"✅ Account successfully compiled for **{reg_user}**! You can now login.")
                else:
                    st.error(
                        "❌ Registration failed. Username or Email may already exist.")
