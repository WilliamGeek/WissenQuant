<p align="center">
  <h1 align="center">📈 WissenQuant（v1.2）</h1>
  <p align="center"><em>智能量化交易平台 —— 从数据到策略，从回测到 AI 预测，全链路打通</em></p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Vue-3.4+-4FC08D?logo=vuedotjs" alt="Vue">
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi" alt="FastAPI">
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python" alt="Python">
  <img src="https://img.shields.io/badge/TypeScript-5.5+-3178C6?logo=typescript" alt="TS">
  <img src="https://img.shields.io/badge/PyTorch-2.1+-EE4C2C?logo=pytorch" alt="PyTorch">
  <img src="https://img.shields.io/badge/CUDA-12.x-76B900?logo=nvidia" alt="CUDA">
</p>

---

## 为什么要做这个项目

我从接触量化开始，前前后后攒了一大堆工具和数据源——通达信的 TCP 行情、腾讯财经的 K 线接口、东财的龙虎榜和同花顺的热点、还有各种零散的 Python 脚本和 Excel 模板。每次想分析一只股票，我得打开三四个终端、来回导数据、手动调格式……折腾了半年下来，工具越来越多，效率却越来越低。

于是我痛定思痛，花了几个月时间，把我积累的**十几个免费数据源**、半年里折腾的**传统量化经验**（因子计算 / 回测引擎 / 技术指标）、以及**最新踩坑的 AI 量化玩法**（Kronos K 线大模型 / LLM 策略生成 / LoRA 微调），连同社区生态整合的折腾心得（对，就是那个把聚宽策略转成 QMT、把 Backtrader 转成 QuantConnect 的多平台代码转换器），一股脑全揉进了这一个项目里。

<details>
<summary><b>你可能会问：所以它到底解决了什么？</b></summary>

彻底解决了我每次找工具和来回导入数据指标、切窗口对 K 线、手动算技术指标的痛苦。现在打开浏览器，从看盘到分析到回测，一个界面全搞定——

- 想快速看眼大盘？仪表盘里指数、龙虎榜、热点题材、资金流向全在那
- 想深挖某只股票？K 线图表上叠加 11 种技术指标，缩放平移就像在看同花顺
- 想跑个策略回测？填好参数点一下，Qlib 引擎在后台吭哧吭哧算
- 想让 AI 写个策略？描述下思路，LLM 直接生成代码，还能一键转成聚宽/PTrade/QMT/Backtrader 的格式
- 想让大模型预测下走势？Kronos 在 WSL2 里用 GPU 跑推理，给你未来 N 天的 K 线预测

</details>

## 为什么开源

本来我是打算在服务器上搭好了做个公网映射自己用的。结果一打包发现——好家伙，Kronos 模型 100 多 MB、PyTorch + CUDA 环境小几个 G、Python 依赖又是几个 G……完整部署包体直奔 **6GB+**。要跑 GPU 推理还得搞 NVIDIA Docker，我那台小服务器根本扛不住。

思虑再三，我想：反正一个人用也是用，不如开源出来给大家。虽然部署确实不简单——要把 Windows 上的前端后端跑起来，还得在 WSL2 里配 CUDA 环境拉 Kronos 模型——<sub>原谅我真的不是在为难大家 😭</sub>。但对于有量化基础的朋友来说，这个项目的脚手架搭得还是挺扎实的，拿来二次开发或者当学习参考都挺合适。

> **Star 就是生产力！** 如果你觉得这个项目对你有帮助，或者单纯觉得这哥们折腾得不容易，麻烦点个 ⭐ Star 支持一下，助力主包的金融梦 

---

## 项目总览

