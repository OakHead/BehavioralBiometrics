# Android companion

Native Java app for Android 8.0 and later. This prototype targets Android API 35. It uses a connected-device foreground service, HTTPS long polling with a pinned PC certificate, encrypted pairing storage and notification actions that require unlocking the phone.

See the [Android guide](../docs/Android.md) for pairing, widget controls and test alerts.

## Rebuild on Windows

Use Python 3.12, JDK 17 or newer, Android SDK platform 35 and build-tools 35.0.0. Set `JAVA_HOME` to the JDK. The source includes ZXing core 3.5.3 for QR decoding. Its license and notice are included here and in the APK. The build also bundles the Inter fonts and their license from the desktop assets.

For an update to an installed app, first set `BG_SIGNING_DIR` to the private folder containing its existing `phone-signing.p12` and `signing.json`. An explicit directory with missing files stops the build. Run this command from the repository root with `ANDROID_HOME` set to the SDK directory, or pass the SDK directory with `--sdk`.

```powershell
py -3.12 android\build.py
```

The script runs AAPT2, javac, D8, zipalign and apksigner. It writes `BehavioralGuard.apk` in the project root. The package ID is `com.behavioralguard.companion.v2`. The launcher displays **Behavioral Guard**.

Without `BG_SIGNING_DIR`, the script uses `data/android-signing` and creates a local signing key if needed. A build signed with a different key cannot update an existing installation. Keep the signing folder private and out of source control.

The APK includes no analytics, ads, cloud service, typed-text collection or mouse recording. Camera access is used only by the QR scanner. It does not save camera images.
