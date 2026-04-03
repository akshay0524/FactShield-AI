import os
from dotenv import load_dotenv

load_dotenv()


from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from app.pipeline import FactCheckPipeline
from app.evaluator import Evaluator
import uvicorn
import logging
import shutil
import tempfile
from app.utils.speech_to_text import speech_to_text

from app.logger import get_logger

logger = get_logger(__name__)

import threading

app = FastAPI(title="FactCheckMiddleware", version="1.0.0")

# Global state
pipeline = None
model_loading_thread = None
loading_error = None

def load_models():
    global pipeline, loading_error
    try:
        logger.info("Starting model loading in background thread...")
        pipeline = FactCheckPipeline()
        logger.info("Models loaded successfully!")
    except Exception as e:
        logger.error(f"Failed to load models: {e}")
        loading_error = str(e)

@app.on_event("startup")
async def startup_event():
    global model_loading_thread
    model_loading_thread = threading.Thread(target=load_models, daemon=True)
    model_loading_thread.start()

class TextRequest(BaseModel):
    text: str

class CheckResponse(BaseModel):
    text: str
    truth_score: int
    level: str
    score_breakdown: list = []
    issues: list = []
    sentence_analysis: list = []

@app.get("/health")
async def health_check():
    """Check if the service is ready."""
    if pipeline is not None:
        return {"status": "ready", "message": "Service is online"}
    elif loading_error:
        raise HTTPException(status_code=500, detail=f"Model loading failed: {loading_error}")
    else:
        raise HTTPException(status_code=503, detail="Models are still loading...")

@app.post("/check", response_model=CheckResponse)
async def check_hallucinations(request: TextRequest):
    """
    Check input text for hallucinations.
    """
    global pipeline
    if pipeline is None:
        if loading_error:
             raise HTTPException(status_code=500, detail=f"Model loading failed: {loading_error}")
        raise HTTPException(status_code=503, detail="Models are actively loading in the background. Please wait a moment.")
    
    try:
        # Extract text from request
        text = request.text
        
        # Run full pipeline for all text
        # No more fast-paths that bypass semantic verification
        report = pipeline.process(text)
        return report
    except Exception as e:
        logger.error(f"Error processing request: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/check/image")
async def check_image(file: UploadFile = File(...)):
    """
    Check image text for hallucinations.
    Extracts text from image and verifies using FactShield pipeline.
    """
    global pipeline
    if pipeline is None:
        if loading_error:
             raise HTTPException(status_code=500, detail=f"Model loading failed: {loading_error}")
        raise HTTPException(status_code=503, detail="Models are actively loading in the background. Please wait a moment.")
    
    try:
        # Read image bytes
        image_bytes = await file.read()
        
        # Process image
        report = pipeline.process_image(image_bytes)
        
        return report
    except Exception as e:
        logger.error(f"Error processing image: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/evaluate")
async def evaluate_dataset():
    """
    Run evaluation on the test dataset.
    """
    try:
        evaluator = Evaluator()
        results = evaluator.evaluate()
        return results
    except Exception as e:
        logger.error(f"Error running evaluation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health/models")
async def health_models():
    """
    Check status of all loaded models.
    """
    if pipeline is None:
        raise HTTPException(status_code=503, detail="Pipeline not loaded")
    
    groq_enabled = False
    if pipeline.factual_checker and hasattr(pipeline.factual_checker, '_groq_fact_checker'):
        groq_enabled = pipeline.factual_checker._groq_fact_checker.is_available

    status = {
        "pipeline": "loaded",
        "groq_enabled": groq_enabled,
        "oracle_manager": pipeline.oracle_manager is not None,
        "factual_checker": "loaded",
        "citation_checker": "loaded",
        "contradiction_checker": "loaded"
    }
    return status

@app.get("/admin/oracle/pending")
async def get_pending_oracle():
    """
    Get all pending oracle cases for review.
    """
    if pipeline is None or pipeline.oracle_manager is None:
        raise HTTPException(status_code=503, detail="Oracle manager not available")
    
    try:
        pending = pipeline.oracle_manager.get_pending_cases()
        return {"pending_cases": pending, "count": len(pending)}
    except Exception as e:
        logger.error(f"Error getting pending oracle: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/admin/oracle/approve/{case_id}")
