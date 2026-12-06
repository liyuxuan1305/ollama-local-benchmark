# Ollama 本地模型性能测试工具

一个用于测试 Ollama 本地大语言模型生成性能的命令行工具。它可以自动发现本机已安装的模型，使用相同提示词逐个测试，并导出 JSON 数据报告和 Markdown 摘要。

**无需安装第三方 Python 依赖。** 项目仅使用 Python 标准库，并调用 Ollama 本地 HTTP API。

## 功能

- 列出 Ollama 中已安装的模型。
- 测试单个模型、指定的多个模型或全部模型。
- 自定义预热次数、正式测试次数和生成 token 上限。
- 记录请求耗时、输入 token 数、生成 token 数、生成耗时和 tokens/s。
- 导出 JSON 原始数据和 Markdown 汇总报告。
- 单个模型测试失败时继续测试后续模型。

## 环境要求

- Python 3.10 或更新版本
- 已安装并运行 Ollama
- 至少下载一个 Ollama 模型

## Windows 11 快速开始

项目目录中运行以下命令安装 CLI。运行时不依赖第三方 Python 包；pip 使用 setuptools 构建安装包。

```powershell
python -m pip install .
```

之后可在任意目录打开 PowerShell 并运行：

```powershell
python --version
ollama list
python -m ollama_bench list
python -m ollama_bench run
```

也可以使用安装后的 `ollama-bench` 命令。

默认报告保存在 `reports/benchmark.json` 和 `reports/benchmark.md`。

## 常用命令

只测试一个模型：

```powershell
python -m ollama_bench run --models qwen2.5:3b
```

比较多个模型：

```powershell
python -m ollama_bench run --models qwen2.5:3b,llama3.2:3b --rounds 5 --warmup 1
```

快速测试：

```powershell
python -m ollama_bench run --models qwen2.5:3b --rounds 2 --num-predict 64
```

也可以通过 `OLLAMA_HOST` 环境变量指定 Ollama 服务地址。客户端只请求配置的 Ollama HTTP API，不会将基准数据发送到遥测服务。

## 指标说明

生成速度使用 Ollama 返回的 `eval_count` 和 `eval_duration` 计算：

```text
tokens_per_second = eval_count / (eval_duration / 1,000,000,000)
```

报告采用多轮测试速度的中位数。预热轮次不计入正式结果。
请求墙钟耗时包含客户端与服务端请求开销；生成速度仅使用 Ollama 返回的 `eval_duration` 计算。生成 Token 很少时速度容易波动，比较模型时建议提高 `--num-predict`。

## 注意事项

测试结果受硬件、模型量化、上下文长度、后台负载和散热状况影响。建议在同一台机器上使用相同提示词和参数比较模型。本工具测量的是本地生成性能，不代表模型的回答质量或智能水平。

## 运行测试

```powershell
python -m unittest discover -s tests -v
```

GitHub Actions 会在 Windows、Linux、macOS 以及 Python 3.10–3.14 上运行测试。

## 发布前检查

- 确认仓库不包含个人基准报告、模型文件、凭据或其他本地数据；`reports/*.json` 和 `reports/*.md` 已加入忽略规则。
- 在 Windows、Linux 和 macOS 上检查 GitHub Actions 结果。
- 新建空仓库后，按 [GitHub 发布步骤](PUBLISH_TO_GITHUB.md) 推送代码。

## 许可证

MIT，详见 [LICENSE](LICENSE)。
