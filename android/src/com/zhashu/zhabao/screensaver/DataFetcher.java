package com.zhashu.zhabao.screensaver;

import android.content.Context;
import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.Calendar;
import java.util.Locale;

/**
 * 零依赖单机数据采集器（全原生 HttpURLConnection，单次流量 <50KB）。
 * 支持：水电燃气、全国省市油价、上海金价 AU9999、实时天气、可选 HA 直连。
 */
public final class DataFetcher {

    private static final long WATER_REFRESH_INTERVAL_MS = 2L * 60L * 60L * 1000L;

    public static void refreshAll(Context ctx) {
        refreshAll(ctx, false);
    }

    public static void refreshAll(Context ctx, boolean forceWater) {
        ConfigStore cfg = ConfigStore.get(ctx);
        DataModels.Repository repo = DataModels.Repository.get();
        repo.ensureLoaded(ctx);

        // 1. 水电燃气卡片（先秒级渲染缓存，再按需执行分城水务免登自动抓取）
        if (cfg.isModuleEnabled("utility")) {
            repo.putBuiltin(buildUtilityCard(cfg));
            if (refreshWaterIfNeeded(ctx, cfg, forceWater)) {
                repo.putBuiltin(buildUtilityCard(cfg));
            }
        } else {
            repo.removeBuiltin("utility");
        }

        // 2. 油价与金价卡片（国内公开直连，免 Key）
        boolean wantOil = cfg.isModuleEnabled("oil");
        boolean wantGold = cfg.isModuleEnabled("gold");
        if (wantOil || wantGold) {
            repo.putBuiltin(buildMarketCard(cfg, wantOil, wantGold));
        } else {
            repo.removeBuiltin("market");
        }

        // 3. 城市天气卡片
        if (cfg.isModuleEnabled("weather")) {
            repo.putBuiltin(buildWeatherCard(cfg));
        } else {
            repo.removeBuiltin("weather");
        }

        // 4. 可选 Home Assistant 原生直连卡片
        if (cfg.haEnabled && cfg.haUrl != null && !cfg.haUrl.isEmpty()
                && cfg.haToken != null && !cfg.haToken.isEmpty() && !cfg.haEntities.isEmpty()) {
            repo.putBuiltin(buildHaCard(cfg));
        } else {
            repo.removeBuiltin("ha_direct");
        }

        repo.notifyChanged();
    }

    private static boolean refreshWaterIfNeeded(Context ctx, ConfigStore cfg, boolean forceWater) {
        if (!cfg.isWaterAutoActive()) return false;
        long now = System.currentTimeMillis();
        boolean need = forceWater || cfg.waterLastSuccessMs <= 0L || cfg.waterStale
                || (now - cfg.waterLastSuccessMs) >= WATER_REFRESH_INTERVAL_MS;
        if (!need) return false;

        WaterFetcher.FetchResult res = WaterFetcher.fetch(cfg.waterCity, cfg.getWaterMeterNo());
        if (res.ok) {
            cfg.waterBalance = res.balance;
            cfg.waterStale = false;
            cfg.waterLastSuccessMs = System.currentTimeMillis();
            cfg.waterLastError = "";
            cfg.save(ctx);
        } else {
            // 失败降级兜底：严禁清空或归零，保留上一次有效水费余额并标记数据陈旧
            cfg.waterStale = true;
            cfg.waterLastError = res.error;
            cfg.save(ctx);
        }
        return true;
    }

    private static DataModels.Card buildUtilityCard(ConfigStore cfg) {
        DataModels.Card card = new DataModels.Card();
        card.id = "utility";
        card.title = "水电燃气余额";
        card.subtitle = cfg.city + (cfg.isWaterAutoActive() ? " · 水费免登自动同步" : " · 手机扫码可随时更新");
        card.priority = 10;
        card.updatedAtMs = System.currentTimeMillis();

        int dayOfMonth = Math.max(1, Calendar.getInstance().get(Calendar.DAY_OF_MONTH));

        card.items.add(makeUtilityItem("电费", cfg.elecBalance, cfg.elecUsage, cfg.elecMonthCost, cfg.elecAutoPay, dayOfMonth));
        card.items.add(makeUtilityItem("燃气", cfg.gasBalance, cfg.gasUsage, cfg.gasMonthCost, cfg.gasAutoPay, dayOfMonth));
        card.items.add(makeWaterItem(cfg, dayOfMonth));
        return card;
    }

