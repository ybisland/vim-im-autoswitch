import ctypes
import tkinter as tk
import uuid
from ctypes import wintypes


COINIT_APARTMENTTHREADED = 0x2
CLSCTX_INPROC_SERVER = 0x1
VT_I4 = 3
TF_CONVERSIONMODE_NATIVE = 0x0001
TF_CONVERSIONMODE_ALPHANUMERIC = 0x0000
MICROSOFT_PINYIN_CHINESE = 0x0401

CLSID_TF_THREAD_MGR = "529A9E6B-6587-4F23-AB9E-9C7D683E3C50"
CLSID_TF_INPUT_PROCESSOR_PROFILES = "33C53A50-F456-4884-B049-85FD643ECFED"
IID_ITF_THREAD_MGR = "AA80E801-2021-11D2-93E0-0060B067B86E"
IID_ITF_COMPARTMENT_MGR = "7DCF57AC-18AD-438B-824D-979BFFB74B7C"
IID_ITF_COMPARTMENT = "BB08F7A7-93F0-40C9-AC13-2D4B9B82F6F1"
IID_ITF_INPUT_PROCESSOR_PROFILE_MGR = "71C6E74C-0F28-11D8-A82A-00065B84435C"
IID_ITF_INPUT_PROCESSOR_PROFILES = "1F02B6C5-7842-4EE6-8A0B-9A24183A95CA"
TF_IPP_FLAG_ACTIVE = 0x00000001
TF_IPP_FLAG_ENABLED = 0x00000002
TF_PROFILETYPE_KEYBOARDLAYOUT = 0x0002

GUID_KEYBOARD_OPENCLOSE = "58273AAD-01BB-4164-95C6-75B5A0B5162D"
GUID_KEYBOARD_INPUTMODE_CONVERSION = "CCF05DD8-4A87-11D7-A6E2-00065B84435C"
GUID_TFCAT_TIP_KEYBOARD = "34745C63-B2F0-4784-8B67-5E12C8701A31"
TF_PROFILETYPE_INPUTPROCESSOR = 0x0001


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_ulong),
        ("Data2", ctypes.c_ushort),
        ("Data3", ctypes.c_ushort),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class TF_INPUTPROCESSORPROFILE(ctypes.Structure):
    _fields_ = [
        ("dwProfileType", ctypes.c_ulong),
        ("langid", ctypes.c_ushort),
        ("clsid", GUID),
        ("guidProfile", GUID),
        ("catid", GUID),
        ("hklSubstitute", ctypes.c_void_p),
        ("dwCaps", ctypes.c_ulong),
        ("hkl", ctypes.c_void_p),
        ("dwFlags", ctypes.c_ulong),
    ]


class VARIANT_UNION(ctypes.Union):
    _fields_ = [
        ("llVal", ctypes.c_longlong),
        ("lVal", ctypes.c_long),
        ("bVal", ctypes.c_ubyte),
        ("iVal", ctypes.c_short),
        ("fltVal", ctypes.c_float),
        ("dblVal", ctypes.c_double),
        ("boolVal", ctypes.c_ushort),
        ("pdispVal", ctypes.c_void_p),
    ]


class VARIANT(ctypes.Structure):
    _fields_ = [
        ("vt", ctypes.c_ushort),
        ("wReserved1", ctypes.c_ushort),
        ("wReserved2", ctypes.c_ushort),
        ("wReserved3", ctypes.c_ushort),
        ("value", VARIANT_UNION),
    ]


def make_guid(value):
    parsed = uuid.UUID(value)
    return GUID(
        parsed.time_low,
        parsed.time_mid,
        parsed.time_hi_version,
        (ctypes.c_ubyte * 8).from_buffer_copy(parsed.bytes[8:]),
    )


def format_guid(guid):
    data4 = bytes(guid.Data4)
    return (
        f"{guid.Data1:08X}-{guid.Data2:04X}-{guid.Data3:04X}-"
        f"{data4[:2].hex().upper()}-{data4[2:].hex().upper()}"
    )


def vtable(interface, index):
    table = ctypes.cast(interface, ctypes.POINTER(ctypes.c_void_p)).contents.value
    if not table:
        raise RuntimeError("Null COM interface")
    method = ctypes.cast(
        table + ctypes.sizeof(ctypes.c_void_p) * index,
        ctypes.POINTER(ctypes.c_void_p),
    ).contents.value
    if not method:
        raise RuntimeError("Null COM method")
    return method


