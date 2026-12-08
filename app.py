import json
import sqlite3
import requests
import re
from pathlib import Path

import pandas as pd
import streamlit as st


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

DATABASE_PATH = BASE_DIR / "database" / "global_superstore.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"

MODEL_NAME = "qwen3.5:4b"
OLLAMA_URL = "http://localhost:11434/api/chat"


# --------------------------------------------------
# 2. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Superstore AI Analyst",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Superstore AI Analyst")
st.caption("AI-powered data analysis using natural language")

st.markdown(
    "Ask questions about sales, profits, products, "
    "customers and markets."
)


# --------------------------------------------------
# 3. LOAD DATABASE SCHEMA
# --------------------------------------------------

@st.cache_data
def load_schema():
    with open(SCHEMA_PATH, "r", encoding="utf-8") as file:
        return file.read()


DATABASE_SCHEMA = load_schema()


# --------------------------------------------------
# 4. LLM CONNECTION
# --------------------------------------------------


def call_ollama(messages):

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {
                "temperature": 0,
                "num_predict": 1024
            }
        },
        timeout=180
    )

    response.raise_for_status()

    data = response.json()

    message = data.get("message", {})
    content = message.get("content", "").strip()

    if not content:
        raise ValueError(
            f"Qwen returned empty content. "
            f"Response: {message}"
        )

    return content



# --------------------------------------------------
# 5. SQL GENERATION
# --------------------------------------------------

def generate_sql(question):

    system_prompt = f"""
You are an expert data analyst specialized in SQLite.

DATABASE SCHEMA:
{DATABASE_SCHEMA}

RULES:
- Generate only SQLite-compatible SQL.
- Use only the table and columns in the schema.
- The table name is superstore.
- Use double quotes around column names containing dots.
- Only generate SELECT or WITH queries.
- Never modify database records or structure.
- Do not invent columns or tables.
- Return only SQL, without Markdown or explanations.

ANALYTICAL RULES:
- Total sales = SUM(Sales).
- Total profit = SUM(Profit).
- Profit margin =
  SUM(Profit) * 100.0 / NULLIF(SUM(Sales), 0).
- Never use AVG(Profit / Sales) for overall profit margin.
- Return different metrics in separate columns.
- Use descriptive column aliases.
"""

    return call_ollama([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question}
    ])

def plan_agent_action(question):

    prompt = f"""
You are the decision-making component of a data analytics agent.

Choose the best action for the user's question.

Available actions:

1. GENERAL:
   Use for conceptual questions that do not require database data.

2. DATA:
   Use when the question requires querying the Superstore database.

3. HYBRID:
   Use when the question requires database results
   combined with explanations, interpretation or recommendations.

USER QUESTION:
{question}

Return ONLY a valid JSON object using this structure:

{{
    "action": "GENERAL",
    "reason": "Brief explanation"
}}

The action must be exactly GENERAL, DATA or HYBRID.
Do not include Markdown or additional text.
"""

    response = call_ollama([
        {
            "role": "system",
            "content": "You are an intent classifier for an analytics agent. Return valid JSON only."
        },
        {
            "role": "user",
            "content": prompt
        }
    ])

    # Extract JSON in case the model adds formatting
    match = re.search(r"\{.*\}", response, re.DOTALL)

    if not match:
        raise ValueError("Agent returned an invalid action plan.")

    plan = json.loads(match.group())

    action = plan.get("action", "").upper()

    if action not in ["GENERAL", "DATA", "HYBRID"]:
        raise ValueError(f"Unsupported agent action: {action}")

    return {
        "action": action,
        "reason": plan.get("reason", "")
    }


def general_knowledge_tool(question):

    prompt = f"""
You are a business and data analytics assistant.

Answer the user's question accurately and clearly.

USER QUESTION:
{question}

Instructions:
- Answer in the same language as the user.
- Explain concepts with simple examples when useful.
- Be precise with financial and business terminology.
- Never confuse gross margin, net margin and profit margin.
- When discussing a dataset, do not claim to have queried it.
- Distinguish general definitions from dataset-specific metrics.

IMPORTANT FINANCIAL DEFINITIONS:

1. Profit Margin:
   Profit divided by Sales, multiplied by 100.
   This measures profit relative to sales.

2. Gross Profit Margin:
   Gross Profit divided by Net Sales, multiplied by 100.
   It requires gross profit or cost of goods sold.

3. Net Profit Margin:
   Net Income divided by Net Sales, multiplied by 100.
   It requires net income after all relevant expenses.

For the Superstore dataset:
- The available fields include Sales and Profit.
- Profit / Sales can be used as a profit margin on sales.
- Do not automatically classify this metric as gross or net margin.
- The dataset does not provide a complete accounting breakdown
  of all operating expenses, taxes and interest.

Do not invent facts or imply access to data you have not queried.
"""

    return call_ollama([
        {"role": "user", "content": prompt}
    ])



