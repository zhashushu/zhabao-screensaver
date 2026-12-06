package com.zhashu.zhabao.screensaver;

import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;

import org.json.JSONArray;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * 纯原生 Android Canvas 响应式看板渲染器（零 WebView、自动适配任意屏幕分辨率）。
 * 内置两套主题：door（中式暗夜·暖金双线海棠回纹角）与 light（现代白板）。
 */
public final class BoardCanvasRenderer {

    private static final class Palette {
        int bgTop, bgBot;
        int cardBg, cardBorder, cardInner;
        int accent, textMain, textSub, textMuted;
        int trackBg;
        int okColor, warnColor, critColor;
        int badgeBg, badgeBorder, badgeText;
        boolean chineseCorner;
    }

    private static Palette palette(String theme) {
        Palette p = new Palette();
        if ("light".equals(theme)) {
            p.bgTop = Color.rgb(243, 246, 251);
            p.bgBot = Color.rgb(230, 237, 247);
            p.cardBg = Color.rgb(255, 255, 255);
            p.cardBorder = Color.rgb(214, 224, 236);
            p.cardInner = Color.TRANSPARENT;
            p.accent = Color.rgb(37, 99, 235);
            p.textMain = Color.rgb(15, 23, 42);
            p.textSub = Color.rgb(71, 85, 105);
            p.textMuted = Color.rgb(120, 136, 158);
            p.trackBg = Color.rgb(226, 232, 240);
            p.okColor = Color.rgb(16, 163, 102);
            p.warnColor = Color.rgb(217, 119, 6);
            p.critColor = Color.rgb(220, 38, 38);
            p.badgeBg = Color.rgb(254, 243, 199);
            p.badgeBorder = Color.rgb(245, 158, 11);
            p.badgeText = Color.rgb(180, 83, 9);
            p.chineseCorner = false;
        } else if ("oled".equals(theme)) {
            // 电视 / OLED 屏纯黑护眼防烧屏主题
            p.bgTop = Color.rgb(0, 0, 0);
            p.bgBot = Color.rgb(0, 0, 0);
            p.cardBg = Color.rgb(16, 18, 22);
            p.cardBorder = Color.rgb(52, 58, 70);
            p.cardInner = Color.TRANSPARENT;
            p.accent = Color.rgb(245, 200, 90);
            p.textMain = Color.rgb(244, 246, 250);
            p.textSub = Color.rgb(186, 194, 208);
            p.textMuted = Color.rgb(122, 132, 148);
            p.trackBg = Color.rgb(30, 34, 42);
            p.okColor = Color.rgb(52, 211, 153);
            p.warnColor = Color.rgb(251, 191, 36);
            p.critColor = Color.rgb(248, 113, 113);
            p.badgeBg = Color.argb(46, 251, 191, 36);
            p.badgeBorder = Color.argb(185, 251, 191, 36);
            p.badgeText = Color.rgb(251, 191, 36);
            p.chineseCorner = false;
        } else {
            // 默认：door 中式暗夜主题（暖金双线框 + 回纹角）
            p.bgTop = Color.rgb(34, 37, 42);
            p.bgBot = Color.rgb(18, 20, 23);
            p.cardBg = Color.rgb(41, 45, 50);
            p.cardBorder = Color.rgb(176, 158, 118);
            p.cardInner = Color.rgb(104, 95, 74);
            p.accent = Color.rgb(232, 205, 130);
            p.textMain = Color.rgb(245, 242, 235);
            p.textSub = Color.rgb(198, 192, 178);
            p.textMuted = Color.rgb(138, 136, 130);
            p.trackBg = Color.rgb(26, 29, 34);
            p.okColor = Color.rgb(74, 198, 140);
            p.warnColor = Color.rgb(236, 158, 74);
            p.critColor = Color.rgb(222, 92, 74);
            p.badgeBg = Color.argb(52, 236, 158, 74);
            p.badgeBorder = Color.argb(175, 236, 158, 74);
            p.badgeText = Color.rgb(242, 186, 112);
            p.chineseCorner = true;
        }
        return p;
    }

