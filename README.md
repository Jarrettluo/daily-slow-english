# 每日慢速英语

一个帮助英语学习者通过流式播放和单词高亮同步来练习听力和阅读的 Web 应用。

## 第一部分：每日英语

### 项目简介

本应用每天提供精选的英语短文，通过流式 TTS 语音播放和单词高亮同步，帮助用户提升英语听力与阅读能力。

### 主要功能

- **每日更新内容**：每天推送新的学习内容，包含经典英文故事和日常对话
- **流式音频播放**：使用流式 TTS 技术，音频边生成边播放，无需等待
- **单词高亮同步**：播放时当前单词会高亮显示，配合时间戳实现精准同步
- **多语速支持**：支持 0.5x、0.7x、0.85x、1.0x 四档语速
- **多音色切换**：支持 Andrew（男声）、Aria（女声）等多种语音
- **双语显示**：可切换显示/隐藏中文翻译
- **主题切换**：支持浅色/深色主题
- **进度记忆**：自动保存学习进度和设置

### 内容来源

应用内置多个学习单元：

| 单元 | 内容 |
|------|------|
| 今天 | 每日更新的短文 |
| 昨天 | 经典英文故事（如《麦琪的礼物》） |
| 前天 | 名著节选（如《圣诞颂歌》） |
| Day 1-3 | 日常对话练习 |

### 技术实现

- **前端**：原生 HTML/CSS/JavaScript，无框架依赖
- **语音合成**：调用后端 Edge TTS 服务获取流式音频
- **音频同步**：通过单词时间戳实现播放时单词高亮
- **数据存储**：LocalStorage 保存用户设置和进度

### 使用方法

1. 打开 `index.html` 即可使用
2. 选择学习日期（今天/昨天/前天等）
3. 点击播放按钮开始学习
4. 使用顶部工具栏切换主题、显示/隐藏中文
5. 使用底部控制栏调整语速和音色

---

## 第二部分：TTS 服务

### 服务简介

TTS 服务基于 Microsoft Edge 的免费自然语音合成引擎，通过 `edge-tts` 库实现，提供流式音频输出和单词时间戳功能。

### 快速启动

```bash
cd tts
pip install edge-tts aiohttp
python tts_server.py
```

服务启动后运行在 `http://0.0.0.0:6006`

### API 接口

#### 1. 语音合成 `/tts`（流式）

流式返回 MP3 音频，客户端可边接收边播放。

```json
POST /tts
{
  "text": "Hello world",
  "voice": "en-US-AndrewNeural",
  "rate": "+0%",
  "pitch": "+0Hz"
}
```

#### 2. 带时间戳的语音合成 `/tts_with_timing`

返回音频和单词时间戳，用于实现单词高亮同步。

```json
POST /tts_with_timing
{
  "text": "Hello world",
  "voice": "en-US-AndrewNeural",
  "rate": "+0%",
  "pitch": "+0Hz"
}
```

响应：
```json
{
  "audio": "<base64编码的MP3>",
  "words": [
    {"text": "Hello", "offset": 0.0, "duration": 300.0},
    {"text": "world", "offset": 310.0, "duration": 250.0}
  ]
}
```

#### 3. 获取可用语音 `/voices`

```json
GET /voices
```

### 可用语音

| 语音 | 语言 | 性别 |
|------|------|------|
| en-US-AndrewNeural | 英语(美国) | 男 |
| en-US-AriaNeural | 英语(美国) | 女 |
| en-GB-RyanNeural | 英语(英国) | 男 |
| zh-CN-XiaoxiaoNeural | 中文(普通话) | 女 |
| zh-CN-YunxiNeural | 中文(普通话) | 男 |

### 部署说明

部署到服务器：

```bash
cd /path/to/tts
pip install edge-tts aiohttp
nohup python tts_server.py &
```

服务默认使用端口 `6006`，确保防火墙允许该端口访问。

### 测试

启动服务后，访问 `tts/tts_test.html` 可直接在浏览器中测试 TTS 功能。

---

## 项目结构

```
daily-slow-english/
├── index.html          # 每日英语主应用
├── tts/
│   ├── tts_server.py   # TTS 服务端
│   ├── tts_test.html    # TTS 测试页面
│   └── README.md        # TTS 服务详细文档
```
