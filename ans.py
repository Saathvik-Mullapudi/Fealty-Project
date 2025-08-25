import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus
import pandas as pd

# Load environment variables
load_dotenv()

def get_db_connection():
    DB_USER = "root"
    DB_PASS = "mysql@123"
    DB_HOST = "localhost"
    DB_NAME = "tab"
    DB_PORT = "3306"
    
    DATABASE_URL = f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASS)}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    return create_engine(DATABASE_URL)

def get_table_schema():
    """Get the schema of all tables in the database"""
    engine = get_db_connection()
    schemas = {}
    
    with engine.connect() as conn:
        # Get list of tables
        tables = conn.execute(text("SHOW TABLES"))
        for table in tables:
            table_name = table[0]
            # Get schema for each table
            schema = conn.execute(text(f"DESCRIBE {table_name}"))
            schemas[table_name] = [row for row in schema]
    
    return schemas

def process_question(user_question: str) -> dict:
    """Process user question and return the answer"""
    try:
        # Initialize Gemini
        llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0)
        
        # Get database schema
        schemas = get_table_schema()
        
        # Create context for the AI
        schema_context = "Database tables and their structures:\n"
        for table, columns in schemas.items():
            schema_context += f"\nTable: {table}\n"
            schema_context += "Columns:\n"
            for col in columns:
                schema_context += f"- {col[0]} ({col[1]})\n"
        
        # Create prompt for SQL generation
        prompt = f"""
        Given the following database schema:
        {schema_context}
        
        Question: {user_question}
        
        1. First, generate the SQL query to answer this question
        2. Then, execute the query and explain the results in natural language
        
        Generate only the SQL query first, then I will execute it and provide the results for your explanation.
        """
        
        # Get SQL query from AI
        response = llm.invoke([HumanMessage(content=prompt)])
        sql_query = str(response.content).strip()
        
        # Clean up SQL query - extract only the SQL part
        sql_query = sql_query.split(';')[0]  # Get first statement
        sql_query = sql_query.replace('```sql', '').replace('```', '').strip()
        
        # Execute query
        engine = get_db_connection()
        with engine.connect() as conn:
            result = conn.execute(text(sql_query))
            rows = [row._asdict() for row in result]
        
        # Convert results to DataFrame for better display
        df = pd.DataFrame(rows)
        
        # Get AI to explain results
        explain_prompt = f"""
        The query results are:
        {df.to_string() if not df.empty else 'No results found'}
        
        Please explain these results in a clear, natural way that answers the original question:
        {user_question}
        """
        
        explanation = llm.invoke([HumanMessage(content=explain_prompt)])
        
        return {
            "sql_query": sql_query,
            "results": df,
            "explanation": str(explanation.content)
        }
        
    except Exception as e:
        return {
            "error": str(e),
            "sql_query": sql_query if 'sql_query' in locals() else None
        }

# Function to be called from Streamlit
def answer_question(question: str) -> dict:
    return process_question(question)
