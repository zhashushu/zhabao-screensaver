package com.zhashu.zhabao.screensaver;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import org.json.JSONObject;

/**
 * 供 For AI 工具（zhabaoctl）通过 ADB 广播一次性静默注入初始配置，免去在门禁小屏手打。
 */
public final class ConfigBroadcastReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        if (intent == null) return;
        ConfigStore cfg = ConfigStore.get(context);
        try {
            String jsonStr = intent.getStringExtra("config_json");
            if (jsonStr != null && !jsonStr.trim().isEmpty()) {
                cfg.applyJson(new JSONObject(jsonStr));
            } else {
                JSONObject obj = new JSONObject();
                if (intent.hasExtra("city")) obj.put("city", intent.getStringExtra("city"));
                if (intent.hasExtra("province")) obj.put("province", intent.getStringExtra("province"));
                if (intent.hasExtra("theme")) obj.put("theme", intent.getStringExtra("theme"));
                if (intent.hasExtra("modules")) obj.put("modules", intent.getStringExtra("modules"));
                if (intent.hasExtra("render_mode")) obj.put("render_mode", intent.getStringExtra("render_mode"));
                if (intent.hasExtra("remote_image_url")) obj.put("remote_image_url", intent.getStringExtra("remote_image_url"));
                cfg.applyJson(obj);
            }
            cfg.save(context);
            CoreService.ensureStarted(context);
            Intent refresh = new Intent(context.getApplicationContext(), CoreService.class);
            refresh.setAction("REFRESH");
            context.getApplicationContext().startService(refresh);
        } catch (Throwable ignored) {}
    }
}
