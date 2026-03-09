# Mongo CRUD

A FastAPI application providing REST CRUD operations backed by MongoDB. Supports a general-purpose item collection and a file storage system using MongoDB GridFS, with a separate metadata collection for querying and filtering uploaded files.

## Stack

| Component | Technology |
|---|---|
| Web framework | FastAPI + Uvicorn |
| ODM | Beanie 2.x (async MongoDB ODM) |
| Database driver | PyMongo 4.9+ async (motor deprecated May 2025) |
| File storage | MongoDB GridFS via `gridfs.AsyncGridFSBucket` |
| Validation | Pydantic v2 + pydantic-settings |
| Package manager | uv |
| Local DB | Docker Compose (MongoDB 8.0 + Mongo Express) |

---

## How It Works

### Project Structure

```
app/
├── config.py          # Loads settings from .env using pydantic-settings
├── database.py        # MongoDB client, Beanie initialisation, GridFS bucket
├── main.py            # FastAPI app, lifespan, router registration
├── models/
│   ├── item.py        # Item Beanie Document + ItemCreate/ItemUpdate schemas
│   └── file_metadata.py  # FileMetadata Beanie Document + FileMetadataUpdate
├── routes/
│   ├── item.py        # Item HTTP route handlers
│   └── files.py       # File upload/download/metadata route handlers
└── crud/
    ├── item.py        # Item database operations (Beanie)
    └── files.py       # GridFS + FileMetadata database operations
tests/
├── conftest.py        # Shared fixtures: AsyncClient, DB init, cleanup
├── test_items.py      # Item CRUD endpoint tests
└── test_files.py      # File upload/download/metadata tests
docker/
└── mongo-init.js      # Creates app_user and initialises collections on first run
docker-compose.yml         # Dev: MongoDB 8.0 + Mongo Express UI
docker-compose.test.yml    # Test: isolated MongoDB on port 27018 (tmpfs, no persistence)
```

### Collections

**`items`** — general-purpose CRUD collection managed by Beanie.

**`file_metadata`** — stores queryable metadata for uploaded files: filename, content type,
size, description, tags, uploader, and a `gridfs_id` reference to the raw binary stored in GridFS.

**GridFS (`fs.files` + `fs.chunks`)** — stores binary file data, automatically chunked for
files larger than 16 MB.

### File Upload Flow

```
POST /api/v1/files/  (multipart)
        │
        ├─ 1. Read bytes from UploadFile
        ├─ 2. Write to GridFS → returns gridfs_id (ObjectId)
        └─ 3. Insert FileMetadata document with gridfs_id reference
```

The `gridfs_id` field is an explicit foreign key linking `FileMetadata` to the GridFS file.
This separation lets you query, filter, and tag files using Beanie without touching binary storage.

### File Delete Flow

```
DELETE /api/v1/files/{id}
        │
        ├─ 1. Delete GridFS file by gridfs_id  ← if this fails, metadata survives for retry
        └─ 2. Delete FileMetadata document
```

### Startup / Shutdown

FastAPI's `lifespan` context manager in `main.py` handles database lifecycle:
- **Startup**: creates `AsyncMongoClient`, calls `init_beanie()` to register Document models,
  creates `AsyncGridFSBucket`
- **Shutdown**: closes the MongoDB client cleanly

---

## API Endpoints

All endpoints are prefixed with `/api/v1`.

### Items

| Method | Path | Description |
|---|---|---|
| `POST` | `/items/` | Create an item |
| `GET` | `/items/` | List all items |
| `GET` | `/items/{id}` | Get a single item |
| `PATCH` | `/items/{id}` | Partially update an item |
| `DELETE` | `/items/{id}` | Delete an item |

**Item schema:**
```json
{
  "name": "Widget",
  "description": "An optional description",
  "price": 9.99,
  "in_stock": true
}
```

### Files

| Method | Path | Description |
|---|---|---|
| `POST` | `/files/` | Upload a file (multipart) |
| `GET` | `/files/` | List file metadata (filterable) |
| `GET` | `/files/{id}` | Get file metadata |
| `GET` | `/files/{id}/download` | Download file content |
| `PATCH` | `/files/{id}` | Update metadata (description/tags only) |
| `DELETE` | `/files/{id}` | Delete file and metadata |

**Upload form fields:** `file` (required), `description`, `tags` (repeatable), `uploader`

**List query params:** `?content_type=image/png`, `?tags=invoice&tags=2025`

---

## Running the Project

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) + Docker Compose
- [uv](https://docs.astral.sh/uv/) — install via `curl -LsSf https://astral.sh/uv/install.sh | sh`

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure environment

Create a `.env` file in the project root:

```ini
MONGODB_URL=mongodb://app_user:app_password@localhost:27017/mongo_crud
DATABASE_NAME=mongo_crud
GRIDFS_BUCKET_NAME=uploads
```

### 3. Start the database

```bash
# Start MongoDB + Mongo Express (runs in background)
docker compose up -d

# Check both containers are healthy
docker compose ps
```

Mongo Express (web UI for browsing collections) is available at `http://localhost:8081`.

### 4. Run the application

```bash
uv run uvicorn app.main:app --reload
```

The API is available at `http://localhost:8000`.
Interactive docs (Swagger UI) are at `http://localhost:8000/docs`.

### 5. Stop the database

```bash
docker compose down

# To also wipe all stored data:
docker compose down -v
```

---

## Running Tests

Tests run against an isolated MongoDB instance on port 27018 using an in-memory (tmpfs) volume,
so data is automatically discarded when the container stops.

```bash
# Start the test database
docker compose -f docker-compose.test.yml up -d

# Run all tests
uv run pytest tests/ -v

# Stop and discard the test database
docker compose -f docker-compose.test.yml down
```

---

## Example Requests

### Create an item

```bash
curl -X POST http://localhost:8000/api/v1/items/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Widget", "price": 9.99}'
```

### Upload a file

```bash
curl -X POST http://localhost:8000/api/v1/files/ \
  -F "file=@/path/to/document.pdf" \
  -F "description=Q1 Report" \
  -F "tags=finance" \
  -F "tags=2025"
```

### Download a file

```bash
curl -OJ http://localhost:8000/api/v1/files/{id}/download
```

### List files by tag

```bash
curl "http://localhost:8000/api/v1/files/?tags=finance&tags=2025"
```
