# ChemFinder — 化学合成路线智能分析系统

ChemFinder 面向高校化学实验课和课题组。输入起始原料、目标产物及设备上限，用户可以比较已记录的合成路线，按原文页码复核证据，并把所选路线导出为可编辑的实验方案草案。

## 参赛团队

**ChemFinder** · 团队编号 **44590** · **兰州交通大学**

| 成员 | 项目分工 |
|---|---|
| 甘祖德 | 反应数据模型、后端接口与实验室条件评分 |
| 陈俊宏 | PDF 提取、检索增强与论文证据核对 |
| 张意博 | 前端路线比较、图谱交互与演示验证 |

## 国赛材料

[技术报告（PDF，10 页）](docs/competition/nationals/ChemFinder-国赛技术报告.pdf) · [演示台本（PDF）](docs/competition/nationals/ChemFinder-演示台本.pdf) · [分镜与操作说明](docs/competition/nationals/分镜与操作台本.md) · [中文字幕（SRT）](docs/competition/nationals/中文字幕.srt)

演示对应 [代码版本 27a9a60](https://github.com/oxygentelipoca-glitch/Chesci/tree/27a9a601568c36715dcf1ed3b5a97249ad09d8f7)。前半段核对公开论文与教学记录；04:33 起切换到独立模拟数据，演示跨论文拼接。模拟结果不代表真实实验验证。

早期比赛资料：[技术报告 PDF](docs/competition/技术报告.pdf) · [可编辑稿](docs/competition/技术报告.md)

## 快速体验：为什么只保留一条路线？

启动服务并登录，在首页点「试用自动拼接」。示例使用 4 份模拟来源，不需要上传论文、配置模型或填写个人库存。

1. 默认最高温度为 60 °C。查看 4 条组合中匹配的 1 条，展开排除原因：2 条冲突，1 条证据不足。
2. 把最高温度改为 95 °C，点击「自动匹配并拼接」，匹配增至 3 条。切换候选，查看拼接点和各段出处。缺少温度证据的组合仍不通过。
3. 导出路线报告，核对筛选统计及所选路线。换用自己的数据时，先保存实验室档案，再点首页「实验室自动拼接」。若其他页面已更新档案，刷新并重新匹配后才能导出。

AI 辅助从文献提取记录，用户校对后入库；跨论文连接与条件筛选按明确规则执行。匹配表示满足已设置且有记录的条件，不是对实验可行性的证明。

## 核心能力与技术架构

| 用户操作 | 主要实现 |
|---|---|
| 导入和校对反应 | FastAPI、pdfplumber、Pydantic 与 DeepSeek 兼容接口，支持 SciFinder 导出及文本型期刊论文 |
| 按实验室条件比较 | SQLModel 查询反应、条件和文献，先按满足的约束数排序，再按收率、步骤、温度和试剂风险加权排序 |
| 回查论文与资料 | 路线卡保留来源页和引文。文档问答使用 Chroma、BGE 与 BM25 融合检索，可启用重排 |
| 绘制结构、浏览图谱 | Vue 3、Vue Router、Vite、ECharts；结构草图支持 SMILES 和 SVG 导出 |
| 生成草案 | 将所选路线、用户阈值及文献来源传给模型，支持编辑和 Markdown 导出，本地演示可离线整理记录 |

本地评审使用 SQLite 用户库和化学库。知识图谱可从反应库构建，另提供可选 Neo4j 同步。后端依赖见 [pyproject.toml](pyproject.toml) 和 [uv.lock](uv.lock)，前端依赖见 [package.json](frontend/package.json) 和 [package-lock.json](frontend/package-lock.json)，配置项见 [.env.example](.env.example)。

## 快速开始

### 本地比赛演示（无需模型密钥）

准备 Python 3.12、uv、Node.js 22.12+ 和 npm。首次安装依赖需要联网；下面的路线演示使用 SQLite，不需要 Docker、Neo4j、嵌入模型或 SciFinder 账号。在仓库根目录执行：

```bash
uv sync --locked --no-install-project --python 3.12
.venv/bin/python scripts/seed_chemistry.py
export DATABASE_URL="sqlite:///$PWD/.chemroute-demo/demo-users.db"
export CHEMISTRY_DB_URL="sqlite:///$PWD/.chemroute-demo/demo-reactions.db"
export DEEPSEEK_API_KEY=""  # 即使本地 .env 有密钥，本次路线演示也使用离线模式
.venv/bin/python -m uvicorn app.main:app --port 8000
```

第二个终端从仓库根目录启动前端：

```bash
cd frontend
npm ci
npm run dev
```

打开 Vite 输出的本地地址（默认 http://localhost:5173）。用演示账号 `demo` 和密码 `demo123` 登录，点击「打开演示案例」即可填入苯甲醛和肉桂酸。也可以自行注册。如果 8000 端口已占用，可把后端命令改为 `--port 18000`，并在前端终端执行 `CHEMFINDER_BACKEND_URL=http://127.0.0.1:18000 npm run dev`。

1. 输入目标 **肉桂酸**、起始原料 **苯甲醛**、最高温度 **80 °C**，开始分析。
2. 展开「并排比较两条路线」。模拟来源卡 A 的记录是 **65 °C / 72%**，满足温度约束；B 是 **110 °C / 90%**，即使收率更高也不满足。把上限改为 **45 °C** 再分析，两条都不应显示为完全匹配。
3. 在比较表的下拉框选取带论文链接的路线。作者在第 227 页记录了回流 5 小时，80 °C 上限应显示“证据不足”。点开收率链接可核对第 228 页表 1 的化合物 1，收率为 85.3 ± 2.9%。最低收率筛选按报告值加减 2.9 个百分点核对，阈值落在区间内部时显示“证据不足”。[原文表 1](https://journal.ugm.ac.id/ijc/article/download/21626/14331#page=3)
4. 在比较表里选一条路线生成草案，核对温度、来源和筛选上限，再编辑并导出 Markdown。无密钥时，正文只整理已有记录；配置模型后才生成 AI 草案。SciFinder PDF 提取也需要模型密钥，文档问答另需本地嵌入模型。

路线规划默认勾选「精确匹配产物」。名称按完整产物名匹配，结构按已有 SMILES 字符串匹配，不做化学同义词转换。取消勾选可查原料和衍生物。系统先按产物与原料筛选，最多分析 30 条；输入有变化时须重新分析才能生成新草案。草案以选中记录的实际产物命名，修改后请先导出。

在「知识图谱」中点选节点，再点「查看关联反应」即可核对相应的记录。展开底部的表格可翻页，每页 20 条。关闭节点详情可切回全部记录。

赛前可在仓库根目录运行 `.venv/bin/python scripts/check_demo.py`。它会新建临时数据库，自动验证重复初始化、两组温度上限、离线草案、精确与相关检索、入库去重和图谱分页，不需要启动服务器。

### 多步合成

从「研究工作台 → 多步合成」或「路线规划 → 多步合成」进入。只填目标可反查可能的起点；指定起点后，只保留从该原料出发的连续路径。每段是一条反应记录，不代表实验操作步数。

- **当前反应库**：使用 `CHEMISTRY_DB_URL`，不会合并其他数据库。请先导入并校对能够衔接的 PDF。默认演示库只有三条直接记录，没有完整上游时不会捏造中间产物。
- **演示**：点「填入多步模拟案例」再点「查找多步路线」，或打开 `/route-planning?demo=multistep`。示例记录在内存里独立检索，不写入反应库。真实库中若含已知内置教学数据，界面和报告会注明。
- **查找规则**：按完整物质名反向查找 2–5 段（默认上限 3）。仅规范空白和 Unicode，区分大小写，不做同义词转换、结构等价推断或新反应预测。只沿一条物质主线连接，其他反应物单列待核对，不推断库存或汇聚路线。排除循环、重复使用同一记录、提前产生或依赖后续产物的路径。
- **排序与来源**：逐段核对温度、单段时间等；最低收率针对全路径的估算值。按冲突项少、证据缺失项少、段数少、估算收率下限高排序。总收率用区间连乘作参考，单段为多产物或缺少可解析收率时不估算。选中候选可导出 Markdown，含反应编号、条件和已有文献依据。**数据连通不代表实验可行**，需人工复核原文和中间体兼容性。
- **接口**：`POST /api/chemistry/multistep`，示例请求 `{"query":"肉桂酸","starting_material":"苯甲醇","max_hops":3,"max_temperature":80,"dataset":"example"}`。省略 `dataset` 查当前库。默认最多返回前 8 条，`top_n` 最大 20。每次最多扫描 10,000 条关联行、12,000 次搜索扩展和 600 条候选，达到上限返回 `truncated`。不调用外部模型。
- **回归**：`.venv/bin/python -m unittest discover -s tests` 及 `.venv/bin/python scripts/check_demo.py`，后者在临时库验证跨文件衔接与模拟隔离。

### 跨论文拼接

进入「路线规划 → 跨论文拼接」，或打开 `/route-planning?demo=splice` 试用独立的模拟案例。切回当前反应库后：

1. 分别导入两份论文 PDF，校对反应物、产物、来源和页码并确认入库。选择 **A 作为前段、B 作为后段**。展开「查看原文反应」可对照每条记录是否被采用。
2. 选起点、目标和总段数上限（2–5 段）。衔接点可以手选，也可自动比较。系统只接续 A 中已记录的产物与 B 中同名的原料；两篇各至少采用一条反应，只允许从 A 切到 B 一次，不能夹入第三篇。
3. 点击「拼接路线」，查看不同衔接点、分段条件与来源。条件改变后须重新拼接才可导出 Markdown。候选不会写回反应库，也不是任何一篇论文已验证的全程实验。

优先依 DOI 归并来源，无 DOI 时按文件摘要（旧数据退回文件名）区分。排除内置演示记录、缺少来源和有歧义的引用；同一文件已有 DOI 时不把缺 DOI 的反应当成另一篇论文。**文件不同不保证文献不同**。系统过滤常见局部编号（如化合物 1a），但无法识别所有别名和缩写。需人工核对原文、结构、构型、盐型、纯度和条件兼容性。

接口：用 `GET /api/chemistry/multistep/sources?dataset=library` 读取可选来源，使用其中的 `id` 在多步请求中增加 `splice`。例如向 `POST /api/chemistry/multistep` 提交 `{"dataset":"example","query":"产物乙","starting_material":"原料甲","max_hops":5,"splice":{"source_a":"demo:a","source_b":"demo:b","intermediate":"核心中间体"}}`。省略 `intermediate` 则在所选来源间自动比较；返回的 `junction.split_after` 是前段保留的反应数。普通多步请求不受影响。

### 按实验室条件自动拼接

在「路线规划 → 跨论文拼接 → 按实验室条件自动拼接」输入目标产物（起始原料可选），填写温度范围、最长单段时间、可用溶剂或催化剂等至少一项限制，点击「自动匹配并拼接」。不必先选两篇论文或衔接点。可另设最低估算总收率。访问 `/route-planning?mode=lab` 使用当前库，或访问 `/route-planning?demo=lab` 查看四份独立模拟来源。

- 只在已导入的可识别来源中沿同名物质反向查找，每条路径恰好切换一次论文。无起点时可能从任一上游原料开始，不代表库存中已有该原料。使用与多步检索相同的段数和搜索上限；触及上限时提示结果不完整。
- 所有已填要求都必须得到记录支持。留空不限，物料按完整名称区分大小写，以分号列出可用项，记录中的每项均须在清单内或明确记载未使用。未记录不等于未使用。温度区间须整体落在允许范围内。总收率按区间连乘，不作为实测值。
- 冲突或信息不足的组合只统计原因，不作为推荐或导出。先比较段数，再比较估算收率下限。每个候选单独标注来源、切换点和证据。匹配仅限已填字段，不能据此认定设备、压力、气氛、库存数量、操作要求或中间体兼容性满足实际实验要求。
- 调用 `POST /api/chemistry/multistep`，以 `lab` 对象启用自动模式，不能同时指定 `splice`。例：`{"dataset":"example","query":"产物乙","starting_material":"原料甲","max_hops":5,"max_temperature":60,"lab":{"min_temperature":20,"allowed_solvents":["水"]}}`。自动模式只返回通过的 `routes`，`screening` 给出已核对数量、冲突项和证据不足原因；不调用外部模型。

### 实验室管理

打开 `/laboratory`，登记当前账号的实验室名称、温度上下限、最长单段时间，以及设备、原料、试剂、溶剂、催化剂。每类可单独选择是否参与核对；第一次添加默认启用该类。填写数量和单位，再点「保存并规划路线」。自动拼接默认读取已保存的有效档案，输入目标即可查找；取消「使用已保存档案」可改用一次性手填条件。模拟示例不读取个人档案。

- 只有启用且数量大于零的项目可用。核对设备、试剂、溶剂或催化剂时，论文没有记录的项目记为证据不足；启用空清单时只能接受明确未使用的记录。请在 PDF 导入的「核对设备与物料」逐项校对，未说明留空，明确未使用才填“无”。旧数据无相应字段时不猜测。
- 启用原料核对时检查起始原料和各段的额外反应物，不要求前一段已提供的衔接物在库。按完整名称匹配，不能判断容量、规格、实际用量是否足够，也不扣减库存。核对结果不等同于实验可行性结论。
- 每个账号一份档案，保存到主数据库新增的 laboratory 表，不更改原反应表。共用演示账号也会共用档案，个人数据请使用独立账号。GET / PUT `/api/chemistry/laboratory` 读取与保存，POST `/api/chemistry/laboratory/plan` 按版本规划。多窗口写入或规划遇到版本过期（409）时请先刷新。档案筛选由本地服务完成，不把库存发给外部模型。

### Docker Compose 部署

```bash
docker compose up -d --build
# 首次部署后，向容器使用的化学库写入三条比赛演示记录
docker compose exec backend /app/.venv/bin/python scripts/seed_chemistry.py --configured-databases
```

### 访问地址

- 前端：`http://localhost:8080`
- 后端 API：`http://localhost:8000`
- API 文档：`http://localhost:8000/docs`
- Neo4j Browser：`http://localhost:7474`（用户名 neo4j，密码 chemroute_neo4j）

### 从 PDF 导入反应

在“合成路线规划”里选择文档类型。SciFinder 导出按 Scheme 提取。期刊论文按 PDF 页码提取作者报告的反应，预览中可对照条件、收率和原文短句。设置模型密钥后上传文本型 PDF，检查预览并修正名称或数值，再点击“确认校对并导入数据库”。首次入库后，从「本次导入的产物」选择一项，点击「填入目标产物」，补充原料和实验室条件再分析。保存后的路线卡和 Markdown 草案可按文件名和页码回查。扫描件需要先做 OCR。

也可以通过脚本提取并导入：

```bash
python scripts/extract_scifinder_llm.py path/to/scifinder-export.pdf --max-schemes 5 --import-db
```

导入写入 `CHEMISTRY_DB_URL` 指向的化学数据库，并按 PDF SHA-256 指纹跳过已导入的 Scheme。在线 PDF 提取目前最多选择 20 个 Scheme。

## 项目结构

```
Chesci/
├── app/                    # 后端主包
│   ├── main.py             # FastAPI 入口
│   ├── database.py         # 数据库连接（SQL + Neo4j）
│   ├── models.py           # 通用业务模型
│   ├── core/               # 认证、响应工具
│   ├── routers/            # API 路由
│   ├── services/           # 业务服务（RAG 等）
│   └── chemistry/          # 化学模块
│       ├── models.py       # 化合物/反应/文献 ORM
│       ├── parser.py       # 化学信息解析
│       ├── knowledge_graph.py  # 图谱操作
│       ├── retriever.py    # 文献检索
│       ├── scoring.py      # 路线评分
│       └── agent.py        # LLM Agent
├── utils/                  # 底层工具（BM25、文档加载、向量库）
├── frontend/               # Vue3 前端
├── scripts/                # 脚本
├── models/                 # 本地模型文件
├── documents/              # 内置文档资料
├── vector_db/              # Chroma 向量库
├── tests/                  # 测试
├── docker-compose.yml
└── pyproject.toml
```

## 演示数据来源

演示库包含两条模拟记录和一条公开论文记录。已有演示库重新运行种子脚本即可补入论文。论文数据来自 Rudyanto 与 Hartanti 于 2008 年在 *Indonesian Journal of Chemistry* 发表的研究。两处链接分别定位到实验段和收率表，导出的 Markdown 保留这两处定位。[论文 DOI](https://doi.org/10.22146/ijc.21626) · [论文记录](docs/published-cinnamic-acid.json)

[两条路线的原始示例](docs/demo-routes.json)由项目人工编写，温度、时间和收率仅用来验证检索与排序。两张模拟来源卡没有 DOI，不代表真实论文或实验依据。初始化脚本复用人工校对后的入库流程；重复执行同一版本不会新增记录。默认仅写入 `.chemroute-demo/` 下独立的用户库和反应库，不需要复制现有数据库或 PDF。

## 检索配置

| 环境变量 | 默认值 | 说明 |
|------|------|------|
| `RERANKER_MODEL` | `BAAI/bge-reranker-base` | 重排序模型路径 |
| `RAG_MAX_DENSE_DISTANCE` | `1.05` | 稠密检索距离阈值 |
| `RAG_MIN_BM25_SCORE` | `8.0` | BM25 分数阈值 |
| `NEO4J_URI` | `bolt://localhost:7687` | Neo4j 连接地址 |

## 比赛版本进度

- [x] 本地从空数据库初始化演示数据，注册并登录。
- [x] 按目标、起始原料和最高温度检索、比较路线，核对来源，编辑并导出 Markdown 草案。
- [x] 路线卡与并排比较显示每项实验室约束的满足、冲突或证据不足；卡片可展开综合评分权重和计分依据，导出草案保留原始记录与来源位置。
- [x] 用公开原文核对一条苯甲醛到肉桂酸的路线，关联实验条件和收率表的具体页码。
- [x] 通过在线模型从期刊论文 PDF 生成预览，确认入库后按起始原料、产物和温度检索，并验证同一文件重复确认。
- [x] 核对跨论文拼接案例的温度筛选结果、档案版本和导出内容。
- [x] 录制 5 分 28 秒演示，整理技术报告、分镜台本及中文字幕。
