# rustfence

[![ci](https://github.com/xuange-hu/rustfence/actions/workflows/ci.yml/badge.svg)](https://github.com/xuange-hu/rustfence/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

> **Rust 内存安全审计** · 零依赖 · 证据式输出 · 两种格式同一结论

## 定位（一句话）
静态审计 unsafe 块与 FFI 边界：无 SAFETY 注释的 unsafe、裸指针解引用、transmute、static mut、缺 panic 边界的 extern。

## 市场痛点
unsafe 是 Rust 的合法逃生口，但审计时无人核对每个 unsafe 是否配了 SAFETY 论证。

## 安装

```bash
git clone https://github.com/xuange-hu/rustfence
cd rustfence
pip install -e .
rustfence --help
```

装完就有 `rustfence` 命令；也可以不装，直接 `python -m rustfence`。PyPI 上还没有发布，`pip install rustfence` 目前会 404；要钉版本就用 `pip install "rustfence @ git+https://github.com/xuange-hu/rustfence@v1"`。

## 三步跑通

```bash
cd rustfence
python -m rustfence demo --dir demo-out --format text
```

真实输出要点：demo lib.rs 命中 RF002/RF003/RF004/RF005/RF001；带 SAFETY: 注释的 unsafe 被正确抑制

不传 `--format` 默认 text；传 `--format json` 得到结构化结果，两种格式**共用同一 Report**，结论一致。
`--fail-on` 可设门禁（默认 none，不拦截）；有发现时按严重级返回 exit 1。

## 配置文件
`config/example.yaml` 给出关键可调参数（本工具本体零依赖，配置示例用于说明可调维度与集成方式）。

## 验证标准

```bash
PYTHONPATH=src python -m pytest -q -o addopts=
```

- 全部测试通过（本仓 7 项）
- text 与 json 的 finding 数与规则号一致
- demo 在干净目录可复现，输出含真实证据行
- 空输入必须产出可见 note（「无发现 ≠ 安全」）

## 设计身份

1. **证据可复核**：每条结论带行号 + 原始证据行，能自己验证而非被信任。
2. **静默即失败**：无命中时显式说明检测边界，不让用户误以为通过即安全。
3. **异常兜底宽**：解析失败给明确错误，不吞掉、不裸栈。

## 可扩展方向
接入 clippy JSON 输出；解析 cargo metadata；与 cargo-audit 合并成统一报告

## 许可
MIT · xuange-hu

## 同一支工具箱

单点工具各自好用，合起来才是流程：[seclint](https://github.com/xuange-hu/seclint)
按文件名把配置分派给十个审计器，把各自的 SARIF 归并成一份报告，并标出「两个不共享代码的引擎在同一行上都反对」的那几行。

其余工具：`entropy-lens`、`jwt-forensics`、`gitscrub`、`constant-time-audit`、
`blast-radius`、`attest-chain`、`policy-ce-engine`、`prompt-inject-lint` / `mnemovet`、
`sbom-poison-diff`、`pqscope`、`ctwatch`、`bpfwarden`、`workflowlint`、`rbacforge`、
`rustfence`、`taintpath`。

全库索引在 [@xuange-hu](https://github.com/xuange-hu)。
