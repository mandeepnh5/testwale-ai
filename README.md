# Genstrive – Testwale.ai

Testwale.ai is a test-practice platform for school students (grades 6–12) and Indian entrance exams (JEE Main, JEE Advanced, NEET, BITSAT, KCET). Students build custom tests from a PostgreSQL question bank, get them scored, and see their weak chapters on a dashboard. Mentors get an admin panel with usage stats. Students can also ask a doubt from a photo and chat with an uploaded PPT or PDF.

The system is a Next.js frontend and a FastAPI backend on Google Kubernetes Engine (GKE), with PostgreSQL behind Pgpool-II, Firebase Authentication, and Prometheus/Grafana monitoring.

## My contribution

I worked on the backend, the infrastructure, and a small part of the AI.

**Backend**
- FastAPI service: `/auth` and `/api` routes, health checks, Firebase token checks
- Test generation in pages of 5 questions, and the competitive-exam paper builders
- Result scoring and the performance / weak-topic tables
- Moving PPT/PDF chatbot uploads from pod memory to PostgreSQL, so chat works across replicas

**Infrastructure**
- Dockerfiles and Kubernetes manifests for GKE: Deployments, Services, HPA, Ingress with HTTPS
- Pgpool-II in front of one PostgreSQL primary and two replicas
- Monitoring: Prometheus metrics, Grafana, Alertmanager email alerts
- The Next.js proxy that carries browser API calls to the backend

**AI**
- Gemini grading of short and long answers
- Web search and Gemini fallback in the doubt solver

## Architecture

```mermaid
flowchart LR
    U["Browser"] -->|"HTTPS"| ING["GCE Ingress<br/>testwale.ai"]
    U -->|"Firebase JS SDK"| FA["Firebase Authentication"]
    ING -->|"HTTP :80"| FE["frontend<br/>Next.js :3000"]
    FE -->|"HTTP /api/proxy/* to :8000"| BE["backend<br/>FastAPI :8000"]
    BE -->|"verify ID token"| FA
    BE -->|"SQL :5432"| PP["pgpool<br/>Pgpool-II :5432"]
    PP -->|"writes and reads"| PG0[("PostgreSQL primary")]
    PP -->|"reads"| PG1[("PostgreSQL replica 1")]
    PP -->|"reads"| PG2[("PostgreSQL replica 2")]
    BE -->|"HTTPS"| GEM["Google Gemini API"]
    BE -->|"HTTPS"| GCV["Google Cloud Vision"]
    BE -->|"HTTPS"| WEB["DuckDuckGo search and web pages"]
    PROM["Prometheus"] -->|"scrape /metrics every 15s"| BE
    PROM --> AM["Alertmanager"]
    AM -->|"SMTP"| MAIL["Email"]
    GW["GKE Gateway<br/>grafana subdomain"] --> GRAF["Grafana"]
    GRAF --> PROM
```

All calls between services are HTTP or the PostgreSQL protocol. There is no message queue. The backend Service is `ClusterIP` only, so every browser API call goes through the Next.js proxy.

| Service | Image / runtime | Port | Purpose |
|---|---|---|---|
| `frontend` | `node:20`, `next start` | 3000 (Service port 80) | UI pages and the `/api/proxy/*` route |
| `backend` | `python:3.11-slim`, `uvicorn app:app` | 8000 | REST API, `/metrics` |
| `pgpool` | `bitnami/pgpool:latest` | 5432 (PCP 9898) | Connection pooling, read load balancing |
| PostgreSQL | 3 instances on private IPs | 5432 | 1 primary, 2 replicas |
| `kind-prometheus-grafana` | Grafana from the Prometheus stack | 80 → 3000 | Dashboards |

## Request flow

One student test, from start to result:

