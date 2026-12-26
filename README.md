# ChemFinder 1.0.0 ｜ 化学合成路线分析工作台

兰州交通大学 · ChemFinder 团队 44590 ｜ 甘祖德、陈俊宏、张意博

本地单机发布版。用自己的文献建立反应库，按实验室条件比较路线，再从有来源的反应记录中查找连续路径。

## 启动

安装 Python 3.12 和 uv。发布压缩包已包含生产前端，解压后在项目目录执行：

```sh
uv sync --locked --no-install-project --python 3.12
uv run --no-sync python serve_release.py
```

在浏览器访问 http://127.0.0.1:18850/ 。macOS 也可以运行同目录的「启动 ChemFinder.command」。按 Ctrl+C 停止。只有从源码仓库取得、没有 frontend/dist 时，才需要先安装 Node.js 22.12+，执行 `npm --prefix frontend ci` 和 `npm --prefix frontend run build`。

## 第一次使用

1. 选择「注册」，输入用户名和至少 8 位密码。注册成功后，使用刚创建的账号登录。首次运行的反应库为空。
2. 在工作台点击「导入 PDF」，选择 SciFinder 导出文件或期刊论文。有两种处理方式：
   - **首次提取**：先在启动服务的环境中设置 `DEEPSEEK_API_KEY`。点击「提取并预览」后，PDF 文本会发往配置的模型服务。可选配置为 `DEEPSEEK_BASE_URL` 和 `LLM_MODEL`。
   - **复用记录**：选择原 PDF，勾选「使用已有校对稿」，选择之前在预览页用「保存校对稿」导出的 JSON。程序在本机核对 PDF 的 SHA-256 和页数，读取校对稿，不调用外部模型。
3. 核对反应物、产物、收率、温度与文献来源。需要保留备份时先点「保存校对稿」，再点「确认校对并导入数据库」。
4. 填入目标产物和起始原料，展开「实验室条件筛选」，输入温度、最低收率等要求。比较候选记录，查看分项评分，导出实验方案草案。
5. 「多步合成」按中间体名称串联 2–5 段；「跨论文拼接」可手选两篇文献，也可结合实验室条件自动筛选。每段可以单独查阅来源。组合总收率是已有记录的连乘估计，与全程实测收率不同。
6. 「实验室管理」保存设备和物料档案；「结构绘图」支持编辑分子与导出 SVG；「知识图谱」查看关联；「文献检索」可从目标产物追溯论文。

## 数据与运行范围

- 服务仅监听本机回环地址，前后端同源。设置 `CHEMFINDER_PORT` 可更改端口。
- 默认数据目录是项目下的 local-data，可通过 `CHEMFINDER_DATA_DIR` 改到项目外。账号与实验室档案保存在 accounts.db，反应库 library.db 由同一实例下的账号共享。会话签名密钥在首次启动生成。停止服务后整体备份数据目录；升级时指向同一目录即可。分发源码时不要包含本机数据目录或密钥。
- 本地检索、筛选、拼接、校对稿恢复和结构绘图不需要模型密钥。未配置密钥时可以使用基于记录的草案，在线文献检索另需联网。
- 技术栈：Vue 3、Vite、ECharts、FastAPI、SQLModel、SQLite、pdfplumber。
- 回归检查：`uv run --no-sync python -m unittest discover -s tests`，然后执行 `uv run --no-sync python scripts/check_release.py`。后者使用临时库，不改已有账号或记录。
