#!/usr/bin/env bash
# One-command build for CanvasForge.
# Runs the test suite, builds sdist + wheel, and writes SHA256 checksums.
set -euo pipefail

cd "$(dirname "$0")"

echo "==> [1/4] Running unit tests"
python3 -m unittest discover -s tests

echo "==> [2/4] Cleaning previous build artifacts"
rm -rf build dist *.egg-info releases

echo "==> [3/4] Building source distribution and wheel"
python3 -m pip install --quiet --disable-pip-version-check build 2>/dev/null || true
python3 -m build --sdist --wheel --outdir dist 2>/dev/null || {
    echo "    'build' module unavailable; falling back to setuptools directly"
    python3 setup.py sdist bdist_wheel 2>/dev/null || python3 setup.py sdist
}

echo "==> [4/4] Writing SHA256 checksums"
mkdir -p releases
cp dist/* releases/ 2>/dev/null || true
(
    cd dist
    sha256sum * > SHA256SUMS.txt 2>/dev/null || shasum -a 256 * > SHA256SUMS.txt
)

echo "==> Build complete. Artifacts in ./dist and ./releases"
ls -lh dist
cat dist/SHA256SUMS.txt
