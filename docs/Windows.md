# Behavioral Guard 4.0 on Windows

Behavioral Guard learns how you type and move your mouse on Windows. If your activity changes, it asks whether it’s you. The Android app lets you answer from your phone.

## Run on another PC

Open **Behavioral Guard.exe** on a 64-bit Windows 10 or 11 PC. The single-file test build starts offline and includes its own runtime, fonts and shield. Moving the EXE on the same Windows account keeps your data in place. For a source checkout, follow the [setup and build instructions](../README.md#run-from-source).

### Moving from 3.5

The 3.5 and 4.0 Windows executables use the same profile folder for a Windows account. Close 3.5 before opening 4.0. To try the new interface without changing existing training, use **Practice alert** while paused or create a separate test profile.

### Moving from 2.1 or 3.0

The EXE creates `%LOCALAPPDATA%\Behavioral Guard\data` on first launch. Source runs use `data` in the project root. All paths starting with `data/` below refer to the folder for the version you opened.

To keep your training, close both versions first. Back up any existing destination data. For an empty destination, **copy** the old `data/profiles` folder, `data/settings.json` and, if present, `data/profile.json` into the new data folder. Keep the originals. Avoid overwriting profiles or copying phone credentials. Pair the phone again under **Profile & phone**. Only one PC instance can listen on port 8766 at a time.

Install the new Android APK over the previous version to keep its pairing. After an upgrade, open the app and tap **Listen for alerts** if listening has paused.

## How to use it

1. Open **Behavioral Guard.exe**.
2. Select your profile in the header. To create one, move to the left edge or open the shield menu and choose **New profile**. Choose a name and a password with at least 10 characters.
3. Open **Training**. Choose a **Duration** in minutes or seconds, from 10 seconds to 60 minutes.
4. Select the tracking checkbox, choose **Start training**, and enter your password.
5. Type and move your mouse normally, here or in your other apps. The hint and sample counts show what you still need. **Map needed** means you need to move the mouse to record a screen area. **Pause** saves your progress.
6. When there is enough training, protection starts automatically. If more activity is needed, your progress is kept and the app asks for another session.

After pausing, choose **Start protection** on the dashboard. To record more training, open **Training** and choose **Add training**. Your earlier training is kept.

### Preview an alert

While tracking is paused, open **Dashboard → Alerts & activity → Latest alert → Practice alert**. The example asks about a long key hold. Both answers dismiss the example without locking Windows, sending a phone request, teaching the model or adding to the alert history. Practice is unavailable during tracking and model preparation. To test a paired phone, use **Profile & phone → Test alert** instead.

## Reading the dashboard

The top card shows what’s running and what to do next. The header shows your profile and phone connection. **Pause** is available on every page. Move to the left edge, select the shield or press **F10** to open the menu. Choose **Mouse maps**, **Alerts & activity** or **Alert settings** to jump down the dashboard. Move away or press **Esc** to close the menu.

Select **Glass** at the bottom of the menu to cycle between **Soft**, **Clear** and **Off** for this session. Clear lets more of the desktop show through. Off keeps the window opaque. The violet and mint backdrop stays visible in all three modes. The app draws that backdrop locally without capturing your desktop. Password and approval windows stay opaque.

The infinity loop, banner stars, card titles and charts move briefly when they appear. Hover over a card or title to replay its gesture. Turn off animation effects in Windows and reopen the app for instant transitions.

**Live** readings come from the current training or protection session. Compact trend lines use the last 24 display updates. Pausing clears those live traces. **Saved** readings summarize the selected profile and show up to 24 saved samples. A dash means there is no reading. A measured zero stays visible.

| Card | What it means |
| --- | --- |
| Typing speed and key hold time | Physical key presses per second and how many seconds a key stays down. |
| Mouse speed and time at edges | Screen widths per second while moving and the share of sampled time near a screen edge. |
| Typing changes | Blue shows changes in speed. Mint shows changes in rhythm. Each point represents a check with typing data. The score measures how different the activity looks, not the probability that it’s you. |
| Mouse maps | Compare your approved pattern with activity recorded while protection was on. Warmer areas mean more time there. Each map uses its own peak. |
| Latest alert and recent activity | The last alert for this profile includes the comparison saved at that time. The activity list covers this app session. |
| Alert delay and mouse checks | Pick how long to wait and whether mouse checks pause while you type. |
| Training and saved measurements | Check readiness, typical measurements from saved samples, and the limits for individual key holds and mouse bursts. |

### Reading the saved charts

At the bottom of the dashboard, each bar in **Saved typing** or **Saved mouse activity** represents one saved speed sample. The newest sample is on the right. The chart shows up to 30 samples, and the dashed line marks the median across the full set.

Point to a bar or focus the chart with Tab and use the arrow keys. You'll see the speed of that sample and how much faster or slower it was than usual. If you usually type 4 keys per second, a sample of 3 keys per second reads **25% slower than usual**. For older profiles, the app can estimate typing speed from recorded gaps between key presses.

For mouse speed, one screen is the width of your current main display. At 0.5 screens per second, moving across that screen would take about two seconds. The estimate changes with display resolution. Choose **Exact units** to see the original pixels per second and milliseconds. Choose **Simple units** to switch back. Changing units leaves the recorded samples and alert limits intact.

### Other controls

**Training** has the duration, progress, consent and optional practice box. Use **Profile & phone** for profiles, phone pairing, a safe test alert and privacy details. The app uses Inter on Windows and Android. Violet indicates actions, mint marks active checks and red marks errors and destructive actions. Animations respect Windows and Android motion settings.

Password boxes, questions and error messages use the same dark theme. Passwords are hidden by default; use **Show password** to reveal them. Enter continues and Escape cancels. Cancelling a password box does not display an incorrect-password error.

The launcher shows a short starting screen, then opens the app. Starting it again brings the existing app forward. If startup fails, check `data/startup-error.log`.

## What gets checked

Phone alerts are available under **Profile & phone**. Install the local **BehavioralGuard-Android.apk** and pair it with the desktop QR code. Enter the code shown on the desktop to approve activity on your phone. See the [Android guide](Android.md) for setup and the safe test alert.

- Individual key hold times, including a key that is still being held.
- Typing speed, measured as key presses per second over a rolling two-second window.
- The time between key presses and changes in typing rhythm.
- The highest mouse speed learned during training, measured over short 100 ms bursts to reduce sampling noise.

Mouse protection checks speed, movement outside your recorded areas, and how long the cursor stays still. Screen-edge time and direction measurements are also recorded.

**Typing speed and rhythm have separate lines** on the **Dashboard**. Blue shows speed changes; mint shows rhythm changes. Either can raise the graph above the alert level. A speed or rhythm change must continue for the selected 2.5 / 5 / 7.5-second delay before the identity question appears. Stopping typing is not a slow-typing alert.

Speed is compared with the range learned for the selected profile. Faster and slower typing can trigger an alert; random letters typed at your normal pace can still look normal. Direct speed samples are saved during training or approved updates. Older profiles get an initial estimate from their saved time between key presses; use **Add training** to record direct measurements. Key hold detection stays separate. Holding a key for repeated characters does not count as many new key presses, and Shift/Ctrl/Alt do not inflate typing speed.

## Mouse checks while typing

On the **Dashboard**, choose one of the rounded buttons under **Mouse checks while typing**:

- **Check both:** typing and mouse checks run together, including mouse idle checks.
- **Pause mouse checks** pauses mouse speed, area and idle alerts while you type or hold a typing key. They resume after 1.5 seconds without typing, with fresh mouse timers. This is the default for profiles without a saved choice.

The choice is saved separately for each profile. Changing it does not stop typing-speed or key-hold checks. Mouse maps continue recording separately, and training still collects both inputs. The app discards mouse-speed bursts from the suspended period so they cannot cause an alert on resume.

**Mouse-speed alerts are immediate:** when a measured burst exceeds the saved maximum, the app asks whether it is you. The maximum is stored per profile and appears under **Saved mouse activity**.

**Key hold alerts are immediate above twice the saved maximum.** With a saved maximum of 500 ms, 1,000 ms is accepted and 1,001 ms triggers the question, even while the key is still held. Modifier keys such as Ctrl and Shift are excluded from this rule.

**Detection mode selects the timed checks exactly as follows:**

| Mode | Typing-rhythm / outside-area delay | Maximum idle time in the hottest area |
| --- | --- | --- |
| Low | 2.5 seconds | 12.5 seconds |
| Balanced | 5 seconds | 25 seconds |
| High | 7.5 seconds | 37.5 seconds |

These names follow the requested timing order. Mouse-speed and double-maximum key-hold checks remain immediate in every mode.

Alerts show **Is this you?** and a short reason in a centered prompt over the dimmed Windows desktop. The prompt runs on your normal Windows desktop. Choosing **No, lock PC** requests the real Windows lock screen. The latest reason and comparison measurements are saved with the profile and shown on the **Dashboard**.

## “Is this you?”

- **Yes to a mouse-speed alert:** the detected speed becomes your new saved maximum. Protection resumes immediately. Going above the new maximum produces another prompt; the same or slower speed is accepted. Only explicit approval or a new learning period changes the speed cap.
- **Yes to a key-hold alert:** the new saved maximum is the detected integer duration minus one millisecond. Approving 1,001 ms saves a maximum of 1,000 ms, so the next alert is above 2,000 ms. This approval does not start a grace period.
- **Yes to a typing-speed or rhythm alert:** the app saves the change and gives you a **60-second grace period for timed checks**. Mouse-speed and double-maximum key-hold protection stay active, subject to your chosen mouse mode.
- **Yes to a mouse-area or idle alert:** you explicitly approve learning the new cursor behavior for one minute. The recorded pattern can then be updated with that approved activity. Speed and double-maximum key-hold checks stay active during that minute.
- **No:** the app pauses and requests the Windows lock screen using `LockWorkStation`, the same workstation lock action as Windows+L. It does not learn the rejected behavior. If Windows refuses the request, the app displays an error.

A failed lock records the Windows error in `data/errors.log`. A successful request returns before Windows finishes locking the workstation.

The Yes response is manual confirmation. Anyone using the unlocked PC can select it, so this prototype should be used alongside your normal Windows security.

Older profiles did not save actual peak speed. They get a conservative initial cap from their saved mouse measurements. Use **Add training** to calibrate the actual maximum from a new timed learning period. Existing passwords, training samples and heat maps are preserved.

## Mouse maps are saved

Under **Mouse maps** on the dashboard, each profile has two maps side by side: **Saved pattern** on the left and **Current activity** on the right. Current activity is saved separately. The saved pattern changes during training or after you approve new behavior. Both maps are saved every five seconds while running and on pause, close, switching profiles or handling an alert. Reopening restores your selected profile and maps.

Different monitor arrangements have separate maps, including layouts with negative desktop coordinates. A layout with no recorded pattern is treated as unrecorded until you train or approve its areas.

**Clear current map** clears only the right-hand map for the current screen arrangement, after confirmation. Your saved pattern and detection limits are kept.

The saved 48 x 27 time grid is smoothed with a Gaussian neighborhood and interpolated for display, producing orange centers with yellow, green and blue surrounding areas. The exact same smoothed recorded heat drives detection; the current map does not affect the limits. No full cursor path is saved.

**Movement outside recorded areas:** continuous time in empty/unrecorded areas counts even while the mouse moves between different empty cells. Returning to a recorded area resets that timer. On Balanced, an alert appears after five seconds outside.

**Idle time:** the allowance is `mode_seconds * (1 + 4 * recorded_heat)`, where heat ranges from zero to one. On Balanced this is five seconds in empty space, increasing gradually to 25 seconds at the hottest point. Movement resets the idle timer, including movement that returns to its starting point. Cursor noise within three pixels does not count as meaningful movement. A pause or long sampling interruption starts fresh timers.

## Simple controls

- **Paused / Training / Protection on / Checking activity:** current state.
- **Saved behavior:** whether typing and mouse training are ready.
- **Duration:** how long the training session runs.
- **Alert timing:** Low / Balanced / High select 2.5 / 5 / 7.5 seconds for timed checks.
- **Mouse speed:** average speed while moving, in pixels per second.
- **Typing speed:** physical key presses per second, shown on the dashboard and in Training.
- **Key hold time:** how long the current key has been down, the average for the current interval or the most recent released key, in milliseconds.
- **Time near screen edges:** percentage of recently sampled time near an edge.

## Saving and errors

If present, the original profile stays in `data/profile.json`; additional profiles are in `data/profiles/`. They store measurements, the learning timer, approved cursor areas, saved mouse maps, and a salted password hash. Existing measurements and password hashes are preserved. No typed text or saved list of key identities is stored. Practice text is cleared when paused.

Models are prepared in the background to keep the interface responsive. If a tracking or training callback fails, the app pauses and reports the error instead of silently stopping its timer. Details are written to `data/errors.log`; fatal Python errors are recorded in `data/fatal-errors.log`. The next timer callback still runs so the interface can recover.

An abrupt crash can lose up to the last five seconds since the most recent automatic save. Normal close saves immediately. Profiles are not encrypted; any backup or synchronization of the folder depends on your Windows setup.

## Setup and tests

Follow the [source setup instructions](../README.md#run-from-source). The app dependencies are in `desktop/requirements.txt`. The single-file build uses `tools/windows-requirements.txt`. Run the tests from the repository root.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

Tests use simulated input, temporary profiles, and a controllable clock. The Windows lock action is replaced with a test substitute. Coverage includes raw key-mashing traces, rolling typing speed, speed-only alerts and graph lines, both mouse modes, fresh timers after typing, training, saved maps, the grace period, lock errors, compact-window layouts and dialogs. Running tests does not lock the real PC or change your profiles.

Internally, a local Isolation Forest model checks typing rhythm. A separate speed check uses the profile's measured typing-rate distribution, with a range that allows normal variation. Key holds use the explicit twice-the-maximum rule; mouse protection uses peak speed and the separate recorded-area/idle rules. Two-second summaries supply training samples. Typing speed needs at least one second of measurement and two presses; its rolling window continues across summary boundaries. At least five active samples per input type are needed to fit a model. Polling is approximately every 25 ms and can miss shorter presses. Mode delays, speed ranges, heat allowances and model scores are prototype rules, not measured identity accuracy.

## Logo

The app and loading window use the mint shield in `assets/shield.png` as the window icon. The Windows build also uses it for the EXE icon.
