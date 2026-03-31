# IntelliLearn Security Configuration Guide

## Overview

This guide outlines the security improvements implemented in IntelliLearn and how to properly configure them for your deployment.

---

## CORS (Cross-Origin Resource Sharing) Security

### What Was Fixed
- **Before**: CORS allowed `["*"]` for both methods and headers (permissive to all origins and methods)
- **After**: Restricted to specific origins, allowed methods (GET, POST, PUT, DELETE, OPTIONS), and headers (Content-Type, Authorization)

### Configuration

**In `.env`**:
```env
CORS_ORIGINS=http://localhost:3000,http://localhost:8080,https://yourdomain.com
```

**CORS Methods** (allowed in `app/config.py`):
- GET
- POST
- PUT
- DELETE
- OPTIONS

**CORS Headers** (allowed):
- Content-Type
- Authorization

### For Production Deployment

Update `CORS_ORIGINS` to only include your actual frontend URLs:

```env
CORS_ORIGINS=https://app.yourdomain.com,https://www.yourdomain.com
```

⚠️ **Never use wildcard (`*`) in production!**

---

## Authentication & JWT Tokens

### JWT Configuration

**In `.env`**:
```env
JWT_SECRET=your-super-secure-random-string-here
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
```

### Generating a Secure JWT Secret

**Option 1: Python**:
```python
import secrets
print(secrets.token_urlsafe(32))
```

**Option 2: OpenSSL**:
```bash
openssl rand -base64 32
```

**Option 3: Node.js**:
```bash
node -e "console.log(require('crypto').randomBytes(32).toString('base64'))"
```

### Token Expiration

The default expiration is 24 hours. Adjust based on security requirements:

```env
JWT_EXPIRATION_HOURS=8  # Shorter for high-security environments
```

### Creating Tokens

Tokens must be created on the backend and provided to clients. Example endpoint (to be implemented):

```python
@router.post("/auth/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    # Validate credentials
    if not validate_credentials(request.username, request.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Create token
    token = create_token({"sub": request.username, "type": "user"})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.JWT_EXPIRATION_HOURS * 3600
    )
```

### Using Tokens

**Frontend**: Include in Authorization header
```javascript
const response = await fetch('/api/query', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
});
```

**Backend**: Token is automatically validated by the dependency
```python
async def some_protected_endpoint(
    request: Request,
    user: dict = Depends(get_current_user)
):
    # user contains verified JWT claims
    pass
```

---

## API Key Authentication

### Alternative to JWT

For server-to-server communication or programmatic access, use API keys (minimum 20 characters).

**In `.env`**:
```env
API_KEYS=your-first-api-key-min-20-chars,your-second-api-key-20+chars
```

### Generating API Keys

**Python**:
```python
import secrets
print(secrets.token_urlsafe(20))
```

### Using API Keys

```bash
curl -X POST "http://localhost:8000/query" \
  -H "Authorization: Bearer your-api-key-here" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is AI?"}'
```

⚠️ **Store API keys securely** - never commit them to version control!

---

## Rate Limiting

### Configuration

**In `.env`**:
```env
RATE_LIMIT_UPLOAD=10      # 10 uploads per minute
RATE_LIMIT_QUERY=30       # 30 queries per minute
RATE_LIMIT_GENERAL=60     # 60 general requests per minute
```

### Adjusting for Production

Increase limits based on expected user load:

```env
# For small deployment (10-50 users)
RATE_LIMIT_UPLOAD=10
RATE_LIMIT_QUERY=30

# For medium deployment (50-500 users)
RATE_LIMIT_UPLOAD=20
RATE_LIMIT_QUERY=60

# For large deployment (500+ users)
RATE_LIMIT_UPLOAD=50
RATE_LIMIT_QUERY=100
```

### Rate Limit Response

When limit is exceeded, the API returns:

```json
{
  "detail": "Rate limit exceeded. Too many requests.",
  "error_id": "rate_limit_exceeded",
  "timestamp": "2026-03-31T10:30:00.000Z"
}
```

HTTP Status: **429 (Too Many Requests)**

---

## Input Validation

### Server-Side Validation

All inputs are validated using Pydantic with the following rules:

**Question Validation**:
- Min length: 3 characters
- Max length: 1000 characters
- Must be non-empty after trimming whitespace

