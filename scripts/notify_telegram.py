import http.client
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from xml.etree import ElementTree


def summarize_tests(results_dir):
    files = sorted(results_dir.glob("TEST-*.xml"))
    if not files:
        return "Test statistics unavailable: no JUnit XML."

    passed = failed = skipped = 0
    try:
        for file in files:
            root = ElementTree.parse(file).getroot()
            if root.tag not in {"testsuite", "testsuites"}:
                return "Test statistics unavailable: invalid JUnit XML."
            for case in root.iter("testcase"):
                if case.find("failure") is not None or case.find("error") is not None:
                    failed += 1
                elif case.find("skipped") is not None:
                    skipped += 1
                else:
                    passed += 1
    except (OSError, ElementTree.ParseError):
        return "Test statistics unavailable: unreadable or invalid JUnit XML."

    if passed + failed + skipped == 0:
        return "No test cases found in JUnit XML."
    return f"Passed: {passed} | Failed: {failed} | Skipped: {skipped}"


def build_message(env, results_dir):
    test_outcome = env["CI_TEST_OUTCOME"]
    if env["CI_COMPILE_OUTCOME"] == "failure":
        status = "Compilation failed"
        statistics = "Tests did not run."
    elif test_outcome not in {"success", "failure"}:
        status = "CI failed before tests"
        statistics = "Tests did not run."
    else:
        if test_outcome == "failure":
            status = "Test run failed"
        elif env["CI_JOB_STATUS"] == "success":
            status = "Success"
        else:
            status = "CI failed after tests"
        statistics = summarize_tests(results_dir)

    if env.get("CI_PROVIDER") == "Jenkins":
        provider = "Jenkins"
        repository = env["JOB_BASE_NAME"]
        branch = env["CI_BRANCH"]
        commit = env["CI_COMMIT"]
        run_url = env["BUILD_URL"]
    else:
        provider = "GitHub Actions"
        repository = env["GITHUB_REPOSITORY"]
        branch = env["GITHUB_REF_NAME"]
        commit = env["GITHUB_SHA"]
        run_url = f'{env["GITHUB_SERVER_URL"]}/{repository}/actions/runs/{env["GITHUB_RUN_ID"]}'
    return "\n".join((
        f"{repository} | {provider}",
        f"{branch} @ {commit[:7]}",
        f"Status: {status}",
        statistics,
        run_url,
    ))


def notify(env, results_dir, api_base="https://api.telegram.org", timeout=10):
    token = env.get("TELEGRAM_BOT_TOKEN")
    chat_id = env.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("::warning::Telegram notification skipped: missing bot token or chat ID.")
        return

    try:
        payload = {"chat_id": chat_id, "text": build_message(env, results_dir)}
        request = Request(
            f"{api_base}/bot{token}/sendMessage",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=timeout) as response:
            if not 200 <= response.status < 300:
                print(f"::warning::Telegram notification failed: HTTP {response.status}.")
                return
            result = json.loads(response.read(65536))
    except HTTPError as error:
        error.close()
        print(f"::warning::Telegram notification failed: HTTP {error.code}.")
        return
    except TimeoutError:
        print("::warning::Telegram notification failed: request timed out.")
        return
    except (OSError, ValueError, http.client.HTTPException):
        print("::warning::Telegram notification failed: request or response error.")
        return

    if not isinstance(result, dict) or result.get("ok") is not True:
        print("::warning::Telegram notification failed: API did not return ok=true.")
        return

    message = result.get("result")
    if not isinstance(message, dict) or message.get("text") != payload["text"]:
        print("::warning::Telegram accepted the request but did not confirm the expected message text.")
        return
    print("Telegram notification sent and message text verified.")


if __name__ == "__main__":
    notify(os.environ, Path("build/test-results/test"))