    private static DataModels.CardItem makeWaterItem(ConfigStore cfg, int dayOfMonth) {
        if (cfg.isWaterAutoActive()) {
            if (cfg.waterBalance < 0) {
                String sub = cfg.waterStale ? "抓取失败，后台自动重试" : "免登自动同步中";
                DataModels.CardItem pending = DataModels.CardItem.progress("水费", "待同步", sub, 0f, "muted");
                if (cfg.waterStale) pending.badge = "数据陈旧";
                return pending;
            }
            DataModels.CardItem item = makeUtilityItem(
                    "水费", cfg.waterBalance, cfg.waterUsage, cfg.waterMonthCost, cfg.waterAutoPay, dayOfMonth);
            if (cfg.waterStale) {
                item.badge = "数据陈旧";
            } else {
                item.sub = (item.sub == null || item.sub.isEmpty()) ? "自动同步" : (item.sub + " · 自动");
            }
            return item;
        }
        if (cfg.waterBalance < 0) {
            String hint = WaterFetcher.isSupportedCity(cfg.waterCity)
                    ? "扫码填写水表户号可自动同步"
                    : "当前城市暂不支持自动，可扫码录入或推送";
            return DataModels.CardItem.progress("水费", "待录入", hint, 0f, "muted");
        }
        return makeUtilityItem("水费", cfg.waterBalance, cfg.waterUsage, cfg.waterMonthCost, cfg.waterAutoPay, dayOfMonth);
    }

    private static DataModels.CardItem makeUtilityItem(
            String name, double balance, String usage, double monthCost, boolean autoPay, int dayOfMonth) {
        if (balance < 0) {
            return DataModels.CardItem.progress(name, "待录入", "手机扫码配置页录入", 0f, "muted");
        }
        String val = String.format(Locale.CHINA, "¥%.2f", balance);
        float daysLeft = 30f;
        if (monthCost > 0.1) {
            double daily = monthCost / Math.max(1.0, (double) dayOfMonth);
            daysLeft = (float) Math.max(0.0, balance / Math.max(0.01, daily));
        }
        StringBuilder sub = new StringBuilder();
        if (usage != null && !usage.isEmpty()) sub.append(usage).append(" · ");
        if (monthCost > 0.1) {
            sub.append(String.format(Locale.CHINA, "约%.0f天", daysLeft));
        } else {
            sub.append("正常计费");
        }
        if (autoPay) sub.append(" · 自动充");

        String level = "ok";
        if (autoPay) {
            if (monthCost > 0.1 && daysLeft <= 1f) level = "crit";
        } else {
            if (monthCost > 0.1 && daysLeft <= 3f) level = "crit";
            else if (monthCost > 0.1 && daysLeft <= 7f) level = "warn";
            else if (balance < 20.0) level = "warn";
        }
        float pct = Math.min(100f, Math.max(4f, (daysLeft / 30f) * 100f));
        return DataModels.CardItem.progress(name, val, sub.toString(), pct, level);
    }

    private static DataModels.Card buildMarketCard(ConfigStore cfg, boolean wantOil, boolean wantGold) {
        DataModels.Card card = new DataModels.Card();
        card.id = "market";
        card.title = "油价与金价";
        card.subtitle = cfg.province + "实时参考";
        card.priority = 20;
        card.updatedAtMs = System.currentTimeMillis();

        if (wantOil) {
            try {
                String provEnc = URLEncoder.encode(cfg.province, "UTF-8");
                String url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
                        + "?reportName=RPTA_WEB_YJ_JH&columns=ALL&pageSize=2"
                        + "&sortColumns=DIM_DATE&sortTypes=-1"
                        + "&filter=(CITYNAME%3D%22" + provEnc + "%22)";
                String raw = httpGet(url, null, 8000);
                JSONObject root = new JSONObject(raw);
                JSONArray data = root.optJSONObject("result").optJSONArray("data");
                if (data != null && data.length() > 0) {
                    JSONObject row = data.getJSONObject(0);
                    double v92 = row.optDouble("V92", 0);
                    double v95 = row.optDouble("V95", 0);
                    double v0 = row.optDouble("V0", 0);
                    String date = row.optString("DIM_DATE", "").split(" ")[0];
                    if (v92 > 0) {
                        card.items.add(DataModels.CardItem.metric(
                                "92# / 95# 汽油",
                                String.format(Locale.CHINA, "¥%.2f / ¥%.2f", v92, v95),
                                "调价日 " + date + (v0 > 0 ? String.format(Locale.CHINA, " · 0# ¥%.2f", v0) : ""),
                                "ok"));
                    }
                }
            } catch (Throwable e) {
                card.items.add(DataModels.CardItem.kv("本地油价", "拉取重试中", "muted"));
            }
        }

        if (wantGold) {
            try {
                // 东财上海金 AU9999 实时行情（secid=118.AU9999）
                String url = "https://push2.eastmoney.com/api/qt/stock/get?secid=118.AU9999&fields=f43,f44,f45,f46,f58,f60,f170";
                String raw = httpGet(url, null, 8000);
                JSONObject data = new JSONObject(raw).optJSONObject("data");
                if (data != null && data.optDouble("f43", 0) > 0) {
                    double price = data.optDouble("f43", 0) / 100.0;
                    double pct = data.optDouble("f170", 0) / 100.0;
                    String pctStr = String.format(Locale.CHINA, "%+.2f%%", pct);
                    String lvl = pct > 0 ? "crit" : (pct < 0 ? "ok" : "muted");
                    card.items.add(DataModels.CardItem.metric(
                            "上海金 AU9999",
                            String.format(Locale.CHINA, "¥%.2f /克", price),
                            "今日涨跌 " + pctStr,
                            lvl));
                }
            } catch (Throwable e) {
                card.items.add(DataModels.CardItem.kv("上海金 AU9999", "拉取重试中", "muted"));
            }
        }

        if (card.items.isEmpty()) {
            card.items.add(DataModels.CardItem.kv("行情数据", "等待联网刷新", "muted"));
        }
        return card;
    }

