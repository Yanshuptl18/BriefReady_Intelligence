# BriefReady Intelligence Evaluation Guide

BriefReady converts a client request into reviewable candidate requirements, evidence, clarification questions, a deliverables checklist, and an editable project brief. Treat the result as a drafting aid: reviewers should confirm uncertain scope with the client.

## Run without an API account

Requirements: Node.js 20.19+ or 22.12+, Python 3.10+, and PowerShell on Windows.

From the repository root:

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Set-Location frontend
npm ci
Set-Location ..
```

Terminal 1:

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Terminal 2:

```powershell
Set-Location frontend
npm run dev
```

Open the Vite URL printed by the dev server. Without a Gemini key, `ANALYSIS_MODE=auto` uses local deterministic fallback. To ensure no external call, set `ANALYSIS_MODE=fallback` and `LLM_ENABLED=false` in the backend environment before starting FastAPI. The fallback indicator and explanatory text remain visible to evaluators. This fallback is conservative and does not claim LLM-equivalent semantic accuracy.

To see the sample workflow, enter the request:

> I need an accessible website for a neighborhood bakery. Customers should see opening hours. The website should be ready soon. Budget is $5,000.

Choose a project domain, analyze the request, review the evidence and uncertainty labels, edit the brief, check and reset checklist items, copy the brief, and download the PDF. The local browser review state is not persisted after refresh.

## Optional Gemini mode

AI mode is optional. Put `GEMINI_API_KEY` and a supported `GEMINI_MODEL` only in the private backend environment file or server environment. Never configure a provider key in Vite or any `VITE_*` variable. Use `ANALYSIS_MODE=auto` (or `ai`) and `LLM_ENABLED=true`. If credentials are missing or the provider fails, the backend returns a schema-valid fallback response with a fallback mode label. Demo mode uses pre-authored example data and labels it as demonstration data.

## Evaluation checklist

1. Submit explicit requirements, a vague timeline, and missing details. Verify each source quote appears in the original text; uncertain items should request clarification.
2. Submit a request that names no optional feature. Verify the app does not invent authentication, GPS, a payment provider, a deadline, or a numeric performance target.
3. Test a request that explicitly contradicts a proposed feature. Verify the conflict is shown as requiring review.
4. Disconnect or disable Gemini. Verify analysis still completes and the result is labeled `Local fallback`, not `AI analysis`.
5. Switch to demo configuration if desired. Verify the page identifies pre-authored data and does not claim the data came from the submitted request.
6. At narrower widths, inspect and operate the full review, checklist, editor, and PDF controls. Use Tab to check visible keyboard focus.
7. Edit a brief field, save, copy, download the PDF, then use reset to restore the generated text.

The backend validates requests from 1 to 20,000 characters and rejects unsupported domains. No request text is written to server logs by the analysis completion event. AI inputs are capped by backend settings before provider calls.

## Automated verification

From the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
Set-Location frontend
npm ci
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

The browser suite starts an isolated FastAPI process on port 8001 in fallback mode with Gemini credentials explicitly blank, and Vite on port 4174. It uses mock responses for UI states and real HTTP for the no-key workflow and performance smoke checks. The performance tests currently cover 30, 1,075, and 17,200 character inputs; measured times are machine-dependent.

GitHub Actions runs all backend HTTP tests on Ubuntu/Python 3.12, plus frontend tests, build, and browser E2E. Local Phase 8 results and the Python 3.14 Windows TestClient limitation are described in [BASELINE_REPORT.md](BASELINE_REPORT.md). A local 79-test service subset passing does not replace the full CI backend run.

## Trust and limitations

- AI extraction is a candidate interpretation, and evidence verification is not a substitute for client confirmation.
- Deterministic fallback may miss context and is not semantically equivalent to LLM analysis.
- Demo data is static, labeled, and not based on the request.
- Editable brief fields and checklist completion are temporary browser state.
- No live Gemini call, deployment, or production security test was part of this evaluation.
