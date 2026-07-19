import streamlit as st
from groq import Groq
from streamlit_cookies_controller import CookieController
from app_model.db import get_connection
import json
import time
import os

st.set_page_config(
    page_title="AI Knowledge Engine",
    page_icon="🤖",
    layout="centered"
)

# set up cookies
controller = CookieController()

# Try to get login state from URL
url_logged_in = st.query_params.get("logged_in") == "true"
url_user = st.query_params.get("user")

if url_logged_in and url_user:
    st.session_state["login"] = True
    st.session_state["username"] = url_user

# Fallback if browser URL form browser cookies is not here
if not st.session_state.get("login", False):
    time.sleep(0.2)  # Give the browser cookie extension time to mount
    saved_username = controller.get("username")
    is_already_logged_in = controller.get("logged_in")

    if is_already_logged_in and saved_username:
        st.session_state["login"] = True
        st.session_state["username"] = saved_username

# Redirect if user is not logged in
if not st.session_state.get("login", False):
    st.error(
        "⚠️ Access Denied. Please return to the Home page and authenticate your session first.")
    if st.button("← Go to Login Page"):
        st.switch_page("main.py")
    st.stop()

# Keep parameters in teh URL bar so that it stays even after page refreshes
st.query_params["logged_in"] = "true"
st.query_params["user"] = st.session_state["username"]


