# Superstore Agent AI Analyst

**A Local AI Agent for Conversational Data Analytics**

An AI-powered data analyst that transforms natural language questions into SQL queries, executes them against a structured database, and generates business insights.

Built with Python, Streamlit, Ollama, Qwen and SQLite.

## Demo

![Superstore Agent AI Analyst Demo](assets/images/demo.gif)

## Application Screenshots

### 1. Conversational Interface

Ask business and data analytics questions using natural language.

![Application Interface](assets/images/app-interface.png)

### 2. SQL Generation and Execution

The AI agent generates SQL queries, validates them and executes them against the SQLite database.

![SQL Generation](assets/images/sql-generation.png)

### 3. Business Insights

The agent combines database results with general business knowledge to provide explanations, hypotheses and recommendations.

![Business Insights](assets/images/business-insights.png)

## Overview

Superstore Agent AI Analyst is a locally running conversational data analytics application powered by a Large Language Model (LLM).

The application implements a single-agent architecture that analyzes user requests and selects the appropriate tool depending on the question.

It can answer general analytical questions, generate SQL queries to retrieve information from the database, or combine actual data with general business knowledge to produce more comprehensive insights.

All LLM inference is performed locally through Ollama, without requiring external LLM APIs.

## Key Features

- **Conversational Analytics:** Ask questions about business data using natural language.
- **AI Agent:** Classifies user requests and selects the appropriate tool.
- **Text-to-SQL:** Automatically translates natural language questions into SQL queries.
- **SQL Validation:** Restricts database operations to read-only queries.
- **Database Integration:** Executes generated queries against a SQLite database.
- **Business Insights:** Interprets query results and generates explanations and recommendations.
- **Hybrid Analysis:** Combines actual database results with general business knowledge.
- **Local LLM Inference:** Runs locally using Ollama and Qwen.

## Agent Architecture

The application uses a single-agent architecture with an LLM-based planner and Python-controlled tool orchestration.

```text
                    User Question
                          |
                          v
                  Streamlit Interface
                          |
                          v
                   Agent Controller
                          |
                          v
                    Qwen Planner
                          |
                 +--------+--------+
                 |        |        |
                 v        v        v
              GENERAL   DATA    HYBRID
                 |        |        |
                 v        v        v
             Knowledge  SQL Tool  SQL Tool
               Tool       |        |
                 |        v        v
                 |     SQLite  SQLite
                 |        |        |
                 |        v        v
                 |     Results  Results
                 |        |        |
                 +--------+--------+
                          |
                          v
                  Qwen Interpretation
                          |
                          v
                    Final Answer
```

### Agent Actions

| Action | Description |
|---|---|
| GENERAL | Answers conceptual questions using general knowledge. |
| DATA | Generates and executes SQL queries to retrieve database information. |
| HYBRID | Combines database results with business knowledge to provide deeper analysis. |

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic and agent orchestration |
| Streamlit | Conversational web interface |
| Ollama | Local LLM inference |
| Qwen 3.5 4B | Language understanding, SQL generation and interpretation |
| SQLite | Structured data storage and SQL execution |
| Pandas | Data manipulation and result presentation |

## Dataset

The project uses the Global Superstore dataset, containing transactional retail data.

The database includes information about:

- Sales and profit
- Customers and customer segments
- Products and product categories
- Countries, regions and markets
- Orders and shipping information
- Discounts and shipping costs

## Example Questions

**General Knowledge**
- What is the difference between gross profit margin and net profit margin?
- What is the purpose of customer segmentation?

**Data Analysis**
- What are the top 5 countries by total sales?
- Which product category generates the highest total profit?
- Which region has the highest sales?

**Hybrid Analysis**
- Which product category has the lowest profit margin? Analyze the results and suggest possible explanations.
- Which countries generate the highest sales, and what business opportunities can we identify?

## Project Structure

```text
superstore-agent-ai-analyst/
│
├── assets/
│   └── images/
│       ├── app-interface.png
│       ├── sql-generation.png
│       ├── business-insights.png
│       └── demo.gif
│
├── data/
│   └── Global_Superstore.csv
│
├── database/
│   ├── global_superstore.db
│   └── schema.sql
│
├── notebooks/
│   ├── 01_data_preparation.ipynb
│   └── 02_text_to_sql.ipynb
│
├── src/
│
├── app.py
├── Iniciar Superstore.bat
└── README.md
```

## Installation

### Requirements

- Windows
- Python 3.10 or later
- Ollama
- Qwen 3.5 4B model

### 1. Clone the repository

```bash
git clone https://github.com/Marconh/superstore-agent-ai-analyst.git

cd superstore-agent-ai-analyst
```

### 2. Install dependencies

```bash
pip install streamlit pandas requests
```

### 3. Install Ollama

Download and install Ollama:

https://ollama.com/

### 4. Download the Qwen model

```bash
ollama pull qwen3.5:4b
```

Ensure Ollama is running before launching the application.

### 5. Run the application

```bash
python -m streamlit run app.py
```

Alternatively, on Windows, double-click:

`Iniciar Superstore.bat`

The application will open in your default browser.

## Local Execution and Privacy

The application uses Ollama for local LLM inference.

Database queries and model inference run locally, without requiring an external LLM API.

## Current Scope and Limitations

- Designed for the Global Superstore dataset.
- SQL generation depends on the LLM's interpretation of the question and database schema.
- Business explanations may include hypotheses that require further validation.
- Profit margin is calculated using the available Sales and Profit fields.
- The application is designed for local use and is not intended as a public multi-user service.

## Future Improvements

- Automatic SQL error recovery.
- Expanded analytical capabilities.
- Improved agent evaluation and testing.
- Support for additional datasets.

---

**Author:** Marco Neira

**Project:** Superstore Agent AI Analyst
