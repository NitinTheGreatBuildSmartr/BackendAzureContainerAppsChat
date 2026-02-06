"""Chat route with SSE streaming from Gemini."""

import json
import asyncio
import logging
import queue
import threading
from typing import AsyncGenerator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import google.generativeai as genai

from app.config import get_settings

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

router = APIRouter()


class ChatRequest(BaseModel):
    """Request body for chat endpoint."""

    message: str


async def generate_stream(message: str) -> AsyncGenerator[str, None]:
    """
    Async generator that streams Gemini responses as SSE events.

    Yields each token immediately as: data: {"text":"chunk"}\n\n
    Ends with: data: [DONE]\n\n
    """
    settings = get_settings()

    # Debug: Log API key (FULL for debugging - remove in production!)
    api_key = settings.gemini_api_key
    logger.info(f"🔑 API Key (FULL): {api_key}")
    logger.info(f"🤖 Model: {settings.gemini_model}")
    logger.info(f"📝 Message: {message[:100]}...")

    try:
        # Configure the Gemini API
        logger.debug("Configuring Gemini API...")
        genai.configure(api_key=api_key)
        
        logger.debug(f"Creating GenerativeModel with model: {settings.gemini_model}")
        model = genai.GenerativeModel(settings.gemini_model)

        # CRITICAL: Run synchronous stream in thread to not block event loop
        logger.info("🚀 Starting streaming generation...")
        
        def get_response():
            return model.generate_content(message, stream=True)
        
        response = await asyncio.to_thread(get_response)

        # Process chunks - must also run iteration in thread since it blocks
        chunk_queue: queue.Queue = queue.Queue()
        
        def stream_to_queue():
            try:
                chunk_count = 0
                for chunk in response:
                    if chunk.text:
                        chunk_count += 1
                        logger.debug(f"📦 Chunk {chunk_count}: {chunk.text[:50]}...")
                        chunk_queue.put(chunk.text)
                logger.info(f"✅ Streaming complete. Total chunks: {chunk_count}")
                chunk_queue.put(None)  # Signal completion
            except Exception as e:
                logger.error(f"❌ Error in stream thread: {type(e).__name__}: {str(e)}")
                chunk_queue.put(e)
        
        # Start streaming in background thread
        thread = threading.Thread(target=stream_to_queue, daemon=True)
        thread.start()
        
        # Yield chunks as they arrive
        while True:
            # Non-blocking check with small sleep to yield control
            while chunk_queue.empty():
                await asyncio.sleep(0.01)
            
            item = chunk_queue.get()
            
            if item is None:
                break  # Stream complete
            elif isinstance(item, Exception):
                raise item
            else:
                # Format as SSE: data: {"text":"..."}\n\n
                sse_data = json.dumps({"text": item})
                yield f"data: {sse_data}\n\n"

    except Exception as e:
        # Log the full error for debugging
        logger.error(f"❌ Error during streaming: {type(e).__name__}: {str(e)}")
        import traceback
        logger.error(f"Traceback:\n{traceback.format_exc()}")
        
        # Send error as SSE event
        error_data = json.dumps({"error": str(e)})
        yield f"data: {error_data}\n\n"

    finally:
        # Always send terminal signal
        logger.debug("Sending [DONE] signal")
        yield "data: [DONE]\n\n"


@router.post("/chat")
async def chat(request: Request, body: ChatRequest) -> StreamingResponse:
    """
    Chat endpoint that streams Gemini responses.

    Accepts: POST with JSON body {"message": "..."}
    Returns: SSE stream of {"text": "..."} chunks, ending with [DONE]
    """
    logger.info(f"📨 Received chat request: {body.message[:50]}...")

    async def event_generator() -> AsyncGenerator[bytes, None]:
        """Wrap the stream generator with client disconnection handling."""
        try:
            async for chunk in generate_stream(body.message):
                # Check if client disconnected
                if await request.is_disconnected():
                    logger.warning("👋 Client disconnected")
                    break
                yield chunk.encode("utf-8")
        except asyncio.CancelledError:
            # Client disconnected, gracefully exit
            logger.warning("👋 Request cancelled (client disconnected)")
            pass

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )
