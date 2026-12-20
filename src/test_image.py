"""Check image versions, OpenSSL linkage, native modules, and certificate trust."""

import importlib
import os
import platform
import ssl
import subprocess
import sys

if __name__ == "__main__":
    python_version = platform.python_version()
    os_release = platform.freedesktop_os_release()
    ubuntu_version = os_release["VERSION_ID"]
    assert python_version == os.environ["PYTHON_VERSION"], python_version
    assert os_release["ID"] == "ubuntu", os_release["ID"]
    assert ubuntu_version == os.environ["UBUNTU_VERSION"], ubuntu_version
    expected_machine = {"amd64": "x86_64", "arm64": "aarch64"}.get(os.environ.get("ARCH"))
    if expected_machine:
        assert platform.machine() == expected_machine, platform.machine()

    openssl = subprocess.run(
        ["openssl", "version"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    cli_version, _, library_version = openssl.partition(" (Library: ")
    assert cli_version == ssl.OPENSSL_VERSION, (openssl, ssl.OPENSSL_VERSION)
    if library_version:
        assert library_version.removesuffix(")") == ssl.OPENSSL_VERSION
    if os.environ.get("OPENSSL_VERSION"):
        assert ssl.OPENSSL_VERSION.split()[1] == os.environ["OPENSSL_VERSION"], openssl

    # Catch missing shared libraries in the final stage, including _hashlib.
    for module in (
        "_decimal",
        "_hashlib",
        "bz2",
        "ctypes",
        "curses",
        "dbm.gnu",
        "lzma",
        "readline",
        "sqlite3",
        "zlib",
    ):
        importlib.import_module(module)
    if sys.version_info >= (3, 14):
        from compression import zstd

        assert zstd.decompress(zstd.compress(b"image smoke test")) == b"image smoke test"

    assert ssl.create_default_context().get_ca_certs(), "The OS trust store is empty"
    assert ssl.HAS_TLSv1_2 and ssl.HAS_TLSv1_3, "TLS 1.2 and 1.3 must be available"
    subprocess.run([sys.executable, "-m", "pip", "--version"], check=True)
    print(
        f"Python {python_version} "
        f"on Ubuntu {ubuntu_version} ({platform.machine()}): {openssl}"
    )
