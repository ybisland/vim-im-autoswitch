import ctypes
import tkinter as tk
from ctypes import wintypes


WM_IME_CONTROL = 0x0283
IMC_GETCONVERSIONMODE = 0x0001
IMC_SETCONVERSIONMODE = 0x0002
IMC_GETOPENSTATUS = 0x0005
IMC_SETOPENSTATUS = 0x0006

MICROSOFT_PINYIN_CHINESE = 0x0401
MICROSOFT_PINYIN_ENGLISH = 0x0000


user32 = ctypes.windll.user32
imm32 = ctypes.windll.imm32
kernel32 = ctypes.windll.kernel32


class HWND(ctypes.c_void_p):
    pass


user32.GetForegroundWindow.argtypes = []
user32.GetForegroundWindow.restype = wintypes.HWND

user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(ctypes.c_ulong)]
user32.GetWindowThreadProcessId.restype = ctypes.c_ulong

user32.GetKeyboardLayout.argtypes = [ctypes.c_ulong]
user32.GetKeyboardLayout.restype = wintypes.HKL

user32.GetKeyboardLayoutNameW.argtypes = [wintypes.LPWSTR]
user32.GetKeyboardLayoutNameW.restype = wintypes.BOOL

user32.SendMessageW.argtypes = [
    wintypes.HWND,
    ctypes.c_uint,
    wintypes.WPARAM,
    wintypes.LPARAM,
]
user32.SendMessageW.restype = wintypes.LPARAM

imm32.ImmGetDefaultIMEWnd.argtypes = [wintypes.HWND]
imm32.ImmGetDefaultIMEWnd.restype = wintypes.HWND

imm32.ImmGetContext.argtypes = [wintypes.HWND]
imm32.ImmGetContext.restype = wintypes.HANDLE

imm32.ImmReleaseContext.argtypes = [wintypes.HWND, wintypes.HANDLE]
imm32.ImmReleaseContext.restype = wintypes.BOOL

imm32.ImmGetOpenStatus.argtypes = [wintypes.HANDLE]
imm32.ImmGetOpenStatus.restype = wintypes.BOOL

imm32.ImmSetOpenStatus.argtypes = [wintypes.HANDLE, wintypes.BOOL]
imm32.ImmSetOpenStatus.restype = wintypes.BOOL

imm32.ImmGetConversionStatus.argtypes = [
    wintypes.HANDLE,
    ctypes.POINTER(ctypes.c_ulong),
    ctypes.POINTER(ctypes.c_ulong),
]
imm32.ImmGetConversionStatus.restype = wintypes.BOOL

imm32.ImmSetConversionStatus.argtypes = [
    wintypes.HANDLE,
    ctypes.c_ulong,
    ctypes.c_ulong,
]
imm32.ImmSetConversionStatus.restype = wintypes.BOOL

imm32.ImmIsIME.argtypes = [wintypes.HKL]
imm32.ImmIsIME.restype = wintypes.BOOL

imm32.ImmGetDescriptionW.argtypes = [
    wintypes.HKL,
    wintypes.LPWSTR,
    ctypes.c_uint,
]
imm32.ImmGetDescriptionW.restype = ctypes.c_uint

imm32.ImmGetIMEFileNameW.argtypes = [
    wintypes.HKL,
    wintypes.LPWSTR,
    ctypes.c_uint,
]
imm32.ImmGetIMEFileNameW.restype = ctypes.c_uint


def signed_lresult(value):
    value = int(value)
    if value & (1 << (ctypes.sizeof(wintypes.LPARAM) * 8 - 1)):
        return value - (1 << (ctypes.sizeof(wintypes.LPARAM) * 8))
    return value


def get_targets():
    hwnd = user32.GetForegroundWindow()
    process_id = ctypes.c_ulong()
    thread_id = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
    hkl = user32.GetKeyboardLayout(thread_id)
    ime_hwnd = imm32.ImmGetDefaultIMEWnd(hwnd)
    return hwnd, thread_id, hkl, ime_hwnd


