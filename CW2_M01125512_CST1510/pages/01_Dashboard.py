import streamlit as st
import pandas as pd
import plotly.express as px
from app_model.db import get_connection

# Backend database
import app_model.cyber_incidents as ci
import app_model.metadatas as md
import app_model.it_tickets as it


st.set_page_config(page_title="Analytics Workspace",
                   page_icon="📊", layout="wide")

# Read login state
if not st.session_state.get("login", False):
    if st.query_params.get("logged_in") == "true" and "user" in st.query_params:
        st.session_state["login"] = True
        st.session_state["username"] = st.query_params["user"]

# Keep URL parameter even after refresh
if st.session_state.get("login", False):
    st.query_params["logged_in"] = "true"
    st.query_params["user"] = st.session_state["username"]

# Check to prevent unauthorised access
if not st.session_state.get("login", False):
    st.warning("⚠️ Access Denied. Please log in first on the main portal.")
    if st.button("← Go to Login Page"):
        st.switch_page("main.py")
    st.stop()


st.title("📊 Enterprise Analytics Dashboard", anchor=False)
st.success(
    f"🟢 System Status: Active | Connected Session: **{st.session_state['username']}**")
st.markdown("---")


with st.expander("ℹ️ Quick Help Guide - How to Use This Dashboard"):
    st.markdown("""
    * **Switch Datasets:** Click any button in the row below to instantly re-render charts.
    * **Interact with Charts:** Hover over bars, lines, or pie slices to see exact values. Click legends to isolate variables.
    * **Data Table:** Scroll, sort, or resize columns directly within the live database view below.
    """)

# Create the database connection
try:
    conn = get_connection()
except Exception as db_err:
    st.error(f"❌ Database Connection Failure: {str(db_err)}")
    st.info("💡 Recommendation: Verify your SQLite file path configuration or database server state.")
    st.stop()

st.subheader("🧭 Navigation: Select Data Context", anchor=False)
dataset_choice = st.radio(
    label="Select Target Dataset Relational Matrix:",
    options=["Cyber Incidents", "Data Metadata", "IT Tickets"],
    horizontal=True,
    label_visibility="collapsed"
)

# Fetch target dataset
try:
    with st.spinner(f"Fetching latest logs for {dataset_choice}..."):
        if dataset_choice == "Cyber Incidents":
            df = ci.get_data(conn)
        elif dataset_choice == "Data Metadata":
            df = md.get_data(conn)
        else:
            df = it.get_data(conn)
except Exception as data_err:
    st.error(f"❌ Error compiling matrix data: {str(data_err)}")
    st.stop()


if df is not None and not df.empty:

    df_plot = df.copy()

    # Column mathcing and plotting
    if dataset_choice == "Cyber Incidents":
        cat_col = next((c for c in df_plot.columns if "category" in c.lower(
        ) or "type" in c.lower()), df_plot.columns[0])
        date_col = next((c for c in df_plot.columns if "timestamp" in c.lower(
        ) or "date" in c.lower()), df_plot.columns[0])

        df_bar = df_plot[cat_col].value_counts().reset_index()
        df_bar.columns = [cat_col, "Incident Count"]
        fig_bar = px.bar(df_bar, x=cat_col, y="Incident Count",
                         title="Incident Frequency by Category", template="plotly_dark")

        df_plot['Month'] = pd.to_datetime(
            df_plot[date_col]).dt.strftime('%Y-%m')
        df_line = df_plot.groupby('Month').size().reset_index(name='Incidents')
        df_line = df_line.sort_values('Month')
        fig_line = px.line(df_line, x='Month', y='Incidents',
                           title="Monthly Security Incident Trends", markers=True, template="plotly_dark")

        fig_pie = px.pie(df_bar, names=cat_col, values="Incident Count",
                         title="Proportional Threat Share", hole=0.4, template="plotly_dark")

    elif dataset_choice == "Data Metadata":
        name_col = next((c for c in df_plot.columns if "name" in c.lower(
        ) or "table" in c.lower()), df_plot.columns[0])
        rows_col = next((c for c in df_plot.columns if "rows" in c.lower(
        ) or "size" in c.lower()), df_plot.columns[1])

        fig_bar = px.bar(df_plot, x=name_col, y=rows_col,
                         title="Database Table Sizing Comparisons", template="plotly_dark")
        fig_line = px.line(df_plot.sort_values(by=rows_col), x=name_col, y=rows_col,
                           title="System Scale Progression Profile", markers=True, template="plotly_dark")
        fig_pie = px.pie(df_plot, names=name_col, values=rows_col,
                         title="Storage Allocations", hole=0.4, template="plotly_dark")

    # IT Tickets
    else:
        priority_col = next((c for c in df_plot.columns if "priority" in c.lower(
        ) or "status" in c.lower()), df_plot.columns[0])
        date_col = next((c for c in df_plot.columns if "created" in c.lower(
        ) or "date" in c.lower()), df_plot.columns[0])

        df_bar = df_plot[priority_col].value_counts().reset_index()
        df_bar.columns = [priority_col, "Ticket Volume"]
        fig_bar = px.bar(df_bar, x=priority_col, y="Ticket Volume",
                         title="Ticket Volumetrics by Priority Class", template="plotly_dark")

        df_plot['Month'] = pd.to_datetime(
            df_plot[date_col]).dt.strftime('%Y-%m')
        df_line = df_plot.groupby('Month').size(
        ).reset_index(name='Tickets Logged')
        df_line = df_line.sort_values('Month')
        fig_line = px.line(df_line, x='Month', y='Tickets Logged',
                           title="Operational Inflow Performance Timeline", markers=True, template="plotly_dark")

        fig_pie = px.pie(df_bar, names=priority_col, values="Ticket Volume",
                         title="Priority Breakdowns", hole=0.4, template="plotly_dark")

    st.subheader(
        f"📊 Visual Analytics Interface: {dataset_choice}", anchor=False)

    # Create charts layout
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(fig_bar, use_container_width=True,
                        key=f"bar_{dataset_choice}")
    with col2:
        st.plotly_chart(fig_line, use_container_width=True,
                        key=f"line_{dataset_choice}")

    col3, col4 = st.columns([1.2, 0.8])
    with col3:
        st.plotly_chart(fig_pie, use_container_width=True,
                        key=f"pie_{dataset_choice}")
    with col4:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.info(
            f"💡 **Interactive Chart Tip:** You can drag click to zoom into timelines, or hover elements "
            f"to view point-in-time metrics directly without checking data row-by-row."
        )

    st.markdown("---")

    # Raw data table
    st.subheader(
        f"🗂️ Database Table View: {dataset_choice}", anchor=False)

    # Clean up timestamp column to remove microsecond zeroes
    if "timestamp" in df.columns:
        try:
            df["timestamp"] = pd.to_datetime(
                df["timestamp"]).dt.strftime('%Y-%m-%d %H:%M:%S')
        except Exception:
            pass

    st.dataframe(df, use_container_width=True)

else:
    st.error(
        "⚠️ Empty Matrix Warning: The connected query executed successfully but returned 0 rows.")
    st.info("💡 How to recover: Please use the Admin panel to seed your source tables or double check your CSV files.")
