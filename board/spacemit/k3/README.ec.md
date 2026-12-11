# EC firmware releases

`ec_bundle.py` fetches the pinned K3 EC bundle for packaging. Python 3
is the only host dependency. Packaging downloads the pinned archive `ec.1.0.0.tar.xz`, whose root is `ec.1.0.0/` and which contains:

- `ec.bin`: the multi-board `K3ECBND1` bundle used by Fastboot;
- `ec-<board>.bin`: raw APROM images used by Linux update tools;
- `manifest.json`: file hashes, board IDs, firmware versions and the separate
  `uboot_models` and `linux_models` exact-match mappings.

The initial production release is `1.0.0`, using the formal V00.24 Pico/DEB1
firmware. Its default input URL is
`https://archive.spacemit.com/buildroot/dl/ec`.

The EC source repository (`hummingbird/ec_csce2010`) provides the
`Tool/Release` tools for release creation and verification. Packaging
verifies the complete archive SHA-256 before reading it, then streams only its
single expected regular `ec.1.0.0/ec.bin` member without extracting the archive.

## Buildroot Docker

Plain URLs and local paths can be passed as make variables:

```sh
make BATCH_MODE=1 k3-build \
     EC_FIRMWARE_BASE_URL=https://example/buildroot/dl/ec \
     EC_FIRMWARE_RELEASE=1.0.0 \
     EC_ARCHIVE_SHA256=<archive-sha256>
```

Signed URLs must not be passed as make variables: `MAKEOVERRIDES` is expanded
by a shell and `&` would become a control operator. Pass a signed base URL
only through the host environment and explicitly forward it to Docker:

```sh
EC_FIRMWARE_BASE_URL='https://example/ec?token=one&signature=two' \
DOCKER_OPTS='-e EC_FIRMWARE_BASE_URL' \
make BATCH_MODE=1 k3-build \
     EC_FIRMWARE_RELEASE=1.0.0 \
     EC_ARCHIVE_SHA256=<archive-sha256>
```

Environment variables are not a secret store. URLs can remain visible in the
host/container environment and interactive shell history.

The default buildroot cache is below the build output. If
`EC_FIRMWARE_CACHE_DIR` is overridden, use an absolute path visible inside
the container, below `/build` or `/k3`. `EC_OFFLINE=1` uses only that cache.

## Fetch without packing

Fetch only the Fastboot bundle:

```sh
python3 ec_bundle.py fetch \
    --base-url /path/to/mirror --release 1.0.0 \
    --archive-sha256 <archive-sha256> \
    --cache-dir /path/to/cache --output /path/to/ec.bin
```

Internal and external mirrors must carry the identical archive and hash.
Never silently switch mirrors or releases after a failure.
