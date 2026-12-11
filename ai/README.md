# UniResolve AI

UniResolve AI is the student problem-understanding and department-routing service for **UniResolve**. It reads a student's English message, identifies one or more separate concerns, recommends the right department (`ACADEMIC`, `EXAMINATION`, or `WELFARE`), asks follow-up questions if details are missing, and returns structured JSON.

> **Architecture Note:** This Python/FastAPI service handles AI analysis only. Your Spring Boot backend handles authentication, student consent, database persistence, and ticket creation.

---

## Departments

- **`ACADEMIC`**: Attendance, academic performance, internal marks, coursework, subject issues, academic records.
- **`EXAMINATION`**: Hall tickets, exam registration and fees, results, marks discrepancies, exam timetable, revaluation.
- **`WELFARE`**: Scholarships, financial assistance, fee reimbursement, hostel issues, student welfare.

---

## Setup Instructions (Windows PowerShell)

1. **Activate the virtual environment:**
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
   *(If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.)*

2. **Install dependencies** *(already done if you followed Stage 1)*:
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   ```powershell
   Copy-Item .env.example .env
   ```
   Open `.env` and set your Gemini API key:
   ```env
   GEMINI_API_KEY=your_actual_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   DEFAULT_AI_MODE=auto
   ```
   Never commit `.env` to Git (it is already in `.gitignore`).

---

## Running the Server

Start the FastAPI server with Uvicorn:
```powershell
uvicorn app.main:app --reload
```
- Interactive API docs (Swagger UI): `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

---

## Operating Modes

Every `POST /analyze` and `POST /clarify` request accepts a `mode` field (`"auto"` by default):

- **`rules`**: Uses only the rule-based keyword engine (`engine_used: "rules"`).
- **`gemini`**: Uses only Google Gemini AI (`engine_used: "gemini"`). Returns `status: "error"` with a safe error message if Gemini fails.
- **`auto`**: Tries Gemini AI first. If Gemini is unavailable, times out, hits a rate limit, has a missing API key, or returns invalid JSON, it automatically falls back to the rule-based engine (`engine_used: "rules"`).

---

## API Endpoints & Examples

### 1. `GET /health`
Response:
```json
{
  "status": "ok",
  "service": "onebridge-ai"
}
```

### 2. `POST /analyze`
Request:
```json
{
  "message": "My attendance in DBMS semester 4 is low and I did not get my hall ticket.",
  "mode": "auto"
}
```
Response:
```json
{
  "engine_used": "rules",
  "status": "needs_clarification",
  "summary": "Detected 2 concern(s) for ACADEMIC, EXAMINATION.",
  "concerns": [
    {
      "concern_id": "concern_1",
      "description": "My attendance in DBMS semester 4 is low",
      "recommended_department": "ACADEMIC",
      "reason": "Matched academic keywords: attendance",
      "confidence": 0.8
    },
    {
      "concern_id": "concern_2",
      "description": "I did not get my hall ticket",
      "recommended_department": "EXAMINATION",
      "reason": "Matched examination keywords: hall ticket",
      "confidence": 0.8
    }
  ],
  "missing_information": ["Examination name or subject"],
  "follow_up_questions": ["Which examination or subject is this regarding?"],
  "requires_human_review": true,
  "requires_student_confirmation": true,
  "error": null
}
```

### 3. `POST /clarify`
Request:
```json
{
  "original_message": "My hall ticket is missing.",
  "clarification": "It is for semester 5 final exam.",
  "mode": "auto"
}
```

---

## Running Tests

Run the full test suite (uses mocked Gemini calls so no real API key is required):
```powershell
pytest -v
```
