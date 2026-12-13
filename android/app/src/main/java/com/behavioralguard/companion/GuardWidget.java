package com.behavioralguard.companion;

import android.animation.ValueAnimator;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.view.View;
import android.widget.RemoteViews;

import org.json.JSONObject;

/** Home screen controls for the phone listener. Decisions stay in the secured activity. */
public final class GuardWidget extends AppWidgetProvider {
    private static final int FLAGS = PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT;
    private static final String PAUSE = "com.behavioralguard.companion.action.PAUSE_LISTENING";
    private static final Handler MAIN = new Handler(Looper.getMainLooper());
    private static String lastState = "";

    @Override public void onUpdate(Context context, AppWidgetManager manager, int[] ids) {
        // Refresh all instances, including a newly pinned widget.
        lastState = "";
        refresh(context);
    }

    @Override public void onReceive(Context context, Intent intent) {
        if (PAUSE.equals(intent.getAction())) {
            context.stopService(new Intent(context, ListenService.class));
            Client.prefs(context).edit().putBoolean("listening", false).remove("alert").apply();
            refresh(context);
            return;
        }
        super.onReceive(context, intent);
    }

    static void refresh(Context context) {
        Context app = context.getApplicationContext();
        // Build the illustration on the main thread, even after a long poll.
        MAIN.post(() -> {
            try {
                update(app);
            } catch (RuntimeException unavailable) {
                // A launcher can disappear or reject a layout during an update.
                // It must never interfere with pairing, responses or the listener.
                lastState = "";
                android.util.Log.w("GuardWidget", "Could not refresh the home screen widget.", unavailable);
            }
        });
    }

    private static void update(Context context) {
        AppWidgetManager manager = AppWidgetManager.getInstance(context);
        int[] ids = manager.getAppWidgetIds(new ComponentName(context, GuardWidget.class));
        if (ids.length == 0) { lastState = ""; return; }

        SharedPreferences saved = Client.prefs(context);
        boolean paired = saved.contains("secret");
        boolean listening = paired && ListenService.listening() && saved.getBoolean("listening", false);
        boolean online = listening && ListenService.connected() && saved.getString("error","").isEmpty();
        boolean notifications = context.getSystemService(NotificationManager.class).areNotificationsEnabled();
        JSONObject alert = listening ? Client.activeAlert(context) : null;
        String pending = alert == null ? "" : alert.optString("id", "");
        boolean review = !pending.isEmpty();
        boolean moving = online && ValueAnimator.areAnimatorsEnabled();
        String status = !paired ? "Pair your PC" : review ? "Request waiting" :
                        !notifications ? "Notifications off" : !listening ? "Alerts paused" :
                        online ? "Connected" : "Waiting for PC";
        String state = status + "/" + pending + "/" + listening + "/" + online + "/" + moving + "/" + notifications;
        if (state.equals(lastState)) return;

        RemoteViews views = new RemoteViews(context.getPackageName(), R.layout.guard_widget);
        views.setTextViewText(R.id.widget_status, status);
        views.setTextColor(R.id.widget_status, review ? GuardActivity.AMBER :
            online && notifications ? GuardActivity.TEAL : GuardActivity.LAVENDER);
        PendingIntent home = PendingIntent.getActivity(context, 40,
            new Intent(context, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP |
                Intent.FLAG_ACTIVITY_SINGLE_TOP), FLAGS);
        PendingIntent settings = PendingIntent.getActivity(context, 41,
            new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                .putExtra(Settings.EXTRA_APP_PACKAGE, context.getPackageName()), FLAGS);
        views.setOnClickPendingIntent(R.id.widget_root, home);
        PendingIntent action;
        String label;
        if (review) {
            label = "Review";
            action = PendingIntent.getActivity(context, 42,
                    AlertActionActivity.intent(context, pending, false), FLAGS);
        } else if (!paired) {
            label = "Pair PC";
            action = home;
        } else if (listening) {
            label = "Pause alerts";
            action = PendingIntent.getBroadcast(context, 43,
                    new Intent(context, GuardWidget.class).setAction(PAUSE), FLAGS);
        } else if (!notifications) {
            label = "Allow alerts";
            action = settings;
        } else {
            label = "Listen";
            // Only this explicit user tap starts the service. Widget refreshes never start it.
            action = PendingIntent.getForegroundService(context, 44,
                    new Intent(context, ListenService.class), FLAGS);
        }
        boolean offerSettings = !paired || (listening && !notifications);
        views.setTextViewText(R.id.widget_primary, label);
        views.setOnClickPendingIntent(R.id.widget_primary, action);
        views.setTextViewText(R.id.widget_secondary, offerSettings ? "Notifications" : "Open app");
        views.setOnClickPendingIntent(R.id.widget_secondary, offerSettings ? settings : home);

        DeviceLinkView link = new DeviceLinkView(context);
        views.removeAllViews(R.id.widget_motion);
        views.setViewVisibility(R.id.widget_motion, moving ? View.VISIBLE : View.GONE);
        views.setViewVisibility(R.id.widget_still, moving ? View.GONE : View.VISIBLE);
        if (moving) {
            // Play eight small local frames in the launcher. No timer or repeated IPC per frame.
            for (int index = 0; index < 8; index++) {
                RemoteViews frame = new RemoteViews(context.getPackageName(), R.layout.widget_frame);
                frame.setImageViewBitmap(R.id.device_frame, link.widgetFrame(true, (index+.5f)/8));
                views.addView(R.id.widget_motion, frame);
            }
        } else {
            views.setImageViewBitmap(R.id.widget_still, link.widgetFrame(online, .5f));
        }
        manager.updateAppWidget(ids, views);
        lastState = state;
    }
}
