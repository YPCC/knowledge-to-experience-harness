#!/usr/bin/env python3
"""
Provider-agnostic LLM client for the Knowledge-to-Experience Harness.

Attempts live calls when credentials and SDKs are present.
Falls back gracefully so the agent loop never breaks.
"""

from typing import Optional, Dict, Any
import os
import json


def call_llm(prompt: str, provider_info: Optional[Dict[str, Any]] = None, max_tokens: int = 512) -> Optional[str]:
    """
    Best-effort LLM call. Returns text or None.
    Supports: grok (OpenAI-compatible), openai, gemini/vertex (google-genai), claude, bedrock.
    """
    info = provider_info or {}
    provider = info.get("provider", "none")
    model = info.get("model")

    if provider in ("grok", "openai"):
        return _openai_compatible(prompt, provider, model, max_tokens)
    if provider in ("gemini", "vertex"):
        return _gemini(prompt, model, max_tokens)
    if provider == "claude":
        return _anthropic(prompt, model, max_tokens)
    if provider == "bedrock":
        return _bedrock(prompt, model, max_tokens)
    return None


def _openai_compatible(prompt: str, provider: str, model: Optional[str], max_tokens: int) -> Optional[str]:
    try:
        from openai import OpenAI
    except ImportError:
        return None
    if provider == "grok":
        key = os.environ.get("XAI_API_KEY")
        base = "https://api.x.ai/v1"
        model = model or "grok-4"
    else:
        key = os.environ.get("OPENAI_API_KEY")
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
        model = model or "gpt-4o"
    if not key:
        return None
    try:
        client = OpenAI(api_key=key, base_url=base)
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.3,
        )
        return resp.choices[0].message.content
    except Exception:
        return None


def _gemini(prompt: str, model: Optional[str], max_tokens: int) -> Optional[str]:
    try:
        from google import genai
    except ImportError:
        return None
    try:
        client = genai.Client()
        resp = client.models.generate_content(
            model=model or "gemini-2.5-flash",
            contents=prompt,
        )
        return getattr(resp, "text", None) or str(resp)
    except Exception:
        return None


def _anthropic(prompt: str, model: Optional[str], max_tokens: int) -> Optional[str]:
    try:
        import anthropic
    except ImportError:
        return None
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    try:
        client = anthropic.Anthropic(api_key=key)
        msg = client.messages.create(
            model=model or "claude-3-5-sonnet-20241022",
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text if msg.content else None
    except Exception:
        return None


def _bedrock(prompt: str, model: Optional[str], max_tokens: int) -> Optional[str]:
    try:
        import boto3
    except ImportError:
        return None
    region = os.environ.get("AWS_DEFAULT_REGION") or os.environ.get("AWS_REGION") or "us-east-1"
    model_id = model or os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0")
    try:
        client = boto3.client("bedrock-runtime", region_name=region)
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        })
        resp = client.invoke_model(modelId=model_id, body=body)
        payload = json.loads(resp["body"].read())
        content = payload.get("content") or []
        return content[0].get("text") if content else None
    except Exception:
        return None
