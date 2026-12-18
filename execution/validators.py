import json


class ExecutionRequestError(ValueError):
    pass


MAX_CODE_BYTES = 100 * 1024
MAX_STDIN_BYTES = 5 * 1024 * 1024


def parse_execution_request(request):
    try:
        payload = json.loads(request.body or b"{}")
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ExecutionRequestError("Request body must contain valid JSON.") from exc

    if not isinstance(payload, dict):
        raise ExecutionRequestError("Request body must be a JSON object.")

    code = payload.get("code")
    language = payload.get("language")
    stdin = payload.get("input", "")
    file_id = payload.get("file_id")

    if not isinstance(code, str):
        raise ExecutionRequestError("Code must be a string.")
    if len(code.encode("utf-8")) > MAX_CODE_BYTES:
        raise ExecutionRequestError("Code exceeds the OnlineCompiler API limit of 100 KB.")
    if not isinstance(language, str) or not language:
        raise ExecutionRequestError("A language must be selected.")
    if not isinstance(stdin, str):
        raise ExecutionRequestError("Standard input must be a string.")
    if len(stdin.encode("utf-8")) > MAX_STDIN_BYTES:
        raise ExecutionRequestError("Standard input exceeds the OnlineCompiler API limit of 5 MB.")

    try:
        file_id = int(file_id)
    except (TypeError, ValueError) as exc:
        raise ExecutionRequestError("A valid file ID is required.") from exc
    if file_id <= 0:
        raise ExecutionRequestError("A valid file ID is required.")

    return {"code": code, "language": language, "input": stdin, "file_id": file_id}
