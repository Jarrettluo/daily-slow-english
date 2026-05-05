#!/usr/bin/env python3
"""
Edge TTS Server - Free natural English TTS using Microsoft Edge
Run: python tts_server.py
API: POST /tts             - basic TTS, returns audio only (streaming)
     POST /tts_with_timing - TTS with word timings for highlighting
"""

import asyncio
import base64
import hashlib
import json
import os
import sqlite3
from aiohttp import web
import edge_tts

DB_PATH = os.path.join(os.path.dirname(__file__), "tts_cache.db")

# Initialize SQLite cache
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tts_cache (
            cache_key TEXT PRIMARY KEY,
            audio_b64 TEXT NOT NULL,
            voice TEXT NOT NULL,
            text TEXT NOT NULL,
            words TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.close()

init_db()

def make_cache_key(text, voice, rate, pitch):
    """Generate a unique cache key from request parameters."""
    data = f"{text}|{voice}|{rate}|{pitch}"
    return hashlib.sha256(data.encode()).hexdigest()

def get_cached(key):
    """Return cached audio data or None."""
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT audio_b64, words FROM tts_cache WHERE cache_key = ?", (key,)).fetchone()
    conn.close()
    if row:
        return row[0], row[1]
    return None

def set_cached(key, audio_b64, voice, text, words=None):
    """Store audio in cache."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR REPLACE INTO tts_cache (cache_key, audio_b64, voice, text, words) VALUES (?, ?, ?, ?, ?)",
        (key, audio_b64, voice, text, words)
    )
    conn.commit()
    conn.close()

VOICES = [
    # English
    "en-US-AndrewNeural",
    "en-US-AriaNeural",
    "en-US-GuyNeural",
    "en-US-JennyNeural",
    "en-GB-RyanNeural",
    "en-GB-SoniaNeural",
    # Chinese
    "zh-CN-XiaoxiaoNeural",
    "zh-CN-YunxiNeural",
    "zh-CN-YunyangNeural",
    "zh-CN-XiaoyiNeural",
    "zh-CN-YunjianNeural",
    "zh-CN-YunxiaNeural",
    "zh-HK-HiuGaaiNeural",
    "zh-HK-HiuMaanNeural",
    "zh-TW-HsiaoChenNeural",
    "zh-TW-HsiaoYuNeural",
]

async def cors_middleware(app, handler):
    async def middleware(request):
        response = await handler(request)
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'POST, GET, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        return response
    return middleware


async def tts_handler(request):
    """
    Streaming TTS - returns audio chunks as they are generated.
    Client can start playback before synthesis is complete.
    """
    try:
        data = await request.json()
        text = data.get("text", "")
        voice = data.get("voice", "en-US-AndrewNeural")
        rate = data.get("rate", "+0%")
        pitch = data.get("pitch", "+0Hz")

        if not text:
            return web.json_response({"error": "text is required"}, status=400)

        # Create streaming response - set CORS headers BEFORE prepare
        response = web.StreamResponse(
            status=200,
            headers={
                'Content-Type': 'audio/mpeg',
                'Transfer-Encoding': 'chunked',
                'Accept-Ranges': 'none',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type',
            }
        )
        await response.prepare(request)

        # Stream audio chunks directly
        communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                try:
                    await response.write(chunk["data"])
                except ConnectionResetError:
                    # Client disconnected mid-stream, abort gracefully
                    break

        await response.write_eof()
        return response

    except ConnectionResetError:
        # Client disconnected, no response needed
        raise
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)


async def tts_with_timing_handler(request):
    """
    Returns audio + word timings for synchronized highlighting.
    Word timings are in milliseconds relative to audio start.
    Uses SINGLE call to edge_tts instead of two. Uses cache.
    """
    try:
        data = await request.json()
        text = data.get("text", "")
        voice = data.get("voice", "en-US-AndrewNeural")
        rate = data.get("rate", "+0%")
        pitch = data.get("pitch", "+0Hz")

        if not text:
            return web.json_response({"error": "text is required"}, status=400)

        # Check cache first
        cache_key = make_cache_key(text, voice, rate, pitch)
        cached = get_cached(cache_key)
        if cached:
            audio_b64, words_json = cached
            words = json.loads(words_json) if words_json else []
            return web.json_response({
                "audio": audio_b64,
                "voice": voice,
                "text": text,
                "words": words,
                "cached": True
            })

        # Collect word timings and audio in SINGLE stream call
        communicate = edge_tts.Communicate(
            text, voice, rate=rate, pitch=pitch, boundary='WordBoundary'
        )
        words = []
        audio_data = bytearray()

        async for chunk in communicate.stream():
            if chunk["type"] == "WordBoundary":
                offset_ms = chunk["offset"] / 10 / 1000
                duration_ms = chunk["duration"] / 10 / 1000
                words.append({
                    "text": chunk["text"],
                    "offset": round(offset_ms, 2),
                    "duration": round(duration_ms, 2)
                })
            elif chunk["type"] == "audio":
                audio_data.extend(chunk["data"])

        audio_b64 = base64.b64encode(bytes(audio_data)).decode()
        set_cached(cache_key, audio_b64, voice, text, json.dumps(words))

        return web.json_response({
            "audio": audio_b64,
            "voice": voice,
            "text": text,
            "words": words,
            "cached": False
        })

    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)


async def voices_handler(request):
    return web.json_response({"voices": VOICES})


async def cache_stats_handler(request):
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT COUNT(*) FROM tts_cache").fetchone()
    conn.close()
    return web.json_response({"cached_count": row[0] if row else 0})


async def cache_clear_handler(request):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM tts_cache")
    conn.commit()
    conn.close()
    return web.json_response({"message": "Cache cleared"})


async def options_handler(request):
    return web.Response(headers={
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'POST, GET, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type'
    })


app = web.Application(middlewares=[cors_middleware])
app.router.add_post("/tts", tts_handler)
app.router.add_post("/tts_with_timing", tts_with_timing_handler)
app.router.add_get("/voices", voices_handler)
app.router.add_get("/cache/stats", cache_stats_handler)
app.router.add_post("/cache/clear", cache_clear_handler)
app.router.add_options("/tts", options_handler)
app.router.add_options("/tts_with_timing", options_handler)
app.router.add_options("/cache/stats", options_handler)
app.router.add_options("/cache/clear", options_handler)

if __name__ == "__main__":
    print("Edge TTS Server starting on port 6006...")
    print(f"Voices: {VOICES}")
    print(f"Cache DB: {DB_PATH}")
    print("\nEndpoints:")
    print("  POST /tts              - streaming TTS (audio chunks as generated)")
    print("  POST /tts_with_timing  - TTS with word timings for highlighting (cached)")
    print("  GET  /voices           - list available voices")
    print("  GET  /cache/stats      - cache statistics")
    print("  POST /cache/clear      - clear the cache")
    web.run_app(app, host="0.0.0.0", port=6006)
