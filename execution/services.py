from django.conf import settings

from .providers.base import ExecutionProviderError
from .providers.onlinecompiler import OnlineCompilerProvider


COMPILER_IDS = {
    "javascript": "nodejs-24",
    "python": "python-3.14",
    "typescript": "typescript-deno",
    "java": "openjdk-25",
    "cpp": "g++-15",
    "csharp": "dotnet-csharp-10",
    "go": "go-1.26",
    "rust": "rust-1.93",
    "php": "php-8.5",
    "ruby": "ruby-4.0",
    "sql": "sqlite-3",
    "shell": "bash-5.2",
}


def get_compiler_id(language):
    try:
        return COMPILER_IDS[language]
    except KeyError as exc:
        raise ExecutionProviderError(
            f"Execution is not supported for the selected language: {language}."
        ) from exc


def get_execution_provider():
    provider_name = getattr(settings, "EXECUTION_PROVIDER", "onlinecompiler")
    if provider_name == "onlinecompiler":
        return OnlineCompilerProvider()
    raise ExecutionProviderError(f"Unknown execution provider: {provider_name}")


def execute_code(*, language, code, stdin=""):
    return get_execution_provider().execute(
        compiler=get_compiler_id(language),
        code=code,
        stdin=stdin,
    )
