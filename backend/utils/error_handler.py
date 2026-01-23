"""
Error handling utilities for security
"""
import os
import logging
from fastapi import HTTPException, status
from typing import Any

logger = logging.getLogger(__name__)

# Debug mode - set to False in production
DEBUG_MODE = os.getenv("DEBUG", "false").lower() == "true"


def sanitize_error(error: Exception, default_message: str = "An error occurred") -> str:
    """
    Sanitize error messages to prevent information disclosure
    Returns generic message in production, detailed in debug mode
    """
    if DEBUG_MODE:
        return str(error)
    else:
        # Log detailed error for debugging
        logger.error(f"Error occurred: {error}", exc_info=True)
        return default_message


def create_safe_http_exception(
    status_code: int,
    detail: str,
    debug_detail: str = None,
    log_error: Exception = None
) -> HTTPException:
    """
    Create HTTPException with sanitized error message
    """
    if log_error:
        logger.error(f"HTTP {status_code}: {log_error}", exc_info=True)
    
    if DEBUG_MODE and debug_detail:
        detail = debug_detail
    
    return HTTPException(status_code=status_code, detail=detail)
