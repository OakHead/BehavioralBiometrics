# Behavioral Guard 4.0 on Android

The Windows app and Android companion communicate over your local network. Keep Behavioral Guard open on the PC and listening on the phone. Install this APK over the previous version to keep your pairing and settings. After an update, open the app and tap **Listen for alerts** if phone alerts are paused.

## Pair once

1. Install the local **BehavioralGuard-Android.apk** test build on Android 8.0 or later. The [source build](../android/README.md) produces the same app under the name **BehavioralGuard.apk**.
2. On Windows, open **Behavioral Guard.exe** and create or select a profile. See the [Windows guide](Windows.md) for setup.
3. Open **Profile & phone → Pair phone** and enter your profile password.
4. On Android, open **Behavioral Guard**. If a PC is already paired, open **Manage pairing**. Tap **Scan QR code**. Allow camera access and scan the code on your PC.
5. Allow notifications and leave **Listen for alerts** on. The companion shows a persistent connection notification. It may take up to 20 seconds for the first status update.
6. On the PC, choose **Test alert**. Tap the phone pop-up, enter the three digits from the PC, and tap **Verify code**. You can also test **Deny test**. Both test responses leave the PC unlocked.
7. Choose **Start protection** on the PC when ready.

To pair manually, choose **Copy pairing link** on the PC, transfer the link privately to the phone, and tap **Connect with link** after pasting it. The pairing link expires after ten minutes.

## Home screen widget

Tap **Add home screen widget** in the Android app and confirm placement. If your launcher doesn’t offer that button, touch and hold the home screen, choose **Widgets** and find **Behavioral Guard**.

| Widget status | What you can do |
| --- | --- |
| Pair your PC | Tap **Pair PC** to open setup. |
| Alerts paused | Tap **Listen** to start receiving requests. |
| Waiting for PC | Check that the Windows app is open and both devices are on the same private network. The phone retries while listening. |
| Connected | Tap **Pause alerts** to stop listening on the phone. Windows continues its own checks. |
| Request waiting | Tap **Review** to open the request in the app. The widget cannot approve or deny it. |
| Notifications off | Open notification settings from the widget and allow alerts for Behavioral Guard. |

The fingerprint shield appears in the app, launcher and widget. In the app, the device illustration moves briefly when the connection changes. On the widget, the animated link shows a live phone connection when animations are enabled. It stays still while paused or offline. Check the Windows dashboard to see whether protection is running.

## Approval requests

The phone opens the approval screen automatically while Behavioral Guard is on screen. When another app is on screen, Android can show a heads-up notification with **Enter code** and **Deny**. Tap to open the request and unlock the phone if prompted. On Samsung, check the **PC approval pop-ups** channel in the app's notification settings if banners are missing.

- **Verify code** uses a three-digit code visible only on the PC. After three incorrect codes, you can approve on the PC or deny from either device.
- **Deny and lock PC** requests the Windows lock screen and keeps the rejected activity out of training.
- The first accepted response closes the request. Phone responses expire after five minutes. You can still answer on the PC.

## Connection

- Use the same non-guest Wi-Fi on both devices, or connect the PC by Ethernet to the same network. If there are several PC addresses above the QR code, choose the one for this network.
- If prompted by Windows Firewall, allow the PC app on the private network for TCP `8766`.
- Choose **Turn off phone alerts** in the Windows app to revoke the connection. On Android, open **Manage pairing → Forget this PC**. Check the PC name. **Cancel** keeps the pairing and current listening state. **Forget PC** stops phone alerts and removes the saved connection from the phone. Pair again to resume.

The PC connection uses HTTPS with a certificate fingerprint delivered in the pairing QR. The server keeps the approval code in memory and verifies the code entered from the phone over that connection.
