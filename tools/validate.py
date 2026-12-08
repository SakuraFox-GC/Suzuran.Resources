#!/usr/bin/env python3
"""Validate a generated release, including the immutable URL and byte hash."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from .generate import SERVERS, MAX_RESOURCE_BYTES, InvalidSource, asset_name, json_bytes, manifest_for, validate_resources
except ImportError:
    from generate import SERVERS, MAX_RESOURCE_BYTES, InvalidSource, asset_name, json_bytes, manifest_for, validate_resources


def validate_asset(directory: Path, repository: str, server: str) -> dict:
    resource_path = directory / asset_name("resources", server)
    if resource_path.stat().st_size > MAX_RESOURCE_BYTES:
        raise InvalidSource(f"{resource_path.name} exceeds the 32 MiB download limit")
    data = resource_path.read_bytes()
    resources = json.loads(data)
    validate_resources(resources)
    if resources.get("server", "cn") != server:
        raise InvalidSource(f"{resource_path.name}: server does not match filename")
    if json_bytes(resources) != data:
        raise InvalidSource(f"{resource_path.name} is not in canonical format")
    manifest = json.loads((directory / asset_name("manifest", server)).read_bytes())
    if not isinstance(manifest, dict):
        raise InvalidSource("manifest must be an object")
    expected = manifest_for(data, resources["sourceCommit"], repository,
                            tile_source_commit=resources.get("tileSourceCommit"), server=server,
                            server_versions=manifest.get("serverVersions"))
    legacy = None
    if "tileMaps" not in resources and "server" not in resources:
        legacy = {**expected, "resourceVersion": resources["sourceCommit"],
                  "resourcesUrl": f"https://github.com/{repository}/releases/download/maa-{resources['sourceCommit']}/resources.json"}
    if (type(manifest.get("schemaVersion")) is not int or
            manifest != expected and (legacy is None or manifest != legacy)):
        raise InvalidSource("manifest schema, SHA-256, commit or immutable URL mismatch")
    print(f"Validated {len(resources['cards'])} cards, {len(resources['stages'])} stages, "
          f"{len(resources.get('tileMaps', []))} tile maps, "
          f"server {server}, "
          f"source {resources['sourceCommit']}")
    return manifest


def validate_bundle(directory: Path, repository: str) -> None:
    servers = [server for server in SERVERS if any(
        (directory / asset_name(kind, server)).exists() for kind in ("resources", "manifest"))]
    if not servers:
        raise InvalidSource("no server assets found")
    manifests = {server: validate_asset(directory, repository, server) for server in servers}
    for manifest in manifests.values():
        versions = manifest.get("serverVersions")
        if versions is None:
            continue
        if set(manifests) != set(SERVERS):
            raise InvalidSource("multi-server release is missing server assets")
        if versions != {server: item["sha256"] for server, item in manifests.items()}:
            raise InvalidSource("serverVersions do not match the generated server assets")
        if any(item.get("serverVersions") != versions or
               item["sourceCommit"] != manifest["sourceCommit"] or
               item.get("tileSourceCommit") != manifest.get("tileSourceCommit")
               for item in manifests.values()):
            raise InvalidSource("server manifests must describe the same release and sources")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--repository", default="SakuraFox-GC/Suzuran.Resources")
    args = parser.parse_args()
    try:
        validate_bundle(args.directory, args.repository)
    except (InvalidSource, ValueError, OSError) as exc:
        parser.exit(1, f"validation failed: {exc}\n")


if __name__ == "__main__":
    main()
