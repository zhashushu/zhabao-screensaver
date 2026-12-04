package com.zhashu.zhabao.screensaver;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Rect;
import android.os.Handler;
import android.os.Looper;
import android.view.View;

import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * 零 WebView 纯原生看板视图。
 * 自动支持：单机 Canvas 实时绘制模式 & 远程拉图模式（RGB_565 极低显存）。
 */
public final class BoardView extends View implements DataModels.Listener {
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final ExecutorService imgExec = Executors.newSingleThreadExecutor();
    private volatile Bitmap remoteBitmap;
    private volatile String cachedLocalIp = "127.0.0.1";
    private final Runnable clockTicker = new Runnable() {
        @Override
        public void run() {
            invalidate();
            ConfigStore cfg = ConfigStore.get(getContext());
            if ("remote_image".equals(cfg.renderMode) && cfg.remoteImageUrl != null && !cfg.remoteImageUrl.isEmpty()) {
                fetchRemoteImage(cfg.remoteImageUrl);
            }
            mainHandler.postDelayed(this, 30000L);
        }
    };

    public BoardView(Context context) {
        super(context);
        setKeepScreenOn(true);
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        DataModels.Repository.get().addListener(this);
        imgExec.execute(new Runnable() {
            @Override
            public void run() {
                cachedLocalIp = LocalHttpServer.getLocalIpv4();
                postInvalidate();
            }
        });
        mainHandler.removeCallbacks(clockTicker);
        mainHandler.post(clockTicker);
    }

    @Override
    protected void onDetachedFromWindow() {
        super.onDetachedFromWindow();
        DataModels.Repository.get().removeListener(this);
        mainHandler.removeCallbacks(clockTicker);
        if (remoteBitmap != null && !remoteBitmap.isRecycled()) {
            remoteBitmap.recycle();
            remoteBitmap = null;
        }
    }

    @Override
    public void onBoardUpdated() {
        postInvalidate();
    }

    private void fetchRemoteImage(final String urlStr) {
        imgExec.execute(new Runnable() {
            @Override
            public void run() {
                HttpURLConnection conn = null;
                try {
                    conn = (HttpURLConnection) new URL(urlStr).openConnection();
                    conn.setConnectTimeout(6000);
                    conn.setReadTimeout(8000);
                    BitmapFactory.Options opts = new BitmapFactory.Options();
                    opts.inPreferredConfig = Bitmap.Config.RGB_565;
                    try (InputStream is = conn.getInputStream()) {
                        Bitmap bmp = BitmapFactory.decodeStream(is, null, opts);
                        if (bmp != null) {
                            Bitmap old = remoteBitmap;
                            remoteBitmap = bmp;
                            postInvalidate();
                            if (old != null && !old.isRecycled()) old.recycle();
                        }
                    }
                } catch (Throwable ignored) {
                } finally {
                    if (conn != null) conn.disconnect();
                }
            }
        });
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        int w = getWidth();
        int h = getHeight();
        if (w <= 0 || h <= 0) return;

        ConfigStore cfg = ConfigStore.get(getContext());
        if ("remote_image".equals(cfg.renderMode) && remoteBitmap != null && !remoteBitmap.isRecycled()) {
            canvas.drawBitmap(remoteBitmap, null, new Rect(0, 0, w, h), null);
            return;
        }

        List<DataModels.Card> cards = DataModels.Repository.get().snapshotAll();
        BoardCanvasRenderer.render(canvas, w, h, cfg, cards, cachedLocalIp);
    }
}