async def approve_oracle_case(case_id: str, reviewer: str = "admin"):
    """
    Approve a pending oracle case.
    Note: Approved cases still need manual addition to DATASET_ORACLE.
    """
    if pipeline is None or pipeline.oracle_manager is None:
        raise HTTPException(status_code=503, detail="Oracle manager not available")
    
    try:
        success = pipeline.oracle_manager.approve_case(case_id, reviewer)
        if success:
            return {"status": "approved", "case_id": case_id}
        else:
            raise HTTPException(status_code=404, detail="Case not found")
    except Exception as e:
        logger.error(f"Error approving case: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/admin/oracle/reject/{case_id}")
async def reject_oracle_case(case_id: str, reviewer: str = "admin", reason: str = "Not suitable"):
    """
    Reject a pending oracle case.
    """
    if pipeline is None or pipeline.oracle_manager is None:
        raise HTTPException(status_code=503, detail="Oracle manager not available")
    
    try:
        success = pipeline.oracle_manager.reject_case(case_id, reviewer, reason)
        if success:
            return {"status": "rejected", "case_id": case_id}
        else:
            raise HTTPException(status_code=404, detail="Case not found")
    except Exception as e:
        logger.error(f"Error rejecting case: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/transcribe")
async def transcribe_audio(
    audio: UploadFile = File(...),
    language: str = Form("en")
):
    """
    Transcribe audio file to text
    """
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(audio.filename)[1]) as tmp_file:
            shutil.copyfileobj(audio.file, tmp_file)
            tmp_path = tmp_file.name
        
        # Transcribe
        result = speech_to_text.transcribe_audio_file(tmp_path, language)
        
        # Clean up
        os.unlink(tmp_path)
        
        if result['status'] == 'success':
            return JSONResponse({
                'success': True,
                'transcription': result['text'],
                'language': result.get('language', language),
                'confidence': result.get('confidence', 0.0),
                'duration': result.get('duration')
            })
        else:
            return JSONResponse({
                'success': False,
                'error': result.get('error', 'Transcription failed')
            }, status_code=500)
    
    except Exception as e:
        return JSONResponse({
            'success': False,
            'error': str(e)
        }, status_code=500)


@app.post("/check-audio")
async def check_audio_claim(
    audio: UploadFile = File(...),
    language: str = Form("en")
):
    """
    Transcribe audio AND fact-check the transcribed text
    """
    try:
        # Step 1: Transcribe audio
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(audio.filename)[1]) as tmp_file:
            shutil.copyfileobj(audio.file, tmp_file)
            tmp_path = tmp_file.name
        
        transcription_result = speech_to_text.transcribe_audio_file(tmp_path, language)
        os.unlink(tmp_path)
        
        if transcription_result['status'] != 'success':
            return JSONResponse({
                'success': False,
                'error': 'Transcription failed: ' + transcription_result.get('error', 'Unknown error')
            }, status_code=500)
        
        transcribed_text = transcription_result['text']
        
        # Step 2: Fact-check the transcribed text
        # Use existing pipeline instance
        if pipeline is None:
             raise Exception("Pipeline not initialized")
             
        # pipeline.process returns a dict report
        report = pipeline.process(transcribed_text)
        
        # Map report to simple fact check result for frontend
        # Report structure: status, verdict, explanation scores...
        # We need to construct 'fact_check' specific format if specific format expected?
        # Streamlit expects: verdict, confidence, explanation, sources.
        
        truth_score = report.get('truth_score', 50)
        level = report.get('level', '')
        if 'Trustworthy' in level:
            verdict = 'TRUE'
        elif 'Caution' in level:
            verdict = 'PARTIALLY_TRUE'
        else:
            verdict = 'FALSE'

        primary_explanation = 'Analysis complete.'
        sentence_analysis = report.get('sentence_analysis', [])
        if sentence_analysis:
            primary_explanation = sentence_analysis[0].get('explanation', primary_explanation)

        fact_check_result = {
            'verdict': verdict,
            'confidence': truth_score / 100.0,
            'explanation': primary_explanation,
            'sources': ['Wikipedia', 'Groq AI']
        }
        
        # Combine results
        return JSONResponse({
            'success': True,
            'transcription': {
                'text': transcribed_text,
                'language': transcription_result.get('language'),
                'confidence': transcription_result.get('confidence'),
                'duration': transcription_result.get('duration')
            },
            'fact_check': fact_check_result
        })
    
    except Exception as e:
        return JSONResponse({
            'success': False,
            'error': str(e)
        }, status_code=500)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
