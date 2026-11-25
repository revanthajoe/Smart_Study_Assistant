# IntelliLearn API Documentation

## Overview

The IntelliLearn API is a FastAPI-based REST API that provides intelligent document Q&A capabilities using RAG (Retrieval-Augmented Generation) powered by LLMs and vector embeddings.

**Base URL**: `http://localhost:8000`
**API Docs**: `http://localhost:8000/docs` (Swagger UI)
**API Version**: 2.0.0

---

## Authentication

### JWT Authentication (Recommended)

Most endpoints require JWT authentication. Include the token in the Authorization header:

```bash
Authorization: Bearer <your_jwt_token>
```

### API Key Authentication (Alternative)

For programmatic access, use API keys (minimum 20 characters):

```bash
Authorization: Bearer <your_api_key>
```

---

## Rate Limiting

Endpoints are rate-limited based on the following configuration:

- **Upload endpoints**: 10 requests/minute
- **Query endpoints**: 30 requests/minute
- **General endpoints**: 60 requests/minute

When rate limit is exceeded, the API returns **HTTP 429** with the following response:

```json
{
  "detail": "Rate limit exceeded. Too many requests.",
  "error_id": "rate_limit_exceeded",
  "timestamp": "2026-03-31T10:30:00.000Z"
}
```

---

## Endpoints

### Health Check

#### GET `/health`

Check if the API is running and ready to accept requests.

**Response (200 OK)**:
```json
{
  "status": "healthy",
  "timestamp": "2026-03-31T10:30:00.000Z"
}
```

---

### File Upload

#### POST `/upload`

Upload a document file for processing. Extracts text and creates embeddings.

**Request**:
- **Method**: POST
- **Content-Type**: multipart/form-data
- **Rate Limit**: 10/minute

**Parameters**:
- `file` (required): Document file (PDF, DOCX, PPTX, DOC, TXT)

**Validation**:
- File size: Max 50MB (configurable)
- File types: `.pdf`, `.docx`, `.pptx`, `.doc`, `.txt`
- Magic byte validation to prevent spoofed files

**Response (200 OK)**:
```json
{
  "success": true,
  "file_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "File processed successfully. 12 chunks added."
}
```

**Error Responses**:
- **400 Bad Request**: Invalid file type or no text extracted
- **413 Payload Too Large**: File exceeds size limit
- **500 Internal Server Error**: Processing failed

**Example**:
```bash
curl -X POST "http://localhost:8000/upload" \
  -H "Authorization: Bearer <token>" \
  -F "file=@document.pdf"
```

---

#### GET `/files`

List all uploaded and processed documents.

**Response (200 OK)**:
```json
[
  {
    "file_id": "550e8400-e29b-41d4-a716-446655440000",
    "filename": "document.pdf",
    "status": "completed",
    "chunk_count": 12
  }
]
```

---

#### GET `/status/{file_id}`

Get the processing status of a specific file.

**Parameters**:
- `file_id` (required): UUID of the file

**Response (200 OK)**:
```json
{
  "status": "completed",
  "progress": 100.0
}
```

**Possible Status Values**:
- `processing`: File is being processed
- `completed`: File processed successfully
- `failed`: File processing failed

---

#### DELETE `/files/{file_id}`

Delete a file and its associated chunks from the vector store.

**Parameters**:
- `file_id` (required): UUID of the file

**Response (200 OK)**:
```json
{
  "success": true
}
```

---

### Query

#### POST `/query`

Submit a question to query the uploaded documents.

**Request**:
```json
{
  "question": "What is the main topic?",
  "file_ids": ["550e8400-e29b-41d4-a716-446655440000"],
  "session_id": "123e4567-e89b-12d3-a456-426614174000"
}
```

**Validation**:
- `question`: 3-1000 characters, non-empty
- `file_ids`: Valid UUID format (optional)
- `session_id`: Valid UUID format (optional)

**Rate Limit**: 30/minute

