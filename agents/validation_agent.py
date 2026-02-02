class ValidationAgent:
    def validate(self, result_dict, intent):
        """
        Validates the output from the Data Extraction Agent.
        checks for:
        1. Execution Errors
        2. Empty Results
        3. Alignment with Intent (e.g. if intent was aggregation, did we get a single number?)
        """
        if result_dict["status"] == "error":
            return {"valid": False, "reason": "SQL Execution Error", "details": result_dict["error"]}
            
        df = result_dict["data"]
        
        # Check 1: Empty Data
        if df is None or df.empty:
             return {"valid": True, "warning": "Query returned no results (empty set).", "confidence": "Low"}
        
        # Check 2: Nulls in single-row result (common in bad aggregations)
        if len(df) == 1 and df.iloc[0].isnull().all():
             return {"valid": False, "reason": "Result contains only NULL values.", "confidence": "Zero"}

        # Check 3: Intent Alignment
        operation = intent.get("operation", "NONE")
        if operation in ["SUM", "AVG", "COUNT", "MAX", "MIN"]:
            # Expecting detailed aggregation?
            if len(df) > 100:
                 return {"valid": True, "warning": f"Requested {operation} but got many rows ({len(df)}). Review SQL.", "confidence": "Medium"}

        return {"valid": True, "confidence": "High", "rows": len(df)}
