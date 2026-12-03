"""Free development HTTPS bridge supervisor; exposes only the restricted proxy.
Uses localhost.run, verifies its published SSH host-key fingerprint, and updates
FAIRGATE's Named Credential after a free-domain rotation. No paid plan or account.
Start scripts.bridge_proxy separately on 127.0.0.1:8001 before running this command.
"""

import argparse, base64, hashlib, os, re, signal, subprocess, sys, time, threading, json
import httpx
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# https://localhost.run/docs/security ; verify official documentation if the key changes.
EXPECTED = "SHA256:pG6qrBxubYfWa1Zadu/V0NUgjEDiBds/7e2xzte/QNM"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-org", default="fairgate-dev")
    args = parser.parse_args()
    directory = ROOT / ".tools"
    directory.mkdir(exist_ok=True)
    hosts = directory / "localhost-run-known-hosts"
    scan = subprocess.run(
        ["ssh-keyscan", "-T", "15", "-t", "ed25519", "localhost.run"],
        capture_output=True,
        text=True,
    )
    keys = []
    for line in scan.stdout.splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        fingerprint = "SHA256:" + base64.b64encode(
            hashlib.sha256(base64.b64decode(parts[2])).digest()
        ).decode().rstrip("=")
        if fingerprint != EXPECTED:
            raise SystemExit(
                "SSH host key differs from the published fingerprint. No tunnel opened."
            )
        keys.append(line)
    if not keys:
        raise SystemExit(
            "Cannot verify localhost.run SSH host key. Retry when the network is available."
        )
    hosts.write_text("\n".join(keys) + "\n")
    hosts.chmod(0o600)
    stopped = False
    process = None

    def stop(*_):
        nonlocal stopped
        stopped = True
        if process and process.poll() is None:
            process.terminate()

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    latest_url = ""
    configured_url = ""
    state_file = ROOT / "artifacts/runtime/bridge-status.json"
    state_file.parent.mkdir(parents=True, exist_ok=True)

    def publish(ready, message):
        temp = state_file.with_suffix(".tmp")
        temp.write_text(
            json.dumps(
                {
                    "url": latest_url,
                    "ready": ready,
                    "message": message,
                    "checked_at": time.time(),
                }
            )
        )
        temp.replace(state_file)

    def configure_worker():
        nonlocal configured_url
        while not stopped:
            url = latest_url
            if url:
                try:
                    response = httpx.post(url + "/actions", json={}, timeout=12)
                    if response.status_code != 403:
                        publish(
                            False,
                            "Public bridge unavailable; waiting for tunnel recovery",
                        )
                    elif configured_url != url:
                        publish(False, "Configuring and verifying Salesforce")
                        configured = subprocess.run(
                            [
                                sys.executable,
                                str(ROOT / "scripts/configure_bridge.py"),
                                "--target-org",
                                args.target_org,
                                "--url",
                                url,
                            ],
                            cwd=ROOT,
                            capture_output=True,
                            text=True,
                            timeout=150,
                        )
                        verified = None
                        if configured.returncode == 0:
                            verified = subprocess.run(
                                [
                                    sys.executable,
                                    str(ROOT / "scripts/verify_actions.py"),
                                    "--target-org",
                                    args.target_org,
                                    "--get-only",
                                ],
                                cwd=ROOT,
                                capture_output=True,
                                text=True,
                                timeout=150,
                            )
                        if (
                            latest_url == url
                            and verified is not None
                            and verified.returncode == 0
                        ):
                            configured_url = url
                            publish(True, "Real Salesforce Get Campaign call passed")
                            print(
                                "Salesforce bridge READY: actual Get Campaign verified.",
                                flush=True,
                            )
                        else:
                            publish(
                                False,
                                "Salesforce configuration/verification failed; automatic retry pending. CLI authorization may need renewal.",
                            )
                            print(
                                "Bridge not ready: configuration/verification failed; retrying automatically.",
                                flush=True,
                            )
                    else:
                        publish(
                            True, "Tunnel reachable; Salesforce configuration verified"
                        )
                except (httpx.HTTPError, subprocess.TimeoutExpired):
                    publish(False, "Network timeout; automatic retry pending")
            for _ in range(10):
                if stopped:
                    break
                time.sleep(1)

    worker = threading.Thread(target=configure_worker, daemon=True)
    worker.start()
    while not stopped:
        command = [
            "ssh",
            "-T",
            "-o",
            "StrictHostKeyChecking=yes",
            "-o",
            "UserKnownHostsFile=" + str(hosts),
            "-o",
            "IdentityAgent=none",
            "-o",
            "IdentitiesOnly=yes",
            "-o",
            "PreferredAuthentications=none",
            "-o",
            "ServerAliveInterval=20",
            "-o",
            "ServerAliveCountMax=3",
            "-o",
            "ExitOnForwardFailure=yes",
            "-R",
            "80:127.0.0.1:8001",
            "nokey@localhost.run",
        ]
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        previous = ""
        for line in process.stdout:
            found = re.search(r"https://([a-z0-9]+\.app\.lhr\.life)", line)
            if found and found.group(0) != previous:
                previous = found.group(0)
                print("Restricted development bridge:", previous, flush=True)
                latest_url = previous
                publish(False, "New tunnel hostname; Salesforce update pending")
            if stopped:
                break
        process.wait()
        if not stopped:
            print("Development tunnel closed; reconnecting in 5 seconds.", flush=True)
            for _ in range(5):
                if stopped:
                    break
                time.sleep(1)
    publish(False, "Tunnel stopped")
    print("Restricted tunnel stopped.", flush=True)


if __name__ == "__main__":
    main()