    public static void render(Canvas canvas, int w, int h, ConfigStore cfg, List<DataModels.Card> cards, String localIp) {
        if (w <= 0 || h <= 0) return;
        Palette p = palette(cfg.theme);

        // 1. 背景渐变
        Paint bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        bgPaint.setShader(new LinearGradient(0, 0, 0, h, p.bgTop, p.bgBot, Shader.TileMode.CLAMP));
        canvas.drawRect(0, 0, w, h, bgPaint);

        float unit = Math.min(w, h);
        float pad = Math.max(12f, unit * 0.032f);
        float headerH = 0f;
        if (!"none".equals(cfg.headerStyle)) {
            float factor = "compact".equals(cfg.headerStyle) ? 0.085f : 0.115f;
            headerH = Math.max(38f, Math.min(88f, h * factor));
            drawHeader(canvas, w, pad, headerH, p, cfg, localIp);
        }

        // 3. 声明式网格布局（优先按 AI 下发的 slots 渲染，未配置时自动自适应均分）
        int count = cards.size();
        if (count == 0) {
            Paint tp = makeTextPaint(Math.max(18f, unit * 0.045f) * cfg.fontScale, p.textMuted, false);
            tp.setTextAlign(Paint.Align.CENTER);
            canvas.drawText("正在加载数据... 手机访问 http://" + localIp + ":" + cfg.httpPort + " 配置", w / 2f, h / 2f, tp);
            return;
        }

        float gridTop = headerH > 0 ? (headerH + pad * 0.6f) : pad;
        float gridH = Math.max(100f, h - gridTop - pad);
        float gap = Math.max(10f, pad * 0.7f);
        long nowMs = System.currentTimeMillis();

        // 尝试解析 AI 自定义 Bento Grid slots
        if (cfg.gridCols > 0 && cfg.gridRows > 0 && cfg.layoutSlotsJson != null && cfg.layoutSlotsJson.length() > 2) {
            try {
                JSONArray slots = new JSONArray(cfg.layoutSlotsJson);
                if (slots.length() > 0) {
                    Map<String, DataModels.Card> byId = new HashMap<>();
                    for (DataModels.Card c : cards) byId.put(c.id, c);

                    float cellW = (w - pad * 2f - gap * (cfg.gridCols - 1)) / cfg.gridCols;
                    float cellH = (gridH - gap * (cfg.gridRows - 1)) / cfg.gridRows;
                    for (int i = 0; i < slots.length(); i++) {
                        JSONObject s = slots.optJSONObject(i);
                        if (s == null) continue;
                        String cid = s.optString("card_id", "");
                        DataModels.Card card = byId.get(cid);
                        if (card == null) continue;
                        int col = Math.max(0, Math.min(cfg.gridCols - 1, s.optInt("col", 0)));
                        int row = Math.max(0, Math.min(cfg.gridRows - 1, s.optInt("row", 0)));
                        int cSpan = Math.max(1, Math.min(cfg.gridCols - col, s.optInt("col_span", 1)));
                        int rSpan = Math.max(1, Math.min(cfg.gridRows - row, s.optInt("row_span", 1)));
                        float left = pad + col * (cellW + gap);
                        float top = gridTop + row * (cellH + gap);
                        float right = left + cSpan * cellW + (cSpan - 1) * gap;
                        float bottom = top + rSpan * cellH + (rSpan - 1) * gap;
                        drawCard(canvas, new RectF(left, top, right, bottom), card, p, nowMs, cfg.fontScale);
                    }
                    return;
                }
            } catch (Throwable ignored) {}
        }

        // 兜底：未配置 slots 时按屏幕宽高比自动均分
        float ratio = (float) w / (float) h;
        int cols;
        if (ratio >= 2.2f) {
            cols = Math.min(count, 4);           // 超宽带鱼屏（如 1920x515）
        } else if (ratio >= 1.25f) {
            cols = count <= 2 ? count : Math.min(count, 3); // 标准横屏门禁/平板
        } else if (ratio >= 0.8f) {
            cols = count == 1 ? 1 : 2;           // 方形中控屏
        } else {
            cols = 1;                            // 竖屏旧手机
        }
        int rows = (int) Math.ceil((double) count / cols);

        float cellW = (w - pad * 2f - gap * (cols - 1)) / cols;
        float cellH = (gridH - gap * (rows - 1)) / rows;

        for (int i = 0; i < count; i++) {
            int r = i / cols;
            int c = i % cols;
            float left = pad + c * (cellW + gap);
            float top = gridTop + r * (cellH + gap);
            RectF rect = new RectF(left, top, left + cellW, top + cellH);
            drawCard(canvas, rect, cards.get(i), p, nowMs, cfg.fontScale);
        }
    }

