package com.behavioralguard.companion;

import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputFilter;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import org.json.JSONObject;

public class AlertActionActivity extends GuardActivity {
    private TextView message;
    private EditText code;
    private Button verify, deny;
    private String identifier;
    private boolean sending, approvalBlocked;

    static Intent intent(Context context, String identifier, boolean deny) {
        return new Intent(context, AlertActionActivity.class)
            .setData(Uri.parse("behavioralguard-v2-internal://alert/" + identifier + "/" + deny))
            .putExtra("id", identifier).putExtra("deny", deny);
    }

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        identifier = getIntent().getStringExtra("id");
        JSONObject alert = Client.activeAlert(this);
        LinearLayout root = screen();
        brand(root);
        LinearLayout card = card(root, true);
        card.setFocusableInTouchMode(true);
        if (identifier == null || alert == null || !identifier.equals(alert.optString("id"))) {
            title(card, "Request ended", 24);
            text(card, "This approval request is no longer available.", 16, RED, false);
            button(card, "Close", 0, view -> finish());
            return;
        }

        boolean test = "test".equals(alert.optString("kind"));
        Client.prefs(this).edit().putString("presented", identifier).apply();
        boolean confirmDeny = getIntent().getBooleanExtra("deny", false);
        eyebrow(card, test ? "TEST REQUEST" : "PC APPROVAL", test ? TEAL : AMBER);
        title(card, test ? "Try a test alert" : "Is this you?", 27);
        text(card, Client.prefs(this).getString("pc", "Your PC"), 15, TEAL, true);
        text(card, test ? "Neither answer will lock your PC." : alert.optString("reason"), 16, TEXT, false);
        LinearLayout response = card(root, false);
        if (confirmDeny) {
            title(response, test ? "Deny this test?" : "Deny this request?", 20);
            text(response, test ? "Your PC will stay unlocked." : "This asks Windows to lock your PC.", 15, MUTED, false);
        } else {
            title(response, "Enter the PC code", 20);
            text(response, "Type the three digits shown on your PC.", 14, MUTED, false);
            code = new EditText(this);
            code.setId(View.generateViewId());
            code.setTextColor(TEXT);
            code.setHintTextColor(MUTED);
            code.setHint("– – –");
            code.setContentDescription("Three-digit PC code");
            code.setTextSize(33);
            code.setGravity(Gravity.CENTER);
            code.setInputType(InputType.TYPE_CLASS_NUMBER);
            code.setTypeface(bodyFont());
            code.setLetterSpacing(.24f);
            code.setFilters(new InputFilter[]{new InputFilter.LengthFilter(3)});
            code.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
            code.setImeOptions(EditorInfo.IME_ACTION_DONE);
            code.setBackground(gradient(0xff141221, 0xff201831, 16));
            code.setMinHeight(dp(72));
            response.addView(code, new LinearLayout.LayoutParams(-1, -2));
            code.setOnEditorActionListener((view, action, event) -> {
                if (action == EditorInfo.IME_ACTION_DONE) { send(true); return true; }
                return false;
            });
            verify = button(response, "Verify code", 1, view -> send(true));
        }
        message = text(response, "", 14, RED, false);
        message.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        message.setVisibility(View.GONE);
        deny = button(response, test ? "Deny test" : "Deny and lock PC", -1, view -> send(false));
        button(response, "Later", 0, view -> finish());
        card.requestFocus();
        reveal(card, 0);
        reveal(response, 55);
    }

    private void showError(String error) {
        message.setText(error);
        message.setVisibility(View.VISIBLE);
    }

    private void send(boolean answer) {
        if (sending || (answer && (code == null || approvalBlocked))) return;
        String value = answer ? code.getText().toString() : null;
        if (answer && !value.matches("[0-9]{3}")) {
            showError("Enter all three digits from your PC.");
            code.requestFocus();
            return;
        }
        sending = true;
        message.setVisibility(View.GONE);
        if (verify != null) verify.setEnabled(false);
        deny.setEnabled(false);
        new Thread(() -> {
            try {
                Client.respond(this, identifier, answer, value);
                runOnUiThread(() -> {
                    Toast.makeText(this, answer ? "Activity verified." : "Request denied.", Toast.LENGTH_SHORT).show();
                    finish();
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) return;
                    sending = false;
                    int status = error instanceof Client.ApiError ? ((Client.ApiError) error).status : 0;
                    approvalBlocked = approvalBlocked || status == 429 || status == 409 || status == 401;
                    if (verify != null) verify.setEnabled(!approvalBlocked);
                    deny.setEnabled(status != 409 && status != 401);
                    String detail = status == 400 || status == 401 || status == 409 || status == 422 || status == 429
                        ? error.getMessage() : "Could not send your answer. Check Wi-Fi and try again.";
                    showError(detail);
                });
            }
        }, "Guard-answer").start();
    }
}
