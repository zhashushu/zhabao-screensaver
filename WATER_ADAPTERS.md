# WATER_ADAPTERS.md · 全国城市水务免登适配表与 PR 贡献规范

> **v1.1 策略**：APK 仅对**已实测免登录、无私有 appKey、不依赖过期 Token** 的城市开放自动抓取；未适配城市统一走手机扫码手动录入或外部推送（`/api/v1/utility`），绝不强行报错或留空。

---

## 一、城市水务适配表

| 城市 | 代码 (`water_city`) | 水务体系 | 状态 | 说明 |
|---|---|---|---|---|
| **长沙** | `changsha` | 长沙水业（长沙水滴） | **已实测可用（v1.1 首发）** | 免登接口，仅需纯数字水表户号；自动计算 `balance - oweamt`；失败保留上次有效值并显示「数据陈旧」角标 |
| 北京 | `beijing` | 北京自来水集团 | 待社区认领 / PR 适配 | 暂走手动录入或外部推送 |
| 上海 | `shanghai` | 上海城投水务 | 待社区认领 / PR 适配 | 暂走手动录入或外部推送 |
| 广州 | `guangzhou` | 广州自来水 | 待社区认领 / PR 适配 | 暂走手动录入或外部推送 |
| 深圳 | `shenzhen` | 深圳水务集团 | 待社区认领 / PR 适配 | 暂走手动录入或外部推送 |
| 杭州 | `hangzhou` | 杭州水务 | 待社区认领 / PR 适配 | 暂走手动录入或外部推送 |
| 成都 | `chengdu` | 成都自来水（兴蓉环境） | 待社区认领 / PR 适配 | 暂走手动录入或外部推送 |
| 重庆 | `chongqing` | 重庆水务集团 | 待社区认领 / PR 适配 | 暂走手动录入或外部推送 |
| 武汉 | `wuhan` | 武汉水务 | 待社区认领 / PR 适配 | 暂走手动录入或外部推送 |
| 南京 | `nanjing` | 南京水务 | 待社区认领 / PR 适配 | 暂走手动录入或外部推送 |
| 西安 | `xian` | 西安自来水 | 待社区认领 / PR 适配 | 暂走手动录入或外部推送 |
| 其他城市 | `manual` | 通用手动 / 推送模式 | **默认支持** | 手机扫码录入或通过 `POST /api/v1/utility` 写入 |

---

## 二、为什么燃气不内置进 APK？

- 多数城市燃气（如新奥燃气等）需要 `appKey + token + 微信 code2Session` 首登与定时续期，**无法在纯单机 APK 中免登运行**。
- 将某地客户端 `appKey` 硬编码进开源 APK 会带来账号与接口封禁风险，且 Token 仍会过期。
- 因此燃气统一采用 **L2+ NAS 侧 AI 代劳续期 + 推送到 APK** 路线（详见 [`AI_INSTALL.md`](./AI_INSTALL.md)），APK 保持零凭据落盘与极致轻量。

---

## 三、新增城市适配器 PR 贡献规范

欢迎提交 PR 把你所在城市的免登水务查询接入渣宝屏保助手！提 PR 前请确认同时满足以下 5 项准入条件：

### 1. 接口准入红线
- **必须免登、无过期 Token**：仅凭用户自己填写的水表户号即可查到余额（或欠费），不需要扫码登录微信或定期手工换 Token。
- **禁止硬编码私有 `appKey` / 个人凭据**：仅接受公开通用网关标识（如公共 `handheld` 类公开头），不接受逆向提取的敏感私有密钥。
- **0 第三方库**：仅使用 JDK 标准库（`HttpURLConnection`、`java.security.MessageDigest`、`javax.crypto.Mac`、`org.json`），严禁引入 OkHttp / Gson 等依赖，单城市增量控制在 1–2 KB 以内。

### 2. 代码接入步骤（4 步）
1. 打开 [`android/src/com/zhashu/zhabao/screensaver/WaterFetcher.java`](./android/src/com/zhashu/zhabao/screensaver/WaterFetcher.java)。
2. 在 `ADAPTERS` 静态表中追加一项：`{"<city_code>", "<城市>（<水务名> · 免登自动）", "<户号格式提示>"}`，并在 `normalizeCityCode` 中补中文城市名映射。
3. 新增 `fetch<City>(String meterNo)` 方法，并在 `fetch(...)` 中按 `cityCode` 分发；失败时返回友好中文提示，**不得返回或打印完整户号**。
4. 更新本文档适配表对应行状态，并通过 `bash android/build.sh` 本地编译验证 APK 增量。

### 3. 本地签名与实测验证方法
- 将签名计算拆分为不依赖 `android.*` 的 `public static` 纯 JDK 方法（可参考 `computeChangshaNonce` / `computeChangshaSign`）。
- 在本地用 `javac` + `java` 传入固定时间戳与测试占位户号（如 `123456789`）对拍签名输出，确保与抓包参考脚本逐字符 100% 一致。
- 在手机配置页（`http://<设备IP>:8899`）使用自己的户号点击 **「测试抓取」** 验证真实余额返回，以及断网时「数据陈旧」角标降级正常。

---

## 四、安全与隐私红线（PR 必审）

> **严禁在任何代码、注释、Commit、测试脚本、Issue 或文档中提交以下真实信息**：
> - 真实水表户号、燃气合同号、电表户号（示例统一使用 `123456789` 等明显占位符）
> - 真实 Token、Cookie、私有 `appKey`、家庭地址、内网密码
> - 完整户号禁止写入 Android `Log`、HTTP 响应体或明文配置导出（统一使用 `WaterFetcher.maskMeterNo()` 脱敏为 `12***89`）
