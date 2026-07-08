# IsoMTO - Isometric Drawing to Material Take-Off

Ayush Kumar, B.Tech student, preetndt@gmail.com

IsoMTO reads one piping isometric drawing (PNG, JPG or PDF) and produces a Material
Take-Off: pipe by total length in metres, fittings, flanges and valves by count, stud
bolts in sets, gaskets at one per flanged joint, and the drawing metadata from the title
block. Results are shown in the browser with per-item confidence and bounding boxes over
detected symbols, and can be downloaded as CSV or Excel.

The application runs with a free Google AI Studio key. Without a key it still runs end to
end and returns a clearly labelled sample result, as the assessment requires.


## 1. Overview and architecture

Frontend: Next.js 16 (App Router, TypeScript, Tailwind CSS).
Backend: FastAPI, Pydantic v2, Python 3.11+.
Extraction: hybrid pipeline. OCR and classical computer vision collect machine evidence
from the drawing; the Gemini vision model then reads the image together with that
evidence and returns the structured MTO. The LLM is the final intelligence step. All
processing after it is deterministic validation.

```
browser (localhost:3000)
    |
    |  1. upload drawing (drag and drop, progress bar)
    v
FastAPI (localhost:8000)  ->  returns a job id immediately
    |
    |  stage 1: preprocess   render PDF page to image, resize   (pypdfium2, Pillow)
    |  stage 2: evidence     OCR transcript with coordinates     (RapidOCR)
    |                        table regions, circles, segments    (OpenCV)
    |  stage 3: extract      Gemini reads image + evidence,
    |                        returns MTO JSON against a schema   (structured output)
    |  stage 4: validate     Pydantic validation, unit rules,
    |                        pipe-length cross-check, gasket and
    |                        bolt-set derivation, summary totals
    v
browser polls the job every 1.5 s and shows the current stage,
then renders the MTO table, summary cards, metadata,
detection overlay, and CSV / Excel downloads
```

Repository layout:

```
backend/
  app/main.py          FastAPI app factory and CORS
  app/config.py        settings from environment variables
  app/models.py        Pydantic models (MTO items, jobs, extraction contract)
  app/routes/mto.py    upload, mto, csv, xlsx, image, health endpoints
  app/services/        preprocess, evidence (OCR + CV), postprocess, jobs, exports
  app/pipeline/        provider interface, Gemini provider, mock provider, prompt
  schemas/             generated JSON schema of the extraction contract
  tests/               22 tests
frontend/
  app/                 page and layout
  components/          UploadDropzone, ProcessingPanel, ResultsView, MtoTable, SummaryCards
  lib/                 typed API client and shared types
samples/               two test drawings (clean CAD-style, hand-marked scan)
docs/                  screenshots and a Postman collection
```

Design decisions:

The API is job based (upload returns a job id, the client polls) rather than synchronous.
Vision model calls take 10 to 60 seconds or more; the job design keeps HTTP responsive,
lets the UI report real pipeline stages, and matches the shape of a production queue
(Celery or RQ). Trade-off: jobs are held in process memory, so a backend restart clears
job history.

The frontend uses the App Router. It is the current Next.js default and the application
is a single client-driven page.

The OCR engine is RapidOCR rather than PaddleOCR. Both run the same PP-OCR models, but
RapidOCR installs with pip alone and ships model weights inside the wheel, so no system
packages or separate downloads are needed. PaddleOCR requires PaddlePaddle, a large and
Windows-fragile dependency.

The extraction provider is defined by a small interface (backend/app/pipeline/base.py).
Replacing Gemini with another vision model requires one new provider file.


## 2. Setup

Prerequisites: Python 3.11 or newer, Node.js 20 or newer. No database, no system
packages. Two terminals are used.

Summary:

```
1. Backend    cd backend; create venv; pip install -r requirements.txt; run uvicorn
2. API key    create backend/.env containing GEMINI_API_KEY=<your key>; restart uvicorn
3. Frontend   cd frontend; npm install; npm run dev
4. Open       http://localhost:3000
```

### Step 1: Backend

```
cd backend
python -m venv .venv
```

Activate the virtual environment:

```
Windows PowerShell:   .venv\Scripts\Activate.ps1
Windows cmd:          .venv\Scripts\activate.bat
macOS / Linux:        source .venv/bin/activate
```

