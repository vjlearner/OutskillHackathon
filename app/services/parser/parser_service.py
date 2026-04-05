from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime


@dataclass
class ParsedEvent:
    line_no: int
    timestamp: str
    service: str
    environment: str
    host: str
    container: str
    message: str
    trace_id: str | None
    correlation_id: str | None
    source_type: str = "plain"
    status_code: int | None = None
    level: str | None = None
    path: str | None = None
    method: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


ISO_TS_PATTERN = re.compile(r"(?P<ts>\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?)")
BRACKET_TS_PATTERN = re.compile(r"\[(?P<ts>\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?)\]")
KEYVAL_PATTERN = re.compile(r"(service|env|host|container|trace_id|correlation_id|level|method|path)=([^\s]+)")
NGINX_PATTERN = re.compile(
    r'(?P<host>\S+)\s+-\s+-\s+\[(?P<dt>[^\]]+)\]\s+"(?P<method>[A-Z]+)\s+(?P<path>[^\s]+)[^"]*"\s+(?P<status>\d{3})'
)
LEVEL_PATTERN = re.compile(r"\b(INFO|WARN|WARNING|ERROR|DEBUG|CRITICAL|FATAL)\b", re.IGNORECASE)
SERVICE_HINT_PATTERN = re.compile(r"\b([a-z0-9_-]+(?:service|api|worker|gateway|proxy))\b", re.IGNORECASE)
TRACE_PATTERNS = [
    re.compile(r"trace_id=([^\s]+)"),
    re.compile(r'"trace[_-]?id"\s*:\s*"([^"]+)"', re.IGNORECASE),
    re.compile(r"trace[_-]?id[:=]\s*([^\s,]+)", re.IGNORECASE),
]
CORR_PATTERNS = [
    re.compile(r"correlation_id=([^\s]+)"),
    re.compile(r'"correlation[_-]?id"\s*:\s*"([^"]+)"', re.IGNORECASE),
    re.compile(r"correlation[_-]?id[:=]\s*([^\s,]+)", re.IGNORECASE),
]


