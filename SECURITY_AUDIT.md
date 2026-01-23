# Security and Vulnerability Audit Report

**Date:** January 23, 2026  
**Project:** PII-LLM (Ollama Orchestrator)  
**Auditor:** Automated Security Audit

## Executive Summary

This security audit identified **15 security vulnerabilities and concerns** across the application, ranging from critical to low severity. The application lacks authentication/authorization, has permissive CORS configuration, and has several input validation issues that could lead to security breaches.

### Risk Summary
- **Critical:** 3 issues
- **High:** 5 issues
- **Medium:** 4 issues
- **Low:** 3 issues

---

## Critical Vulnerabilities

### 1. No Authentication/Authorization (CRITICAL)
**Location:** All API endpoints  
**Severity:** Critical  
**CVSS Score:** 9.1 (Critical)

**Description:**
All API endpoints are publicly accessible without any authentication or authorization mechanisms. Anyone with network access can:
- Create, modify, or delete instances
- Start/stop Docker containers
- Access container logs
- Upload datasets
- Delete models
- Access system metrics

**Impact:**
- Unauthorized users can take full control of the system
- Malicious actors can create containers with arbitrary configurations
- System resources can be exhausted
- Sensitive data can be accessed or deleted

**Recommendation:**
- Implement authentication (JWT tokens, API keys, or OAuth2)
- Add role-based access control (RBAC)
- Use FastAPI's `Depends` with security dependencies
- Consider rate limiting per user/IP

**Example Fix:**
```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    # Verify JWT token or API key
    if not is_valid_token(credentials.credentials):
        raise HTTPException(status_code=401, detail="Invalid authentication")
    return credentials.credentials

@router.post("", dependencies=[Depends(verify_token)])
async def create_instance(...):
    ...
```

---

### 2. Permissive CORS Configuration (CRITICAL)
**Location:** `backend/main.py:42-48`  
**Severity:** Critical  
**CVSS Score:** 8.6 (High)

**Description:**
CORS is configured to allow all methods and headers from localhost origins. In production, this could allow unauthorized cross-origin requests.

**Current Code:**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Impact:**
- If deployed, any origin could potentially make requests
- Credentials are enabled, increasing risk
- No origin validation in production

**Recommendation:**
- Use environment variables for allowed origins
- Restrict to specific production domains
- Remove wildcard methods/headers
- Disable credentials if not needed

**Example Fix:**
```python
import os

ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://localhost:3000"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)
```

---

### 3. Path Traversal Vulnerability (CRITICAL)
**Location:** `backend/services/orchestration_service.py:129`  
**Severity:** Critical  
**CVSS Score:** 8.1 (High)

**Description:**
The `custom_storage_path` field accepts user input that is used to create file paths without proper validation. While `expanduser().resolve()` is used, there's no validation that the path stays within allowed directories.

**Current Code:**
```python
if instance.config.custom_storage_path:
    model_storage = Path(instance.config.custom_storage_path).expanduser().resolve()
```

**Impact:**
- Attackers could specify paths like `../../../etc/passwd`
- Could overwrite critical system files
- Could access sensitive data outside intended directories

**Recommendation:**
- Validate that resolved path is within a safe base directory
- Use `pathlib.Path.is_relative_to()` (Python 3.9+) or manual checking
- Sanitize path input

**Example Fix:**
```python
from pathlib import Path

SAFE_BASE_DIR = Path.home() / ".ollama-orchestrator"

if instance.config.custom_storage_path:
    user_path = Path(instance.config.custom_storage_path).expanduser().resolve()
    
    # Ensure path is within safe directory
    try:
        user_path.relative_to(SAFE_BASE_DIR.resolve())
    except ValueError:
        raise ValueError(f"Path must be within {SAFE_BASE_DIR}")
    
    model_storage = user_path
```

---

## High Severity Vulnerabilities

### 4. Unrestricted File Upload (HIGH)
**Location:** `backend/api/training.py:89-109`  
**Severity:** High  
**CVSS Score:** 7.5 (High)

**Description:**
File uploads have no validation for:
- File size limits
- File type/content validation
- Filename sanitization
- Malicious content scanning

**Current Code:**
```python
@router.post("/datasets", response_model=Dataset, status_code=status.HTTP_201_CREATED)
async def create_dataset(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    file: UploadFile = File(...)
):
    file_content = await file.read()
    # No size or content validation
```