Install dependencies and start the server:

```
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

The install is about 150 MB (it includes onnxruntime, OpenCV and bundled OCR models).

Verify: http://localhost:8000/api/health returns {"status":"ok","provider":"mock"}.
API documentation: http://localhost:8000/docs.

### Step 2: API key

1. Get a free key at https://aistudio.google.com (button: "Get API key").
2. Create a file named .env in the backend folder (or copy backend/.env.example and
   rename it) with this line:

```
GEMINI_API_KEY=your-key-here
```

3. Restart uvicorn (Ctrl+C, run the uvicorn command again).

Verify: http://localhost:8000/api/health now returns "provider":"gemini".

Without a key the application returns a labelled sample result instead of live
extraction. To use a different provider (Claude, GPT), implement the interface in
backend/app/pipeline/base.py, select it in backend/app/pipeline/__init__.py, and put that
provider's key in the same backend/.env file.

### Step 3: Frontend

```
cd frontend
npm install
npm run dev
```

### Step 4: Verify

Open http://localhost:3000. Drop samples/sample_iso_clean.png on the upload zone. The
pipeline stages are shown while processing; after roughly 20 to 40 seconds the MTO table,
summary cards, metadata and detection overlay appear. CSV and Excel download buttons are
next to the table. Click the drawing or the Expand button for a full-screen view with
labelled detection boxes.

Common issues:

- python not found: use python3 or py -3.
- PowerShell blocks activation: run Set-ExecutionPolicy -Scope Process RemoteSigned, or
  use cmd.
- Port 8000 in use: start uvicorn on another port and set NEXT_PUBLIC_API_URL in
  frontend/.env.local accordingly.

### Tests

```
cd backend
python -m pytest tests -q
```

Expected: 22 passed. Coverage: endpoint happy path (including detections, stage
reporting and the image endpoint), CSV and Excel export, upload validation (unsupported
type, oversized, empty), unknown job ids, error propagation for unreadable files, the
multi-page PDF warning, the OCR and CV evidence channels (token filtering, both channels
against the bundled sample, degradation on invalid input), the pipe-length cross-check,
and postprocessing rules (gasket and bolt derivation, unit normalization, summary totals).

### Docker (optional)

```
docker compose up --build
```

Backend on port 8000, frontend on port 3000. Set GEMINI_API_KEY in a root .env file to
enable live extraction inside compose.


## 3. Environment variables

All optional. Defaults apply when unset. Documented in backend/.env.example and
frontend/.env.example. No real key is committed anywhere in the repository.

Backend:

```
GEMINI_API_KEY         Google AI Studio key. Empty: labelled sample fallback.
GEMINI_MODEL           Default gemini-2.5-flash. Primary vision model.
GEMINI_FALLBACK_MODEL  Default gemini-2.5-flash-lite. Used on transient errors
                       (429 / 5xx) from the primary model.
