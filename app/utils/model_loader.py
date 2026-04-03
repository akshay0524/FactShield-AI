from sentence_transformers import SentenceTransformer
from transformers import pipeline
import logging

from app.logger import get_logger

logger = get_logger(__name__)

class ModelLoader:
    _embedding_model = None
    _nli_model = None

    @classmethod
    def get_embedding_model(cls):
        if cls._embedding_model is None:
            logger.info("Loading embedding model: all-MiniLM-L6-v2 (Standard)...")
            try:
                # Reverted to all-MiniLM-L6-v2 for speed and consistency with documentation
                cls._embedding_model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
            except Exception as e:
                logger.error(f"Error loading embedding model: {e}")
                raise e
        return cls._embedding_model

    @classmethod
    def get_nli_model(cls):
        if cls._nli_model is None:
            logger.info("Loading NLI model: valhalla/distilbart-mnli-12-3 (Optimized)...")
            try:
                # Using zero-shot-classification pipeline with optimized settings
                # device=-1 forces CPU (safer for this env), but we can use threading
                # Using facebook/bart-large-mnli which is more stable and publicly available
                cls._nli_model = pipeline("zero-shot-classification", model="facebook/bart-large-mnli", device=-1)
            except Exception as e:
                logger.error(f"Error loading NLI model: {e}")
                raise e
        return cls._nli_model