    private static void drawHeader(Canvas canvas, int w, float pad, float headerH, Palette p, ConfigStore cfg, String localIp) {
        Date now = new Date();
        String timeStr = new SimpleDateFormat("HH:mm", Locale.CHINA).format(now);
        String dateStr = new SimpleDateFormat("MM月dd日 EEEE", Locale.CHINA).format(now);

        Paint timePaint = makeTextPaint(headerH * 0.62f, p.accent, true);
        float baseY = pad * 0.45f + headerH * 0.68f;
        canvas.drawText(timeStr, pad, baseY, timePaint);

        float timeW = timePaint.measureText(timeStr);
        Paint datePaint = makeTextPaint(headerH * 0.30f, p.textSub, false);
        canvas.drawText(dateStr + " · " + cfg.city, pad + timeW + pad * 0.6f, baseY - headerH * 0.06f, datePaint);

        // 右上角显示配网地址小字（不抢视觉）
        String tip = "渣宝屏保 · http://" + localIp + ":" + cfg.httpPort;
        Paint tipPaint = makeTextPaint(Math.max(11f, headerH * 0.24f), p.textMuted, false);
        tipPaint.setTextAlign(Paint.Align.RIGHT);
        canvas.drawText(tip, w - pad, baseY - headerH * 0.06f, tipPaint);

        // 顶栏细分割线
        Paint linePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        linePaint.setColor(p.chineseCorner ? p.cardInner : p.cardBorder);
        linePaint.setStrokeWidth(1.5f);
        canvas.drawLine(pad, headerH + pad * 0.15f, w - pad, headerH + pad * 0.15f, linePaint);
    }

