#!/usr/bin/env python3
# Copyright 2026 zmour
# SPDX-License-Identifier: Apache-2.0
"""Builds dist/otel_log_compact_for_splunk-<version>.tgz with the app files only."""
import configparser
import os
import tarfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = "otel_log_compact_for_splunk"
INCLUDE = ["app.manifest", "LICENSE", "NOTICE", "README.md", "bin", "default", "lib", "metadata", "static", "appserver"]


def version():
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.read(os.path.join(ROOT, "default", "app.conf"))
    return cp["launcher"]["version"]


def clean(info):
    info.uid = info.gid = 0
    info.uname = info.gname = "root"
    if info.isdir():
        info.mode = 0o755
    else:
        info.mode = 0o755 if info.name.startswith(f"{APP}/bin/") and info.name.endswith(".py") else 0o644
    if "__pycache__" in info.name or info.name.endswith(".pyc"):
        return None
    return info


def main():
    out = os.path.join(ROOT, "dist", f"{APP}-{version()}.tgz")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with tarfile.open(out, "w:gz", format=tarfile.PAX_FORMAT) as tar:
        for name in INCLUDE:
            tar.add(os.path.join(ROOT, name), arcname=f"{APP}/{name}", filter=clean)
    print(out)


if __name__ == "__main__":
    main()
