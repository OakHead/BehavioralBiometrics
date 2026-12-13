package com.behavioralguard.companion;

import android.Manifest;
import android.app.AlertDialog;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.text.InputType;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import org.json.JSONObject;

public class MainActivity extends GuardActivity {
    private final Handler handler = new Handler(Looper.getMainLooper());
    private TextView headline, status, reason, alertTitle, alertState;
    private EditText pairing;
    private LinearLayout pairingCard, alertCard;
    private Button connect, listenButton, forgetButton, scanButton, alternateScan, pairButton;
    private TextView pairingTitle, pairingGuide, settingsTitle;
    private LinearLayout controls;
    private DeviceLinkView devices;
    private String currentAlert = "", lastPresented = "";
    private String pairingError = "";
    private boolean pairingInProgress;

    private final Runnable refresh = new Runnable() {
        @Override public void run() {
            refreshStatus(true);
            handler.postDelayed(this, 750);
        }
    };

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        if (state != null) lastPresented = state.getString("lastPresented", "");
        LinearLayout root = screen();
        brand(root);

        LinearLayout hero = card(root, true);
        devices = new DeviceLinkView(this);
        hero.addView(devices, new LinearLayout.LayoutParams(-1, dp(100)));
        alertState = eyebrow(hero, "PHONE ALERTS", LAVENDER);
        centered(alertState);
        headline = title(hero, "Connect your PC", 26);
        centered(headline);
        status = text(hero, "", 14, MUTED, false);
        centered(status);
        scanButton = button(hero, "Scan QR code", 1, view -> scan());
        listenButton = button(hero, "Listen for alerts", 1, view -> toggleListening());
        reveal(hero, 0);

        alertCard = card(root, false);
        eyebrow(alertCard, "NEEDS YOUR REPLY", AMBER);
        alertTitle = title(alertCard, "Is this you?", 21);
        reason = text(alertCard, "", 15, MUTED, false);
        button(alertCard, "Review request", 1, view -> openApproval(false));
        alertCard.setVisibility(View.GONE);