class ParserService:
    def parse(self, lines: list[str]) -> list[ParsedEvent]:
        events: list[ParsedEvent] = []
        for idx, raw_line in enumerate(lines, start=1):
            line = raw_line.rstrip("\n")
            event = self._parse_line(line_no=idx, line=line)
            events.append(event)
        return events

    def _parse_line(self, line_no: int, line: str) -> ParsedEvent:
        stripped = line.strip()
        if not stripped:
            return ParsedEvent(
                line_no=line_no,
                timestamp="1970-01-01T00:00:00Z",
                service="unknown",
                environment="unknown",
                host="unknown",
                container="unknown",
                message=line,
                trace_id=None,
                correlation_id=None,
                source_type="blank",
            )

        if stripped.startswith("{") and stripped.endswith("}"):
            parsed = self._parse_json_line(line_no, stripped)
            if parsed:
                return parsed

        nginx_match = NGINX_PATTERN.search(line)
        if nginx_match:
            return self._parse_nginx_line(line_no, line, nginx_match)

        return self._parse_plain_line(line_no, line)

    def _parse_json_line(self, line_no: int, line: str) -> ParsedEvent | None:
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            return None

        timestamp = self._normalize_timestamp(
            str(
                payload.get("timestamp")
                or payload.get("time")
                or payload.get("ts")
                or "1970-01-01T00:00:00Z"
            )
        )
        service = str(payload.get("service") or payload.get("app") or payload.get("logger") or "unknown")
        environment = str(payload.get("env") or payload.get("environment") or payload.get("namespace") or "unknown")
        host = str(payload.get("host") or payload.get("node") or payload.get("hostname") or "unknown")
        container = str(payload.get("container") or payload.get("pod") or payload.get("container_name") or "unknown")
        message = str(payload.get("message") or payload.get("msg") or line)
        trace_id = self._extract_trace(line) or self._safe_str(payload.get("trace_id") or payload.get("traceId"))
        correlation_id = self._extract_correlation(line) or self._safe_str(
            payload.get("correlation_id") or payload.get("correlationId") or payload.get("request_id")
        )
        status_code = self._safe_int(payload.get("status") or payload.get("status_code") or payload.get("code"))
        level = self._safe_str(payload.get("level") or payload.get("severity"))
        method = self._safe_str(payload.get("method"))
        path = self._safe_str(payload.get("path") or payload.get("url"))
        return ParsedEvent(
            line_no=line_no,
            timestamp=timestamp,
            service=service,
            environment=environment,
            host=host,
            container=container,
            message=message,
            trace_id=trace_id,
            correlation_id=correlation_id,
            source_type="json",
            status_code=status_code,
            level=level,
            method=method,
            path=path,
        )

    def _parse_nginx_line(self, line_no: int, line: str, match: re.Match[str]) -> ParsedEvent:
        timestamp = self._normalize_nginx_timestamp(match.group("dt"))
        status_code = self._safe_int(match.group("status"))
        service = self._infer_service(line) or "nginx"
        environment = self._infer_environment(line)
        return ParsedEvent(
            line_no=line_no,
            timestamp=timestamp,
            service=service,
            environment=environment,
            host=match.group("host"),
            container="unknown",
            message=line,
            trace_id=self._extract_trace(line),
            correlation_id=self._extract_correlation(line),
            source_type="nginx",
            status_code=status_code,
            level="error" if status_code and status_code >= 500 else "info",
            method=match.group("method"),
            path=match.group("path"),
        )

    def _parse_plain_line(self, line_no: int, line: str) -> ParsedEvent:
        ts_match = ISO_TS_PATTERN.search(line) or BRACKET_TS_PATTERN.search(line)
        kv = {m.group(1): m.group(2) for m in KEYVAL_PATTERN.finditer(line)}
        level_match = LEVEL_PATTERN.search(line)
        return ParsedEvent(
            line_no=line_no,
            timestamp=self._normalize_timestamp(ts_match.group("ts")) if ts_match else "1970-01-01T00:00:00Z",
            service=kv.get("service") or self._infer_service(line) or "unknown",
            environment=kv.get("env") or self._infer_environment(line),
            host=kv.get("host", "unknown"),
            container=kv.get("container", "unknown"),
            message=line,
            trace_id=kv.get("trace_id") or self._extract_trace(line),
            correlation_id=kv.get("correlation_id") or self._extract_correlation(line),
            source_type="plain",
            status_code=self._extract_status_code(line),
            level=(kv.get("level") or (level_match.group(1).lower() if level_match else None)),
            method=kv.get("method"),
            path=kv.get("path"),
        )

    def parsed_event_from_dict(self, payload: dict) -> ParsedEvent:
        return ParsedEvent(**payload)

    @staticmethod
    def _safe_int(value: object) -> int | None:
        try:
            return int(value) if value is not None and str(value) != "" else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _safe_str(value: object) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _normalize_timestamp(value: str) -> str:
        text = value.strip()
        if not text:
            return "1970-01-01T00:00:00Z"
        if text.endswith("Z"):
            return text.replace(" ", "T")
        if "T" in text:
            return f"{text}Z"
        if " " in text:
            return text.replace(" ", "T") + "Z"
        return text

    @staticmethod
    def _normalize_nginx_timestamp(value: str) -> str:
        try:
            dt = datetime.strptime(value.split()[0], "%d/%b/%Y:%H:%M:%S")
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            return "1970-01-01T00:00:00Z"

    @staticmethod
    def _infer_environment(line: str) -> str:
        lowered = line.lower()
        for env in ("prod", "staging", "dev", "qa", "test"):
            if f"env={env}" in lowered or f"/{env}/" in lowered or f'"environment":"{env}"' in lowered:
                return env
        return "unknown"

    @staticmethod
    def _infer_service(line: str) -> str | None:
        match = SERVICE_HINT_PATTERN.search(line)
        return match.group(1) if match else None

    @staticmethod
    def _extract_status_code(line: str) -> int | None:
        match = re.search(r"\bstatus(?:_code)?[:= ](\d{3})\b", line, re.IGNORECASE)
        if match:
            return int(match.group(1))
        match = re.search(r'\s(\d{3})\s', line)
        if match:
            code = int(match.group(1))
            if 100 <= code <= 599:
                return code
        return None

    @staticmethod
    def _extract_trace(line: str) -> str | None:
        for pattern in TRACE_PATTERNS:
            match = pattern.search(line)
            if match:
                return match.group(1)
        return None

    @staticmethod
    def _extract_correlation(line: str) -> str | None:
        for pattern in CORR_PATTERNS:
            match = pattern.search(line)
            if match:
                return match.group(1)
        return None
