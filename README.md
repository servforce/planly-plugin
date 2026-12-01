# Planly Plugin

Planly 规划助理：Skill + 插件自带 Gateway MCP + 宿主 OAuth；在支持 MCP Apps 的宿主中请求只读可视化。不再引用历史远端 App。

| 项目 | 当前值 |
| --- | --- |
| Plugin 标识 | `planly` |
| Skill 标识 | `planly-integrated-planning-assistant` |
| 插件内 MCP 名 | `planly`（业务工具仍为 `gateway.*`） |
| 展示名称 | Planly 规划助理 |
| Plugin / Skill 版本 | **1.3.17**（本地候选） |
| Gateway MCP | `https://app.planly.cn/mcp` |
| OAuth Issuer | `https://auth.planly.cn/oidc`（由 Gateway 发现元数据提供） |

当前候选内置 `planly-integrated-planning-assistant`。用户通过 OAuth 登录后可在会话中选择场景、提交求解并查看结果。Skill 按场景版本准备参数，Gateway 负责权限、积分和实际执行。

真实桌面客户端的安装、登录、续期与卡片展示按验收清单验证。[验收清单](docs/acceptance.md) · [品牌图标说明](docs/releases/v1.3.14.md)

**保留的续期修复：** 服务器级 OAuth scopes 固定为 `gateway:mcp` 与 `offline_access`。前者是唯一 Gateway 业务权限，后者只请求 OAuth 离线续期，不授予资料、组织或管理权限。v1.3.1 及更早版本即使服务端允许 refresh token，也会因未请求 `offline_access` 而只拿到 access token；客户端不会自动获得本次包更新。详见 [scope 规范与验证边界](docs/oauth-scopes.md)。

## 安装与使用

### ChatGPT 网页端和桌面端

