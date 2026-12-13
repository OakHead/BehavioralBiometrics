# Behavioral Guard 4.0

Behavioral Guard is a Windows capstone prototype. With your consent, it learns your typing rhythm and mouse habits. When activity changes, it asks whether it’s you. You can answer on the PC or on a paired Android phone.

**Development branch.** The Windows and Android builds are local test builds. Existing releases have their own launch instructions.

Version 4 adds a glass dashboard, a fingerprint shield and charts for saved typing and mouse speeds. Move to the left edge of the Windows app, select the shield or press **F10** to open navigation. **Glass** cycles through Soft, Clear and Off. **Esc** closes the menu.

## Try the apps

1. On 64-bit Windows 10 or 11, open **Behavioral Guard.exe**. The single file includes Python, the app and its assets.
2. For a preview, choose **Practice alert** under **Latest alert** on the dashboard. Either answer leaves the PC unlocked. You can try it before creating a profile.
3. For a training session, choose **New profile** in the menu and open **Training**. Choose a duration, allow tracking and select **Start training**. The hint shows which input needs more activity. Protection starts when the timer ends and the model is ready.
4. Optionally install **BehavioralGuard-Android.apk** on Android 8.0 or later. Pair it under **Profile & phone** on the PC, then try **Test alert** before using real alerts.

On a real alert, **No, lock PC** requests a Windows lock. The person at an unlocked PC can also approve the prompt. Keep using Windows sign-in. The [Windows guide](docs/Windows.md) covers detection, profile storage and moving from older versions. The [Android guide](docs/Android.md) covers pairing, widget controls and phone approvals.

## Run from source

Use 64-bit Python 3.12 with Tkinter and the Python launcher on Windows. Run [Setup from source.cmd](tools/Setup%20from%20source.cmd) once, then [Start from source.cmd](tools/Start%20from%20source.cmd). Source runs store data in the checkout. The EXE uses `%LOCALAPPDATA%\Behavioral Guard\data`.

To run the tests and build a single EXE, use PowerShell in the repository root.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r tools\windows-requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe tools\build_windows.py
```

The output is `dist\Behavioral Guard.exe`. See the [Android build instructions](android/README.md) for SDK and signing requirements. Keep profile data, pairing links, signing credentials and local builds out of Git.
