"""
Web Scraping Service
Uses natural language instructions to scrape public data and create datasets
"""
import json
import asyncio
import logging
import os
from typing import Dict, List, Optional, Any
from pathlib import Path
from datetime import datetime
import uuid
import re
import ipaddress

import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

from services.ollama_service import OllamaService
from services.training_service import TrainingService
from models.instance import Instance

logger = logging.getLogger(__name__)

# Security: Blocked URL schemes and networks for SSRF protection
BLOCKED_SCHEMES = {'file', 'gopher', 'jar', 'ftp', 'data'}
BLOCKED_NETWORKS = [
    ipaddress.IPv4Network('127.0.0.0/8'),      # localhost
    ipaddress.IPv4Network('10.0.0.0/8'),         # private
    ipaddress.IPv4Network('172.16.0.0/12'),      # private
    ipaddress.IPv4Network('192.168.0.0/16'),    # private
    ipaddress.IPv4Network('169.254.0.0/16'),    # link-local
    ipaddress.IPv4Network('0.0.0.0/8'),        # invalid
]
BLOCKED_HOSTNAMES = {'localhost', '127.0.0.1', '0.0.0.0', '::1'}


def validate_url(url: str) -> bool:
    """
    Validate URL to prevent SSRF attacks
    Returns True if URL is safe, False otherwise
    """
    try:
        parsed = urlparse(url)
        
        # Only allow HTTP/HTTPS
        if parsed.scheme.lower() not in {'http', 'https'}:
            logger.warning(f"Blocked URL with scheme: {parsed.scheme}")
            return False
        
        # Block localhost hostnames
        hostname = parsed.hostname
        if not hostname:
            return False
        
        hostname_lower = hostname.lower()
        if hostname_lower in BLOCKED_HOSTNAMES:
            logger.warning(f"Blocked localhost hostname: {hostname}")
            return False
        
        # Check if hostname is an IP address
        try:
            host_ip = ipaddress.ip_address(hostname)
            
            # Block private/internal IP ranges
            for network in BLOCKED_NETWORKS:
                if host_ip in network:
                    logger.warning(f"Blocked private IP: {host_ip}")
                    return False
        except ValueError:
            # Not an IP address, check if it's a valid domain
            # Allow public domains
            pass
        
        # Block URLs with credentials
        if parsed.username or parsed.password:
            logger.warning("Blocked URL with credentials")
            return False
        
        return True
    except Exception as e:
        logger.error(f"Error validating URL {url}: {e}")
        return False


