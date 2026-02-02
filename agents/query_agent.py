import json
import re
from .llm_service import LLMService

class QueryAgent:
    def __init__(self):
        self.llm = LLMService()

    def understand_intent(self, user_query, columns, retrieval_agent=None):
        """
        Converts English query to structured intent with Entity Injection.
        """
        if not self.llm.is_configured():
            return self._fallback_intent(user_query, columns)

        # 1. Retrieve Context (Entity Linking)
        retrieved_info = ""
        if retrieval_agent:
            matches = retrieval_agent.retrieve(user_query, top_k=5)
            if matches:
                 retrieved_info = "\nRelevant Entities specific to this dataset:\n"
                 for m in matches:
                     meta = m['metadata']
                     if meta['type'] == 'value':
                         retrieved_info += f"- '{m['text']}' is a value in column '{meta['column']}'\n"
                     elif meta['type'] == 'column':
                         retrieved_info += f"- '{m['text']}' matches a known column name.\n"

        # 2. Construct Prompt
        prompt = f"""
        You are a Query Understanding Agent.
        Convert the user's question into a structured JSON for Data Analysis.
        
        Available Columns: {columns}
        {retrieved_info}
        
        User Question: "{user_query}"
        
        Return ONLY valid JSON with keys:
        - "type": "aggregation" | "filter" | "lookup" | "calculation" | "general"
        - "target_columns": [list of columns mentioned]
        - "filters": [ {{ "column": "name", "operator": ">", "value": "exact_value_from_entities" }}, ... ]
        - "group_by": [group columns]
        - "operation": "SUM" | "AVG" | "COUNT" | "MAX" | "MIN" | "NONE"
        - "visualize": true | false
        - "plot_type": "bar" | "line" | "pie" | "scatter" | "auto"
        - "description": "Brief description"
        
        Important: Use the 'Relevant Entities' to correct specific values (e.g. if user says 'Noth', use 'North').
        """

        response_text = self.llm.generate_content(prompt)
        clean_json = response_text.replace('```json', '').replace('```', '').strip()
        
        try:
            return json.loads(clean_json)
        except json.JSONDecodeError:
            return {"error": "Failed to parse intent", "raw": response_text}

    def _fallback_intent(self, query, columns):
        query = query.lower()
        intent = {
            "type": "general",
            "target_columns": [],
            "operation": "NONE",
            "description": "Fallback analysis"
        }
        if "sum" in query or "total" in query: intent["operation"] = "SUM"
        elif "average" in query: intent["operation"] = "AVG"
        return intent
