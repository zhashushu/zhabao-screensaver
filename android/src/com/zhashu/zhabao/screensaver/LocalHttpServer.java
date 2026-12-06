package com.zhashu.zhabao.screensaver;

import android.content.Context;
import org.json.JSONObject;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.Enumeration;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * 极简内置 HTTP 服务器（常驻 <1MB 内存，零第三方依赖）。
 * 提供：手机扫码配网页面（/）、健康检查、配置读写、水电气 Webhook、开放卡片 Push API。
 */
public final class LocalHttpServer {
    private final Context ctx;
    private final int port;
    private final Runnable triggerRefresh;
    private volatile boolean running = false;
    private ServerSocket serverSocket;
    private ExecutorService pool;

    public LocalHttpServer(Context ctx, int port, Runnable triggerRefresh) {
        this.ctx = ctx.getApplicationContext();
        this.port = port;
        this.triggerRefresh = triggerRefresh;
    }

    public synchronized void start() {
        if (running) return;
        running = true;
        pool = Executors.newFixedThreadPool(4);
        Thread acceptThread = new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    serverSocket = new ServerSocket(port);
                    while (running) {
                        final Socket client = serverSocket.accept();
                        pool.execute(new Runnable() {
                            @Override
                            public void run() {
                                handleClient(client);
                            }
                        });
                    }
                } catch (Throwable ignored) {
                }
            }
        }, "ZhaBaoHttpAccept");
        acceptThread.setDaemon(true);
        acceptThread.start();
    }

    public synchronized void stop() {
        running = false;
        try {
            if (serverSocket != null) serverSocket.close();
        } catch (Throwable ignored) {}
        if (pool != null) pool.shutdownNow();
    }

    private void handleClient(Socket client) {
        try {
            client.setSoTimeout(5000);
            InputStream in = new BufferedInputStream(client.getInputStream());
            OutputStream out = client.getOutputStream();

            String requestLine = readLine(in);
            if (requestLine == null || requestLine.isEmpty()) return;
            String[] parts = requestLine.split(" ");
            if (parts.length < 2) return;
            String method = parts[0].toUpperCase();
            String path = parts[1].split("\\?")[0];

            Map<String, String> headers = new HashMap<>();
            String line;
            while ((line = readLine(in)) != null && !line.isEmpty()) {
                int idx = line.indexOf(':');
                if (idx > 0) {
                    headers.put(line.substring(0, idx).trim().toLowerCase(), line.substring(idx + 1).trim());
                }
            }

            int contentLen = 0;
            if (headers.containsKey("content-length")) {
                try { contentLen = Integer.parseInt(headers.get("content-length")); } catch (Throwable ignored) {}
            }
            String body = "";
            if (contentLen > 0 && contentLen < 512 * 1024) {
                byte[] buf = new byte[contentLen];
                int read = 0;
                while (read < contentLen) {
                    int n = in.read(buf, read, contentLen - read);
                    if (n < 0) break;
                    read += n;
                }
                body = new String(buf, 0, read, StandardCharsets.UTF_8);
            }

            route(method, path, body, out);
        } catch (Throwable ignored) {
        } finally {
            try { client.close(); } catch (Throwable ignored) {}
        }
    }

    private void route(String method, String path, String body, OutputStream out) throws Exception {
        ConfigStore cfg = ConfigStore.get(ctx);
        DataModels.Repository repo = DataModels.Repository.get();
        repo.ensureLoaded(ctx);

        if ("GET".equals(method) && ("/".equals(path) || "/index.html".equals(path))) {
            sendResponse(out, 200, "text/html; charset=utf-8", buildWebUiHtml(cfg));
            return;
        }

        if ("GET".equals(method) && "/api/v1/health".equals(path)) {
            Runtime rt = Runtime.getRuntime();
            long usedMb = (rt.totalMemory() - rt.freeMemory()) / (1024 * 1024);
            JSONObject resp = new JSONObject();
            resp.put("ok", true);
            resp.put("app", "ZhaBaoScreenSaver");
            resp.put("version", "1.1.0");
            resp.put("theme", cfg.theme);
            resp.put("city", cfg.city);
            resp.put("province", cfg.province);
            resp.put("render_mode", cfg.renderMode);
            resp.put("water_city", cfg.waterCity);
            resp.put("water_auto", cfg.isWaterAutoActive());
            resp.put("water_stale", cfg.waterStale);
            resp.put("cards_count", repo.snapshotAll().size());
            resp.put("mem_used_mb", usedMb);
            sendJson(out, 200, resp.toString());
            return;
        }

        if ("POST".equals(method) && "/api/v1/layout".equals(path)) {
            JSONObject obj = new JSONObject(body.isEmpty() ? "{}" : body);
            cfg.applyJson(obj);
            cfg.save(ctx);
            DataModels.Repository.get().notifyChanged();
            sendJson(out, 200, "{\"ok\":true,\"theme\":\"" + cfg.theme + "\",\"font_scale\":" + cfg.fontScale + "}");
            return;
        }

        if ("/api/v1/config".equals(path)) {
            if ("GET".equals(method)) {
                sendJson(out, 200, cfg.toJson().toString());
                return;
            }
            if ("POST".equals(method)) {
                JSONObject obj = new JSONObject(body.isEmpty() ? "{}" : body);
                if (obj.has("water_meter_no") && !obj.optBoolean("water_meter_clear", false)) {
                    String rawMeter = obj.optString("water_meter_no", "").trim();
                    if (!rawMeter.isEmpty() && !rawMeter.contains("*")) {
                        String targetCity = obj.has("water_city")
                                ? obj.optString("water_city", cfg.waterCity)
                                : cfg.waterCity;
                        if (WaterFetcher.isSupportedCity(targetCity)) {
                            String vErr = WaterFetcher.validateMeterNo(targetCity, rawMeter);
                            if (vErr != null) {
                                JSONObject errResp = new JSONObject();
                                errResp.put("ok", false);
                                errResp.put("error", vErr);
                                sendJson(out, 400, errResp.toString());
                                return;
                            }
                        }
                    }
                }
                cfg.applyJson(obj);
                cfg.save(ctx);
                if (triggerRefresh != null) triggerRefresh.run();
                JSONObject resp = new JSONObject();
                resp.put("ok", true);
                resp.put("config", cfg.toJson());
                sendJson(out, 200, resp.toString());
                return;
            }
        }

        if ("GET".equals(method) && "/api/v1/water/adapters".equals(path)) {
            JSONObject resp = new JSONObject();
            resp.put("ok", true);
            resp.put("adapters", WaterFetcher.adaptersToJson());
            sendJson(out, 200, resp.toString());
            return;
        }

        if ("POST".equals(method) && "/api/v1/water/test".equals(path)) {
            JSONObject obj = new JSONObject(body.isEmpty() ? "{}" : body);
            String city = WaterFetcher.normalizeCityCode(obj.optString("water_city", cfg.waterCity));
            String meter = obj.optString("water_meter_no", "").trim();
            if (meter.isEmpty() || meter.contains("*")) {
                meter = cfg.getWaterMeterNo();
            }
            String vErr = WaterFetcher.validateMeterNo(city, meter);
            if (vErr != null) {
                JSONObject errResp = new JSONObject();
                errResp.put("ok", false);
                errResp.put("city", city);
                errResp.put("error", vErr);
                sendJson(out, 400, errResp.toString());
                return;
            }
            WaterFetcher.FetchResult res = WaterFetcher.fetch(city, meter);
            JSONObject resp = new JSONObject();
            resp.put("ok", res.ok);
            resp.put("city", res.cityCode);
            resp.put("meter_masked", WaterFetcher.maskMeterNo(meter));
            if (res.ok) {
                resp.put("balance", res.balance);
                resp.put("raw_balance", res.rawBalance);
                resp.put("owe_amt", res.oweAmt);
            } else {
                resp.put("error", res.error);
            }
            sendJson(out, 200, resp.toString());
            return;
        }

        if ("POST".equals(method) && "/api/v1/utility".equals(path)) {
            JSONObject obj = new JSONObject(body.isEmpty() ? "{}" : body);
            String type = obj.optString("type", "").toLowerCase();
            if ("electricity".equals(type) || "dian".equals(type)) {
                if (obj.has("balance")) cfg.elecBalance = obj.optDouble("balance", cfg.elecBalance);
                if (obj.has("month_usage")) cfg.elecUsage = obj.optString("month_usage", cfg.elecUsage);
                if (obj.has("month_cost")) cfg.elecMonthCost = obj.optDouble("month_cost", cfg.elecMonthCost);
                if (obj.has("auto_pay")) cfg.elecAutoPay = obj.optBoolean("auto_pay", cfg.elecAutoPay);
            } else if ("gas".equals(type) || "ran".equals(type)) {
                if (obj.has("balance")) cfg.gasBalance = obj.optDouble("balance", cfg.gasBalance);
                if (obj.has("month_usage")) cfg.gasUsage = obj.optString("month_usage", cfg.gasUsage);
                if (obj.has("month_cost")) cfg.gasMonthCost = obj.optDouble("month_cost", cfg.gasMonthCost);
                if (obj.has("auto_pay")) cfg.gasAutoPay = obj.optBoolean("auto_pay", cfg.gasAutoPay);
            } else if ("water".equals(type) || "shui".equals(type)) {
                if (obj.has("balance")) {
                    cfg.waterBalance = obj.optDouble("balance", cfg.waterBalance);
                    if (cfg.waterBalance >= 0) {
                        cfg.waterStale = false;
                        cfg.waterLastError = "";
                        cfg.waterLastSuccessMs = System.currentTimeMillis();
                    }
                }
                if (obj.has("month_usage")) cfg.waterUsage = obj.optString("month_usage", cfg.waterUsage);
                if (obj.has("month_cost")) cfg.waterMonthCost = obj.optDouble("month_cost", cfg.waterMonthCost);
                if (obj.has("auto_pay")) cfg.waterAutoPay = obj.optBoolean("auto_pay", cfg.waterAutoPay);
            } else {
                sendJson(out, 400, "{\"ok\":false,\"error\":\"type 必须为 electricity / gas / water\"}");
                return;
            }
            cfg.save(ctx);
            if (triggerRefresh != null) triggerRefresh.run();
            sendJson(out, 200, "{\"ok\":true}");
            return;
        }

        if ("GET".equals(method) && "/api/v1/cards".equals(path)) {
            JSONObject resp = new JSONObject();
            resp.put("ok", true);
            resp.put("cards", repo.toJsonArray());
            sendJson(out, 200, resp.toString());
            return;
        }

        if (path.startsWith("/api/v1/cards/")) {
            String cardId = path.substring("/api/v1/cards/".length()).trim();
            if (cardId.isEmpty() || cardId.contains("/")) {
                sendJson(out, 400, "{\"ok\":false,\"error\":\"无效 card_id\"}");
                return;
            }
            if ("POST".equals(method)) {
                JSONObject obj = new JSONObject(body.isEmpty() ? "{}" : body);
                DataModels.Card card = DataModels.Card.fromJson(cardId, obj, true);
                repo.putExternal(ctx, card);
                JSONObject resp = new JSONObject();
                resp.put("ok", true);
                resp.put("card_id", cardId);
                sendJson(out, 200, resp.toString());
                return;
            }
            if ("DELETE".equals(method)) {
                boolean removed = repo.deleteExternal(ctx, cardId);
                sendJson(out, 200, "{\"ok\":" + removed + "}");
                return;
            }
        }

        sendJson(out, 404, "{\"ok\":false,\"error\":\"Not Found\"}");
    }

    private static void sendJson(OutputStream out, int code, String json) throws Exception {
        sendResponse(out, code, "application/json; charset=utf-8", json);
    }

    private static void sendResponse(OutputStream out, int code, String contentType, String body) throws Exception {
        byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
        String status = code == 200 ? "OK" : (code == 400 ? "Bad Request" : "Not Found");
        String header = "HTTP/1.1 " + code + " " + status + "\r\n"
                + "Content-Type: " + contentType + "\r\n"
                + "Content-Length: " + bytes.length + "\r\n"
                + "Access-Control-Allow-Origin: *\r\n"
                + "Connection: close\r\n\r\n";
        out.write(header.getBytes(StandardCharsets.UTF_8));
        out.write(bytes);
        out.flush();
    }

    private static String readLine(InputStream in) throws Exception {
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        int b;
        while ((b = in.read()) != -1) {
            if (b == '\r') {
                in.mark(1);
                int next = in.read();
                if (next != '\n' && next != -1) in.reset();
                break;
            }
            if (b == '\n') break;
            bos.write(b);
        }
        if (b == -1 && bos.size() == 0) return null;
        return new String(bos.toByteArray(), StandardCharsets.UTF_8);
    }

    public static String getLocalIpv4() {
        try {
            Enumeration<NetworkInterface> nis = NetworkInterface.getNetworkInterfaces();
            while (nis != null && nis.hasMoreElements()) {
                NetworkInterface ni = nis.nextElement();
                if (!ni.isUp() || ni.isLoopback()) continue;
                Enumeration<InetAddress> addrs = ni.getInetAddresses();
                while (addrs.hasMoreElements()) {
                    InetAddress addr = addrs.nextElement();
                    if (addr instanceof Inet4Address && !addr.isLoopbackAddress()) {
                        return addr.getHostAddress();
                    }
                }
            }
        } catch (Throwable ignored) {}
        return "127.0.0.1";
    }

    private static String buildWebUiHtml(ConfigStore cfg) {
        StringBuilder wOpts = new StringBuilder();
        for (String[] a : WaterFetcher.ADAPTERS) {
            wOpts.append("<option value='").append(a[0]).append("'")
                    .append(a[0].equals(cfg.waterCity) ? " selected" : "").append(">").append(a[1]).append("</option>");
        }
        wOpts.append("<option value='manual'").append(WaterFetcher.CITY_MANUAL.equals(cfg.waterCity) ? " selected" : "")
                .append(">其他城市（手动/推送）</option>");
        String mk = cfg.getWaterMeterMasked();
        String ph = mk.isEmpty() ? "6-20位纯数字户号（如123456789）" : ("已存 " + mk + "（留空不变）");
        String wst = cfg.isWaterAutoActive()
                ? (cfg.waterStale ? ("数据陈旧：" + esc(cfg.waterLastError)) : (cfg.waterLastSuccessMs > 0 ? "免登自动同步正常" : "等待首次同步"))
                : WaterFetcher.UNSUPPORTED_TIP;

        return "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
                + "<meta name='viewport' content='width=device-width,initial-scale=1'><title>渣宝屏保 · 配网</title>"
                + "<style>body{margin:0;padding:16px;background:#181a1e;color:#f3efe6;font-family:-apple-system,sans-serif}"
                + ".c{background:#252930;border:1px solid #9c8a62;border-radius:10px;padding:14px;margin-bottom:14px}"
                + "h2{margin:0 0 10px;font-size:16px;color:#e8cd82}label{display:block;font-size:13px;color:#c2bbb0;margin:8px 0 4px}"
                + "input,select{width:100%;box-sizing:border-box;padding:9px;border-radius:6px;border:1px solid #444a54;background:#16181c;color:#fff;font-size:14px}"
                + "button{width:100%;margin-top:10px;padding:10px;border:none;border-radius:8px;background:#e8cd82;color:#181a1e;font-weight:700;font-size:14px}"
                + ".b2{background:#343a44;color:#f3efe6;border:1px solid #6b7280}.r{display:flex;gap:8px}.r>div,.r>button{flex:1}"
                + ".t{font-size:12px;color:#9aa3b0;margin-top:6px}.ok{color:#4ac68c}.er{color:#f59e0b}</style></head><body>"
                + "<div class='c'><h2>渣宝屏保 v1.1 · 基础设置</h2>"
                + "<div class='r'><div><label>城市</label><input id='city' value='" + esc(cfg.city) + "'></div>"
                + "<div><label>主题</label><select id='theme'>"
                + "<option value='door'" + ("door".equals(cfg.theme) ? " selected" : "") + ">中式暗夜</option>"
                + "<option value='light'" + ("light".equals(cfg.theme) ? " selected" : "") + ">现代白板</option>"
                + "<option value='oled'" + ("oled".equals(cfg.theme) ? " selected" : "") + ">OLED纯黑</option>"
                + "</select></div></div><label>模块(utility,oil,gold,weather)</label><input id='modules' value='" + esc(cfg.modules) + "'>"
                + "<button onclick='sb()'>保存基础设置</button></div>"
                + "<div class='c'><h2>水务免登自动抓取</h2><label>水务城市</label><select id='wc0' onchange='sw()'>" + wOpts + "</select>"
                + "<div id='wa'><label>水表户号</label><input id='wm' inputmode='numeric' autocomplete='off' placeholder='" + esc(ph) + "'>"
                + "<div class='r'><button class='b2' onclick='tw()'>测试抓取</button><button onclick='svw()'>保存水务配置</button></div>"
                + "<div class='t'>户号仅存本机私有目录，绝不上传第三方</div></div>"
                + "<div id='w0' style='display:none'><div class='t'>" + WaterFetcher.UNSUPPORTED_TIP + "</div>"
                + "<button onclick='svw()'>设为手动/推送</button></div><div id='ws' class='t'>" + wst + "</div></div>"
                + "<div class='c'><h2>水电燃气快速录入</h2>"
                + "<div class='r'><div><label>电费余额</label><input id='eb' type='number' step='0.01' value='" + fmtVal(cfg.elecBalance) + "'></div>"
                + "<div><label>本月电费</label><input id='ec' type='number' step='0.01' value='" + fmtVal(cfg.elecMonthCost) + "'></div></div>"
                + "<div class='r'><div><label>燃气余额</label><input id='gb' type='number' step='0.01' value='" + fmtVal(cfg.gasBalance) + "'></div>"
                + "<div><label>本月燃气</label><input id='gc' type='number' step='0.01' value='" + fmtVal(cfg.gasMonthCost) + "'></div></div>"
                + "<div class='r'><div><label>水费余额</label><input id='wb' type='number' step='0.01' value='" + fmtVal(cfg.waterBalance) + "'></div>"
                + "<div><label>本月水费</label><input id='wc' type='number' step='0.01' value='" + fmtVal(cfg.waterMonthCost) + "'></div></div>"
                + "<button onclick='su()'>更新水电燃气</button>"
                + "<div class='t'>卡片推送：POST /api/v1/cards/{card_id}</div></div><div id='msg' style='text-align:center;font-size:14px'></div>"
                + "<script>let hm=" + (!mk.isEmpty()) + ";"
                + "function sw(){const m=wc0.value==='manual';wa.style.display=m?'none':'block';w0.style.display=m?'block':'none';}sw();"
                + "async function q(u,d){const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});"
                + "let j={};try{j=await r.json();}catch(e){}return{ok:r.ok&&j.ok!==false,j};}"
                + "async function p(u,d){const s=await q(u,d);msg.className=s.ok?'ok':'er';msg.innerText=s.ok?'已保存，1秒内刷新':(s.j.error||'失败');return s;}"
                + "function sb(){p('/api/v1/config',{city:city.value,theme:theme.value,modules:modules.value});}"
                + "function n(v,d){const x=parseFloat(v);return isNaN(x)?d:x;}"
                + "function su(){p('/api/v1/config',{elec_balance:n(eb.value,-1),elec_month_cost:n(ec.value,0),gas_balance:n(gb.value,-1),gas_month_cost:n(gc.value,0),water_balance:n(wb.value,-1),water_month_cost:n(wc.value,0)});}"
                + "function cm(m){return !m?(hm?null:'请填写户号'):(/^\\d{6,20}$/.test(m)?null:'户号需为6-20位纯数字');}"
                + "async function tw(){const m=wm.value.trim(),e=cm(m);if(e){ws.className='t er';ws.innerText=e;return;}"
                + "ws.className='t';ws.innerText='测试抓取中...';const s=await q('/api/v1/water/test',{water_city:wc0.value,water_meter_no:m});"
                + "ws.className='t '+(s.ok?'ok':'er');ws.innerText=s.ok?('抓取成功('+s.j.meter_masked+') 余额 ¥'+Number(s.j.balance).toFixed(2)):('失败：'+(s.j.error||'请检查网络/户号'));}"
                + "async function svw(){const c=wc0.value,m=wm.value.trim();if(c!=='manual'){const e=cm(m);if(e){ws.className='t er';ws.innerText=e;return;}}"
                + "const d={water_city:c};if(m)d.water_meter_no=m;const s=await p('/api/v1/config',d);"
                + "if(s.ok){if(m){hm=true;wm.value='';if(s.j.config&&s.j.config.water_meter_masked)wm.placeholder='已存 '+s.j.config.water_meter_masked+'（留空不变）';}"
                + "ws.className='t ok';ws.innerText=c==='manual'?'已切手动/推送':'已保存，后台立即同步';}}</script></body></html>";
    }

    private static String esc(String s) {
        return s == null ? "" : s.replace("'", "&#39;").replace("<", "&lt;");
    }

    private static String fmtVal(double v) {
        return v < 0 ? "" : String.valueOf(v);
    }
}
