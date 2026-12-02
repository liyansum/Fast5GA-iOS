开启5GA iPhone 端 1.0.4

- 调试页新增“目标机型”选择：iPhone 15 Pro / 16 Pro / 17 Pro。选择后，完整模式、普通模式和全部写入类调试项都使用该机型的 PRI 三件套与配套 Overlay；目标设备仍为 iPhone 14 Pro（iPhone15,2 / D73），仅替换 PRI 内容。
- 15/16/17 Pro 的 PRI 载荷分别来自 iOS 27.2 beta 3 的 73.0 运营商包，按 D73 文件命名规则移植。PRI 内部版本分别为 6.0.161 / 6.0.161 / 6.0.164（15 Pro 与 16 Pro 的 PRI 同为 6.0.161，内容不同）。校验从 der.pri 读取 PRI Revision 作为真值，检查 overrides 与两个 Overlay 的 DerPriFileVersion 与之一致，避免 plist 版本与 PRI 内容脱节。三套载荷各自带 SHA-384 清单，写入前逐项校验。
- 完整模式去掉重载 CommCenter 后的第二次 Overlay 补写：写入顺序为“装原版 IPCC → 写 Bundle 与 Overlay → 重载 CommCenter → 结束”，与普通模式一致，不再在重载后重复写入。
- 所有写入继续沿用原批处理的权限方案：Bundle 三件套 0644、其他三个 Bundle 文件 0600、两个 Overlay 0555；ZIP 主权限与 Apple 0x5A53 扩展权限同时设置，且逐项 unlink 清理不跟随符号链接。

沿用 1.0.3 的连接与路由重试逻辑：本机 Remote Pairing 端口发现、无路由时按活动 IPv4 VPN 接口 IP_BOUND_IF 重试、飞行模式下不依赖 Wi-Fi 的已配对连接检查。

适用：iPhone 14 Pro（iPhone15,2）/ iOS 27.0.1 / 中国联通。

已知限制：系统重启会按自身模板重建 Overlay，因此每次开机仍需执行一次普通模式；此版本未声称跨重启持久化，也未在目标机实测 16/17 Pro PRI 的 5GA 效果。

IPA、SHA256SUMS.txt 是独立 Release 附件。通过编译、回归测试和打包校验后发布；不将编译通过视为实机通过。
