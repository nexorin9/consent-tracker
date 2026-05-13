# 知情同意书流转追踪系统

用 OCR + 状态机追踪纸质知情同意书流转节点，护士拍照上传即追踪，患者/护士均可查看签署状态，减少漏签风险和反复催促的沟通成本。

## 功能特性

- **状态机流转追踪**：PENDING（待签署）→ NURSE_RECEIVED（护士已收）→ PATIENT_SIGNED（患者已签）→ ARCHIVED（归档完成）
- **OCR 智能识别**：拍照上传知情同意书，自动提取患者姓名、日期、签字状态
- **多端支持**：
  - Web 仪表盘：概览统计、列表筛选、详情时间线
  - CLI 工具：快速查询、批量操作
  - RESTful API：便于集成
- **逾期提醒**：滞留状态标红预警
- **操作日志**：完整记录每次状态变更

## 技术栈

- **后端**：FastAPI + Python
- **OCR**：Tesseract + pytesseract
- **前端**：HTML/CSS/JS（无框架依赖）
- **数据**：JSON 文件持久化

## 目录结构

```
consent-tracker/
├── src/                 # 源代码
│   ├── api/            # API 路由
│   ├── models.py       # 数据模型
│   ├── repository.py   # 数据存储
│   ├── service.py      # 业务逻辑
│   ├── ocr_processor.py # OCR 处理
│   └── main.py         # FastAPI 入口
├── static/             # Web 前端
│   ├── index.html      # 仪表盘
│   ├── detail.html     # 详情页
│   ├── stats.html      # 统计页
│   ├── css/style.css
│   └── js/
├── data/               # 数据目录
├── logs/               # 日志目录
├── cli.py              # CLI 工具入口
├── requirements.txt    # Python 依赖
└── README.md
```

## 本地运行

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 Tesseract OCR

确保系统已安装 Tesseract OCR（Windows 需额外配置路径，见 `.env.example`）。

### 3. 启动服务

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

访问 http://localhost:8000/static/index.html

### 5. 快速开始

```bash
# 1. 创建一条新记录
python cli.py create --patient "张三" --form-type "SURGERY"

# 2. 查看列表
python cli.py list

# 3. 推进状态（护士收到）
python cli.py next <record_id>

# 4. OCR 识别图片
python cli.py ocr --image data/test_samples/consent_surgery.jpg
```

### 6. 使用 CLI

```bash
# 查看帮助
python cli.py --help

# 创建新记录
python cli.py create --patient "张三" --form-type "SURGERY"

# 查看列表
python cli.py list

# 推进状态
python cli.py next <record_id>

# OCR 识别
python cli.py ocr --image path/to/image.jpg
```

## 操作人白名单（可选）

系统支持操作人白名单验证，防止未授权操作。通过环境变量配置：

```bash
# 在 .env 文件中设置（逗号分隔）
OPERATOR_WHITELIST=护士A,护士B,医生C
```

- 白名单为空时，不限制操作人
- 不在白名单中的操作人会被记录审计日志，但仍然允许操作（审计用）
- CLI 和 API 都支持通过 `X-Operator-ID` Header 或 `--operator` 参数指定操作人

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/health | 健康检查 |
| POST | /api/consents | 创建记录 |
| GET | /api/consents | 列表查询 |
| GET | /api/consents/{id} | 详情查询 |
| POST | /api/consents/{id}/receive | 护士确认收到 |
| POST | /api/consents/{id}/sign | 患者签字 |
| POST | /api/consents/{id}/archive | 归档 |
| POST | /api/consents/{id}/upload | 图片上传OCR |
| GET | /api/consents/{id}/history | 变更历史 |

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
