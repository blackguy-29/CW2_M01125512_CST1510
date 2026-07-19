import streamlit as st
import pandas as pd
from app_model.db import get_connection
from app_model.users import get_all_users, delete_user_by_name, update_user_role

st.set_page_config(page_title="Admin Panel", page_icon="⚙️", layout="wide")

# Restore the login state from URL
if not st.session_state.get("login", False):
    if st.query_params.get("logged_in") == "true" and "user" in st.query_params:
        st.session_state["login"] = True
        st.session_state["username"] = st.query_params["user"]

# Keep the parameters in URL if the page is refresh
if st.session_state.get("login", False):
    st.query_params["logged_in"] = "true"
    st.query_params["user"] = st.session_state["username"]

# Check if the logged in user is an admin or not
is_logged_in = st.session_state.get("login", False)
current_user = st.session_state.get("username", "")

if not is_logged_in:
    st.warning("⚠️ Access Denied. Please log in first on the main portal.")
    if st.button("← Go to Login Page", key="admin_go_login"):
        st.switch_page("main.py")
    st.stop()
elif current_user.lower() != "admin":
    st.error(
        "🚫 Access Denied. You do not have administrator permissions to view this utility.")
    st.stop()

# Get the connection to the database
conn = get_connection()

st.title("⚙️ System Administrator Dashboard", anchor=False)
st.write(f"Logged in as: **{current_user}**")
st.markdown("---")

# Load the registered users
users_list = get_all_users(conn)

if not users_list:
    st.info("No users registered in the system.")
else:
    # Read teh user details without the password hashes
    try:
        df_users = pd.read_sql_query(
            "SELECT id, username, role, email FROM users", conn)
        df_users.columns = ["ID", "Username", "System Role", "Email"]
    except Exception:
        # Fallback if ever the query fails
        df_users = pd.DataFrame(users_list, columns=[
                                "Username", "System Role"])

    col1, col2 = st.columns(2)
    with col1:
        st.metric(label="Total Users Registered", value=len(df_users))

    st.subheader("👥 Registered User Database", anchor=False)
    st.dataframe(df_users, use_container_width=True)

    st.markdown("---")

    st.subheader("🛠️ Administrative Actions", anchor=False)

    action_col, target_col = st.columns(2)

    with action_col:
        st.subheader("Update User Role", anchor=False)
        # Prevent admin from being modified
        user_names = [u[0] for u in users_list if u[0].lower() != "admin"]

        if user_names:
            selected_user = st.selectbox(
                "Select Target User", user_names, key="sel_role")
            new_role = st.selectbox(
                "Assign New Role", ["User", "Moderator", "Analyst"], key="sel_new_role")

            if st.button("Apply Role Change", type="primary"):
                if update_user_role(conn, selected_user, new_role):
                    st.success(
                        f"Successfully updated **{selected_user}** to role: **{new_role}**")
                    st.rerun()
                else:
                    st.error("Failed to update user role.")
        else:
            st.info("No non-admin users available to manage.")

    with target_col:
        st.subheader("Delete User", anchor=False)
        if user_names:
            delete_target = st.selectbox(
                "Select Profile to Delete", user_names, key="sel_del")

            # Checkbox to confirm deleting an account
            confirm_delete = st.checkbox(
                "I confirm that deleting this profile is irreversible.")

            if st.button("Delete Account Permanently", type="secondary", disabled=not confirm_delete):
                if delete_user_by_name(conn, delete_target):
                    st.success(
                        f"User account **{delete_target}** has been completely deleted from the database.")
                    st.rerun()
                else:
                    st.error("Failed to delete user.")
        else:
            st.info("No users available to delete.")
