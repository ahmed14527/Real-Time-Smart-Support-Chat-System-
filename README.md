# Real-Time Smart Support Chat System

A production-ready Django backend for AI-powered customer support with real-time WebSocket messaging.

## Architecture

```
smart_support/
├── smart_support/      ← Django project (settings, urls, asgi)
├── users/              ← Custom user model + JWT auth
├── chat/               ← Conversations, Messages, WebSocket consumer
├── support/            ← Agent profiles, dashboard APIs
├── ai_services/        ← OpenAI integration service
└── core/               ← Shared utilities (exception handler)
```

## Tech Stack

| Layer         | Technology                 |
| ------------- | -------------------------- |
| Framework     | Django 4.2 + DRF           |
| Real-time     | Django Channels 4 + Daphne |
| Channel Layer | Redis                      |
| Database      | PostgreSQL                 |
| AI            | OpenAI GPT-4o-mini         |
| Auth          | JWT (SimpleJWT)            |

## Quick Start

```bash
# 1. Clone and set up env
cp .env.example .env
# Edit .env with your DB, Redis, OpenAI credentials

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run migrations
cd smart_support
python manage.py migrate

# 5. Create superuser
python manage.py createsuperuser

# 6. Start Redis (required for WebSockets)
redis-server

# 7. Run the ASGI server
daphne -b 0.0.0.0 -p 8000 smart_support.asgi:application
```

## Key Design Decisions

### AI Escalation Flow

1. Customer sends message via WebSocket
2. Message is saved to DB and broadcast to the conversation group
3. If no agent is assigned, the AI service is called
4. AI returns `{reply, confidence}` — confidence is 0-1
5. If `confidence >= AI_CONFIDENCE_THRESHOLD` (default 0.75) → AI reply sent
6. Otherwise → conversation set to `pending`, agents notified via their group channel

### WebSocket Auth

Clients authenticate using their JWT access token as a query parameter:

```
ws://localhost:8000/ws/chat/<conv-id>/?token=<access-token>
```

### Scaling

- Channel layer is Redis-backed → works across multiple Daphne workers
- Stateless consumers → no in-process state, safe to scale horizontally
- All DB writes use `database_sync_to_async` to avoid blocking the event loop

See [WEBSOCKET_PROTOCOL.md](WEBSOCKET_PROTOCOL.md) for the full event reference.
