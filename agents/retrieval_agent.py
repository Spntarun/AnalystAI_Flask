import os
import faiss
import numpy as np
import pandas as pd
# from sentence_transformers import SentenceTransformer # Moved inside for lazy loading

class RetrievalAgent:
    def __init__(self):
        self.index = None
        self.doc_map = {} # ID -> {text, type, metadata}
        self.model_name = 'all-MiniLM-L6-v2'
        self.model = None
        
        # Lazy load model
        try:
            print("Retrieval Agent: Loading Sentence Transformer...")
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(self.model_name)
            print("Retrieval Agent: Sentence Transformer loaded.")
        except Exception as e:
            print(f"Retrieval Agent WARNING: Failed to load Sentence Transformer (likely OOM). Retrieval will be disabled. Error: {e}")
            self.model = None

    def build_index(self, documents):
        """
        documents: List of dicts {'text': str, 'metadata': dict}
        """
        if not self.model or not documents:
            return
            
        print(f"Retrieval Agent: Indexing {len(documents)} items...")
        
        texts = [doc['text'] for doc in documents]
        embeddings = self.model.encode(texts)
        
        # FAISS Index
        d = embeddings.shape[1]
        self.index = faiss.IndexFlatL2(d)
        self.index.add(np.array(embeddings))
        
        # Map IDs
        self.doc_map = {i: doc for i, doc in enumerate(documents)}
        print("Retrieval Agent: Indexing complete.")

    def retrieve(self, query, top_k=5):
        if not self.index or not self.model:
            return []
            
        query_vec = self.model.encode([query])
        distances, indices = self.index.search(np.array(query_vec), top_k)
        
        results = []
        for idx in indices[0]:
            if idx != -1:
                results.append(self.doc_map[idx])
                
        return results

    def process_categorical_columns(self, df):
        """
        Extracts unique categorical values for indexing.
        """
        docs = []
        
        # Index Column Names
        for col in df.columns:
            docs.append({
                "text": col, 
                "metadata": {"type": "column", "value": col}
            })
            
        # Index Unique Values (limit to avoid explosion)
        cat_cols = df.select_dtypes(include=['object', 'category']).columns
        
        for col in cat_cols:
            unique_vals = df[col].dropna().unique()
            # If cardinality is too high (>1000), skip to avoid noise or performance hit
            if len(unique_vals) < 1000:
                for val in unique_vals:
                    val_str = str(val)
                    if len(val_str) > 2: # Skip tiny garbage
                        docs.append({
                            "text": val_str,
                            "metadata": {"type": "value", "column": col, "value": val_str}
                        })
                        
        self.build_index(docs)
