import json
from django.conf import settings
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .base import ExecutionProvider, ExecutionProviderError


class OnlineCompilerProvider(ExecutionProvider):
    endpoint = "https://api.onlinecompiler.io/api/run-code-sync/"
    request_timeout = 65

    def __init__(self, api_key=None):
        self.api_key = api_key if api_key is not None else getattr(settings, "ONLINECOMPILER_API_KEY", "")

    def execute(self, *, compiler, code, stdin=""):
        if not self.api_key:
            raise ExecutionProviderError("OnlineCompiler API key is not configured.")

        payload = json.dumps({
            "compiler": compiler,
            "code": code,
            "input": stdin,
        }).encode("utf-8")
        request = Request(
            self.endpoint,
            data=payload,
            headers={
                "Authorization": self.api_key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.request_timeout) as response:
                response_body = response.read().decode("utf-8")
        except HTTPError as exc:
            response_body = exc.read().decode("utf-8", errors="replace")
            try:
                details = json.loads(response_body)
                message = details.get("detail") or details.get("error") or details.get("message") or response_body
            except (ValueError, AttributeError):
                message = response_body or str(exc)
            raise ExecutionProviderError(
                f"OnlineCompiler returned HTTP {exc.code}: {message}"
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise ExecutionProviderError(f"Could not reach OnlineCompiler: {exc}") from exc
        except UnicodeDecodeError as exc:
            raise ExecutionProviderError("OnlineCompiler returned a non-UTF-8 response.") from exc

        try:
            data = json.loads(response_body)
        except json.JSONDecodeError as exc:
            raise ExecutionProviderError("OnlineCompiler returned an invalid JSON response.") from exc

        if not isinstance(data, dict):
            raise ExecutionProviderError("OnlineCompiler returned an unexpected response.")
        return data
