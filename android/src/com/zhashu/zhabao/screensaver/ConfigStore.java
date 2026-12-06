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
import java.util.Arrays;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * 本地持久化配置仓库（JSON 文件，零数据库开销）。
 */
public final class ConfigStore {
    private static final String CONFIG_FILE = "zhabao_config.json";
    private static final String WATER_SECRET_FILE = "zhabao_water_secret.dat";
    private static final Object LOCK = new Object();

    public String theme = "door";              // door(中式暗夜) | light(现代白板) | oled(电视纯黑防烧屏)
    public String city = "长沙";
    public String province = "湖南";
    public String modules = "utility,oil,gold,weather";
    public String renderMode = "local";        // local(单机原生) | remote_image(远程拉图)
    public String remoteImageUrl = "";
    public int refreshSec = 60;
    public int httpPort = 8899;

    // 声明式网格布局（供 AI 自主排版，空字符串表示自动均分）
    public float fontScale = 1.0f;
    public String headerStyle = "bar";         // bar | compact | none
    public int gridCols = 0;                   // 0 表示自动
    public int gridRows = 0;                   // 0 表示自动
    public String layoutSlotsJson = "[]";      // [{card_id, col, row, col_span, row_span}]

    // 水电燃气（支持手机网页录入 / Webhook 短信推送）
    public double elecBalance = -1;
    public String elecUsage = "";
    public double elecMonthCost = 0;
    public boolean elecAutoPay = false;

    public double gasBalance = -1;
    public String gasUsage = "";
    public double gasMonthCost = 0;
    public boolean gasAutoPay = false;

    public double waterBalance = -1;
    public String waterUsage = "";
    public double waterMonthCost = 0;
    public boolean waterAutoPay = false;

    // 分城水务免登自动抓取（户号单独落应用私有文件 MODE_PRIVATE，绝不写入公开导出或日志）
    public String waterCity = WaterFetcher.CITY_MANUAL;
    private String waterMeterNo = "";
    public boolean waterStale = false;
    public long waterLastSuccessMs = 0L;
    public String waterLastError = "";

    // Home Assistant 可选直连
    public boolean haEnabled = false;
    public String haUrl = "";
    public String haToken = "";
    public List<String> haEntities = new ArrayList<>();

    private static ConfigStore instance;

    public static ConfigStore get(Context ctx) {
        synchronized (LOCK) {
            if (instance == null) {
                instance = load(ctx.getApplicationContext());
            }
            return instance;
        }
    }

    public static ConfigStore load(Context ctx) {
        ConfigStore cfg = new ConfigStore();
        File f = new File(ctx.getFilesDir(), CONFIG_FILE);
        if (f.exists()) {
            try (FileInputStream fis = new FileInputStream(f)) {
                ByteArrayOutputStream bos = new ByteArrayOutputStream();
                byte[] buf = new byte[4096];
                int n;
                while ((n = fis.read(buf)) > 0) bos.write(buf, 0, n);
                JSONObject obj = new JSONObject(new String(bos.toByteArray(), StandardCharsets.UTF_8));
                cfg.applyJson(obj);
            } catch (Throwable ignored) {
            }
        }
        cfg.loadWaterSecret(ctx);
        return cfg;
    }

    private void loadWaterSecret(Context ctx) {
        try (FileInputStream fis = ctx.getApplicationContext().openFileInput(WATER_SECRET_FILE)) {
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            byte[] buf = new byte[256];
            int n;
            while ((n = fis.read(buf)) > 0) bos.write(buf, 0, n);
            String s = new String(bos.toByteArray(), StandardCharsets.UTF_8).trim();
            if (!s.isEmpty() && !s.contains("*")) {
                waterMeterNo = s;
            }
        } catch (Throwable ignored) {
        }
    }

