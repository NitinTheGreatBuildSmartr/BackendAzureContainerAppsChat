# Gemini Streaming Backend

FastAPI backend that streams Gemini responses to a Next.js frontend via Server-Sent Events (SSE).

## Architecture

```
Frontend (Next.js)  ──POST /api/chat──▶  FastAPI  ──stream=True──▶  Gemini API
                    ◀──SSE: data: {...}──           ◀──Token chunks──
```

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

## Virtual Environment Setup

### Windows
```cmd
cd c:\Users\-THE-GREAT-\Downloads\CotainerappPython
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### Linux/Mac
```bash
cd /path/to/CotainerappPython
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
# Required
GEMINI_API_KEY=your-google-ai-api-key

# Optional
CORS_ORIGINS=*                    # Comma-separated origins, or * for all
GEMINI_MODEL=gemini-2.0-flash     # Gemini model to use
```

## Local Development

```cmd
# Windows (inside activated venv)
set GEMINI_API_KEY=your-api-key
uvicorn app.main:app --reload --port 8000
```

```bash
# Linux/Mac (inside activated venv)
export GEMINI_API_KEY=your-api-key
uvicorn app.main:app --reload --port 8000
```

## Test Endpoints

### Health Check
```bash
curl http://localhost:8000/health
```

### Chat (Streaming)
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Say hello in 5 words"}'
```

Expected response (streamed):
```
data: {"text":"Hello"}

data: {"text":" there"}

data: {"text":"!"}

data: [DONE]
```

## Docker

### Build
```bash
docker build -t gemini-stream-backend .
```

### Run
```bash
docker run -p 8000:8000 -e GEMINI_API_KEY=your-key gemini-stream-backend
```

## Azure Container Apps Deployment

### Prerequisites
- Azure CLI installed
- Docker installed
- Azure Container Registry (ACR) created

### Deploy

```bash
# 1. Login to Azure
az login

# 2. Login to ACR
az acr login --name <your-acr>

# 3. Build and push image
docker build -t <your-acr>.azurecr.io/gemini-stream-backend:latest .
docker push <your-acr>.azurecr.io/gemini-stream-backend:latest

# 4. Create resource group (if needed)
az group create --name rg-gemini-backend --location eastus

# 5. Create Container Apps environment
az containerapp env create \
  --name gemini-env \
  --resource-group rg-gemini-backend \
  --location eastus

# 6. Deploy Container App
az containerapp create \
  --name gemini-stream-api \
  --resource-group rg-gemini-backend \
  --environment gemini-env \
  --image <your-acr>.azurecr.io/gemini-stream-backend:latest \
  --target-port 8000 \
  --ingress external \
  --registry-server <your-acr>.azurecr.io \
  --env-vars GEMINI_API_KEY=secretref:gemini-key CORS_ORIGINS=https://your-frontend.com \
  --secrets gemini-key=<your-api-key>

# 7. Get the app URL
az containerapp show \
  --name gemini-stream-api \
  --resource-group rg-gemini-backend \
  --query properties.configuration.ingress.fqdn \
  -o tsv
```

## Frontend Integration

Update your Next.js `.env.local`:

```env
NEXT_PUBLIC_API_URL=https://gemini-stream-api.<region>.azurecontainerapps.io/api/chat
```

In your `page.tsx`:

```typescript
const response = await fetch(
  process.env.NEXT_PUBLIC_API_URL || "/api/chat",
  {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  }
);

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  
  const chunk = decoder.decode(value);
  // Parse SSE: data: {"text":"..."}\n\n
  const lines = chunk.split("\n\n");
  for (const line of lines) {
    if (line.startsWith("data: ") && line !== "data: [DONE]") {
      const json = JSON.parse(line.slice(6));
      // Append json.text to your output
    }
  }
}
```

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
data: {"text":"First chunk"}

data: {"text":" second chunk"}

data: [DONE]
```

### GET /health

**Response:**
```json
{
  "status": "healthy"
}
```