def load_api_key_from_readme():
    """Reads the API key from APIKEY.txt ."""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.dirname(current_dir)
    readme_path = os.path.join(root_dir, "APIKEY.txt")
    if os.path.exists(readme_path):
        with open(readme_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if "Paste your qro apikey here:" in line:
                    parts = line.split('"')
                    if len(parts) >= 3:
                        key = parts[1].strip()
                        if key and key != "gsk_your_key_here" and key != "":
                            return key
    return None


extracted_key = load_api_key_from_readme()

if extracted_key:
    GROQ_API_KEY = extracted_key
else:
    st.error("❌ Missing Groq API Key! Please open the `APIKEY.txt` file in your project folder and paste your key after `PASTE_YOUR_GROQ_API_KEY_HERE=`.")
    st.stop()


# Initialise chat history in SQLite
try:
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.commit()

    # Get databse shcema for the context of the AI
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [t[0] for t in cursor.fetchall() if t[0] not in (
        'sqlite_sequence', 'chat_history')]

    schema_details = []
    for table in tables:
        cursor.execute(f"PRAGMA table_info({table});")
        columns = [f"{col[1]} ({col[2]})" for col in cursor.fetchall()]
        schema_details.append(f"Table '{table}' columns: {', '.join(columns)}")
    db_schema_context = "\n".join(schema_details)
except Exception as e:
    db_schema_context = "Database schema unavailable."
    st.sidebar.error(f"⚠️ Database error: {e}")

# Load previous chat messages from the database
if "messages" not in st.session_state:
    try:
        cursor.execute("SELECT role, content FROM chat_history WHERE username = ? ORDER BY id ASC",
                       (st.session_state["username"],))
        db_messages = cursor.fetchall()
        if db_messages:
            st.session_state["messages"] = [
                {"role": msg[0], "content": msg[1]} for msg in db_messages]
        else:
            st.session_state["messages"] = [
                {"role": "assistant", "content": "Hello! I am your integrated security assistant. How can I help you analyze data matrices today?"}
            ]
    except Exception:
        st.session_state["messages"] = [
            {"role": "assistant", "content": "Hello! Engine ready."}]

# Helper to log messages into storage row targets


def db_save_message(role, content):
    """Save a chat message to the SQLite chat_history table"""
    try:
        cursor.execute("INSERT INTO chat_history (username, role, content) VALUES (?, ?, ?)",
                       (st.session_state["username"], role, content))
        conn.commit()
    except Exception:
        pass


st.title("🤖 Enterprise AI Support Engine", anchor=False)
st.write(f"Secure session active for user: **{st.session_state['username']}**")
st.markdown("---")

# Display hsitorical messages
for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


def run_sql_query(sql_string: str) -> str:
    if not sql_string.strip().lower().startswith("select"):
        return "Error: Only read-only SELECT operations are authorized."

    # Prevent normal users from reading the users table
    is_admin = st.session_state.get("username", "").lower() == "admin"
    if not is_admin and "users" in sql_string.lower():
        return "Error: Access Denied. You do not have permissions to query the user database tables."

    try:
        db_cursor = conn.cursor()
        db_cursor.execute(sql_string)
        rows = db_cursor.fetchall()
        columns = [desc[0] for desc in db_cursor.description]
        if not rows:
            return "Query executed successfully, but returned zero results."
        return json.dumps([dict(zip(columns, r)) for r in rows[:10]])
    except Exception as err:
        return f"Database error encountered: {str(err)}"


user_prompt = st.chat_input("Ask a question about your project metrics...")

if user_prompt:
    with st.chat_message("user"):
        st.markdown(user_prompt)

    st.session_state["messages"].append(
        {"role": "user", "content": user_prompt})
    db_save_message("user", user_prompt)

    try:
        client = Groq(api_key=GROQ_API_KEY)
        is_admin = st.session_state.get("username", "").lower() == "admin"

        # Build basic instruction for the AI
        system_instruction = f"""You are a helpful database assistant.
You have read-only access to a SQLite database with the following tables and columns:
{db_schema_context}

Rules:
1. Decide if you need to call the 'run_sql_query' tool to answer the user's question.
2. If yes, construct a clean SQLite SELECT query and execute it.
3. Keep track of previous messages to handle follow-up questions.
4. Format your output clearly using Markdown. Do not print raw JSON directly to the user.
"""

        if not is_admin:
            system_instruction += """
Note: The active user is NOT an administrator. 
You are strictly forbidden from querying or showing any information from the 'users' table.
If they ask for user details, credentials, or accounts, do not run any queries. Instead, respond with:
"Access Denied. You do not have permissions to view user database records."
"""
        else:
            system_instruction += """
Note: The active user is an administrator. You may query and assist them with the 'users' table.
"""

        groq_messages = [{"role": "system", "content": system_instruction}]
        for msg in st.session_state["messages"][-10:]:
            groq_messages.append(
                {"role": msg["role"], "content": msg["content"]})

        tools = [{
            "type": "function",
            "function": {
                "name": "run_sql_query",
                "description": "Executes a read-only SQLite SELECT statement against the database.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "sql_string": {"type": "string", "description": "The full SQLite statement query string to run."}
                    },
                    "required": ["sql_string"]
                }
            }
        }]

        # Request the completion to check if a tool needs to run
        initial_response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=groq_messages,
            tools=tools,
            tool_choice="auto",
            temperature=0.1
        )

        response_message = initial_response.choices[0].message
        tool_calls = response_message.tool_calls

        # Execute tool if it is required
        if tool_calls:
            groq_messages.append(response_message)

            for tool_call in tool_calls:
                function_args = json.loads(tool_call.function.arguments)
                tool_output = run_sql_query(
                    sql_string=function_args.get("sql_string"))

                groq_messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": "run_sql_query",
                    "content": tool_output
                })

        # Generate streaming for the final response
        with st.chat_message("assistant"):
            streaming_response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=groq_messages,
                temperature=0.4,
                stream=True
            )

            def chunk_generator():
                for chunk in streaming_response:
                    if chunk.choices and len(chunk.choices) > 0:
                        delta = chunk.choices[0].delta.content
                        if delta:
                            yield delta

            ai_reply = st.write_stream(chunk_generator)

        st.session_state["messages"].append(
            {"role": "assistant", "content": ai_reply})
        db_save_message("assistant", ai_reply)

    except Exception as e:
        with st.chat_message("assistant"):
            st.error(f"❌ Connection Trace Exception: {str(e)}")