def run_agent(question):

    # Step 1: Decide which tool to use
    plan = plan_agent_action(question)

    action = plan["action"]
    reason = plan["reason"]

    # Step 2: Execute the selected tool
    if action == "GENERAL":

        answer = general_knowledge_tool(question)

        return {
            "answer": answer,
            "action": action,
            "reason": reason,
            "sql": None,
            "results": None
        }

    # DATA and HYBRID require database access
    generated_sql = generate_sql(question)
    validated_sql = validate_sql(generated_sql)

    results = execute_sql(validated_sql)

    # Step 3: Interpret the results
    if action == "DATA":

        answer = generate_answer(
            question,
            validated_sql,
            results
        )

    else:

        hybrid_prompt = f"""
You are a senior business data analyst.

Analyze the user's question using the actual SQL results
and your general business knowledge.

USER QUESTION:
{question}

SQL QUERY:
{validated_sql}

DATABASE RESULTS:
{results.to_string(index=False)}

INSTRUCTIONS:

1. Answer in the same language as the user.

2. DATA EVIDENCE:
   - Use SQL results as the only source for numerical claims
     about the Superstore dataset.
   - Do not invent values, rankings or trends.
   - Do not modify or contradict the query results.

3. INTERPRETATION:
   - Explain what the results mean for the business.
   - Make clear when an interpretation goes beyond
     what the SQL query directly demonstrates.

4. HYPOTHESES:
   - You may suggest possible explanations using general
     business knowledge.
   - Explicitly label them as hypotheses, not facts.
   - Never present an unverified cause as a proven finding.

5. RECOMMENDATIONS:
   - Provide practical recommendations related to the findings.
   - Do not assume the company has costs, processes or policies
     that are not present in the available data.

6. FINANCIAL METRICS:
   - Profit Margin = SUM(Profit) / SUM(Sales) * 100.
   - Call this profit margin on sales.
   - Do not automatically classify it as gross or net margin.
   - Do not claim that the dataset contains a complete
     accounting breakdown of costs and expenses.

Use these sections when appropriate:

- Main findings
- Business interpretation
- Possible explanations (hypotheses)
- Recommendations

Be concise, precise and transparent about data limitations.
"""

        answer = call_ollama([
            {"role": "user", "content": hybrid_prompt}
        ])

    return {
        "answer": answer,
        "action": action,
        "reason": reason,
        "sql": validated_sql,
        "results": results
    }

# --------------------------------------------------
# 6. SQL VALIDATION
# --------------------------------------------------


def validate_sql(sql):
    sql = sql.strip()

    # Extract SQL from Markdown code blocks, if present
    code_block = re.search(
        r"```(?:sql)?\s*(.*?)```",
        sql,
        flags=re.IGNORECASE | re.DOTALL
    )

    if code_block:
        sql = code_block.group(1).strip()
    else:
        # Remove any introductory text before SELECT or WITH
        match = re.search(
            r"\b(SELECT|WITH)\b",
            sql,
            flags=re.IGNORECASE
        )

        if not match:
            raise ValueError("No valid SQL query found.")

        sql = sql[match.start():].strip()

    # Remove trailing semicolon
    sql = sql.rstrip(";").strip()

    # Only allow SELECT or WITH statements
    if not re.match(r"^(SELECT|WITH)\b", sql, re.IGNORECASE):
        raise ValueError("Only SELECT or WITH queries are allowed.")

    # Reject multiple statements and SQL comments
    if ";" in sql or "--" in sql or "/*" in sql:
        raise ValueError("Multiple statements or SQL comments are not allowed.")

    return sql



# --------------------------------------------------
# 7. DATABASE EXECUTION
# --------------------------------------------------

def execute_sql(sql):

    validated_sql = validate_sql(sql)

    connection = sqlite3.connect(
        f"file:{DATABASE_PATH.resolve().as_posix()}?mode=ro",
        uri=True
    )

    try:
        connection.execute("PRAGMA query_only = ON")

        results = pd.read_sql_query(
            validated_sql,
            connection
        )

        return results

    finally:
        connection.close()


# --------------------------------------------------
# 8. NATURAL LANGUAGE RESPONSE
# --------------------------------------------------

def generate_answer(question, sql, results):

    prompt = f"""
You are a professional data analyst.

Answer the user's question using only the query results.

USER QUESTION:
{question}

SQL QUERY:
{sql}

QUERY RESULTS:
{results.to_string(index=False)}

INSTRUCTIONS:
- Answer in the same language as the question.
- Highlight relevant findings.
- Include numerical values.
- Do not invent data.
- Clearly explain when results are insufficient.
"""

    return call_ollama([
        {"role": "user", "content": prompt}
    ])


# --------------------------------------------------
# 9. CHAT INTERFACE
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        if message["role"] == "assistant" and "sql" in message:
            with st.expander("View generated SQL"):
                st.code(message["sql"], language="sql")

            if "results" in message:
                st.dataframe(
                    message["results"],
                    use_container_width=True
                )


# --------------------------------------------------
# --------------------------------------------------
# 10. USER INPUT
# --------------------------------------------------

question = st.chat_input(
    "Ask a question about the Superstore dataset..."
)

if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        try:
            with st.spinner("Agent is analyzing your question..."):

                # Execute the agent
                agent_result = run_agent(question)

                answer = agent_result["answer"]
                action = agent_result["action"]
                reason = agent_result["reason"]
                sql = agent_result["sql"]
                results = agent_result["results"]

            # Show agent decision
            st.caption(f"Agent action: {action}")
            st.caption(f"Reason: {reason}")

            # Show final answer
            st.markdown(answer)

            # Show SQL when database was queried
            if sql:

                with st.expander("View generated SQL"):
                    st.code(sql, language="sql")

            # Show database results when available
            if results is not None:

                st.subheader("Query results")

                st.dataframe(
                    results,
                    use_container_width=True
                )

            # Save assistant response in chat history
            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "action": action,
                "sql": sql,
                "results": results
            })

        except Exception as error:

            error_message = f"Unable to process the question: {error}"

            st.error(error_message)

            st.session_state.messages.append({
                "role": "assistant",
                "content": error_message
            })


# --------------------------------------------------
# 11. SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.title("About")

    st.markdown("""
    **Superstore AI Analyst**

    An AI-powered data analyst that transforms
    natural language questions into SQL queries.

    **Technologies**

    - Qwen 3.5 4B
    - Ollama
    - SQLite
    - Python
    - Streamlit
    """)

    if st.button("Clear conversation"):
        st.session_state.messages = []
        st.rerun()