def get_layout_info(hkl):
    is_ime = bool(imm32.ImmIsIME(hkl))

    name = ctypes.create_unicode_buffer(64)
    got_name = bool(user32.GetKeyboardLayoutNameW(name))

    description = ctypes.create_unicode_buffer(512)
    description_len = imm32.ImmGetDescriptionW(hkl, description, 512)

    ime_file = ctypes.create_unicode_buffer(512)
    ime_file_len = imm32.ImmGetIMEFileNameW(hkl, ime_file, 512)

    return {
        "is_ime": is_ime,
        "klid": name.value if got_name else "N/A",
        "description": description.value if description_len else "N/A",
        "ime_file": ime_file.value if ime_file_len else "N/A",
    }


def read_with_send_message(hwnd, ime_hwnd):
    if not hwnd:
        return None, None, "foreground window unavailable"
    if not ime_hwnd:
        return None, None, "default IME window unavailable"

    open_status = signed_lresult(
        user32.SendMessageW(
            ime_hwnd,
            WM_IME_CONTROL,
            IMC_GETOPENSTATUS,
            0,
        )
    )
    conversion = signed_lresult(
        user32.SendMessageW(
            ime_hwnd,
            WM_IME_CONTROL,
            IMC_GETCONVERSIONMODE,
            0,
        )
    )

    return open_status, conversion, "SendMessageW OK"


def set_open_status(ime_hwnd, state):
    if not ime_hwnd:
        return None
    return signed_lresult(
        user32.SendMessageW(
            ime_hwnd,
            WM_IME_CONTROL,
            IMC_SETOPENSTATUS,
            state,
        )
    )


def set_conversion_mode(ime_hwnd, mode):
    if not ime_hwnd:
        return None
    return signed_lresult(
        user32.SendMessageW(
            ime_hwnd,
            WM_IME_CONTROL,
            IMC_SETCONVERSIONMODE,
            mode,
        )
    )


def read_with_himc(hwnd):
    if not hwnd:
        return None, None, None, "foreground window unavailable"

    himc = imm32.ImmGetContext(hwnd)
    if not himc:
        return None, None, None, "ImmGetContext returned NULL"

    try:
        open_status = imm32.ImmGetOpenStatus(himc)
        conversion = ctypes.c_ulong()
        sentence = ctypes.c_ulong()
        ok = imm32.ImmGetConversionStatus(
            himc,
            ctypes.byref(conversion),
            ctypes.byref(sentence),
        )
        if not ok:
            conversion_value = None
            sentence_value = None
        else:
            conversion_value = conversion.value
            sentence_value = sentence.value
        return bool(open_status), conversion_value, sentence_value, "ImmGetContext OK"
    finally:
        imm32.ImmReleaseContext(hwnd, himc)


def set_himc_open(hwnd, state):
    himc = imm32.ImmGetContext(hwnd)
    if not himc:
        return None
    try:
        return bool(imm32.ImmSetOpenStatus(himc, state))
    finally:
        imm32.ImmReleaseContext(hwnd, himc)


def set_himc_conversion(hwnd, mode):
    himc = imm32.ImmGetContext(hwnd)
    if not himc:
        return None
    try:
        conversion = ctypes.c_ulong(mode)
        sentence = ctypes.c_ulong(0)
        return bool(
            imm32.ImmSetConversionStatus(
                himc,
                conversion.value,
                sentence.value,
            )
        )
    finally:
        imm32.ImmReleaseContext(hwnd, himc)


