"""Cross-platform credential storage with masked previews and private file fallback."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

from .config import AppPaths, atomic_write_text, windows_no_window_kwargs


def mask_secret(value: str) -> str:
    """Return a non-recoverable masked preview for UI display."""
    raw = (value or "").strip()
    if not raw:
        return ""
    if len(raw) <= 6:
        return "*" * len(raw)
    prefix = raw[:3] if len(raw) >= 12 and all(c.isalnum() or c == "-" for c in raw[:3]) else ""
    return f"{prefix}...{raw[-4:]}"


class SecretStore:
    """Persist external API keys securely using OS keystore when active, else private 0600 file."""

    SERVICE_NAME = "hellgate-external-keys"

    def __init__(self, paths: AppPaths, *, allow_os_keyring: bool | None = None) -> None:
        self.paths = paths
        if allow_os_keyring is None:
            env_flag = os.environ.get("HELLGATE_DISABLE_KEYRING", "").strip()
            self.allow_os_keyring = env_flag != "1"
        else:
            self.allow_os_keyring = allow_os_keyring

    def _read_file_store(self) -> dict[str, str]:
        p = self.paths.secrets_path
        if not p.is_file():
            return {}
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {str(k): str(v) for k, v in data.items() if isinstance(v, str)}
        except (OSError, ValueError):
            pass
        return {}

    def _write_file_store(self, data: dict[str, str]) -> None:
        atomic_write_text(self.paths.secrets_path, json.dumps(data, indent=2, sort_keys=True) + "\n", private=True)

    def _linux_keyring_available(self) -> bool:
        return (
            self.allow_os_keyring
            and sys.platform.startswith("linux")
            and bool(os.environ.get("DBUS_SESSION_BUS_ADDRESS"))
            and bool(shutil.which("secret-tool"))
        )

    def _macos_keyring_available(self) -> bool:
        return self.allow_os_keyring and sys.platform == "darwin" and bool(shutil.which("security"))

    def set_secret(self, key_id: str, secret_value: str) -> str:
        """Store secret for `key_id`; returns storage backend used (`keyring`, `keychain`, or `file`)."""
        clean = secret_value.strip()
        if not clean:
            raise ValueError("API key secret cannot be empty.")

        if self._linux_keyring_available():
            proc = subprocess.run(
                [
                    "secret-tool",
                    "store",
                    f"--label=Hell'sGate API Key ({key_id})",
                    "service",
                    self.SERVICE_NAME,
                    "key_id",
                    key_id,
                ],
                input=clean,
                text=True,
                capture_output=True,
                timeout=8,
                check=False,
            )
            if proc.returncode == 0:
                self._remove_file_key(key_id)
                return "secret-service"

        if self._macos_keyring_available():
            escaped = clean.replace("\\", "\\\\").replace('"', '\\"')
            cmd_line = f'add-generic-password -U -s "{self.SERVICE_NAME}" -a "{key_id}" -w "{escaped}"\n'
            proc = subprocess.run(
                ["security", "-i"],
                input=cmd_line,
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            if proc.returncode == 0:
                self._remove_file_key(key_id)
                return "keychain"

        store = self._read_file_store()
        if os.name == "nt" and self.allow_os_keyring and shutil.which("powershell"):
            # Best-effort Windows DPAPI protection via CurrentUser scope when available.
            ps = (
                "$sec = ConvertTo-SecureString -String $env:HG_SEC_IN -AsPlainText -Force; "
                "ConvertFrom-SecureString $sec"
            )
            env = dict(os.environ, HG_SEC_IN=clean)
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps],
                env=env,
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
                **windows_no_window_kwargs(),
            )
            if proc.returncode == 0 and proc.stdout.strip():
                store[key_id] = "dpapi:" + proc.stdout.strip()
                self._write_file_store(store)
                return "windows-dpapi"

        store[key_id] = clean
        self._write_file_store(store)
        return "private-file"

    def _remove_file_key(self, key_id: str) -> None:
        store = self._read_file_store()
        if key_id in store:
            store.pop(key_id, None)
            self._write_file_store(store)

    def get_secret(self, key_id: str) -> str:
        """Retrieve plaintext secret for internal API dispatch only."""
        if self._linux_keyring_available():
            proc = subprocess.run(
                ["secret-tool", "lookup", "service", self.SERVICE_NAME, "key_id", key_id],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return proc.stdout.strip()

        if self._macos_keyring_available():
            proc = subprocess.run(
                ["security", "find-generic-password", "-s", self.SERVICE_NAME, "-a", key_id, "-w"],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return proc.stdout.strip()

        raw = self._read_file_store().get(key_id, "")
        if raw.startswith("dpapi:"):
            if os.name == "nt" and shutil.which("powershell"):
                enc = raw[len("dpapi:") :]
                ps = (
                    "$sec = ConvertTo-SecureString $env:HG_SEC_ENC; "
                    "[Runtime.InteropServices.Marshal]::PtrToStringAuto("
                    "[Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))"
                )
                env = dict(os.environ, HG_SEC_ENC=enc)
                proc = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", ps],
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=8,
                    check=False,
                    **windows_no_window_kwargs(),
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    return proc.stdout.strip()
            raise RuntimeError(f"Unable to decrypt DPAPI-protected secret for '{key_id}'.")
        return raw

    def delete_secret(self, key_id: str) -> None:
        """Remove stored secret from both OS keyring and local file store."""
        if self._linux_keyring_available():
            subprocess.run(
                ["secret-tool", "clear", "service", self.SERVICE_NAME, "key_id", key_id],
                capture_output=True,
                timeout=8,
                check=False,
            )
        if self._macos_keyring_available():
            subprocess.run(
                ["security", "delete-generic-password", "-s", self.SERVICE_NAME, "-a", key_id],
                capture_output=True,
                timeout=8,
                check=False,
            )
        store = self._read_file_store()
        if key_id in store:
            store.pop(key_id, None)
            self._write_file_store(store)
