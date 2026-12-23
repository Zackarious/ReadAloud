#!/usr/bin/env bash
# build_appimage.sh - Builds a standalone Linux x86_64 AppImage for ReadAloud
# and creates a multi-volume split zip to adhere to GitHub release upload limits.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

VERSION="1.9.7"
APP_NAME="ReadAloud"
APPDIR="${REPO_ROOT}/build-appimage/AppDir"
DIST_DIR="${REPO_ROOT}/dist"
APPIMAGE_NAME="${APP_NAME}-${VERSION}-linux-x86_64.AppImage"
ZIP_SPLIT_NAME="${APPIMAGE_NAME}.zip"

echo "=== Building ${APP_NAME} v${VERSION} Linux x86_64 AppImage ==="

# 1. Clean previous builds
rm -rf "${REPO_ROOT}/build-appimage"
mkdir -p "${APPDIR}/usr/bin"
mkdir -p "${APPDIR}/usr/share"
mkdir -p "${APPDIR}/usr/lib"
mkdir -p "${DIST_DIR}"

# 2. Compile GLib GResource Bundle
echo "[1/7] Compiling GLib resource bundle..."
glib-compile-resources "${REPO_ROOT}/src/readaloud.gresource.xml" \
    --target="${REPO_ROOT}/src/readaloud.gresource" \
    --sourcedir="${REPO_ROOT}/src"

# 3. Configure and install application into AppDir
echo "[2/7] Configuring Meson build for AppDir..."
BUILD_MESON="${REPO_ROOT}/build-appimage/meson-build"
meson setup "${BUILD_MESON}" "${REPO_ROOT}" --prefix=/usr --buildtype=release
ninja -C "${BUILD_MESON}"
DESTDIR="${APPDIR}" ninja -C "${BUILD_MESON}" install

# 4. Bundle Self-Contained CPython 3.12 Runtime & Dependencies
# Bundling the Python interpreter, standard library, PyGObject bindings, and
# C-extensions inside AppDir ensures the AppImage runs identically on distros
# with any host Python version (e.g. Fedora / Ultramarine Python 3.14/3.15,
# Debian 13 Python 3.13, Arch Linux) even when pip or numpy is absent on host.
echo "[3/7] Bundling self-contained Python runtime..."
PY_VER=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
PY_BIN=$(command -v "python${PY_VER}" || command -v python3)
cp -L "${PY_BIN}" "${APPDIR}/usr/bin/python${PY_VER}"
chmod 0755 "${APPDIR}/usr/bin/python${PY_VER}"
ln -sf "python${PY_VER}" "${APPDIR}/usr/bin/python3"
ln -sf "python${PY_VER}" "${APPDIR}/usr/bin/python"

# Copy standard library (including lib-dynload C-extensions)
mkdir -p "${APPDIR}/usr/lib/python${PY_VER}"
cp -a "/usr/lib/python${PY_VER}/." "${APPDIR}/usr/lib/python${PY_VER}/"
rm -rf "${APPDIR}/usr/lib/python${PY_VER}/test" \
       "${APPDIR}/usr/lib/python${PY_VER}/tests" \
       "${APPDIR}/usr/lib/python${PY_VER}/idlelib" \
       "${APPDIR}/usr/lib/python${PY_VER}/tkinter" \
       "${APPDIR}/usr/lib/python${PY_VER}/turtledemo" \
       "${APPDIR}/usr/lib/python${PY_VER}/config-"* 2>/dev/null || true

SITE_PACKAGES="${APPDIR}/usr/lib/python${PY_VER}/site-packages"
mkdir -p "${SITE_PACKAGES}"

# Copy PyGObject (gi) and PyCairo bindings matching this bundled CPython ABI
for sys_dist in "/usr/lib/python3/dist-packages" "/usr/lib/python${PY_VER}/dist-packages" "/usr/lib64/python${PY_VER}/site-packages"; do
    if [ -d "${sys_dist}" ]; then
        for pkg in gi pygtkcompat cairo; do
            if [ -d "${sys_dist}/${pkg}" ] && [ ! -d "${SITE_PACKAGES}/${pkg}" ]; then
                cp -a "${sys_dist}/${pkg}" "${SITE_PACKAGES}/"
            fi
        done
    fi
done

# Copy libpython shared library if dynamically linked, plus cross-distro fallback SONAMEs
# (kept in usr/lib/fallback at the END of LD_LIBRARY_PATH so host GTK4/GLib/Wayland/Mesa always take precedence)
mkdir -p "${APPDIR}/usr/lib/fallback"
for libdir in /usr/lib/x86_64-linux-gnu /lib/x86_64-linux-gnu /usr/lib64 /lib64; do
    [ -d "${libdir}" ] || continue
    for pat in "libpython${PY_VER}*.so*"; do
        for f in ${libdir}/${pat}; do
            [ -e "$f" ] && cp -a "$f" "${APPDIR}/usr/lib/" || true
        done
    done
    for pat in \
        "libssl.so.3*" \
        "libcrypto.so.3*" \
        "libbz2.so.1.0*" \
        "libcrypt.so.1*" \
        "libmpdec.so.*" \
        "libffi.so.8*" \
        "libexpat.so.1*" \
        "libgirepository-1.0.so.1*" \
        "libespeak-ng.so.1*" \
        "libmp3lame.so.0*" \
        "libportaudio.so.2*"; do
        for f in ${libdir}/${pat}; do
            [ -e "$f" ] && cp -a "$f" "${APPDIR}/usr/lib/fallback/" || true
        done
    done
