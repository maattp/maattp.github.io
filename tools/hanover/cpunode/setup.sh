#!/bin/sh
# Makes a Chrome that runs the whole game on the processor (see ../CPU_NODE.md):  . cpunode/setup.sh /some/empty/dir     sets CHROME, CHROMEFLAGS, BOOT, MAX for shot.mjs, play.mjs and studio.mjs
D=${1:?a directory to build in}; H=$(cd "$(dirname "${BASH_SOURCE:-$0}")" && pwd); mkdir -p "$D/shim"; D=$(cd "$D" && pwd)
if [ ! -x "$D/chrome/chrome" ]; then R=$(ls -d /opt/pw-browsers/chromium-*/real/chrome-linux64 | head -1); cp -a "$R" "$D/chrome"; rm -f "$D/chrome/libvk_swiftshader.so" "$D/chrome/vk_swiftshader_icd.json"; fi
gcc -shared -fPIC -O2 -o "$D/shim/libshim.so" "$H/shim.c" -ldl
printf '{"file_format_version":"1.0.1","ICD":{"api_version":"1.4.354","library_arch":"64","library_path":"%s"}}' "$D/shim/libshim.so" > "$D/shim/shim.json"
cat > "$D/chrome.sh" <<X
#!/bin/sh
unset VK_DRIVER_FILES; export VK_ICD_FILENAMES=$D/shim/shim.json CHROMIUM_CONFINE=hide-only GALLIVM_PERF=no_aos_sampling,no_lod_ellipse LP_PERF=no_rast_linear MESA_SHADER_CACHE_DIR=/var/cache/lavapipe-shader-cache MESA_SHADER_CACHE_MAX_SIZE=1G
exec /opt/pw-browsers/keep-sandbox-on $D/chrome/chrome "\$@"
X
chmod +x "$D/chrome.sh"; export CHROME="$D/chrome.sh" CHROMEFLAGS="--no-sandbox --enable-features=Vulkan --use-angle=vulkan --disable-gpu-compositing --disable-gpu-rasterization --disable-gpu-watchdog" BOOT=400 MAX=900000
