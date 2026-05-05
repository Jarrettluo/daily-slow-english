# Edge TTS Server

基于 Microsoft Edge 的免费自然语音 TTS 服务，使用 edge-tts 库实现。

## 启动服务

```bash
cd tts
pip install edge-tts aiohttp
python tts_server.py
```

服务启动后运行在 `http://0.0.0.0:6006`

## 接口说明

### 1. 语音合成 `/tts` (流式)

**请求**
```json
POST /tts
Content-Type: application/json

{
  "text": "Hello world",
  "voice": "en-US-AndrewNeural",
  "rate": "+0%",
  "pitch": "+0Hz"
}
```

**响应**
- `Content-Type: audio/mpeg`
- 采用 chunked 传输编码，音频块在生成时立即返回
- 客户端可以在合成完成前开始播放

**前端调用示例**
```javascript
const response = await fetch(`${API_URL}/tts`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ text, voice, rate, pitch })
});
const blob = await response.blob();
const audioUrl = URL.createObjectURL(blob);
// 立即播放，无需等待整个音频生成
```

**参数说明**
- `text` (必填): 要合成的文本
- `voice` (选填): 语音名称，默认 `en-US-AndrewNeural`
- `rate` (选填): 语速，格式如 `+0%` 或 `-10%`，默认 `+0%`
- `pitch` (选填): 音高，格式如 `+0Hz` 或 `-5Hz`，默认 `+0Hz`

---

### 2. 带时间戳的语音合成 `/tts_with_timing`

返回音频和单词时间戳，用于实现语音高亮同步。

**请求**
```json
POST /tts_with_timing
Content-Type: application/json

{
  "text": "Hello world",
  "voice": "en-US-AndrewNeural",
  "rate": "+0%",
  "pitch": "+0Hz"
}
```

**响应**
```json
{
  "audio": "<base64编码的MP3音频>",
  "voice": "en-US-AndrewNeural",
  "text": "Hello world",
  "words": [
    {"text": "Hello", "offset": 0.0, "duration": 300.0},
    {"text": "world", "offset": 310.0, "duration": 250.0}
  ]
}
```

`words` 数组中每个对象：
- `text`: 单词文本
- `offset`: 该单词在音频中的起始时间（毫秒）
- `duration`: 该单词的持续时间（毫秒）

---

### 3. 获取可用语音列表 `/voices`

**请求**
```
GET /voices
```

**响应**
```json
{
  "voices": [
    "en-US-AndrewNeural",
    "en-US-AriaNeural",
    "en-US-GuyNeural",
    "en-US-JennyNeural",
    "en-GB-RyanNeural",
    "en-GB-SoniaNeural",
    "zh-CN-XiaoxiaoNeural",
    "zh-CN-YunxiNeural",
    "zh-CN-YunyangNeural",
    "zh-CN-XiaoyiNeural",
    "zh-CN-YunjianNeural",
    "zh-CN-YunxiaNeural",
    "zh-HK-HiuGaaiNeural",
    "zh-HK-HiuMaanNeural",
    "zh-TW-HsiaoChenNeural",
    "zh-TW-HsiaoYuNeural"
  ]
}
```

## 可用语音

| 语音 | 语言 | 性别 |
|------|------|------|
| en-US-AndrewNeural | 英语(美国) | 男 |
| en-US-AriaNeural | 英语(美国) | 女 |
| en-US-GuyNeural | 英语(美国) | 男 |
| en-US-JennyNeural | 英语(美国) | 女 |
| en-GB-RyanNeural | 英语(英国) | 男 |
| en-GB-SoniaNeural | 英语(英国) | 女 |
| zh-CN-XiaoxiaoNeural | 中文(普通话) | 女 |
| zh-CN-YunxiNeural | 中文(普通话) | 男 |
| zh-CN-YunyangNeural | 中文(普通话) | 男 |
| zh-CN-XiaoyiNeural | 中文(普通话) | 女 |
| zh-CN-YunjianNeural | 中文(普通话) | 男 |
| zh-CN-YunxiaNeural | 中文(普通话) | 女 |
| zh-HK-HiuGaaiNeural | 中文(粤语) | 女 |
| zh-HK-HiuMaanNeural | 中文(粤语) | 女 |
| zh-TW-HsiaoChenNeural | 中文(台湾) | 女 |
| zh-TW-HsiaoYuNeural | 中文(台湾) | 女 |

## 前端调用示例

```javascript
const API_URL = 'http://1.14.99.150:6006';

async function synthesize(text, voice = 'en-US-AndrewNeural') {
  const res = await fetch(`${API_URL}/tts_with_timing`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, voice, rate: '+0%', pitch: '+0Hz' })
  });
  const data = await res.json();

  // 解码音频
  const binaryString = atob(data.audio);
  const bytes = new Uint8Array(binaryString.length);
  for (let i = 0; i < binaryString.length; i++) {
    bytes[i] = binaryString.charCodeAt(i);
  }
  const blob = new Blob([bytes], { type: 'audio/mpeg' });
  return { audioUrl: URL.createObjectURL(blob), words: data.words };
}
```

## 部署说明

部署到 `1.14.99.150:6006`：

```bash
# 在服务器上
cd /path/to/tts
pip install edge-tts aiohttp
nohup python tts_server.py &
```

服务默认使用端口 `6006`，确保防火墙允许该端口的访问。

## 测试页面

启动服务后，访问 `tts_test.html` 可以直接在浏览器中测试 TTS 功能。