```
┌─────────────────────────────────────────────────────────────────┐
│                     🖥️  Windows 11 宿主机                          │
│                                                                   │
│   ┌─────────────────┐        ┌──────────────────────────────┐    │
│   │  Vue 3 前端      │  HTTP  │  FastAPI 后端 (:8000)         │    │
│   │  localhost:5173  │───────▶│  • 用户认证 / 会话管理         │    │
│   │                  │        │  • 策略生成 / 代码转换         │    │
│   │  • Element Plus  │        │  • K 线图表 / 技术指标         │    │
│   │  • ECharts 图表  │        │  • 自选股 / 仪表盘            │    │
│   │  • Monaco 编辑器 │        │  • 回测请求转发               │    │
│   │  • Pinia 状态管理 │        │  • 性能监控中间件             │    │
│   └─────────────────┘        └───────────┬──────────────────┘    │
│                                          │ HTTP (localhost)       │
│                                          ▼                        │
│   ┌───────────────────────────────────────────────────────────┐  │
│   │               🐧 WSL2 Debian — GPU 计算节点                  │  │
│   │                                                             │  │
│   │   ┌─────────────────   ┌──────────────────────────────┐   │  │
│   │   │ Qlib 回测引擎    │   │ Kronos 预测服务 (:8101)       │   │  │
│   │   │ • 因子计算       │   │ • Kronos-small 推理           │   │  │
│   │   │ • LightGBM 训练 │   │ • 批量预测                    │   │  │
│   │   │ • 绩效报告       │   │ • LoRA 微调 (可选)            │   │  │
│   │   └─────────────────┘   └──────────────────────────────┘   │  │
│   │                                                             │  │
│   │   数据存储： ext4 文件系统                                    │  │
│   │   模型权重： Kronos-small (~95MB) / Kronos-Tokenizer (~16MB) │  │
│   └─────────────────────────────────────────────────────────────┘  │
│                                                                   │
│   数据源： a-stock-data (7层28端点)  │  HuggingFace  │  OpenAI API  │
└─────────────────────────────────────────────────────────────────┘
```

### 为什么是 Windows + WSL2 这种"缝合怪"架构？

我知道有人要吐槽了——"你这架构也太复杂了吧？"别急，听我说说原因：

| 用 Windows 做什么 | 用 WSL2 (Linux) 做什么 |
|:---|:---|
| Vue 3 / Node.js 前端开发体验一流 | Kronos 模型需要 CUDA，这玩意儿在 Windows 上部署简直是地狱难度 |
| 通达信 TCP 行情（mootdx）天然跑在 Windows Python | Qlib 的 LightGBM 训练在 Linux + GPU 下性能最优 |
| a-stock-data 的 7 层数据源端点全在 Windows 侧 | PyTorch + CUDA 在 WSL2 里几乎零损耗（实测 ~99% 原生性能） |
| 项目管理、VS Code 调试全部 Windows 搞定 | HuggingFace 生态在 Linux 下兼容性最好，各种依赖一键安装 |

说白了——**Windows 负责"好用"，WSL2 负责"能跑"**。Linux 的高并发 I/O 处理起回测请求比 Windows 快一截，而 Windows 的项目管理和前端开发体验比纯 Linux 桌面舒服太多。两台"大脑"通过 localhost HTTP 通信，这个架子的灵活度相当高——将来想把计算节点迁到 Docker 或者独立的 Linux 服务器上，改一行配置就行。

---

## 功能矩阵

WissenQuant 同时具备**传统量化**与**AI 量化**两大能力模块，覆盖从数据获取、技术分析、策略回测到 AI 预测的完整量化交易链路。

###  传统量化模块

传统量化模块基于经典技术指标与量化因子，提供成熟的分析工具链，适合对量化交易有基础认知的用户快速上手。

| 模块 | 功能 | 一句话说明 |
|:---|:---|:---|
| **导航仪表盘** | 市场概览 / 指数行情 / 龙虎榜 / 热点题材 / 行业排名 / 涨停股 / 资金流向 / 北向资金 / 融资融券 / 大宗交易 / 股东户数 / 分红送转 / 解禁日历 / 财报速递 / 盈利预测 | 一个页面看完今天市场发生了什么 |
| **K 线图表分析** | 多周期 K 线 + 11 项技术指标叠加 + 筹码分布 + 交互缩放平移 | 比同花顺轻，比 Excel 强 |
| **自选股管理** | 增删改查 / 批量操作 / 排序 / 价格提醒 | 你的私人股票池 |
| **多平台代码转换** | 聚宽 ↔ PTrade ↔ QMT ↔ Backtrader ↔ QuantConnect | 一键穿越五个平台 |
| **Qlib 回测引擎** | 因子配置 / 模型训练 / 批量回测 / 绩效报告 / 分钟级策略 / 操作明细导出 | 微软的开源量化核弹 |

