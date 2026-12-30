/**
 * @description This is a VS Code extension that interacts with the Windows Input Method Editor (IME) to manage input method states.
 * @author Bin YIN
 * @version 0.1.3
 * 
 */

const process = require('process');
const vscode = require('vscode'); // The module 'vscode' contains the VS Code extensibility API
const koffi = require('koffi');   // The module 'koffi' is used to call Win32 API functions. Useful doc:https://docs.ffffee.com/electron/electron-koffi/%E4%BB%80%E4%B9%88%E6%98%AFffi%EF%BC%8C%E6%AF%94%E5%A6%82node.js%E4%B8%AD%E6%9C%89%20koffi%E3%80%81node-ffi.html

//#region Win32 IMM32 API
// Define the types that used in Win32 API
const HANDLE = koffi.pointer('HANDLE', koffi.opaque());
const HWND = koffi.alias('HWND', HANDLE);
const LRESULT = koffi.alias('LRESULT', 'long');
const DWORD = koffi.alias('DWORD', 'uint32_t');
const UINT = koffi.alias('UINT', 'unsigned int');
const WPARAM = koffi.alias('WPARAM', 'unsigned int');
const LPARAM = koffi.alias('LPARAM', LRESULT);

// Load Win32 API DLL
const user32 = koffi.load('user32.dll');
const imm32 = koffi.load('imm32.dll');

// Bind Win32 API functions. `__stdcall` is used to specify the calling convention (Windows ABI).
const GetForegroundWindow = user32.func('HWND __stdcall GetForegroundWindow()');
const ImmGetDefaultIMEWnd = imm32.func('HWND __stdcall ImmGetDefaultIMEWnd(HWND)');
const SendMessageW = user32.func('LRESULT __stdcall SendMessageW(HWND, UINT, WPARAM, LPARAM)');

const WM_IME_CONTROL = 0x283;
const IMC_GETCONVERSIONMODE = 0x001;
const IMC_SETCONVERSIONMODE = 0x002;
const IMC_GETOPENSTATUS = 0x005;
const IMC_SETOPENSTATUS = 0x006;

/**
 * 获取输入法的中英文状态
 * @returns {number} 输入法的中英文状态，-1 表示获取失败。
 */
function getOpenStatus() {
    const hWnd = GetForegroundWindow();
	if (!hWnd)
		return -1;

    const defaultIMEWnd = ImmGetDefaultIMEWnd(hWnd);
    if (!defaultIMEWnd) 
        return -1;

    const result = SendMessageW(defaultIMEWnd, WM_IME_CONTROL, IMC_GETOPENSTATUS, 0);
    return result;
}

/**
 * 设置输入法的中英文状态
 * @param {number} imeState 输入法的状态码
 * @returns {number} 1 表示成功，0 表示失败。
 */
function setOpenStatus(imeState) {
    const hWnd = GetForegroundWindow();
    if (!hWnd) 
        return -1; // 获取失败

    const defaultIMEWnd = ImmGetDefaultIMEWnd(hWnd);
    if (!defaultIMEWnd) 
        return -1; // 获取失败

    const result = SendMessageW(defaultIMEWnd, WM_IME_CONTROL, IMC_SETOPENSTATUS, imeState);
    return result;
}

/**
 * 获取 IMM 的 Conversion Mode
 * @returns {number} IMM 的 Conversion Mode，-1 表示获取失败。
 */
function getConversionCode() {
    const hWnd = GetForegroundWindow();
    if (!hWnd)
        return -1;

    const defaultIMEWnd = ImmGetDefaultIMEWnd(hWnd);
    if (!defaultIMEWnd)
        return -1;

    const result = SendMessageW(defaultIMEWnd, WM_IME_CONTROL, IMC_GETCONVERSIONMODE, 0);
    return result;
}

/**
 * 设置 IMM 的 Conversion Mode
 * @param {number} conversionCode IMM 的 Conversion Mode
 * @returns {number} -1 表示参数或获取失败，其他值表示 SendMessageW 的返回值。
 */
function setConversionCode(conversionCode) {
    if (!Number.isInteger(conversionCode) || conversionCode < 0 || conversionCode > 0xffffffff)
        return -1;

    const hWnd = GetForegroundWindow();
    if (!hWnd)
        return -1;

    const defaultIMEWnd = ImmGetDefaultIMEWnd(hWnd);
    if (!defaultIMEWnd)
        return -1;

    const result = SendMessageW(defaultIMEWnd, WM_IME_CONTROL, IMC_SETCONVERSIONMODE, conversionCode);
    return result;
}
//#endregion

/**
 * 获取前台窗口当前使用的输入法或键盘布局信息
 * @returns {{source: string, isIME: boolean, name: string|null, description: string|null, imeFileName: string|null, klid: string|null}|null}
 */
function getActiveIME() {
    
}

function switchToEnglishMode() {
    setOpenStatus(0);
}

function switchToChineseMode() {
    setOpenStatus(1);
}

var lastCursorStyle = null; // 记录上一个光标样式
var lastIMEStateOnInsert = null; // 记录上一个输入法状态
var rememberIMEStateOfInsert = true;
var defaultIMEState_Insert = 1;
var defaultIMEState_Normal = 0;
var cursorStyleForInsert = null;
var cursorStyleForNormal = null;

