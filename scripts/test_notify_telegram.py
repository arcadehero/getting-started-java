from contextlib import contextmanager, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
import unittest

from notify_telegram import build_message, notify, summarize_tests


@contextmanager
def mock_telegram(status=200, body=None, wait_for_client=False):
    requests = []
    release = Event()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path, payload))
            if wait_for_client:
                release.wait(2)
                return
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            response = {"ok": True, "result": {"text": payload["text"]}}
            self.wfile.write(json.dumps(response).encode("utf-8") if body is None else body)

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", requests
        finally:
            release.set()
            server.shutdown()
            worker.join()


class TelegramNotificationTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.results_dir = Path(temporary.name)
        self.env = {
            "GITHUB_REPOSITORY": "demo/project",
            "GITHUB_SERVER_URL": "https://github.com",
            "GITHUB_RUN_ID": "123",
            "GITHUB_REF_NAME": "homework1",
            "GITHUB_SHA": "abcdef123456",
            "CI_JOB_STATUS": "success",
            "CI_COMPILE_OUTCOME": "success",
            "CI_TEST_OUTCOME": "success",
            "TELEGRAM_BOT_TOKEN": "mock-bot-token",
            "TELEGRAM_CHAT_ID": "mock-chat-id",
        }

    def write_xml(self, name, text):
        (self.results_dir / f"TEST-{name}.xml").write_text(text, encoding="utf-8")

    def recorded_notification(self, api_base, timeout=1):
        output = StringIO()
        with redirect_stdout(output):
            notify(self.env, self.results_dir, api_base, timeout)
        log = output.getvalue()
        self.assertNotIn("mock-bot-token", log)
        self.assertNotIn("mock-chat-id", log)
        return log

    def test_counts_multiple_files_and_nested_suites_once(self):
        self.write_xml("outer", """
            <testsuites tests="5">
                <testsuite tests="4">
                    <testcase name="pass"/>
                    <testsuite tests="3">
                        <testcase name="fail"><failure/></testcase>
                        <testcase name="error"><error/></testcase>
                        <testcase name="skip"><skipped/></testcase>
                    </testsuite>
                </testsuite>
            </testsuites>
        """)
        self.write_xml("gradle", '<testsuite tests="1"><testcase name="pass"/></testsuite>')
        self.assertEqual(summarize_tests(self.results_dir), "Passed: 2 | Failed: 2 | Skipped: 1")

    def test_distinguishes_no_xml_invalid_xml_empty_suite_and_zero_passed(self):
        self.assertIn("no JUnit XML", summarize_tests(self.results_dir))
        self.write_xml("suite", "<testsuite>")
        self.assertIn("invalid JUnit XML", summarize_tests(self.results_dir))
        self.write_xml("suite", "<unrecognized/>")
        self.assertIn("invalid JUnit XML", summarize_tests(self.results_dir))
        self.write_xml("suite", "<testsuite/>")
        self.assertIn("No test cases", summarize_tests(self.results_dir))
        self.write_xml("suite", "<testsuite><testcase><skipped/></testcase></testsuite>")
        self.assertEqual(summarize_tests(self.results_dir), "Passed: 0 | Failed: 0 | Skipped: 1")

    def test_build_and_setup_failure_ignore_test_results(self):
        self.write_xml("stale", "<testsuite><testcase/></testsuite>")
        self.env.update(CI_JOB_STATUS="failure", CI_TEST_OUTCOME="skipped")
        for compile_outcome, status in (("failure", "Compilation failed"), ("skipped", "CI failed before tests")):
            with self.subTest(compile_outcome=compile_outcome):
                self.env["CI_COMPILE_OUTCOME"] = compile_outcome
                message = build_message(self.env, self.results_dir)
                self.assertIn(status, message)
                self.assertIn("Tests did not run.", message)
                self.assertNotIn("Passed:", message)

    def test_reports_ci_failure_after_successful_tests(self):
        self.write_xml("suite", "<testsuite><testcase/></testsuite>")
        self.env["CI_JOB_STATUS"] = "failure"
        message = build_message(self.env, self.results_dir)
        self.assertIn("CI failed after tests", message)
        self.assertIn("Passed: 1 | Failed: 0 | Skipped: 0", message)

    def test_sends_project_status_counts_and_run_link(self):
        self.write_xml("suite", "<testsuite><testcase/></testsuite>")
        with mock_telegram() as (url, requests):
            self.assertIn("notification sent", self.recorded_notification(url))
        self.assertEqual(requests, [("/botmock-bot-token/sendMessage", {
            "chat_id": "mock-chat-id",
            "text": "\n".join((
                "demo/project | GitHub Actions",
                "homework1 @ abcdef1",
                "Status: Success",
                "Passed: 1 | Failed: 0 | Skipped: 0",
                "https://github.com/demo/project/actions/runs/123",
            )),
        })])

    def test_missing_secret_skips_http(self):
        for name in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
            with self.subTest(name=name), mock_telegram() as (url, requests):
                previous = self.env.pop(name)
                self.assertIn("notification skipped", self.recorded_notification(url))
                self.env[name] = previous
                self.assertEqual(requests, [])

    def test_sends_jenkins_build_link_and_status(self):
        self.env = {
            "CI_PROVIDER": "Jenkins",
            "JOB_BASE_NAME": "jenkins-ui-tests",
            "CI_BRANCH": "homework1",
            "CI_COMMIT": "abcdef123456",
            "BUILD_URL": "https://jenkins.example/job/jenkins-ui-tests/42/",
            "CI_JOB_STATUS": "failure",
            "CI_COMPILE_OUTCOME": "failure",
            "CI_TEST_OUTCOME": "skipped",
            "TELEGRAM_BOT_TOKEN": "mock-bot-token",
            "TELEGRAM_CHAT_ID": "mock-chat-id",
        }
        with mock_telegram() as (url, requests):
            self.assertIn("message text verified", self.recorded_notification(url))
        message = requests[0][1]["text"]
        self.assertIn("jenkins-ui-tests | Jenkins", message)
        self.assertIn("homework1 @ abcdef1", message)
        self.assertIn("Compilation failed", message)
        self.assertIn("Tests did not run.", message)
        self.assertTrue(message.endswith(self.env["BUILD_URL"]))

    def test_http_error_and_api_rejection_keep_original_test_failure(self):
        self.env.update(CI_JOB_STATUS="failure", CI_TEST_OUTCOME="failure")
        self.write_xml("suite", "<testsuite><testcase><failure/></testcase></testsuite>")
        for status, warning in ((500, "HTTP 500"), (200, "did not return ok=true")):
            with self.subTest(status=status), mock_telegram(
                status, b'{"ok":false,"description":"mock-bot-token mock-chat-id"}'
            ) as (url, requests):
                self.assertIn(warning, self.recorded_notification(url))
                self.assertIn("Test run failed", requests[0][1]["text"])
                self.assertIn("Passed: 0 | Failed: 1 | Skipped: 0", requests[0][1]["text"])
                self.assertEqual(self.env["CI_JOB_STATUS"], "failure")

    def test_invalid_json_and_timeout_warn_without_raising(self):
        with mock_telegram(body=b"invalid JSON") as (url, _):
            self.assertIn("response error", self.recorded_notification(url))
        with mock_telegram(wait_for_client=True) as (url, requests):
            self.assertIn("timed out", self.recorded_notification(url, timeout=0.15))
            self.assertEqual(len(requests), 1)

    def test_rejects_success_response_with_unexpected_message_text(self):
        with mock_telegram(body=b'{"ok":true,"result":{"text":"unexpected"}}') as (url, _):
            self.assertIn("did not confirm", self.recorded_notification(url))


if __name__ == "__main__":
    unittest.main()