class ScrapingService:
    """Service for web scraping with natural language instructions"""
    
    @classmethod
    async def interpret_scraping_instructions(
        cls,
        instance: Instance,
        instructions: str,
        model_name: str = "llama3.2"
    ) -> Dict[str, Any]:
        """
        Use LLM to interpret natural language scraping instructions
        Returns a structured scraping plan
        """
        instance_url = OllamaService.get_instance_url(instance.config.port)
        
        # First, verify the instance is accessible
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Try to hit the base API endpoint to verify Ollama is running
                health_response = await client.get(f"{instance_url}/api/tags")
                health_response.raise_for_status()
        except httpx.HTTPError as e:
            raise RuntimeError(
                f"Cannot connect to Ollama instance at {instance_url}. "
                f"Make sure the instance is running (status should be 'running'). "
                f"Error: {str(e)}"
            )
        
        # Verify model exists and get exact model name
        try:
            models = await OllamaService.list_models(instance_url)
            model_names = [m.get("name", "") for m in models]
            
            # Try to find matching model (handle variations like llama3, llama3:latest, llama3.2, etc.)
            matched_model = None
            for name in model_names:
                # Check if model_name matches or is a prefix
                if model_name == name or name.startswith(model_name + ":") or name.startswith(model_name + "."):
                    matched_model = name
                    break
                # Also check reverse (if user entered "llama3" but model is "llama3.2")
                if name.startswith(model_name.split(":")[0]) or model_name.startswith(name.split(":")[0]):
                    matched_model = name
                    break
            
            if not matched_model:
                if not model_names:
                    raise RuntimeError(
                        f"No models found in the Ollama instance. "
                        f"Please go to the 'Models' tab, select this instance, and pull a model (e.g., 'llama3.2' or 'llama3') first. "
                        f"Then try the scraping again."
                    )
                available = ', '.join(model_names[:5])
                raise RuntimeError(
                    f"Model '{model_name}' not found in instance. Available models: {available}. "
                    f"Please pull the model '{model_name}' from the Models tab, or use one of the available models."
                )
            
            # Use the exact model name found
            model_name = matched_model
            logger.info(f"Using model: {model_name}")
            
        except RuntimeError:
            raise  # Re-raise our custom errors
        except Exception as e:
            logger.warning(f"Could not verify model existence: {e}. Proceeding with provided model name...")
        
        prompt = f"""You are a web scraping assistant. Analyze the following natural language instructions and create a structured scraping plan.

Instructions: {instructions}

Respond with a JSON object containing:
{{
  "urls": ["list of URLs to scrape"],
  "target_elements": {{
    "type": "css_selector or xpath or text_pattern",
    "selectors": ["list of selectors to extract data"],
    "fields": ["field1", "field2", ...]
  }},
  "data_format": "jsonl or json or csv",
  "extraction_rules": {{
    "field1": "description of what to extract for field1",
    "field2": "description of what to extract for field2"
  }},
  "filters": {{
    "include": ["keywords or patterns to include"],
    "exclude": ["keywords or patterns to exclude"]
  }},
  "max_items": number,
  "pagination": {{
    "enabled": true/false,
    "pattern": "URL pattern for pagination"
  }}
}}

Be specific and practical. If URLs are not provided, suggest common sources for the requested data type.
Only respond with valid JSON, no additional text."""

        try:
            # Use Ollama to generate the scraping plan
            # Try /api/chat first (newer API), fallback to /api/generate
            async with httpx.AsyncClient(timeout=120.0) as client:
                # Try chat endpoint first (preferred for newer Ollama versions)
                try:
                    response = await client.post(
                        f"{instance_url}/api/chat",
                        json={
                            "model": model_name,
                            "messages": [
                                {
                                    "role": "system",
                                    "content": "You are a web scraping assistant. Analyze natural language instructions and create structured scraping plans. Always respond with valid JSON only."
                                },
                                {
                                    "role": "user",
                                    "content": prompt
                                }
                            ],
                            "stream": False,
                            "options": {
                                "temperature": 0.3,
                                "num_predict": 2000
                            }
                        }
                    )
                    response.raise_for_status()
                    result = response.json()
                    response_text = result.get("message", {}).get("content", "")
                except httpx.HTTPStatusError as e:
                    if e.response.status_code == 404:
                        # Fallback to /api/generate endpoint (older Ollama versions)
                        logger.info(f"Chat endpoint not found, trying /api/generate")
                        response = await client.post(
                            f"{instance_url}/api/generate",
                            json={
                                "model": model_name,
                                "prompt": prompt,
                                "stream": False,
                                "options": {
                                    "temperature": 0.3,
                                    "num_predict": 2000
                                }
                            }
                        )
                        response.raise_for_status()
                        result = response.json()
                        response_text = result.get("response", "")
                    else:
                        raise
                
                if not response_text:
                    raise ValueError("Empty response from Ollama API")
                
                # Extract JSON from response
                json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if json_match:
                    plan = json.loads(json_match.group())
                else:
                    # Fallback: try to parse the entire response
                    plan = json.loads(response_text)
                
                return plan
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error from Ollama API: {e.response.status_code} - {e.response.text}")
            if e.response.status_code == 404:
                raise RuntimeError(f"Ollama API endpoint not found. Make sure Ollama is running and the model '{model_name}' is available. Try pulling the model first from the Models tab.")
            raise RuntimeError(f"Failed to communicate with Ollama: {str(e)}")
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {response_text[:200] if 'response_text' in locals() else 'No response'}")
            raise RuntimeError(f"Failed to parse scraping plan from AI response. The model may not have returned valid JSON.")
        except Exception as e:
            logger.error(f"Failed to interpret scraping instructions: {e}")
            raise RuntimeError(f"Failed to interpret instructions: {str(e)}")
    
    @classmethod
    async def scrape_url(
        cls,
        url: str,
        selectors: List[str],
        fields: List[str],
        filters: Optional[Dict] = None,
        max_items: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Scrape data from a single URL with SSRF protection
        """
        # Security: Validate URL to prevent SSRF
        if not validate_url(url):
            logger.error(f"Blocked potentially dangerous URL: {url}")
            raise ValueError(f"URL is not allowed for security reasons: {url}")
        
        try:
            # Security: Limit redirects and timeout
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(30.0, connect=10.0),
                follow_redirects=True,
                max_redirects=5  # Limit redirects
            ) as client:
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'html.parser')
                results = []
                
                # Extract data using CSS selectors
                for selector in selectors:
                    elements = soup.select(selector)
                    
                    for element in elements:
                        if max_items and len(results) >= max_items:
                            break
                        
                        item = {}
                        for field in fields:
                            # Try to extract field data from the element
                            if field == "text":
                                item[field] = element.get_text(strip=True)
                            elif field == "href":
                                item[field] = element.get("href", "")
                            elif field == "title":
                                item[field] = element.get("title", "") or element.get_text(strip=True)
                            else:
                                # Try as attribute or nested selector
                                attr_value = element.get(field, "")
                                if not attr_value:
                                    nested = element.select_one(field)
                                    if nested:
                                        item[field] = nested.get_text(strip=True)
                                else:
                                    item[field] = attr_value
                        
                        # Apply filters
                        if filters:
                            if cls._should_include(item, filters):
                                results.append(item)
                        else:
                            results.append(item)
                    
                    if max_items and len(results) >= max_items:
                        break
                
                return results
        except Exception as e:
            logger.error(f"Failed to scrape URL {url}: {e}")
            return []
    
    @classmethod
    def _should_include(cls, item: Dict, filters: Dict) -> bool:
        """Check if item should be included based on filters"""
        text = json.dumps(item).lower()
        
        # Check include filters
        if "include" in filters:
            include_keywords = [kw.lower() for kw in filters["include"]]
            if not any(kw in text for kw in include_keywords):
                return False
        
        # Check exclude filters
        if "exclude" in filters:
            exclude_keywords = [kw.lower() for kw in filters["exclude"]]
            if any(kw in text for kw in exclude_keywords):
                return False
        
        return True
    
    @classmethod
    async def create_dataset_from_scraping(
        cls,
        instance: Instance,
        instructions: str,
        dataset_name: str,
        model_name: str = "llama3.2",
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Main method: interpret instructions, scrape data, and create dataset
        """
        try:
            # Step 1: Interpret instructions
            logger.info(f"Interpreting scraping instructions: {instructions[:100]}...")
            plan = await cls.interpret_scraping_instructions(instance, instructions, model_name)
            
            logger.info(f"Scraping plan: {json.dumps(plan, indent=2)}")
            
            # Step 2: Scrape data from URLs
            all_data = []
            urls = plan.get("urls", [])
            selectors = plan.get("target_elements", {}).get("selectors", [])
            fields = plan.get("target_elements", {}).get("fields", ["text"])
            filters = plan.get("filters")
            max_items = plan.get("max_items", 100)
            
            if not urls:
                raise ValueError("No URLs found in scraping plan. Please provide specific URLs in your instructions.")
            
            # Security: Limit number of URLs to prevent abuse
            MAX_URLS = int(os.getenv("MAX_SCRAPING_URLS", "10"))
            urls_to_scrape = urls[:MAX_URLS]
            
            if len(urls) > MAX_URLS:
                logger.warning(f"Limited scraping to {MAX_URLS} URLs (requested {len(urls)})")
            
            for url in urls_to_scrape:
                # Security: Validate URL before scraping
                if not validate_url(url):
                    logger.warning(f"Skipping blocked URL: {url}")
                    continue
                
                logger.info(f"Scraping URL: {url}")
                try:
                    data = await cls.scrape_url(url, selectors, fields, filters, max_items)
                    all_data.extend(data)
                except ValueError as e:
                    # URL validation failed
                    logger.warning(f"Skipping URL due to security check: {e}")
                    continue
                
                # Limit total items
                if len(all_data) >= max_items:
                    all_data = all_data[:max_items]
                    break
            
            if not all_data:
                raise ValueError("No data was scraped. Please check your selectors and URLs.")
            
            # Step 3: Format data
            data_format = plan.get("data_format", "jsonl")
            formatted_data = cls._format_data(all_data, data_format)
            
            # Step 4: Create dataset
            filename = f"{dataset_name}.{data_format}"
            dataset = await TrainingService.create_dataset(
                name=dataset_name,
                filename=filename,
                file_content=formatted_data.encode('utf-8'),
                description=description or f"Dataset created from scraping: {instructions[:100]}"
            )
            
            return {
                "dataset": dataset,
                "plan": plan,
                "items_scraped": len(all_data),
                "urls_scraped": len(urls)
            }
            
        except Exception as e:
            logger.error(f"Failed to create dataset from scraping: {e}")
            raise RuntimeError(f"Scraping failed: {str(e)}")
    
    @classmethod
    def _format_data(cls, data: List[Dict], format_type: str) -> str:
        """Format scraped data into requested format"""
        if format_type == "jsonl":
            return "\n".join(json.dumps(item, ensure_ascii=False) for item in data)
        elif format_type == "json":
            return json.dumps(data, indent=2, ensure_ascii=False)
        elif format_type == "csv":
            if not data:
                return ""
            # Simple CSV conversion
            headers = list(data[0].keys())
            rows = [",".join(str(item.get(h, "")) for h in headers) for item in data]
            return ",".join(headers) + "\n" + "\n".join(rows)
        else:
            # Default to JSONL
            return "\n".join(json.dumps(item, ensure_ascii=False) for item in data)
