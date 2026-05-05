#!/usr/bin/env python3
"""
Edge TTS Server - Free natural English TTS using Microsoft Edge
Run: python tts_server.py
API: POST /tts with {"text": "Hello", "voice": "en-US-AndrewNeural"}
     POST /tts_with_timing - returns audio + word timings for highlighting
"""

import asyncio
import base64
import json
from aiohttp import web
import edge_tts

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


async def tts_with_timing_handler(request):
    """
    Returns audio + word timings for synchronized highlighting.
    Word timings are in milliseconds relative to audio start.
    """
    try:
        data = await request.json()
        text = data.get("text", "")
        voice = data.get("voice", "en-US-AndrewNeural")
        rate = data.get("rate", "+0%")
        pitch = data.get("pitch", "+0Hz")

        if not text:
            return web.json_response({"error": "text is required"}, status=400)

        # Get word timings
        communicate_words = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary='WordBoundary')
        words = []
        async for chunk in communicate_words.stream():
            if chunk["type"] == "WordBoundary":
                # offset and duration are in 100-nanosecond units
                offset_ms = chunk["offset"] / 10 / 1000
                duration_ms = chunk["duration"] / 10 / 1000
                words.append({
                    "text": chunk["text"],
                    "offset": round(offset_ms, 2),
                    "duration": round(duration_ms, 2)
                })

        # Get audio
        communicate_audio = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
        audio_data = bytearray()
        async for chunk in communicate_audio.stream():
            if chunk["type"] == "audio":
                audio_data.extend(chunk["data"])

        audio_b64 = base64.b64encode(bytes(audio_data)).decode()

        return web.json_response({
            "audio": audio_b64,
            "voice": voice,
            "text": text,
            "words": words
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
app.router.add_post("/tts_with_timing", tts_with_timing_handler)
app.router.add_get("/voices", voices_handler)
app.router.add_options("/tts", options_handler)
app.router.add_options("/tts_with_timing", options_handler)

if __name__ == "__main__":
    print("Edge TTS Server starting on port 6006...")
    print(f"Voices: {VOICES}")
    print("\nEndpoints:")
    print("  POST /tts            - basic TTS, returns audio only")
    print("  POST /tts_with_timing - TTS with word timings for highlighting")
    print("  GET  /voices         - list available voices")
    web.run_app(app, host="0.0.0.0", port=6006)