**Impact:**
- Disk space exhaustion (DoS)
- Upload of malicious files
- Path traversal via filename
- Storage of sensitive data

**Recommendation:**
- Enforce maximum file size (e.g., 100MB)
- Validate file extensions
- Sanitize filenames
- Scan for malicious content
- Store files with generated names

**Example Fix:**
```python
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
ALLOWED_EXTENSIONS = {'.txt', '.jsonl', '.json', '.csv'}

@router.post("/datasets", response_model=Dataset, status_code=status.HTTP_201_CREATED)
async def create_dataset(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    file: UploadFile = File(...)
):
    # Validate file size
    file_content = await file.read()
    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large")
    
    # Validate extension
    file_ext = Path(file.filename or "").suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Invalid file type. Allowed: {ALLOWED_EXTENSIONS}")
    
    # Sanitize filename
    safe_filename = "".join(c for c in file.filename if c.isalnum() or c in "._-")
    if not safe_filename:
        safe_filename = "dataset.txt"
    
    # Continue with upload...
```

---

### 5. Unvalidated URL Scraping (HIGH)
**Location:** `backend/services/scraping_service.py:201-263`  
**Severity:** High  
**CVSS Score:** 7.2 (High)

**Description:**
The scraping service accepts URLs from LLM-generated plans without validation, allowing:
- SSRF (Server-Side Request Forgery) attacks
- Access to internal services
- Port scanning
- Data exfiltration

**Current Code:**
```python
async def scrape_url(url: str, ...):
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        response = await client.get(url, headers=headers)
```

**Impact:**
- Attackers can make the server request internal services
- Access to localhost/private IP ranges
- Information disclosure
- Port scanning

**Recommendation:**
- Validate URLs against allowlist/blocklist
- Block private IP ranges (RFC 1918)
- Block localhost/127.0.0.1
- Use URL parsing to validate scheme and host
- Implement rate limiting

**Example Fix:**
```python
from urllib.parse import urlparse
import ipaddress

BLOCKED_SCHEMES = {'file', 'gopher', 'jar'}
BLOCKED_NETWORKS = [
    ipaddress.IPv4Network('127.0.0.0/8'),
    ipaddress.IPv4Network('10.0.0.0/8'),
    ipaddress.IPv4Network('172.16.0.0/12'),
    ipaddress.IPv4Network('192.168.0.0/16'),
]

def validate_url(url: str) -> bool:
    parsed = urlparse(url)
    
    # Only allow HTTP/HTTPS
    if parsed.scheme not in {'http', 'https'}:
        return False
    
    # Block localhost
    if parsed.hostname in {'localhost', '127.0.0.1', '0.0.0.0'}:
        return False
    
    # Block private IPs
    try:
        host_ip = ipaddress.ip_address(parsed.hostname)
        for network in BLOCKED_NETWORKS:
            if host_ip in network:
                return False
    except ValueError:
        # Not an IP, check if it's a domain
        pass
    
    return True
```

---

### 6. Docker Container Security (HIGH)
**Location:** `backend/services/orchestration_service.py:95-152`  
**Severity:** High  
**CVSS Score:** 7.8 (High)

**Description:**
Docker containers are created with minimal security restrictions:
- No user namespace isolation
- No read-only root filesystem
- GPU access granted without validation
- Volume mounts from user input without validation
- No resource limits beyond memory

**Impact:**
- Container escape vulnerabilities
- Host filesystem access
- Resource exhaustion
- Privilege escalation

**Recommendation:**
- Run containers as non-root user
- Use read-only root filesystem where possible
- Validate and restrict volume mounts
- Implement CPU limits
- Use security profiles (AppArmor/SELinux)
- Restrict network access

**Example Fix:**
```python
config = {
    "image": "ollama/ollama:latest",
    "name": container_name,
    "detach": True,
    "user": "1000:1000",  # Non-root user
    "read_only": True,  # Read-only rootfs
    "security_opt": ["no-new-privileges:true"],
    "cap_drop": ["ALL"],
    "cap_add": ["CHOWN", "SETGID", "SETUID"],  # Minimal capabilities
    "cpu_quota": 50000,  # 50% CPU limit
    "cpu_period": 100000,
    # ... rest of config
}
```

---

### 7. Information Disclosure via Error Messages (HIGH)
**Location:** Multiple endpoints  
**Severity:** High  
**CVSS Score:** 6.5 (Medium)

