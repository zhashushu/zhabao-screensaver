package com.zhashu.zhabao.screensaver;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/**
 * 开机自启广播接收器：设备断电重启后自动恢复后台服务，彻底不依赖 ADB。
 */
public final class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        CoreService.ensureStarted(context);
    }
}