在 ChatGPT 的 **Plugins** 目录搜索并安装 **Planly**。按提示登录 Planly 并授权，然后在新对话中选择 Planly，查询账号的可用积分。[打开插件市场](https://chatgpt.com/plugins) · [ChatGPT 插件接入手册](https://github.com/servforce/planly-agent-connect/blob/main/docs/integrations/chatgpt.md)

### 用 Codex CLI 安装 GitHub 版本

以下命令安装 GitHub 已发布的 `v1.3.13`。本地 `1.3.17` 候选尚未发布。

```bash
codex plugin marketplace add servforce/planly-plugin --ref v1.3.13
```

2026-11-05 起，当前仓库地址为 `servforce/planly-plugin`；历史 tag 及其内容保持原样。

添加 GitHub 版本后，在 Codex CLI 的 `/plugins` 中选择该 marketplace，安装 **Planly** 并按提示授权。固定标签安装会使用该标签中的 Skill。

### 用 Codex CLI 安装本地场景版

解压后进入 `planly-plugin` 目录，运行 `codex plugin marketplace add .`。打开 `/plugins`，从 **Planly Plugins** 安装 **Planly**，并按提示授权插件的 MCP 连接。场景流程需要 Gateway 提供场景版本工具。

在新会话中调用新版 Skill。

```text
$planly-integrated-planning-assistant 查看我最近成功的任务，并展示地图和甘特图
```

### GitHub 导入包的客户端范围

- 采用受支持的 `.codex-plugin/plugin.json` + `.mcp.json` 兼容布局，面向支持插件 HTTP MCP/OAuth 的桌面端/Codex。
- 直接从本仓库导入的桌面插件在 `.mcp.json` 里声明 MCP，并使用本机 OAuth 回调。此类 GitHub 导入包可能被 ChatGPT 标为 **Desktop only**。[OpenAI 导入包适用范围](https://learn.chatgpt.com/docs/enterprise/plugin-management#desktop-only-plugins)
- MCP Apps 是否渲染、全屏是否可用，必须在实际目标客户端验证；没有 `supports_ui=true` 之类包内开关能替代宿主能力。

## MCP 和 OAuth

`.codex-plugin/plugin.json` 引用 `.mcp.json`，不再包含 `apps`，也不发布 `.app.json`。MCP 连接配置由公开源文件生成：

- `skills/planly-integrated-planning-assistant/config/system-endpoint.json`：唯一端点来源。
- `skills/planly-integrated-planning-assistant/config/oauth-client.json`：原有公开 Client ID、回调、最小业务 scope 与续期 scope，不含秘密。
- `scripts/build_mcp_config.py`：确定性生成 `.mcp.json`，`--check` 检查同步而不写文件。

使用 `type=http`、`url`、`oauth.clientId`、`oauth.callbackUrl`，并由同一公开源生成 **`mcpServers.planly.scopes=["gateway:mcp","offline_access"]`**（与 `oauth` 同级，不是 `oauth.scopes`）。`offline_access` 只用于让授权服务器签发 refresh token，Token 存储、刷新与轮换仍由宿主管理；它不扩大 Gateway API 权限。服务器级 scopes 已通过原生授权请求的隔离验证；目标桌面版本的完整换码与续期仍须实测。resource 继续来自 Gateway Protected Resource Metadata，不伪造第二套资源身份；不能再假定发现文档会自动选择正确权限。[插件 OAuth](https://learn.chatgpt.com/docs/extend/mcp#plugin-provided-mcp-servers)

插件连接 `https://app.planly.cn/mcp`，通过 Gateway 元数据发现 `https://auth.planly.cn/oidc`，并按宿主流程完成授权。出现 OAuth 配置不匹配时，按验收清单核对客户端版本和请求参数。[验收清单](docs/acceptance.md)

用户自行完成登录和同意授权；Token 交换、存储及刷新归宿主管理。包内不含 PAT、Token、Client Secret、业务数据或环境文件，不读取用户 OAuth 凭证缓存。独立 Skill 的用户级自动配置脚本仅用于明确的独立安装，不用于修复插件未加载。

## MCP Apps UI

任务成功后，用户可从任务状态卡打开排程或路线。插件通过 `planly.solver_jobs.get_gantt_card` 和 `planly.solver_jobs.get_route_map_card` 打开对应卡片。只支持文字的宿主通过 `planly.solver_jobs.get_business_result` 展示同一任务的业务摘要、明细覆盖范围及详情页链接。

## 本地验证

包内自动化检查与真实客户端验收分别记录在 [验收清单](docs/acceptance.md)，不能互相替代。

```bash
python3 scripts/build_mcp_config.py --check
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

公开配置更新后执行 `python3 scripts/build_mcp_config.py`。自动化测试使用临时目录和模拟数据，不连接真实账号、不创建任务、不写用户 Codex 配置。真实宿主 OAuth、MCP Apps、地图网络与展示效果按验收清单独立记录。

设置 `PLANLY_CODEX_BIN` 可额外运行真实 Codex 二进制的隔离协议测试，详见验收清单；默认不自动安装客户端。原生 MCP/OAuth 请求与资源读取通过仍不代表实际桌面 UI 已渲染。

## 1.3.17 变更

- 随接入仓更新内置 Skill，使用 Gateway 的 11 个 `planly.` 工具。[版本说明](docs/releases/v1.3.17.md)

## 1.3.16 变更

- 创建求解任务后主动跟进。短任务默认在当前轮等待，确认长任务的完成通知能回到原会话后可异步交付。宿主到达等待上限时可按原任务编号续查。[版本说明](docs/releases/v1.3.16.md)

## 1.3.14 变更

- 内置 `planly-integrated-planning-assistant`，按场景版本准备参数、提交求解、核对状态和交付结果。
- 场景版包含 Gateway 当前 Skill 的 12 个公开文件，支持通过本地压缩包安装。此前的品牌更新见版本说明。[品牌图标说明](docs/releases/v1.3.14.md)

## 1.3.13 变更

- 根版本、Plugin 清单、内置 Skill 与 Gateway 源 Skill 统一为 `1.3.13`，16 个公开 Skill 文件逐字节一致。
- 唯一公开端点配置改为 `https://app.planly.cn`，由生成器更新插件 MCP URL；公开 Client ID、回调和两项 scopes 保持原值。
- 新 Issuer/resource 由服务发现提供；旧 Token 不视为兼容凭据，更新客户端后需重新授权。本版源码和 annotated 标签 `v1.3.13` 已按用户授权推送，标签指向保持不变。详见 [版本说明](docs/releases/v1.3.13.md)。

## 1.3.12 变更

- 根版本、Plugin 清单、内置 Skill 与 Gateway 源 Skill 的版本统一为 `1.3.12`，两份公开 Skill 的 16 个文件逐字节一致。
- 展示名称及默认提示统一为「Planly 规划助理」，保留 `planly` 和 `planly-solver` 技术标识；不修改求解指导正文、品牌、端点或 MCP / OAuth 配置。
- 本次按用户授权提交、推送并新建 `v1.3.12` 标签，不覆盖既有标签，不升级 Gateway 应用构建版本、部署服务或更新用户安装。详见 [版本说明](docs/releases/v1.3.12.md)。

## 1.3.11 变更

- 从 Gateway 正式品牌包逐字节同步 256 × 256 图标和两种 1480 × 440 横排 Logo，保持透明背景和原清单路径。
- 替换为完整 Quicksand 许可，移除未使用的 Outfit 许可；同步品牌源路径、尺寸与 SHA-256 基线及回归测试。
- 根版本、Plugin 清单和内置 Skill 版本统一为 `1.3.11`；不修改 Skill 行为、公开端点、OAuth 或 MCP 配置。
- 首次发布时展示名称为「Planly 场景求解」，后续本地更名和重打标签记录见 [同步记录](docs/gateway-skill-sync.md)。
- 「Planly 规划助理」名称精简及 Gateway 源 Skill 的同步归入 `1.3.12`，不覆盖远端 `v1.3.11`。

## 1.3.10 变更

- 在求解参数摘要前展示强度与约束两组选项，由 Skill 预选当前值；可独立切换，统一“确认求解”，无需额外文字确认。
- 求解强度为轻量、标准、增强；未指定时采用标准档，保留用户选择或继承设置，日常仅展示档位名称。
- 约束模式为全面兼顾、均衡优先、效率优先；无指定或继承设置时初选全面兼顾，按当前公开方案绑定真实参数并保留自定义覆盖。
- 旧服务或无 UI 宿主沿用按钮或文字确认；保留草稿、候选映射、费用复核及重复提交门禁。公开连接、OAuth、MCP 配置和品牌不变。

## 1.3.9 变更

- 结合本次硬约束、目标优先级和结果指标解释业务取舍；得分有助于回答时展示并解释，不从总分反推分项或时长。
- 删除强制收尾、仅追问才展开等重复限制，合并证据边界；不改变目标、收费确认、任务绑定或真实异常披露规则。
- 仅同步 Skill、版本、文档与包契约测试；公开连接、OAuth、MCP 配置及品牌不变。验证范围与已知限制见 [发布说明](docs/releases/v1.3.9.md)。

## 1.3.8 变更

- 求解确认优先使用 buttons 单选卡片；问题绑定当前草稿、连接、镜像及预计积分，点击确认后不重复提问。
- 修改参数或计费变化使旧确认失效，创建前消费确认，未知结果或重复消息不重提；普通选择与地图仍不授权创建。
- 解释先主动核查同任务场景、摘要及 Schema，按业务语言给结论与依据，支持明确限定其他工单不变的局部比较。
- 不引用内部 Skill 路径，不机械追加免责声明，不伪造另一人不能接或唯一最优；服务时间仍须公开 Schema 支持。
- 通过新标签 `v1.3.8` 发布，不移动旧 tag。公开连接、OAuth、品牌及创建 API 不变；需要配套 Gateway 按钮展示能力。问答稳定性和真实宿主验收仍未通过，不部署服务或更新用户安装。

## 1.3.7 变更

- 新增只读 `gateway.solver_jobs.get_scenario` 接入，仅传 `job_id`；工具由 Gateway 动态发布，不在 Plugin 中复制工具实现或硬编码目录。
- 日期／城市到来源任务 ID 的映射放在演示专有配置；不猜 ID、不自动选最近任务，固定来源、本轮初排与重排分别记录。
- 场景是 Gateway 派生的求解前输入，不是原始上传 JSON 或已求解结果。保留已有安排、图商和显式矩阵／路线选项，不把新派工单自动冻结。
- `can_create=false` 时只读；重新求解仍须实时 Schema、地点与覆盖校验、积分提示和当前草稿确认。工具缺失或失败不绕过权限访问 REST 回放、管理员或归档接口。
- 结果解释可用同任务的历史输入核对已有单量和安排；读取失败不猜测，不用其他任务的数据替代。保留 v1.3.6 的业务问答、异常披露与只读展示边界。
- Plugin、Skill 和根版本统一为 `1.3.7`；公开端点、OAuth、`.mcp.json` 与品牌不变。本版通过新标签 `v1.3.7` 发布，不声明真实客户端已更新或新流程已完成端到端验收。

## 1.3.6 变更

- 结果解释直接回答当前业务疑问，核对与任务明确绑定的已确认输入和模型可见结果；已有 / 新派 / 全天合计按工单 ID 对照，不能凭均匀结果证明输入正确。
- 不将正常同址拆分称为故障，不擅设“同址优先于均衡”，不生成无依据认错；超单人硬上限只证明不能全部同人，不证明当前人数最优。
- 比较“为什么派给甲而不是乙”时核对实际候选和双方相关安排；没有轨迹或对照不宣称唯一归因或全局最优，不自动创建收费对照任务。
- 某人某日请假时继承基线已确认规则、目标和冻结 / 可调整范围，只澄清缺失或冲突；新草稿仍走 Schema / 地点校验、积分提示和创建确认。
- 重排摘要说明请假人员工单去向、其他连带换人、服务时间变化和逐项核对的保留项，不只重列全部编号。地图 / Gantt 按钮只读，不查询积分或触发重新求解。
- Skill 规范不能掩盖漏单、超上限、预约变化、地图与排程时间不一致，也不修复引擎。仅同步 Skill 副本、版本元数据、文档和测试；`v1.3.6` 发布不会自动更新客户端或部署上游服务。

## 1.3.5 变更

- 从当前 ImageVersion 的实时 `request_schema` 选择 `centralized_refs` 或 `inline_objects`，不按镜像名称或版本号分支；新草稿采用 Schema 明确首选的集中引用，已有合法内嵌草稿可以保持内嵌。
- 显式维护 `location_encoding` 与 `location_validation`；集中模式检查地点集合、POI ID 唯一性、`referenceIds ⊆ poiIds` 和被引用 POI 坐标，内嵌模式禁止字符串引用并要求完整有效地点对象。
- 混合地点在确认前按 Schema 转为集中引用；转换或任何草稿变化都产生新 revision，使旧地点检查和创建确认失效。
- 只有地点检查为 `passed` 且 `checked_revision` 等于当前 revision 时才展示确认并调用创建 tool；失败时禁止创建，修复后重新检查和确认，不自动重提收费任务。
- Plugin 与内置 Skill 统一为 `1.3.5`。本轮同步 Skill 指导和客户端门禁，并配套引擎 OpenAPI/Schema 契约说明；不修改 Gateway 或引擎运行时、公开端点、OAuth、`.mcp.json` 或品牌素材，也不声称已有服务端语义兜底。

## 1.3.4 变更

- 明确字段省略、`null` 和空数组的区别；示例不代表必填或默认值，不把可选字段改成通用隐含必填。
- 按当前字段说明准备关联数据，保留已有指派与顺序，不假设引擎自动补齐；契约通过但解析失败时不自动重提收费任务。
- Plugin 与内置 Skill 统一为 `1.3.4`；仅同步指导说明，不改变 Gateway / 引擎业务行为、MCP / OAuth 配置或品牌素材。

## 1.3.3 变更

- 同步 Gateway Skill 的地图 / Gantt 双工具、双资源契约；动态发现两个展示工具，不再传 `view` 切换页面。
- 分别维护任务展示映射，地图下方 Gantt 入口只发送意图；目录或版本未就绪时安全降级，不回退旧契约。
- 结果解释只使用模型可见摘要和 Schema，不把基础任务详情或 UI 专用元数据当作已获得的分析证据。
- Plugin 与内置 Skill 统一升级为 `1.3.3`；公开端点、OAuth 配置与品牌素材保持不变，真实宿主和上游迁移仍待验收。

## 1.3.2 变更

- 将显式 OAuth scopes 从 `gateway:mcp` 更新为 `gateway:mcp` 与 `offline_access`，修复重新登录仍只签发 access token、到期后必须再次授权的问题。
- 保持公开 Client ID、回调、Gateway 业务权限与 refresh token 轮换策略不变；不加入 `openid`、`profile`、组织或管理权限。
- 新增授权 URL 对两个 scope 的精确回归校验；真实 GPT Desktop 仍需安装本版本后观察首次换码是否返回 RefreshToken，以及一小时后是否发生 RefreshToken grant。

## 1.3.1 变更

- 从既有公开 OAuth 源生成 `mcpServers.planly.scopes=["gateway:mcp"]`，与 `oauth` 同级；不扩大 Logto 应用权限。
- 增加宽发现列表、缺失 scopes、字段误放及额外权限的回归检查，覆盖此次 `invalid_scope` 的触发条件。
- 56 项测试通过（含 4 项原生隔离测试）；真实公网授权前置检查进入登录流程，完整桌面登录与 UI 仍需独立验收。
- 保持 Gateway 地址、公开 Client ID、回调、Logo 和既有 MCP Apps 功能不变。

## 1.3.0 变更

- 将历史 App 引用替换为插件自带 MCP，沿用 Gateway 和公开 OAuth 注册信息。
- Skill 按插件/独立安装分流，按实际宿主命名空间发现工具，避免重复连接。
- 增加只读 MCP Apps 工具发现、动态版本工具调用及无 UI 降级指导。
- 增加配置生成、身份安全、来源一致性和展示边界回归测试；真实客户端验证单独记录。
- 同步新版 Planly 线条骑士 A 版：小图标、浅色/深色横排 Logo 和 Outfit 字体许可。

## 历史版本

- **1.2.2**：统一包内 App 别名和文案，当时仍引用已有远端 App。
- **1.2.1**：建立 Planly 独立 Plugin 仓库，统一品牌、Skill 标识与版本。

## 品牌与许可

`plugins/planly/assets/` 采用 2026-11-16 用户指定的 Planly Website 黑色 P 形路径图标，以及既有 Quicksand Medium 500 字标。原生 SVG 来自来源提交 `a13d68f42308f744093f8b181082420f62c3f72d`，运行资产从 Gateway 正式品牌包逐字节复制。平台图标使用官方白底版，浅色横排为黑色透明底、深色横排为白色透明底：

| 插件资源 | 已确认品牌源文件 | 用途 |
| --- | --- | --- |
| `icon.png` | `favicon/favicon.png` | 官方白底图标，256 × 256 |
| `logo.png` | `screen/logo-horizontal.png` | 浅色背景用黑色图形与字标横排，1480 × 440 |
| `logo-dark.png` | `screen/logo-horizontal-dark.png` | 深色背景用白色图形与字标横排，1480 × 440 |

`tests/brand-assets-baseline.json` 记录源路径、尺寸与 SHA-256，独立仓库测试无需访问 Gateway。横排字标已经转为图形，不加载运行时字体；完整许可从 `source/wordmark/fonts/OFL-Quicksand.txt` 同步到 `assets/OFL-Quicksand.txt`，不再交付未使用的 Outfit 许可，不代表软件或商标采用相同许可。

市场技术标识为 `personal`，展示名为 `Planly Plugins`。
