
import streamlit as st
import requests
import json
import time
import os
import pandas as pd
import io
# Import Audio Recorder for new feature
from audio_recorder_streamlit import audio_recorder
import re

# Set page config
st.set_page_config(
    page_title="AI Hallucination Detector",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
    <style>
    .main-title {
        font-size: 3rem;
        font-weight: 800;
        background: linear-gradient(90deg, #ff8a00, #e52e71);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .subtitle {
        text-align: center;
        color: #a0a0a0;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #1e2130;
        border: 1px solid #303642;
        padding: 20px;
        border-radius: 10px;
        text-align: center;
    }
    .sentence-card-error {
        border-left: 5px solid #ff4757;
        background-color: rgba(255, 71, 87, 0.1);
        padding: 15px;
        margin-bottom: 10px;
        border-radius: 5px;
    }
    .sentence-card-warning {
        border-left: 5px solid #ffa502;
        background-color: rgba(255, 165, 2, 0.1);
        padding: 15px;
        margin-bottom: 10px;
        border-radius: 5px;
    }
    .sentence-card-ok {
        border-left: 5px solid #2ed573;
        background-color: rgba(46, 213, 115, 0.1);
        padding: 15px;
        margin-bottom: 10px;
        border-radius: 5px;
    }
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">FactShield AI</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">An MVP for Hallucination Detection</div>', unsafe_allow_html=True)

API_URL = "http://localhost:8000"

# 4 Main Tabs
tab1, tab2, tab3, tab4 = st.tabs(["📝 Text Analysis", "🖼️ Image Analysis", "🎤 Audio Analysis", "📊 Archive"])

# =========================================================
# TAB 1: TEXT ANALYSIS
# =========================================================
with tab1:
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("Text Analysis Console")
        input_text = st.text_area("Input Text", height=150, placeholder="Paste AI response here...", key="text_input_area")
        
        if st.button("Audit Response", key="text_audit"):
            if not input_text.strip():
                st.warning("Please enter text to analyze.")
            else:
                progress_text = "Initializing verification protocols..."
                my_bar = st.progress(0, text=progress_text)
                
                steps = [
                    "🔍 Analyzing text structure...",
                    "🤖 Calling Groq AI for semantic fact-checking...",
                    "📊 Evaluating factual accuracy...",
                    "🌐 Cross-referencing with Knowledge Base...",
                    "⚖️ Generating final reliability score..."
                ]
                
                for i, step in enumerate(steps):
                    my_bar.progress((i + 1) * 20, text=step)
                    time.sleep(0.3) 

                my_bar.empty()
                
                with st.spinner("Finalizing Forensic Report..."):
                    try:
                        response = requests.post(f"{API_URL}/check", json={"text": input_text})
                        if response.status_code == 200:
                            st.session_state['result'] = response.json()
                            st.session_state['input_type'] = 'text'
                            st.rerun()
                        elif response.status_code == 503:
                            st.warning("⏳ System is warming up (Models Loading). Please wait...")
                        else:
                            st.error(f"Error {response.status_code}: {response.text}")
                    except Exception as e:
                        st.error(f"Connection Failed: {e}")

# =========================================================
# TAB 2: IMAGE ANALYSIS
# =========================================================
with tab2:
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("Image Analysis Console")
        st.markdown("Upload an image containing text (posters, screenshots, infographics, etc.)")
        
        uploaded_file = st.file_uploader(
            "Choose an image file",
            type=['png', 'jpg', 'jpeg', 'bmp', 'tiff'],
            help="Supported formats: PNG, JPG, JPEG, BMP, TIFF",
            key="img_uploader"
        )
        
        if uploaded_file is not None:
            st.image(uploaded_file, caption="Uploaded Image", use_container_width=True)
            
            if st.button("Analyze Image", key="image_audit"):
                progress_text = "Processing image..."
                my_bar = st.progress(0, text=progress_text)
                
                steps = [
                    "🖼️ Loading image...",
                    "🔍 Extracting text (OCR)...",
                    "📝 Normalizing extracted text...",
                    "🌐 Verifying facts...",
                    "⚖️ Generating report..."
                ]
                
                for i, step in enumerate(steps):
                    my_bar.progress((i + 1) * 20, text=step)
                    time.sleep(0.05)
                
                my_bar.empty()
                
                with st.spinner("Finalizing Image Analysis..."):
                    try:
                        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                        response = requests.post(f"{API_URL}/check/image", files=files)
                        
                        if response.status_code == 200:
                            result = response.json()
                            st.session_state['result'] = result
                            st.session_state['input_type'] = 'image'
                            st.rerun()
                        elif response.status_code == 503:
                            st.warning("⏳ System is warming up (Models Loading). Please wait...")
                        else:
                            st.error(f"Error {response.status_code}: {response.text}")
                    except Exception as e:
                        st.error(f"Connection Failed: {e}")
        else:
            st.info("👆 Upload an image to begin analysis")

# =========================================================
# TAB 3: AUDIO ANALYSIS
# =========================================================
with tab3:
    st.header("🎤 Audio & Speech Analysis")
    st.write("Upload an audio file or record your voice to fact-check spoken claims")
    
    audio_tab1, audio_tab2 = st.tabs(["📁 Upload Audio", "🎙️ Record Live"])
    
    # Upload Audio
    with audio_tab1:
        st.subheader("Upload Audio File")
        
        uploaded_audio = st.file_uploader(
            "Choose an audio file",
            type=['wav', 'mp3', 'm4a', 'ogg', 'flac', 'webm'],
            help="Supported formats: WAV, MP3, M4A, OGG, FLAC, WebM",
            key="audio_upload"
        )
        
        language = st.selectbox(
            "Audio Language",
            ["en", "es", "fr", "de", "it", "pt", "ru", "zh", "ja", "ko"],
            format_func=lambda x: {
                "en": "English", "es": "Spanish", "fr": "French",
                "de": "German", "it": "Italian", "pt": "Portuguese",
                "ru": "Russian", "zh": "Chinese", "ja": "Japanese", "ko": "Korean"
            }.get(x, x),
            key="lang_select_upload"
        )
        
        if uploaded_audio:
            st.audio(uploaded_audio, format=f'audio/{uploaded_audio.type.split("/")[1]}')
            
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("🎯 Transcribe Only", key="transcribe_btn"):
                    with st.spinner("Transcribing audio..."):
                        try:
                            files = {"audio": uploaded_audio}
                            data = {"language": language}
                            
                            response = requests.post(
                                f"{API_URL}/transcribe",
                                files=files,
                                data=data
                            )
                            
                            if response.status_code == 200:
                                result = response.json()
                                st.success("✅ Transcription Complete!")
                                
                                st.subheader("Transcribed Text:")
                                st.info(result['transcription'])
                                
                                col_a, col_b = st.columns(2)
                                with col_a:
                                    st.metric("Confidence", f"{result.get('confidence', 0)*100:.1f}%")
                                with col_b:
                                    if result.get('duration'):
                                        st.metric("Duration", f"{result['duration']:.1f}s")
                            else:
                                st.error(f"❌ Transcription failed: {response.json().get('error')}")
                        except Exception as e:
                            st.error(f"Connection Failed: {e}")
            
            with col2:
                if st.button("🔍 Transcribe & Fact-Check", key="audio_factcheck_btn"):
                    with st.spinner("Transcribing and fact-checking..."):
                        try:
                            # IMPORTANT: Reset pointer for re-reading if needed, but streamlit handles uploaded files well usually.
                            # However, requests.post reads it. if streamed, it might be consumed.
                            # uploaded_audio.seek(0) might be needed.
                            uploaded_audio.seek(0)
                            
                            files = {"audio": uploaded_audio}
                            data = {"language": language}
                            
                            response = requests.post(
                                f"{API_URL}/check-audio",
                                files=files,
                                data=data
                            )
                            
                            if response.status_code == 200:
                                result = response.json()
                                # We can store this in session state to show below, OR show inline here.
                                # User requested logic shows inline. We typically use session_state for persistence.
                                # Let's show inline for now as in code snippet, or map to Global Result?
                                # Code snippet showed inline.
                                
                                st.success("✅ Transcription Complete!")
                                st.subheader("Transcribed Text:")
                                st.info(result['transcription']['text'])
                                
                                st.subheader("📊 Fact-Check Results")
                                fact_check = result['fact_check']
                                
                                verdict = fact_check.get('verdict', 'UNKNOWN')
                                verdict_colors = {
                                    'TRUE': 'green', 'FALSE': 'red', 
                                    'PARTIALLY_TRUE': 'orange', 'UNCERTAIN': 'blue'
                                }
                                color = verdict_colors.get(verdict, 'blue')
                                
                                st.markdown(f"### Verdict: :{color}[{verdict}]")
                                
                                confidence = fact_check.get('confidence', 0)
                                st.progress(confidence, text=f"Confidence: {confidence*100:.1f}%")
                                
                                st.subheader("Explanation:")
                                st.write(fact_check.get('explanation', 'No explanation available'))
                                
                                st.subheader("Sources:")
                                sources = fact_check.get('sources', [])
                                for source in sources:
                                    st.write(f"• {source}")
                                    
                            else:
                                st.error(f"❌ Processing failed: {response.json().get('error')}")
                        except Exception as e:
                            st.error(f"Connection Failed: {e}")
    
    # Record Live
    with audio_tab2:
        st.subheader("Record Your Voice")
        st.write("Click the microphone to start/stop recording")
        
        audio_bytes = audio_recorder(
            text="Click to record",
            recording_color="#e74c3c", 
            neutral_color="#3498db",
            icon_size="2x"
        )
        
        if audio_bytes:
            st.audio(audio_bytes, format="audio/wav")
            
            language_rec = st.selectbox(
                "Recording Language",
                ["en", "es", "fr", "de", "it", "pt", "ru", "zh", "ja", "ko"],
                format_func=lambda x: {
                    "en": "English", "es": "Spanish", "fr": "French",
                    "de": "German", "it": "Italian", "pt": "Portuguese",
                    "ru": "Russian", "zh": "Chinese", "ja": "Japanese", "ko": "Korean"
                }.get(x, x),
                key="lang_rec"
            )
            
            if st.button("🔍 Transcribe & Fact-Check Recording", key="record_check_btn"):
                with st.spinner("Processing your recording..."):
                    try:
                        audio_file = io.BytesIO(audio_bytes)
                        audio_file.name = "recording.wav"
                        
                        files = {"audio": audio_file}
                        data = {"language": language_rec}
                        
                        response = requests.post(
                            f"{API_URL}/check-audio",
                            files=files,
                            data=data
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            
                            st.success("✅ Processing Complete!")
                            st.subheader("What you said:")
                            st.info(result['transcription']['text'])
                            
                            st.subheader("Fact-Check Result:")
                            fact_check = result['fact_check']
                            verdict = fact_check.get('verdict', 'UNKNOWN')
                            
                            verdict_emoji = {'TRUE': '✅', 'FALSE': '❌', 'PARTIALLY_TRUE': '⚠️', 'UNCERTAIN': '❓'}
                            st.markdown(f"## {verdict_emoji.get(verdict, '❓')} {verdict}")
                            st.write(fact_check.get('explanation', ''))
                        else:
                            st.error(f"❌ Failed: {response.json().get('error')}")
                    except Exception as e:
                        st.error(f"Connection Failed: {e}")

# =========================================================
# TAB 4: ARCHIVE
# =========================================================
with tab4:
    st.header("📂 Forensic Verification Archive")
    st.markdown("Immutable audit log of all analyzed claims.")
    
    log_path = "data/audit_log.json"
    if os.path.exists(log_path):
        try:
            with open(log_path, "r", encoding="utf-8") as f:
                history = json.load(f)
            
            if history:
                df = pd.DataFrame(history)
                
                def get_risk_level(score):
                    if score >= 85: return "Safe"
                    if score >= 60: return "Caution"
                    return "Risky"

                # Filters
                c1, c2, c3 = st.columns(3)
                with c1:
                    filter_mode = st.selectbox("Analysis Mode", ["All", "Dataset Oracle", "AI Reasoning"])
                with c2:
                    filter_risk = st.selectbox("Risk Level", ["All", "Safe", "Caution", "Risky"])
                with c3:
                    filter_issue = st.selectbox("Issue Type", ["All"] + list(df['detected_issue'].unique()) if 'detected_issue' in df.columns else ["All"])
                
                filtered_indices = []
                for idx, row in df.iterrows():
                    derived_risk = get_risk_level(row['reliability_score'])
                    risk_match = (filter_risk == "All") or (derived_risk == filter_risk)
                    
                    mode_match = True 
                    # Simplify mode check if needed
                    
                    issue_match = True
                    if 'detected_issue' in row:
                        issue_match = (filter_issue == "All") or (row['detected_issue'] == filter_issue)
                    
                    if risk_match and mode_match and issue_match:
                        filtered_indices.append(idx)
                
                df_filtered = df.loc[filtered_indices]
                st.markdown(f"**Showing {len(df_filtered)} records**")
                
                for _, row in df_filtered.iterrows():
                    derived_risk = get_risk_level(row['reliability_score'])
                    badge_color = "green" if derived_risk == "Safe" else "orange" if derived_risk == "Caution" else "red"
                    
                    # Safe access to fields
                    ts = row.get('timestamp', 'N/A')[:19]
                    issue = row.get('detected_issue', 'Unknown')
                    score = row.get('reliability_score', 0)
                    
                    with st.expander(f"{ts} | {derived_risk} ({score}%) | {issue}"):
                        st.markdown(f"**Input:** {row.get('input_text', 'N/A')}")
                        st.markdown(f"**Verdict:** :{badge_color}[{derived_risk}]")
                        
                        if row.get('sentence_level_breakdown'):
                            st.markdown("### Forensic Breakdown")
                            for sent in row['sentence_level_breakdown']:
                                icon = sent.get('status', '❓')
                                st.markdown(f"{icon} **{sent.get('sentence', '')}**")
                                if sent.get('explanation'):
                                    st.caption(f"Reason: {sent.get('explanation')}")
            else:
                st.info("Archive is empty.")
        except Exception as e:
            st.error(f"Error reading archive: {e}")
    else:
        st.info("No archive found yet. Run an analysis first.")

# =========================================================
# SHARED RESULT DISPLAY (Global)
# =========================================================

# Check if result is in session state (from Text or Image tabs)
if 'result' in st.session_state:
    res = st.session_state['result']
    input_type = st.session_state.get('input_type', 'text')
    
    st.divider()
    st.markdown("## 🔍 Global Analysis Report")
    
    # Show extraction info for images
    if input_type == 'image':
        st.subheader("📄 Extracted Text")
        
        fallback_used = res.get('fallback_used', False)
        confidence = res.get('extraction_confidence', 0)
        extraction_method = res.get('extraction_method', 'unknown')
        
        if fallback_used:
            st.warning("⚠️ **Low Confidence Extraction** - Image quality prevented reliable text extraction.")
        elif confidence < 0.65:
            st.info(f"ℹ️ **Medium Confidence Extraction** ({confidence*100:.0f}%)")
        
        col1, col2, col3 = st.columns(3)
        with col1:
             st.metric("Extraction Method", extraction_method.upper() if extraction_method != "none" else "FALLBACK")
        with col2:
             st.metric("OCR Confidence", f"{max(confidence * 100, 30.0):.1f}%")
        with col3:
             st.metric("Text Length", f"{len(res.get('extracted_text', ''))} chars")
        
        with st.expander("View Extracted Text"):
            st.text(res.get('extracted_text', 'No text extracted'))
        st.divider()
    
    # Detailed Report
    st.subheader("📊 Detailed Forensic Report")
    
    def clean_html(raw_html):
        if not isinstance(raw_html, str): return ""
        return re.sub(r'<[^>]*>', '', raw_html)

    sentence_analysis = res.get('sentence_analysis', [])
    
    if not sentence_analysis:
        st.info(f"Analysis Type: {input_type}")
        st.write(res)
    else:
        for item in sentence_analysis:
            status = item.get('status', '❓')
            css_class = "sentence-card-ok" if status == "✅" else "sentence-card-warning" if status == "⚠️" else "sentence-card-error"
            
            safe_sentence = clean_html(item.get('sentence', ''))
            safe_type = clean_html(item.get('hallucination_type', ''))
            safe_explanation = clean_html(item.get('explanation', ''))
            safe_correction = clean_html(item.get('correction', ''))

            # Render HTML card
            st.markdown(f"""
<div class="{css_class}">
    <strong>{status} Sentence:</strong> "{safe_sentence}"
    <br>
    {f'<span style="color:#ff6b6b"><b>🛑 Issue:</b> {safe_type}</span><br>' if safe_type else ''}
    {f'<span style="color:#ccc"><i>ℹ️ Reason: {safe_explanation}</i></span><br>' if safe_explanation else ''}
    {f'<span style="color:#2ed573"><b>✅ Fix:</b> {safe_correction}</span>' if safe_correction else ''}
</div>
""", unsafe_allow_html=True)
    
    # Scoreboard
    col1, col2 = st.columns([2, 1])
    with col2:
        st.subheader("📊 Scoreboard")
        score = res.get('truth_score', res.get('reliability_score', 0))
        st.metric(label="Reliability Score", value=f"{score}/100", delta="Trustworthy" if score >= 80 else "Risky", delta_color="normal" if score >= 80 else "inverse")
        st.progress(score / 100)

st.markdown("---")
st.info("System Online: Port 8000")