ole32 = ctypes.windll.ole32
ole32.CoInitializeEx.argtypes = [wintypes.LPVOID, ctypes.c_ulong]
ole32.CoInitializeEx.restype = ctypes.c_long
ole32.CoCreateInstance.argtypes = [
    ctypes.POINTER(GUID),
    ctypes.c_void_p,
    ctypes.c_ulong,
    ctypes.POINTER(GUID),
    ctypes.POINTER(ctypes.c_void_p),
]
ole32.CoCreateInstance.restype = ctypes.c_long
ole32.CoUninitialize.argtypes = []
ole32.CoUninitialize.restype = None
ole32.CoTaskMemFree.argtypes = [wintypes.LPVOID]
ole32.CoTaskMemFree.restype = None

oleaut32 = ctypes.windll.oleaut32
oleaut32.SysStringLen.argtypes = [ctypes.c_void_p]
oleaut32.SysStringLen.restype = ctypes.c_uint
oleaut32.SysFreeString.argtypes = [ctypes.c_void_p]
oleaut32.SysFreeString.restype = None


class TsfProbe:
    def __init__(self):
        hr = ole32.CoInitializeEx(None, COINIT_APARTMENTTHREADED)
        if hr < 0:
            raise RuntimeError("CoInitializeEx failed: 0x%08X" % (hr & 0xFFFFFFFF))

        clsid = make_guid(CLSID_TF_THREAD_MGR)
        iid_thread = make_guid(IID_ITF_THREAD_MGR)
        self.thread_mgr = ctypes.c_void_p()

        hr = ole32.CoCreateInstance(
            ctypes.byref(clsid),
            None,
            CLSCTX_INPROC_SERVER,
            ctypes.byref(iid_thread),
            ctypes.byref(self.thread_mgr),
        )
        if hr < 0:
            raise RuntimeError("CoCreateInstance failed: 0x%08X" % (hr & 0xFFFFFFFF))

        activate = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong))
        activate_fn = activate(vtable(self.thread_mgr, 3))
        self.client_id = ctypes.c_ulong()
        hr = activate_fn(self.thread_mgr, ctypes.byref(self.client_id))
        if hr < 0:
            raise RuntimeError("ITfThreadMgr.Activate failed: 0x%08X" % (hr & 0xFFFFFFFF))

        get_global = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))
        get_global_fn = get_global(vtable(self.thread_mgr, 13))
        self.comp_mgr = ctypes.c_void_p()
        hr = get_global_fn(self.thread_mgr, ctypes.byref(self.comp_mgr))
        if hr < 0:
            self.comp_mgr = ctypes.c_void_p()

        iid_comp_mgr = make_guid(IID_ITF_COMPARTMENT_MGR)
        thread_comp_mgr = ctypes.c_void_p()
        query_interface = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.c_void_p,
            ctypes.POINTER(GUID),
            ctypes.POINTER(ctypes.c_void_p),
        )
        query_interface_fn = query_interface(vtable(self.thread_mgr, 0))
        hr_query = query_interface_fn(
            self.thread_mgr,
            ctypes.byref(iid_comp_mgr),
            ctypes.byref(thread_comp_mgr),
        )
        if hr_query >= 0 and thread_comp_mgr.value:
            if getattr(self, "comp_mgr", None) and self.comp_mgr.value:
                release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
                release(vtable(self.comp_mgr, 2))(self.comp_mgr)
            self.comp_mgr = thread_comp_mgr

        clsid_profiles = make_guid(CLSID_TF_INPUT_PROCESSOR_PROFILES)

        iid_profile_mgr = make_guid(IID_ITF_INPUT_PROCESSOR_PROFILE_MGR)
        self.profile_mgr = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(
            ctypes.byref(clsid_profiles),
            None,
            CLSCTX_INPROC_SERVER,
            ctypes.byref(iid_profile_mgr),
            ctypes.byref(self.profile_mgr),
        )

        iid_profiles = make_guid(IID_ITF_INPUT_PROCESSOR_PROFILES)
        self.profiles = ctypes.c_void_p()
        hr_profiles = ole32.CoCreateInstance(
            ctypes.byref(clsid_profiles),
            None,
            CLSCTX_INPROC_SERVER,
            ctypes.byref(iid_profiles),
            ctypes.byref(self.profiles),
        )
        self.profile_hr = hr
        self.profiles_hr = hr_profiles

        self.open_guid = make_guid(GUID_KEYBOARD_OPENCLOSE)
        self.conversion_guid = make_guid(GUID_KEYBOARD_INPUTMODE_CONVERSION)

    def get_compartment(self, guid):
        if not getattr(self, "comp_mgr", None) or not self.comp_mgr.value:
            return None, -1

        get_compartment = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.c_void_p,
            ctypes.POINTER(GUID),
            ctypes.POINTER(ctypes.c_void_p),
        )
        get_compartment_fn = get_compartment(vtable(self.comp_mgr, 3))
        compartment = ctypes.c_void_p()
        hr = get_compartment_fn(
            self.comp_mgr,
            ctypes.byref(guid),
            ctypes.byref(compartment),
        )
        if hr < 0:
            return None, hr
        return compartment, hr

    def get_dword(self, guid):
        compartment, hr = self.get_compartment(guid)
        if compartment is None:
            return None, hr, None

        get_value = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.c_void_p,
            ctypes.POINTER(VARIANT),
        )
        get_value_fn = get_value(vtable(compartment, 4))
        value = VARIANT()
        hr = get_value_fn(compartment, ctypes.byref(value))

        release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
        release(vtable(compartment, 2))(compartment)

        if hr < 0:
            return None, hr, None
        if value.vt != VT_I4:
            return None, hr, value.vt
        return value.value.lVal & 0xFFFFFFFF, hr, VT_I4

    def set_dword(self, guid, mode):
        compartment, hr = self.get_compartment(guid)
        if compartment is None:
            return hr

        value = VARIANT()
        value.vt = VT_I4
        value.value.lVal = mode

        set_value = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.c_void_p,
            ctypes.c_ulong,
            ctypes.POINTER(VARIANT),
        )
        set_value_fn = set_value(vtable(compartment, 3))
        hr = set_value_fn(compartment, self.client_id.value, ctypes.byref(value))

        release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
        release(vtable(compartment, 2))(compartment)
        return hr

    def get_profile_description(self, profile):
        if not getattr(self, "profiles", None) or not self.profiles.value:
            return None

        get_description = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.c_void_p,
            ctypes.POINTER(GUID),
            ctypes.c_ushort,
            ctypes.POINTER(GUID),
            ctypes.POINTER(ctypes.c_void_p),
        )
        get_description_fn = get_description(vtable(self.profiles, 12))
        bstr = ctypes.c_void_p()
        hr = get_description_fn(
            self.profiles,
            ctypes.byref(profile.clsid),
            profile.langid,
            ctypes.byref(profile.guidProfile),
            ctypes.byref(bstr),
        )
        if hr < 0 or not bstr.value:
            return None

        length = oleaut32.SysStringLen(bstr)
        description = ctypes.wstring_at(bstr.value, length)
        oleaut32.SysFreeString(bstr)
        return description

    def get_language_ids(self):
        if not getattr(self, "profiles", None) or not self.profiles.value:
            return [], self.profiles_hr

        get_language_list = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.POINTER(ctypes.c_ushort)),
            ctypes.POINTER(ctypes.c_ulong),
        )
        get_language_list_fn = get_language_list(vtable(self.profiles, 15))
        langids = ctypes.POINTER(ctypes.c_ushort)()
        count = ctypes.c_ulong()
        hr = get_language_list_fn(
            self.profiles,
            ctypes.byref(langids),
            ctypes.byref(count),
        )
        if hr < 0:
            return [], hr

        values = [langids[i] for i in range(count.value)]
        if langids:
            ole32.CoTaskMemFree(langids)
        return values, hr

    def enumerate_profiles(self):
        if not getattr(self, "profile_mgr", None) or not self.profile_mgr.value:
            return [], self.profile_hr

        langids, hr = self.get_language_ids()
        if not langids:
            langids = [0x0804, 0x0404, 0x0409]

        enum_profiles = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.c_void_p,
            ctypes.c_ushort,
            ctypes.POINTER(ctypes.c_void_p),
        )
        enum_profiles_fn = enum_profiles(vtable(self.profile_mgr, 6))

        profiles = []
        seen = set()

        for langid in langids:
            enumerator = ctypes.c_void_p()
            hr = enum_profiles_fn(
                self.profile_mgr,
                langid,
                ctypes.byref(enumerator),
            )
            if hr < 0 or not enumerator.value:
                continue

            try:
                next_profile = ctypes.WINFUNCTYPE(
                    ctypes.c_long,
                    ctypes.c_void_p,
                    ctypes.c_ulong,
                    ctypes.POINTER(TF_INPUTPROCESSORPROFILE),
                    ctypes.POINTER(ctypes.c_ulong),
                )
                next_profile_fn = next_profile(vtable(enumerator, 4))

                while True:
                    profile = TF_INPUTPROCESSORPROFILE()
                    fetched = ctypes.c_ulong()
                    hr_next = next_profile_fn(
                        enumerator,
                        1,
                        ctypes.byref(profile),
                        ctypes.byref(fetched),
                    )
                    if hr_next < 0 or fetched.value != 1:
                        break

                    key = (
                        profile.dwProfileType,
                        profile.langid,
                        format_guid(profile.clsid),
                        format_guid(profile.guidProfile),
                        format_guid(profile.catid),
                    )
                    if key in seen:
                        continue
                    seen.add(key)

                    profiles.append({
                        "description": self.get_profile_description(profile),
                        "profile_type": profile.dwProfileType,
                        "langid": profile.langid,
                        "clsid": format_guid(profile.clsid),
                        "guid_profile": format_guid(profile.guidProfile),
                        "catid": format_guid(profile.catid),
                        "flags": profile.dwFlags,
                        "hkl": ctypes.cast(profile.hkl, ctypes.c_void_p).value,
                        "hkl_substitute": ctypes.cast(
                            profile.hklSubstitute,
                            ctypes.c_void_p,
                        ).value,
                    })
            finally:
                release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
                release(vtable(enumerator, 2))(enumerator)

        return profiles, hr

    def get_active_profile(self):
        if not getattr(self, "profile_mgr", None) or not self.profile_mgr.value:
            return None, self.profile_hr

        get_active_profile = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.c_void_p,
            ctypes.POINTER(GUID),
            ctypes.POINTER(TF_INPUTPROCESSORPROFILE),
        )
        get_active_profile_fn = get_active_profile(vtable(self.profile_mgr, 10))
        category = make_guid(GUID_TFCAT_TIP_KEYBOARD)
        profile = TF_INPUTPROCESSORPROFILE()
        hr = get_active_profile_fn(
            self.profile_mgr,
            ctypes.byref(category),
            ctypes.byref(profile),
        )
        if hr < 0:
            return None, hr

        description = self.get_profile_description(profile)

        return {
            "description": description,
            "profile_type": profile.dwProfileType,
            "langid": profile.langid,
            "clsid": format_guid(profile.clsid),
            "guid_profile": format_guid(profile.guidProfile),
            "catid": format_guid(profile.catid),
            "flags": profile.dwFlags,
            "hkl": ctypes.cast(profile.hkl, ctypes.c_void_p).value,
            "hkl_substitute": ctypes.cast(profile.hklSubstitute, ctypes.c_void_p).value,
        }, hr

    def close(self):
        release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)

        if getattr(self, "profiles", None) and self.profiles.value:
            release(vtable(self.profiles, 2))(self.profiles)

        if getattr(self, "profile_mgr", None) and self.profile_mgr.value:
            release(vtable(self.profile_mgr, 2))(self.profile_mgr)

        if getattr(self, "comp_mgr", None):
            release(vtable(self.comp_mgr, 2))(self.comp_mgr)

        if getattr(self, "thread_mgr", None):
            deactivate = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)
            deactivate(vtable(self.thread_mgr, 4))(self.thread_mgr)

            release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
            release(vtable(self.thread_mgr, 2))(self.thread_mgr)

        ole32.CoUninitialize()


