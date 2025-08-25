# app.py
import streamlit as st
import os
from tables import process_excel_to_sql
from ans import answer_question
import pandas as pd

st.set_page_config(page_title="Excel to SQL Uploader", layout="centered")

st.title("📊 Upload Excel and Generate SQL Tables")

# File upload section
uploaded_file = st.file_uploader("Upload your Excel file", type=["xlsx"])

if uploaded_file is not None:
    # Save file temporarily
    temp_file_path = os.path.join("temp_uploaded.xlsx")
    with open(temp_file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    st.success("✅ File uploaded successfully!")

    if st.button("Process and Insert into MySQL"):
        with st.spinner("Processing with Gemini and inserting into MySQL..."):
            try:
                process_excel_to_sql(temp_file_path)
                st.success("✅ All tables created and data inserted!")
            except Exception as e:
                st.error(f"❌ Error: {e}")

# Query section
st.markdown("---")
st.subheader("🔍 Query Your Data")
user_query = st.text_area(
    "Enter your question about the data:", 
    placeholder="Example: Show me all students in Grade 10",
    help="Ask questions about students, classes, marks, etc."
)

if st.button("Get Answer"):
    if user_query:
        with st.spinner("Analyzing your question..."):
            try:
                result = answer_question(user_query)
                
                if "error" in result:
                    st.error(f"❌ Error: {result.get('error')}")
                    if result.get('sql_query'):
                        st.code(result['sql_query'], language='sql')
                else:
                    # Show the SQL query
                    st.subheader("🔍 SQL Query")
                    st.code(result.get('sql_query', ''), language='sql')
                    
                    # Show the results
                    st.subheader("📊 Results")
                    st.dataframe(result.get('results', pd.DataFrame()))
                    
                    # Show the explanation
                    st.subheader("📝 Explanation")
                    st.write(result.get('explanation', ''))
            except Exception as e:
                st.error(f"❌ Error processing your question: {str(e)}")
    else:
        st.warning("Please enter a question first.")