### 🤖 AI 量化模块

AI 量化模块引入大语言模型与深度学习技术，将 AI 能力融入策略生成、模型训练和走势预测环节，为量化交易提供智能化升级。

| 模块 | 功能 | 一句话说明 |
|:---|:---|:---|
| **AI 策略生成** | LLM 对话式生成策略 + 代码编辑器预览 | 跟 AI 说人话，它给你写策略 |
| **AI 模型训练** | 基于 Qlib 的多模型训练（LightGBM / CatBoost / XGBoost / MLP / LSTM / GRU / Transformer / TCN） | 116 个内置因子，一键训练 Alpha 模型 |
| **Kronos 预测** | K 线基础模型推理 / 未来走势预测 / 多模型切换 | 清华 + 微软联合出的 K 线大模型 |
| **模型仓库** | 已训练模型管理 / 预测 / 用户隔离存储 | 你的 AI 模型收藏夹 |

### 📊 技术指标全家桶

> MA · EMA · MACD · KDJ · RSI · BOLL · VOL · OBV · WR · DMI · CCI

所有指标在**前端实时计算**，切换指标零延迟，不额外请求后端。

---

## 功能截图

### 登录界面

安全认证入口，支持用户注册与登录，Session 持久化存储确保后端重启后保持登录状态。

<p align="center">
  <img src="docs/screenshots/login.jpg" alt="登录界面" width="800">
</p>

### 数据仪表盘

整合指数行情、龙虎榜、热点题材、行业排名、涨停股、资金流向、北向资金、融资融券、大宗交易、股东户数、分红送转、解禁日历、财报速递、盈利预测等多维市场数据，一个页面纵览全局。

<p align="center">
  <img src="docs/screenshots/dashboard.jpg" alt="数据仪表盘" width="800">
</p>

### 图表分析

接入仪表盘数据链接，支持前复权/后复权/不复权处理，11 项技术指标实时叠加，支持点击 K 线切换历史筹码分布，交互缩放平移体验流畅。

<p align="center">
  <img src="docs/screenshots/chart-analysis.jpg" alt="图表分析" width="800">
</p>

### AI 策略生成与代码转换

基于 AI 部署预设提示词实现策略生成与主流量化社区平台代码格式转换，支持聚宽、PTrade、QMT、Backtrader、QuantConnect 五大平台一键互转。

<p align="center">
  <img src="docs/screenshots/strategy.jpg" alt="策略生成与代码转换" width="800">
</p>

### 策略回测

支持 AI 模型和传统策略双类型回测，支持滑点、佣金、印花税等磨损参数调节，基于 Qlib 引擎提供完整的绩效分析报告。

<p align="center">
  <img src="docs/screenshots/backtest.jpg" alt="策略回测" width="800">
</p>

### AI 模型训练

基于 Qlib 开发的 AI 量化模型训练模块，内置模型均为微软亚洲金融研究院用 A 股数据预训练开发的，支持因子导入和多因子组合，涵盖 LightGBM、XGBoost、CatBoost、MLP、LSTM、GRU、Transformer、TCN 等主流模型。

<p align="center">
  <img src="docs/screenshots/model-training.jpg" alt="AI 模型训练" width="800">
</p>

### Kronos K 线预测

基于清华大学的 Kronos 模型开发的 K 线预测功能，支持多模型切换与参数调节，已训练好的模型出处权威但不保证稳定盈利。

<p align="center">
  <img src="docs/screenshots/kronos-prediction.jpg" alt="Kronos K线预测" width="800">
</p>

### 模型仓库

存放管理已训练模型，支持重命名、删除，或在回测中直接调用，每个账户限存两个模型。

<p align="center">
  <img src="docs/screenshots/model-repo.jpg" alt="模型仓库" width="800">
</p>

---

## 技术栈

