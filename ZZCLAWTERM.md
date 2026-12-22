# ZzClawTerm 的 SSPI 补丁队列

`jackfahdinfork/sspi-rs` 的 `master` 跟踪 `Devolutions/sspi-rs`，产品分支为 `zzclawterm`。
当前基线是 `2b5018f9def47d4c79d3b87038b5c3fa6e3f8bfb`，保留了参考基线之后的 DPAPI 连接地址校验与 KDC 代理路由修复。

## 插件如何接入

先发布 `jackfahdinfork/picky-rs` 的 `779c82307053a6974892693a7ed08f948950a9e7`，再发布 SSPI，最后更新 `zzclawterm-plugins` 的 native 工作区。
Cargo 只应用消费方工作区根清单里的补丁。
插件必须在自己的 `[patch.crates-io]` 中固定 SSPI 的完整 revision，并同步本仓 [Cargo.toml](Cargo.toml) 中四个 Picky 补丁和对应锁文件。
Picky 仓库内存在同名包，必须保留 `version = "=7.0.1"`，只指定 Git 提交会导致候选包歧义。

## 参考提交

NyaTerm v2.1.7 原生插件使用的 `nyakang/sspi-rs` 范围为 `9cb5b4fd1952d7072d76ece4fa0ecdbeaf07e924..5529a05500f9aff7bedc2f7b2372f092a9ff0c8d`。
共 9 条，适配 4 条，跳过 5 条。

- `0bfb213f`、`5529a055`：SSPI 0.24.0、WinSCard 和 FFI 统一使用 Picky 7.0.1，配套 ASN.1、DER、X.509 包来自同一提交。
  沿用上游的 RSA 0.10.0 和 picky-krb 0.13.3，保留可选功能和上游锁文件中的 DPAPI 依赖。
- `8243b92a`、`36507c38`、`0bfb213f`：独立工作流检查产品分支。
  [消费工程检查](.github/scripts/check-sspi-consumer.py) 启用智能卡功能，要求 SSPI、稳定版 aes-gcm 0.11 和四个 Picky 包各解析一次，并核对完整来源。
- 跳过 `a92708cf`、`4bda5900`、`816d56f4`、`cf26275e`、`b5d08b5a`：只记录旧分支的同步与验证历史。

## 验证

Linux x86_64，使用命令级 Git 地址映射从本地读取未发布的 Picky 提交。
正式清单和锁文件使用组织仓地址。

```sh
cargo build --locked -p sspi -p winscard --features scard,network_client
cargo test --locked -p sspi -p winscard --lib --features scard,network_client
cargo check --locked -p winscard --no-default-features
SSPI_RS_IS_RUNNING_TESTS=1 cargo test --locked -p sspi-ffi --lib
cargo clippy --locked --lib -p sspi -p winscard --features scard,network_client
cargo fmt --all -- --check
python3 .github/scripts/check-sspi-consumer.py
```

Rust 1.99.1 下构建通过，SSPI 702 项、WinSCard 54 项、FFI 121 项通过。
Rust 1.97.1 下本地运行工作流的库测试、无默认特性检查、独立消费工程检查均通过，Clippy 和格式检查通过。
测试存在上游未使用导入警告，稳定版 rustfmt 忽略两项 nightly 配置。
消费工程检查需要 Python 3.11 或更高版本。

在 `zzclawterm-plugins@f00ff6d7` 的临时 native 工作区使用本地 `IronRDP@cd8f0c4c` 和 SSPI。
原版 SSPI 强制选择 Picky 7.0.0-rc.31，与插件的 7.0.1 冲突。
替换后 `cargo build --locked -p nyaterm-rdp-helper` 和 `cargo test --locked -p nyaterm-rdp-helper` 通过，含 110 项单元测试和 12 项生命周期测试。
未连接真实 KDC、智能卡读卡器或 RDP 服务器，也未在 Windows 和 macOS 上运行。

## 同步上游

1. 获取原作者和组织仓引用，核实旧基线和已发布的远端完整 SHA。
   首次建队列时没有旧产品分支，后续变基前用唯一的 `backup/zzclawterm-日期-短SHA` 分支保留旧队列，已发布的队列同时备份到远端。
2. 只快进 `master`，运行 `git rebase --onto <新基线> <旧基线> zzclawterm`。
   逐条解决冲突，确认上游已有等价行为和测试后再删补丁，更新基线和验证记录。
3. 用 `git range-diff <旧基线>..<备份分支> <新基线>..zzclawterm` 对照变更，检查没有合并提交，复测库、消费工程和 RDP 助手。
4. 首次正常推送，已发布的分支重写后使用 `git push --force-with-lease=refs/heads/zzclawterm:<变基前核实的远端完整SHA> origin zzclawterm:refs/heads/zzclawterm`。
   租约失败先核对远端变动，新提交可从远端获取后再更新消费方 revision 与锁文件。
