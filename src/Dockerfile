ARG UBUNTU_VERSION

FROM ubuntu:${UBUNTU_VERSION} AS base_image
RUN apt-get update && \
  DEBIAN_FRONTEND=noninteractive apt-get dist-upgrade -y && \
  DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    bzip2 \
    ca-certificates \
    curl \
    libffi8 \
    libgdbm6t64 \
    liblzma5 \
    libmpdec4 \
    libncursesw6 \
    libnss3 \
    libreadline8t64 \
    libzstd1 \
    sqlite3 \
    tzdata \
    wget \
    zlib1g && \
  rm -rf /var/lib/apt/lists/*

FROM base_image AS building_image
SHELL ["/bin/bash", "-e", "-o", "pipefail", "-c"]
RUN apt-get update && \
  DEBIAN_FRONTEND=noninteractive apt-get install -y \
    build-essential \
    libbz2-dev \
    libffi-dev \
    libgdbm-dev \
    liblzma-dev \
    libmpdec-dev \
    libncurses-dev \
    libnss3-dev \
    libreadline-dev \
    libsqlite3-dev \
    libtext-template-perl \
    libzstd-dev \
    perl \
    pkg-config \
    zlib1g-dev && \
  rm -rf /var/lib/apt/lists/*

ARG OPENSSL_VERSION="4.1.1"
ARG QUICK_BUILD="false"
ARG PY_VERSION
COPY src/source-checksums.sha256 /tmp/source-checksums.sha256

# Source directories omit prerelease suffixes, e.g. 3.16.0a1 -> 3.16.0.
RUN BASE_PYTHON_VERSION="${PY_VERSION%%[a-zA-Z]*}"; \
  PYTHON_ARCHIVE="Python-${PY_VERSION}.tgz"; \
  OPENSSL_ARCHIVE="openssl-${OPENSSL_VERSION}.tar.gz"; \
  wget -nv -O "${PYTHON_ARCHIVE}" "https://www.python.org/ftp/python/${BASE_PYTHON_VERSION}/${PYTHON_ARCHIVE}"; \
  wget -nv -O "${OPENSSL_ARCHIVE}" "https://github.com/openssl/openssl/releases/download/openssl-${OPENSSL_VERSION}/${OPENSSL_ARCHIVE}"; \
  for archive in "${PYTHON_ARCHIVE}" "${OPENSSL_ARCHIVE}"; do \
    checksum=$(awk -v archive="${archive}" '$2 == archive' /tmp/source-checksums.sha256); \
    if [ -n "${checksum}" ]; then \
      printf '%s\n' "${checksum}" | sha256sum --check --strict; \
    else \
      echo "No pinned checksum for ${archive}" >&2; \
    fi; \
    tar -xzf "${archive}"; \
    rm "${archive}"; \
  done

WORKDIR /openssl-${OPENSSL_VERSION}
# Make sure to use RPATH as specified at
# https://wiki.openssl.org/index.php/Compilation_and_Installation#Using_RPATHs
RUN ./Configure shared -Wl,-rpath=/usr/local/ssl/lib64:/usr/local/lib -Wl,--enable-new-dtags --prefix=/usr/local/ssl --openssldir=/usr/local/ssl --libdir=lib64
RUN make --quiet -j "$(nproc)"
RUN if [ ! "${QUICK_BUILD}" = true ] ; then make test; fi
RUN make --quiet install

WORKDIR /Python-${PY_VERSION}
# Make sure the env variable are correctly set for Python to be able
# to link and compile against openSSL.
ENV LDFLAGS="-L/usr/local/ssl/lib64/ -Wl,-rpath=/usr/local/ssl/lib64:/usr/local/lib"
ENV LD_LIBRARY_PATH="/usr/local/ssl/lib64/"
ENV CPPFLAGS="-I/usr/local/ssl/include"
ENV PKG_CONFIG_PATH="/usr/local/ssl/lib64/pkgconfig"

# OpenSSL 4 removed fixed-version TLS methods referenced by older CPython releases.
# Python 3.14.11 and 3.15.3 include upstream OpenSSL 4 TLS compatibility fixes.
# https://github.com/python/cpython/issues/146207
RUN if [ "${OPENSSL_VERSION%%.*}" -ge 4 ]; then \
    case "${PY_VERSION}" in \
      3.13.*|3.14.[0-9]|3.14.10|3.14.0[a-z]*) export CPPFLAGS="${CPPFLAGS} -DOPENSSL_NO_SSL3 -DOPENSSL_NO_TLS1_METHOD -DOPENSSL_NO_TLS1_1_METHOD -DOPENSSL_NO_TLS1_2_METHOD" ;; \
    esac; \
  fi && \
  if [ "${QUICK_BUILD}" = true ] ; then OPTIMIZATION="" ; else OPTIMIZATION="--enable-optimizations --with-lto"; fi && \
  ./configure \
  --with-openssl=/usr/local/ssl \
  --enable-loadable-sqlite-extensions \
  --enable-shared \
  --with-openssl-rpath=/usr/local/ssl/lib64 \
  ${OPTIMIZATION}
RUN make --quiet -j "$(nproc)"
RUN make --quiet altinstall
# We make sure to remove all the fluff
# recipe taken from the official image https://github.com/docker-library/python/
RUN find /usr/local -depth \
  \( \
  \( -type d -a \( -name test -o -name tests -o -name idle_test \) \) \
  -o \
  \( -type f -a \( -name '*.pyc' -o -name '*.pyo' \) \) \
  \) -exec rm -rf '{}' +;
# We also remove the headers and doc for openSSL as they are no longer needed.
RUN rm -rf /usr/local/ssl/share /usr/local/ssl/include

FROM base_image
COPY --from=building_image /usr/local/ /usr/local/
ARG PY_VERSION
ARG CREATION_COMMIT_SHA
ENV CREATION_COMMIT_SHA=${CREATION_COMMIT_SHA}
# OpenSSL looks into $OPENSSLDIR/certs as CA trust store. By default this is
# empty, and installing ca-certificates with apt-get populates it in the system
# openssl at /etc/ssl/certs/. Link both the certificate directory and bundle
# so Python can load the OS trust store by default.
RUN rm -rf /usr/local/ssl/certs && \
  ln -s /etc/ssl/certs/ /usr/local/ssl/certs && \
  ln -sf /etc/ssl/certs/ca-certificates.crt /usr/local/ssl/cert.pem && \
  ldconfig

WORKDIR /usr/local/bin/
RUN ln -s python${PY_VERSION%.*} python \
  && ln -s python${PY_VERSION%.*} python3 \
  && ln -s /usr/local/ssl/bin/openssl openssl
CMD ["/usr/local/bin/python3"]