    private void saveWaterSecret(Context ctx) {
        Context app = ctx.getApplicationContext();
        try {
            if (waterMeterNo == null || waterMeterNo.isEmpty()) {
                app.deleteFile(WATER_SECRET_FILE);
            } else {
                try (FileOutputStream fos = app.openFileOutput(WATER_SECRET_FILE, Context.MODE_PRIVATE)) {
                    fos.write(waterMeterNo.getBytes(StandardCharsets.UTF_8));
                    fos.flush();
                }
            }
        } catch (Throwable ignored) {
        }
    }

    public synchronized String getWaterMeterNo() {
        return waterMeterNo == null ? "" : waterMeterNo;
    }

    public synchronized String getWaterMeterMasked() {
        return WaterFetcher.maskMeterNo(waterMeterNo);
    }

    public synchronized boolean isWaterAutoActive() {
        return WaterFetcher.isSupportedCity(waterCity) && waterMeterNo != null && !waterMeterNo.isEmpty();
    }

    public synchronized void setWaterMeterNo(String meter) {
        String s = meter == null ? "" : meter.trim();
        if (!s.contains("*")) {
            waterMeterNo = s;
        }
    }

    public synchronized void save(Context ctx) {
        File f = new File(ctx.getApplicationContext().getFilesDir(), CONFIG_FILE);
        File tmp = new File(ctx.getApplicationContext().getFilesDir(), CONFIG_FILE + ".tmp");
        try (FileOutputStream fos = new FileOutputStream(tmp)) {
            fos.write(toJson().toString(2).getBytes(StandardCharsets.UTF_8));
            fos.flush();
            if (!tmp.renameTo(f)) {
                try (FileOutputStream fos2 = new FileOutputStream(f)) {
                    fos2.write(toJson().toString(2).getBytes(StandardCharsets.UTF_8));
                }
            }
        } catch (Throwable ignored) {
        }
        saveWaterSecret(ctx);
    }

