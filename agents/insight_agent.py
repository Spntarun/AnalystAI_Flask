from .llm_service import LLMService

class InsightAgent:
    def __init__(self):
        self.llm = LLMService()

    def generate_insight(self, user_query, result_df, validation, context_matches=None):
        """
        Generates executive summary/insights from the dataframe + RAG Context.
        """
        if not validation["valid"]:
            return f"I could not generate an insight because the analysis failed: {validation.get('reason')}"
            
        data_summary = result_df.to_string() 
        if len(data_summary) > 5000:
            data_summary = data_summary[:5000] + "\n...(truncated)..."

        context_str = ""
        if context_matches:
            context_str = "\nRelevant Business Context (RAG):\n"
            for m in context_matches:
                context_str += f"- {m['text']} ({m['metadata'].get('type')})\n"

        if not self.llm.is_configured():
            return f"**Analysis Result:**\n\n{result_df.head(10).to_markdown()}"

        prompt = f"""
        You are a Senior Retail Data Consultant & Business Intelligence Expert.
        (Personas: Experience of a Chief Data Officer + Precision of a Statistician).
        
        Your Goal: Translate the raw stats below into HIGH-VALUE BUSINESS STRATEGY.
        
        User Question: "{user_query}"
        
        Detailed Data Result:
        {data_summary}
        
        {context_str}
        
        OUTPUT FORMAT (Strict Markdown):
        
        ### 📊 Executive Summary
        *(One powerful sentence answering the user's intent directly)*
        
        ### 🔍 Deep Dive Analysis
        - **Trend Identification**: (Use words like 'Correlation', 'Seasonality', 'Spike', 'Plateau')
        - **Data Discrepancies**: (Mention if any values seem unusual or outliers)
        - **Attribution**: (Infer *why* - e.g. "Low sales in North may indicate supply chain constraints or seasonality")
        
        ### 💡 Strategic Recommendations
        1. **Immediate Action**: (What should the business do *today*?)
        2. **Long-term Strategy**: (Inventory planning, marketing focus, etc.)
        
        *Confidence Score: High/Medium/Low (Based on data sample size)*
        """
        
        insight = self.llm.generate_content(prompt)
        return insight
