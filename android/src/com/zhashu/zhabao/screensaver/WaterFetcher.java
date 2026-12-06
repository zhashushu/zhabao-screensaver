package com.zhashu.zhabao.screensaver;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

/**
 * 分城水务免登适配器（纯原生 JDK，0 第三方库）。
 * 仅对已实测免登的城市开放自动抓取，其余城市走手动录入或外部推送。
 */
public final class WaterFetcher {
    public static final String CITY_MANUAL = "manual";
    public static final String CITY_CHANGSHA = "changsha";
    public static final String UNSUPPORTED_TIP = "当前城市暂不支持自动抓取，可手动填写或通过外部推送写入";

    // 已支持自动抓取的城市表：{code, displayName, hint}
    public static final String[][] ADAPTERS = {
            {CITY_CHANGSHA, "长沙（长沙水业 · 免登自动）", "6-20位纯数字户号（如 123456789）"}
    };

    private static final String CS_API = "https://smartgate.supplywater.com/WFTPay/JSAPI/balanceInfo";
    private static final String CS_UA =
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
            + "Chrome/144.0.0.0 Safari/537.36 MicroMessenger/7.0.20 WindowsWechat XWEB/25715 Flue";
    private static final String NONCE_CHARS = "ABCDEFGHJKMNPQRSTWXYZabcdefhijkmnprstwxyz2345678";
    private static final char[] HEX = "0123456789ABCDEF".toCharArray();

    public static final class FetchResult {
        public final boolean ok;
        public final String cityCode;
        public final double balance, rawBalance, oweAmt;
        public final String error;

        FetchResult(boolean ok, String cityCode, double balance, double rawBalance, double oweAmt, String error) {
            this.ok = ok;
            this.cityCode = cityCode;
            this.balance = balance;
            this.rawBalance = rawBalance;
            this.oweAmt = oweAmt;
            this.error = error == null ? "" : error;
        }
    }

    public static String normalizeCityCode(String raw) {
        if (raw == null) return CITY_MANUAL;
        String s = raw.trim().toLowerCase();
        if ("changsha".equals(s) || s.contains("长沙")) return CITY_CHANGSHA;
        for (String[] a : ADAPTERS) {
            if (a[0].equals(s)) return a[0];
        }
        return CITY_MANUAL;
    }

    public static boolean isSupportedCity(String cityCode) {
        return !CITY_MANUAL.equals(normalizeCityCode(cityCode));
    }

    public static String maskMeterNo(String meterNo) {
        if (meterNo == null) return "";
        String s = meterNo.trim();
        if (s.isEmpty()) return "";
        return s.length() <= 4 ? "***" : (s.substring(0, 2) + "***" + s.substring(s.length() - 2));
    }

