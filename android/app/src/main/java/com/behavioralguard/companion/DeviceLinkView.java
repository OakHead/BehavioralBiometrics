package com.behavioralguard.companion;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.DashPathEffect;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.graphics.drawable.Drawable;
import android.os.SystemClock;
import android.view.View;

/** An illustration of the paired devices, never an indication of Windows protection. */
final class DeviceLinkView extends View {
    private final Paint pen = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Drawable shield;
    private final Path cable = new Path();
    private final DashPathEffect dashes = new DashPathEffect(new float[]{2.5f, 5}, 0);
    private final RadialGradient glow = new RadialGradient(132, 55, 55,
        new int[]{0x552aafbc, 0x337256bf, 0x007256bf}, null, Shader.TileMode.CLAMP);
    private boolean connected;
    private long start = SystemClock.uptimeMillis();

    DeviceLinkView(Context context) {
        super(context);
        shield = context.getDrawable(R.drawable.shield);
        shield.setBounds(65, 28, 108, 71);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        cable.moveTo(145, 51);
        cable.lineTo(184, 51);
        pen.setStrokeCap(Paint.Cap.ROUND);
    }

    void setConnected(boolean value) {
        if (value != connected) {
            connected = value;
            start = SystemClock.uptimeMillis();
            invalidate();
        }
    }

    private void frame(Canvas canvas, float x, float y, float w, float h, float r, int stroke) {
        pen.setStyle(Paint.Style.FILL);
        pen.setColor(0xff1b1930);
        canvas.drawRoundRect(x, y, x+w, y+h, r, r, pen);
        pen.setStyle(Paint.Style.STROKE);
        pen.setColor(stroke);
        pen.setStrokeWidth(2);
        canvas.drawRoundRect(x, y, x+w, y+h, r, r, pen);
    }

    @Override protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        boolean move = ValueAnimator.areAnimatorsEnabled() && isShown() && getWindowVisibility() == VISIBLE;
        float seconds = (SystemClock.uptimeMillis()-start)/1000f;
        float t = move ? Math.min(1, seconds/.55f) : 1;
        float phase = move ? Math.min(1f, seconds/1.2f) : 1f;
        paintDevices(canvas, getWidth(), getHeight(), t, phase);
        if (move && (t < 1 || (connected && phase < 1))) postInvalidateDelayed(33);
    }

    // A launcher can host ImageViews but cannot inflate this custom View.
    Bitmap widgetFrame(boolean online, float phase) {
        connected = online;
        Bitmap bitmap = Bitmap.createBitmap(240, 105, Bitmap.Config.ARGB_8888);
        paintDevices(new Canvas(bitmap), 240, 105, 1f, phase);
        return bitmap;
    }

    private void paintDevices(Canvas canvas, int width, int height, float t, float phase) {
        float size = Math.min(width/256f, height/112f);
        if (size <= 0) return;
        int tint = connected ? GuardActivity.TEAL : GuardActivity.VIOLET;
        int state = canvas.save();
        canvas.translate((width-size*256)/2, (height-size*112)/2);
        canvas.scale(size, size);
        pen.setStyle(Paint.Style.FILL);
        pen.setShader(glow);
        canvas.save();
        canvas.scale(2.15f, 1, 132, 55);
        canvas.drawRect(77, 0, 187, 110, pen);
        canvas.restore();
        pen.setShader(null);
        pen.setColor(0x538a78b2);
        for (int x=10; x<=250; x+=12) for (int y=9; y<=103; y+=12)
            canvas.drawCircle(x, y, .9f, pen);

        float drift = (1-t)*(1-t)*15;
        canvas.save();
        canvas.translate(-drift, 0);
        frame(canvas, 29, 14, 115, 71, 8, 0xffcfb6ff);
        shield.draw(canvas);
        pen.setStyle(Paint.Style.FILL);
        pen.setColor(0xffb49be6);
        canvas.drawRoundRect(19, 87, 154, 93, 3, 3, pen);
        pen.setColor(0xff594675);
        canvas.drawRoundRect(73, 87, 100, 90, 2, 2, pen);
        canvas.restore();

        pen.setStyle(Paint.Style.STROKE);
        pen.setColor(tint);
        pen.setStrokeWidth(2);
        pen.setPathEffect(dashes);
        canvas.drawPath(cable, pen);
        pen.setPathEffect(null);
        pen.setStyle(Paint.Style.FILL);
        if (connected || t < 1) {
            canvas.drawCircle(148+33*(connected ? phase : t), 51, 3, pen);
        }
        canvas.translate(drift, 0);
        frame(canvas, 185, 13, 43, 83, 9, tint);
        pen.setStrokeWidth(2.3f);
        canvas.drawLine(201, 20, 212, 20, pen);
        canvas.drawLine(201, 89, 212, 89, pen);
        pen.setStyle(Paint.Style.FILL);
        pen.setColor(connected ? 0x4043d6bf : 0x445e4b94);
        canvas.drawCircle(206.5f, 54, 14, pen);
        pen.setStrokeWidth(2.6f);
        pen.setColor(tint);
        if (connected) {
            canvas.drawLine(200, 54, 205, 59, pen);
            canvas.drawLine(205, 59, 213, 49, pen);
        } else {
            canvas.drawLine(200, 54, 213, 54, pen);
            canvas.drawLine(206.5f, 47.5f, 206.5f, 60.5f, pen);
        }
        canvas.restoreToCount(state);
    }
}
