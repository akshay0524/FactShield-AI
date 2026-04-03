import nltk
from nltk.tokenize import sent_tokenize
import logging

from app.logger import get_logger

logger = get_logger(__name__)

# Ensure NLTK data is downloaded
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    logger.info("Downloading NLTK punkt tokenizer...")
    nltk.download('punkt')
    nltk.download('punkt_tab')

def segment_text(text: str) -> list[str]:
    """
    Split text into sentences using NLTK's sentence tokenizer.
    """
    try:
        sentences = sent_tokenize(text)
        return [s.strip() for s in sentences if s.strip()]
    except Exception as e:
        logger.error(f"Error during sentence segmentation: {e}")
        # Fallback split
        return [s.strip() for s in text.replace('!', '.').replace('?', '.').split('.') if s.strip()]
                                                      