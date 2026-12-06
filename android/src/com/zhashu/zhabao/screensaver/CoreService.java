package com.zhashu.zhabao.screensaver;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.IBinder;

import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

/**
 * 极简常驻后台服务：承载内置配网/推送 HTTP 服务与定时数据采集。
 */
public final class CoreService extends Service {
    private static final String CHANNEL_ID = "zhabao_core";
    private LocalHttpServer httpServer;
    private ScheduledExecutorService scheduler;

    public static void ensureStarted(Context ctx) {
        Intent i = new Intent(ctx.getApplicationContext(), CoreService.class);
        try {
            if (Build.VERSION.SDK_INT >= 26) {
                ctx.getApplicationContext().startForegroundService(i);
            } else {
                ctx.getApplicationContext().startService(i);
            }
        } catch (Throwable ignored) {}
    }

    @Override
    public void onCreate() {
        super.onCreate();
        startFgNotification();
        ConfigStore cfg = ConfigStore.get(this);
        DataModels.Repository.get().ensureLoaded(this);

        scheduler = Executors.newSingleThreadScheduledExecutor();
        final Runnable refreshJob = new Runnable() {
            @Override
            public void run() {
                try {
                    DataFetcher.refreshAll(CoreService.this, false);
                } catch (Throwable ignored) {}
            }
        };

        final Runnable forceRefreshJob = new Runnable() {
            @Override
            public void run() {
                try {
                    DataFetcher.refreshAll(CoreService.this, true);
                } catch (Throwable ignored) {}
            }
        };

        httpServer = new LocalHttpServer(this, cfg.httpPort, new Runnable() {
            @Override
            public void run() {
                scheduler.execute(forceRefreshJob);
            }
        });
        httpServer.start();

        // 启动即刻抓一次，此后每 15 分钟静默刷新一次
        scheduler.scheduleAtFixedRate(refreshJob, 0, 15, TimeUnit.MINUTES);
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent != null && "REFRESH".equals(intent.getAction()) && scheduler != null) {
            scheduler.execute(new Runnable() {
                @Override
                public void run() {
                    DataFetcher.refreshAll(CoreService.this, true);
                }
            });
        }
        return START_STICKY;
    }

    @Override
    public void onDestroy() {
        super.onDestroy();
        if (httpServer != null) httpServer.stop();
        if (scheduler != null) scheduler.shutdownNow();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    private void startFgNotification() {
        Notification.Builder nb;
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
            NotificationChannel ch = new NotificationChannel(CHANNEL_ID, "渣宝屏保助手", NotificationManager.IMPORTANCE_MIN);
            if (nm != null) nm.createNotificationChannel(ch);
            nb = new Notification.Builder(this, CHANNEL_ID);
        } else {
            nb = new Notification.Builder(this);
        }
        Notification notif = nb.setContentTitle("渣宝屏保助手运行中")
                .setContentText("手机配网端口 :" + ConfigStore.get(this).httpPort)
                .setSmallIcon(android.R.drawable.ic_menu_info_details)
                .build();
        startForeground(1001, notif);
    }
}