    private static void drawCard(Canvas canvas, RectF rect, DataModels.Card card, Palette p, long nowMs, float fontScale) {
        float radius = p.chineseCorner ? 4f : 14f;
        Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
        fill.setColor(p.cardBg);
        canvas.drawRoundRect(rect, radius, radius, fill);

        Paint border = new Paint(Paint.ANTI_ALIAS_FLAG);
        border.setStyle(Paint.Style.STROKE);
        border.setColor(p.cardBorder);
        border.setStrokeWidth(p.chineseCorner ? 2.2f : 1.8f);
        canvas.drawRoundRect(rect, radius, radius, border);

        if (p.chineseCorner) {
            // 中式内层细线 + 四角回纹包角
            float inset = 6f;
            RectF inner = new RectF(rect.left + inset, rect.top + inset, rect.right - inset, rect.bottom - inset);
            Paint innerPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
            innerPaint.setStyle(Paint.Style.STROKE);
            innerPaint.setColor(p.cardInner);
            innerPaint.setStrokeWidth(1.2f);
            canvas.drawRect(inner, innerPaint);

            float cornerLen = Math.min(18f, Math.min(rect.width(), rect.height()) * 0.08f);
            Paint cornerPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
            cornerPaint.setColor(p.accent);
            cornerPaint.setStrokeWidth(2.6f);
            drawCorner(canvas, rect.left, rect.top, cornerLen, cornerLen, cornerPaint);
            drawCorner(canvas, rect.right, rect.top, -cornerLen, cornerLen, cornerPaint);
            drawCorner(canvas, rect.left, rect.bottom, cornerLen, -cornerLen, cornerPaint);
            drawCorner(canvas, rect.right, rect.bottom, -cornerLen, -cornerLen, cornerPaint);
        }

        float cPad = Math.max(12f, Math.min(rect.width(), rect.height()) * 0.065f);
        float titleSize = Math.max(15f, Math.min(28f, rect.height() * 0.095f)) * fontScale;
        float titleY = rect.top + cPad + titleSize;

        // 标题菱形点（中式）或竖条（白板）
        Paint markPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        markPaint.setColor(p.accent);
        float textStartX = rect.left + cPad;
        if (p.chineseCorner) {
            float d = titleSize * 0.32f;
            float cx = textStartX + d;
            float cy = titleY - titleSize * 0.34f;
            Path diamond = new Path();
            diamond.moveTo(cx, cy - d);
            diamond.lineTo(cx + d, cy);
            diamond.lineTo(cx, cy + d);
            diamond.lineTo(cx - d, cy);
            diamond.close();
            canvas.drawPath(diamond, markPaint);
            textStartX += d * 2.8f;
        } else {
            canvas.drawRoundRect(new RectF(textStartX, titleY - titleSize * 0.78f, textStartX + 4f, titleY + 2f), 2f, 2f, markPaint);
            textStartX += 11f;
        }

        Paint titlePaint = makeTextPaint(titleSize, p.textMain, true);
        canvas.drawText(ellipsize(card.title, titlePaint, rect.width() - cPad * 2.6f), textStartX, titleY, titlePaint);

        if (card.subtitle != null && !card.subtitle.isEmpty()) {
            Paint subPaint = makeTextPaint(Math.max(10f, titleSize * 0.56f), p.textMuted, false);
            String subText = card.isExpired(nowMs) ? (card.subtitle + " · 已过期") : card.subtitle;
            canvas.drawText(ellipsize(subText, subPaint, rect.width() - cPad * 2.4f),
                    rect.left + cPad, titleY + titleSize * 0.78f, subPaint);
        }

        // 绘制卡片行项
        float bodyTop = titleY + (card.subtitle != null && !card.subtitle.isEmpty() ? titleSize * 1.35f : titleSize * 0.8f);
        float bodyBottom = rect.bottom - cPad;
        float availH = Math.max(20f, bodyBottom - bodyTop);
        int n = card.items.size();
        if (n == 0) return;

        int maxRows = Math.min(n, Math.max(1, (int) (availH / (32f * fontScale))));
        float rowH = availH / maxRows;
        float labelSize = Math.max(12f, Math.min(24f, rowH * 0.34f * fontScale));
        float valSize = Math.max(13f, Math.min(26f, rowH * 0.38f * fontScale));

        for (int i = 0; i < maxRows; i++) {
            DataModels.CardItem it = card.items.get(i);
            float yTop = bodyTop + i * rowH;
            int col = levelColor(it.level, p);

            Paint lblPaint = makeTextPaint(labelSize, p.textMain, false);
            Paint valPaint = makeTextPaint(valSize, col, true);
            valPaint.setTextAlign(Paint.Align.RIGHT);

            float textY = yTop + labelSize * 1.05f;
            float rightX = rect.right - cPad;
            String valStr = it.value == null ? "" : it.value;
            float valW = valPaint.measureText(valStr);
            boolean hasBadge = it.badge != null && !it.badge.isEmpty();
            float badgeReserved = 0f;
            Paint badgeTextPaint = null;
            float badgePadX = 0f;
            float badgeW = 0f;
            if (hasBadge) {
                float bSize = Math.max(9f, labelSize * 0.62f);
                badgeTextPaint = makeTextPaint(bSize, p.badgeText, true);
                badgePadX = bSize * 0.45f;
                badgeW = badgeTextPaint.measureText(it.badge) + badgePadX * 2f;
                badgeReserved = badgeW + 8f;
            }
            float maxLblW = Math.max(36f, rect.width() - cPad * 2f - valW - badgeReserved - 10f);
            String drawnLbl = ellipsize(it.label, lblPaint, maxLblW);
            canvas.drawText(drawnLbl, rect.left + cPad, textY, lblPaint);

            boolean badgeDrawnInline = false;
            if (hasBadge && badgeTextPaint != null) {
                float bLeft = rect.left + cPad + lblPaint.measureText(drawnLbl) + 7f;
                if (bLeft + badgeW <= rightX - valW - 6f) {
                    float bSize = badgeTextPaint.getTextSize();
                    float bTop = textY - bSize * 1.08f;
                    float bBot = textY + bSize * 0.24f;
                    RectF bRect = new RectF(bLeft, bTop, bLeft + badgeW, bBot);
                    float bRad = (bBot - bTop) * 0.45f;
                    Paint bFill = new Paint(Paint.ANTI_ALIAS_FLAG);
                    bFill.setColor(p.badgeBg);
                    canvas.drawRoundRect(bRect, bRad, bRad, bFill);
                    Paint bStroke = new Paint(Paint.ANTI_ALIAS_FLAG);
                    bStroke.setStyle(Paint.Style.STROKE);
                    bStroke.setColor(p.badgeBorder);
                    bStroke.setStrokeWidth(1.1f);
                    canvas.drawRoundRect(bRect, bRad, bRad, bStroke);
                    canvas.drawText(it.badge, bLeft + badgePadX, textY - bSize * 0.12f, badgeTextPaint);
                    badgeDrawnInline = true;
                }
            }
            canvas.drawText(valStr, rightX, textY, valPaint);

            String subDisplay = it.sub;
            if (hasBadge && !badgeDrawnInline) {
                subDisplay = (subDisplay == null || subDisplay.isEmpty())
                        ? ("[" + it.badge + "]")
                        : ("[" + it.badge + "] " + subDisplay);
            }

            if ("progress".equals(it.type) && it.percent >= 0f) {
                float barTop = textY + rowH * 0.14f;
                float barH = Math.max(6f, Math.min(11f, rowH * 0.16f));
                RectF track = new RectF(rect.left + cPad, barTop, rightX, barTop + barH);
                Paint trackPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
                trackPaint.setColor(p.trackBg);
                canvas.drawRoundRect(track, barH / 2f, barH / 2f, trackPaint);

                float fillW = track.width() * (it.percent / 100f);
                if (fillW > 2f) {
                    Paint barPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
                    barPaint.setColor(col);
                    canvas.drawRoundRect(new RectF(track.left, track.top, track.left + fillW, track.bottom),
                            barH / 2f, barH / 2f, barPaint);
                }
                if (subDisplay != null && !subDisplay.isEmpty() && rowH > labelSize * 2.5f) {
                    Paint subP = makeTextPaint(Math.max(10f, labelSize * 0.72f), p.textMuted, false);
                    canvas.drawText(ellipsize(subDisplay, subP, rect.width() - cPad * 2f),
                            rect.left + cPad, barTop + barH + labelSize * 0.82f, subP);
                }
            } else if (subDisplay != null && !subDisplay.isEmpty()) {
                Paint subP = makeTextPaint(Math.max(10f, labelSize * 0.74f), p.textMuted, false);
                canvas.drawText(ellipsize(subDisplay, subP, rect.width() - cPad * 2f),
                        rect.left + cPad, textY + labelSize * 0.95f, subP);
            }
        }
    }

    private static void drawCorner(Canvas canvas, float x, float y, float dx, float dy, Paint paint) {
        canvas.drawLine(x, y, x + dx, y, paint);
        canvas.drawLine(x, y, x, y + dy, paint);
    }

    private static int levelColor(String level, Palette p) {
        if ("crit".equals(level)) return p.critColor;
        if ("warn".equals(level)) return p.warnColor;
        if ("muted".equals(level)) return p.textMuted;
        return p.okColor;
    }

    private static Paint makeTextPaint(float size, int color, boolean bold) {
        Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        paint.setColor(color);
        paint.setTextSize(size);
        paint.setTypeface(bold ? Typeface.DEFAULT_BOLD : Typeface.DEFAULT);
        return paint;
    }

    private static String ellipsize(String s, Paint paint, float maxWidth) {
        if (s == null) return "";
        if (paint.measureText(s) <= maxWidth) return s;
        String dots = "…";
        float dw = paint.measureText(dots);
        int end = s.length();
        while (end > 0 && paint.measureText(s, 0, end) + dw > maxWidth) {
            end--;
        }
        return s.substring(0, end) + dots;
    }
}