    private static DataModels.Card buildWeatherCard(ConfigStore cfg) {
        DataModels.Card card = new DataModels.Card();
        card.id = "weather";
        card.title = cfg.city + "天气";
        card.subtitle = "实时气象";
        card.priority = 30;
        card.updatedAtMs = System.currentTimeMillis();

        try {
            String cityEnc = URLEncoder.encode(cfg.city, "UTF-8");
            String raw = httpGet("https://wttr.in/" + cityEnc + "?format=j1&lang=zh", null, 8000);
            JSONObject root = new JSONObject(raw);
            JSONArray curArr = root.optJSONArray("current_condition");
            if (curArr != null && curArr.length() > 0) {
                JSONObject cur = curArr.getJSONObject(0);
                String temp = cur.optString("temp_C", "--");
                String feels = cur.optString("FeelsLikeC", "--");
                String hum = cur.optString("humidity", "--");
                String desc = "晴朗";
                JSONArray zhArr = cur.optJSONArray("lang_zh");
                if (zhArr != null && zhArr.length() > 0) {
                    desc = zhArr.getJSONObject(0).optString("value", desc);
                }
                card.items.add(DataModels.CardItem.metric("当前温度", temp + "°C", desc + " · 体感 " + feels + "°C", "ok"));
                card.items.add(DataModels.CardItem.kv("相对湿度", hum + "%", "ok"));

                JSONArray weatherArr = root.optJSONArray("weather");
                if (weatherArr != null && weatherArr.length() > 0) {
                    JSONObject today = weatherArr.getJSONObject(0);
                    String minT = today.optString("mintempC", "--");
                    String maxT = today.optString("maxtempC", "--");
                    card.items.add(DataModels.CardItem.kv("今日温差", minT + "°C ~ " + maxT + "°C", "muted"));
                }
            }
        } catch (Throwable e) {
            card.items.add(DataModels.CardItem.kv("实时天气", "暂未获取到（联网后自动刷新）", "muted"));
        }
        return card;
    }

    private static DataModels.Card buildHaCard(ConfigStore cfg) {
        DataModels.Card card = new DataModels.Card();
        card.id = "ha_direct";
        card.title = "智能家居 · HA";
        card.subtitle = "直连同步";
        card.priority = 15;
        card.updatedAtMs = System.currentTimeMillis();

        String base = cfg.haUrl.endsWith("/") ? cfg.haUrl.substring(0, cfg.haUrl.length() - 1) : cfg.haUrl;
        for (String entityId : cfg.haEntities) {
            try {
                String raw = httpGet(base + "/api/states/" + entityId, "Bearer " + cfg.haToken, 6000);
                JSONObject obj = new JSONObject(raw);
                String state = obj.optString("state", "--");
                JSONObject attr = obj.optJSONObject("attributes");
                String name = (attr != null) ? attr.optString("friendly_name", entityId) : entityId;
                String unit = (attr != null) ? attr.optString("unit_of_measurement", "") : "";

                if ("%".equals(unit)) {
                    float pct = Float.parseFloat(state);
                    String lvl = pct <= 15f ? "crit" : (pct <= 30f ? "warn" : "ok");
                    card.items.add(DataModels.CardItem.progress(name, state + "%", "", pct, lvl));
                } else {
                    String val = unit.isEmpty() ? state : (state + " " + unit);
                    String lvl = ("unavailable".equalsIgnoreCase(state) || "unknown".equalsIgnoreCase(state)) ? "muted" : "ok";
                    card.items.add(DataModels.CardItem.kv(name, val, lvl));
                }
            } catch (Throwable e) {
                card.items.add(DataModels.CardItem.kv(entityId, "读取失败", "muted"));
            }
        }
        return card;
    }

    public static String httpGet(String urlStr, String authHeader, int timeoutMs) throws Exception {
        HttpURLConnection conn = (HttpURLConnection) new URL(urlStr).openConnection();
        conn.setConnectTimeout(timeoutMs);
        conn.setReadTimeout(timeoutMs);
        conn.setRequestMethod("GET");
        conn.setRequestProperty("User-Agent", "ZhaBaoScreenSaver/1.1.0");
        if (authHeader != null && !authHeader.isEmpty()) {
            conn.setRequestProperty("Authorization", authHeader);
        }
        try (InputStream is = conn.getInputStream()) {
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int n;
            while ((n = is.read(buf)) > 0) bos.write(buf, 0, n);
            return new String(bos.toByteArray(), StandardCharsets.UTF_8);
        } finally {
            conn.disconnect();
        }
    }
}
