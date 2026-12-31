# Jal Jaanch

A voice-and-camera copilot that helps a trained village tester run the monthly
field-test-kit checks, capture evidence for every reading, and hand a
review-ready dossier to the block lab. It never says whether water is safe.

## Layout

- `backend/`: FastAPI server (rules engine, sessions, evidence, API)
- `mobile/`: Expo app for the tester (added in Part 2)

## Run the backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
