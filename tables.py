import pandas as pd
import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus

# Load environment variables from .env file
load_dotenv()
def process_excel_to_sql(file_path):
# Database configuration
    DB_USER = "root"  # Default MySQL username
    DB_PASS = "mysql@123"  # Your MySQL password
    DB_HOST = "localhost"
    DB_NAME = "tab"  # Database name
    DB_PORT="3306"

    # Create database connection string with escaped password
    DATABASE_URL = f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASS)}@{DB_HOST}/{DB_NAME}"

    try:
        # Create the database engine
        engine = create_engine(DATABASE_URL)
        
        # Test the connection
        with engine.connect() as conn:
            print("✅ Successfully connected to MySQL database!")
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        exit(1)

    # Initialize LangChain with Google Generative AI
    llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0)

    # Read all sheets from Excel file
    tables = pd.read_excel(file_path, sheet_name=None)

    # Process each table
    for table_name, df in tables.items():
        records = df.to_dict(orient="records")
        
        # Create prompt for SQL generation
        prompt = f"""
        Generate SQL statements for table "{table_name}":
        1. First add: DROP TABLE IF EXISTS {table_name};
        2. Then add CREATE TABLE statement
        3. Then add INSERT INTO statements for the first 3 rows

        Table data:
        {records}
        
        Return only SQL statements without any markdown formatting or comments.
        """

        try:
            # Generate SQL statements using LLM
            chat = llm.invoke([HumanMessage(content=prompt)])
            if isinstance(chat.content, str):
                sql_script = chat.content.strip()
            else:
                sql_script = str(chat.content).strip()
                
            print(f"\n=== Processing table: {table_name} ===")
            print(sql_script)
            
            # Clean the SQL - remove markdown formatting
            sql_script = sql_script.replace('```sql', '').replace('```', '')
            
            # Execute SQL statements
            with engine.begin() as conn:
                # First drop the table if it exists
                conn.execute(text(f"DROP TABLE IF EXISTS {table_name}"))
                
                for stmt in sql_script.split(";"):
                    stmt = stmt.strip()
                    if stmt and not stmt.startswith('--'):
                        conn.execute(text(stmt))
                print(f"✅ Table '{table_name}' successfully created and populated!")
        except Exception as e:
            print(f"❌ Error processing table '{table_name}': {e}")