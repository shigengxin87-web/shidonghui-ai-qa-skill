#!/usr/bin/env python3
"""Check one chat request against a development or staging NDJSON endpoint."""

import argparse
import json
import os
import sys
import time
import uuid
from urllib import error, parse, request


MAX_LINE_BYTES = 512 * 1024


class StreamCheckError(RuntimeError):
    """A response violates the chat contract."""


class RejectRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def check_stream(args):
    url = parse.urlsplit(args.url)
    is_loopback = url.hostname in {"127.0.0.1", "::1", "localhost"}
    if (url.scheme != "https" and not (is_loopback and url.scheme == "http")
            or not url.hostname or url.username or url.password):
        raise StreamCheckError("请使用测试 HTTPS 地址或本机环回 HTTP 地址")

    conversation_id = "skill-test-" + uuid.uuid4().hex
    payload = {
        "user_id": "skill-test",
        "conversation_id": conversation_id,
        "stream": True,
        "stream_format": "events",
        "messages": [{"role": "user", "content": [{"type": "text", "text": args.question}]}],
    }
    headers = {"Content-Type": "application/json", "Accept": "application/x-ndjson"}
    token = os.environ.get("CHAT_TEST_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token

    req = request.Request(
        args.url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    opener = request.build_opener(RejectRedirect())
    started_at = time.monotonic()
    first_delta_at = None
    finished_at = None
    final_text = ""
    event_count = 0

    with opener.open(req, timeout=args.timeout) as response:
        if response.status != 200:
            raise StreamCheckError(f"预期 HTTP 200，实际 HTTP {response.status}")
        for _ in range(10000):
            raw_line = response.readline(MAX_LINE_BYTES + 1)
            if not raw_line:
                break
            if len(raw_line) > MAX_LINE_BYTES or not raw_line.endswith(b"\n"):
                raise StreamCheckError("NDJSON 行超过上限或没有换行结束")
            if not raw_line.strip():
                continue
            if finished_at is not None:
                raise StreamCheckError("完成事件后仍收到问答事件")

            event = json.loads(raw_line)
            if not isinstance(event, dict):
                raise StreamCheckError("收到的事件不是 JSON 对象")
            event_count += 1
            event_type = event.get("type")
            if event_type == "error":
                raise StreamCheckError("网关返回了 error 事件")
            if event_type not in {"delta", "replace", "done"}:
                raise StreamCheckError(f"出现未知事件，序号 {event_count}")
            event_text = event.get("text")
            if not isinstance(event_text, str):
                raise StreamCheckError(f"事件 #{event_count} 的 text 缺失或不是字符串")
            if event_type == "delta" and event_text and first_delta_at is None:
                first_delta_at = time.monotonic()
            if event_type == "done":
                final_text = event_text.strip()
                finished_at = time.monotonic()
        else:
            raise StreamCheckError("事件数量超过检查上限")

    if finished_at is None or not final_text:
        raise StreamCheckError("缺少带正文的 done 事件")
    if args.expect and args.expect not in final_text:
        raise StreamCheckError("完成文本没有包含预期内容")
    if args.require_early_delta is not None:
        if first_delta_at is None or finished_at - first_delta_at < args.require_early_delta:
            raise StreamCheckError("未观察到早于最终事件的有效增量")

    return {
        "events": event_count,
        "first_delta_ms": None if first_delta_at is None else round((first_delta_at - started_at) * 1000),
        "done_ms": round((finished_at - started_at) * 1000),
        "expected_text_checked": bool(args.expect),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--question", required=True)
    parser.add_argument("--expect", help="Substring required in the final answer")
    parser.add_argument("--timeout", type=float, default=65)
    parser.add_argument("--require-early-delta", type=float, metavar="SECONDS")
    args = parser.parse_args()
    if args.timeout <= 0 or (args.require_early_delta is not None and args.require_early_delta < 0):
        parser.error("timeout must be positive and the minimum event gap must be non-negative")

    try:
        result = check_stream(args)
    except error.HTTPError as exc:
        print(f"FAIL: HTTP {exc.code}", file=sys.stderr)
        return 1
    except StreamCheckError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print(f"FAIL: {type(exc).__name__}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
