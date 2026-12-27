# Changelog

## [0.1.3] - 2026-12-27
### Added
- 新增中英文输入法手动切换命令：
  - `vim-im-autoswitch.switchToEnglishMode`
  - `vim-im-autoswitch.switchToChineseMode`

### Changed
- 优化插件打包规则，只保留 Windows 平台运行所需的 Koffi 二进制。

### Removed
- 移除 `vim-im-autoswitch.enable` 设置。

## [0.1.2] - 2025-04-28
### Fixed
- 修复未将koffi添加到依赖项问题。

## [0.1.1] - 2025-04-20
### Added
- 初始版本发布，支持根据 Vim 模式自动切换输入法。
- 支持搜狗输入法。