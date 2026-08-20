# 🚀 Production-Ready Telegram Replace Editor Bot

[![Python Version](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/)
[![Pyrogram](https://img.shields.io/badge/Pyrogram-v2.0.106-orange.svg)](https://docs.pyrogram.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Motor%20Async-green.svg)](https://motor.readthedocs.io/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)
[![Render](https://img.shields.io/badge/Render-Compatible-black.svg)](https://render.com/)

A professional, high-speed, production-ready Python Telegram Replace Editor Bot designed to safely and efficiently edit tens of thousands of Telegram channel post captions.

---

## 🌟 Key Features

- ⚡ **High-Speed Async Engine**: Fully asynchronous batch processing built with Pyrogram and Motor.
- 🎯 **Smart Replace Engine**: Replaces exact text, URLs, domains, and user handles while preserving trailing paths (e.g., `https://olddomain.com/path` ➔ `https://newdomain.com/path`).
- 🔗 **Re-Hyperlinking & Entity Preservation**: Automatically re-hyperlinks matching `TEXT_LINK` entities and adjusts formatting entity offsets (Bold, Italic, Spoilers, etc.).
- 🔄 **FloodWait Handling & Auto Retry**: Automatic backoff and retry mechanism for Telegram rate limits.
- 💾 **Resume State Support**: Automatically saves batch progress in MongoDB and resumes interrupted operations.
- 🌐 **Render Web Service Ready**: Embedded `aiohttp` web server bound to `0.0.0.0:$PORT` with `/` and `/health` endpoints to pass Render health checks seamlessly.
- 🔐 **Multi-Admin Support**: Secure admin authorization filter.

---

## 📂 Project Structure

```
.
├── bot/
│   ├── callbacks/         # Inline keyboard callbacks
│   ├── commands/          # Telegram command handlers (/start, /batch, /cancel, etc.)
│   ├── core/              # Conversation state management
│   ├── database/          # MongoDB Motor database client
│   ├── handlers/          # Interactive batch workflow handlers
│   ├── keyboards/         # Custom inline keyboard markups
│   ├── middlewares/       # Admin authorization filters
│   ├── models/            # Data models
│   ├── services/          # Core Replace Engine, Batch Engine, and Health Server
│   └── utils/             # Logger setup and link parsing helpers
├── config.py              # Environment configuration loader
├── main.py                # Main lifecycle entrypoint
├── requirements.txt       # Project dependencies
├── Dockerfile             # Production Docker build setup
├── docker-compose.yml     # Docker Compose multi-container setup
├── .env.example           # Environment template
└── README.md              # Project documentation
```

---

## 🛠️ Environment Variables

Create a `.env` file in the root directory using `.env.example`:

| Variable | Description |
| :--- | :--- |
| `API_ID` | Telegram API ID from my.telegram.org |
| `API_HASH` | Telegram API Hash from my.telegram.org |
| `BOT_TOKEN` | Bot Token from @BotFather |
| `MONGO_URI` | MongoDB Connection URI |
| `ADMIN_IDS` | Comma-separated Telegram User IDs of authorized admins |
| `PORT` | Web server port (Default: `10000` for Render) |

---

## 🚀 Local Deployment

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/telegram-replace-bot.git
   cd telegram-replace-bot
   ```

2. **Set up virtual environment & install dependencies**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

4. **Run the bot**:
   ```bash
   python3 main.py
   ```

---

## 🐳 Docker Deployment

Run with Docker Compose:
```bash
docker-compose up --build -d
```

---

## 🌐 Deploy on Render Web Service

1. Create a new **Web Service** on [Render](https://render.com/).
2. Connect your GitHub repository.
3. Set Environment to **Docker**.
4. Add your `.env` variables under Render Environment settings (`API_ID`, `API_HASH`, `BOT_TOKEN`, `MONGO_URI`, `ADMIN_IDS`).
5. Render will automatically detect the `HEALTHCHECK` endpoint at `http://0.0.0.0:$PORT/health` and deploy successfully without port binding errors.

---

## 🤖 Commands

- `/start` - Display welcome banner and interactive buttons.
- `/batch` - Launch multi-step interactive replacement setup workflow.
- `/cancel` - Cancel active workflow setup or running batch process.
- `/status` - Check current batch job progress details.
- `/ping` - Test response latency.
- `/help` - View usage instructions.

---

## 🧪 Running Tests

Run the test suite with pytest:
```bash
python3 -m pytest
```

---

## 📜 License

MIT License. Designed and engineered for high-performance production Telegram channel management.
