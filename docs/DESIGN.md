# rustfence · 设计说明

## 定位
静态审计 unsafe 块与 FFI 边界：无 SAFETY 注释的 unsafe、裸指针解引用、transmute、static mut、缺 panic 边界的 extern。

## 核心机制
demo lib.rs 命中 RF002/RF003/RF004/RF005/RF001；带 SAFETY: 注释的 unsafe 被正确抑制

## 数据流
输入 → 解析/归一 → 规则匹配/状态机 → Report（单一数据源） → text/json 两种渲染。

## 约定
- 两格式同结论：渲染层只读同一个 Report，不各自判断。
- 静默可见：无 finding 时写 note 说明检测边界。
- 零第三方依赖：全部用 Python 标准库实现解析器。

## 后续
接入 clippy JSON 输出；解析 cargo metadata；与 cargo-audit 合并成统一报告
