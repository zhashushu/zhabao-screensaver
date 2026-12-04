#!/bin/bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/.." && pwd)"

if [ -d "/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home" ]; then
  export JAVA_HOME="/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home"
  export PATH="$JAVA_HOME/bin:/opt/homebrew/bin:$PATH"
fi

SDK="${ANDROID_SDK_ROOT:-/opt/homebrew/share/android-commandlinetools}"
BT="${ANDROID_BUILD_TOOLS:-$SDK/build-tools/30.0.3}"
PLAT="${ANDROID_PLATFORM_JAR:-$SDK/platforms/android-30/android.jar}"

BUILD="$DIR/build"
OUT_DIR="$ROOT/dist"
rm -rf "$BUILD"
mkdir -p "$BUILD/res_compiled" "$BUILD/obj" "$BUILD/dex" "$BUILD/gen" "$OUT_DIR"

"$BT/aapt2" compile --dir "$DIR/res" -o "$BUILD/res_compiled/res.zip"

"$BT/aapt2" link \
  --manifest "$DIR/AndroidManifest.xml" \
  -I "$PLAT" \
  -R "$BUILD/res_compiled/res.zip" \
  --java "$BUILD/gen" \
  -o "$BUILD/unaligned.apk"

javac --release 8 -encoding UTF-8 -cp "$PLAT" -d "$BUILD/obj" \
  $(find "$DIR/src" "$BUILD/gen" -name "*.java")

"$BT/d8" --lib "$PLAT" --min-api 24 --output "$BUILD/dex" $(find "$BUILD/obj" -name "*.class")

cp "$BUILD/unaligned.apk" "$BUILD/with_dex.apk"
(cd "$BUILD/dex" && zip -qj "$BUILD/with_dex.apk" classes.dex)

"$BT/zipalign" -f 4 "$BUILD/with_dex.apk" "$BUILD/unsigned.apk"

KEYSTORE="$BUILD/debug.keystore"
keytool -genkeypair -v -keystore "$KEYSTORE" -storepass android -alias debug \
  -keypass android -keyalg RSA -keysize 2048 -validity 10000 \
  -dname "CN=ZhaBao,O=ZhaShuOpenSource,C=CN" >/dev/null 2>&1

"$BT/apksigner" sign --ks "$KEYSTORE" --ks-pass pass:android --key-pass pass:android \
  --out "$OUT_DIR/ZhaBaoScreenSaver.apk" "$BUILD/unsigned.apk"
rm -f "$OUT_DIR/ZhaBaoScreenSaver.apk.idsig"

ls -lh "$OUT_DIR/ZhaBaoScreenSaver.apk"