MAX_UPLOAD_MB          Default 20. Server-side upload limit.
CORS_ORIGINS           Default http://localhost:3000. Comma separated.
```

Frontend:

```
NEXT_PUBLIC_API_URL    Default http://localhost:8000. Backend base URL.
```


## 4. How the AI pipeline works

Stage 1: preprocess (services/preprocess.py). PDFs are rendered with pypdfium2 (bundled
PDFium, no system install). Images are decoded with Pillow. Input is normalized to an RGB
PNG capped at 2400 px on the long side. Multi-sheet PDFs process sheet 1 and attach a
warning naming the remaining sheet count. Undecodable files produce a structured job
error.

Stage 2: evidence (services/evidence.py). Two machine channels run before the LLM call.
OCR runs twice, on the raw image and on a binarized copy (recovers low-contrast text on
scans); the merged transcript carries normalized coordinates per line. From the text the
service extracts candidate dimensions (pure-number tokens in the 100 to 30000 mm range,
summed into an independent pipe-length estimate) and classified tokens: pipe sizes,
schedules and pressure classes, ASTM material grades, line-number candidates. OpenCV
locates grid-like table regions (BOM, title block) with morphological line masks - text
inside them is passed to the model as a separately labelled section - and runs a
Hough-circle scan for balloon marks (counts are discarded with a note on grid-paper scans
where they would be noise) and a Hough-segment scan for straight segments on the
isometric axes. Both channels degrade gracefully: on failure a note is attached and
extraction continues.

Stage 3: extract (pipeline/gemini.py, pipeline/prompt.py). A single Gemini call carries
the image and the evidence block, with structured output: the response schema is the
Extraction Pydantic model from models.py, so the model can only return the MTO JSON
contract and no free text is parsed. With the evidence supplied, the model performs
reconciliation rather than raw OCR: it uses the transcript for small text, verifies
pipe-length arithmetic against the dimension sum, and checks symbol counts, with the
image as ground truth. The model also returns one bounding box per visible symbol for the
frontend overlay. The full prompt is at backend/app/pipeline/prompt.py; a generated copy
of the JSON schema is at backend/schemas/mto_schema.json.

Reliability: the free Gemini tier saturates under load. Each request walks a ladder:
primary model at full resolution, primary at reduced resolution (fewer vision tokens,
faster generation, avoids gateway timeouts on dense drawings), then the fallback model at
both resolutions, with backoff between attempts. Rate-limited (429) models are skipped
rather than retried. A result from a reduced-resolution attempt is flagged in its
warnings. If the whole ladder fails the job ends with a one-line error that the frontend
displays.

Stage 4: validate (services/postprocess.py). The response is validated with Pydantic and
normalized: sizes get inch marks (6x4 becomes 6"x4"), pipe rows are forced to unit M with
a length, bolts to SET, other items to EA. The extracted pipe length is compared with the
OCR dimension sum; a mismatch beyond 15 percent, or a missing length when OCR found
dimensions, adds a warning. If the model returned no joint consumables, the server
derives one gasket and one stud-bolt set per flanged joint, grouped by flange size and
rating, marked as derived with reduced confidence. Summary totals are recomputed on the
server.

Running without a key: with GEMINI_API_KEY empty, the extract stage returns a fixed
sample MTO matching samples/sample_iso_clean.png, labelled in the API response and shown
in the UI under a banner. This satisfies the assessment requirement that evaluators can
run the application without credentials. Live Gemini failures do not fall back to the
sample; they surface as errors.

Accuracy, verified by manual comparison against each sheet:

1. Bundled clean CAD-style sample: BOM reproduced exactly, line number decoded, both
   field welds counted, pipe length confirmed against the dimension callouts (OCR sum and
   extraction both 11.85 m), detection boxes at correct positions.
2. Second synthetic sheet (4 inch cooling-water line: check valve, cap, sockolet, CL300
   flanges): every row exact, including the 4"x3/4" sockolet and derived CL300
   consumables.
3. Public real-world isometric from Wikimedia Commons (16 inch main condensate line,
   drawing 1589552): pipe length exact at 31.4 m, elbow and weldolet quantities matching
   the BOM, temperature nozzle found, all 26 field welds counted. Errors: a valve listed
   only by its KKS tag was not classified as a valve; the revision letter was misread.
4. Bundled hand-marked inspection scan (no BOM, no dimensions, no materials): structured
   partial MTO with confidence 0.7 to 0.8. Handwritten pipe sizes read correctly as 2",
   1.5" and 1/2" (the vision-only configuration had misread 1/2" as 12"); all 59 numbered
   inspection marks counted and identified as measurement locations; the model noted the
   sheet is a thickness-gauging inspection isometric. The OCR evidence measurably
   improved this input.
5. 1950s hand-drafted instrumentation drawing (Library of Congress archive): correctly
   adapted to a different domain - copper tubing, needle valves, relief valve, pressure
   gauge, thermowell.
6. Negative control (a screenshot, not a drawing): empty MTO with an explicit warning
   that the image is not a piping isometric. No fabricated items.

Also verified: JPG input, two-page PDF (sheet-1 extraction plus the visible warning), and
the complete keyless flow including CSV, Excel and detection endpoints.

Failure modes: dense sheets with overlapping callouts, very small or rotated text,
sub-type distinctions between similar valve glyphs, and run-to-run variation on ambiguous
handwriting. Degraded results carry warnings and reduced confidence; values are never
fabricated.


## 5. Assumptions and known limitations

1. When the BOM table and the drawn symbols disagree, the BOM is authoritative (it is
   the procurement source on real isometrics). Disagreements are noted per item in
   remarks and reflected in confidence.
2. Each flange is assumed to form one flanged joint (mating a valve or equipment nozzle),
   so joints equal the flange count. Flange-to-flange pairs would need one set per pair;
   derived rows are marked so they can be audited.
3. Written dimensions are assumed to be millimetres (converted to metres); NPS is
   assumed to be inches.
4. Multi-sheet PDFs: sheet 1 is processed and a warning names the remaining sheets.
5. When the drawing states no schedule or material, the field stays empty. Material is
   text data, not geometry: without a BOM or callout the material cannot be determined
   from the drawing, and the line-number class code is reported without expanding it into
   ASTM grades (that mapping lives in the project piping specification).
6. Confidence values are the model's own legibility estimate, not calibrated
   probabilities. Derived consumable rows carry a fixed 0.7.
7. Jobs are stored in memory; a restart clears history. No authentication.
8. Uploaded drawings are processed in memory and not written to disk.


## 6. What I would improve with more time

1. Deeper evidence channels: parse the BOM table into structured rows from OCR geometry,
   train a small detector for elbow, valve and flange glyphs, and score reconciliation
   deterministically so channel agreement adjusts confidence, instead of leaving that
   judgement to the model.
2. Full multi-sheet PDF support: extract each sheet, merge per line number.
3. A real queue and persistence: Redis with RQ or Celery, jobs in SQLite or Postgres,
   retries, idempotent reprocessing.
4. Spool awareness: group the MTO per spool break; count shop and field welds separately.
5. Calibrated confidence measured against a labelled drawing set.
6. Server-sent events for progress instead of polling.


## 7. Strengths of this submission

The pipeline does not rely on the model alone. OCR and CV collect evidence first, so the
model receives a drawing plus a machine-readable second witness and performs
reconciliation instead of unaided reading. Measured on the bundled scan: the vision-only
configuration misread the handwritten sizes and missed all 59 inspection marks; the
hybrid read both correctly.

Model output is never trusted directly. Every response is re-validated with Pydantic,
units are enforced per category, pipe length is cross-checked against dimensions OCR
found independently, consumables are derived by rule, and summary totals are recomputed
server-side. When a drawing carries no material information the field stays empty, since
a drawn symbol cannot identify its steel grade.

Failure is engineered for. Requests walk a resolution-and-model ladder with backoff,
rate-limited models are skipped, degraded results are flagged in their warnings, and
every job ends in either a validated MTO or a one-line structured error. The UI shows
the actual backend pipeline stage while processing and never presents a blank screen.

The system is tested: 22 automated tests, plus manually verified extractions on nine
inputs - two synthetic sheets with known ground truth, a hand-marked site scan, two
public real-world drawings, format and multi-page variants, a keyless run, and a
negative control. The accuracy statements in section 4 are measurements.


## 8. API summary

Interactive documentation: http://localhost:8000/docs. Postman collection:
docs/postman_collection.json.

```
POST /api/upload              multipart file field, PNG/JPG/PDF up to 20 MB
                              returns 202 with { job_id, status }
