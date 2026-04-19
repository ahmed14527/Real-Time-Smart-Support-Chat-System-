# Real-Time Smart Support Chat System

A production-ready Django backend for AI-powered customer support with real-time WebSocket messaging. Users get instant AI replies via Groq (free). When AI confidence is low, the conversation is automatically escalated to a human support agent.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [System Architecture](#system-architecture)
- [Setup & Installation](#setup--installation)
- [Environment Variables](#environment-variables)
- [Running the Server](#running-the-server)
- [REST API Reference](#rest-api-reference)
- [WebSocket Reference](#websocket-reference)
- [AI Escalation Flow](#ai-escalation-flow)
- [Authentication](#authentication)
- [Testing the System](#testing-the-system)
- [Production Deployment](#production-deployment)

---

## Features

- Real-time chat via WebSockets (Django Channels + Redis)
- AI auto-replies using Groq (free, llama-3.3-70b) — responds in ~2 seconds
- Smart escalation — AI hands off to human agent when not confident
- JWT authentication for both REST and WebSocket connections
- Typing indicators and seen/delivered status
- Agent dashboard APIs — agents can see and join pending conversations
- Persistent message history in PostgreSQL
- Scalable architecture — stateless consumers, Redis channel layer

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | Django 5.2 + Django REST Framework |
| Real-time | Django Channels 4 + Daphne |
| Channel Layer | Redis |
| Database | PostgreSQL |
| AI | Groq API — llama-3.3-70b-versatile (free) |
| Auth | JWT via djangorestframework-simplejwt |
| CORS | django-cors-headers |

---

## Project Structure

```
Real-Time-Smart-Support-Chat-System/
│
├── manage.py
├── requirements.txt
├── .env                        ← your credentials (never commit this)
├── .env.example                ← template for env variables
│
├── smart_support/              ← Django project config
│   ├── settings.py             ← all settings, loaded from .env
│   ├── urls.py                 ← root URL routing
│   ├── asgi.py                 ← ASGI entry-point (HTTP + WebSocket)
│   └── wsgi.py
│
├── users/                      ← custom user model + JWT auth
│   ├── models.py               ← User (extends AbstractUser, adds role)
│   ├── serializers.py
│   ├── views.py                ← register, login, logout, profile
│   └── urls.py
│
├── chat/                       ← core chat logic
│   ├── models.py               ← Conversation, Message
│   ├── consumers.py            ← WebSocket consumer (all real-time logic)
│   ├── middleware.py           ← JWT auth middleware for WebSocket
│   ├── routing.py              ← WebSocket URL patterns
│   ├── serializers.py
│   ├── views.py                ← REST endpoints for conversations/messages
│   └── urls.py
│
├── support/                    ← agent/admin features
│   ├── models.py               ← Agent profile
│   ├── permissions.py          ← IsAgentOrAdmin, IsAdmin
│   ├── serializers.py
│   ├── views.py                ← pending conversations, agent dashboard
│   └── urls.py
│
├── ai_services/                ← AI integration
│   └── service.py              ← get_ai_response() using Groq API
│
└── core/                       ← shared utilities
    └── exceptions.py           ← custom DRF exception handler
```

---

## System Architecture

```
Client (Browser / Postman)
        │
        ├── HTTP  ──► Daphne ──► Django Views (DRF) ──► PostgreSQL
        │
        └── WS   ──► Daphne ──► JWTAuthMiddleware
                                       │
                                  URLRouter
                                       │
                                 ChatConsumer
                                  ├── save message (PostgreSQL)
                                  ├── broadcast to group (Redis)
                                  ├── call Groq AI
                                  │     ├── confidence >= 0.75 → AI reply
                                  │     └── confidence < 0.75  → escalate
                                  └── notify agents group (Redis)
```

---

## Setup & Installation

### Prerequisites

- Python 3.10+
- PostgreSQL
- Redis (must be running locally for WebSockets)
- A free Groq API key from [console.groq.com](https://console.groq.com)

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/ahmed14527/Real-Time-Smart-Support-Chat-System.git
cd Real-Time-Smart-Support-Chat-System

# 2. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment variables
cp .env.example .env
# Edit .env with your values (see Environment Variables section below)

# 5. Run database migrations
python manage.py migrate

# 6. Create an admin/superuser
python manage.py createsuperuser

# 7. Start Redis
redis-server

# 8. Run the server
python manage.py runserver
```

Server will be available at `http://127.0.0.1:8000`

---

## Environment Variables

Copy `.env.example` to `.env` and fill in all values:

```env
# Django
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# PostgreSQL
DB_NAME=your_db_name
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=5432

# Redis (required for WebSockets)
REDIS_URL=redis://localhost:6379/0

# Groq AI (free) — get key at console.groq.com
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx
GROQ_MODEL=llama-3.3-70b-versatile
AI_CONFIDENCE_THRESHOLD=0.75

# JWT
JWT_ACCESS_TOKEN_LIFETIME_MINUTES=60
JWT_REFRESH_TOKEN_LIFETIME_DAYS=7

# CORS (add your frontend origin)
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Django secret key — use a long random string in production |
| `DEBUG` | Set to `False` in production |
| `GROQ_API_KEY` | Free key from console.groq.com |
| `GROQ_MODEL` | Default: `llama-3.3-70b-versatile` |
| `AI_CONFIDENCE_THRESHOLD` | Float 0–1. AI replies if confidence >= this value (default 0.75) |
| `REDIS_URL` | Redis connection string for the channel layer |

---

## Running the Server

Because `daphne` is listed in `INSTALLED_APPS`, Django's `runserver` automatically uses Daphne as the ASGI server — supporting both HTTP and WebSocket out of the box:

```bash
python manage.py runserver
```

For production, run Daphne directly:

```bash
daphne -b 0.0.0.0 -p 8000 smart_support.asgi:application
```

---

## REST API Reference

All endpoints except register and login require:
```
Authorization: Bearer <access_token>
```

### Auth

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/auth/register/` | No | Register a new customer account |
| POST | `/api/auth/login/` | No | Login — returns access + refresh tokens |
| POST | `/api/auth/token/refresh/` | No | Get a new access token using refresh token |
| POST | `/api/auth/logout/` | Yes | Blacklist refresh token |
| GET | `/api/auth/profile/` | Yes | Get current user profile |
| PATCH | `/api/auth/profile/` | Yes | Update profile |

#### Register
```http
POST /api/auth/register/
Content-Type: application/json

{
  "username": "john",
  "email": "john@example.com",
  "password": "SecurePass123!",
  "password2": "SecurePass123!"
}
```

Response:
```json
{
  "id": 1,
  "username": "john",
  "email": "john@example.com",
  "role": "customer"
}
```

#### Login
```http
POST /api/auth/login/
Content-Type: application/json

{
  "username": "john",
  "password": "SecurePass123!"
}
```

Response:
```json
{
  "access": "eyJhbGci...",
  "refresh": "eyJhbGci..."
}
```

#### Refresh Token
```http
POST /api/auth/token/refresh/
Content-Type: application/json

{
  "refresh": "eyJhbGci..."
}
```

#### Logout
```http
POST /api/auth/logout/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "refresh": "eyJhbGci..."
}
```

---

### Chat

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/chat/conversations/` | List conversations (customer: own, agent: all) |
| POST | `/api/chat/conversations/` | Create a new conversation |
| GET | `/api/chat/conversations/<id>/` | Get conversation detail |
| GET | `/api/chat/conversations/<id>/messages/` | Get paginated messages |
| POST | `/api/chat/conversations/<id>/assign/` | Assign agent to conversation (agent only) |
| POST | `/api/chat/conversations/<id>/close/` | Close conversation |

#### Create Conversation
```http
POST /api/chat/conversations/
Authorization: Bearer <access_token>
```

Response:
```json
{
  "id": "b2e1d9bf-576e-4c8a-940f-b2fb8d0b531e",
  "user": 1,
  "user_username": "john",
  "assigned_agent": null,
  "agent_username": null,
  "status": "open",
  "created_at": "2026-04-19T13:30:18Z",
  "updated_at": "2026-04-19T13:30:18Z",
  "last_message": null,
  "unread_count": 0
}
```

#### Get Messages
```http
GET /api/chat/conversations/b2e1d9bf-576e-4c8a-940f-b2fb8d0b531e/messages/
Authorization: Bearer <access_token>
```

Response:
```json
{
  "count": 2,
  "results": [
    {
      "id": "8ec2e403-...",
      "sender_type": "user",
      "sender_username": "john",
      "content": "How do I reset my password?",
      "is_seen": false,
      "timestamp": "2026-04-19T13:59:18Z"
    },
    {
      "id": "119ee9c6-...",
      "sender_type": "ai",
      "sender_username": null,
      "content": "To reset your password, go to the login page...",
      "is_seen": false,
      "timestamp": "2026-04-19T13:59:20Z"
    }
  ]
}
```

---

### Support (Agent/Admin only)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/support/agents/` | List all agents (admin only) |
| GET | `/api/support/agents/me/` | My agent profile |
| PATCH | `/api/support/agents/me/` | Update my agent profile |
| POST | `/api/support/agents/me/toggle/` | Toggle my availability on/off |
| GET | `/api/support/conversations/pending/` | All conversations waiting for an agent |
| GET | `/api/support/conversations/mine/` | Conversations assigned to me |

---

## WebSocket Reference

### Connection URL

```
ws://127.0.0.1:8000/ws/chat/<conversation_id>/?token=<access_token>
```

The JWT access token is passed as a query parameter. On invalid/missing token the server closes with code `4001`.

---

### Client → Server Events

#### send_message
Send a new chat message.
```json
{
  "type": "send_message",
  "content": "Hello, I need help with my order."
}
```

#### typing
Broadcast typing indicator to all participants.
```json
{
  "type": "typing",
  "is_typing": true
}
```

#### seen
Mark a message as read.
```json
{
  "type": "seen",
  "message_id": "8ec2e403-404a-45c4-8de9-27551febb971"
}
```

---

### Server → Client Events

#### message_received
Fired when any participant (user, agent, or AI) sends a message.
```json
{
  "type": "message_received",
  "message_id": "119ee9c6-617e-4c94-9f51-fca28b5e6d9b",
  "content": "To reset your password, go to the login page...",
  "sender_type": "ai",
  "sender_username": "AI Assistant",
  "timestamp": "2026-04-19T14:02:00.849326+00:00",
  "conversation_id": "b2e1d9bf-576e-4c8a-940f-b2fb8d0b531e"
}
```

`sender_type` is one of: `user` | `agent` | `ai`

#### typing_indicator
```json
{
  "type": "typing_indicator",
  "username": "john",
  "is_typing": true
}
```

#### message_seen
```json
{
  "type": "message_seen",
  "message_id": "8ec2e403-404a-45c4-8de9-27551febb971",
  "seen_by": "agent_sara"
}
```

#### conversation_escalated
Sent to the customer when AI confidence is below threshold and a human agent is needed.
```json
{
  "type": "conversation_escalated",
  "detail": "Your request has been forwarded to a support agent. Please hold on."
}
```

Also sent to the agents channel group (for the dashboard):
```json
{
  "type": "conversation_escalated",
  "conversation_id": "b2e1d9bf-576e-4c8a-940f-b2fb8d0b531e",
  "user_username": "john",
  "last_message": "I need a refund for order #99"
}
```

#### error
```json
{
  "type": "error",
  "detail": "Message content cannot be empty."
}
```

---

## AI Escalation Flow

```
User sends message
       │
       ▼
Message saved to DB
       │
       ▼
Broadcast to conversation group (message_received)
       │
       ▼
Is an agent already assigned?
  YES ──► skip AI, agent replies manually
  NO  ──► call Groq AI
               │
        ┌──────┴──────┐
   confidence       confidence
   >= 0.75          < 0.75
        │                │
        ▼                ▼
   AI reply saved   conversation status → "pending"
   and broadcast    agents group notified
                    customer told to wait
```

The threshold is controlled by `AI_CONFIDENCE_THRESHOLD` in `.env` (default `0.75`). Lower it to make AI reply more often; raise it to escalate more aggressively.

---

## Authentication

### How JWT works in this system

1. Client calls `POST /api/auth/login/` → receives `access` and `refresh` tokens
2. `access` token expires in **60 minutes** — used in every API request header and WebSocket URL
3. `refresh` token expires in **7 days** — used only to get a new access token via `/api/auth/token/refresh/`
4. On logout, the refresh token is blacklisted so it cannot be reused

### WebSocket authentication

```
ws://host/ws/chat/<conv-id>/?token=<access_token>
```

The `JWTAuthMiddleware` reads the token from the query string, validates it with SimpleJWT, and sets `scope["user"]`. No token or invalid token → connection closed with code `4001`.

### User roles

| Role | Can do |
|------|--------|
| `customer` | Create conversations, send messages, view own history |
| `agent` | View all conversations, join pending chats, reply |
| `admin` | Everything agents can do + manage agent accounts |

---

## Testing the System

### Full flow using Postman

**Step 1 — Register**
```
POST http://127.0.0.1:8000/api/auth/register/
Body: { "username": "...", "email": "...", "password": "...", "password2": "..." }
```

**Step 2 — Login**
```
POST http://127.0.0.1:8000/api/auth/login/
Body: { "username": "...", "password": "..." }
→ save the "access" token
```

**Step 3 — Create a conversation**
```
POST http://127.0.0.1:8000/api/chat/conversations/
Header: Authorization: Bearer <access_token>
→ save the "id" (conversation UUID)
```

**Step 4 — Connect WebSocket (Postman → New → WebSocket)**
```
ws://127.0.0.1:8000/ws/chat/<conversation_id>/?token=<access_token>
```

**Step 5 — Send a message**
```json
{ "type": "send_message", "content": "How do I reset my password?" }
```

**Step 6 — Receive AI reply**

You will get two events back:
- `message_received` with `sender_type: "user"` (echo of your message)
- `message_received` with `sender_type: "ai"` (Groq AI response)

**Step 7 — Get message history (REST)**
```
GET http://127.0.0.1:8000/api/chat/conversations/<id>/messages/
Header: Authorization: Bearer <access_token>
```

**Step 8 — Close the conversation**
```
POST http://127.0.0.1:8000/api/chat/conversations/<id>/close/
Header: Authorization: Bearer <access_token>
```

---

## Production Deployment

### Key changes for production

1. **Set `DEBUG=False`** in `.env`
2. **Use a strong `SECRET_KEY`** — generate with:
   ```bash
   python -c "from django.core.utils.crypto import get_random_string; print(get_random_string(50))"
   ```
3. **Run Daphne directly** (not `runserver`):
   ```bash
   daphne -b 0.0.0.0 -p 8000 smart_support.asgi:application
   ```
4. **Use a managed Redis** (e.g. Redis Cloud, AWS ElastiCache) — update `REDIS_URL`
5. **Use a managed PostgreSQL** (e.g. Render, Supabase, AWS RDS) — update DB settings
6. **Collect static files**:
   ```bash
   python manage.py collectstatic
   ```
7. **Scale horizontally** — run multiple Daphne workers behind a load balancer (Nginx). The Redis channel layer handles cross-process message routing automatically.

### Nginx config example

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

The `Upgrade` and `Connection` headers are required for WebSocket proxying.

---

## License

MIT
