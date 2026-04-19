# WebSocket Protocol

## Connection

```
ws://localhost:8000/ws/chat/<conversation-uuid>/?token=<jwt-access-token>
```

---

## Client → Server Events

### send_message

```json
{
  "type": "send_message",
  "content": "Hello, I need help with my order #12345"
}
```

### typing

```json
{
  "type": "typing",
  "is_typing": true
}
```

### seen

```json
{
  "type": "seen",
  "message_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

---

## Server → Client Events

### message_received

Fires when any participant (user / agent / AI) sends a message.

```json
{
  "type": "message_received",
  "message_id": "550e8400-e29b-41d4-a716-446655440000",
  "content": "Sure! Let me check your order.",
  "sender_type": "ai",
  "sender_username": "AI Assistant",
  "timestamp": "2026-04-18T10:30:00.000Z",
  "conversation_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6"
}
```

### typing_indicator

```json
{
  "type": "typing_indicator",
  "username": "agent_john",
  "is_typing": true
}
```

### message_seen

```json
{
  "type": "message_seen",
  "message_id": "550e8400-e29b-41d4-a716-446655440000",
  "seen_by": "agent_john"
}
```

### conversation_escalated

Sent to the customer when AI is not confident and a human agent is needed.

```json
{
  "type": "conversation_escalated",
  "detail": "Your request has been forwarded to a support agent. Please hold on."
}
```

Also sent to agents group (for the dashboard):

```json
{
  "type": "conversation_escalated",
  "conversation_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "user_username": "john_doe",
  "last_message": "I need help with my order #12345"
}
```

### error

```json
{
  "type": "error",
  "detail": "Message content cannot be empty."
}
```

---

## REST API Endpoints

| Method    | URL                                      | Description               |
| --------- | ---------------------------------------- | ------------------------- |
| POST      | `/api/auth/register/`                    | Register customer         |
| POST      | `/api/auth/login/`                       | Get JWT tokens            |
| POST      | `/api/auth/token/refresh/`               | Refresh access token      |
| POST      | `/api/auth/logout/`                      | Blacklist refresh token   |
| GET/PATCH | `/api/auth/profile/`                     | View/update profile       |
| GET/POST  | `/api/chat/conversations/`               | List/create conversations |
| GET       | `/api/chat/conversations/<id>/`          | Conversation detail       |
| GET       | `/api/chat/conversations/<id>/messages/` | Paginated messages        |
| POST      | `/api/chat/conversations/<id>/assign/`   | Assign agent              |
| POST      | `/api/chat/conversations/<id>/close/`    | Close conversation        |
| GET       | `/api/support/agents/`                   | List agents (admin)       |
| GET/PATCH | `/api/support/agents/me/`                | My agent profile          |
| POST      | `/api/support/agents/me/toggle/`         | Toggle availability       |
| GET       | `/api/support/conversations/pending/`    | Pending conversations     |
| GET       | `/api/support/conversations/mine/`       | My assigned conversations |