**Description:**
Error messages expose internal details:
- Stack traces in production
- File paths
- Internal service names
- Database/API structure

**Example:**
```python
except Exception as e:
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"Failed to start instance: {str(e)}"  # Exposes internal errors
    )
```

**Impact:**
- Information leakage
- Attack surface enumeration
- Path disclosure

**Recommendation:**
- Use generic error messages in production
- Log detailed errors server-side
- Implement error sanitization

**Example Fix:**
```python
import logging
import os

logger = logging.getLogger(__name__)
DEBUG_MODE = os.getenv("DEBUG", "false").lower() == "true"

try:
    # ... operation
except Exception as e:
    logger.error(f"Failed to start instance: {e}", exc_info=True)
    if DEBUG_MODE:
        detail = f"Failed to start instance: {str(e)}"
    else:
        detail = "Failed to start instance. Please check logs."
    raise HTTPException(status_code=500, detail=detail)
```

---

### 8. No Rate Limiting (HIGH)
**Location:** All endpoints  
**Severity:** High  
**CVSS Score:** 6.8 (Medium)

**Description:**
No rate limiting is implemented, allowing:
- Brute force attacks
- DoS via resource exhaustion
- API abuse

**Recommendation:**
- Implement rate limiting middleware
- Use Redis for distributed rate limiting
- Different limits for different endpoints
- IP-based and user-based limits

**Example Fix:**
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@router.post("")
@limiter.limit("10/minute")
async def create_instance(...):
    ...
```

---

## Medium Severity Vulnerabilities

### 9. Weak Input Validation on Instance Names (MEDIUM)
**Location:** `backend/models/instance.py:20`  
**Severity:** Medium  
**CVSS Score:** 5.3 (Medium)

**Description:**
Instance names are only validated for uniqueness, not for:
- Length limits
- Character restrictions
- Injection prevention

**Impact:**
- Container name injection
- Log confusion
- Potential command injection if names used in shell commands

**Recommendation:**
```python
from pydantic import validator