const cursorStyleMap = {
	'line': vscode.TextEditorCursorStyle.Line,
	'block': vscode.TextEditorCursorStyle.Block,
	'underline': vscode.TextEditorCursorStyle.Underline,
	'line-thin': vscode.TextEditorCursorStyle.LineThin,
	'block-outline': vscode.TextEditorCursorStyle.BlockOutline,
	'underline-thin': vscode.TextEditorCursorStyle.UnderlineThin,
};

/**
 * @param {vscode.TextEditorOptionsChangeEvent} event
 */
function handleTextEditorOptionsChange(event) {
	const cursorStyle = event.options.cursorStyle;
	let newState;

	// 根据光标样式推断 Vim 模式
	if (cursorStyle != lastCursorStyle) {
		switch (cursorStyle) {
			case cursorStyleForNormal: // entering Normal mode
				if (rememberIMEStateOfInsert) {
					lastIMEStateOnInsert = getOpenStatus();
					if (lastIMEStateOnInsert == -1)
						lastIMEStateOnInsert = defaultIMEState_Insert; // 获取失败，使用默认值
				}

				newState = defaultIMEState_Normal;
				setOpenStatus(defaultIMEState_Normal);
				lastCursorStyle = cursorStyle;
				break;
			case cursorStyleForInsert: // entering Insert mode
				if (rememberIMEStateOfInsert) {
					newState = lastIMEStateOnInsert;
				} else {
					newState = defaultIMEState_Insert;
				}
				setOpenStatus(newState);
				lastCursorStyle = cursorStyle;
				break;
			default:
				// 其他模式不处理
				break;
		}
	}
}

// This method is called when your extension is activated
// Your extension is activated the very first time the command is executed
/**
 * @param {vscode.ExtensionContext} context
 */
function activate(context) {
	if (process.platform !== 'win32') {
		vscode.window.showErrorMessage('vim-im-autoswitch: This extension only works on Windows.');
		return;
	}

	//#region Register VSCode Command
	// The commands have been defined in the package.json file
	const checkOpenStatusDisposable = vscode.commands.registerCommand('vim-im-autoswitch.checkOpenStatus', function () {
		const imeState = getOpenStatus();
		vscode.window.showInformationMessage(`Current Open Status: ${imeState}`);
	});

	const checkConversionCodeDisposable = vscode.commands.registerCommand('vim-im-autoswitch.checkConversionCode', function () {
		const conversionCode = getConversionCode();
		vscode.window.showInformationMessage(`Current Conversion Code: ${conversionCode} (0x${conversionCode.toString(16).toUpperCase()})`);
	});

	const checkActiveIMEDisposable = vscode.commands.registerCommand('vim-im-autoswitch.checkActiveIME', function () {
	});

	const switchToEnglishModeDisposable = vscode.commands.registerCommand('vim-im-autoswitch.switchToEnglishMode', switchToEnglishMode);

	const switchToChineseModeDisposable = vscode.commands.registerCommand('vim-im-autoswitch.switchToChineseMode', switchToChineseMode);

	const setConversionCodeDisposable = vscode.commands.registerCommand('vim-im-autoswitch.setConversionCode', setConversionCode);

	context.subscriptions.push(
		checkOpenStatusDisposable,
		checkConversionCodeDisposable,
		checkActiveIMEDisposable,
		switchToEnglishModeDisposable,
		switchToChineseModeDisposable,
		setConversionCodeDisposable
	);
	//#endregion Register VSCode Command

	//#region Get configuration
	const ourConfig = vscode.workspace.getConfiguration('vim-im-autoswitch');
	rememberIMEStateOfInsert = ourConfig.get('rememberLastIMEState', true);
	defaultIMEState_Insert = ourConfig.get('default IME State for Insert Mode', 1);
	defaultIMEState_Normal = ourConfig.get('default IME State for Normal Mode', 0);

	const vimConfig = vscode.workspace.getConfiguration('vim');
	if (!vimConfig) {
		vscode.window.showErrorMessage('Vim configuration not found.');
		return;
	}

	let cursorStyleForNormalName = vimConfig.get('cursorStylePerMode.normal');
	let cursorStyleForInsertName = vimConfig.get('cursorStylePerMode.insert');
	if (!cursorStyleForNormalName || !cursorStyleForInsertName) {
		vscode.window.showErrorMessage('vim-im-autoswitch: cursorStylePerMode is not set.');
		return;
	}
	if (cursorStyleForNormalName == cursorStyleForInsertName) {
		vscode.window.showErrorMessage('vim-im-autoswitch: vim.cursorStylePerMode is the same for normal and insert mode, so the vim-im-autoswitch will not work.');
		return;
	}
	// console.log(`cursorStyleForNormal: ${cursorStyleForNormalName}`);
	// console.log(`cursorStyleForInsert: ${cursorStyleForInsertName}`);
	cursorStyleForInsert = cursorStyleMap[cursorStyleForInsertName]; // 从 string 转成 vscode.cursorStyle
	cursorStyleForNormal = cursorStyleMap[cursorStyleForNormalName];
	//#endregion Get configuration

	// 监听编辑器选项的变化（包括光标样式）
	vscode.window.onDidChangeTextEditorOptions(handleTextEditorOptionsChange);

	// Public API for other plugins
	return {

	}
}

// This method is called when your extension is deactivated
function deactivate() {}

module.exports = {
	activate,
	deactivate,
	switchToEnglishMode,
	switchToChineseMode
}
