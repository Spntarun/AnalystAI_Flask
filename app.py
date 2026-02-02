from flask import Flask, render_template, request, jsonify, session
import os
import pandas as pd
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

# Import our agents
from agents.query_agent import QueryAgent
from agents.data_agent import DataExtractionAgent
from agents.validation_agent import ValidationAgent
from agents.insight_agent import InsightAgent
from agents.preprocessing_agent import PreprocessingAgent
from agents.retrieval_agent import RetrievalAgent

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'super_secret_key_for_demo')
app.config['UPLOAD_FOLDER'] = os.path.join(os.getcwd(), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024  # 200MB max

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Global Error Handlers
@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({'error': 'File is too large. Maximum limit is 200MB.'}), 413

@app.errorhandler(500)
def internal_server_error(error):
    return jsonify({'error': 'Internal Server Error. Check terminal logs.'}), 500

@app.errorhandler(404)
def not_found_error(error):
    return jsonify({'error': 'Resource not found.'}), 404

# Initialize Agents
query_agent = QueryAgent()
data_agent = DataExtractionAgent()
val_agent = ValidationAgent()
insight_agent = InsightAgent()
process_agent = PreprocessingAgent()
retrieval_agent = RetrievalAgent() # New RAG Agent

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    print("DEBUG: Upload request received")
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file:
        try:
            filename = secure_filename(file.filename)
            if not filename: filename = "uploaded_file.csv"
            
            raw_filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            print(f"DEBUG: Saving raw file to '{raw_filepath}'") 
            file.save(raw_filepath)
            
            # --- AGENT STEP: PRE-PROCESSING with RETRIEVAL INDEXING ---
            print("DEBUG: Starting Pre-processing Agent...")
            process_result = process_agent.process(raw_filepath, retrieval_agent)
            
            if not process_result['success']:
                print(f"DEBUG: Preprocessing failed: {process_result.get('error')}")
                return jsonify({'error': f"Preprocessing Failed: {process_result.get('error')}"}), 500
                
            # Use the PROCESSED PARQUET file for all future steps
            final_filepath = process_result['filepath']
            columns = process_result['columns']
            summary = process_result['summary']
            
            # Store context in session
            session['filepath'] = final_filepath
            session['columns'] = columns
            session['filename'] = filename
            
            print(f"DEBUG: Preprocessing done. Summary: {summary}")
            return jsonify({
                'success': True, 
                'filename': filename, 
                'columns': columns,
                'summary': summary
            })
            
        except Exception as e:
            print(f"DEBUG: Exception during upload processing: {str(e)}")
            return jsonify({'error': f"Processing Error: {str(e)}"}), 500
    else:
        return jsonify({'error': 'Invalid file state.'}), 400

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_message = data.get('message')
    
    filepath = session.get('filepath')
    columns = session.get('columns')
    
    if not filepath or not os.path.exists(filepath):
        return jsonify({'response': "⚠️ Please upload a CSV file first."})
        
    steps = []
    
    # 1. Retrieval (RAG)
    steps.append("Retrieval Agent: Context Search")
    context_matches = retrieval_agent.retrieve(user_message, top_k=3)
    steps.append(f"Retrieval Found: {[m['text'] for m in context_matches]}")

    # 2. Query Understanding (with Context)
    steps.append("Query Agent: Analyze Intent")
    intent = query_agent.understand_intent(user_message, columns, retrieval_agent)
    
    # 3. Data Extraction (SQL)
    steps.append("Data Agent: Generate & Run SQL")
    # Note: extraction_result['sql'] will now target the parquet file
    extraction_result = data_agent.run_analysis(filepath, user_message, intent, columns)
    
    # 4. Validation
    steps.append("Validation Agent: Verify Confidence")
    validation = val_agent.validate(extraction_result, intent)
    
    # 5. Visualization (Conditional)
    plot_filename = None
    viz_intent = intent.get("visualize", False)
    
    if validation['valid'] and viz_intent:
        steps.append("Visualization Agent: Generate Chart")
        from agents.visualization_agent import VisualizationAgent
        viz_agent = VisualizationAgent(app.static_folder)
        plot_name = viz_agent.generate_plot(extraction_result['data'].copy(), intent)
        if plot_name:
             plot_filename = f"static/plots/{plot_name}"
    
    # 6. Insight Generation (with Context)
    steps.append("Insight Agent: Generate Summary")
    if validation['valid']:
        response_text = insight_agent.generate_insight(
            user_message, 
            extraction_result['data'], 
            validation,
            context_matches
        )
    else:
        response_text = f"❌ Analysis Failed: {validation.get('reason')} - {validation.get('details', '')}"

    return jsonify({
        'response': response_text,
        'steps': steps,
        'intent': intent,
        'sql': extraction_result.get('sql', 'N/A'),
        'image_url': plot_filename
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