```
前端层
  Vue 3 (Composition API)    框架
  TypeScript 5.5+            类型安全
  Element Plus 2.8+          UI 组件
  ECharts 5.5                图表渲染（K线 + 多 Grid 子图布局）
  Monaco Editor 0.50+        代码编辑器（VS Code 同款内核）
  Pinia 2.2+                 状态管理
  Axios 1.7+                 HTTP 客户端（Token 自动携带）

后端层
  FastAPI 0.115+             异步 Web 框架
  Uvicorn 0.30+              ASGI 服务器
  Pydantic 2.x               类型校验
  SQLite 3.x                 数据库（零运维）

AI / ML 层
  Kronos-small/base          K 线基础模型（清华 & 微软）
  Qlib 0.9.8                微软开源量化框架
  LightGBM 4.0              梯度提升模型
  PyTorch 2.1+ (CUDA 12.4)   深度学习运行时
  OpenAI 兼容 SDK            策略 LLM 生成
  LoRA / QLoRA              模型微调

数据层
  a-stock-data V3.1          7 层 28 端点行情数据
  mootdx 0.10+              通达信 TCP 行情
  eltdx                     通达信直连 1 分钟 K 线（最近 ~90 个交易日）
  腾讯财经 API               指数 K 线专用通道
  东财 / 同花顺 API          市场统计数据

基础设施
  Windows 11 (宿主机)       前端 + 后端 + 数据源
  WSL2 Debian (计算节点)    GPU 推理 + Qlib 回测
  CUDA Toolkit 12.x         GPU 计算
```

---

## 快速开始

> ⚠️ 这个项目依赖双系统架构（Windows + WSL2），部署前请确认你的环境满足要求。

### 环境要求

| 组件 | 最低要求 | 说明 |
|:---|:---|:---|
| Windows | 11 (23H2+) | 宿主机 |
| WSL2 | Debian (已安装) | GPU 计算节点 |
| Node.js | >= 18.0 (推荐 20 LTS) | 前端运行时 |
| Python | 3.11+ | 后端运行时 |
| GPU | NVIDIA RTX 2060+ / 8GB+ VRAM | Kronos 推理（CPU 也能跑但非常慢） |
| CUDA | 12.x (WSL2 内) | GPU 加速 |

### 1. 克隆项目

```bash
git clone https://github.com/WilliamGeek/WissenQuant.git
cd WissenQuant
```

### 2. 安装 Windows 环境

```powershell
# 后端 Python 依赖
cd backend
pip install -r requirements.txt

# 前端 Node.js 依赖
cd ../frontend
npm install
```

### 3. 配置 WSL2 GPU 环境

```bash
# 进入 WSL2
wsl

# 安装 Kronos 依赖
cd ~/Projects/kronos
pip install -r requirements.txt
pip install fastapi uvicorn

# 下载 Kronos 模型（二选一）
# 方式一：从 GitHub Release 下载预打包模型
# 方式二：从 HuggingFace 下载
huggingface-cli download NeoQuasar/Kronos-small --local-dir ~/Projects/wissenquant/models/kronos-small
huggingface-cli download NeoQuasar/Kronos-Tokenizer-base --local-dir ~/Projects/wissenquant/models/kronos-tokenizer-base
```

### 4. 配置环境变量

```bash
# 复制配置模板
cp backend/.env.example backend/.env
# 编辑 backend/.env，填入你的 AI API Key
```

### 5. 启动！

```bash
# 终端 1：启动后端
cd backend
uvicorn main:app --host 127.0.0.1 --port 8000 --reload

# 终端 2：启动前端
cd frontend
npm run dev

# 终端 3：启动 Kronos 预测服务
start_kronos.bat
```

**访问地址：**
- 前端界面：`http://localhost:5173`
- 后端 API 文档：`http://localhost:8000/docs`
- Kronos 健康检查：`http://localhost:8101/health`

### 或者：用一键安装脚本

如果你拿到了完整的打包包（含模型文件）：

```powershell
# Windows 环境
.\install_windows.ps1

# WSL2 环境
wsl bash install_wsl.sh
```

---

## 项目结构

