# 🐾 Production-Ready Pokémon Telegram Game Bot

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Pyrogram](https://img.shields.io/badge/Pyrogram-v2.0.106-orange.svg)](https://docs.pyrogram.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Motor%20Async-green.svg)](https://motor.readthedocs.io/)
[![PokéAPI](https://img.shields.io/badge/PokéAPI-v2-yellow.svg)](https://pokeapi.co/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)

A complete, production-ready, highly optimized Pokémon Telegram Game Bot built with Python 3.11+, Pyrogram, MongoDB (Motor), and PokéAPI.

---

## 🌟 Features

- 🎮 **Interactive User System**: Starter Pokémon selection, trainer profiles, Level & XP progression, coin balances, win/loss stats.
- 🌲 **Wild Pokémon Spawning**: Automatic group chat spawner with configurable rates for Normal, Rare, Legendary, and Shiny Pokémon.
- 🎯 **Atomic Catch Mechanics**: Race-condition safe catching system preventing multiple users from claiming the same spawn.
- 📖 **Paginated Pokédex**: Complete view of collected Pokémon with stats, moves, IV percentage, and official artwork (`sprites.other.official-artwork.front_default`).
- ⚔️ **Turn-Based Battle Engine**: Complex battle mechanics featuring HP, damage calculation, type effectiveness, STAB, critical hits, speed turn order, move selection, defend, switch, and run commands.
- 🤝 **Secure Trading System**: Interactive trade proposals, Pokémon selection, double-confirmation, and atomic ownership swapping with expiration timers.
- 🎒 **Inventory & Item Usage**: Poké Balls, Potions, Rare Candies (level up), and Evolution Stones (Fire, Water, Leaf, Thunder).
- 🏪 **Shop**: In-game marketplace to purchase items with coins.
- 🎁 **Daily Reward**: 24-hour cooldown reward claim system.
- 🏆 **Leaderboard**: Global top trainers ranked by level, coins, and wins.
- 🛠️ **Admin Controls**: Force spawn, give/remove Pokémon, add/remove coins and items, group spawn toggles, global broadcast.
- 🗄️ **MongoDB Caching**: Automatic caching of PokéAPI endpoints to minimize external requests and guarantee fast response times.

---

## 🛠️ BotFather Setup

1. Open Telegram and search for [@BotFather](https://t.me/BotFather).
2. Create a new bot using `/newbot`.
3. Save the generated `BOT_TOKEN`.
4. Turn off Group Privacy Mode via `/setprivacy` -> Select your bot -> **Disable** (so the bot can count group messages to spawn wild Pokémon).

---

## 🗄️ MongoDB Setup

1. Install MongoDB locally or create a free cluster on [MongoDB Atlas](https://www.mongodb.com/cloud/atlas).
2. Get your MongoDB Connection String (e.g. `mongodb://localhost:27017` or `mongodb+srv://<username>:<password>@cluster.mongodb.net`).

---

## ⚙️ Environment Variables

Create a `.env` file in the root directory (or copy `.env.example`):

```env
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyZ
MONGO_URI=mongodb://localhost:27017
DATABASE_NAME=pokemon_bot
API_ID=6
API_HASH=eb06d4abfb49dc3eeb1aeb98ae0f581e
OWNER_ID=123456789
ADMIN_IDS=123456789,987654321
```

---

## 🚀 Local Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/pokemon-telegram-bot.git
   cd pokemon-telegram-bot
   ```

2. **Set up virtual environment & install dependencies**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Run the bot**:
   ```bash
   python bot.py
   ```

---

## 🐳 Docker Deployment

Build and run using Docker:

```bash
docker build -t pokemon-bot .
docker run -d --name pokemon-bot --env-file .env pokemon-bot
```

Or using Docker Compose:

```bash
docker-compose up -d --build
```

---

## 🤖 Commands Reference

### User Commands
- `/start` — Register trainer profile & main menu / starter selection.
- `/pokedex` — View caught Pokémon collection with stats & artwork.
- `/profile` — View trainer stats, level, XP, coins, and battle records.
- `/inventory` — Open bag to view items and use Rare Candies/Stones.
- `/shop` — Buy Poké Balls, Potions, Rare Candies, and Stones.
- `/daily` — Claim daily rewards (Coins, Poké Balls, XP).
- `/battle @username` — Challenge another trainer to a turn-based battle.
- `/trade @username` — Send a trade request to another trainer.
- `/top` — View global trainer leaderboards.

### Group Commands
- `/pokemon_on` — Enable automatic Pokémon spawns in group.
- `/pokemon_off` — Disable automatic Pokémon spawns in group.

### Admin Commands
- `/admin` — Show admin control panel.
- `/spawn` — Force spawn a wild Pokémon immediately.
- `/givepokemon <user_id> <pokemon_name/id>` — Give a Pokémon to a user.
- `/addcoins <user_id> <amount>` — Add coins to a user's balance.
- `/pokemon_stats` — Display bot-wide database metrics.
- `/broadcast <message>` — Send announcement to all registered users.

---

## 🧪 Running Tests

Run unit test suite using `pytest`:

```bash
python -m pytest
```

---

## 📜 License

MIT License. Engineered for maximum stability, fast performance, and a smooth Pokémon gaming experience on Telegram!