**File Upload Validation**:
- Allowed types: `.pdf`, `.docx`, `.pptx`, `.doc`, `.txt`
- Max size: 50 MB (configurable)
- Magic byte validation to prevent file spoofing

**UUID Validation**:
- All file IDs and session IDs must be valid UUIDs

### Example Validation Error

```json
{
  "detail": "1 validation error for QueryRequest\nquestion\n  ensure this value has at least 3 characters (type=value_error.any_str.min_length)",
  "status_code": 422
}
```

---

## Error Handling & Security

### Sensitive Information Protection

- ❌ Never expose stack traces in production
- ❌ Never expose HF_TOKEN or JWT_SECRET in error messages
- ✅ Log detailed errors server-side for debugging
- ✅ Return generic error messages to clients

### Error Response Format

```json
{
  "detail": "Query processing failed. Please try again.",
  "status_code": 500,
  "error_id": "req_abc123def456",
  "timestamp": "2026-03-31T10:30:00.000Z"
}
```

### Request Tracking

Every request includes a unique ID (`X-Request-ID`) for tracing and debugging:

```bash
# Request header
X-Request-ID: 550e8400-e29b-41d4-a716-446655440000

# Response header (same ID)
X-Request-ID: 550e8400-e29b-41d4-a716-446655440000
```

Use this ID when reporting issues to the development team.

---

## Environment-Specific Configuration

### Development

```env
CORS_ORIGINS=http://localhost:3000,http://localhost:8080,http://localhost:5173
JWT_SECRET=dev-secret-not-for-production
DEVICE=cpu
```

### Staging

```env
CORS_ORIGINS=https://staging.yourdomain.com
JWT_SECRET=<use strong random value>
DEVICE=cuda
RATE_LIMIT_UPLOAD=20
RATE_LIMIT_QUERY=60
```

### Production

```env
CORS_ORIGINS=https://app.yourdomain.com
JWT_SECRET=<use strong random value>
HF_TOKEN=<your token>
DEVICE=cuda
UPLOAD_MAX_SIZE_MB=100
RATE_LIMIT_UPLOAD=50
RATE_LIMIT_QUERY=100
```

---

## Deployment Checklist

- ✅ Generate unique JWT_SECRET
- ✅ Update CORS_ORIGINS to production domains only
- ✅ Configure rate limits appropriately
- ✅ Use HTTPS in production (configure in reverse proxy/load balancer)
- ✅ Store `.env` file securely (not in git)
- ✅ Enable request logging for audit trail
- ✅ Set up error tracking (Sentry, LogRocket, etc.)
- ✅ Configure automated backups
- ✅ Implement DDoS protection (CloudFlare, etc.)
- ✅ Monitor API usage and rate limit violations
- ✅ Implement Web Application Firewall (WAF)

---

## Common Security Issues & Solutions

### Issue: Exposed JWT Secret
**Solution**: Rotate secret immediately
```env
# Old secret
JWT_SECRET=old-secret

# New secret
JWT_SECRET=new-secure-secret
```
Invalidate all existing tokens.

### Issue: Rate Limit Abuse
**Solution**: Monitor request patterns and adjust limits
```env
# Reduce limits temporarily
RATE_LIMIT_UPLOAD=5
RATE_LIMIT_QUERY=15
```

### Issue: Invalid File Uploads
**Solution**: Magic byte validation prevents this
- Validates file signature matches claimed type
- Rejects spoofed files automatically

### Issue: CORS Errors in Frontend
**Solution**: Ensure frontend origin is in CORS_ORIGINS
```env
CORS_ORIGINS=https://your-frontend-domain.com,https://www.your-frontend-domain.com
```

---

## Monitoring & Logging

### Log Important Events

- Authentication failures
- Rate limit violations
- Invalid input attempts
- File upload failures
- Query errors

### Example Log Entry

```
[2026-03-31T10:30:00] [INFO] RAG Query completed
[req_abc123] user: user@example.com | question_length: 42 | processing_time: 2.35s
```

### Error Logging

```
[2026-03-31T10:30:00] [ERROR] File upload failed
[req_xyz789] reason: Invalid file format | file: document.txt | size: 2.5MB
```

---

## References

- [OWASP API Security Top 10](https://owasp.org/www-project-api-security/)
- [JWT Best Practices](https://tools.ietf.org/html/rfc8725)
- [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/)
- [CORS Specification](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS)