    public synchronized void applyJson(JSONObject obj) {
        if (obj == null) return;
        if (obj.has("theme")) {
            String t = obj.optString("theme", "door").trim();
            if ("door".equals(t) || "light".equals(t) || "oled".equals(t)) theme = t;
        }
        if (obj.has("city")) {
            String c = obj.optString("city", "长沙").trim();
            if (!c.isEmpty()) {
                city = c;
                if (!obj.has("province")) {
                    province = guessProvince(c);
                }
            }
        }
        if (obj.has("province")) {
            String p = obj.optString("province", "").trim();
            if (!p.isEmpty()) province = p;
        }
        if (obj.has("modules")) {
            modules = obj.optString("modules", modules).trim();
        }
        if (obj.has("render_mode")) {
            String rm = obj.optString("render_mode", "local").trim();
            if ("local".equals(rm) || "remote_image".equals(rm)) renderMode = rm;
        }
        if (obj.has("remote_image_url")) remoteImageUrl = obj.optString("remote_image_url", "").trim();
        if (obj.has("refresh_sec")) refreshSec = Math.max(10, Math.min(3600, obj.optInt("refresh_sec", 60)));
        if (obj.has("http_port")) httpPort = Math.max(1024, Math.min(65535, obj.optInt("http_port", 8899)));
        if (obj.has("font_scale")) fontScale = (float) Math.max(0.7, Math.min(2.0, obj.optDouble("font_scale", 1.0)));
        if (obj.has("header_style")) {
            String hs = obj.optString("header_style", "bar").trim();
            if ("bar".equals(hs) || "compact".equals(hs) || "none".equals(hs)) headerStyle = hs;
        }
        if (obj.has("grid_cols")) gridCols = Math.max(0, Math.min(12, obj.optInt("grid_cols", 0)));
        if (obj.has("grid_rows")) gridRows = Math.max(0, Math.min(12, obj.optInt("grid_rows", 0)));
        if (obj.has("slots")) {
            Object rawSlots = obj.opt("slots");
            if (rawSlots instanceof JSONArray) {
                layoutSlotsJson = rawSlots.toString();
            } else if (rawSlots instanceof String) {
                layoutSlotsJson = (String) rawSlots;
            }
        }

        if (obj.has("elec_balance")) elecBalance = obj.optDouble("elec_balance", elecBalance);
        if (obj.has("elec_usage")) elecUsage = obj.optString("elec_usage", elecUsage);
        if (obj.has("elec_month_cost")) elecMonthCost = obj.optDouble("elec_month_cost", elecMonthCost);
        if (obj.has("elec_auto_pay")) elecAutoPay = obj.optBoolean("elec_auto_pay", elecAutoPay);

        if (obj.has("gas_balance")) gasBalance = obj.optDouble("gas_balance", gasBalance);
        if (obj.has("gas_usage")) gasUsage = obj.optString("gas_usage", gasUsage);
        if (obj.has("gas_month_cost")) gasMonthCost = obj.optDouble("gas_month_cost", gasMonthCost);
        if (obj.has("gas_auto_pay")) gasAutoPay = obj.optBoolean("gas_auto_pay", gasAutoPay);

        if (obj.has("water_balance")) {
            waterBalance = obj.optDouble("water_balance", waterBalance);
            if (!isWaterAutoActive() && waterBalance >= 0) {
                waterStale = false;
                waterLastError = "";
            }
        }
        if (obj.has("water_usage")) waterUsage = obj.optString("water_usage", waterUsage);
        if (obj.has("water_month_cost")) waterMonthCost = obj.optDouble("water_month_cost", waterMonthCost);
        if (obj.has("water_auto_pay")) waterAutoPay = obj.optBoolean("water_auto_pay", waterAutoPay);
        if (obj.has("water_city")) {
            String nextCity = WaterFetcher.normalizeCityCode(obj.optString("water_city", WaterFetcher.CITY_MANUAL));
            if (!nextCity.equals(waterCity)) {
                waterCity = nextCity;
                waterStale = false;
                waterLastError = "";
            }
        }
        if (obj.optBoolean("water_meter_clear", false)) {
            waterMeterNo = "";
            waterStale = false;
            waterLastError = "";
        } else if (obj.has("water_meter_no")) {
            String rawMeter = obj.optString("water_meter_no", "").trim();
            if (!rawMeter.isEmpty() && !rawMeter.contains("*")) {
                waterMeterNo = rawMeter;
            }
        }
        if (obj.has("water_stale")) waterStale = obj.optBoolean("water_stale", waterStale);
        if (obj.has("water_last_success_ms")) waterLastSuccessMs = obj.optLong("water_last_success_ms", waterLastSuccessMs);
        if (obj.has("water_last_error")) waterLastError = obj.optString("water_last_error", waterLastError);

        if (obj.has("ha_enabled")) haEnabled = obj.optBoolean("ha_enabled", haEnabled);
        if (obj.has("ha_url")) haUrl = obj.optString("ha_url", haUrl).trim();
        if (obj.has("ha_token")) haToken = obj.optString("ha_token", haToken).trim();
        if (obj.has("ha_entities")) {
            haEntities.clear();
            Object raw = obj.opt("ha_entities");
            if (raw instanceof JSONArray) {
                JSONArray arr = (JSONArray) raw;
                for (int i = 0; i < arr.length(); i++) {
                    String s = arr.optString(i, "").trim();
                    if (!s.isEmpty()) haEntities.add(s);
                }
            } else if (raw instanceof String) {
                for (String s : ((String) raw).split(",")) {
                    String t = s.trim();
                    if (!t.isEmpty()) haEntities.add(t);
                }
            }
        }
    }

