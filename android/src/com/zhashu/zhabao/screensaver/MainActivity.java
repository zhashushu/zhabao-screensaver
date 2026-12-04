package com.zhashu.zhabao.screensaver;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.provider.Settings;
import android.view.View;
import android.view.WindowManager;
import android.widget.Toast;

/**
 * 主界面：适用于任意旧手机/平板/电视/中控屏，打开即全屏看板。
 * 长按屏幕可快捷切换主题，双击打开系统屏保设置。
 */
public final class MainActivity extends Activity {
    private long lastTapMs = 0L;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON
                | WindowManager.LayoutParams.FLAG_FULLSCREEN);

        CoreService.ensureStarted(this);

        BoardView boardView = new BoardView(this);
        boardView.setOnLongClickListener(new View.OnLongClickListener() {
            @Override
            public boolean onLongClick(View v) {
                ConfigStore cfg = ConfigStore.get(MainActivity.this);
                cfg.theme = "door".equals(cfg.theme) ? "light" : "door";
                cfg.save(MainActivity.this);
                DataModels.Repository.get().notifyChanged();
                Toast.makeText(MainActivity.this,
                        "已切换主题：" + ("door".equals(cfg.theme) ? "中式暗夜" : "现代白板"),
                        Toast.LENGTH_SHORT).show();
                return true;
            }
        });
        boardView.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                long now = System.currentTimeMillis();
                if (now - lastTapMs < 400L) {
                    try {
                        startActivity(new Intent(Settings.ACTION_DREAM_SETTINGS));
                    } catch (Throwable e) {
                        Toast.makeText(MainActivity.this, "当前系统不支持系统屏保设置，可直接保持本页常亮", Toast.LENGTH_SHORT).show();
                    }
                }
                lastTapMs = now;
            }
        });

        setContentView(boardView);
        hideSystemUi();
    }

    @Override
    protected void onResume() {
        super.onResume();
        hideSystemUi();
    }

    private void hideSystemUi() {
        getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }
}
