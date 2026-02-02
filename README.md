# Analyst AI: Multi-Agent Business Intelligence Chatbot

**Analyst AI** is a powerful, GenAI-driven data analysis platform that converts natural language business questions into actionable insights and visualizations. Built with a high-performance **Multi-Agent Architecture**, it automates the entire data lifecycle from ingestion to executive summary.

---

## 🚀 Installation & Setup

1.  **Clone the repository**:
    ```bash
    git clone <repository-url>
    cd Retail-InsightsWeb
    ```

2.  **Create a Virtual Environment** (Optional but recommended):
    ```bash
    python -m venv venv
    # Windows
    venv\Scripts\activate
    # Mac/Linux
    source venv/bin/activate
    ```

3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure Environment Variables**:
    - Copy `.env.example` to `.env`:
      ```bash
      cp .env.example .env
      # Or on Windows: copy .env.example .env
      ```
    - Open `.env` and add your API keys (Google Gemini or OpenAI).

5.  **Run the Application**:
    ```bash
    python app.py
    ```

---

## 🧠 Multi-Agent Pipeline

The application orchestrates 5 specialized agents to handle your data:

1.  **Expert Preprocessing Agent (ML-Ready)**: 
    - **Sanitization**: Strips metadata, fixes headers, and removes artifacts.
    - **Strict Typing**: Converts currency strings to Float64, standardizes Dates to ISO 8601.
    - **Data Quality**: Imputation (Median/Unknown), Outlier capping (IQR), and Logical validation (e.g. Price*Qty check).
    - **Output**: Saves as optimized **Parquet** for speed.
2.  **Retrieval Agent (RAG)**:
    - **Vector Search**: Uses **FAISS** + **SentenceTransformers** to index column names and categorical values.
    - **Context Injection**: Provides semantic context to the Insight Agent (e.g. correcting typos like "Noth" -> "North").
3.  **Query Understanding Agent**: 
    - Interprets natural language and translates it into a structured JSON intent.
4.  **Data Extraction Agent**: 
    - Generates and executes high-performance SQL on **DuckDB**.
    - **Parquet-Native**: Queries compressed columnar data directly for sub-second performance.
5.  **Validation Agent**: 
    - Cross-references query results against business intent.
6.  **Visualization Agent**: 
    - Generates dynamic charts (Bar, Line, Pie, Scatter) using **Matplotlib/Seaborn**.
7.  **Insight Generation Agent**: 
    - **Persona**: Acts as a Senior Retail Data Consultant.
    - **Structure**: Delivers Executive Summaries, Trends, and Strategic Recommendations.

---

## 🛠️ Technology Stack

-   **Frontend**: Modern Glassmorphism UI (HTML5, Vanilla CSS3, Lucide Icons).
-   **Backend**: Flask (Python) with Multi-Agent Logic.
-   **AI**: Google Gemini (1.5 Flash / Pro) via dynamic model discovery.
-   **Analytics Engine**: DuckDB (In-process OLAP database).
-   **Layer 3 Integration**: S3/GCS compatibility ready, local Parquet/CSV storage.
-   **Layer 4 Governance**: Intelligent prompt caching, fallback logic, and step-by-step agent tracking.

---

## 📂 Project Structure

-   `app.py`: Main orchestrator and API gateway.
-   `agents/`: Specialized logic for each AI agent.
-   `static/`: Assets, Glassmorphism CSS, and dynamic plots.
-   `templates/`: UI layouts.
-   `.env`: Configuration and Gemini API keys.
-   `requirements.txt`: Python dependency list.

---

## 📝 Usage Tips

-   **Upload**: Drag and drop any CSV (up to 200MB).
-   **Visualize**: Use keywords like "chart", "plot", or "trend" (e.g., *"Show me a chart of sales by month"*).
-   **Business Logic**: Ask complex questions (e.g., *"Which region has the lowest growth in Q4?"*).

---

## 🔮 Future Roadmap (Scale to 100GB+)

Based on the **ARCHITECTURE.md** plan, the system is designed to scale horizontally:
-   **Storage**: Migrate from local Parquet to **Delta Lake / S3** for TB-scale data.
-   **Compute**: Offload heavy processing from Pandas to **PySpark (Databricks)**.
-   **Vector DB**: Upgrade FAISS (In-memory) to **Pinecone/Milvus** for distributed retrieval.
-   **Governance**: Add **MLflow** for model tracking and data lineage.