GET  /api/mto/{job_id}        job status, current pipeline stage, MTO when done
GET  /api/mto/{job_id}/csv    MTO as CSV download
GET  /api/mto/{job_id}/xlsx   MTO as Excel workbook
GET  /api/mto/{job_id}/image  normalized PNG the model analysed (overlay base)
GET  /api/health              liveness and active provider name
```

Errors are structured: 415 unsupported type, 413 oversized, 400 empty file, 404 unknown
job, 409 export requested before completion. Bodies carry a code and a message; the
frontend displays the message.


## 9. Samples, screenshots and troubleshooting

samples/sample_iso_clean.png: synthetic CAD-style isometric (line 6"-P-1501-A1A-IH) with
routing, dimensions, field welds, BOM table and title block. The keyless sample result
mirrors this sheet.

samples/sample_iso_scanned.pdf: scanned, hand-marked inspection isometric; the hard case
discussed in section 4.

docs/: screenshots of the upload page, the processing panel with live stages, and the
results page with the MTO table and detection overlay.

Troubleshooting:

- Gemini returns 503 (high demand): free-tier load on heavy vision requests. The retry
  ladder usually absorbs it; otherwise re-upload after a minute, or set
  GEMINI_FALLBACK_MODEL to another vision model available on the key. The keyless sample
  path always works.
- CSV opens as a single column in Excel: use the Excel download, or import the CSV with a
  comma delimiter.