1. The browser signs in with Firebase (`signInWithEmailAndPassword`) and gets an ID token.
2. The student picks subjects. The page calls `POST /api/proxy/api/generate-test/topics`, and the backend returns distinct chapters from `Extracted_Questions` for that grade.
3. The page sends `POST /api/proxy/api/generate-test` with `page: 1` and `Authorization: Bearer <token>`. The Next.js proxy forwards it to `BACKEND_BASE_URL` + `/api/generate-test`.
4. The backend verifies the token with `firebase-admin`, finds the `User` row by Firebase UID, and loads every `Question_ID` the user has already seen.
5. It queries `Questions` by grade, chapters, question types, subjects and difficulty, excluding seen questions, and takes up to 5.
6. If fewer than 5 match, it sends sample questions from `Extracted_Questions` to Gemini, stores the new questions in `Questions`, `MCQS_options` and `Short_Long_Answers`, and adds them to the page.
7. The test starts with page 1. The page fetches the next pages in the background (first after 2 s, then every 3 s) until it has the requested number of questions.
8. On submit, the page sends `POST /api/proxy/api/result` with all answers and the start time.
9. The backend scores each answer, writes `Test_Summary`, `User_Tests`, `User_mcq_options` and `User_Short_Long_answers`, updates `Performance_Summary`, rebuilds `Weak_topics`, and returns accuracy, time taken and per-chapter results.

```mermaid
sequenceDiagram
    participant B as Browser
    participant N as Next.js proxy
    participant A as FastAPI
    participant D as pgpool and PostgreSQL
    participant G as Gemini
    B->>N: POST /api/proxy/api/generate-test (page 1)
    N->>A: POST /api/generate-test
    A->>D: user, seen questions, matching questions
    alt fewer than 5 questions found
        A->>G: generate questions from samples
        A->>D: insert new questions
    end
    A-->>B: sampleData and pagination
    B->>N: next pages in background
    B->>N: POST /api/proxy/api/result
    N->>A: POST /api/result
    A->>G: score short and long answers
    A->>D: write test rows, update summary and weak topics
    A-->>B: testResults
```

## Components

### Frontend and API proxy

Next.js 15 (`next ^15.3.2`) with React 19, Tailwind CSS 4, Chart.js 4 (`react-chartjs-2`), KaTeX for math in questions, and the Firebase JS SDK 11 for sign-up, email verification and password reset. Students use `/dashboard`, `/doubtup` and `/pptup`. Mentors use `/admin-panel`, which checks the role with `POST /auth/user_role`.

`frontend/app/api/proxy/[...slug]/route.js` is a catch-all route. It forwards `GET` and `POST` to `BACKEND_BASE_URL` (`http://localhost:8000` in the code) with all headers except `host`, so the `Authorization` header reaches the backend.

**Hardest problem:** the backend has no public address, test generation can wait on Gemini for a long time, and PPT uploads can be large. The proxy sets a 5-minute timeout with `AbortController` (returns `504` on timeout) and rejects bodies over 100 MB with `413`. The Ingress allows the same 100 MB (`ingress.gcp.kubernetes.io/proxy-body-size: "100m"`).

### Backend API (FastAPI)

FastAPI with Uvicorn, SQLAlchemy ORM on `psycopg2-binary`, `firebase-admin` for token checks, `httpx`, and `prometheus-fastapi-instrumentator`. CORS allows all origins.

| Method | Path | Token | Purpose |
|---|---|---|---|
| GET | `/` | – | Checks the database connection |
| GET | `/health` | – | Returns `{"status": "healthy"}` |
| GET | `/metrics` | – | Prometheus metrics |
| POST | `/auth/register_user` | – | Creates the `User` row after email verification |
| POST | `/auth/login` | yes | Checks email, phone and role; updates `Last_Login_at` |
| GET | `/auth/get_token` | – | Email and password to Firebase ID token (Identity Toolkit REST) |
| POST | `/auth/user_role` | yes | Returns the user's role (`student` or `mentor`) |
| POST | `/api/generate-test/topics` | yes | Chapters for the chosen grade and subjects |
| POST | `/api/generate-test` | yes | One page of up to 5 questions |
| POST | `/api/result` | yes | Scores and stores a test |
| POST | `/api/dashboard-data` | yes | Student dashboard data |
| GET | `/api/stats` | – | Student and test counts, filtered by `start_date`, `end_date`, `category` |
| POST | `/api/top-performers-by-exam` | – | Top `limit` users (default 5) by `Total_marks` |
| POST | `/api/charts/participation` | – | Test counts for the last 7 days, weeks or months |
| POST | `/api/charts/difficulty` | – | Easy / medium / hard split in percent |
| POST | `/api/add-question` | – | Adds a question and its MCQ options |
| POST | `/api/doubt` | yes | Doubt solver |
| POST | `/api/upload` | – | Stores a PPT, PPTX or PDF |
| POST | `/api/chat` | – | Question about the uploaded file |
| GET | `/api/debug/files` | – | Lists stored uploads and the serving pod |
| POST | `/api/admin/cleanup` | – | Deletes uploads older than `hours_old` (default 24) |

