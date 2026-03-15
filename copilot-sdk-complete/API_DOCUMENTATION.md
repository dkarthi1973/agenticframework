# 📚 Copilot SDK Customer Support System - API Documentation

Complete API reference for the Copilot SDK backend.

## 🌐 Base URL

```
http://localhost:8003
```

## 📖 Interactive Documentation

- **Swagger UI**: http://localhost:8003/docs
- **ReDoc**: http://localhost:8003/redoc

## 🔐 Authentication

All endpoints (except login/register) require `user_id` as query parameter:

```
GET /api/tickets?user_id=1
```

## 📋 Endpoints

### Health & Status

#### Get Health Status
```
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-03-15T10:30:00.123456",
  "service": "copilot-sdk-customer-support"
}
```

#### Get System Status
```
GET /api/system/status
```

**Response:**
```json
{
  "status": "operational",
  "timestamp": "2024-03-15T10:30:00.123456",
  "stats": {
    "total_users": 5,
    "total_tickets": 12,
    "total_messages": 45,
    "active_agents": 7
  }
}
```

---

### User Management

#### Register New User
```
POST /api/users/register
```

**Request Body:**
```json
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "secure_password",
  "full_name": "John Doe"
}
```

**Response:**
```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john@example.com"
}
```

**Status Codes:**
- `200`: User created successfully
- `400`: User already exists
- `422`: Validation error

#### User Login
```
POST /api/users/login
```

**Request Body:**
```json
{
  "username": "john_doe",
  "password": "secure_password"
}
```

**Response:**
```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john@example.com"
}
```

**Status Codes:**
- `200`: Login successful
- `401`: Invalid credentials
- `500`: Server error

---

### Tickets

#### Create Ticket
```
POST /api/tickets?user_id=1
```

**Request Body:**
```json
{
  "title": "Cannot login to account",
  "description": "I'm unable to login to my account. I keep getting an error message.",
  "priority": "high"
}
```

**Priority Values:**
- `low`
- `medium`
- `high`
- `critical`

**Response:**
```json
{
  "id": 5,
  "title": "Cannot login to account",
  "status": "open",
  "priority": "high",
  "created_at": "2024-03-15T10:30:00.123456"
}
```

#### Get Ticket Details
```
GET /api/tickets/{ticket_id}
```

**Response:**
```json
{
  "id": 5,
  "title": "Cannot login to account",
  "description": "I'm unable to login to my account...",
  "status": "in_progress",
  "priority": "high",
  "assigned_agent": "technical",
  "created_at": "2024-03-15T10:30:00.123456",
  "updated_at": "2024-03-15T10:35:00.123456"
}
```

---

### Messages

#### Send Message
```
POST /api/messages?user_id=1
```

**Request Body:**
```json
{
  "ticket_id": 5,
  "content": "I've tried resetting my password but it didn't help."
}
```

**Response:**
```json
{
  "id": 23,
  "ticket_id": 5,
  "content": "I've tried resetting my password but it didn't help.",
  "created_at": "2024-03-15T10:40:00.123456"
}
```

---

### Chat with Agents

#### Send Chat Message
```
POST /api/chat?user_id=1
```

**Request Body:**
```json
{
  "ticket_id": 5,
  "user_message": "Can you help me reset my password?"
}
```

**Response:**
```json
{
  "ticket_id": 5,
  "agent_type": "technical",
  "user_message": "Can you help me reset my password?",
  "agent_response": "[TECHNICAL AGENT] Processing your request: Can you help me reset my password?...",
  "response_time": 0.234
}
```

**Agent Types Returned:**
- `technical` - For technical issues
- `billing` - For billing issues
- `hr` - For HR issues
- `sales` - For sales inquiries
- `security` - For security issues
- `general` - For general inquiries

---

### Analytics

#### Get Agent Metrics
```
GET /api/analytics/agents
```

**Response:**
```json
{
  "agents": [
    {
      "name": "technical",
      "total_interactions": 45,
      "successful_resolutions": 42,
      "success_rate": 93.33,
      "average_response_time": 1.23,
      "satisfaction_score": 4.5
    },
    {
      "name": "billing",
      "total_interactions": 30,
      "successful_resolutions": 28,
      "success_rate": 93.33,
      "average_response_time": 0.98,
      "satisfaction_score": 4.6
    }
  ]
}
```