done

echo "[4/7] Installing Piper and speech modules into bundled site-packages..."
BUILD_VENV="${REPO_ROOT}/build-appimage/pip-venv"
python3 -m venv "${BUILD_VENV}"
"${BUILD_VENV}/bin/pip" install --no-cache-dir \
    "piper-tts>=1.2.0" \
    "onnxruntime>=1.16.0" \
    "sounddevice>=0.4.6" \
    "numpy>=1.24.0" \
    "pathvalidate>=3.3.1" \
    "pypdf>=3.0.0" \
    "beautifulsoup4>=4.11.0" \
    "requests>=2.28.0"
cp -a "${BUILD_VENV}/lib/python${PY_VER}/site-packages/." "${SITE_PACKAGES}/"
rm -rf "${SITE_PACKAGES}/pip" "${SITE_PACKAGES}/pip-"*.dist-info \
       "${SITE_PACKAGES}/setuptools" "${SITE_PACKAGES}/setuptools-"*.dist-info \
       "${SITE_PACKAGES}/wheel" "${SITE_PACKAGES}/wheel-"*.dist-info \
       "${BUILD_VENV}" 2>/dev/null || true

# Ensure readaloud entrypoint script uses env python3 rather than absolute /usr/bin/python3
if [ -f "${APPDIR}/usr/bin/readaloud" ]; then
    sed -i '1s|^#!.*|#!/usr/bin/env python3|' "${APPDIR}/usr/bin/readaloud"
fi

# Strip bytecode caches from bundled Python runtime
find "${APPDIR}/usr/lib/python${PY_VER}" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find "${APPDIR}/usr/lib/python${PY_VER}" -type f -name "*.pyc" -delete 2>/dev/null || true

# 5. Bundle offline neural voice models
echo "[5/7] Bundling Piper offline neural voice models..."
MODELS_DEST="${APPDIR}/usr/share/readaloud/models"
mkdir -p "${MODELS_DEST}"
if [ -d "${REPO_ROOT}/models" ]; then
    cp -r "${REPO_ROOT}/models/"* "${MODELS_DEST}/"
fi