**Response (200 OK)**:
```json
{
  "answer": "The main topic is about artificial intelligence...",
  "sources": [
    {
      "file_id": "550e8400-e29b-41d4-a716-446655440000",
      "page_number": 5,
      "content_snippet": "AI is transforming...",
      "relevance_score": 0.92
    }
  ],
  "metadata": {
    "processing_time": 2.35,
    "model_used": "TinyLlama-1.1B",
    "intent": "ask_question",
    "request_id": "req_123abc"
  },
  "session_id": "123e4567-e89b-12d3-a456-426614174000"
}
```

**Error Responses**:
- **400 Bad Request**: Invalid question format or no documents uploaded
- **429 Too Many Requests**: Rate limit exceeded
- **500 Internal Server Error**: Query processing failed

**Example**:
```bash
curl -X POST "http://localhost:8000/query" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is the main topic?",
    "session_id": "123e4567-e89b-12d3-a456-426614174000"
  }'
```

---

#### POST `/query/stream`

Stream query results using Server-Sent Events (SSE).

**Request**: Same as `/query`

**Rate Limit**: 30/minute

**Response**: Streaming response with content-type `text/event-stream`

**Event Format**:
```json
data: {"token": "The", "done": false}
data: {"token": " main", "done": false}
data: {"token": "...", "done": true, "session_id": "..."}
```

**Example**:
```javascript
const eventSource = new EventSource(
  `/query/stream?question=What%20is%20AI?`,
  { headers: { 'Authorization': 'Bearer <token>' } }
);

eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log(data.token);
  if (data.done) eventSource.close();
};
```

---

### Chat History

#### POST `/chat/sessions`

Create a new chat session.

**Response (200 OK)**:
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

---

#### GET `/chat/sessions`

List all chat sessions.

**Response (200 OK)**:
```json
[
  {
    "session_id": "550e8400-e29b-41d4-a716-446655440000",
    "created_at": "2026-03-31T10:30:00.000Z"
  }
]
```

---

#### GET `/chat/sessions/{session_id}`

Get the full chat history for a specific session.

**Parameters**:
- `session_id` (required): UUID of the session

**Response (200 OK)**:
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "messages": [
    {
      "role": "user",
      "content": "What is AI?",
      "timestamp": "2026-03-31T10:30:00.000Z"
    },
    {
      "role": "assistant",
      "content": "AI is artificial intelligence...",
      "timestamp": "2026-03-31T10:30:05.000Z"
    }
  ],
  "created_at": "2026-03-31T10:30:00.000Z",
  "updated_at": "2026-03-31T10:30:05.000Z"
}
```

---

#### DELETE `/chat/sessions/{session_id}`

Delete a chat session and all its messages.

**Parameters**:
- `session_id` (required): UUID of the session

**Response (200 OK)**:
```json
{
  "success": true
}
```

---

## Error Handling

All error responses follow a consistent format:

```json
{
  "detail": "Error description",
  "status_code": 400,
  "error_id": "unique_error_identifier",
  "timestamp": "2026-03-31T10:30:00.000Z"
}
```

### Common HTTP Status Codes

| Code | Meaning | Reason |
|------|---------|--------|
| 200 | OK | Request succeeded |
| 400 | Bad Request | Invalid input or validation error |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 413 | Payload Too Large | File exceeds size limit |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server error |

---

## Request Tracking

Each request includes a unique `X-Request-ID` header for tracing:

**Request Header**:
```
X-Request-ID: 550e8400-e29b-41d4-a716-446655440000
```

**Response Header**:
```
X-Request-ID: 550e8400-e29b-41d4-a716-446655440000
```

Use this ID when reporting issues or debugging problems.

---

## Security Best Practices

1. **Never commit API keys or tokens to version control**
2. **Use HTTPS in production** (configure in deployment)
3. **Rotate JWT secrets regularly**
4. **Implement request signing for critical operations**
5. **Monitor rate limits to detect abuse**
6. **Validate all user input** (done server-side)
7. **Keep the JWT secret strong and unique**

---

## CORS Configuration

CORS is restricted to specific origins. To add more allowed origins, update the `CORS_ORIGINS` environment variable:

```
CORS_ORIGINS=http://localhost:3000,http://localhost:8080,https://yourdomain.com
```

---

## Support

For issues or questions:
- Check `http://localhost:8000/docs` for interactive API testing
- Review logs for detailed error messages
- Contact the development team with error IDs from responses