    public synchronized JSONObject toJson() {
        JSONObject obj = new JSONObject();
        try {
            obj.put("theme", theme);
            obj.put("city", city);
            obj.put("province", province);
            obj.put("modules", modules);
            obj.put("render_mode", renderMode);
            obj.put("remote_image_url", remoteImageUrl);
            obj.put("refresh_sec", refreshSec);
            obj.put("http_port", httpPort);
            obj.put("font_scale", fontScale);
            obj.put("header_style", headerStyle);
            obj.put("grid_cols", gridCols);
            obj.put("grid_rows", gridRows);
            try { obj.put("slots", new JSONArray(layoutSlotsJson)); } catch (Throwable e) { obj.put("slots", new JSONArray()); }

            obj.put("elec_balance", elecBalance);
            obj.put("elec_usage", elecUsage);
            obj.put("elec_month_cost", elecMonthCost);
            obj.put("elec_auto_pay", elecAutoPay);

            obj.put("gas_balance", gasBalance);
            obj.put("gas_usage", gasUsage);
            obj.put("gas_month_cost", gasMonthCost);
            obj.put("gas_auto_pay", gasAutoPay);

            obj.put("water_balance", waterBalance);
            obj.put("water_usage", waterUsage);
            obj.put("water_month_cost", waterMonthCost);
            obj.put("water_auto_pay", waterAutoPay);
            obj.put("water_city", waterCity);
            obj.put("water_auto_supported", WaterFetcher.isSupportedCity(waterCity));
            obj.put("water_auto_active", isWaterAutoActive());
            obj.put("water_meter_configured", !getWaterMeterNo().isEmpty());
            obj.put("water_meter_masked", getWaterMeterMasked());
            obj.put("water_stale", waterStale);
            obj.put("water_last_success_ms", waterLastSuccessMs);
            obj.put("water_last_error", waterLastError);

            obj.put("ha_enabled", haEnabled);
            obj.put("ha_url", haUrl);
            obj.put("ha_token", haToken);
            JSONArray arr = new JSONArray();
            for (String e : haEntities) arr.put(e);
            obj.put("ha_entities", arr);
        } catch (Throwable ignored) {
        }
        return obj;
    }

    public synchronized boolean isModuleEnabled(String name) {
        Set<String> set = new LinkedHashSet<>(Arrays.asList(modules.toLowerCase().split("[,\\s]+")));
        return set.contains(name.toLowerCase());
    }

    public static String guessProvince(String city) {
        if (city == null) return "湖南";
        String c = city.replace("市", "").trim();
        if (c.contains("北京")) return "北京";
        if (c.contains("上海")) return "上海";
        if (c.contains("天津")) return "天津";
        if (c.contains("重庆")) return "重庆";
        if (c.contains("长沙") || c.contains("株洲") || c.contains("湘潭") || c.contains("岳阳") || c.contains("衡阳")) return "湖南";
        if (c.contains("广州") || c.contains("深圳") || c.contains("佛山") || c.contains("东莞") || c.contains("珠海")) return "广东";
        if (c.contains("杭州") || c.contains("宁波") || c.contains("温州") || c.contains("嘉兴")) return "浙江";
        if (c.contains("南京") || c.contains("苏州") || c.contains("无锡") || c.contains("常州")) return "江苏";
        if (c.contains("成都") || c.contains("绵阳")) return "四川";
        if (c.contains("武汉") || c.contains("宜昌")) return "湖北";
        if (c.contains("西安")) return "陕西";
        if (c.contains("郑州")) return "河南";
        if (c.contains("济南") || c.contains("青岛")) return "山东";
        if (c.contains("福州") || c.contains("厦门")) return "福建";
        if (c.contains("合肥")) return "安徽";
        if (c.contains("南昌")) return "江西";
        if (c.contains("昆明")) return "云南";
        if (c.contains("贵阳")) return "贵州";
        if (c.contains("南宁")) return "广西";
        if (c.contains("海口") || c.contains("三亚")) return "海南";
        if (c.contains("石家庄")) return "河北";
        if (c.contains("太原")) return "山西";
        if (c.contains("沈阳") || c.contains("大连")) return "辽宁";
        if (c.contains("长春")) return "吉林";
        if (c.contains("哈尔滨")) return "黑龙江";
        if (c.contains("兰州")) return "甘肃";
        if (c.contains("呼和浩特")) return "内蒙古";
        if (c.contains("乌鲁木齐")) return "新疆";
        if (c.contains("银川")) return "宁夏";
        if (c.contains("西宁")) return "青海";
        if (c.contains("拉萨")) return "西藏";
        return "湖南";
    }
}
