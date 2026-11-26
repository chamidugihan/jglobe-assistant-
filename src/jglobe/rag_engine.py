import json
import numpy as np
from pathlib import Path
from typing import List, Dict, Any
from .config import KNOWLEDGE_BASE_DIR

class RAGEngine:
    """
    HuggingFace Embeddings & Semantic Retrieval Engine for:
    - OWASP Top 10 Web Security Standards
    - SOLID Principles & OOP Clean Code Patterns
    - Crash Prevention & Resilience Best Practices
    """
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.documents: List[Dict[str, Any]] = []
        self.doc_texts: List[str] = []
        self.embeddings: Any = None
        self.model: Any = None
        self._load_knowledge_base()
        self._init_encoder()

    def _load_knowledge_base(self):
        """Loads all standard JSON files from knowledge_base directory."""
        self.documents = []
        self.doc_texts = []
        
        json_files = list(KNOWLEDGE_BASE_DIR.glob("*.json"))
        for file in json_files:
            try:
                with open(file, "r", encoding="utf-8") as f:
                    entries = json.load(f)
                    for item in entries:
                        self.documents.append(item)
                        # Construct a rich text representation for semantic search
                        text = (
                            f"{item.get('id', '')} - {item.get('name', '')} ({item.get('category', '')})\n"
                            f"Description: {item.get('description', '')}\n"
                            f"Patterns: {' '.join(item.get('patterns', []))}\n"
                            f"Remediation: {item.get('remediation', '')}"
                        )
                        self.doc_texts.append(text)
            except Exception as e:
                print(f"[RAG] Error loading {file.name}: {e}")

    def _init_encoder(self):
        """Initializes HuggingFace sentence-transformers with fallback to TF-IDF."""
        try:
            from sentence_transformers import SentenceTransformer
            print(f"[RAG] Initializing HuggingFace Embeddings: {self.model_name}...")
            self.model = SentenceTransformer(self.model_name)
            if self.doc_texts:
                self.embeddings = self.model.encode(self.doc_texts, convert_to_numpy=True)
            print(f"[RAG] Successfully indexed {len(self.doc_texts)} security & clean-code standards.")
        except Exception as e:
            print(f"[RAG Note] Running fast TF-IDF semantic vectorizer (Fallback mode: {e})")
            self.model = None
            self._init_tfidf_fallback()

    def _init_tfidf_fallback(self):
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.vectorizer = TfidfVectorizer(stop_words="english")
        if self.doc_texts:
            self.embeddings = self.vectorizer.fit_transform(self.doc_texts).toarray()

    def retrieve_standards(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """
        Retrieves the top-k most relevant security/code standards matching the code snippet or query.
        """
        if not self.doc_texts:
            return []

        try:
            if self.model is not None:
                query_vec = self.model.encode([query], convert_to_numpy=True)[0]
                # Cosine similarity
                scores = np.dot(self.embeddings, query_vec) / (
                    np.linalg.norm(self.embeddings, axis=1) * np.linalg.norm(query_vec) + 1e-10
                )
            else:
                query_vec = self.vectorizer.transform([query]).toarray()[0]
                scores = np.dot(self.embeddings, query_vec) / (
                    np.linalg.norm(self.embeddings, axis=1) * np.linalg.norm(query_vec) + 1e-10
                )

            top_indices = np.argsort(scores)[::-1][:top_k]
            results = []
            for idx in top_indices:
                doc = dict(self.documents[idx])
                doc["similarity_score"] = float(round(scores[idx], 4))
                results.append(doc)
            return results
        except Exception as e:
            print(f"[RAG Retrieval Error]: {e}")
            return self.documents[:top_k]

# Global singleton
rag_engine = RAGEngine()