```
WissenQuant/
│
├── backend/                    # 🐍 FastAPI 后端
│   ├── app/
│   │   ├── api/                # API 路由层 (15 个模块)
│   │   │   ├── auth.py         #   用户认证 (注册/登录/登出)
│   │   │   ├── auth_deps.py    #   认证依赖 (Session管理/权限控制)
│   │   │   ├── market_data.py  #   市场数据 (指数/龙虎榜/资金流)
│   │   │   ├── strategy.py     #   AI 策略生成
│   │   │   ├── converter.py    #   多平台代码转换
│   │   │   ├── backtest.py     #   Qlib 回测
│   │   │   ├── kronos.py       #   Kronos 预测
│   │   │   ├── watchlist.py    #   自选股管理
│   │   │   ├── stock.py        #   股票 K 线/行情/筹码分布
│   │   │   ├── indicator.py    #   技术指标
│   │   │   ├── model_repo.py   #   模型仓库
│   │   │   ├── data_quality.py #   数据质量监控
│   │   │   ├── enhanced_factors.py # 增强因子
│   │   │   └── router.py       #   路由汇总注册
│   │   ├── bridge/             # 桥接层 (外部资源封装)
│   │   │   ├── stock_data_adapter.py   # a-stock-data 数据源（真实数据优先，拒绝模拟）
│   │   │   ├── eltdx_adapter.py        # eltdx 通达信直连 1 分钟 K 线
│   │   │   ├── qlib_adapter.py         # Qlib 框架桥接（两阶段回测 + 分钟级策略）
│   │   │   └── data_pipeline_adapter.py
│   │   ├── services/           # 业务逻辑层
│   │   ├── db/                 # 数据库 (user_db / model_db)
│   │   ├── middleware/         # 中间件 (性能监控)
│   │   ── utils/              # 工具 (LRU+TTL 缓存 / 安全)
│   ├── data/                   # SQLite 数据库文件
│   ── tests/                  # 测试用例
│
├── frontend/                   # 🎨 Vue 3 前端
│   └── src/
│       ├── api/                # HTTP 请求层 (Token 自动携带)
│       ├── router/             # 路由配置 (含登录守卫)
│       ├── store/              # Pinia 状态管理 (6 个 Store)
│       ├── components/         # 公共组件 (图表 / 编辑器 / 通用)
│       ├── views/              # 页面视图
│       │   ├── dashboard/      #   仪表盘 (14 个子面板)
│       │   ├── chart-analysis/ #   K 线图表分析 + 筹码分布
│       │   ├── strategy-generator/  # AI 策略生成 + 代码转换
│       │   ├── backtest/       #   回测
│       │   ├── kronos-prediction/   # Kronos 预测
│       │   ├── model-repo/     #   模型仓库
│       │   ├── watchlist/      #   自选股
│       │   └── auth/           #   登录 / 注册
│       ├── types/              # TypeScript 类型定义
│       └── utils/              # 工具函数
│
├── qlib_service/               # 🔧 WSL2 Qlib 计算服务
├── scripts/                    #  辅助 / 运维脚本
├── config/                     # ⚙️ 配置文件
├── data/                       # 💾 本地数据存储
│   ├── cache/                  #   缓存
│   ├── strategies/             #   策略文件
│   └── models/                 #   模型文件
├── docs/                       # 📖 项目文档
│   └── screenshots/            #   功能截图
└── package/                    # 📦 打包产物 (安装脚本等)
```

---

## 设计亮点

### 🧠 桥接层 (Bridge Pattern)

所有外部依赖通过桥接层统一封装，业务层不直接依赖外部框架。想换个数据源？只改 `stock_data_adapter.py` 一个文件就行。

### 📉 二级降级（真实数据优先）

```
正常模式：外部 API → 真实数据
   ↓ 失败
降级模式：LRU 缓存 → 近实时数据
   ↓ 缓存未命中
返回空：明确报错，拒绝伪造数据
```

数据源挂了就明确告诉用户"获取失败"，绝不返回随机生成的模拟数据误导决策。

### 🔄 两阶段回测架构（日K选股 + 分时交易）

全 A 选股回测采用两阶段流程，兼顾选股覆盖面与分钟级交易精度：

