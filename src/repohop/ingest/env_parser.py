from pathlib import Path
import re


def env_keys(path: Path) -> list[str]:
    name = path.name.lower()
    if name.startswith(".env") or name == ".env":
        keys: list[str] = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if "=" in stripped:
                key = stripped.split("=", 1)[0].strip()
                if key:
                    keys.append(key)
        return keys
    if path.suffix.lower() in {".yaml", ".yml"}:
        keys = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            match = re.match(r"^([A-Za-z_][A-Za-z0-9_.-]*):(?:\s|$)", line)
            if match:
                keys.append(match.group(1))
        return keys
    return []