# 6. Create AppRun and Desktop Integration
echo "[6/7] Creating AppRun and desktop integration files..."
cat << 'EOF' > "${APPDIR}/AppRun"
#!/bin/sh
SELF=$(readlink -f "$0")
HERE=${SELF%/*}

export APPDIR="${HERE}"
export PATH="${HERE}/usr/bin:${PATH}"
export LD_LIBRARY_PATH="${HERE}/usr/lib${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}:${HERE}/usr/lib/fallback"
export XDG_DATA_DIRS="${HERE}/usr/share:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
export GSETTINGS_SCHEMA_DIR="${HERE}/usr/share/glib-2.0/schemas${GSETTINGS_SCHEMA_DIR:+:${GSETTINGS_SCHEMA_DIR}}"

# Discover GObject Introspection typelibs across Debian/Ubuntu, Fedora/Ultramarine (lib64), and Arch
TYPELIB_DIRS=""
for d in \
    /usr/lib64/girepository-1.0 \
    /usr/lib/x86_64-linux-gnu/girepository-1.0 \
    /usr/lib/girepository-1.0 \
    /usr/local/lib/girepository-1.0 \
    "${HERE}/usr/lib/girepository-1.0"; do
    if [ -d "$d" ]; then
        TYPELIB_DIRS="${TYPELIB_DIRS:+${TYPELIB_DIRS}:}$d"
    fi
done
if [ -n "${TYPELIB_DIRS}" ]; then
    export GI_TYPELIB_PATH="${TYPELIB_DIRS}${GI_TYPELIB_PATH:+:${GI_TYPELIB_PATH}}"
fi

# Ensure OpenSSL CA bundle resolves across Fedora/Ultramarine, Debian/Ubuntu, Arch, and openSUSE
if [ -z "${SSL_CERT_FILE:-}" ]; then
    for cert_cand in \
        /etc/ssl/certs/ca-certificates.crt \
        /etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem \
        /etc/ssl/cert.pem \
        /etc/pki/tls/certs/ca-bundle.crt; do
        if [ -f "${cert_cand}" ]; then
            export SSL_CERT_FILE="${cert_cand}"
            break
        fi
    done
fi

# Use the bundled self-contained Python runtime inside AppDir (completely isolated from host Python ABI)
BUNDLED_PY=$(find "${HERE}/usr/bin" -maxdepth 1 -name "python3.*" ! -name "*-config" | head -n 1)
if [ -n "${BUNDLED_PY}" ] && [ -x "${BUNDLED_PY}" ]; then
    PY_NAME=$(basename "${BUNDLED_PY}")
    PY_SITE="${HERE}/usr/lib/${PY_NAME}/site-packages"
    export PYTHONHOME="${HERE}/usr"
    export PYTHONNOUSERSITE=1

    # Allow optional user-installed CUDA onnxruntime-gpu ONLY when matching the exact bundled Python ABI
    USER_CUDA_SITE="${HOME}/.local/lib/${PY_NAME}/site-packages"
    if [ -f "${USER_CUDA_SITE}/onnxruntime/capi/libonnxruntime_providers_cuda.so" ]; then
        export PYTHONPATH="${USER_CUDA_SITE}:${PY_SITE}:${HERE}/usr/share/readaloud"
    else
        export PYTHONPATH="${PY_SITE}:${HERE}/usr/share/readaloud"
    fi

    ESPEAK_DIR="${PY_SITE}/piper/espeak-ng-data"
    if [ -d "${ESPEAK_DIR}" ]; then
        export ESPEAK_DATA_PATH="${ESPEAK_DIR}"
    fi

    exec "${BUNDLED_PY}" "${HERE}/usr/bin/readaloud" "$@"
fi

# Legacy fallback if bundled interpreter is absent
exec "${HERE}/usr/bin/readaloud" "$@"
EOF
chmod +x "${APPDIR}/AppRun"

# Copy desktop metadata and generate PNG icon for AppDir
cp "${REPO_ROOT}/data/im.zackarious.ReadAloud.desktop" "${APPDIR}/im.zackarious.ReadAloud.desktop"
cp "${REPO_ROOT}/data/im.zackarious.ReadAloud.desktop" "${APPDIR}/readaloud.desktop"
cp "${REPO_ROOT}/data/icons/hicolor/scalable/apps/im.zackarious.ReadAloud.svg" "${APPDIR}/im.zackarious.ReadAloud.svg"

# Generate 256x256 PNG for .DirIcon (appimagetool requires PNG .DirIcon)
python3 -c "import gi; gi.require_version('GdkPixbuf', '2.0'); from gi.repository import GdkPixbuf; pb = GdkPixbuf.Pixbuf.new_from_file_at_scale('${REPO_ROOT}/data/icons/hicolor/scalable/apps/im.zackarious.ReadAloud.svg', 256, 256, True); pb.savev('${APPDIR}/im.zackarious.ReadAloud.png', 'png', [], []); pb.savev('${APPDIR}/.DirIcon', 'png', [], [])" || true

# 7. Package AppImage using appimagetool
echo "[7/7] Generating AppImage..."
chmod -R a+rX "${APPDIR}"
chmod a+rx "${APPDIR}/AppRun"
if ! command -v appimagetool >/dev/null 2>&1; then
    echo "Downloading appimagetool..."
    curl -sSL -o /tmp/appimagetool "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
    chmod +x /tmp/appimagetool
    APPIMAGETOOL="/tmp/appimagetool"
else
    APPIMAGETOOL="appimagetool"
fi

ARCH=x86_64 "${APPIMAGETOOL}" --no-appstream "${APPDIR}" "${DIST_DIR}/${APPIMAGE_NAME}" || {
    echo "Notice: Falling back to appimagetool extraction mode..."
    (
        cd /tmp
        "${APPIMAGETOOL}" --appimage-extract
    )
    ARCH=x86_64 /tmp/squashfs-root/AppRun --no-appstream "${APPDIR}" "${DIST_DIR}/${APPIMAGE_NAME}"
}

chmod +x "${DIST_DIR}/${APPIMAGE_NAME}"
echo "=== Created AppImage at ${DIST_DIR}/${APPIMAGE_NAME} ==="

# 8. Create Balanced Multi-Volume Split Files (50/50 halves, capped under GitHub's 2 GiB limit)
echo "=== Splitting AppImage into balanced multi-volume parts (${APPIMAGE_NAME}.001, .002) ==="
(
    cd "${DIST_DIR}"
    rm -f "${APPIMAGE_NAME}."*
    SIZE_BYTES=$(stat -c%s "${APPIMAGE_NAME}")
    if [ "${SIZE_BYTES}" -ge 2000000000 ]; then
        if [ "${SIZE_BYTES}" -le 3800000000 ]; then
            echo "AppImage is ${SIZE_BYTES} bytes (> 2 GB limit). Splitting into 2 equal halves..."
            split -n 2 -a 3 --numeric-suffixes=1 "${APPIMAGE_NAME}" "${APPIMAGE_NAME}."
        else
            echo "AppImage is ${SIZE_BYTES} bytes (> 3.8 GB). Splitting into 1800 MB chunks..."
            split -b 1800M -a 3 --numeric-suffixes=1 "${APPIMAGE_NAME}" "${APPIMAGE_NAME}."
        fi
        rm -f "${APPIMAGE_NAME}"
    fi
)

# 9. Build Standalone AppImage Launcher (with multi-slice auto-downloader)
echo "=== Building Standalone AppImage Launcher ==="
bash "${SCRIPT_DIR}/build_appimage_launcher.sh"

ls -lh "${DIST_DIR}/${APPIMAGE_NAME}"* || true
echo "=== Linux x86_64 AppImage packaging complete! ==="