```
阶段 1：日K选股
  全A列表 → 批量拉取日K → 动量/因子排序 → 截取 top_n

阶段 2：分时交易
  对选出的股票 → eltdx 拉取 1 分钟 K 线 → 执行策略代码 → T+1 撮合
```

解决了"全量分时数据拉取超时"与"分钟级策略无法在全A模式运行"的矛盾。

### 🎯 前端算指标，不请求后端

11 项技术指标在用户浏览器里实时计算。1000 条 K 线数据，全部指标算完不到 5ms。切换指标零延迟、零网络开销。

### 🔒 用户数据隔离

每个用户的数据完全隔离——自选股、策略历史、模型仓库、回测记录全部按 `user_id` 分表存储。超量自动清理，防止滥用。

###  安全加固

- **Session 持久化**：用户会话文件持久化存储（7 天有效期），后端重启后保持登录状态
- **文件权限控制**：Session 文件权限设为 0600，仅所有者可读写
- **并发安全**：跨平台文件锁机制防止并发写入冲突
- **认证保护**：敏感接口（如缓存清除）需认证后访问
- **异常隔离**：内部错误信息不暴露给前端，统一返回友好提示

### ⚡ 性能优化

- **筹码分布缓存**：计算结果 LRU 缓存（5 分钟 TTL，100 条上限），相同参数请求直接返回
- **请求超时优化**：Axios 超时时间调整为 120 秒，适配慢接口场景
- **依赖清理**：消除冗余依赖声明，确保环境一致性

---

## 开发记录

> 以下为 v1.1 发布后的迭代开发记录，按时间倒序排列。

### 📅 2026-07-09 · 分钟级回测架构重构 + 数据层净化

**背景**：原有回测引擎仅支持日K级别，用户提供的分钟级动量选股策略无法触发交易；全A模式下拉取全量分时数据导致超时；数据获取失败时返回随机模拟数据，误导决策。

**改动清单**：

#### 1. 两阶段回测架构（日K选股 + 分时交易）

全A选股回测改为两阶段流程：
- **阶段1**：用日K数据对全A股票池进行动量/因子排序，截取 top_n
- **阶段2**：仅对选出的股票通过 eltdx 拉取 1 分钟 K 线，执行策略代码

解决了 `5528只股票 × 3.5年 × 240条/天 ≈ 4200万条` 分时数据无法在 300 秒内拉取完成的超时问题。

涉及文件：`backend/app/bridge/qlib_adapter.py`（`_run_backtest_all_a`、`_backtest_minute_level`、`_backtest_daily_level`）

#### 2. eltdx 分钟数据接入

新增 `eltdx_adapter.py`，通过 `TdxClient.from_hosts()` 建立通达信直连：
- 使用 `client.bars.all()` 拉取全量 1 分钟 K 线，按日期范围过滤
- TDX 服务器仅保留最近约 90 个交易日的分钟数据，超出范围自动降级到可用范围
- 修复 `_init_failed` 标记导致客户端初始化失败后永久失效的问题

涉及文件：`backend/app/bridge/eltdx_adapter.py`

#### 3. 分钟级策略自动检测

引擎通过关键词识别（`.hour`/`.minute`/`curr_h`/`curr_m` 等）自动判断策略是否需要分钟级数据，无需用户手动指定数据源。检测到分钟级策略后，选股日K范围自动对齐到最近 150 天（约 90 个交易日），确保选股和交易在同一时间段。

涉及文件：`backend/app/bridge/qlib_adapter.py`（`_detect_minute_strategy`）

#### 4. 策略代码执行环境修复

- **exec 作用域问题**：`exec(strategy_code, {}, local_ns)` 使用分离的 globals/locals 字典，导致 Python 3 列表推导式无法访问局部变量。改为 `exec(strategy_code, local_ns, local_ns)` 统一命名空间。
- **prev_close_map 变量**：引擎在 `_generate_signals()` 中主动提供前一日收盘价映射，策略代码无需自行用 `df['close'].shift(1)` 计算。
- **T+1 规则适配**：从基于索引判断改为基于日期对象判断，支持分钟级数据下的跨日卖出限制。