Firebase UIDs are stored in the `User.Password_hash` column, and every token-protected route looks the user up by that value. A user row is written only after the email is verified: the verify page polls Firebase every 3 s and deletes the unverified Firebase user after 60 s.

**Hardest problem:** `firebase_admin.auth.verify_id_token` is a blocking call, and it runs on almost every request. In `auth.py` it runs through `run_in_threadpool`, so it does not block the async event loop.

### Test generation

`backend/generate_test_api.py`, `generate_new_qs.py`, `gemini_processor.py`.

- Grade tests (category such as `10th`): questions come from `Questions`. MCQ options are loaded in one query per page.
- When the bank is short, the missing questions are generated with Gemini from `Extracted_Questions` samples (see [AI usage](#ai-usage)) and saved with `Source = 'LLM_Generated'` and marks by difficulty (Easy 1, Medium 2, Hard 3).
- Competitive tests run a paper builder script (next section) and return its questions from `Comp_Questions`, with images sent as base64.

**Hardest problem:** when Gemini has to generate questions, a single request for the whole test returns only after every question is ready. The API serves one page of at most 5 questions per request. It works out `remaining_questions` from the page number, so totals that are not a multiple of 5 end on a short last page. The frontend starts the test on page 1 and loads the other pages in the background.

### Competitive exam paper builder

`backend/comp_exams/`: one script per exam (`mains.py`, `advanced.py`, `neet.py`, `bitsat.py`, `kcet.py`) and one pattern file per exam. The API runs the script with `subprocess.run(["python", "comp_exams/<exam>.py", "<subjects>"])`. The script writes the chosen IDs to `comp_exams/selected_questions.json`, and the API reads that file and deletes it.

| Exam | Questions (pattern file) | Subjects | Marking |
|---|---|---|---|
| JEE Main | 75 | Physics 25, Chemistry 25, Mathematics 25 | +4 / −1, 180 min |
| NEET | 180 | Physics 45, Chemistry 45, Biology 90 | +4 / −1, 180 min |
| KCET | 240 | Mathematics, Physics, Chemistry, Biology: 60 each | 1 mark, no negative |
| JEE Advanced | Per-topic counts | Physics, Chemistry, Mathematics | – |
| BITSAT | Per-topic counts | Physics, Chemistry, Mathematics, English, Logical Reasoning | – |

**Hardest problem:** chapter and topic names in the question bank do not match the syllabus names. Each pattern entry has an `aliases` list, and a question matches if its topic or chapter equals any alias. If a topic is still short, the script fills the gap with random questions from the same subject, tops up to the subject quota, and writes the shortfall to `comp_exams/missing_topics_log.json`.

### Result scoring and analytics

`backend/result.py`, `dashboard_data.py`, `stats_routes.py`, `performance.py`, `charts.py`, `add_questions.py`.

| Question type | Marks |
|---|---|
| Grade MCQ | 1 |
| Grade short answer | 2 (Gemini score > 0.75 → 2, > 0.4 → 1, else 0) |
| Grade long answer | 4 (same thresholds, doubled) |
| Competitive MCQ / numerical | +4 correct, −1 wrong |

After scoring, chapters with accuracy below 50% in that test are written to `Weak_topics`. `Performance_Summary` keeps a running accuracy per user and grade or exam.

**Hardest problem:** the dashboard needs weak chapters across all of a user's tests. This is done in one SQL query: `User_Tests` joined with `Test_Summary`, grouped by chapter and subject, `HAVING` more than 10 attempts, ordered by accuracy. The API stops at the first chapter at or above 50%.

### Doubt solver

`backend/doubt_model.py`, `gvision.py`, `summarize_parser.py`. Tools: OpenCV (`opencv-python-headless`), Google Cloud Vision `text_detection`, `duckduckgo-search`, `requests`, BeautifulSoup, Gemini.

1. A photo arrives as a base64 data URI. OpenCV converts it to grayscale, applies CLAHE, blur and adaptive threshold, finds the text angle with Canny and Hough lines, rotates it straight, and resizes it to 800×1000.
2. Cloud Vision reads the text.
3. The question is searched on DuckDuckGo (top 5 URLs). Paragraphs over 40 characters that share more than 40% of the question's words are kept, and the most common one is returned.
4. If that fails, Gemini answers. Answers are cached in `gemini_cache.json` for 7 days.

**Hardest problem:** OCR on phone photos of a question, which can be tilted or low-contrast. The OpenCV step measures the median line angle and rotates the image before it is sent to Cloud Vision.

### PPT / PDF chatbot

`backend/upload_ppt.py`, `ppt_chatbot.py`. Tools: `python-pptx`, `PyPDF2`, LangChain (`langchain-google-genai`), `python-multipart`.

`POST /api/upload` accepts `.ppt`, `.pptx` and `.pdf`, gives the user a UUID, and stores the file bytes in `uploaded_files` (one row per user; a new upload replaces the old one). `POST /api/chat` loads the file, extracts the slide or page text, and asks Gemini to answer only from that text. The chat history is kept per user.

**Hardest problem:** with the HPA running more than one backend pod, a file uploaded to one pod's memory was missing when the chat request hit another pod and returned `404` ("No file found for this user."). Files now live in PostgreSQL, so any pod can serve the chat. The backend Service also uses `sessionAffinity: ClientIP` (3600 s timeout) to keep a user on one pod.

### Database layer (PostgreSQL + Pgpool-II)

`k8s/pgpool/`. The backend connects to the `pgpool` Service on port 5432. Pgpool-II has three backends: node 0 is the primary (`ALWAYS_MASTER`), nodes 1 and 2 are replicas (`DISALLOW_TO_FAILOVER`).

| Setting | Value |
|---|---|
| `num_init_children` / `max_pool` | 100 / 50 |
| `connection_cache` | on |
| `load_balance_mode` / `master_slave_mode` | on / on |
| `sr_check_period` / `health_check_period` | 10 s / 10 s |
| `child_life_time` | 300 s |

**Hardest problem:** reads go to all three nodes, so a read right after a write can hit a replica that is behind. Writes are routed to the primary by `master_slave_mode`. The config also lists the PostgreSQL settings `synchronous_commit = remote_apply` and `synchronous_standby_names = '*'`, which make a commit wait until the standbys have applied it.

### Kubernetes on GKE

`k8s/backend/`, `k8s/frontend/`, `k8s/https/`. Images are pulled from Google Artifact Registry (`asia-south1-docker.pkg.dev/<gcp-project>/genstrive-repo/{backend,frontend}`).

| Workload | CPU request / limit | Memory request / limit |
|---|---|---|
| backend | 20m / 100m | 100Mi / 1024Mi |
| frontend | 20m / 1000m | 200Mi / 1024Mi |
| pgpool | 50m / 1000m | 500Mi / 1024Mi |

- `backend-hpa`: 1–5 replicas, target 50% CPU and 80% memory.
- `app-ingress` (class `gce`): host `testwale.ai`, static IP `gke-ingress-ip`, ManagedCertificate `my-cert`, HTTP disabled. Paths `/` and `/api/proxy` go to `frontend:80`.
- The backend reads its Google credentials from the Secret `gcp-secret`, mounted at `/secrets`.
- Passwords and API keys come from the Secrets `backend-secrets` and `pgpool-secrets` through `secretKeyRef`. The pgpool config (`pgpool-config.yaml`) also holds passwords, so it is kept local like the Secret manifests. Each one has a committed `.yaml.example` template.

**Hardest problem:** LLM-backed requests run much longer than normal web requests and must not be cut off at the load balancer. `BackendConfig` objects (`backend-config`, `frontend-config`) set `timeoutSec: 3600` and are attached to the Services with the `cloud.google.com/backend-config` annotation.

### Monitoring and alerting

`prometheus-fastapi-instrumentator` exposes `/metrics` on the backend. `k8s/backend/backend-servicemonitor.yaml` (namespace `monitoring`, label `release: kind-prometheus`) tells the Prometheus Operator to scrape the `http` port every 15 s. Grafana is reached through a GKE Gateway (`gke-l7-global-external-managed`) and an HTTPRoute for `grafana.testwale.ai`, and also through a LoadBalancer Service. `k8s/grafana/alert-smtp.yaml.example` is the template for the Alertmanager config, which sends email through `smtp.gmail.com:587`.

**Hardest problem:** with the stock settings, alerts went to a `null` receiver and repeated only every 12 h. The config sends alerts to the email receiver, lowers `resolve_timeout` to 1m, `group_wait` to 10s, `group_interval` and `repeat_interval` to 2m, and routes the always-firing `Watchdog` alert to a `null` receiver so it does not send email.

## AI usage

The AI parts are small and all call Google Gemini through `google-generativeai` or LangChain.

| Where | Model(s) | What it does |
|---|---|---|
| `gemini_validator.py` (result scoring) | `gemini-1.5-flash-latest` | Scores a short or long answer against the stored answer, 0 to 1 |
| `gemini_processor.py` (test generation) | First available of `gemini-1.5-flash-latest`, `gemini-1.5-flash-001`, `gemini-1.5-pro-latest`, `gemini-pro` | Finds 3–5 subtopics from sample questions, then generates questions as JSON with the requested type and difficulty mix (3 worker threads, up to 3 retries) |
| `summarize_parser.py` (doubt solver) | `gemini-1.5-flash`, then `gemini-1.5-pro`, then `gemini-pro` | Answers the doubt when web search finds nothing |
| `ppt_chatbot.py` (PPT chat) | `gemini-2.5-flash` first, then `gemini-2.0-flash`, `gemini-1.5-flash-002`, `gemini-2.5-pro`, `gemini-2.0-pro-exp`, `gemini-1.5-pro-latest` | Answers only from the slide text, temperature 0.7, max 2048 output tokens |

## Data and storage

All data is in one PostgreSQL database (`genstrive`). Tables are defined in `backend/models.py` and in the Alembic revisions in `backend/new_db/`.

| Table | Main columns | Written by |
|---|---|---|
| `User` | `User_ID` PK, `EMAIL` unique, `Phone_number`, `User_name`, `Password_hash` (Firebase UID), `Role`, `Last_Login_at`, `Enrolled_Since` | `/auth/register_user`, `/auth/login` |
| `Questions` | `Question_ID` PK, `Grade`, `Subject`, `Chapter`, `Topic`, `Question_text`, `Pattern`, `Source`, `Difficulty`, `Marks` | `/api/add-question`, LLM top-up |
| `MCQS_options` | (`Question_ID`, `Option_label`) PK, `Option_text`, `Is_correct` | Same as above |
| `Short_Long_Answers` | `Question_ID` PK, `Answer`, `Keywords` | LLM top-up |
| `Extracted_Questions` | `id` PK, `Grade`, `Subject`, `Chapter`, `Topic`, `Question_text`, `Pattern`, `Difficulty` | Source for topic lists and LLM samples |
| `Comp_Questions` | `id` PK, `Comp_name`, `Subject`, `Chapter`, `Topic`, `Question_text`, `Difficulty`, `Pattern`, `Image_present`, `Image` (bytes) | Competitive question bank |
| `Comp_mcqs_options` | (`id`, `Option_label`) PK, `Option_text`, `is_correct` | Competitive question bank |
| `Comp_integer_answer` | `id` PK, `Answer` (float) | Competitive question bank |
| `Test_Summary` | `Test_ID` PK, `User_ID`, `Total_marks`, `Obtained_marks`, `Started_at`, `Ended_at`, `Total_time_taken`, `total_questions`, `Grade` | `/api/result` |
| `User_Tests` | (`Test_ID`, `Question_ID`) PK, `Pattern`, `Difficulty`, `Is_correct`, `Subject`, `Chapter`, `Topic` | `/api/result` |
| `User_mcq_options` | (`Test_ID`, `Question_ID`) PK, `Option_Label`, `Option_Marked`, `Is_correct` | `/api/result` |
| `User_Short_Long_answers` | (`Test_ID`, `Question_ID`) PK, `Answer_given`, `Is_correct` | `/api/result` |
| `Performance_Summary` | `Summary_ID` PK, `User_ID`, `Grade`, `Total_tests_taken`, `Total_marks`, `Avg_accuracy`, `Last_test_datestamp` | `/api/result` |
| `Weak_topics` | `ID` PK, `User_ID`, `Subject`, `Chapter`, `Topic` | `/api/result` |
| `uploaded_files` | `id` PK, `user_id` unique (UUID), `filename`, `content_type`, `file_content` (bytes), `upload_timestamp`, `file_size` | `/api/upload` |

The first migration also creates `Activity_log` and `Error_log`.

Alembic revisions in `backend/new_db/`:

| File | Revision | Change |
|---|---|---|
| `creating_database.py` | `c3bbf0f61ddd` | Creates the base tables |
| `adding_columns.py` | `b547fdd77101` | Adds `total_questions` to `Test_Summary`; `Subject`, `Chapter`, `Topic` to `User_Tests` |
| `changing_data_types.py` | `a6a7e7c20fd8` | Adds `ID` PK to `Weak_topics`; `Total_time_alloted` to integer seconds |
| `changing_column_names.py` | `2bcfa7745a68` | Renames `Grade/Comp_Exam` to `Grade` |

ER diagram of the migrated schema:

![ER diagram](backend/new_db/er_diagram_currDB.png)

Other storage: uploads are limited to 100 MB by the proxy and the Ingress. The doubt solver keeps its Gemini cache in `backend/gemini_cache.json`.

## Testing

`backend/test_db_storage.py` checks upload storage against the configured database. It saves a test PPTX record with `save_file_to_db`, reads it back with `load_file_from_db`, compares the bytes, and deletes the row.

```powershell
cd backend
python test_db_storage.py
```

The frontend has a lint script:

```powershell
cd frontend
npm run lint
```

There is no unit test suite for the API endpoints.

## Setup and running

Everything below runs natively on Windows. Docker Desktop (WSL2 backend) is used for the local database and for building images.

### Prerequisites

- Python 3.11 and Node.js 20 (the versions in the Dockerfiles)
- PostgreSQL on port 5432
- A Firebase project with email/password sign-in, and its Admin SDK service-account JSON
- A Google API key with Gemini access
- A Google Cloud service-account JSON with the Cloud Vision API enabled
- For deployment: Docker Desktop, `gcloud`, `kubectl`

### Environment variables

Backend (`backend/.env`, copied from `backend/.env.example`):

| Name | Purpose | Placeholder |
|---|---|---|
| `DB_HOST` | PostgreSQL or pgpool host | `localhost` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `DB_NAME` | Database name | `genstrive` |
| `DB_USER` | Database user | `postgres` |
| `DB_PASSWORD` | Database password | `<db-password>` |
| `GOOGLE_API_KEY` | Gemini key for answer grading, doubt solver and PPT chat. `ppt_chatbot.py` reads it from the `.env` file itself. | `<gemini-api-key>` |
| `FIREBASE_WEB_API_KEY` | Firebase web API key used by `GET /auth/get_token` | `<firebase-web-api-key>` |
| `API_KEY` | Gemini key for question generation (`generate_new_qs.py`) | `<gemini-api-key>` |
| `FIREBASE_SERVICE_ACCOUNT_KEY` | Path to the service-account JSON used by the Cloud Vision client | `<path-to-vision-service-account.json>` |
| `GOOGLE_APPLICATION_CREDENTIALS` | Set by the Dockerfile and the Deployment | `/secrets/firebase-adminsdk.json` |

`.env.example` and the Deployment also set `DB_USERNAME` and `DB_PASS`; the code reads `DB_USER` and `DB_PASSWORD`.

Frontend (`frontend/.env`): `NODE_ENV=development`, `NEXT_PUBLIC_API_URL=http://localhost:8000`. The proxy target is the `BACKEND_BASE_URL` constant in `frontend/app/api/proxy/[...slug]/route.js`. The Firebase web config comes from `frontend/.env.local` (template: `frontend/.env.local.example`):

| Name | Purpose | Placeholder |
|---|---|---|
| `NEXT_PUBLIC_FIREBASE_API_KEY` | Firebase web API key | `<firebase-web-api-key>` |
| `NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN` | Auth domain | `<project-id>.firebaseapp.com` |
| `NEXT_PUBLIC_FIREBASE_PROJECT_ID` | Firebase project ID | `<project-id>` |
| `NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET` | Storage bucket | `<project-id>.appspot.com` |
| `NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID` | Messaging sender ID | `<messaging-sender-id>` |
| `NEXT_PUBLIC_FIREBASE_APP_ID` | App ID | `<app-id>` |
| `NEXT_PUBLIC_FIREBASE_MEASUREMENT_ID` | Analytics measurement ID | `<measurement-id>` |

Next.js inlines `NEXT_PUBLIC_*` values at build time, so `.env.local` must exist before `npm run build` or `docker build`.

### 1. Start PostgreSQL

```powershell
docker run --name genstrive-db -e POSTGRES_PASSWORD=<db-password> -e POSTGRES_DB=genstrive -p 5432:5432 -d postgres
```

### 2. Start the backend

Run it from `backend/`. The code loads `firebase-adminsdk.json` and the `comp_exams/` files by relative path.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install pandas          # imported by comp_exams/kcet.py
Copy-Item .env.example .env # then fill in the values
# place the Firebase Admin SDK key at backend\firebase-adminsdk.json (format: firebase-adminsdk.json.example)
python create_uploaded_files_table.py
uvicorn app:app --host 0.0.0.0 --port 8000
```

Check it: `Invoke-RestMethod http://localhost:8000/health`. FastAPI's interactive docs are at `http://localhost:8000/docs`.

### 3. Start the frontend

```powershell
cd frontend
Copy-Item .env.local.example .env.local # then fill in the values
npm install
npm run dev
```

Open `http://localhost:3000`.

## Deployment

The app is deployed by hand to GKE: build the images, push them to Artifact Registry, and apply the manifests. Replace `<gcp-project>` with your project and update the `image:` fields in `k8s/backend/backend-deployment.yaml` and `k8s/frontend/frontend-deployment.yaml` to match.

```powershell
gcloud auth configure-docker asia-south1-docker.pkg.dev

docker build -t asia-south1-docker.pkg.dev/<gcp-project>/genstrive-repo/backend ./backend
docker push asia-south1-docker.pkg.dev/<gcp-project>/genstrive-repo/backend
docker build -t asia-south1-docker.pkg.dev/<gcp-project>/genstrive-repo/frontend ./frontend
docker push asia-south1-docker.pkg.dev/<gcp-project>/genstrive-repo/frontend

kubectl create secret generic gcp-secret `
  --from-file=firebase-adminsdk.json=<path-to-firebase-adminsdk.json> `
  --from-file=cloudsql-creds.json=<path-to-service-account.json>
gcloud compute addresses create gke-ingress-ip --global

# real values go in these local files; they are git-ignored
Copy-Item k8s/backend/backend-secrets.yaml.example k8s/backend/backend-secrets.yaml
Copy-Item k8s/pgpool/pgpool-secrets.yaml.example k8s/pgpool/pgpool-secrets.yaml
Copy-Item k8s/pgpool/pgpool-config.yaml.example k8s/pgpool/pgpool-config.yaml
# fill in the placeholders, then:

kubectl apply -f k8s/pgpool/
kubectl apply -f k8s/backend/
kubectl apply -f k8s/frontend/
kubectl apply -f k8s/https/
kubectl apply -f k8s/grafana/gateway.yaml -f k8s/grafana/grafana-route.yaml -f k8s/grafana/grafana-lb-svc.yaml
```

The backend image copies the whole `backend/` folder, including `firebase-adminsdk.json`, which `auth.py` loads from the working directory `/app`. The ServiceMonitor and Grafana manifests expect a Prometheus Operator stack (Prometheus, Grafana, Alertmanager) running as release `kind-prometheus` in namespace `monitoring`. Copy `k8s/grafana/alert-smtp.yaml.example` to `alert-smtp.yaml` and set the alert email to get that stack's Alertmanager config.

## Project structure

```
.
├── backend/                  FastAPI service
│   ├── app.py                App entry point: routers, /metrics, health checks
│   ├── auth.py               /auth routes, Firebase token check
│   ├── generate_test_api.py  Test generation
│   ├── result.py             Scoring and result storage
│   ├── upload_ppt.py         PPT/PDF upload and chat routes
│   ├── models.py             SQLAlchemy models
│   ├── comp_exams/           Paper builder scripts and exam pattern JSON
│   ├── new_db/               Alembic revisions and ER diagram
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                 Next.js app
│   ├── app/api/proxy/        Catch-all proxy to the backend
│   ├── app/pages/            Page components (tests, dashboard, auth, admin)
│   └── Dockerfile
└── k8s/
    ├── backend/              Deployment, Service, HPA, BackendConfig, ServiceMonitor
    ├── frontend/             Deployment, Service, BackendConfig
    ├── pgpool/               Pgpool-II ConfigMap, Deployment, Service
    ├── https/                Ingress and ManagedCertificate
    └── grafana/              Gateway, HTTPRoute, Grafana Service, Alertmanager config
```
