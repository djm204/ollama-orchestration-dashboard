# Troubleshooting Guide

## Docker Connection Issues

### Error: "Not supported URL scheme http+docker"

This error occurs when the Docker SDK detects an invalid Docker context or configuration. The orchestrator will attempt to work around this by:

1. Detecting the problematic configuration
2. Trying direct Unix socket connection (`unix:///var/run/docker.sock`)
3. Falling back to other connection methods
4. Allowing the application to start even if Docker is unavailable

**Solutions:**

1. **Check Docker Context:**
   ```bash
   docker context ls
   docker context use default
   ```

2. **Check Docker Config:**
   ```bash
   cat ~/.docker/config.json
   ```

3. **Reset Docker Context:**
   ```bash
   docker context reset
   ```

4. **Use Direct Socket (Recommended):**
   The orchestrator now prioritizes direct socket connections, which should work even with problematic contexts.

5. **Verify Docker is Running:**
   ```bash
   docker ps
   ```

### Application Starts but Container Operations Fail

If you see warnings about Docker being unavailable but the application starts:

- The API will be accessible
- Instance configurations can be created/edited
- Starting/stopping containers will show clear error messages
- Check the logs for specific connection errors

**To Fix:**
1. Ensure Docker daemon is running: `sudo systemctl status docker` (Linux) or check Docker Desktop (Mac/Windows)
2. Verify your user has Docker access: `docker ps` should work without sudo
3. Check Docker socket permissions: `ls -l /var/run/docker.sock`

### Port Conflicts

If you get port conflicts when starting instances:

- Choose a different port when creating the instance
- Check what's using the port: `lsof -i :11434` or `netstat -tulpn | grep 11434`
- Stop conflicting services or use a different port

### Container Creation Fails

**Common causes:**
- Ollama image not available: `docker pull ollama/ollama:latest`
- Insufficient resources (memory, disk)
- Docker daemon not running

**Check logs:**
```bash
docker logs ollama-<instance-name>
```

## General Issues

### Backend Won't Start

1. **Check Python version:** `python3 --version` (needs 3.10+)
2. **Check dependencies:** `pip list` in your virtual environment
3. **Check logs:** Look for specific error messages in the startup logs

### Frontend Won't Connect to Backend

1. **Check backend is running:** `curl http://localhost:8000/api/health`
2. **Check CORS settings:** Ensure frontend URL is in allowed origins
3. **Check proxy settings:** Vite proxy should forward `/api` to `http://localhost:8000`

### Instance Status Not Updating

- Status syncs every 5 seconds automatically
- If status seems stuck, check Docker directly: `docker ps -a | grep ollama`
- Restart the backend to force a fresh sync

## Getting Help

1. Check application logs for detailed error messages
2. Verify Docker is working: `docker ps`, `docker version`
3. Check the health endpoint: `curl http://localhost:8000/api/health`
4. Review instance configurations in `~/.ollama-orchestrator/instances.json`
