<div align="center">

# Vim IM Autoswitch

在 **VSCodeVim** 切换模式时，自动切换**输入法的中英文状态**，例如进入 Normal 模式时切换为英文状态。

[![Visual Studio Marketplace](https://img.shields.io/badge/VS%20Code-Marketplace-blue?logo=visualstudio)](https://marketplace.visualstudio.com/items?itemName=ybroxy.vim-im-autoswitch)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](./LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows-blue.svg)](#-系统要求)

</div>

---

## ✨ 功能特点

- 进入 Normal 模式时切换为英文状态
- 进入 Insert 模式时恢复上次状态或使用指定状态
- 采用Windows API实现，无需im-select，不切换键盘布局和输入法，切换速度更快，体验更流畅

> [!NOTE]
> 本插件目前仅支持 **Windows**。

> [!IMPORTANT]
> 此插件不是开箱即用的。请先完成下面的光标配置与插件设置，只需两分钟。

---

## 🚀 快速开始

### 1. 配置 VSCodeVim 光标

VSCodeVim 无公开 Vim 模式查询接口，插件通过监听编辑器光标样式变化来判断模式切换。需确保：
- `Normal` 模式使用方块光标 `block`
- `Insert` 模式使用竖线光标 `line`
- 其他模式使用 `block/line` 以外的任意光标

在 `settings.json` 中添加以下配置（参考）：

```jsonc
{
  "vim.cursorStylePerMode.normal": "block",         // 使用 `block` 光标
  "vim.cursorStylePerMode.insert": "line",          // 使用 `line` 光标
  "vim.cursorStylePerMode.replace": "underline",    // 使用除 `block/line` 以外任意光标
  "vim.cursorStylePerMode.visual": "line-thin",     // 使用除 `block/line` 以外任意光标
  "vim.cursorStylePerMode.visualblock": "line-thin",// 使用除 `block/line` 以外任意光标
  "vim.cursorStylePerMode.visualline": "line-thin", // 使用除 `block/line` 以外任意光标
}
```

### 2. 配置输入法状态

插件设置项及默认值如下：

```jsonc
{
  "vim-im-autoswitch.default IME State for Normal Mode": 0,
  "vim-im-autoswitch.default IME State for Insert Mode": 1,
  "vim-im-autoswitch.rememberLastIMEState": true
}
```

| 设置项 | 说明 |
|:---|:---|
| `default IME State for Normal Mode` | 进入 Normal 模式后的状态（0：英文 1：中文） |
| `default IME State for Insert Mode` | `rememberLastIMEState` 关闭时，进入 Insert 模式后的状态（0：英文 1：中文） |
| `rememberLastIMEState` | 离开 Insert 模式时记住中英文状态，再次进入时自动恢复 |

---

## ⌨️ 配置示例

### 示例一：Normal 英文，Insert 记忆状态

我需要：
- 进入 Normal 时，输入法切换为英文模式
- 记忆 Insert 的中英文状态（进入 Insert 时自动恢复成上次的状态）

```jsonc
{
  "vim-im-autoswitch.default IME State for Normal Mode": 0,
  "vim-im-autoswitch.rememberLastIMEState": true
}
```

### 示例二：固定中文和英文状态

我需要：
- 进入 Normal 时，输入法切换为英文模式
- 进入 Insert 时，输入法切换为中文模式

```jsonc
{
  "vim-im-autoswitch.default IME State for Normal Mode": 0,
  "vim-im-autoswitch.default IME State for Insert Mode": 1,
  "vim-im-autoswitch.rememberLastIMEState": false
}
```

- Normal 模式固定为英文
- Insert 模式固定为中文

### 示例三：始终使用英文

我需要：
- 进入 Normal 时，输入法切换为英文模式
- 进入 Insert 时，输入法切换为英文模式

```jsonc
{
  "vim-im-autoswitch.default IME State for Normal Mode": 0,
  "vim-im-autoswitch.default IME State for Insert Mode": 0,
  "vim-im-autoswitch.rememberLastIMEState": false
}
```

---

## 🧩 输入法兼容性

兼容性取决于输入法是否支持通过 Windows IMM/TSF 接口读取和修改中英文状态。

### 已测试支持

| 输入法 | 测试版本 |
|:---|:---|
| 搜狗拼音 | 15.3.0 |
| 搜狗五笔 | 5.5.0.2605 |
| 百度输入法 | 6.2.1.16 |
| 微信输入法 | 3.0.4 |
| 小狼毫 | 0.18.0 |
| QQ 拼音 | 6.7.6800.400 |
| 微软注音 | |
| 微软繁体中文行列 | |
| 微软繁体中文大易 | |

### 受限支持

| 输入法 | 测试版本 | 原因 |
|:---|:---|:---|
| 微软拼音 | | 仅支持切换到英文模式，不支持切换到中文模式 |
| 微软五笔 | | 仅支持切换到英文模式，不支持切换到中文模式 |
| 微软仓颉 | | 仅支持切换到英文模式，不支持切换到中文模式 |
| 微软速成 | | 仅支持切换到英文模式，不支持切换到中文模式 |

### 已知不支持

| 输入法 | 测试版本 | 原因 |
|:---|:---|:---|
| 讯飞输入法 | 3.0.1756 | 不支持 IMM/TSF 读改模式 |

未列出的第三方输入法请自行测试，如果插件能工作就是支持的。欢迎提交 Issue，我会尽量增加各种输入法的支持。

---

## 🔧 进阶用法

### 手动切换中英文模式

插件提供以下命令，可通过命令面板或快捷键调用：

```
vim-im-autoswitch.switchToEnglishMode
vim-im-autoswitch.switchToChineseMode
```

---

## 🗺️ 后续计划

- 增加微软拼音等输入的中文模式切换
- 支持更多第三方中文输入法
- 探索 Linux 和 macOS 支持

如果你需要支持某款输入法，欢迎提交 [Issue](https://github.com/ybisland/vim-im-autoswitch/issues)。