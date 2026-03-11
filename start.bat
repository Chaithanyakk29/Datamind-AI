@echo off
echo Starting DataMind AI...
echo.
echo [1/2] Starting FastAPI Backend on http://localhost:8000
start "DataMind Backend" cmd /k "uvicorn backend:app --host 0.0.0.0 --port 8000 --reload"
timeout /t 3 /nobreak > nul
echo [2/2] Starting Streamlit Frontend on http://localhost:8501
start "DataMind Frontend" cmd /k "streamlit run app.py"
echo.
echo Both services started. Open http://localhost:8501 in your browser.
pause