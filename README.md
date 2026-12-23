<div align="center">
  <h1>⬡ DataSentinel AI — Agentic Data Pipeline</h1>
  <p><i>An autonomous multi-agent data quality pipeline with a Bronze/Silver architecture</i></p>
</div>

---

## 📖 About the Project

**DataSentinel AI** (**Agentic Data Pipeline**) is an intelligent, AI-powered system designed to automate the traditionally tedious tasks of data engineering and data quality assurance.

By leveraging Large Language Models (LLMs) such as Groq (Llama 3.3), Google Gemini, OpenAI, Anthropic Claude, Mistral, NVIDIA NIM, or local Ollama models, this application automatically takes raw, unformatted CSV datasets and processes them into a structured **PostgreSQL** database using a robust **Bronze-to-Silver** medallion architecture.

Instead of manually writing database schemas, validation rules, and data transformation scripts, this project utilizes **three specialized AI Agents** that collaborate to build the entire pipeline for you in seconds.

---

## 🚀 How It Works

The application operates through a streamlined UI (built with Streamlit) and executes operations in a systematic flow:

### 1. Data Ingestion & Profiling
The user uploads a raw CSV file. The system instantly profiles the data, extracting essential metadata such as column names, data types, null counts, and unique value distributions.

### 2. The Autonomous Agents
Once the user clicks **Run Full Pipeline**, three AI agents are triggered sequentially:
* **🤖 Agent 1 (DDL Generator):** Analyzes the dataset's metadata and writes precise PostgreSQL `CREATE TABLE` scripts for both the raw (Bronze) and clean (Silver) tables.
* **🤖 Agent 2 (Data Quality):** Evaluates the statistical profile of every column and generates strict, logical Data Quality (DQ) rules (e.g., *Age must be > 0*, *Gender must be valid*). It also outputs Python Pydantic v2 validation code.
* **🤖 Agent 3 (SQL Builder):** Takes the DQ rules and writes PostgreSQL `INSERT INTO ... SELECT` queries that filter out bad records while moving data from Bronze to Silver.

### 3. Database Execution
* **Create Tables:** Executes the generated DDL in PostgreSQL.
* **Ingest to Bronze:** Performs a bulk-insert of the raw CSV data into the `bronze` schema without any modifications.
* **Promote to Silver:** Executes the generated SQL to enforce the DQ rules. Clean, validated records are inserted into the `silver` schema, while failed records can be inspected with failure reasons.

---

## 🏗️ System Architecture & Class Diagram

The project is structured with a clear separation of concerns between the user interface, the AI agents, shared utilities, and the database integration layer.

```mermaid
classDiagram
    class StreamlitApp {
        +page_pipeline()
        +page_rules()
        +page_sql()
        +page_database()
        +page_logs()
        +_run_pipeline()
    }

    class LLM_Utility {
        +call_llm(prompt: str) str
        -_retry_call()
    }

    class SharedUtils {
        +extract_json_from_response(response: str) dict
        +quote_ident(name: str) str
        +qualified_table(schema, table_name, suffix) str
        +sanitize_table_name(raw_name: str) str
    }

    class DDLAgent {
        +extract_metadata(df: DataFrame) list
        +generate_ddl(table_name: str, metadata: list) dict
        +run_ddl_agent(df: DataFrame, table_name: str) dict
    }

    class DataQualityAgent {
        +_profile_dataframe(df: DataFrame) list
        +generate_dq_rules(df: DataFrame, table_name: str) dict
        +run_dq_agent(df: DataFrame, table_name: str) dict
    }

    class SQLAgent {
        +generate_sql_queries(table_name, rules, metadata) dict
        +run_sql_agent(table_name, rules, metadata) dict
    }

    class DatabaseLayer {
        +get_connection()
        +test_connection() tuple
        +ensure_schemas()
        +execute_ddl(bronze_ddl, silver_ddl) dict
        +ingest_to_bronze(df, table_name) dict
        +promote_to_silver(sql_query) dict
        +get_layer_stats(stats_sql) dict
        +run_custom_sql(query) tuple
    }

    StreamlitApp --> DDLAgent : Invokes
    StreamlitApp --> DataQualityAgent : Invokes
    StreamlitApp --> SQLAgent : Invokes
    StreamlitApp --> DatabaseLayer : Executes actions
    StreamlitApp --> SharedUtils : Uses

    DDLAgent --> LLM_Utility : Uses
    DDLAgent --> SharedUtils : Uses
    DataQualityAgent --> LLM_Utility : Uses
    DataQualityAgent --> SharedUtils : Uses
    SQLAgent --> LLM_Utility : Uses
    SQLAgent --> SharedUtils : Uses
```

