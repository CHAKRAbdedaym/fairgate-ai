"""Free development HTTPS bridge supervisor; exposes only the restricted proxy.
Uses localhost.run, verifies its published SSH host-key fingerprint, and updates
FAIRGATE's Named Credential after a free-domain rotation. No paid plan or account.
Start scripts.bridge_proxy separately on 127.0.0.1:8001 before running this command.
"""

import argparse, base64, hashlib, os, re, signal, subprocess, sys, time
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
                configured = subprocess.run(
                    [
                        sys.executable,
                        str(ROOT / "scripts/configure_bridge.py"),
                        "--target-org",
                        args.target_org,
                        "--url",
                        previous,
                    ],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                )
                print(
                    (
                        "Salesforce Named Credential updated."
                        if configured.returncode == 0
                        else "Named Credential update failed. Integration unavailable until configuration succeeds; inspect local CLI/network and rerun."
                    ),
                    flush=True,
                )
            if stopped:
                break
        process.wait()
        if not stopped:
            print("Development tunnel closed; reconnecting in 5 seconds.", flush=True)
            for _ in range(5):
                if stopped:
                    break
                time.sleep(1)
    print("Restricted tunnel stopped.", flush=True)


if __name__ == "__main__":
    main()
