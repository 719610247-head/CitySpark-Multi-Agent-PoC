# CitySpark Multi-Agent Workflow PoC

**一句话定位：** 面向旅游平台的城市增长潜力 × 承载能力决策 PoC——在放大热度前，先判断城市能否承接。

> **synthetic_demo / 多智能体工作流概念验证**：示例数据不构成真实城市预测；本项目未验证预测准确率或商业有效性。

![CitySpark 云南建水城市生命力分析概念页](assets/dashboard.png)

上图是现有产品概念页；其中示意分数与本仓库程序实算结果分开理解。

## 本次实算结果

| 增长潜力 | 城市承载力 | 过载风险 | 城市阶段 | 决策建议 |
| ---: | ---: | ---: | --- | --- |
| **78.8** | **68.0** | **46.0** | **增长期** | 小流量抢跑，优先补齐供给和分流能力 |

分数来自 `jianshui_demo.json` 与 `config/scoring_weights.json`，没有硬编码最终结果。

```text
增长潜力 = 0.40 × 文本信号 + 0.30 × 视觉信号 + 0.30 × 行为信号
城市承载 = 0.25 × 住宿 + 0.15 × 价格稳定 + 0.20 × 交通 + 0.20 × 公共空间 + 0.20 × 服务
过载风险 = 0.30 × 增长潜力 + 0.40 × (100 - 城市承载) + 0.30 × 拥挤压力
```

## 为什么是四个 Agent

| Agent | 输入 | 实际处理 | 输出 |
| --- | --- | --- | --- |
| 数据治理 | 帖子、行为窗口、metadata | 字段验证、平台归一、ID/文本双重去重、溯源与异常记录 | 治理文本、完整度、行为信号 |
| 文本洞察 | 治理后的中文文本 | 配置化主题词、意图阶段、前三期/后三期叙事变化 | 文本信号、主题迁移、代表证据 |
| 视觉理解 | 预提取视觉标签 | 符号与场景聚合、独特性、可复制性、饱和惩罚 | 视觉信号、同质化提示 |
| 城市承载 | 承载指标与增长潜力 | 配置权重、瓶颈排序、冲突识别、行动映射 | 承载力、风险、建议 |

所有 Agent 统一返回 `AgentResult`：包含 `metrics`、`evidence`、`confidence`、`limitations`、`input_data_type` 和 `algorithm_version`。

![四 Agent 顺序编排架构](assets/agent-architecture.svg)

Supervisor 流程：输入验证 → 数据治理 → 文本洞察 → 视觉理解 → 增长潜力 → 城市承载 → 冲突标记 → 三情景压力测试 → 证据链与行动建议。

## 一条命令运行

仅使用 Python 标准库，建议 Python 3.10+。

```bash
python demo.py
```

也支持显式路径与公式追踪：

```bash
python demo.py --input data/demo/jianshui_demo.json --output result.json
python demo.py --show-formulas
python backtest.py --input data/backtest/synthetic_history.json
python -m unittest discover -s tests -v
```

Windows 可双击 `run_demo.bat` 或 `run_backtest.bat`。

## 真实终端输出

```text
CitySpark Multi-Agent Workflow PoC · v1.1.0
城市：云南建水  |  数据：synthetic_demo
[数据治理 Agent] 有效文本 23 · 完整度 100.0 · 行为信号 80.5
[文本洞察 Agent] 文本信号 78.8 · 近期意图 90.9
[视觉理解 Agent] 视觉信号 77.0 · 饱和度 39.3
[城市承载 Agent] 承载力 68.0 · 过载风险 46.0

[Supervisor] 最终判断
增长潜力：78.8
城市阶段：增长期
冲突标记：HIGH_GROWTH_MEDIUM_CAPACITY, PRICE_STABILITY_WARNING, TRANSPORT_BOTTLENECK
建议：小流量抢跑，优先补齐供给和分流能力
```

## 三种传播—承载情景

| 情景 | 调整后潜力 | 承载压力 | 过载风险 | 建议 |
| --- | ---: | ---: | ---: | --- |
| 保守传播 | 69.3 | 25.6 | 41.3 | 保持小规模测试，验证信号稳定性 |
| 基准 | 78.8 | 32.0 | 46.0 | 小流量抢跑并补供给、做分流 |
| 快速扩散 | 88.3 | 46.5 | 53.2 | 暂缓放大，启动价格与拥挤预案 |

**情景分析用于压力测试，不是对未来客流的真实预测。**

## synthetic 历史回测框架

![CitySpark 方法依据与历史回测框架概念页](assets/methodology-backtest.svg)

`backtest.py` 用同一套 Supervisor 批量运行 6 个匿名 `demo_city_XX` 案例，输出阶段一致率、潜力 MAE、过载等级一致率和失败案例。当前 synthetic 结果：6/6 成功、阶段一致率 66.7%、潜力 MAE 4.0、过载等级一致率 100.0%。

> 该部分仅验证历史回测接口、批量运行和评价流程是否可用。由于当前使用 `synthetic_backtest_demo`，该结果不能作为模型预测准确率、泛化能力或商业有效性的证据。

## 工程结构

```text
config/          评分权重与关键词规则
cityspark/       数据模型、评分、校验、Supervisor 与四 Agent
data/demo/       云南建水 synthetic_demo
data/backtest/   6 个匿名 synthetic_backtest_demo
tests/           20 项标准库 unittest
docs/            无后端、无 CDN 的响应式静态展示页
```

顶层 `demo.py` 仍是最简单入口；顶层 `agents.py` 是兼容导出层。`result.json` 的 `formula_trace` 会记录输入、权重和计算结果，`conflict_flags` 同时提供技术代号与中文解释。

## 已实现 / 未实现

**已实现：** 四个规则型轻量 Agent、Supervisor 编排、配置化评分、公式追踪、证据链、冲突标记、三情景压力测试、synthetic 回测接口、JSON 输出、20 项自动化测试、静态展示页。

**未实现：** 真实平台数据、爬虫、真实语言模型、真实视觉模型、实时承载数据、真实历史准确率验证、生产级部署、商业预测系统。

## 数据、合规与升级路线

帖子、互动量、视觉特征、行为指数、承载指标和回测案例均为人工构造的 `synthetic_demo` / `synthetic_backtest_demo`，不冒充小红书、抖音、大众点评或去哪儿抓取结果，也不包含 API Key、Cookie、Token 或个人信息。

真实升级应在获得授权后接入可信数据源，建立人工标注集与真实历史回测，加入多模态模型、数据漂移监控、专家审核和异常回退，再通过小流量实验验证业务价值。

## 在线展示

- [打开仓库内静态页](docs/index.html)
- GitHub Pages：发布后由 `main` 分支 `/docs` 提供（知道真实账号后写入正式链接）

MIT License · CitySpark PoC Contributors
