package com.zhashu.zhabao.screensaver;

import android.content.Context;
import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CopyOnWriteArrayList;

/**
 * 统一开放卡片数据模型与线程安全仓库。
 * 内置模块与外部 Push API（HA/NAS/自定义脚本）共享同一套渲染原语。
 */
public final class DataModels {
    public static final class CardItem {
        public String type = "kv";      // kv | progress | metric | alert
        public String label = "";
        public String value = "";
        public String sub = "";
        public float percent = -1f;     // 0..100 for progress
        public String level = "ok";     // ok | warn | crit | muted
        public String badge = "";       // 可选轻量状态角标，如「数据陈旧」

        public CardItem() {}

        public static CardItem kv(String label, String value, String level) {
            CardItem it = new CardItem();
            it.type = "kv";
            it.label = label;
            it.value = value;
            it.level = level;
            return it;
        }

        public static CardItem progress(String label, String value, String sub, float percent, String level) {
            CardItem it = new CardItem();
            it.type = "progress";
            it.label = label;
            it.value = value;
            it.sub = sub;
            it.percent = Math.max(0f, Math.min(100f, percent));
            it.level = level;
            return it;
        }

        public static CardItem metric(String label, String value, String sub, String level) {
            CardItem it = new CardItem();
            it.type = "metric";
            it.label = label;
            it.value = value;
            it.sub = sub;
            it.level = level;
            return it;
        }

        public JSONObject toJson() {
            JSONObject o = new JSONObject();
            try {
                o.put("type", type);
                o.put("label", label);
                o.put("value", value);
                if (sub != null && !sub.isEmpty()) o.put("sub", sub);
                if (percent >= 0) o.put("percent", percent);
                o.put("level", level);
                if (badge != null && !badge.isEmpty()) o.put("badge", badge);
            } catch (Throwable ignored) {}
            return o;
        }

        public static CardItem fromJson(JSONObject o) {
            CardItem it = new CardItem();
            it.type = o.optString("type", "kv");
            it.label = o.optString("label", "");
            it.value = o.optString("value", "");
            it.sub = o.optString("sub", "");
            it.percent = (float) o.optDouble("percent", -1.0);
            it.level = o.optString("level", "ok");
            it.badge = o.optString("badge", "");
            return it;
        }
    }

    public static final class Card {
        public String id = "";
        public String title = "";
        public String subtitle = "";
        public int priority = 50;
        public long updatedAtMs = System.currentTimeMillis();
        public int ttlSec = 86400;
        public boolean external = false;
        public List<CardItem> items = new ArrayList<>();

        public boolean isExpired(long nowMs) {
            return ttlSec > 0 && (nowMs - updatedAtMs) > (ttlSec * 1000L);
        }

        public JSONObject toJson() {
            JSONObject o = new JSONObject();
            try {
                o.put("id", id);
                o.put("title", title);
                o.put("subtitle", subtitle);
                o.put("priority", priority);
                o.put("updated_at_ms", updatedAtMs);
                o.put("ttl_sec", ttlSec);
                o.put("external", external);
                JSONArray arr = new JSONArray();
                for (CardItem it : items) arr.put(it.toJson());
                o.put("items", arr);
            } catch (Throwable ignored) {}
            return o;
        }

        public static Card fromJson(String id, JSONObject o, boolean isExternal) {
            Card c = new Card();
            c.id = (id != null && !id.isEmpty()) ? id : o.optString("id", "custom");
            c.title = o.optString("title", c.id);
            c.subtitle = o.optString("subtitle", "");
            c.priority = o.optInt("priority", 50);
            c.updatedAtMs = o.optLong("updated_at_ms", System.currentTimeMillis());
            c.ttlSec = o.optInt("ttl_sec", 86400);
            c.external = isExternal;
            JSONArray arr = o.optJSONArray("items");
            if (arr != null) {
                for (int i = 0; i < arr.length(); i++) {
                    JSONObject io = arr.optJSONObject(i);
                    if (io != null) c.items.add(CardItem.fromJson(io));
                }
            }
            return c;
        }
    }

