# Environment Variables Reference

This file documents all environment variables used for security configuration.

## Quick Setup

Copy this to `backend/.env` (create the file if it doesn't exist):

```bash
# Authentication
AUTH_ENABLED=true
JWT_SECRET_KEY=
API_KEY=
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# CORS
ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000
ALLOWED_METHODS=GET,POST,PUT,DELETE,OPTIONS
ALLOWED_HEADERS=Content-Type,Authorization

# Security
DEBUG=false
HTTPS_ENABLED=false
CSP_HEADER=default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'

# Rate Limiting
RATE_LIMIT_DEFAULT=100/hour
RATE_LIMIT_STORAGE=memory://

# File Upload
MAX_DATASET_FILE_SIZE=104857600
MAX_REQUEST_SIZE_BYTES=10485760

# Web Scraping
MAX_SCRAPING_URLS=10
```

## Variable Descriptions

### Authentication

- **AUTH_ENABLED** (default: `true`)
  - Enable/disable authentication
  - Set to `false` for development without auth

- **JWT_SECRET_KEY** (optional)
  - Secret key for JWT token signing
  - Auto-generated if not set (not recommended for production)

- **API_KEY** (optional)
  - API key for development authentication
  - Used with `/api/auth/login` endpoint

- **ACCESS_TOKEN_EXPIRE_MINUTES** (default: `1440`)
  - JWT token expiration time in minutes
  - Default: 24 hours

### CORS

- **ALLOWED_ORIGINS** (default: `http://localhost:5173,http://localhost:3000`)
  - Comma-separated list of allowed origins
  - Example: `https://app.example.com,https://admin.example.com`

- **ALLOWED_METHODS** (default: `GET,POST,PUT,DELETE,OPTIONS`)
  - Comma-separated list of allowed HTTP methods

- **ALLOWED_HEADERS** (default: `Content-Type,Authorization`)
  - Comma-separated list of allowed headers

### Security

- **DEBUG** (default: `false`)
  - Enable detailed error messages
  - Set to `true` only in development

- **HTTPS_ENABLED** (default: `false`)
  - Enable HTTPS (adds HSTS header)
  - Set to `true` when using HTTPS

- **CSP_HEADER** (default: basic CSP)
  - Content Security Policy header
  - Customize for your application needs

### Rate Limiting

- **RATE_LIMIT_DEFAULT** (default: `100/hour`)
  - Default rate limit per IP
  - Format: `number/period` (e.g., `10/minute`, `1000/day`)

- **RATE_LIMIT_STORAGE** (default: `memory://`)
  - Rate limit storage backend
  - Use `redis://localhost:6379` for production

### File Upload

- **MAX_DATASET_FILE_SIZE** (default: `104857600`)
  - Maximum dataset file size in bytes
  - Default: 100MB

- **MAX_REQUEST_SIZE_BYTES** (default: `10485760`)
  - Maximum request body size in bytes
  - Default: 10MB

### Web Scraping

- **MAX_SCRAPING_URLS** (default: `10`)
  - Maximum number of URLs per scraping request
  - Prevents abuse

## Production Recommendations

1. **Generate secure keys:**
   ```bash
   export JWT_SECRET_KEY=$(openssl rand -hex 32)
   export API_KEY=$(openssl rand -hex 32)
   ```

2. **Restrict CORS:**
   ```bash
   export ALLOWED_ORIGINS=https://yourdomain.com
   ```

3. **Enable HTTPS:**
   ```bash
   export HTTPS_ENABLED=true
   ```

4. **Use Redis for rate limiting:**
   ```bash
   export RATE_LIMIT_STORAGE=redis://localhost:6379
   ```

5. **Disable debug mode:**
   ```bash
   export DEBUG=false
   ```
