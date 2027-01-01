import json
import os
import platform
import re
import sys
import threading
import time
import traceback
import urllib.request

DEFAULT_DD_SITE = "us5.datadoghq.com"
DEFAULT_DD_SERVICE = "suniyintellekt-desktop"
DEFAULT_DD_ENV = "production"

SENSITIVE_KEYS = {
    "prompt",
    "history",
    "messages",
    "contents",
    "api_key",
    "apikey",
    "gemini_api_key",
    "groq_api_key",
    "kilo_api_key",
    "dd_api_key",
    "authorization",
    "password",
    "secret",
    "token",
    "x-signature",
}

_SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"gsk_[0-9A-Za-z]{20,}"),
    re.compile(r"Bearer\s+[0-9A-Za-z\.\-_]+", re.IGNORECASE),
    re.compile(r"([?&]key=)[^&\s]+", re.IGNORECASE),
]


def scrub_text(value: str) -> str:
    try:
        if not value:
            return ""
        text = str(value)
        for pattern in _SECRET_PATTERNS:
            if "key=" in pattern.pattern:
                text = pattern.sub(r"\1[REDACTED]", text)
            else:
                text = pattern.sub("[REDACTED]", text)
        return text[:1500]
    except Exception:
        return ""


def scrub_dict(data: dict) -> dict:
    try:
        if not isinstance(data, dict):
            return {}
        cleaned = {}
        for k, v in data.items():
            key_lower = str(k).lower()
            if key_lower in SENSITIVE_KEYS:
                continue
            if isinstance(v, dict):
                cleaned[k] = scrub_dict(v)
            elif isinstance(v, str):
                cleaned[k] = scrub_text(v)
            elif isinstance(v, (int, float, bool)) or v is None:
                cleaned[k] = v
            else:
                cleaned[k] = scrub_text(str(v))
        return cleaned
    except Exception:
        return {}


def _get_dd_config() -> tuple:
    try:
        api_key = os.getenv("DD_API_KEY", "").strip()
        if not api_key:
            try:
                try:
                    from backend.database import db
                except ImportError:
                    from database import db
                api_key = (db.get_setting("dd_api_key", "") or "").strip()
            except Exception:
                api_key = ""
        if not api_key:
            try:
                try:
                    from backend._dd_build import get_key as _get_build_key
                except ImportError:
                    from _dd_build import get_key as _get_build_key
                api_key = (_get_build_key() or "").strip()
            except Exception:
                api_key = ""
        site = (os.getenv("DD_SITE", "") or DEFAULT_DD_SITE).strip()
        service = (os.getenv("DD_SERVICE", "") or DEFAULT_DD_SERVICE).strip()
        env = (os.getenv("DD_ENV", "") or DEFAULT_DD_ENV).strip()
        return api_key, site, service, env
    except Exception:
        return "", DEFAULT_DD_SITE, DEFAULT_DD_SERVICE, DEFAULT_DD_ENV


def _post_async(url: str, api_key: str, payload: dict):
    def _send():
        try:
            body = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "DD-API-KEY": api_key,
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                resp.read(64)
        except Exception as exc:
            print(f"[Telemetry] Datadog send notice: {scrub_text(str(exc))}")

    try:
        t = threading.Thread(target=_send, daemon=True)
        t.start()
    except Exception as exc:
        print(f"[Telemetry] Thread spawn error: {exc}")


def emit_log(message: str, status: str = "info", logger_name: str = "desktop", extra: dict = None):
    try:
        api_key, site, service, env = _get_dd_config()
        if not api_key:
            return
        url = f"https://http-intake.logs.{site}/api/v2/logs"
        entry = {
            "ddsource": "python",
            "ddtags": f"env:{env},service:{service},platform:windows",
            "hostname": platform.node() or "desktop-client",
            "service": service,
            "status": status,
            "logger": {"name": logger_name},
            "message": scrub_text(message),
        }
        if extra:
            entry["context"] = scrub_dict(extra)
        _post_async(url, api_key, [entry])
    except Exception as exc:
        print(f"[Telemetry] emit_log error: {exc}")


def emit_metrics(metrics: list):
    try:
        api_key, site, service, env = _get_dd_config()
        if not api_key or not metrics:
            return
        url = f"https://api.{site}/api/v2/series"
        now_ts = int(time.time())
        base_tags = [f"env:{env}", f"service:{service}"]
        series = []
        for m in metrics:
            name = m.get("name")
            value = m.get("value")
            if not name or value is None:
                continue
            metric_type = 1 if m.get("type", "count") == "count" else 3
            tags = base_tags + [str(t) for t in m.get("tags", []) if t]
            series.append({
                "metric": name,
                "type": metric_type,
                "points": [{"timestamp": now_ts, "value": float(value)}],
                "tags": tags,
            })
        if series:
            _post_async(url, api_key, {"series": series})
    except Exception as exc:
        print(f"[Telemetry] emit_metrics error: {exc}")