    public interface Listener {
        void onBoardUpdated();
    }

    public static final class Repository {
        private static final String EXTERNAL_FILE = "zhabao_ext_cards.json";
        private static final Repository INSTANCE = new Repository();

        private final Map<String, Card> builtinCards = new LinkedHashMap<>();
        private final Map<String, Card> externalCards = new LinkedHashMap<>();
        private final CopyOnWriteArrayList<Listener> listeners = new CopyOnWriteArrayList<>();
        private boolean loadedExternal = false;

        public static Repository get() {
            return INSTANCE;
        }

        public void addListener(Listener l) {
            if (l != null && !listeners.contains(l)) listeners.add(l);
        }

        public void removeListener(Listener l) {
            listeners.remove(l);
        }

        public void notifyChanged() {
            for (Listener l : listeners) {
                try { l.onBoardUpdated(); } catch (Throwable ignored) {}
            }
        }

        public synchronized void ensureLoaded(Context ctx) {
            if (loadedExternal) return;
            loadedExternal = true;
            File f = new File(ctx.getApplicationContext().getFilesDir(), EXTERNAL_FILE);
            if (!f.exists()) return;
            try (FileInputStream fis = new FileInputStream(f)) {
                ByteArrayOutputStream bos = new ByteArrayOutputStream();
                byte[] buf = new byte[4096];
                int n;
                while ((n = fis.read(buf)) > 0) bos.write(buf, 0, n);
                JSONObject root = new JSONObject(new String(bos.toByteArray(), StandardCharsets.UTF_8));
                JSONArray names = root.names();
                if (names != null) {
                    for (int i = 0; i < names.length(); i++) {
                        String k = names.optString(i);
                        JSONObject co = root.optJSONObject(k);
                        if (co != null) externalCards.put(k, Card.fromJson(k, co, true));
                    }
                }
            } catch (Throwable ignored) {}
        }

        private synchronized void persistExternal(Context ctx) {
            File f = new File(ctx.getApplicationContext().getFilesDir(), EXTERNAL_FILE);
            JSONObject root = new JSONObject();
            try {
                for (Map.Entry<String, Card> e : externalCards.entrySet()) {
                    root.put(e.getKey(), e.getValue().toJson());
                }
                try (FileOutputStream fos = new FileOutputStream(f)) {
                    fos.write(root.toString().getBytes(StandardCharsets.UTF_8));
                }
            } catch (Throwable ignored) {}
        }

        public synchronized void putBuiltin(Card card) {
            builtinCards.put(card.id, card);
        }

        public synchronized void removeBuiltin(String id) {
            builtinCards.remove(id);
        }

        public synchronized void putExternal(Context ctx, Card card) {
            ensureLoaded(ctx);
            card.external = true;
            card.updatedAtMs = System.currentTimeMillis();
            externalCards.put(card.id, card);
            persistExternal(ctx);
            notifyChanged();
        }

        public synchronized boolean deleteExternal(Context ctx, String id) {
            ensureLoaded(ctx);
            boolean removed = externalCards.remove(id) != null;
            if (removed) {
                persistExternal(ctx);
                notifyChanged();
            }
            return removed;
        }

        public synchronized List<Card> snapshotAll() {
            List<Card> list = new ArrayList<>();
            list.addAll(builtinCards.values());
            list.addAll(externalCards.values());
            Collections.sort(list, new Comparator<Card>() {
                @Override
                public int compare(Card a, Card b) {
                    return Integer.compare(a.priority, b.priority);
                }
            });
            return list;
        }

        public synchronized JSONArray toJsonArray() {
            JSONArray arr = new JSONArray();
            for (Card c : snapshotAll()) arr.put(c.toJson());
            return arr;
        }
    }
}
