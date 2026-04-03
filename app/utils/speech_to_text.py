import os
import io
import tempfile
from dotenv import load_dotenv
from groq import Groq
import soundfile as sf
import numpy as np
import logging
from typing import Optional, Tuple

load_dotenv()
logger = logging.getLogger(__name__)

class SpeechToTextConverter:
    """
    Convert speech/audio to text using Groq Whisper API
    """
    
    def __init__(self):
        self.api_key = os.getenv('GROQ_API_KEY')
        self.client = None
        self.is_available = False
        
        if not self.api_key:
            logger.warning("⚠️ GROQ_API_KEY not found - speech-to-text unavailable")
            return
        
        try:
            self.client = Groq(api_key=self.api_key)
            self.is_available = True
            logger.info("✅ Groq Whisper API initialized for speech-to-text")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Groq Whisper: {e}")
            self.is_available = False
    
    def transcribe_audio_file(self, audio_file_path: str, language: str = "en") -> dict:
        """
        Transcribe audio file to text using Groq Whisper
        
        Args:
            audio_file_path: Path to audio file (mp3, wav, m4a, etc.)
            language: Language code (en, es, fr, etc.)
        
        Returns:
            dict with transcription, confidence, and metadata
        """
        if not self.is_available:
            return {
                'status': 'unavailable',
                'text': '',
                'error': 'Speech-to-text service not available'
            }
        
        try:
            logger.info(f"🎤 Transcribing audio file: {audio_file_path}")
            
            # Open and read the audio file
            with open(audio_file_path, "rb") as audio_file:
                # Call Groq Whisper API
                transcription = self.client.audio.transcriptions.create(
                    file=(os.path.basename(audio_file_path), audio_file.read()),
                    model="whisper-large-v3",  # Best Whisper model on Groq
                    language=language,
                    response_format="verbose_json",  # Get detailed response
                    temperature=0.0  # Deterministic output
                )
            
            # Extract transcription text
            text = transcription.text.strip()
            
            logger.info(f"✅ Transcription successful ({len(text)} chars)")
            
            return {
                'status': 'success',
                'text': text,
                'language': transcription.language if hasattr(transcription, 'language') else language,
                'duration': transcription.duration if hasattr(transcription, 'duration') else None,
                'segments': transcription.segments if hasattr(transcription, 'segments') else [],
                'confidence': self._calculate_confidence(transcription)
            }
            
        except Exception as e:
            logger.error(f"❌ Transcription error: {e}")
            return {
                'status': 'error',
                'text': '',
                'error': str(e)
            }
    
    def transcribe_audio_bytes(self, audio_bytes: bytes, filename: str = "audio.wav", language: str = "en") -> dict:
        """
        Transcribe audio from bytes (for Streamlit uploads)
        
        Args:
            audio_bytes: Audio file as bytes
            filename: Name for temporary file
            language: Language code
        
        Returns:
            dict with transcription
        """
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(filename)[1]) as tmp_file:
                tmp_file.write(audio_bytes)
                tmp_path = tmp_file.name
            
            # Transcribe the temporary file
            result = self.transcribe_audio_file(tmp_path, language)
            
            # Clean up
            os.unlink(tmp_path)
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error processing audio bytes: {e}")
            return {
                'status': 'error',
                'text': '',
                'error': str(e)
            }
    
    def transcribe_live_recording(self, audio_array: np.ndarray, sample_rate: int = 16000) -> dict:
        """
        Transcribe live audio recording from numpy array
        
        Args:
            audio_array: Audio data as numpy array
            sample_rate: Sample rate (Hz)
        
        Returns:
            dict with transcription
        """
        try:
            # Create temporary WAV file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp_file:
                sf.write(tmp_file.name, audio_array, sample_rate)
                tmp_path = tmp_file.name
            
            # Transcribe
            result = self.transcribe_audio_file(tmp_path)
            
            # Clean up
            os.unlink(tmp_path)
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error processing live recording: {e}")
            return {
                'status': 'error',
                'text': '',
                'error': str(e)
            }
    
    def _calculate_confidence(self, transcription) -> float:
        """
        Calculate average confidence from transcription segments
        """
        try:
            if hasattr(transcription, 'segments') and transcription.segments:
                confidences = []
                for segment in transcription.segments:
                    if hasattr(segment, 'avg_logprob'):
                        # Convert log probability to confidence (0-1)
                        confidence = np.exp(segment.avg_logprob)
                        confidences.append(confidence)
                
                if confidences:
                    return float(np.mean(confidences))
            
            return 0.9  # Default high confidence if no segments
            
        except Exception as e:
            logger.warning(f"Could not calculate confidence: {e}")
            return 0.8

# Global instance
speech_to_text = SpeechToTextConverter()
