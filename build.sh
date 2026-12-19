#!/usr/bin/env bash
set -euo pipefail
export PATH=/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
cd /opt/inputs
if (( EUID == 0 )); then
    export DEBIAN_FRONTEND=noninteractive
    if [[ ! -e /opt/deps.ok ]]; then
        apt-get -o Acquire::Retries=3 update
        apt-get -o Acquire::Retries=3 install -y --no-install-recommends \
            ca-certificates curl git build-essential musl-tools pkg-config python3 \
            libssl-dev unzip zip file time xz-utils zstd patch
        touch /opt/deps.ok
    fi
    id builder >/dev/null 2>&1 || useradd -m -s /bin/bash builder
    install -m755 bazelisk-linux-amd64 /usr/local/bin/bazel
    install -m755 rustup-init /usr/local/bin/rustup-init
    chmod -R a+rX /opt/inputs
    chown -R builder:builder /opt/inputs/source.git
    exec runuser -u builder -- env -i HOME=/home/builder USER=builder LANG=C.UTF-8 \
        PATH="$PATH" bash /opt/inputs/build.sh
fi

cd "$HOME"
export PATH="$HOME/.cargo/bin:$PATH"
rev=3237c1496bb7566637d2bacf51c67d8c984d4e56
expected=f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0
if [[ ! -d src/.git ]]; then
    git -c safe.directory=/opt/inputs/source.git clone --no-local /opt/inputs/source.git src
fi
test "$(git -C src rev-parse HEAD)" = "$rev"
git -C src diff --quiet HEAD --
if [[ ! -x .cargo/bin/rustup ]]; then
    rustup-init -y --profile minimal --no-modify-path --default-toolchain none
fi
(cd src/antt && rustup target add x86_64-unknown-linux-musl && rustc -V)
cd src/rattle
free -h
df -h .
grep -q -w avx2 /proc/cpuinfo
allowed=$(python3 -c 'import os; print(",".join(map(str,sorted(os.sched_getaffinity(0))[:6])))')
if [[ ! -e "$HOME/bootstrap.ok" ]]; then
    if [[ -e build/rattle || -e build/stage1 ]]; then
        echo 'Previous attempt exists. Inspect before reusing or moving it.' >&2
        exit 21
    fi
    date -Is
    echo "Starting bootstrap on CPUs $allowed"
    JOBS=2 CARGO_BUILD_JOBS=4 /usr/bin/time -v taskset -c "$allowed" ./bootstrap.sh
    touch "$HOME/bootstrap.ok"
fi
sha256sum build/rattle
printf '%s  build/rattle\n' "$expected" | sha256sum --check -
date -Is
echo 'Checking hello via verified cat'
actual=$(printf 'hello\n' | bazel run --jobs=3 //tests/programs/cat)
test "$actual" = hello
echo 'Verified cat passed'
status=0
suite() {
    local label=$1 rc=0
    shift
    echo "Starting $label at $(date -Is)"
    /usr/bin/time -v bazel test --jobs=3 --local_test_jobs=2 "$@" || rc=$?
    echo "$label exit=$rc at $(date -Is)"
    if (( rc != 0 )); then status=1; fi
}
suite tests --define checked=off //...
suite compiler //compiler:proved //compiler:verdicts
exit "$status"
