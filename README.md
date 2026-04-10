<div align="center">

# 🤖 PyroUserBot

**A powerful, modular, multi-account Telegram Userbot built on Pyrogram.**

Designed with a clean plugin architecture, a unified database layer, automatic BotFather setup, Voice Chat monitoring, and full multi-language support — all out of the box.

[![Python](https://img.shields.io/badge/Python-3.10+-blue?style=flat-square&logo=python)](https://python.org)
[![Pyrogram](https://img.shields.io/badge/Pyrogram-Custom_Fork-green?style=flat-square)](https://github.com/okkhex/pyrogram)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)

</div>

---

## 📋 Table of Contents

- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [Configuration](#️-configuration)
- [How the Bot Starts](#-how-the-bot-starts)
- [Core Library](#-core-library)
- [Database System](#-database-system)
- [Plugins Reference](#-plugins-reference)
- [Multi-Language Support](#-multi-language-support)
- [Writing Your Own Plugin](#-writing-your-own-plugin)
- [Database Keys Reference](#-database-keys-reference)
- [Docker Deployment](#-docker-deployment)
- [Dependencies](#-dependencies)

---

## 📁 Project Structure

```
userbot-main/
│
├── config.py                     # Loads and validates environment variables
├── .env                          # Your private configuration (never commit this)
├── .env.example                  # Template showing all required variables
├── requirements.txt              # Python dependencies
├── Dockerfile                    # Docker image definition
├── docker-compose.yml            # Multi-container Docker setup
├── x.py                          # Alternate entry point runner
│
├── assets/
│   └── bot.jpg                   # Default profile picture for auto-created bots
│
├── lang/                         # Multi-language response strings
│   ├── en.json                   # English (default fallback)
│   ├── hi.json                   # Hindi
│   └── ur.json                   # Urdu
│
├── logs/                         # Auto-generated log directory
│   └── userbot.log               # Rotating log file (max 5 MB, 3 backups)
│
├── plugins/                      # All user-facing commands live here
│   ├── alive.py                  # .alive  — bot status check
│   ├── help.py                   # .help   — dynamic help menu
│   ├── lang.py                   # .lang   — switch response language
│   ├── restart.py                # .restart — bot restart (in development)
│   ├── callpar.py                # .vcinfo  — show voice chat participants
│   ├── vc_control.py             # VC monitoring commands (.vcstart, .vcstop, etc.)
│   └── db_manager.py             # Database inspection commands (.dbget, .dbset, etc.)
│
└── pybot/                        # Core framework library
    ├── __init__.py               # Startup: config validation + DB connection
    ├── __main__.py               # Main entry: client creation, plugin loading, idle loop
    │
    ├── core/
    │   ├── client_manager.py     # Creates and validates Pyrogram client sessions
    │   ├── command_handler.py    # @command decorator, handler binding, lang helpers
    │   ├── plugin_loader.py      # Scans and imports all plugins at startup
    │   ├── lang_manager.py       # Loads JSON language files with caching + fallback
    │   ├── logger.py             # Dual console + file logging with rotation
    │   ├── state.py              # Global in-memory state (clients, command registry)
    │   ├── auto_setup.py         # Automated BotFather interaction + log group creation
    │   └── vc_monitor.py         # Background polling engine for Voice Chat events
    │
    └── database/
        ├── base.py               # Abstract interface all adapters must implement
        ├── database_connector.py # CylixDB: auto-detects DB type and connects
        ├── gban.py               # Helper functions for global user banning
        │
        ├── adapters/
        │   ├── mongo.py          # MongoDB adapter (pymongo)
        │   ├── redis.py          # Redis adapter (redis-py + hiredis)
        │   └── sql.py            # SQLite / SQL adapter (SQLAlchemy)
        │
        └── wrappers/
            ├── cached.py         # In-memory LRU-style cache layer over any adapter
            ├── collections.py    # Collection / table abstraction wrapper
            └── __init__.py
```

---

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/yourname/userbot.git
cd userbot
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up your configuration

```bash
cp .env.example .env
# Open .env and fill in your values
```

### 4. Generate a Pyrogram session string

You need one session string per Telegram account you want to run.

```python
from pyrogram import Client
import asyncio

async def main():
    async with Client("temp", api_id=YOUR_API_ID, api_hash="YOUR_API_HASH") as app:
        print(await app.export_session_string())

asyncio.run(main())
```

Copy the printed string into the `SESSION` field in your `.env`.

### 5. Run the bot

```bash
python -m pybot
```

---

## ⚙️ Configuration

All configuration lives in the `.env` file. Copy `.env.example` to `.env` and fill in your values before running.

```env
# ── Required ────────────────────────────────────────────────────────────────
API_ID=12345678
API_HASH=your_api_hash_here

# One session string per account, separated by spaces
SESSION=session_string_1 session_string_2

# ── Database ────────────────────────────────────────────────────────────────
# Leave blank for default SQLite. Provide a URL for Redis or MongoDB.
DATABASE=

# ── Optional ────────────────────────────────────────────────────────────────
BOT_TOKEN=            # Companion bot token (auto-created from BotFather if blank)
COMMAND_PREFIXES=.    # Command trigger character(s), default is a dot
Seprate_=             # Set "True" for per-account separate log groups
```

### Supported Database URLs

| Database | URL Format | Notes |
|----------|-----------|-------|
| **SQLite** *(default)* | *(leave `DATABASE` blank)* | Zero setup, stored as `pybot.db` |
| **Redis** | `redis://localhost:6379/0` | Best for speed |
| **Redis TLS** | `rediss://user:pass@host:6380/0` | Secure Redis |
| **MongoDB** | `mongodb://localhost:27017/` | Good for persistent data |
| **MongoDB Atlas** | `mongodb+srv://user:pass@cluster.mongodb.net/` | Cloud-hosted MongoDB |

---

## 🔄 How the Bot Starts

The startup sequence flows through multiple files in a precise order:

```
┌──────────────────────────────────────────────────┐
│  python -m pybot                                 │
└─────────────────────┬────────────────────────────┘
                      │
       ┌──────────────▼──────────────┐
       │  pybot/__init__.py          │
       │  1. Load config.py          │
       │  2. validate_config()       │
       │  3. CylixDB.connect()  ─────┼──▶ lixdb (global DB handle)
       │  4. Register save_env_to_db │
       └──────────────┬──────────────┘
                      │
       ┌──────────────▼──────────────┐
       │  pybot/__main__.py          │
       │  start_all()                │
       │                             │
       │  ① save_env_to_db()         │  Persist .env values to DB
       │  ② create_all_clients()     │  Validate + connect all sessions
       │  ③ setup_logs_group()       │  Create private Telegram log group
       │  ④ setup_bot_token()        │  Auto-create companion bot via BotFather
       │  ⑤ load_plugins()           │  Import all files in plugins/
       │  ⑥ bind_handlers()          │  Attach commands to Pyrogram clients
       │  ⑦ idle()                   │  Keep event loop alive
       └─────────────────────────────┘
```

**Separate Mode** (`Seprate_=True`): Each Telegram account gets its own private log group and its own bot token. In the default shared mode, all secondary accounts automatically join the main account's log group via an invite link.

---

## 🔧 Core Library

### 1. `config.py` — Configuration Loader

Reads the `.env` file using `python-dotenv` and exposes all values as module-level constants for the rest of the project to import.

| Variable | Type | Description |
|----------|------|-------------|
| `API_ID` | `int` | Telegram App ID from [my.telegram.org](https://my.telegram.org) |
| `API_HASH` | `str` | Telegram App Hash |
| `SESSION` | `list[str]` | Space-separated session strings, parsed into a list |
| `DATABASE` | `str` | Database connection URL (blank = SQLite) |
| `BOT_TOKEN` | `str` | Optional companion bot token |
| `COMMAND_PREFIXES` | `list[str]` | List of valid command prefixes (default `["."]`) |
| `Seprate_` | `str` | Separate mode toggle |

**`validate_config()`** checks that `API_ID`, `API_HASH`, and `SESSION` are all present and valid. Raises a `ValueError` with a descriptive message if anything is missing, preventing cryptic errors later in startup.

---

### 2. `pybot/__init__.py` — Boot Initialization

This module executes the moment `pybot` is first imported. It is always the very first thing that runs.

- Records `start_time` for uptime calculation
- Calls `validate_config()` to fail fast on bad configuration
- Connects to the database: `lixdb = CylixDB(DATABASE).connect()`
- Defines `save_env_to_db()` — an async function that writes every key-value pair from the `.env` file into the database, so configuration persists across restarts even if the file itself is later removed

The `lixdb` object is the single database handle used throughout the entire codebase. Import it anywhere with:
```python
from pybot import lixdb
```

---

### 3. `logger.py` — Logging System

Sets up a production-ready dual-output logger that writes to both the terminal and a rotating log file simultaneously.

| Setting | Value |
|---------|-------|
| Log file | `logs/userbot.log` |
| Max file size before rotation | 5 MB |
| Backup files kept | 3 |
| Log format | `YYYY-MM-DD HH:MM:SS - LEVEL - name - message` |
| Logger name | `PyroUltiBot` |

The `logs/` directory is created automatically at startup if it does not exist. Usage anywhere:

```python
from pybot.core.logger import logger

logger.info("Client connected successfully")
logger.warning("Session may be expiring soon")
logger.error("Failed to reach database")
logger.critical("Unrecoverable startup error")
```

---

### 4. `state.py` — Global State

A lightweight module that holds shared in-memory state accessible from anywhere in the bot. No classes — just module-level lists.

```python
clients = []           # Every Pyrogram Client object (including any that failed)
live_clients = []      # Only clients that successfully authenticated and connected
command_registry = []  # List of dicts: {cmd, description, usage, allow_sudo, handler}
pending_handlers = []  # Queue of (cmd, handler, allow_sudo) awaiting bind_handlers()
```

---

### 5. `client_manager.py` — Client Manager

Converts the raw session strings from `.env` into live, authenticated Pyrogram clients.

**`create_all_clients()` — async function:**

Iterates over every string in `SESSION`. For each one:

1. Creates a `Client` named `userbot_0`, `userbot_1`, etc.
2. Calls `client.start()` to open the MTProto connection
3. Calls `client.get_me()` to verify the session is valid and alive
4. On success — appends to `live_clients`
5. On failure — logs a "Dead Session" error and skips it without crashing

Only `live_clients` is returned. Dead sessions are always skipped gracefully.

```python
Client(
    name=f"userbot_{index}",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=session_string,
    parse_mode=ParseMode.HTML        # All messages render HTML formatting by default
)
```

---

### 6. `command_handler.py` — Command Handler

The heart of the entire plugin system. Provides the `@command` decorator that every plugin uses to register commands, plus language-aware reply helpers.

#### The `@command()` Decorator

```python
@command(
    "mycommand",
    allow_sudo=False,
    description="What this command does",
    usage=".mycommand <argument>"
)
async def my_handler(client: Client, message: Message):
    await message.reply("Done!")
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `cmd` | `str` | required | Command name, without the prefix character |
| `allow_sudo` | `bool` | `False` | If `True`, users in `SUDO_USERS` can also trigger this command |
| `description` | `str` | `""` | Shown in the `.help` listing |
| `usage` | `str` | `""` | Syntax example shown in `.help <cmd>` |

**What happens when the decorator is applied:**

1. Wraps the handler in an authorization `wrapper()` that checks:
   - Is the sender the session owner? → execute the handler
   - Is `allow_sudo=True` and the sender is in `SUDO_USERS`? → execute the handler
   - Otherwise → silently return with no reply (keeps the bot quiet for unauthorized users)
2. Stores the command's metadata in `command_registry` (this powers the `.help` command)
3. Appends `(cmd, wrapper, allow_sudo)` to `pending_handlers` for later binding

#### `bind_handlers(clients)`

Called once at startup, after all plugins are loaded. Iterates every entry in `pending_handlers` and attaches a `MessageHandler` to every Pyrogram client, filtered by `COMMAND_PREFIXES`.

#### Language Helper Functions

```python
# Get the user's stored language code from DB (returns "en" if not set)
get_user_lang(message) -> str

# Translate a key using the user's language and send it as a reply
await lang_reply(message, "alive")

# Translate a key and return the string without sending
text = await lang_text(message, "call_participants")

# Translate a key and substitute format variables
text = await lang_text_with_format(message, "call_participant_error", e=some_error)
```

---

### 7. `plugin_loader.py` — Plugin Loader

Automatically discovers and imports all plugins at startup. No manual registration required.

**`load_plugins()` — how it works:**

1. Resolves the absolute path to the `plugins/` directory
2. Lists all `.py` files that do not start with `_`
3. Imports each file using `importlib.import_module(f"plugins.{filename}")`
4. Logs `"Loaded plugin: {name}"` on success
5. Logs the error on failure but continues loading the remaining plugins

A single broken plugin never prevents others from loading.

---

### 8. `lang_manager.py` — Language Manager

Manages loading, caching, and serving translated strings from the `lang/` JSON files.

**`load_language(lang_code)`**

- Checks `LANG_CACHE` first to avoid re-reading files on every request
- Loads `lang/{lang_code}.json` from disk and caches the result
- Falls back to `en.json` if the requested language file does not exist
- Returns an empty dict on JSON parse errors — never crashes the bot

**`get_string(lang_code, key)`**

The core function that powers all language-aware replies:

1. Loads the requested language and looks up the key
2. If the key is missing, falls back to English and logs a warning
3. If the key is missing in English too, returns the key name itself as a last resort

**`get_available_languages()`**

Scans the `lang/` folder and returns a list of installed language codes (e.g., `["en", "hi", "ur"]`). This is used by `.lang` to validate user input.

---

### 9. `auto_setup.py` — Automatic Bot Setup

Automates the full companion bot and log group creation process so you never need to interact with BotFather manually.

#### `setup_logs_group(client)`

Creates a private Telegram supergroup to serve as the bot's log channel.

- Checks the database for `LOG_CHAT_ID` first — skips creation if it already exists
- Calls `channels.CreateChannel` (Raw API) to create a private megagroup titled `"Userbot1 Private Log"`
- Exports a permanent invite link via `messages.ExportChatInvite` and saves it as `LOG_INVITE_LINK`
- Sends a confirmation message into the group once created
- In **Separate Mode**, each account's IDs are stored under `LOG_CHAT_ID:<owner_id>` and `LOG_INVITE_LINK:<owner_id>`
- Handles `FloodWait` errors by logging and waiting the required duration

#### `setup_bot_token(client)`

Fully automates bot creation through a scripted BotFather conversation.

**Step-by-step process:**
1. Unblocks BotFather (in case the user had previously blocked it)
2. Sends `/cancel` to reset any in-progress BotFather conversation
3. Sends `/newbot`, then the bot display name, then a generated username
4. Reads the reply from BotFather's chat history and extracts the token via regex
5. Saves the token to the database

**After the token is saved, automatically calls:**
- `enable_inline()` — sends `/setinline` to BotFather to enable inline mode
- `set_bot_description()` — sets the bot's about text and description
- `set_bot_picture()` — sends `assets/bot.jpg` as the bot's profile photo
- `add_bot_to_log_group()` — joins the bot to the log group and promotes it

**Username generation logic:**
- Primary: `@{your_telegram_username}_bot`
- Fallback if taken: `@cylix_{last6_of_id}{random_3digits}_bot`
- If BotFather reports the username is unavailable, a new random one is generated and retried automatically

#### `validate_username(username)`

Validates a proposed bot username against Telegram rules using regex — must be 5–32 characters, alphanumeric with underscores, and end with `bot` or `Bot`.

---

### 10. `vc_monitor.py` — Voice Chat Monitor Engine

Provides a persistent background polling loop that monitors active Voice Chats in Telegram groups and tracks participant changes in real time.

**`poll_voice_chat(client, chat_id)` — async infinite loop:**

Runs every `POLL_INTERVAL` seconds (default: **10 seconds**) and performs the following on each tick:

1. Fetches the group's full info via `channels.GetFullChannel`
2. If no active call exists, clears the stored state in the database
3. If a call is active, retrieves up to 100 participants via `phone.GetGroupParticipants`
4. Builds a `current` state dict: `{user_id: {muted, can_unmute, speaking, volume}}`
5. Compares against the `previous` state stored in the database:
   - **Joined:** logs `+{user_id} joined chat {chat_id}`
   - **Left:** logs `-{user_id} left chat {chat_id}`
   - **Mute changed:** logs the new mute status
   - **Speaking changed:** logs the new speaking status
6. Saves the updated state to both `VC_STATE` (in-memory dict) and the database

This function runs as an `asyncio.Task` and can be cancelled at any time with `.vcstop`.

---

## 🗄️ Database System

### Architecture Overview

The database system uses a three-layer architecture that provides flexibility, caching, and a consistent interface regardless of which backend is being used:

```
┌──────────────────────────────────────────┐
│          Your Code / Plugins             │
│          lixdb.get(key)                  │
│          lixdb.set(key, value)           │
└────────────────────┬─────────────────────┘
                     │
┌────────────────────▼─────────────────────┐
│       CachedDatabaseAdapter              │
│  • In-memory Python dict cache           │
│  • Default TTL: 12 hours (43,200s)       │
│  • Max items: 1,000                      │
│  • Auto-evicts expired + overflow items  │
└────────────────────┬─────────────────────┘
                     │
┌────────────────────▼─────────────────────┐
│     Real Database Adapter                │
│                                          │
│  MongoAdapter  ──▶  MongoDB              │
│  RedisAdapter  ──▶  Redis                │
│  SQLAdapter    ──▶  SQLite (default)     │
└──────────────────────────────────────────┘
```

All three adapters expose the same interface, so plugins never need to know which database is running underneath.

---

### `CylixDB` — `database_connector.py`

The single entry point for all database initialization. Accepts a URL string and handles adapter selection, cache wrapping, and connection automatically.

**Auto-detection via `detect_db_type()`:**

| URL Prefix | Detected Type |
|-----------|--------------|
| `redis://` or `rediss://` | Redis |
| `mongodb://` or `mongodb+srv://` | MongoDB |
| Anything else / blank | SQLite |

**`connect()` sequence:**
1. Calls `create_adapter()` — instantiates the correct adapter class based on detected type
2. Wraps the adapter in `CachedDatabaseAdapter` to add the caching layer
3. Calls `adapter.connect({})` to open the actual connection
4. Returns the fully initialized, cache-wrapped adapter on success, or `None` on failure

---

### Adapters

Every adapter implements the same abstract interface from `base.py`:

| Method | Signature | Description |
|--------|-----------|-------------|
| `connect` | `(params: dict) → bool` | Open the database connection |
| `get` | `(key, cast_to=None, default=None) → Any` | Retrieve a value by key |
| `set` | `(key, value, expire=None) → bool` | Store a value with optional TTL in seconds |
| `delete` | `(key) → bool` | Remove a key |
| `exists` | `(key) → bool` | Check if a key exists |
| `expire` | `(key, ttl) → bool` | Set an expiry time on an existing key |
| `ttl` | `(key) → int \| None` | Get remaining seconds before expiry |
| `close` | `() → bool` | Gracefully close the connection |
| `get_collection` | `(name) → wrapper` | Get a named collection or table wrapper |

#### MongoDB Adapter (`adapters/mongo.py`)

- Uses `pymongo` with a connection pool of up to 100 connections
- Non-primitive values (lists, dicts, custom objects) are serialized using `pickle` + `bson.Binary` before storage and deserialized transparently on retrieval
- `MongoCollectionWrapper` provides collection-level operations with TTL and expiry support
- Connection timeout: 3s connect, 30s socket, 5s server selection; retries enabled for both reads and writes

#### Redis Adapter (`adapters/redis.py`)

- Uses `redis-py` with optional `hiredis` C-extension parser for high throughput
- Connection pool of 20 connections, 30-second health check interval, automatic reconnect on timeout
- `RedisCollectionWrapper` simulates named collections using key prefixes (`collectionname:key`)

#### SQL Adapter (`adapters/sql.py`)

- Uses `SQLAlchemy` ORM, defaulting to `sqlite:///pybot.db` with zero configuration
- `KeyValueModel` table stores: `key` (PK), `value` (pickled binary), `expire_at`, `updated_at`
- SQLite-specific optimizations applied at connection: WAL journal mode, `synchronous=NORMAL`, foreign key enforcement
- Scoped sessions ensure thread-safe access
- `SQLCollectionWrapper` maps named collections to separate SQL tables, created on demand if they do not yet exist

---

### Cache Wrapper — `cached.py`

Wraps any real adapter to add a fast in-memory caching layer, dramatically reducing database round-trips for frequently accessed keys.

**Default settings:**

| Setting | Value |
|---------|-------|
| Cache enabled | `True` |
| Max cached items | 1,000 |
| Default TTL | 43,200 seconds (12 hours) |

**Per-operation caching behavior:**

| Operation | What happens |
|-----------|-------------|
| `get(key)` | Check cache first → on miss, fetch from DB and populate cache |
| `set(key, value)` | Write to DB first → on success, update cache entry with TTL |
| `delete(key)` | Remove from both cache and DB simultaneously |
| `exists(key)` | Check cache first → fall back to DB on miss |
| `expire(key, ttl)` | Update expiry timestamp in cache |
| `ttl(key)` | Return remaining seconds from cache entry |

`_clean_cache()` runs automatically on every `set()` call. It removes expired entries and evicts the oldest items if the cache exceeds `max_cache_size`.

**Type casting in `get()`:**

```python
# Cast the retrieved value directly to the type you need
count  = lixdb.get("visit_count", cast_to=int, default=0)
active = lixdb.get("feature_on",  cast_to=bool, default=False)
tags   = lixdb.get("tag_list",    cast_to=list, default=[])
```

When casting to `bool`, the strings `"true"`, `"1"`, `"t"`, `"y"`, and `"yes"` all resolve to `True`.

---

### Global Ban Utility — `gban.py`

A set of helper functions for managing a persistent global ban list. Banned user IDs are stored as a Python list under the `G_BAN` key in the database.

```python
from pybot.database.gban import add_to_gban, remove_from_gban, is_banned, view_gban, clear_gban
from pybot import lixdb

add_to_gban(lixdb, 123456789, 987654321)   # Ban one or more users
remove_from_gban(lixdb, 123456789)          # Unban a user
is_banned(lixdb, 123456789)                 # Returns True if the user is banned
view_gban(lixdb)                            # Returns the full list of banned IDs
clear_gban(lixdb)                           # Wipe the entire ban list
```

| Function | Parameters | Description |
|----------|-----------|-------------|
| `add_to_gban` | `adapter, *user_ids` | Adds one or more user IDs to the ban list |
| `remove_from_gban` | `adapter, *user_ids` | Removes specified IDs from the ban list |
| `clear_gban` | `adapter` | Deletes the `G_BAN` key entirely |
| `is_banned` | `adapter, user_id` | Returns `True` if the ID is present in the list |
| `view_gban` | `adapter` | Returns the full list of banned user IDs |

---

## 🔌 Plugins Reference

### 1. `alive.py` — Bot Status Check

Confirms the bot is running and responsive.

| Command | Usage | Access |
|---------|-------|--------|
| `.alive` | `.alive` | Owner + Sudo |

Sends the localized `"alive"` string (e.g., `✅ I'm alive!`). This is the simplest possible plugin and serves as a reference implementation for writing new ones.

---

### 2. `help.py` — Dynamic Help Menu

Generates a help menu at runtime from `command_registry`. Always reflects the currently loaded set of commands — no hardcoding needed.

| Command | Usage | Access |
|---------|-------|--------|
| `.help` | `.help` | Owner only |
| `.help <command>` | `.help vcinfo` | Owner only |

**`.help` — lists all commands:**
```
Available Commands:

• alive  - Check if bot is alive
• help   - Show help for commands
• lang   - Set your language
• vcinfo - Show active voice chat participants
• vcstart - Start monitoring VC in this chat
...
```

**`.help <command>` — shows command details:**
```
ℹ️ Help for `vcinfo`

📄 Description: Show active voice chat participants
📥 Usage: vcinfo
👤 Sudo: No
```

---

### 3. `lang.py` — Language Selector

Allows the owner to change the bot's response language on a per-user basis.

| Command | Usage | Access |
|---------|-------|--------|
| `.lang <code>` | `.lang hi` | Owner + Sudo |

The selected language is stored in the database at `user_lang:<user_id>`. All subsequent `lang_reply()` and `lang_text()` calls for that user will automatically use the new language. Setting an unsupported language returns an error listing the available options.

---

### 4. `restart.py` — Bot Restart

> 🚧 This plugin is currently in development. The full implementation is present in the file but commented out.

**Planned behavior when complete:**
- `.restart` — safely stops all running Pyrogram clients, saves restart context (`chat_id` and `message_id`) to a file, then re-executes the current process via `os.execl()`
- On the next startup, the bot reads the restart info file and edits the original message to `"✅ Bot restarted successfully!"`

---

### 5. `callpar.py` — Voice Chat Participants

Fetches and displays all current participants in an active Voice Chat.

| Command | Usage | Access |
|---------|-------|--------|
| `.vcinfo` | `.vcinfo` | Owner only |

- Must be run inside a group or supergroup
- Uses Raw API: `GetFullChannel` to get the active call, then `GetGroupParticipants` for the participant list
- Each participant is displayed as a clickable mention with their current mute or speaking status
- Returns appropriate localized error messages if there is no active call or no participants found

**Example output:**
```
🎙️ Voice Chat Participants:

• John Doe — speaking
• Jane Smith — muted
• Bob Jones — speaking
```

---

### 6. `vc_control.py` — Voice Chat Monitor Control

A complete set of commands to control the background Voice Chat monitoring engine.

| Command | Usage | Description |
|---------|-------|-------------|
| `.vcstart` | `.vcstart` | Start monitoring the VC in the current chat |
| `.vcstop` | `.vcstop` | Stop monitoring the VC in the current chat |
| `.vcstats` | `.vcstats` | Show participant count and mute/speaking status |
| `.vcstatus` | `.vcstatus` | Check whether monitoring is active in this chat |
| `.vclist` | `.vclist` | List all chats currently being monitored |
| `.vcclear` | `.vcclear` | Clear the saved VC state for this chat |
| `.vcstopall` | `.vcstopall` | Cancel all active monitoring tasks in all chats |
| `.vcstartall` | `.vcstartall` | Resume monitoring for all previously registered chats |
| `.vcmuteinfo <user_id>` | `.vcmuteinfo 123456789` | Show mute and speaking status of a specific user |

**How the background monitoring loop works:**

```
User sends .vcstart
       ↓
asyncio.Task spawned → poll_voice_chat(client, chat_id) begins
       ↓
Every 10 seconds:
  → Fetch current VC state from Telegram
  → Compare with last saved state in DB
  → Detect and log: joins, leaves, mute toggles, speaking toggles
  → Save new state to both VC_STATE dict and DB
       ↓
User sends .vcstop
  → task.cancel() is called → loop terminates
```

---

### 7. `db_manager.py` — Database Inspector

Allows direct inspection and manipulation of the bot's database from within Telegram. Useful for debugging and live configuration changes.

| Command | Usage | Description |
|---------|-------|-------------|
| `.dbget <key>` | `.dbget LOG_CHAT_ID` | Retrieve and display the value of a key |
| `.dbset <key> <value>` | `.dbset mykey hello` | Store a key-value pair in the database |
| `.dbdel <key>` | `.dbdel old_key` | Delete a key from the database |
| `.dbexists <key>` | `.dbexists BOT_TOKEN` | Check whether a key exists |
| `.dblist` | `.dblist` | List all keys currently stored in the database |

---

## 🌐 Multi-Language Support

The bot ships with three built-in languages. Adding more is as simple as dropping a new JSON file into the `lang/` folder.

| Code | Language | File |
|------|----------|------|
| `en` | English | `lang/en.json` |
| `hi` | Hindi | `lang/hi.json` |
| `ur` | Urdu | `lang/ur.json` |

### All Built-In String Keys

| Key | English Value |
|-----|--------------|
| `alive` | `✅ I'm alive!` |
| `set_lang` | `✅ Language set to English.` |
| `lang_usage` | `Usage: .lang [en\|hi]` |
| `not_in_group` | `Please run this in a group.` |
| `no_active_voice_chat` | `No active voice chat found.` |
| `call_participants` | `🎙️ Voice Chat Participants :` |
| `call_no_participants` | `No participants found in the voice chat.` |
| `call_participant_error` | `⚠️ Voice chat info fetch failed: {e}` |

### Adding a New Language

1. Create `lang/fr.json` (for French, for example)
2. Add all the keys with translated values:
   ```json
   {
     "alive": "✅ Je suis en vie !",
     "set_lang": "✅ Langue définie sur le français.",
     "not_in_group": "Veuillez exécuter cette commande dans un groupe."
   }
   ```
3. Users can now switch to it with `.lang fr`

### Adding a New String Key to a Plugin

1. Add the key to `lang/en.json` (English is always the fallback for missing keys)
2. Add the translated version to other language files
3. Use it inside any plugin:
   ```python
   await lang_reply(message, "your_new_key")
   # or
   text = await lang_text(message, "your_new_key")
   ```

---

## ➕ Writing Your Own Plugin

Drop any `.py` file into the `plugins/` directory and it will be automatically loaded on the next startup. No registration, no config changes needed.

### Minimal Plugin

```python
# plugins/hello.py

from pyrogram import Client
from pyrogram.types import Message
from pybot.core.command_handler import command

@command("hello", description="Greet the user", usage=".hello")
async def hello_cmd(client: Client, message: Message):
    await message.reply("👋 Hello, World!")
```

### Plugin with Language Support

```python
# plugins/greet.py

from pyrogram import Client
from pyrogram.types import Message
from pybot.core.command_handler import command, lang_reply, lang_text_with_format

@command("greet", description="Send a localized greeting", usage=".greet", allow_sudo=True)
async def greet_cmd(client: Client, message: Message):
    name = message.from_user.first_name
    text = await lang_text_with_format(message, "greeting", name=name)
    await message.reply(text)
```

### Plugin with Database Access

```python
# plugins/counter.py

from pyrogram import Client
from pyrogram.types import Message
from pybot import lixdb
from pybot.core.command_handler import command

@command("count", description="Increment your personal counter", usage=".count")
async def count_cmd(client: Client, message: Message):
    user_id = message.from_user.id
    key = f"counter:{user_id}"
    current = lixdb.get(key, cast_to=int, default=0)
    lixdb.set(key, current + 1)
    await message.reply(f"🔢 Your count: **{current + 1}**")
```

### Plugin Rules

- The file must be inside the `plugins/` directory
- The filename must end with `.py` and must **not** start with `_`
- Use the `@command()` decorator imported from `pybot.core.command_handler`
- The handler must be an `async` function accepting `(client: Client, message: Message)`
- No manual registration is needed — the plugin loader handles discovery automatically

---

## 🔑 Database Keys Reference

These are the keys used internally by the bot. Understanding them is useful for debugging or building advanced plugins.

| Key | Type | Description |
|-----|------|-------------|
| `LOG_CHAT_ID` | `int` | Chat ID of the shared log group |
| `LOG_CHAT_ID:<owner_id>` | `int` | Per-account log chat ID in Separate Mode |
| `LOG_INVITE_LINK` | `str` | Permanent invite link to the log group |
| `LOG_INVITE_LINK:<owner_id>` | `str` | Per-account invite link in Separate Mode |
| `BOT_TOKEN` | `str` | Token of the auto-created companion bot |
| `BOT_TOKEN:<owner_id>` | `str` | Per-account bot token in Separate Mode |
| `user_lang:<user_id>` | `str` | Preferred language code for a specific user |
| `vc_monitoring_chats:<chat_id>` | `dict` | Last known VC participant state for a chat |
| `G_BAN` | `list` | Global ban list — serialized list of banned user IDs |
| `Seprate_` | `str` | Separate mode flag — `"True"` or empty string |

---

## 🐳 Docker Deployment

### Using Docker Compose (Recommended)

```bash
# Start the bot in the background
docker-compose up -d

# Stream live logs
docker-compose logs -f

# Stop the bot
docker-compose down
```

### Using Docker Directly

```bash
# Build the image
docker build -t pyrouserbot .

# Run the container using your .env file
docker run -d \
  --name userbot \
  --env-file .env \
  --restart unless-stopped \
  pyrouserbot
```

Make sure your `.env` is fully configured before running the container.

---

## 📦 Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `pyrogram` *(custom fork)* | latest | Telegram MTProto client — the core framework |
| `TgCrypto` | `>=1.2.0` | Native C-extension encryption for Pyrogram (significant speed boost) |
| `redis[hiredis]` | `>=5.0.1` | Redis client library |
| `hiredis` | `>=2.3.0` | High-performance C-based Redis response parser |
| `pymongo[srv]` | `>=4.6.2` | MongoDB driver with Atlas SRV connection string support |
| `sqlalchemy` | `>=1.4.0` | SQL ORM used for the SQLite and SQL adapters |
| `apscheduler` | `>=3.11.0` | Async task scheduler (available for scheduled plugin tasks) |
| `python-dotenv` | latest | Loads `.env` files into the environment |

```bash
pip install -r requirements.txt
```

> **Note:** `pyrogram` is installed from a custom GitHub fork (`https://github.com/okkhex/pyrogram`). This fork may contain patches or additional features not present in the official release.

---

## 📊 Complete Startup Flow

```
.env file
  │
  ├─▶ config.py               Parse and expose all environment variables
  │
  ├─▶ pybot/__init__.py        Validate config
  │                            Connect to database → lixdb created
  │                            Save .env values to DB (save_env_to_db)
  │
  └─▶ pybot/__main__.py        start_all()
        │
        ├─▶ create_all_clients()     Test each session → build live_clients list
        │
        ├─▶ setup_logs_group()       Create private Telegram supergroup
        │                            Export and save permanent invite link to DB
        │
        ├─▶ setup_bot_token()        Script BotFather conversation
        │                            Extract and save bot token
        │                            Set inline mode, description, photo
        │                            Add and promote bot in log group
        │
        ├─▶ load_plugins()           Scan plugins/ → dynamically import all .py files
        │
        ├─▶ bind_handlers()          Attach every @command handler to every live client
        │
        └─▶ idle()                   Event loop runs indefinitely
                                     (Ctrl+C or SIGTERM triggers graceful shutdown)
```

---

<div align="center">

*PyroUserBot — Version 0.0.0*

</div>
