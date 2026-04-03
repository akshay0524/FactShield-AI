# 🛡️ FactShield: AI Hallucination & Fact-Checking Middleware

**Winner-Grade Hackathon Solution | Production-Ready Architecture**

## 🚀 Overview
FactShield is an AI safety middleware designed to audit LLM outputs in real-time. It detects, classifies, and explains hallucinations before they reach the end-user. The system uses a multi-stage pipeline involving sentence segmentation, vector search for fact-verification, and NLI models for logical consistency checks.

## 🎯 Key Features
- **Factual Error Detection**: Uses FAISS vector search + `sentence-transformers` to cross-reference claims against a trusted knowledge base.
- **Fake Citation Detection**: Validates URL reachability, RFC existence, and Journal credibility patterns.
- **Logical Contradiction Detection**: Uses `facebook/bart-large-mnli` to identify self-contradicting statements within the text.
- **Truth Score Engine**:Assigns a reliability score (0-100) based on weighted penalties for different error types.
- **Explainability**: Provides clear, human-readable explanations for *why* a statement is flagged.

## 🏗️ Architecture
1. **Input**: AI Response Text
2. **Segmentation**: `nltk` splits text into sentences.
3. **Parallel Analyzers**:
   - `FactualChecker` (MiniLM + FAISS)
   - `CitationChecker` (Regex + HTTP Checks)
   - `ContradictionChecker` (BART NLI)
4. **Scoring**: Aggregates issues and computes `Truth Score`.
5. **Output**: JSON report with detailed breakdown.

## 🛠️ Tech Stack
- **Backend**: Python 3.10, FastAPI
- **ML Models**: `all-MiniLM-L6-v2`, `facebook/bart-large-mnli`
- **Vector DB**: FAISS (CPU)
- **Frontend**: Streamlit
- **NLP**: SpaCy / NLTK

## 📦 Evaluation Dataset
The system includes a rigorous 20-case dataset covering:
- 8 Factual Errors (Historical, Scientific, Corporate)
- 6 Fake Citations (URLs, RFCs, Journals)
- 6 Logical Contradictions (Negation, Math, Temporal)

**Current Benchmark Score**: Runs automatically via the dashboard or API.

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Internet connection (for initial model download)

### Installation
```bash
pip install -r requirements.txt
```

### Running the System
**Option 1 (One-Click Demo):**
Run the PowerShell script:
```powershell
./run_demo.ps1
```

**Option 2 (Manual):**
1. Start the API Server:
```bash
uvicorn app.api:app --reload
```
2. Start the Dashboard (in a new terminal):
```bash
streamlit run app/ui.py
```

## 🧪 Testing
Use the "Run Full Benchmark" button in the dashboard to execute the validation script against the 20 test cases.