#### Get Audit Logs
```
GET /api/analytics/audit-logs?limit=50
```

**Query Parameters:**
- `limit` (optional): Number of logs to return (default: 100)

**Response:**
```json
{
  "total": 50,
  "logs": [
    {
      "id": 1,
      "action": "login",
      "resource_type": "user",
      "status": "success",
      "timestamp": "2024-03-15T10:30:00.123456"
    },
    {
      "id": 2,
      "action": "create_ticket",
      "resource_type": "ticket",
      "status": "success",
      "timestamp": "2024-03-15T10:31:00.123456"
    }
  ]
}
```

---

## 🔄 Request/Response Examples

### Example 1: Complete User Journey

**1. Register**
```bash
curl -X POST "http://localhost:8003/api/users/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "alice",
    "email": "alice@example.com",
    "password": "password123",
    "full_name": "Alice Smith"
  }'
```

**2. Login**
```bash
curl -X POST "http://localhost:8003/api/users/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "alice",
    "password": "password123"
  }'
```

Response contains `user_id`: `5`

**3. Create Ticket**
```bash
curl -X POST "http://localhost:8003/api/tickets?user_id=5" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Software installation issue",
    "description": "I cannot install the software on Windows 11",
    "priority": "high"
  }'
```

Response contains `ticket_id`: `10`

**4. Chat with Agent**
```bash
curl -X POST "http://localhost:8003/api/chat?user_id=5" \
  -H "Content-Type: application/json" \
  -d '{
    "ticket_id": 10,
    "user_message": "I keep getting an error during installation"
  }'
```

---

## 📊 Error Responses

### 400 Bad Request
```json
{
  "detail": "User already exists"
}
```

### 401 Unauthorized
```json
{
  "detail": "Invalid credentials"
}
```

### 404 Not Found
```json
{
  "detail": "Ticket not found"
}
```

### 422 Validation Error
```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "invalid email format",
      "type": "value_error.email"
    }
  ]
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error"
}
```

---

## 🔐 Security Notes

1. **Password**: Never send plain passwords in production. Use HTTPS.
2. **User ID**: Always include user_id for authenticated endpoints.
3. **Rate Limiting**: Consider implementing rate limiting in production.
4. **CORS**: Frontend is allowed by default. Restrict in production.

---

## 📈 Performance Tips

1. **Batch Requests**: Combine multiple requests when possible
2. **Caching**: Cache agent metrics and system status
3. **Pagination**: Use limit parameter for large result sets
4. **Indexes**: Database indexes are optimized for common queries

---

## 🧪 Testing

### Using Python Requests

```python
import requests

BASE_URL = "http://localhost:8003"

# Register
response = requests.post(f"{BASE_URL}/api/users/register", json={
    "username": "testuser",
    "email": "test@example.com",
    "password": "password123",
    "full_name": "Test User"
})
print(response.json())

# Login
response = requests.post(f"{BASE_URL}/api/users/login", json={
    "username": "testuser",
    "password": "password123"
})
user_id = response.json()["id"]

# Create ticket
response = requests.post(f"{BASE_URL}/api/tickets?user_id={user_id}", json={
    "title": "Test Ticket",
    "description": "This is a test ticket",
    "priority": "medium"
})
ticket_id = response.json()["id"]

# Chat with agent
response = requests.post(f"{BASE_URL}/api/chat?user_id={user_id}", json={
    "ticket_id": ticket_id,
    "user_message": "Can you help me?"
})
print(response.json())
```

### Using cURL

```bash
# Register
curl -X POST "http://localhost:8003/api/users/register" \
  -H "Content-Type: application/json" \
  -d '{"username":"test","email":"test@example.com","password":"pass","full_name":"Test"}'

# Login
curl -X POST "http://localhost:8003/api/users/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"pass"}'

# Get system status
curl "http://localhost:8003/api/system/status"

# Get agent metrics
curl "http://localhost:8003/api/analytics/agents"
```

---

## 📞 Support

For API issues:
1. Check interactive docs: http://localhost:8003/docs
2. Review this documentation
3. Check backend logs
4. Contact support

---

**Last Updated:** 2024
