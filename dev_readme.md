## 背景

对于**在Windows平台进行软件开发的VSCodeVim中文用户**，VSCodeVim提供了[`im-select`](https://github.com/VSCodeVim/Vim/tree/c0225a2fd0ed25e36561ac64a362d0bdeec69156?tab=readme-ov-file#input-method)来进行中英输入法的自动切换。然而该方法需要两个键盘布局（中文和英文），每次中英文切换是通过切换键盘布局（和输入法）来实现的，而不是切换中文输入法内的中英文模式。

为了让VSCodeVim只切换中文输入法内的中英文模式而不去切换键盘布局（输入法），我编写了[`im-select-ch`](https://github.com/ybisland/im-select-ch/tree/main)用于替代原来的`im-select`，实现了只切换输入法的中英文模式。然而`im-select-ch`会导致在VSCodeVim切换模式时卡顿（包括原来的`im-select`也会造成卡顿）。

为了解决卡顿问题，我用VSCode插件重新实现了一遍`im-select-ch`，最终该插件解决了卡顿问题。


## Docs
https://code.visualstudio.com/api/working-with-extensions/publishing-extension

## 如何进行插件调试

在当前项目里， 在 VS Code 主窗口按 F5。

这会启动一个 Extension Development Host 窗口，并加载当前插件。也可以打开运行和调试面板，选择：
```
Run Extension
```

新开的窗口里，插件就已经被加载了，可以正常调试。

### activate()的返回值 和 module.exports 都是什么用？

两者是不同层级的导出：

- `module.exports` 是 `extension.js` 这个模块向 VS Code 暴露的入口：
    - activate(context)：插件激活时由 VS Code 调用。
    - deactivate()：插件退出时调用。
    - 也可以导出内部工具函数，例如 setConversionCode。
- activate(context) 的返回值是插件对外提供的公开 API(给其他插件使用)：
    - 返回值会赋给 vscode.extensions.getExtension(...).exports。
    - 其他 VS Code 扩展应通过这个对象调用：
    ```js
    const extension = vscode.extensions.getExtension('ybroxy.vim-im-autoswitch');
    await extension.activate();
    extension.exports.setConversionCode(0x0401);
    ```




## 输入法状态的不同标志位

Windows 中文输入法存在两个框架，旧的IMM32和新的TSF框架。

IMM32 的 Open 标志位表示输入法开启/关闭，修改该标志位可以切换中英文模式。TSF 的 conversion 标志位也可表示中英文模式。

不同输入法对这两个框架的支持情况不同，可能都支持，可能只支持一种。 经过实测：
- 微软所有繁体输入法都可以使用IMM32 Open和TSF conversion修改模式。
- 微软所有简体输入法，使用IMM32 Open只能切换到英文模式，使用TSF conversion可以切换中/英文模式。
- 除了讯飞输入法，已测试的其他三方输入法都可以使用IMM32 Open修改状态，其中有些可以使用TSF切换模式，微信输入法无法使用TSF conversion修改状态。

### IMM32

IMM32 里有两个标志位 Open Status 和 Conversion Status。

Open Status 表示当前 IME 是否处于开启状态。在大多数的第三方输入法中，该标志位表示输入法开启/关闭，开启意味着中文状态，关闭意味着英文状态。因此，我们可以通过修改该标志位来切换中英文状态。

Convertsion Status 表示输入法的全角/半角等，实测不要用来切换中英文状态。

#### 1. Open Status（IME 开关状态）

Open Status 表示当前 IME 上下文是否处于开启状态。需要区分以下接口：

- `IMC_GETOPENSTATUS = 0x0005`：读取 Open Status。
- `IMC_SETOPENSTATUS = 0x0006`：设置 Open Status。
- `ImmGetOpenStatus(HIMC)`：通过 IMM32 HIMC 查询。
- `ImmSetOpenStatus(HIMC, fOpen)`：通过 IMM32 HIMC 设置。

常见含义：

- `1`：IME 开启。
- `0`：IME 关闭或切换到英文兼容状态。

### 2. Conversion Status/Mode（转换模式）

Conversion Mode 表示具体字符转换方式，包括原生字符、英文字符、全角/半角等。可以通过以下接口操作：

- `IMC_GETCONVERSIONMODE = 0x0001`：读取转换模式。
- `IMC_SETCONVERSIONMODE = 0x0002`：设置转换模式。
- `ImmGetConversionStatus(HIMC, &conversion, &sentence)`：通过 IMM32 HIMC 查询。
- `ImmSetConversionStatus(HIMC, conversion, sentence)`：通过 IMM32 HIMC 设置。

Conversion Mode 是按位组合的状态。例如：

- 包含 `IME_CMODE_NATIVE = 0x0001`：原生字符模式。
- 不包含 `IME_CMODE_NATIVE`：英文字符模式。

实际值还会包含输入法自己的转换标志，因此不能只保存或设置裸的 `0` 或 `1`，除非该输入法已经经过实际测试并确认规则。

兼容实现需要保留不属于中英文切换的其他标志；如果输入法要求精确状态，则应使用输入法实测值。


### TSF
#### 3. TSF Conversion Compartment

TSF 中的 Conversion Compartment 表示当前输入法的转换模式，包括全角/半角，中英文模式等。

微软简体输入法不通过 Open Status 暴露中英文状态，而是使用 TSF compartment：

- `GUID_COMPARTMENT_KEYBOARD_OPENCLOSE`
- `GUID_COMPARTMENT_KEYBOARD_INPUTMODE_CONVERSION`

微软简体输入法的 Conversion Compartment 使用：

- 中文：`conversion = 0x00000401`
- 英文：`conversion = 0x00000000`

可以通过设置conversion来切换模式。


## 输入法识别方式

### IMM32 可读取的信息

IMM32 可以读取以下内容：

- `HKL`：当前键盘布局句柄。
- `GetKeyboardLayoutNameW`：布局名称/KLID。
- `ImmIsIME(HKL)`：是否为传统 IME。
- `ImmGetDescriptionW(HKL)`：IME 描述。
- `ImmGetIMEFileNameW(HKL)`：IME 或文本服务组件文件名。

IMM32 适合识别传统兼容输入法，但不能可靠识别所有现代 TSF 文本服务。

TSF profile 更适合识别微软拼音等现代文本服务。程序判断时应同时保留 profile 标识、CLSID 和名称，不要只依据用户界面名称。

## 输入法识别
依靠输入法的 CLSID 来进行识别。输入法厂商通常会在开发时使用 GUID 生成工具生成 CLSID，然后写入源代码，

因此，第三方 CLSID 通常：

同一厂商、同一实现、同一版本：跨电脑固定。
卸载后重新安装：通常保持不变。
厂商重大重构或更换实现：可能改变。
输入法升级：小版本通常不变，但不能作为跨厂商保证。
安装程序每台机器动态生成 CLSID：可能改变，但这是错误或特殊实现，不是 TSF 要求。
x86/x64 可能注册相同 CLSID 及不同 DLL，也可能使用不同 CLSID。

对于微软系输入法，可以使用TSF接口来切换中英文状态。
对于第三方输入法，目前使用IMM32接口来切换中英文状态，且目前未测试出有不支持该接口的输入法。

特例，讯飞输入法未使用

写一下两个py脚本用法，怎么新增输入法支持

## TODO

名称        clsid                               conversion（中文） conversion（英文）  
微软速成 531FDEBF-9B4C-4A43-A2AA-960E8FCDC732  0x00000001          0x00000000
微软仓颉 531FDEBF-9B4C-4A43-A2AA-960E8FCDC732  1     0
微软注音 B115690A-EA02-48D5-A231-E3578D2FDF80  1     0
繁体中文行列 E429B25A-E5D3-4D1F-9BE3-0C608477E3A1 401 0
繁体中文大易 E429B25A-E5D3-4D1F-9BE3-0C608477E3A1 401 0

微软简体输入法可以通过TSF来切换模式，这一部分之后再做。

## 新增输入法支持

tools下面有两个py脚本，用来查看IMM32 TSF的输入法信息的，比如clsid、open status、conversion等，可以用来新增输入法支持。