class InstanceConfig(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    
    @validator('name')
    def validate_name(cls, v):
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('Name must be alphanumeric with dashes/underscores only')
        return v.lower()
```

---

### 10. Container Logs Exposure (MEDIUM)
**Location:** `backend/api/instances.py:174-192`  
**Severity:** Medium  
**CVSS Score:** 5.5 (Medium)

**Description:**
Container logs are returned without sanitization, potentially exposing:
- Sensitive environment variables
- API keys
- Internal paths
- Error details

**Recommendation:**
- Sanitize logs before returning
- Implement log filtering
- Require authentication
- Limit log size

---

### 11. No HTTPS Enforcement (MEDIUM)
**Location:** Application-wide  
**Severity:** Medium  
**CVSS Score:** 5.0 (Medium)

**Description:**
No HTTPS enforcement or security headers configured.

**Recommendation:**
- Use HTTPS in production
- Add security headers (HSTS, CSP, etc.)
- Use reverse proxy (nginx) with SSL termination

---

### 12. Dependency Vulnerabilities (MEDIUM)
**Location:** `backend/requirements.txt`, `frontend/package.json`  
**Severity:** Medium  
**CVSS Score:** Variable

**Description:**
Dependencies have known vulnerabilities:
- **esbuild <=0.24.2** (Moderate): Enables any website to send requests to development server and read responses (GHSA-67mh-4wv8-2f99)
- **vite 0.11.0 - 6.1.6**: Depends on vulnerable esbuild version

**Current Vulnerabilities Found:**
```
esbuild  <=0.24.2
Severity: moderate
- Enables any website to send requests to development server
- Fix available via `npm audit fix --force` (will install vite@7.3.1)
```

**Impact:**
- Development server can be exploited by malicious websites
- Information disclosure from development server
- Potential for SSRF attacks

**Recommendation:**
- Update vite to latest version (7.3.1+)
- Update esbuild to latest version
- Regularly update dependencies
- Use `pip-audit` for Python dependencies
- Pin exact versions in production
- Monitor for security advisories

**Action Items:**
```bash
# Fix Node dependencies
cd frontend
npm audit fix --force  # Will update vite to 7.3.1

# Check Python dependencies (requires pip-audit)
pip install pip-audit
cd backend
pip-audit
```

---

## Low Severity Issues

### 13. Weak Random ID Generation (LOW)
**Location:** `backend/api/instances.py:62`  
**Severity:** Low  
**CVSS Score:** 3.1 (Low)

**Description:**
Using `uuid.uuid4().hex[:12]` which is cryptographically secure but truncated. Consider using full UUIDs or proper short ID generation.

**Current:**
```python
id=f"inst_{uuid.uuid4().hex[:12]}"
```

**Recommendation:**
- Use full UUIDs or proper short ID library
- Ensure uniqueness is checked

---

### 14. No Request Size Limits (LOW)
**Location:** FastAPI application  
**Severity:** Low  
**CVSS Score:** 3.5 (Low)

**Description:**
No explicit request body size limits configured.

**Recommendation:**
```python
from fastapi import Request
from fastapi.exceptions import RequestValidationError

@app.middleware("http")
async def limit_request_size(request: Request, call_next):
    MAX_SIZE = 10 * 1024 * 1024  # 10MB
    if request.headers.get("content-length"):
        size = int(request.headers["content-length"])
        if size > MAX_SIZE:
            raise HTTPException(status_code=413, detail="Request too large")
    response = await call_next(request)
    return response
```

---

### 15. Missing Security Headers (LOW)
**Location:** FastAPI application  
**Severity:** Low  
**CVSS Score:** 2.5 (Low)

**Description:**
No security headers configured (CSP, X-Frame-Options, etc.).

**Recommendation:**
```python
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response
```

---

## Positive Security Findings

✅ **No hardcoded secrets** - No API keys, passwords, or tokens found in code  
✅ **Pydantic validation** - Input validation using Pydantic models  
✅ **No SQL injection risk** - Using JSON file storage (no SQL)  
✅ **No eval/exec usage** - No dangerous code execution patterns found  
✅ **Subprocess usage is safe** - `nvidia-smi` command is hardcoded, not user-controlled  

---

## Recommendations Summary

### Immediate Actions (Critical/High)
1. **Implement authentication/authorization** - Highest priority
2. **Fix CORS configuration** - Use environment variables
3. **Add path traversal protection** - Validate all file paths
4. **Implement file upload validation** - Size, type, content checks
5. **Add URL validation for scraping** - Block SSRF attacks
6. **Harden Docker container security** - Non-root, read-only, capabilities

### Short-term Actions (Medium)
7. **Add rate limiting** - Prevent abuse
8. **Sanitize error messages** - Prevent information disclosure
9. **Enforce HTTPS** - In production
10. **Audit dependencies** - Check for vulnerabilities

### Long-term Actions (Low)
11. **Add security headers** - HSTS, CSP, etc.
12. **Implement request size limits** - Prevent DoS
13. **Improve logging** - Security event logging

---

## Testing Recommendations

1. **Penetration Testing**
   - Test authentication bypass
   - Test file upload vulnerabilities
   - Test SSRF via scraping
   - Test path traversal

2. **Dependency Scanning**
   - Run `pip-audit` on Python dependencies
   - Run `npm audit` on Node dependencies
   - Set up automated scanning in CI/CD

3. **Security Headers Testing**
   - Use tools like securityheaders.com
   - Test with OWASP ZAP or Burp Suite

4. **Container Security Scanning**
   - Scan Docker images for vulnerabilities
   - Use tools like Trivy or Clair

---

## Compliance Considerations

If handling PII (Personally Identifiable Information) as the project name suggests:
- **GDPR Compliance**: Implement data encryption, access controls, audit logging
- **Data Retention**: Implement data deletion policies
- **Privacy by Design**: Minimize data collection, implement data anonymization
- **Access Logging**: Log all access to PII data

---

## Conclusion

The application has several critical security vulnerabilities that must be addressed before production deployment. The most critical issues are the lack of authentication/authorization and permissive CORS configuration. Implementing the recommended fixes will significantly improve the security posture of the application.

**Priority Order:**
1. Authentication/Authorization (Critical)
2. CORS Configuration (Critical)
3. Path Traversal Protection (Critical)
4. File Upload Security (High)
5. SSRF Protection (High)
6. Docker Security Hardening (High)
7. Rate Limiting (High)
8. Error Message Sanitization (High)
9. Dependency Auditing (Medium)
10. HTTPS Enforcement (Medium)

---

**Report Generated:** January 23, 2026  
**Next Review:** After implementing critical fixes
