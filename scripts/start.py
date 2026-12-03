"""One-command connected development runtime. No records or agents are recreated."""

import fcntl, os, signal, subprocess, sys, time
from pathlib import Path
import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
load_dotenv(ROOT / ".env")


def main():
    runtime = ROOT / "artifacts/runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    lock = (runtime / "launcher.lock").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("FAIRGATE is already supervised. Open http://localhost:3001.")
    children = []
    stopped = False

    def stop(*_):
        nonlocal stopped
        stopped = True

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    def launch(name, cmd):
        log = (runtime / (name + ".log")).open("a")
        child = subprocess.Popen(
            cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, start_new_session=True
        )
        children.append(child)
        return child

    def wait_api(url, predicate):
        for _ in range(90):
            if stopped or any(p.poll() is not None for p in children):
                raise RuntimeError("A service stopped. See artifacts/runtime logs.")
            try:
                r = httpx.get(url, timeout=2)
                if predicate(r):
                    return
            except httpx.HTTPError:
                pass
            time.sleep(1)
        raise RuntimeError("Service startup timed out; see artifacts/runtime logs.")

    try:
        # Refuse to adopt unknown listeners or silently move connected OAuth ports.
        import socket

        for port in [
            int(os.getenv("BACKEND_PORT", "8000")),
            int(os.getenv("FRONTEND_PORT", "3001")),
            8001,
        ]:
            with socket.socket() as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                try:
                    sock.bind(("127.0.0.1", port))
                except OSError:
                    raise RuntimeError(
                        f"Port {port} is occupied. Existing services were preserved; stop the previous launcher before starting this one."
                    )
        launch("app", [sys.executable, "scripts/dev.py"])
        wait_api(
            "http://127.0.0.1:" + os.getenv("BACKEND_PORT", "8000") + "/api/health",
            lambda r: r.status_code == 200,
        )
        if os.getenv("APP_MODE") == "connected":
            launch(
                "proxy",
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "scripts.bridge_proxy:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8001",
                    "--no-access-log",
                ],
            )
            wait_api("http://127.0.0.1:8001/actions", lambda r: r.status_code == 405)
            launch("bridge", [sys.executable, "scripts/bridge_tunnel.py"])
        print(
            "FAIRGATE running: http://localhost:"
            + os.getenv("FRONTEND_PORT", "3001")
            + "\nAutomatic bridge configuration/recovery enabled. Logs: artifacts/runtime\nCtrl-C stops all services. Salesforce may request personal sign-in after session expiration.",
            flush=True,
        )
        while not stopped:
            if any(p.poll() is not None for p in children):
                raise RuntimeError(
                    "A supervised service exited; see artifacts/runtime logs."
                )
            time.sleep(1)
    finally:
        for p in reversed(children):
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGTERM)
        for p in children:
            try:
                p.wait(timeout=8)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        raise SystemExit(str(error))
