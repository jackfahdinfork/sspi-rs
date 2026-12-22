"""Verify SSPI resolution outside its workspace (Python 3.11+)."""

import json
import re
import subprocess
import tempfile
import tomllib
from pathlib import Path

root = Path.cwd()
patches = tomllib.loads((root / "Cargo.toml").read_text())["patch"]["crates-io"]
picky = patches["picky"]
source = f"git+{picky['git']}?rev={picky['rev']}#{picky['rev']}"
family = ("picky", "picky-asn1", "picky-asn1-der", "picky-asn1-x509")

# Cargo only applies patches declared by the consuming workspace.
manifest = f"""
[workspace]

[package]
name = "sspi-consumer"
version = "0.0.0"
edition = "2024"

[dependencies]
sspi = {{ path = {json.dumps(str(root))}, default-features = false, features = ["scard"] }}
aes-gcm = "0.11"

[patch.crates-io]
"""
for name in family:
    patch = patches[name]
    fields = ", ".join(f"{key} = {json.dumps(value)}" for key, value in patch.items())
    manifest += f"{name} = {{ {fields} }}\n"

with tempfile.TemporaryDirectory() as directory:
    consumer = Path(directory)
    (consumer / "Cargo.toml").write_text(manifest)
    (consumer / "src").mkdir()
    (consumer / "src/main.rs").write_text("fn main() {}\n")
    subprocess.run(["cargo", "check", "--manifest-path", consumer / "Cargo.toml"], check=True)
    packages = tomllib.loads((consumer / "Cargo.lock").read_text())["package"]

for name in ("sspi", "aes-gcm", *family):
    matches = [p for p in packages if p["name"] == name]
    if len(matches) != 1:
        raise SystemExit(f"Expected exactly one {name}, found {len(matches)}")
    package = matches[0]
    if name in family and package.get("source") != source:
        raise SystemExit(f"{name} must resolve from {source}")
    if name == "aes-gcm" and not re.fullmatch(r"0\.11\.\d+", package["version"]):
        raise SystemExit("Expected stable aes-gcm 0.11.x")
