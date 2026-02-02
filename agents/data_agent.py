import duckdb
import pandas as pd
from .llm_service import LLMService

class DataExtractionAgent:
    def __init__(self):
        self.llm = LLMService()

    def run_analysis(self, file_path, user_query, intent, columns):
        """
        Generates and runs SQL using DuckDB.
        """
        # We need to escape backslashes for SQL
        table_path = file_path.replace('\\', '/')
        
        if not self.llm.is_configured():
            return self._fallback_execution(table_path, intent)

        # Get explicit duckdb types to guide the LLM
        schema_info = f"Columns: {columns}"
        try:
             # Force reading schema from PARQUET directly, not CSV sample
             dtypes_df = duckdb.query(f"DESCRIBE SELECT * FROM '{table_path}'").df()
             # Create a clear type map: "amount" -> "DOUBLE", "date" -> "VARCHAR"
             type_map = dtypes_df.set_index('column_name')['column_type'].to_dict()
             schema_info = f"EXACT COLUMN TYPES (DuckDB): {type_map}"
        except:
             pass

        prompt = f"""
        You are a Data Extraction Agent (SQL Expert).
        Generate a valid DuckDB SQL query to answer the user's question.
        
        Input File: '{table_path}' (Type: Parquet)
        {schema_info}
        
        User Question: "{user_query}"
        Intent: {intent}
        
        CRITICAL RULES (READ CAREFULLY):
        1. **Check the Schema Types above**:
           - If a column is `DOUBLE`, `BIGINT`, `DECIMAL`: **DO NOT** use `REPLACE()` or `CAST()`. Use the column name directly.
           - Example: `SUM("amount")` (Correct) vs `SUM(CAST(REPLACE("amount", '$', '') AS DECIMAL))` (WRONG - causes Binder Error).
           - Only use `REPLACE` if the column type is explicitly `VARCHAR` and you see symbols in the sample.
           
        2. **Dates**:
           - If valid DATE type, use directly.
           - If VARCHAR, cast simply: `CAST("date_col" AS DATE)`.
           
        3. **General**:
           - Double quote column names: "Column Name".
           - Return ONLY the raw SQL.
        """
        
        sql_query = self.llm.generate_content(prompt)
        sql_query = sql_query.replace('```sql', '').replace('```', '').strip()
        
        # Guard clause: If LLM returned an error message, don't try to run it as SQL
        if sql_query.startswith("Error"):
            return {"status": "error", "error": f"LLM Generation Failed: {sql_query}", "sql": "-- No SQL Generated"}
        if sql_query.startswith("API_KEY_MISSING") or sql_query.startswith("LLM_NOT_INSTALLED"):
            return self._fallback_execution(table_path, intent)
            
        try:
            # Execute with DuckDB
            result = duckdb.query(sql_query).df()
            return {"status": "success", "data": result, "sql": sql_query}
        except Exception as e:
            return {"status": "error", "error": str(e), "sql": sql_query}

    def _fallback_execution(self, table_path, intent):
        # Basic execution based on intent if no LLM
        try:
            cols = intent.get("target_columns", [])
            op = intent.get("operation", "NONE")
            
            if op != "NONE" and cols:
                sel = f"{op}({cols[0]})"
                query = f"SELECT {sel} FROM '{table_path}'"
            elif cols:
                query = f"SELECT {', '.join(cols)} FROM '{table_path}' LIMIT 5"
            else:
                query = f"SELECT * FROM '{table_path}' LIMIT 5"
                
            result = duckdb.query(query).df()
            return {"status": "success", "data": result, "sql": query}
        except Exception as e:
             return {"status": "error", "error": str(e)}
