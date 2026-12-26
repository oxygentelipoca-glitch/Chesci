# ChemFinder · 化学合成路线分析工作台

**同一种产物有几条合成路线，哪一条适合现有的实验室？** ChemFinder 从 SciFinder 导出文件和期刊论文中整理反应记录，按设备、物料和收率要求比较候选路线，还能沿共同中间体把两篇论文中的反应接起来。每一段都保留文献来源，便于回到原文核对。

[下载 1.0.0 发布包](https://github.com/oxygentelipoca-glitch/Chesci/releases/download/v1.0.0/ChemFinder-1.0.0.zip) · [版本说明](https://github.com/oxygentelipoca-glitch/Chesci/releases/tag/v1.0.0) · [技术报告 PDF](docs/competition/nationals/ChemFinder-国赛技术报告.pdf) · [在线阅读](docs/competition/技术报告.md) · [6 分 30 秒操作台本](docs/competition/nationals/分镜与操作台本.md)

![ChemFinder 多步合成页面：左侧比较六种候选，右侧展开所选路线的结构、收率和各段依据](docs/competition/images/multistep.png)

## 从一条反应到两篇论文

本次复测使用团队已校对的文献记录，**发布包从空库启动**，下表不是预置数据。

| 研究问题 | 在工作台怎么做 | 本次复测结果 |
| --- | --- | --- |
| 收率最高的路线是否适合现有设备？ | 检索苯甲醛 → 肉桂酸，设置最高 80 °C、最低收率 90%，打开并排比较 | 三条记录中，30 °C、92% 的记录同时满足两项条件；93% 的记录需要 162 °C |
| 如果原料换成苯甲醇呢？ | 选择「多步合成」，按目标产物反向检索已有记录 | 找到六种记录组合，均以苯甲醛为中间体 |
| 两篇论文中的前后段能否衔接？ | 选择「跨论文拼接 → 按实验室条件自动拼接」，将上限从 80 °C 改为 95 °C | 两个来源明确的组合中，匹配数由 1 变为 2；可展开被排除的原因并导出报告 |

多步检索依据完整名称串联已有记录。估算总收率由分段记录连乘得到，不是整条路线的实测收率。详见[数据来源和计算方法](docs/competition/技术报告.md)。

## 运行

### 方式一：下载发布包

准备 **Python 3.12 和 uv**。下载上方的 `ChemFinder-1.0.0.zip`，解压后在含 `serve_release.py` 的目录执行：

```sh
uv sync --locked --no-install-project --python 3.12
uv run --no-sync python serve_release.py
```

macOS 也可以双击「启动 ChemFinder.command」。浏览器打开 [http://127.0.0.1:18850/](http://127.0.0.1:18850/)，**注册自己的账号，再登录**。首次安装依赖需要联网。按 Ctrl+C 停止服务。

### 方式二：从源码构建

GitHub 自动生成的 Source code 压缩包与 Git 仓库均不含 `frontend/dist`。除 Python 和 uv 外，需要 Node.js 22.12+ 与 npm。

```sh
git clone --branch v1.0.0 --depth 1 https://github.com/oxygentelipoca-glitch/Chesci.git
cd Chesci
npm --prefix frontend ci
npm --prefix frontend run build
uv sync --locked --no-install-project --python 3.12
uv run --no-sync python serve_release.py
```

## 第一次导入

1. 在工作台选择「导入 PDF」，选择 SciFinder 导出文件或期刊论文。
2. **首次提取**：在启动服务前设置环境变量 `DEEPSEEK_API_KEY`，点击「提取并预览」。PDF 文本会发给配置的模型服务。**已有校对稿**：同时选择原始 PDF 与此前保存的 JSON，程序在本地核对文件指纹和页数，不调用模型。
3. 核对反应物、产物、温度、收率和来源。需要复用时，先点「保存校对稿」，再点「确认校对并导入数据库」。仅上传 PDF 不会写入反应库。
4. 选定目标产物，填写起始原料。直接反应支持条件比较、分项评分和实验草案；多步模式支持 2–5 段检索。跨论文拼接需要两个来源可区分且能衔接的记录集。
5. 在「实验室管理」维护设备和库存；结构绘图可导出 SVG；知识图谱与文献检索可查看关联反应、论文题名和 DOI。

| 实验室条件匹配 | 从产物回查文献 |
| --- | --- |
| ![选择两篇论文、查看中间体和匹配统计](docs/competition/images/splice.png) | ![按产物查找论文题名、作者、期刊和 DOI](docs/competition/images/literature.png) |

## 架构与数据

```text
Vue 3 / Vue Router / ECharts
       │ 同源 HTTP
serve_release.py → FastAPI / Pydantic
       ├─ 账号、检索历史、个人实验室档案 → accounts.db
       ├─ PDF 分页 → 模型提取或本地恢复 → 人工确认 → library.db
       └─ 共享反应库 → 条件核对、评分、路径搜索 → 方案及路线报告
```

| 文件或目录 | 职责 |
| --- | --- |
| [serve_release.py](serve_release.py) | 加载生产前端，初始化本机数据目录，启动服务 |
| [frontend/src](frontend/src) | 登录、研究工作台、路线比较、绘图、图谱与检索 |
| [app/routers](app/routers) · [app/laboratory.py](app/laboratory.py) | 认证、导入、分析、实验室档案与版本校验 |
| [app/chemistry](app/chemistry) · [app/services](app/services) | 引文定位、条件判断、评分、反向检索和跨论文拼接 |
| [tests](tests) · [scripts/check_release.py](scripts/check_release.py) | 单元测试与临时空库验收 |

发布版只监听本机。默认数据目录 `local-data/` 下，实验室档案按账号区分，反应库由同一实例的用户共享。升级前停服，整体备份该目录；不要将本地数据库、会话密钥、校对稿或模型密钥提交到 Git。

| 环境变量 | 用途 |
| --- | --- |
| `CHEMFINDER_PORT`、`CHEMFINDER_DATA_DIR` | 改变端口或指定持久数据目录，默认端口 18850 |
| `DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`、`LLM_MODEL` | 在线提取与生成；未配置密钥时可复用校对稿、检索本地库、评分、拼接并生成基于记录的草案 |
| `JWT_SECRET` | 可选。未指定时，发布启动器在本地生成并保存会话签名密钥 |

## 复测与资料

构建前端后，在项目根目录执行：

```sh
uv run --no-sync python -m unittest discover -s tests
uv run --no-sync python scripts/check_release.py
```

1.0.0 发布复测：33 项单元测试通过；独立空库完成注册、登录、鉴权和数据源校验。浏览器复测覆盖 PDF 校对入库、条件比较、多步检索、跨论文拼接、档案保存及导出。验收使用本地校对稿，未重新调用外部模型。

[技术报告](docs/competition/技术报告.md) · [操作台本 PDF](docs/competition/nationals/ChemFinder-演示台本.pdf) · [中文字幕](docs/competition/nationals/中文字幕.srt) · [交付清单](docs/competition/提交清单.md)

## 团队

兰州交通大学 · **ChemFinder** · 团队编号 **44590** · AI WEB 网页开发挑战赛

| 成员 | 分工 |
| --- | --- |
| 甘祖德 | 反应数据模型、后端接口与实验室条件评分 |
| 陈俊宏 | PDF 提取、检索增强与论文证据核对 |
| 张意博 | 前端路线比较、图谱交互与流程验证 |

本项目基于团队自有原型迭代。公开包不包含 SciFinder 原始文件、录制账户或实验室数据库。
