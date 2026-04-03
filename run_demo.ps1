# FactShield AI - Simple Launcher
Write-Host "🚀 Starting FactShield AI System..." -ForegroundColor Green

# 1. Activate Virtual Environment
if (Test-Path ".venv\Scripts\Activate.ps1") {
    Write-Host "✅ Activating virtual environment..."
    & .venv\Scripts\Activate.ps1
}
else {
    Write-Host "⚠️  No virtual environment found. Running with system Python."
}

# 2. Check/Install Dependencies
Write-Host "📦 Checking dependencies..."
python -c "import uvicorn; import streamlit" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "   Installing requirements..."
    pip install -r requirements.txt
}

# 3. Start Backend API
Write-Host "🌐 Starting Backend API..."
# Start in a new window so it keeps running
Start-Process -FilePath "python" -ArgumentList "-m uvicorn app.api:app --reload --port 8000" -WindowStyle Normal

Write-Host "⏳ Backend starting in background window..."
Start-Sleep -Seconds 5

# 4. Start Frontend UI
Write-Host "🎨 Starting Frontend Dashboard..."
python -m streamlit run app/ui.py