涉及文件：`backend/app/bridge/qlib_adapter.py`（`_generate_signals`、`_select_stocks_by_code`、`_simulate_trading`）

#### 5. 移除模拟数据降级逻辑

**设计决策**：数据获取失败时返回随机生成的模拟数据，会让用户误以为回测结果真实可信，这在金融场景下是不可接受的。

- 删除 `stock_data_adapter.py` 中的 `_mock_kline`、`get_realtime_quote_mock`、`_mock_northbound_flow` 三个模拟数据生成方法
- 所有数据获取失败路径改为返回空列表 `[]`，让上层模块明确提示"数据获取失败"
- 降级链从"三级降级（含模拟数据）"改为"二级降级（真实数据 + 缓存）"

涉及文件：`backend/app/bridge/stock_data_adapter.py`

#### 6. 策略生成模块提示词约束

在 `ai_service.py` 的系统提示词中补充回测工作流说明：
- 明确两阶段架构（日K选股 → 分时交易），LLM 无需编写选股代码
- 约束分钟级策略代码使用引擎提供的 `prev_close_map` 变量
- 强调 eltdx 数据范围限制（仅最近 90 天），避免生成假设有很长历史的策略

涉及文件：`backend/app/services/ai_service.py`

#### 7. 操作明细表格（CSV 格式）

回测结果新增操作明细表，参考券商交易记录格式：
- 字段：交易时间、股票代码、股票名称、操作（买/卖）、开/平、成交价格、成交数量、成交金额、市场（沪/深）
- 支持一键导出 CSV 文件
- 后端 `_simulate_trading()` 扩展 `stock_code`/`stock_name`/`trans_amount`/`buy_sell`/`market`/`op` 等字段

涉及文件：
- 后端：`backend/app/bridge/qlib_adapter.py`
- 前端：`frontend/src/views/backtest/components/OperationTable.vue`（新增）、`frontend/src/views/backtest/components/BacktestResult.vue`、`frontend/src/types/backtest.ts`

---


## 注意事项 & 免责声明

### ⚠️ 使用须知

1. **本项目仅供学习交流使用**，不构成任何投资建议。股市有风险，投资需谨慎。任何基于本工具做出的交易决策，风险由使用者自行承担。
2. **数据准确性不作保证**。项目使用的行情数据来源于第三方免费 API，可能因接口变动或网络原因导致延迟、缺失或误差。
3. **Kronos 模型预测结果仅供参考**。AI 模型的预测具有不确定性，历史表现不代表未来收益。
4. **AI 生成的策略代码需人工审核**后方可用于实盘。LLM 幻觉是真实存在的问题，未经审核的策略可能存在逻辑错误或风险敞口过大。
5. **请勿用于非法用途**。包括但不限于操纵市场、内幕交易、洗钱等违法行为。

### 📜 许可证

本项目代码采用 [MIT License](LICENSE) 开源，你可以自由使用、修改和分发。

项目中引用的 Kronos 模型权重文件版权归原作者（清华大学 & 微软）所有，请遵循其原始许可协议使用。

### 🔗 致谢

- [Qlib](https://github.com/microsoft/qlib) — 微软开源的量化 AI 框架
- [Kronos](https://github.com/shiyu-coder/Kronos) — 清华 & 微软联合开发的 K 线基础模型
- [a-stock-data](https://github.com/) — 量化全栈数据工具包
- [mootdx](https://github.com/) — 通达信 TCP 行情接口
- [Element Plus](https://element-plus.org/) — Vue 3 组件库
- [ECharts](https://echarts.apache.org/) — 数据可视化图表库

---

## 最后

这个项目是我半年量化折腾之路的结晶——从最开始手动算 MA 线的新手，到能搭出一套前后端分离 + GPU 推理的完整系统，踩了无数坑，也学到了很多东西。

如果你也是量化路上的同路人，希望这个项目能帮你少走一点弯路。当然，如果 README 让你觉得"这项目挺有意思"，别忘了——

<p align="center">
  <b>⭐ 点个 Star，激励主包继续肝新功能！⭐</b>
</p>

<p align="center">
  <sub>Star 越多，Kronos-base 越早安排上 😎</sub>
</p>