def format_hr(hr):
    if hr is None:
        return "N/A"
    if hr < 0:
        return "0x%08X" % (hr & 0xFFFFFFFF)
    return "0x%08X" % hr


def main():
    probe = TsfProbe()

    root = tk.Tk()
    root.title("TSF IME Probe")
    root.geometry("760x650")

    status = tk.StringVar(value="Waiting...")
    profile_status = tk.StringVar(value="Input method: reading...")
    log = tk.Text(root, height=8, width=62)
    entry = tk.Entry(root, width=62)

    def read_status():
        open_state, open_hr, open_vt = probe.get_dword(probe.open_guid)
        conversion, conversion_hr, conversion_vt = probe.get_dword(probe.conversion_guid)
        profile, profile_hr = probe.get_active_profile()

        if profile:
            profile_name = profile["description"] or "Unnamed TSF input processor"
            profile_text = (
                "Input method: %s\n"
                "CLSID=%s\n"
                "profile=%s  langid=0x%04X  type=%s  flags=0x%08X  hr=%s"
                % (
                    profile_name,
                    profile["clsid"],
                    profile["guid_profile"],
                    profile["langid"],
                    profile["profile_type"],
                    profile["flags"],
                    format_hr(profile_hr),
                )
            )
        else:
            profile_text = "Input method: N/A (hr=%s)" % format_hr(profile_hr)
        profile_status.set(profile_text)

        if conversion is None:
            native = "N/A"
            conversion_text = "N/A"
        else:
            native = "1" if conversion & TF_CONVERSIONMODE_NATIVE else "0"
            conversion_text = "0x%08X" % conversion

        text = (
            "open=%s (hr=%s, vt=%s)  conversion=%s (hr=%s, vt=%s)  native=%s"
            % (
                open_state if open_state is not None else "N/A",
                format_hr(open_hr),
                "N/A" if open_vt is None else open_vt,
                conversion_text,
                format_hr(conversion_hr),
                "N/A" if conversion_vt is None else conversion_vt,
                native,
            )
        )
        status.set(text)
        return open_state, conversion

    def refresh():
        read_status()
        root.after(250, refresh)

    def set_native():
        _, conversion = read_status()
        hr = probe.set_dword(
            probe.conversion_guid,
            MICROSOFT_PINYIN_CHINESE,
        )
        log.insert("end", "Set Chinese/native: hr=%s\n" % format_hr(hr))
        log.see("end")
        read_status()

    def set_english():
        _, conversion = read_status()
        hr = probe.set_dword(
            probe.conversion_guid,
            TF_CONVERSIONMODE_ALPHANUMERIC,
        )
        log.insert("end", "Set English/alphanumeric: hr=%s\n" % format_hr(hr))
        log.see("end")
        read_status()

    all_profiles = tk.Text(root, height=12, width=88, font=("Consolas", 9))

    def refresh_all_profiles():
        profiles, hr = probe.enumerate_profiles()
        all_profiles.delete("1.0", "end")

        all_profiles.insert(
            "end",
            "Enumerated TSF profiles (hr=%s, count=%d)\n\n"
            % (format_hr(hr), len(profiles)),
        )

        if not profiles:
            all_profiles.insert("end", "No profiles returned.\n")
            return

        for index, profile in enumerate(profiles, 1):
            name = profile["description"] or "Unnamed"
            profile_type = (
                "inputprocessor"
                if profile["profile_type"] == TF_PROFILETYPE_INPUTPROCESSOR
                else "keyboardlayout"
                if profile["profile_type"] == TF_PROFILETYPE_KEYBOARDLAYOUT
                else str(profile["profile_type"])
            )
            active = "active" if profile["flags"] & TF_IPP_FLAG_ACTIVE else ""
            enabled = "enabled" if profile["flags"] & TF_IPP_FLAG_ENABLED else ""
            state = " ".join(part for part in (active, enabled) if part) or "inactive"

            all_profiles.insert(
                "end",
                "[%02d] %s\n"
                "    name: %s\n"
                "    langid: 0x%04X  type: %s  state: %s\n"
                "    clsid: %s\n"
                "    profile: %s\n"
                "    catid: %s\n"
                "    hkl: 0x%08X  hklSubstitute: 0x%08X  flags: 0x%08X\n\n"
                % (
                    index,
                    profile_type,
                    name,
                    profile["langid"],
                    profile_type,
                    state,
                    profile["clsid"],
                    profile["guid_profile"],
                    profile["catid"],
                    profile["hkl"] or 0,
                    profile["hkl_substitute"] or 0,
                    profile["flags"],
                ),
            )

    tk.Label(root, text="Test TSF input here:", anchor="w").pack(fill="x", padx=10, pady=(10, 2))
    entry.pack(fill="x", padx=10)
    tk.Label(root, textvariable=status, anchor="w", justify="left").pack(
        fill="x", padx=10, pady=8
    )
    tk.Label(
        root,
        textvariable=profile_status,
        anchor="w",
        justify="left",
        font=("Consolas", 9),
    ).pack(fill="x", padx=10, pady=(0, 8))

    buttons = tk.Frame(root)
    buttons.pack(fill="x", padx=10)
    tk.Button(buttons, text="Set Chinese", command=set_native).pack(side="left")
    tk.Button(buttons, text="Set English", command=set_english).pack(side="left", padx=8)
    tk.Button(buttons, text="Read Now", command=read_status).pack(side="left")
    tk.Button(
        buttons,
        text="Refresh All Profiles",
        command=refresh_all_profiles,
    ).pack(side="left", padx=8)

    tk.Label(root, text="Installed/enumerated profiles:", anchor="w").pack(
        fill="x", padx=10, pady=(8, 2)
    )
    all_profiles.pack(fill="both", expand=False, padx=10, pady=(0, 8))

    tk.Label(root, text="Operation log:", anchor="w").pack(fill="x", padx=10, pady=(8, 2))
    log.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    refresh()
    refresh_all_profiles()

    def on_close():
        probe.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
