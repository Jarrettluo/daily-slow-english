#!/usr/bin/env python3
"""
Edge TTS Server - Free natural English TTS using Microsoft Edge
Run: python tts_server.py
API: POST /tts with {"text": "Hello", "voice": "en-US-AndrewNeural"}
"""

import asyncio
import base64
import json
from aiohttp import web
import edge_tts

VOICES = [
    "en-US-AndrewNeural",
    "en-US-AriaNeural", 
    "en-US-GuyNeural",
    "en-US-JennyNeural",
    "en-GB-RyanNeural",
    "en-GB-SoniaNeural",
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
    try:
        data = await request.json()
        text = data.get("text", "")
        voice = data.get("voice", "en-US-AndrewNeural")
        rate = data.get("rate", "+0%")
        pitch = data.get("pitch", "+0Hz")
        
        if not text:
            return web.json_response({"error": "text is required"}, status=400)
        
        # Create communicate object
        communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
        
        # Collect audio data
        audio_data = bytearray()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_data.extend(chunk["data"])
        
        # Convert to base64
        audio_b64 = base64.b64encode(bytes(audio_data)).decode()
        
        return web.json_response({
            "audio": audio_b64,
            "voice": voice,
            "text": text
        })
        
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)

async def voices_handler(request):
    return web.json_response({"voices": VOICES})

async def options_handler(request):
    return web.Response(headers={
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'POST, GET, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type'
    })

app = web.Application(middlewares=[cors_middleware])
app.router.add_post("/tts", tts_handler)
app.router.add_get("/voices", voices_handler)
app.router.add_options("/tts", options_handler)

if __name__ == "__main__":
    print("Edge TTS Server starting on port 6005...")
    print(f"Voices: {VOICES}")
    web.run_app(app, host="0.0.0.0", port=6005)