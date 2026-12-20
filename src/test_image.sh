#!/bin/bash
set -euo pipefail

: "${UBUNTU_VERSION:?UBUNTU_VERSION is required}"
: "${PYTHON_VERSION:?PYTHON_VERSION is required}"
: "${DOCKERHUB_USERNAME:?DOCKERHUB_USERNAME is required}"

UBUNTU_ADJECTIVE=$(bash src/ubuntu_adjective.sh --ubuntu="${UBUNTU_VERSION}")
ARCH_SUFFIX=""
run_args=()
if [[ -n "${ARCH:-}" ]]; then
  ARCH_SUFFIX="-${ARCH}"
  run_args+=(--platform "linux/${ARCH}")
fi
IMAGE_TAG="${PYTHON_VERSION}${ARCH_SUFFIX}"

docker run --rm -i \
  "${run_args[@]}" \
  --env PYTHON_VERSION \
  --env UBUNTU_VERSION \
  --env ARCH \
  --env "OPENSSL_VERSION=${OPENSSL_VERSION:-4.1.1}" \
  "${DOCKERHUB_USERNAME}/${UBUNTU_ADJECTIVE}-python:${IMAGE_TAG}" \
  python3 < src/test_image.py