def main():
    root = tk.Tk()
    root.title("IMM32 IME Probe")
    root.geometry("720x430")

    status_var = tk.StringVar(value="Waiting...")
    layout_var = tk.StringVar(value="Layout: reading...")
    log = tk.Text(root, height=11, width=82)
    entry = tk.Entry(root, width=82)

    def refresh():
        hwnd, thread_id, hkl, ime_hwnd = get_targets()
        layout = get_layout_info(hkl)

        layout_var.set(
            "Layout: isIME=%s  KLID=%s  description=%s  imeFile=%s"
            % (
                1 if layout["is_ime"] else 0,
                layout["klid"],
                layout["description"],
                layout["ime_file"],
            )
        )

        open_status, conversion, message = read_with_send_message(hwnd, ime_hwnd)
        himc_open, himc_conversion, sentence, himc_message = read_with_himc(hwnd)

        status_var.set(
            "WM_IME_CONTROL: open=%s conversion=%s | "
            "ImmContext: open=%s conversion=%s sentence=%s | %s"
            % (
                open_status if open_status is not None else "N/A",
                "0x%08X" % conversion if conversion is not None else "N/A",
                himc_open if himc_open is not None else "N/A",
                "0x%08X" % himc_conversion if himc_conversion is not None else "N/A",
                "0x%08X" % sentence if sentence is not None else "N/A",
                "%s; %s" % (message, himc_message),
            )
        )

    def append_result(name, result):
        log.insert("end", "%s: %s\n" % (name, result))
        log.see("end")
        refresh()

    def send_open(state, label):
        _, _, _, ime_hwnd = get_targets()
        append_result(label, set_open_status(ime_hwnd, state))

    def send_conversion(mode, label):
        _, _, _, ime_hwnd = get_targets()
        append_result(label, set_conversion_mode(ime_hwnd, mode))

    def send_sequence(mode, label):
        _, _, _, ime_hwnd = get_targets()
        open_result = set_open_status(
            ime_hwnd,
            1 if mode == MICROSOFT_PINYIN_CHINESE else 0,
        )
        conversion_result = set_conversion_mode(ime_hwnd, mode)
        append_result(
            label,
            "open=%s conversion=%s"
            % (open_result, conversion_result),
        )

    def himc_open(state, label):
        hwnd, _, _, _ = get_targets()
        append_result(label, set_himc_open(hwnd, state))

    def himc_conversion(mode, label):
        hwnd, _, _, _ = get_targets()
        append_result(label, set_himc_conversion(hwnd, mode))

    tk.Label(root, text="Test IMM32 input here:", anchor="w").pack(
        fill="x", padx=10, pady=(10, 2)
    )
    entry.pack(fill="x", padx=10)

    tk.Label(root, textvariable=status_var, anchor="w", justify="left").pack(
        fill="x", padx=10, pady=(8, 2)
    )
    tk.Label(
        root,
        textvariable=layout_var,
        anchor="w",
        justify="left",
        font=("Consolas", 9),
    ).pack(fill="x", padx=10, pady=(0, 8))

    row1 = tk.Frame(root)
    row1.pack(fill="x", padx=10)
    tk.Button(row1, text="Read Now", command=refresh).pack(side="left")
    tk.Button(
        row1,
        text="Open=English",
        command=lambda: send_open(0, "WM IMC_SETOPENSTATUS English"),
    ).pack(side="left", padx=4)
    tk.Button(
        row1,
        text="Open=Chinese",
        command=lambda: send_open(1, "WM IMC_SETOPENSTATUS Chinese"),
    ).pack(side="left", padx=4)

    row2 = tk.Frame(root)
    row2.pack(fill="x", padx=10, pady=6)
    tk.Button(
        row2,
        text="Conversion English",
        command=lambda: send_conversion(
            MICROSOFT_PINYIN_ENGLISH,
            "WM IMC_SETCONVERSIONMODE English",
        ),
    ).pack(side="left")
    tk.Button(
        row2,
        text="Conversion Chinese",
        command=lambda: send_conversion(
            MICROSOFT_PINYIN_CHINESE,
            "WM IMC_SETCONVERSIONMODE Chinese",
        ),
    ).pack(side="left", padx=4)

    row3 = tk.Frame(root)
    row3.pack(fill="x", padx=10)
    tk.Button(
        row3,
        text="Sequence Chinese",
        command=lambda: send_sequence(
            MICROSOFT_PINYIN_CHINESE,
            "WM sequence Chinese",
        ),
    ).pack(side="left")
    tk.Button(
        row3,
        text="Sequence English",
        command=lambda: send_sequence(
            MICROSOFT_PINYIN_ENGLISH,
            "WM sequence English",
        ),
    ).pack(side="left", padx=4)
    tk.Button(
        row3,
        text="HIMC Chinese",
        command=lambda: himc_conversion(
            MICROSOFT_PINYIN_CHINESE,
            "HIMC set conversion Chinese",
        ),
    ).pack(side="left", padx=4)
    tk.Button(
        row3,
        text="HIMC English",
        command=lambda: himc_conversion(
            MICROSOFT_PINYIN_ENGLISH,
            "HIMC set conversion English",
        ),
    ).pack(side="left", padx=4)

    tk.Label(root, text="Operation log:", anchor="w").pack(
        fill="x", padx=10, pady=(8, 2)
    )
    log.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def on_close():
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    refresh()
    root.after(250, lambda: (refresh(), root.after(250, lambda: None)))
    root.mainloop()


if __name__ == "__main__":
    main()