---

## ⚙️ Setup & Installation

### 1. Clone & Install Dependencies
Ensure you have Python 3.10+ installed, then create a virtual environment and install the requirements:
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` in the root directory and fill in your database credentials and LLM API key:

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `groq` | One of `groq`, `gemini`, `nim`, `openai`, `claude`, `mistral`, `ollama` |
| `GROQ_API_KEY` | — | Your Groq API key (when using Groq) |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Optional Groq model override |
| `GEMINI_API_KEY` | — | Your Google Gemini API key (when using Gemini) |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Optional Gemini model override |
| `POSTGRES_HOST` | `localhost` | PostgreSQL host |
| `POSTGRES_PORT` | `5432` | PostgreSQL port |
| `POSTGRES_USER` | `postgres` | DB username |
| `POSTGRES_PASSWORD` | `postgres` | DB password |
| `POSTGRES_DB` | `dq_pipeline` | Database name |
| `BRONZE_SCHEMA` | `bronze` | Schema name for raw ingested data |
| `SILVER_SCHEMA` | `silver` | Schema name for validated data |

### 3. Run the Application
Ensure PostgreSQL is running, then launch the Streamlit UI:
```powershell
.\.venv\Scripts\activate
streamlit run app.py
```
The application will be available in your browser at `http://localhost:8501`.

---

## 📂 Project Structure

```text
DataSentinel-AI-LLM-Powered-Data-Quality-Pipeline/
├── app.py                     ← Streamlit User Interface
├── agents/
│   ├── ddl_agent.py           ← DDL Generator (schema extraction + table creation)
│   ├── dq_agent.py            ← Data Quality agent (Pydantic rule generation)
│   └── sql_agent.py           ← SQL Query agent (Bronze→Silver migration logic)
├── database/
│   └── db.py                  ← PostgreSQL engine (psycopg2 + SQLAlchemy)
├── utils/
│   ├── json_parser.py         ← Robust JSON extraction for LLM responses
│   ├── llm.py                 ← Multi-provider LLM wrapper with retries
│   └── sql_utils.py           ← Safe PostgreSQL identifier quoting & sanitization
├── tests/
│   └── test_utils_and_agents.py ← Unit tests for utilities & agent helpers
├── requirements.txt           ← Python dependencies
├── .env.example               ← Environment variable template
└── README.md                  ← Project Documentation
```

---

## 🗄️ Verifying Data in PostgreSQL (`psql`)

Connect to the database:
```sql
psql -U postgres -d dq_pipeline
```

List Bronze and Silver tables:
```sql
\dt bronze.*
\dt silver.*
```

Compare row counts between layers (replace `your_table` with your dataset's table name):
```sql
SELECT
  (SELECT COUNT(*) FROM bronze.your_table_bronze) AS bronze_rows,
  (SELECT COUNT(*) FROM silver.your_table_silver) AS silver_rows;
```

Preview records from each layer:
```sql
SELECT * FROM bronze.your_table_bronze LIMIT 10;
SELECT * FROM silver.your_table_silver LIMIT 10;
```

Inspect table schemas:
```sql
\d bronze.your_table_bronze
\d silver.your_table_silver
```

---

## 🧪 Running Tests

Run the unit test suite (no API key or running PostgreSQL instance required):
```powershell
python -m unittest discover -s tests -v
```

---

## 🧠 Authors

**Hitesh Warhate**  
B.Tech IT | Backend Developer | AI & Data Enthusiast

**Yash Shinde**  
B.Tech IT | LLM Engineer | AI & Data Enthusiast
