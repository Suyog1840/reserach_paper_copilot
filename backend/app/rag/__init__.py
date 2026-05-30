"""
RAG pipeline: chunking, embedding, FAISS storage, and retrieval.

Designed as an abstraction layer so FAISS can be swapped for Qdrant
without changing the retriever interface.
"""
