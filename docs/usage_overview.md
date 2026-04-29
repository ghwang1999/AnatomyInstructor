# 使用方法总览

## 1. 运行方式

```bash
python main.py --help
```

本项目用于本地演示，默认在仓库根目录直接运行，不要求先执行 `pip install -e .`。

运行 CLI 或 WebUI 时，日志写入项目根目录 `logs/`：`run_{时间戳}.log`（流程）、`llm_trace_{时间戳}.log`（LLM 入出）；流程日志同时镜像到 stderr。级别默认 `INFO`，可用环境变量 `ANATOMY_INSTRUCTOR_LOG_LEVEL` 调整。详见 `modules_overview.md`「日志」。

## 2. 配置说明

默认读取根目录 `config.yaml`：

- `llm`：百炼兼容模式地址、API Key、文本模型。
- `models`：重排模型与向量模型名称。
- `paths`：案例根目录与其下各子路径（`case_file_name/corpus_subdir/indexes`）。
- `paths.root_dir` 支持 Win11 绝对路径（反斜杠、可不加引号）；`case_file_name/corpus_subdir/bm25_index_subdir/vector_index_subdir` 会基于 `root_dir` 拼接。
- `retrieval`：BM25 与向量检索的 top-k。
- `teaching`：每个知识点的最大讨论轮次。
- `ui`：WebUI 默认案例。

## 3. 准备教学案例与语料

- 案例根目录由 `paths.cases_root_dir` 指定，默认 `./cases_root`。
- 每个案例目录结构如下：

```text
cases_root/
  sample_anatomy_case/
    case.md
    corpus/
    indexes/
      bm25/
      vector/
```

- 案例定义文件默认为 `case.md`，由 `paths.case_file_name` 控制。
- 语料放在案例目录下的 `corpus/`，直接支持 `txt` 和 `md` 格式。
- 对于 `pdf` 和 `docx` 格式，可以使用转换工具转换为 Markdown：

```bash
# 使用配置文件中的默认目录
python scripts/convert_documents.py

# 试运行（使用默认目录）
python scripts/convert_documents.py --dry-run

# 指定目录进行转换
python scripts/convert_documents.py cases_root/sample_anatomy_case/corpus

# 递归转换所有案例目录
python scripts/convert_documents.py --recursive cases_root

# 使用 Windows 绝对路径（支持反斜杠格式，无需引号）
python scripts/convert_documents.py D:\GitHub\cases_root\sample_anatomy_case\corpus
```

**转换工具配置**：

转换工具支持两种方式配置：

1. **命令行参数**（优先级更高）：
   - `--recursive` / `-r`：递归扫描子目录
   - `--force` / `-f`：强制覆盖已存在的 Markdown 文件
   - `--dry-run` / `-n`：试运行模式（不实际转换）
   - `--verbose` / `-v`：详细日志输出

2. **配置文件**（`config.yaml` 的 `conversion` 节）：
   ```yaml
   conversion:
     default_directory: D:\\path\\to\\corpus  # 默认扫描目录，留空则必须命令行指定
     recursive: false
     force: false
     dry_run: false
     verbose: false
   ```

## 4. 构建知识库索引

```bash
python main.py --build-index --case-id sample_anatomy_case
```

会在该案例目录下的 `indexes/bm25` 与 `indexes/vector` 构建索引。

## 5. CLI 对话模式

```bash
python main.py --cli-chat --case-id sample_anatomy_case
```

特性：

- 按案例固定开场白进入课堂。
- 在知识点节点内按轮次引导学生讨论。
- 达到节点轮次上限自动推进到下一节点。
- 全部节点完成后输出总结与下课话术。

## 6. WebUI 模式（Streamlit）

```bash
streamlit run src/ui/streamlit_app.py
```

页面能力：

- 选择案例。
- 选择文本模型（Qwen3.6-Flash / Qwen3.6-Plus）。
- 设置每个知识点轮次。
- 展示最近一轮检索命中片段用于可解释性。
- 学习进度面板：显示每个知识点的完成状态、分数和耗时（从开始到完成的时间）；平均分数（满分100）按已完成节点计算。