        pairingCard = card(root, false);
        pairingTitle = title(pairingCard, "Use a link instead", 18);
        pairingGuide = text(pairingCard, "", 14, MUTED, false);
        alternateScan = button(pairingCard, "Scan QR code", 1, view -> scan());
        pairing = new EditText(this);
        pairing.setTextSize(15);
        pairing.setTextColor(TEXT);
        pairing.setHintTextColor(MUTED);
        pairing.setHint("Paste the pairing link");
        pairing.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD);
        pairing.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        pairing.setSingleLine(true);
        pairing.setTypeface(bodyFont());
        pairing.setPadding(dp(14), dp(10), dp(14), dp(10));
        pairing.setBackground(gradient(0xff141221, 0xff1a1729, 12));
        pairing.setMinHeight(dp(50));
        pairingCard.addView(pairing, new LinearLayout.LayoutParams(-1, -2));
        connect = button(pairingCard, "Connect with link", 0, view -> connect());
        TextView pairingStatus = text(pairingCard, "", 14, RED, false);
        pairingStatus.setVisibility(View.GONE);
        pairingStatus.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        pairingStatus.setTag("pairingStatus");
        forgetButton = button(pairingCard, "Forget this PC", -1, view -> confirmForget());
        if (Client.prefs(this).contains("secret")) pairingCard.setVisibility(View.GONE);
        else reveal(pairingCard, 65);

        controls = card(root, false);
        settingsTitle = eyebrow(controls, "SETTINGS", LAVENDER);
        button(controls, "Notification settings", 0,
            view -> startActivity(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
            .putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName())));
        AppWidgetManager widgets = getSystemService(AppWidgetManager.class);
        if (widgets != null && widgets.isRequestPinAppWidgetSupported()) {
            button(controls, "Add home screen widget", 0, view -> {
                if (!widgets.requestPinAppWidget(new ComponentName(this, GuardWidget.class), null, null)) {
                    Toast.makeText(this, "Touch and hold your home screen, then choose Widgets.",
                        Toast.LENGTH_LONG).show();
                }
            });
        }
        pairButton = button(controls, "Manage pairing", 0, view -> {
            if (pairingCard.getVisibility() != View.VISIBLE) {
                pairingCard.setVisibility(View.VISIBLE);
                reveal(pairingCard, 0);
            }
            pairingCard.post(() -> pairingCard.requestRectangleOnScreen(
                new android.graphics.Rect(0, 0, pairingCard.getWidth(), pairingCard.getHeight()), false));
        });
        reveal(controls, 115);
        readPairingIntent(getIntent());
        refreshStatus(false);
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        readPairingIntent(intent);
    }

    @Override protected void onResume() {
        super.onResume();
        handler.post(refresh);
        GuardWidget.refresh(this);
    }
    @Override protected void onPause() { handler.removeCallbacks(refresh); super.onPause(); }

    @Override protected void onSaveInstanceState(Bundle state) {
        state.putString("lastPresented", lastPresented);
        super.onSaveInstanceState(state);
    }

    private void readPairingIntent(Intent intent) {
        if (Intent.ACTION_VIEW.equals(intent.getAction()) && intent.getData() != null) {
            pairingCard.setVisibility(View.VISIBLE);
            pairing.setText(intent.getData().toString());
        }
    }

    private void scan() {
        if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.CAMERA}, 11);
        } else {
            startActivityForResult(new Intent(this, ScannerActivity.class), 20);
        }
    }

    private void confirmForget() {
        SharedPreferences prefs = Client.prefs(this);
        String device = prefs.getString("device", "");
        String name = prefs.getString("pc", "your PC");
        if (!prefs.contains("secret") || pairingInProgress) return;
        AlertDialog prompt = new AlertDialog.Builder(this)
            .setTitle("Forget " + name + "?")
            .setMessage("Phone alerts will stop. You’ll need to pair this PC again to get alerts.")
            .setNegativeButton("Cancel", null)
            .setPositiveButton("Forget PC", (dialog, which) -> {
                // A delayed confirmation must never remove a replacement pairing.
                if (pairingInProgress || !device.equals(prefs.getString("device", null))) return;
                stopService(new Intent(this, ListenService.class));
                prefs.edit().clear().apply();
                pairing.setText("");
                pairingError = "";
                lastPresented = "";
                refreshStatus(false);
                GuardWidget.refresh(this);
            }).create();
        prompt.show();
        prompt.getButton(AlertDialog.BUTTON_POSITIVE).setTextColor(RED);
        prompt.getButton(AlertDialog.BUTTON_NEGATIVE).setTextColor(LAVENDER);
    }

    private void toggleListening() {
        SharedPreferences prefs = Client.prefs(this);
        if (ListenService.listening() && prefs.getBoolean("listening", false)) {
            stopService(new Intent(this, ListenService.class));
            prefs.edit().putBoolean("listening", false).remove("alert").apply();
            GuardWidget.refresh(this);
            refreshStatus(false);
        } else {
            listen();
        }
    }

    private void listen() {
        if (!Client.prefs(this).contains("secret")) {
            pairingCard.setVisibility(View.VISIBLE);
            Toast.makeText(this, "Pair your PC first.", Toast.LENGTH_SHORT).show();
            return;
        }
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 12);
            return;
        }
        startForegroundService(new Intent(this, ListenService.class));
    }

    @Override public void onRequestPermissionsResult(int request, String[] permissions, int[] result) {
        super.onRequestPermissionsResult(request, permissions, result);
        if (result.length > 0 && result[0] == PackageManager.PERMISSION_GRANTED) {
            if (request == 11) scan();
            if (request == 12) listen();
        } else {
            Toast.makeText(this, request == 11 ? "You can paste the pairing link instead." : "Allow notifications to see incoming requests.",
                Toast.LENGTH_LONG).show();
        }
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request == 20 && result == RESULT_OK && data != null) {
            pairing.setText(data.getStringExtra("pair"));
            connect();
        }
    }

    private void connect() {
        if (pairingInProgress) return;
        final String link = pairing.getText().toString();
        pairingInProgress = true;
        pairingError = "";
        connect.setEnabled(false);
        refreshStatus(false);
        new Thread(() -> {
            try {
                Client.Credentials credentials = Client.parse(link);
                JSONObject result = Client.request(credentials, "/v1/pair", new JSONObject().put("name", Build.MODEL));
                stopService(new Intent(this, ListenService.class));
                Client.save(this, credentials);
                Client.prefs(this).edit().putString("pc", result.optString("pc", "Your PC"))
                    .putLong("seen", System.currentTimeMillis()).putString("error", "").apply();
                runOnUiThread(() -> {
                    pairing.setText("");
                    pairingCard.setVisibility(View.GONE);
                    lastPresented = "";
                    pairingDone();
                    if (!isFinishing() && hasWindowFocus()) listen();
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    pairingError = "Could not connect. Check the pairing code, Wi-Fi and Windows Firewall.";
                    pairingDone();
                });
            }
        }, "Guard-pair").start();
    }

    private void pairingDone() {
        pairingInProgress = false;
        GuardWidget.refresh(this);
        connect.setEnabled(true);
        refreshStatus(false);
    }

    private void refreshStatus(boolean present) {
        SharedPreferences prefs = Client.prefs(this);
        boolean paired = prefs.contains("secret");
        boolean listening = paired && ListenService.listening() && prefs.getBoolean("listening", false);
        boolean connected = ListenService.connected();
        String error = listening ? prefs.getString("error", "") : "";
        boolean online = paired && listening && connected && error.isEmpty() && !pairingInProgress;
        String computer = prefs.getString("pc", "Your PC");
        String next = pairingInProgress ? "Connecting…" : !paired ? "Connect your PC" :
            !listening ? "Phone alerts paused" : !online ? "Waiting for your PC" : "Connected";
        if (!next.contentEquals(headline.getText())) {
            headline.setText(next);
            reveal(headline, 0);
        }
        devices.setConnected(online);
        status.setText(!error.isEmpty() ? error : !paired ?
            "On your PC, open Profile & phone and tap Pair phone. Use the same network." :
            computer + (online ? " can send you approval requests." : !listening ?
            " is paired. Turn on alerts to get requests here." : " · Keep Behavioral Guard open on your PC."));
        status.setTextColor(error.isEmpty() ? MUTED : RED);
        alertState.setText(!paired ? "PHONE SETUP" : online ? "●  LISTENING FOR ALERTS" :
            listening ? "CONNECTING" : "LISTENING OFF");
        alertState.setTextColor(online ? TEAL : listening ? AMBER : LAVENDER);
        scanButton.setVisibility(paired ? View.GONE : View.VISIBLE);
        scanButton.setEnabled(!pairingInProgress);
        pairButton.setVisibility(paired ? View.VISIBLE : View.GONE);
        if (settingsTitle.getVisibility() != (paired ? View.VISIBLE : View.GONE)) {
            settingsTitle.setVisibility(paired ? View.VISIBLE : View.GONE);
            controls.setBackground(paired ? gradient(0xff201e33, PANEL, 20) : null);
            int pad = paired ? dp(18) : 0;
            controls.setPadding(pad, pad, pad, pad);
        }
        alternateScan.setVisibility(paired ? View.VISIBLE : View.GONE);
        alternateScan.setEnabled(!pairingInProgress);
        pairingTitle.setText(paired ? "Manage pairing" : "Use a link instead");
        pairingGuide.setText(paired ? "Scan a new code or paste a link to replace this connection." :
            "Copy the pairing link from your PC and paste it here.");
        forgetButton.setVisibility(paired ? View.VISIBLE : View.GONE);
        forgetButton.setEnabled(!pairingInProgress);
        listenButton.setVisibility(paired ? View.VISIBLE : View.GONE);
        listenButton.setText(listening ? "Pause phone alerts" : "Listen for alerts");
        listenButton.setEnabled(!pairingInProgress);
        if (!paired) pairingCard.setVisibility(View.VISIBLE);
        TextView pairingStatus = (TextView) pairingCard.findViewWithTag("pairingStatus");
        pairingStatus.setText(pairingError);
        pairingStatus.setVisibility(pairingError.isEmpty() ? View.GONE : View.VISIBLE);

        JSONObject alert = listening ? Client.activeAlert(this) : null;
        if (alert == null) {
            currentAlert = "";
            alertCard.setVisibility(View.GONE);
        } else {
            currentAlert = alert.optString("id");
            alertTitle.setText("test".equals(alert.optString("kind")) ? "Test request" : "Is this you?");
            reason.setText(alert.optString("reason"));
            if (alertCard.getVisibility() != View.VISIBLE) {
                alertCard.setVisibility(View.VISIBLE);
                reveal(alertCard, 0);
            }
            if (present && hasWindowFocus() && !currentAlert.equals(lastPresented)
                && !currentAlert.equals(prefs.getString("presented", ""))) openApproval(false);
        }
    }

    private void openApproval(boolean deny) {
        if (currentAlert.isEmpty()) return;
        lastPresented = currentAlert;
        startActivity(AlertActionActivity.intent(this, currentAlert, deny));
    }
}