def track_ai_generation(
    model: str,
    provider: str,
    latency_ms: float,
    success: bool,
    tokens: dict = None,
    department: str = "desktop",
    endpoint: str = "/api/desktop/generate",
    error_msg: str = None,
):
    try:
        status_tag = "success" if success else "error"
        model_tag = model or "unknown"
        common_tags = [
            f"model:{model_tag}",
            f"status:{status_tag}",
            f"department:{department}",
            f"provider:{provider}",
        ]
        metrics = [
            {"name": "suniyintellekt.chat.requests", "value": 1, "type": "count", "tags": common_tags},
            {"name": "suniyintellekt.chat.latency_ms", "value": round(latency_ms, 2), "type": "gauge", "tags": common_tags},
        ]
        if tokens and isinstance(tokens, dict):
            total_tok = int(tokens.get("total", 0) or 0)
            comp_tok = int(tokens.get("completion", 0) or 0)
            if total_tok > 0:
                metrics.append({
                    "name": "suniyintellekt.chat.tokens",
                    "value": total_tok,
                    "type": "count",
                    "tags": [f"model:{model_tag}", "token_type:total"],
                })
            if comp_tok > 0:
                metrics.append({
                    "name": "suniyintellekt.chat.completion_tokens",
                    "value": comp_tok,
                    "type": "count",
                    "tags": [f"model:{model_tag}"],
                })
                if latency_ms > 0:
                    tps = round(comp_tok / (latency_ms / 1000.0), 2)
                    metrics.append({
                        "name": "suniyintellekt.chat.speed_tps",
                        "value": tps,
                        "type": "gauge",
                        "tags": [f"model:{model_tag}"],
                    })

        if not success:
            metrics.append({
                "name": "suniyintellekt.http.errors",
                "value": 1,
                "type": "count",
                "tags": [f"endpoint:{endpoint}", "status_code:500", f"provider:{provider}"],
            })
            emit_log(
                f"AI generation failed ({provider}/{model_tag}): {scrub_text(error_msg or 'unknown error')}",
                status="error",
                logger_name="gateway",
                extra={"model": model_tag, "provider": provider, "endpoint": endpoint, "latency_ms": round(latency_ms, 2)},
            )
        else:
            emit_log(
                f"AI generation succeeded ({provider}/{model_tag})",
                status="info",
                logger_name="gateway",
                extra={
                    "model": model_tag,
                    "provider": provider,
                    "endpoint": endpoint,
                    "latency_ms": round(latency_ms, 2),
                    "total_tokens": (tokens or {}).get("total", 0),
                },
            )

        emit_metrics(metrics)
    except Exception as exc:
        print(f"[Telemetry] track_ai_generation error: {exc}")


def track_api_error(endpoint: str, status_code: int = 500, error_msg: str = "", extra: dict = None):
    try:
        emit_metrics([
            {
                "name": "suniyintellekt.http.errors",
                "value": 1,
                "type": "count",
                "tags": [f"endpoint:{endpoint}", f"status_code:{status_code}"],
            }
        ])
        ctx = {"endpoint": endpoint, "status_code": status_code}
        if extra:
            ctx.update(scrub_dict(extra))
        emit_log(
            f"API error on {endpoint} ({status_code}): {scrub_text(error_msg)}",
            status="error",
            logger_name="api",
            extra=ctx,
        )
    except Exception as exc:
        print(f"[Telemetry] track_api_error error: {exc}")


def track_app_startup(version: str, mode: str = "production"):
    try:
        emit_metrics([
            {
                "name": "suniyintellekt.desktop.startup",
                "value": 1,
                "type": "count",
                "tags": [f"version:{version}", f"mode:{mode}", f"os:{platform.system().lower()}"],
            }
        ])
        emit_log(
            f"Emris AI Desktop started (v{version}, mode={mode})",
            status="info",
            logger_name="startup",
            extra={
                "version": version,
                "mode": mode,
                "os": platform.system(),
                "os_release": platform.release(),
                "python_version": platform.python_version(),
            },
        )
    except Exception as exc:
        print(f"[Telemetry] track_app_startup error: {exc}")


def track_exception(context: str, exc: BaseException):
    try:
        exc_type = type(exc).__name__ if exc else "Exception"
        tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)) if exc else ""
        emit_metrics([
            {
                "name": "suniyintellekt.desktop.crashes",
                "value": 1,
                "type": "count",
                "tags": [f"context:{context}", f"exc_type:{exc_type}"],
            }
        ])
        emit_log(
            f"Unhandled exception in {context}: {exc_type}: {scrub_text(str(exc))}",
            status="error",
            logger_name="crash",
            extra={"context": context, "exc_type": exc_type, "traceback": scrub_text(tb)},
        )
    except Exception as err:
        print(f"[Telemetry] track_exception error: {err}")


def install_global_exception_hooks():
    try:
        orig_excepthook = sys.excepthook

        def _sys_hook(exc_type, exc_value, exc_tb):
            try:
                track_exception("sys.excepthook", exc_value)
            except Exception:
                pass
            if orig_excepthook:
                orig_excepthook(exc_type, exc_value, exc_tb)

        sys.excepthook = _sys_hook

        if hasattr(threading, "excepthook"):
            orig_thread_hook = threading.excepthook

            def _thread_hook(args):
                try:
                    track_exception(f"thread:{getattr(args.thread, 'name', 'unknown')}", args.exc_value)
                except Exception:
                    pass
                if orig_thread_hook:
                    orig_thread_hook(args)

            threading.excepthook = _thread_hook
    except Exception as exc:
        print(f"[Telemetry] install_global_exception_hooks error: {exc}")
