# Gemini Streaming Backend

FastAPI backend that streams Gemini responses via Server-Sent Events (SSE).

## 🚀 Live Deployment

**URL**: https://gemini-streaming-api.wittywave-e211315f.canadacentral.azurecontainerapps.io

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API info |
| `/health` | GET | Health check |
| `/api/chat` | POST | Streaming chat (SSE) |

---

## Architecture

```
Frontend  ──POST /api/chat──▶  FastAPI + Uvicorn  ──stream=True──▶  Gemini API
          ◀──SSE: data: {...}──                   ◀──Token chunks──
```

### What is Uvicorn?

**Uvicorn** is a lightning-fast ASGI (Asynchronous Server Gateway Interface) server for Python. It:

- Runs the FastAPI application in production
- Handles concurrent connections efficiently using async I/O
- Supports HTTP/1.1 and WebSockets
- Enables real-time streaming (SSE) without blocking

```bash
# Uvicorn command breakdown
uvicorn app.main:app --host 0.0.0.0 --port 8000
#       └─────┬────┘  └────┬────┘  └───┬───┘
#         module:var    bind all IPs   port
```

---

## Project Structure

```
CotainerappPython/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app, CORS, routes
│   ├── config.py        # Environment configuration
│   └── routes/
│       ├── __init__.py
│       └── chat.py      # /api/chat SSE streaming
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── .env.example
└── README.md
```

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_API_KEY` | ✅ | - | Google AI API key |
| `CORS_ORIGINS` | ❌ | `*` | Allowed origins (comma-separated) |
| `GEMINI_MODEL` | ❌ | `gemini-2.0-flash` | Gemini model to use |

---

## Local Development

### 1. Setup Virtual Environment

```powershell
# Windows
cd c:\Users\-THE-GREAT-\Downloads\CotainerappPython
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

```powershell
copy .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

### 3. Run with Uvicorn

```powershell
# Development mode (auto-reload on file changes)
uvicorn app.main:app --reload --port 8000

# Production mode
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 4. Test Endpoints

```powershell
# Health check
curl http://localhost:8000/health

# Chat (streaming)
curl -X POST http://localhost:8000/api/chat -H "Content-Type: application/json" -d "{\"message\": \"Hello!\"}"
```

---

## Docker

### Build & Run Locally

```powershell
# Build image
docker build -t gemini-streaming-api .

# Run container
docker run -p 8000:8000 -e GEMINI_API_KEY=your-key gemini-streaming-api
```

---

## 🔄 Azure Container Apps Deployment

### Current Deployment

| Resource | Value |
|----------|-------|
| Resource Group | `IIVY` |
| Environment | `gemini-streaming-api-env` |
| Container App | `gemini-streaming-api` |
| Image | `nitinthegreat/gemini-streaming-api:latest` |
| Location | Canada Central |
| Replicas | 1-3 (auto-scale) |

### Redeploy After Code Changes

```powershell
# 1. Build new image
docker build -t nitinthegreat/gemini-streaming-api:latest .

# 2. Push to Docker Hub
docker push nitinthegreat/gemini-streaming-api:latest

# 3. Update Container App (pulls latest image)
az containerapp update --name gemini-streaming-api --resource-group IIVY --image nitinthegreat/gemini-streaming-api:latest
```

### Update Environment Variables

```powershell
# Update single variable
az containerapp update --name gemini-streaming-api --resource-group IIVY --set-env-vars "CORS_ORIGINS=https://myapp.com"

# Update multiple variables
az containerapp update --name gemini-streaming-api --resource-group IIVY --set-env-vars "GEMINI_API_KEY=new-key" "GEMINI_MODEL=gemini-pro"
```

### View Logs

```powershell
az containerapp logs show --name gemini-streaming-api --resource-group IIVY --follow
```

### Restart Container

```powershell
az containerapp revision restart --name gemini-streaming-api --resource-group IIVY --revision $(az containerapp revision list --name gemini-streaming-api --resource-group IIVY --query "[0].name" -o tsv)
```

### Fresh Deployment (New Environment)

```powershell
# Login to Azure
az login

# Deploy (builds, pushes to Docker Hub, creates container app)
az containerapp up --name gemini-streaming-api --resource-group IIVY --location canadacentral --source . --ingress external --target-port 8000 --env-vars "GEMINI_API_KEY=your-key" "CORS_ORIGINS=*" "GEMINI_MODEL=gemini-2.0-flash"
```

---

## Frontend Integration

### Next.js Example

```typescript
const API_URL = 'https://gemini-streaming-api.wittywave-e211315f.canadacentral.azurecontainerapps.io/api/chat';

async function chat(message: string) {
  const response = await fetch(API_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  });

  const reader = response.body!.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    
    const chunk = decoder.decode(value);
    const lines = chunk.split('\n\n');
    
    for (const line of lines) {
      if (line.startsWith('data: ') && line !== 'data: [DONE]') {
        const { text } = JSON.parse(line.slice(6));
        console.log(text); // Append to UI
      }
    }
  }
}
```

### React Hook Example

```typescript
function useGeminiStream() {
  const [response, setResponse] = useState('');
  const [loading, setLoading] = useState(false);

  const sendMessage = async (message: string) => {
    setLoading(true);
    setResponse('');

    const res = await fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message }),
    });

    const reader = res.body!.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      for (const line of chunk.split('\n\n')) {
        if (line.startsWith('data: ') && !line.includes('[DONE]')) {
          const { text } = JSON.parse(line.slice(6));
          setResponse(prev => prev + text);
        }
      }
    }
    setLoading(false);
  };

  return { response, loading, sendMessage };
}
```

---

## API Reference

### POST /api/chat

**Request:**
```json
{
  "message": "Your prompt here"
}
```

**Response:** SSE stream
```
data: {"text":"First"}

data: {"text":" chunk"}

data: [DONE]
```

### GET /health

**Response:**
```json
{"status": "healthy"}
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Container not starting | Check logs: `az containerapp logs show --name gemini-streaming-api --resource-group IIVY` |
| CORS errors | Update `CORS_ORIGINS` env var with your frontend domain |
| API key errors | Verify `GEMINI_API_KEY` is set correctly |
| Connection refused | Ensure ingress is `external` and port is `8000` |
