package com.zhashu.zhabao.screensaver;

import android.service.dreams.DreamService;
import android.view.MotionEvent;
import android.view.View;

/**
 * Android 原生系统屏保服务（免 root，来电或轻触屏幕瞬间退回原厂界面）。
 */
public final class ZhaBaoDreamService extends DreamService {
    @Override
    public void onAttachedToWindow() {
        super.onAttachedToWindow();
        setInteractive(true);
        setFullscreen(true);
        setScreenBright(true);

        CoreService.ensureStarted(this);

        BoardView view = new BoardView(this);
        view.setOnTouchListener(new View.OnTouchListener() {
            @Override
            public boolean onTouch(View v, MotionEvent event) {
                if (event.getAction() == MotionEvent.ACTION_DOWN) {
                    finish();
                    return true;
                }
                return false;
            }
        });
        setContentView(view);
    }
}