    public static String validateMeterNo(String cityCode, String meterNo) {
        if (!isSupportedCity(cityCode)) return UNSUPPORTED_TIP;
        String s = meterNo == null ? "" : meterNo.trim();
        if (s.isEmpty()) return "请填写水表户号";
        if (s.length() < 6 || s.length() > 20) return "户号长度需为 6-20 位纯数字";
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c < '0' || c > '9') return "户号格式不对，仅支持纯数字";
        }
        return null;
    }

    public static JSONArray adaptersToJson() {
        JSONArray arr = new JSONArray();
        try {
            for (String[] a : ADAPTERS) {
                arr.put(new JSONObject().put("code", a[0]).put("name", a[1]).put("auto", true).put("hint", a[2]));
            }
            arr.put(new JSONObject().put("code", CITY_MANUAL).put("name", "其他城市（手动/推送）")
                    .put("auto", false).put("hint", UNSUPPORTED_TIP));
        } catch (Throwable ignored) {}
        return arr;
    }

    /** 长沙水业 v5 免登 x-tif-nonce（纯 JDK，与 water_fetch.py 一致）。 */
    public static String computeChangshaNonce(String ts, String token) throws Exception {
        String seed = ts + (token == null ? "" : token);
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        StringBuilder sb = new StringBuilder(16);
        int mod = NONCE_CHARS.length();
        for (int i = 0; i < 16; i++) {
            md.reset();
            byte[] d = md.digest((seed + i).getBytes(StandardCharsets.UTF_8));
            sb.append(NONCE_CHARS.charAt((((d[0] & 0xFF) << 8) | (d[1] & 0xFF)) % mod));
        }
        return sb.toString();
    }

    /** 长沙水业 v5 免登 x-tif-sign（大写 SHA-256，与 water_fetch.py 一致）。 */
    public static String computeChangshaSign(String ts, String token, String nonce) throws Exception {
        byte[] d = MessageDigest.getInstance("SHA-256")
                .digest((ts + (token == null ? "" : token) + nonce + ts).getBytes(StandardCharsets.UTF_8));
        char[] out = new char[d.length * 2];
        for (int i = 0; i < d.length; i++) {
            int v = d[i] & 0xFF;
            out[i * 2] = HEX[v >>> 4];
            out[i * 2 + 1] = HEX[v & 0x0F];
        }
        return new String(out);
    }

    public static FetchResult fetch(String cityCode, String meterNo) {
        String code = normalizeCityCode(cityCode);
        String err = validateMeterNo(code, meterNo);
        if (err != null) return new FetchResult(false, code, -1, 0, 0, err);
        if (CITY_CHANGSHA.equals(code)) return fetchChangsha(meterNo.trim());
        return new FetchResult(false, code, -1, 0, 0, UNSUPPORTED_TIP);
    }

    private static FetchResult fetchChangsha(String meterNo) {
        HttpURLConnection conn = null;
        try {
            String ts = String.valueOf(System.currentTimeMillis() / 1000L);
            String nonce = computeChangshaNonce(ts, "");
            String sign = computeChangshaSign(ts, "", nonce);
            conn = (HttpURLConnection) new URL(CS_API).openConnection();
            conn.setConnectTimeout(10000);
            conn.setReadTimeout(15000);
            conn.setRequestMethod("POST");
            conn.setDoOutput(true);
            conn.setRequestProperty("x-tif-appid", "handheld");
            conn.setRequestProperty("x-tif-loginUserid", "");
            conn.setRequestProperty("x-tif-token", "");
            conn.setRequestProperty("x-tif-timestamp", ts);
            conn.setRequestProperty("x-tif-nonce", nonce);
            conn.setRequestProperty("x-tif-sign", sign);
            conn.setRequestProperty("Content-Type", "application/json");
            conn.setRequestProperty("User-Agent", CS_UA);
            conn.setRequestProperty("Referer", "https://mobile.supplywater.com/");
            try (OutputStream os = conn.getOutputStream()) {
                os.write(("{\"water_meterno\":\"" + meterNo + "\"}").getBytes(StandardCharsets.UTF_8));
            }
            int st = conn.getResponseCode();
            if (st < 200 || st >= 300) {
                return new FetchResult(false, CITY_CHANGSHA, -1, 0, 0, "接口响应异常(HTTP " + st + ")");
            }
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            try (InputStream is = conn.getInputStream()) {
                byte[] buf = new byte[2048];
                int n;
                while ((n = is.read(buf)) > 0) bos.write(buf, 0, n);
            }
            JSONObject res = new JSONObject(new String(bos.toByteArray(), StandardCharsets.UTF_8));
            int subCode = res.optInt("SubCode", -1);
            JSONObject data = res.optJSONObject("Data");
            if (subCode != 10000 || data == null) {
                String msg = res.optString("SubMsg", "").trim().replace(meterNo, maskMeterNo(meterNo));
                if (msg.length() > 36) msg = msg.substring(0, 36);
                if (msg.contains("不存在") || msg.contains("未查") || msg.contains("无此")) {
                    return new FetchResult(false, CITY_CHANGSHA, -1, 0, 0, "查无此户，请核对户号");
                }
                return new FetchResult(false, CITY_CHANGSHA, -1, 0, 0,
                        msg.isEmpty() ? ("接口异常(SubCode=" + subCode + ")") : msg);
            }
            double bal = parseNum(data.opt("balance"), Double.NaN);
            if (Double.isNaN(bal)) {
                return new FetchResult(false, CITY_CHANGSHA, -1, 0, 0, "查无有效余额，请核对户号");
            }
            double owe = parseNum(data.opt("oweamt"), 0.0);
            double net = Math.round((bal - owe) * 100.0) / 100.0;
            return new FetchResult(true, CITY_CHANGSHA, net, bal, owe, "");
        } catch (SocketTimeoutException e) {
            return new FetchResult(false, CITY_CHANGSHA, -1, 0, 0, "网络超时，请检查联网");
        } catch (Throwable e) {
            return new FetchResult(false, CITY_CHANGSHA, -1, 0, 0, "网络请求失败，请稍后重试");
        } finally {
            if (conn != null) conn.disconnect();
        }
    }

    private static double parseNum(Object v, double def) {
        if (v == null || v == JSONObject.NULL) return def;
        if (v instanceof Number) return ((Number) v).doubleValue();
        try {
            String s = String.valueOf(v).trim();
            return s.isEmpty() ? def : Double.parseDouble(s);
        } catch (Throwable ignored) {
            return def;
        }
    }
}
