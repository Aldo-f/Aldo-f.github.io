import pytest


@pytest.fixture(scope="session", autouse=True)
def start_http_server():
    """Start a simple HTTP server on port 8000 serving the built site."""
    import os
    import subprocess
    import sys
    import time
    import urllib.request

    site_dir = os.path.join(os.path.dirname(__file__), "..", "site")
    site_dir = os.path.abspath(site_dir)

    # Skip if site directory doesn't exist (e.g. CI before build)
    if not os.path.isdir(site_dir):
        yield
        return

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "http.server",
            "8000",
            "--bind",
            "127.0.0.1",
            "--directory",
            site_dir,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # Wait for server ready
    for _ in range(20):
        try:
            with urllib.request.urlopen(
                "http://127.0.0.1:8000/404.html", timeout=1
            ) as resp:
                if resp.status == 200:
                    break
        except OSError:
            time.sleep(0.5)
    else:
        proc.terminate()
        pytest.fail("HTTP server failed to start on port 8000")

    yield
    proc.terminate()
    proc.wait()


@pytest.fixture(scope="session")
def base_url(start_http_server):
    """Return base URL for tests."""
    return "http://127.0.0.1:8000"
