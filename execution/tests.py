import json
from types import SimpleNamespace

from django.test import SimpleTestCase

from .locks import acquire_room_run, finish_room_run, get_active_room_run
from .providers.base import ExecutionProviderError
from .services import COMPILER_IDS, get_compiler_id
from .validators import ExecutionRequestError, parse_execution_request


class CompilerMappingTests(SimpleTestCase):
    def test_supported_languages_use_documented_compiler_ids(self):
        expected = {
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
        self.assertEqual(COMPILER_IDS, expected)
        for language, compiler in expected.items():
            self.assertEqual(get_compiler_id(language), compiler)

    def test_unsupported_language_is_rejected(self):
        with self.assertRaises(ExecutionProviderError):
            get_compiler_id("html")


class RoomExecutionLockTests(SimpleTestCase):
    def test_only_one_run_can_be_active_per_room(self):
        room_id = "test-room-lock"
        first = {"run_id": "run-1", "status": "running"}
        second = {"run_id": "run-2", "status": "running"}
        self.assertTrue(acquire_room_run(room_id, first)[0])
        acquired, active = acquire_room_run(room_id, second)
        self.assertFalse(acquired)
        self.assertEqual(active["run_id"], "run-1")
        self.assertEqual(get_active_room_run(room_id)["run_id"], "run-1")
        self.assertTrue(finish_room_run(room_id, "run-1"))
        self.assertTrue(acquire_room_run(room_id, second)[0])
        self.assertTrue(finish_room_run(room_id, "run-2"))

    def test_room_locks_are_independent(self):
        self.assertTrue(acquire_room_run("room-a-lock", {"run_id": "a"})[0])
        self.assertTrue(acquire_room_run("room-b-lock", {"run_id": "b"})[0])
        finish_room_run("room-a-lock", "a")
        finish_room_run("room-b-lock", "b")

    def test_wrong_run_cannot_release_room_lock(self):
        self.assertTrue(acquire_room_run("room-c-lock", {"run_id": "current"})[0])
        self.assertFalse(finish_room_run("room-c-lock", "other"))
        self.assertEqual(get_active_room_run("room-c-lock")["run_id"], "current")
        finish_room_run("room-c-lock", "current")


class ExecutionRequestValidationTests(SimpleTestCase):
    def test_valid_request_is_parsed(self):
        request = SimpleNamespace(body=json.dumps({
            "code": "print(input())",
            "language": "python",
            "input": "hello",
            "file_id": 12,
        }).encode("utf-8"))
        self.assertEqual(parse_execution_request(request), {
            "code": "print(input())",
            "language": "python",
            "input": "hello",
            "file_id": 12,
        })

    def test_invalid_json_is_rejected(self):
        request = SimpleNamespace(body=b"{")
        with self.assertRaises(ExecutionRequestError):
            parse_execution_request(request)

    def test_invalid_file_id_is_rejected(self):
        request = SimpleNamespace(body=json.dumps({
            "code": "print(1)",
            "language": "python",
            "file_id": 0,
        }).encode("utf-8"))
        with self.assertRaises(ExecutionRequestError):
            parse_execution_request(request)
