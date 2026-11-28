"""
Мыльные пузыри на рабочем столе (Windows, только стандартная библиотека Python).

Раз в случайное время снизу экрана поднимается стайка пузырей.
Внутри каждого пузыря - иконка приложения из папки APPS_FOLDER.
Кликнешь по пузырю - он лопнет и запустится это приложение.

Куда класть приложения: в папку "apps" рядом с этим файлом (создаётся сама).
Кладите туда ярлыки (.lnk) или .exe / .url / .bat / .cmd.
Окно прозрачное и пропускает клики сквозь себя, мешать работе не должно.
Автозапуск: при старте скрипт сам прописывается в автозапуск Windows
(отключить: AUTOSTART = False в настройках и один раз запустить).
Выход: Ctrl+Shift+Q (до следующего запуска Windows)
"""
import base64
import ctypes
import ctypes.wintypes as wt
import math
import os
import random
import struct
import sys
import tempfile
import tkinter as tk
import wave
import winreg
import winsound
import zlib

# ===================== НАСТРОЙКИ =====================
APPS_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "apps")
# можно указать свою папку, например: APPS_FOLDER = r"C:\Users\Имя\Desktop\МоиПрограммы"
APP_EXT = (".lnk", ".exe", ".url", ".bat", ".cmd")

AUTOSTART = True         # запускаться вместе с Windows (False - убрать из автозапуска)

SOUND = True             # звук лопанья (False - тишина)
VOLUME = 0.35            # громкость от 0 до 1 (0.35 - мягкий, тихий "пок")

INTERVAL_MIN = 20        # мин. пауза между стайками, сек
INTERVAL_MAX = 60        # макс. пауза между стайками, сек
BUBBLES_MIN = 6          # пузырей в стайке (от)
BUBBLES_MAX = 14         # пузырей в стайке (до)
SIZE_MIN = 28            # радиус пузыря (от), px (иконка 32px, меньше не стоит)
SIZE_MAX = 50            # радиус пузыря (до), px
SPEED_MIN = 1.0          # скорость подъёма (от), px за кадр
SPEED_MAX = 2.6          # скорость подъёма (до)
EMPTY_CHANCE = 0.4       # шанс, что пузырь будет пустым (без иконки, просто полопать)
EMPTY_SIZE_MIN = 12      # пустые пузыри могут быть помельче
POP_CHANCE = 0.3         # шанс, что пузырь лопнет сам, не долетев до верха
FRAME_MS = 16            # ~60 кадров в секунду
# ======================================================

KEY = "#010101"          # этот цвет станет прозрачным

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
shell32 = ctypes.windll.shell32
kernel32 = ctypes.windll.kernel32

user32.GetDC.argtypes = [ctypes.c_void_p]
user32.GetDC.restype = ctypes.c_void_p
user32.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
user32.GetIconInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
user32.DestroyIcon.argtypes = [ctypes.c_void_p]
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
gdi32.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint,
                            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
gdi32.GetObjectW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
shell32.SHGetFileInfoW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_void_p,
                                   ctypes.c_uint, ctypes.c_uint]
shell32.SHGetFileInfoW.restype = ctypes.c_size_t
kernel32.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
kernel32.GetModuleHandleW.restype = ctypes.c_void_p

HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, ctypes.c_size_t, ctypes.c_ssize_t)
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, ctypes.c_void_p, ctypes.c_uint]
user32.SetWindowsHookExW.restype = ctypes.c_void_p
user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_size_t, ctypes.c_ssize_t]
user32.CallNextHookEx.restype = ctypes.c_ssize_t
user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]


# ---------- иконки файлов ----------
class SHFILEINFO(ctypes.Structure):
    _fields_ = [("hIcon", ctypes.c_void_p), ("iIcon", ctypes.c_int),
                ("dwAttributes", ctypes.c_uint32),
                ("szDisplayName", ctypes.c_wchar * 260), ("szTypeName", ctypes.c_wchar * 80)]


class ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", ctypes.c_int), ("xHotspot", ctypes.c_uint32),
                ("yHotspot", ctypes.c_uint32), ("hbmMask", ctypes.c_void_p),
                ("hbmColor", ctypes.c_void_p)]


class BITMAP(ctypes.Structure):
    _fields_ = [("bmType", ctypes.c_long), ("bmWidth", ctypes.c_long),
                ("bmHeight", ctypes.c_long), ("bmWidthBytes", ctypes.c_long),
                ("bmPlanes", ctypes.c_ushort), ("bmBitsPixel", ctypes.c_ushort),
                ("bmBits", ctypes.c_void_p)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_long),
                ("biHeight", ctypes.c_long), ("biPlanes", ctypes.c_ushort),
                ("biBitCount", ctypes.c_ushort), ("biCompression", ctypes.c_uint32),
                ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_long),
                ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", ctypes.c_uint32),
                ("biClrImportant", ctypes.c_uint32)]


def dib_bits(hbm, w, h):
    """Пиксели bitmap в виде BGRA-байтов (сверху вниз)."""
    bmi = BITMAPINFOHEADER()
    bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.biWidth, bmi.biHeight = w, -h
    bmi.biPlanes, bmi.biBitCount = 1, 32
    buf = ctypes.create_string_buffer(w * h * 4)
    hdc = user32.GetDC(None)
    gdi32.GetDIBits(hdc, hbm, 0, h, buf, ctypes.byref(bmi), 0)
    user32.ReleaseDC(None, hdc)
    return buf.raw


def to_png(w, h, rgba):
    rows = b"".join(b"\x00" + bytes(rgba[y * w * 4:(y + 1) * w * 4]) for y in range(h))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows))
            + chunk(b"IEND", b""))


def file_icon_png(path):
    """PNG-байты иконки файла/ярлыка (32x32) или None."""
    info = SHFILEINFO()
    ii = ICONINFO()
    shell32.SHGetFileInfoW(path, 0, ctypes.byref(info), ctypes.sizeof(info), 0x100)  # SHGFI_ICON
    if not info.hIcon:
        return None
    try:
        if not user32.GetIconInfo(info.hIcon, ctypes.byref(ii)) or not ii.hbmColor:
            return None
        bm = BITMAP()
        gdi32.GetObjectW(ii.hbmColor, ctypes.sizeof(bm), ctypes.byref(bm))
        w, h = bm.bmWidth, bm.bmHeight
        color = dib_bits(ii.hbmColor, w, h)
        out = bytearray(w * h * 4)
        out[0::4], out[1::4], out[2::4] = color[2::4], color[1::4], color[0::4]
        if any(color[3::4]):                       # у иконки есть альфа-канал
            out[3::4] = bytes(255 if a >= 128 else 0 for a in color[3::4])
        else:                                      # старый стиль: прозрачность по маске
            mask = dib_bits(ii.hbmMask, w, h)
            out[3::4] = bytes(255 if m < 128 else 0 for m in mask[0::4])
        return to_png(w, h, out)
    finally:
        if ii.hbmColor:
            gdi32.DeleteObject(ii.hbmColor)
        if ii.hbmMask:
            gdi32.DeleteObject(ii.hbmMask)
        user32.DestroyIcon(info.hIcon)


def scan_apps():
    try:
        os.makedirs(APPS_FOLDER, exist_ok=True)
        return [os.path.join(APPS_FOLDER, f) for f in sorted(os.listdir(APPS_FOLDER))
                if f.lower().endswith(APP_EXT)]
    except Exception:
        return []


def launch(path):
    try:
        os.startfile(path)
    except Exception:
        pass


SOUND_FILES = []
SOUND_VARIANTS = 8


def make_sounds():
    """Синтезирует мягкие "поки" разной высоты (внешние файлы не нужны)."""
    global SOUND_FILES
    SOUND_FILES = []
    if not SOUND:
        return
    try:
        folder = os.path.join(tempfile.gettempdir(), "soapbubbles_sounds")
        os.makedirs(folder, exist_ok=True)
        rate = 22050
        n = int(rate * 0.14)
        for i in range(SOUND_VARIANTS):
            f_end = 900 - i * 80                 # 0-й вариант самый высокий, последний самый низкий
            f_start = f_end * 0.45               # лёгкий взлёт тона - получается мягкий "бульк"
            phase = 0.0
            frames = bytearray()
            for k in range(n):
                t = k / rate
                f = f_end - (f_end - f_start) * math.exp(-t / 0.018)
                phase += math.tau * f / rate
                env = min(1.0, t / 0.004) * math.exp(-t / 0.035)   # плавное начало, быстрое затухание
                fade = min(1.0, (n - k) / (rate * 0.01))
                s = (math.sin(phase) + 0.25 * math.sin(2 * phase)) * env * fade * VOLUME
                frames += struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767))
            path = os.path.join(folder, f"pop{i}.wav")
            with wave.open(path, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(bytes(frames))
            SOUND_FILES.append(path)
    except Exception:
        SOUND_FILES = []


def play_pop(radius):
    """Большие пузыри лопаются ниже, маленькие - выше."""
    if not SOUND_FILES:
        return
    try:
        t = (radius - EMPTY_SIZE_MIN) / max(1, SIZE_MAX - EMPTY_SIZE_MIN)
        idx = round(max(0.0, min(1.0, t)) * (SOUND_VARIANTS - 1)) + random.choice((-1, 0, 0, 1))
        idx = max(0, min(SOUND_VARIANTS - 1, idx))
        winsound.PlaySound(SOUND_FILES[idx], winsound.SND_FILENAME | winsound.SND_ASYNC)
    except Exception:
        pass


def setup_autostart():
    """Добавляет (или убирает) скрипт в автозапуск Windows текущего пользователя."""
    name = "SoapBubbles"
    run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        exe = sys.executable
        if exe.lower().endswith("python.exe"):       # pythonw - чтобы не было чёрного окна
            alt = exe[:-10] + "pythonw.exe"
            if os.path.exists(alt):
                exe = alt
        script = os.path.abspath(__file__)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, run_key) as key:
            if AUTOSTART:
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, f'"{exe}" "{script}"')
            else:
                try:
                    winreg.DeleteValue(key, name)
                except FileNotFoundError:
                    pass
    except Exception:
        pass


# ---------- пузырь ----------
class Bubble:
    def __init__(self, canvas, w, h, app=None, img=None, size_min=SIZE_MIN):
        self.c = canvas
        self.app = app
        self.r = random.randint(size_min, SIZE_MAX)
        self.x0 = random.randint(self.r + 40, w - self.r - 40)
        self.x = self.x0
        self.y = h + self.r + random.randint(0, 150)
        self.vy = random.uniform(SPEED_MIN, SPEED_MAX) * (1.3 - self.r / (SIZE_MAX * 2))
        self.phase = random.uniform(0, math.tau)
        self.amp = random.uniform(15, 45)
        self.freq = random.uniform(0.012, 0.025)
        self.t = 0
        self.pop_y = random.randint(int(h * 0.1), int(h * 0.7)) if random.random() < POP_CHANCE else -self.r * 2
        self.popping = 0
        self.claimed = False
        self.drops = []

        r = self.r
        self.body = canvas.create_oval(0, 0, 2 * r, 2 * r, outline="#a9e3ff", width=2)
        self.inner = canvas.create_oval(0, 0, 2 * r, 2 * r, outline="#ffd6f5", width=1)
        self.icon = canvas.create_image(0, 0, image=img) if img else None
        self.shine = canvas.create_arc(0, 0, 1, 1, start=100, extent=50,
                                       style="arc", outline="#ffffff", width=3)
        self.shine2 = canvas.create_oval(0, 0, 1, 1, outline="#e6f7ff", width=1)
        self.place()

    def place(self):
        x, y, r = self.x, self.y, self.r
        self.c.coords(self.body, x - r, y - r, x + r, y + r)
        k = r * 0.86
        self.c.coords(self.inner, x - k, y - k, x + k, y + k)
        if self.icon:
            self.c.coords(self.icon, x, y)
        s = r * 0.7
        self.c.coords(self.shine, x - s, y - s, x + s, y + s)
        d = max(2, r * 0.09)
        cx, cy = x + r * 0.45, y - r * 0.55
        self.c.coords(self.shine2, cx - d, cy - d, cx + d, cy + d)

    def pop(self):
        """Лопнуть пузырь: исчезает плёнка, разлетаются брызги."""
        if self.popping:
            return
        self.popping = 1
        play_pop(self.r)
        for i in (self.inner, self.shine, self.shine2, self.icon):
            if i:
                self.c.itemconfig(i, state="hidden")
        self.c.itemconfig(self.body, width=1)
        for i in range(10):
            a = math.tau * i / 10 + random.uniform(-0.2, 0.2)
            d = self.c.create_oval(0, 0, 1, 1, fill="#d8f2ff", outline="")
            self.drops.append((d, a, random.uniform(2.5, 5)))

    def hit(self, px, py):
        return (not self.popping and not self.claimed
                and math.hypot(px - self.x, py - self.y) <= self.r + 4)

    def step(self):
        """Возвращает False, когда пузырь нужно удалить."""
        if self.popping:
            self.popping += 1
            k = self.popping
            self.r += 3
            self.place()
            size = max(1, 4 - k * 0.3)
            for d, a, sp in self.drops:
                dist = self.r * 0.8 + k * sp * 1.8
                cx, cy = self.x + math.cos(a) * dist, self.y + math.sin(a) * dist
                self.c.coords(d, cx - size, cy - size, cx + size, cy + size)
            return k < 12
        self.t += 1
        self.y -= self.vy
        self.x = self.x0 + math.sin(self.t * self.freq + self.phase) * self.amp
        self.place()
        if self.y < self.pop_y:
            if self.pop_y < 0:
                return False
            self.pop()
        return True

    def delete(self):
        for i in (self.body, self.inner, self.icon, self.shine, self.shine2):
            if i:
                self.c.delete(i)
        for d, _, _ in self.drops:
            self.c.delete(d)


# ---------- приложение ----------
class App:
    def __init__(self):
        self.root = tk.Tk()
        r = self.root
        r.overrideredirect(True)
        r.attributes("-topmost", True)
        r.attributes("-transparentcolor", KEY)
        self.w, self.h = r.winfo_screenwidth(), r.winfo_screenheight()
        r.geometry(f"{self.w}x{self.h}+0+0")
        r.config(bg=KEY)
        self.canvas = tk.Canvas(r, width=self.w, height=self.h, bg=KEY, highlightthickness=0)
        self.canvas.pack()
        r.update_idletasks()
        self.click_through()
        self.bubbles = []
        self.clicked = []
        self.swallow_up = False
        self.was_down = False
        self.spawn_left = 0
        self.apps = []
        self.queue = []
        self.icons = {}          # путь -> PhotoImage (ссылки надо хранить, иначе картинка пропадёт)
        self.hook = None
        self.install_hook()
        self.wave()
        self.tick()

    # --- окно ---
    def click_through(self):
        try:
            hwnd = user32.GetParent(self.root.winfo_id())
            GWL_EXSTYLE = -20
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            # LAYERED | TRANSPARENT | TOOLWINDOW (нет значка на панели задач)
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | 0x80000 | 0x20 | 0x80)
        except Exception:
            pass

    # --- перехват клика по пузырю (чтобы клик не уходил в окно под ним) ---
    def install_hook(self):
        def mouse_proc(n_code, w_param, l_param):
            try:
                if n_code >= 0:
                    if w_param == 0x201:                      # WM_LBUTTONDOWN
                        pt = wt.POINT()
                        user32.GetCursorPos(ctypes.byref(pt))
                        for b in reversed(self.bubbles):
                            if b.hit(pt.x, pt.y):
                                b.claimed = True
                                self.clicked.append(b)
                                self.swallow_up = True
                                return 1                      # "съесть" клик
                    elif w_param == 0x202 and self.swallow_up:  # WM_LBUTTONUP
                        self.swallow_up = False
                        return 1
            except Exception:
                pass
            return user32.CallNextHookEx(None, n_code, w_param, l_param)

        self._proc = HOOKPROC(mouse_proc)
        try:
            self.hook = user32.SetWindowsHookExW(14, self._proc, kernel32.GetModuleHandleW(None), 0)
        except Exception:
            self.hook = None

    def unhook(self):
        if self.hook:
            user32.UnhookWindowsHookEx(self.hook)
            self.hook = None

    def check_click_fallback(self):
        """Запасной вариант, если хук не установился: клик ловим опросом мыши."""
        down = bool(user32.GetAsyncKeyState(0x01) & 0x8000)
        if down and not self.was_down:
            pt = wt.POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            for b in reversed(self.bubbles):
                if b.hit(pt.x, pt.y):
                    b.claimed = True
                    self.clicked.append(b)
                    break
        self.was_down = down

    # --- приложения и иконки ---
    def next_app(self):
        if not self.apps:
            return None
        if not self.queue:
            self.queue = self.apps[:]
            random.shuffle(self.queue)
        return self.queue.pop()

    def icon_for(self, path):
        if path not in self.icons:
            img = None
            try:
                png = file_icon_png(path)
                if png:
                    img = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))
            except Exception:
                img = None
            self.icons[path] = img
        return self.icons[path]

    def spawn(self):
        app = None
        if self.apps and random.random() >= EMPTY_CHANCE:
            app = self.next_app()
        img = self.icon_for(app) if app else None
        size_min = SIZE_MIN if app else EMPTY_SIZE_MIN
        self.bubbles.append(Bubble(self.canvas, self.w, self.h, app, img, size_min))

    # --- цикл ---
    def wave(self):
        self.apps = scan_apps()          # папку перечитываем каждую стайку
        self.queue = [a for a in self.queue if a in self.apps]
        self.spawn_left = random.randint(BUBBLES_MIN, BUBBLES_MAX)
        self.root.after(random.randint(INTERVAL_MIN, INTERVAL_MAX) * 1000, self.wave)

    def quit_pressed(self):
        g = user32.GetAsyncKeyState
        return (g(0x11) & 0x8000) and (g(0x10) & 0x8000) and (g(0x51) & 0x8000)

    def tick(self):
        if self.quit_pressed():
            self.unhook()
            self.root.destroy()
            return
        if not self.hook:
            self.check_click_fallback()
        for b in self.clicked:           # клик по пузырю: лопаем и запускаем приложение
            b.pop()
            if b.app:
                launch(b.app)
        self.clicked.clear()

        if self.spawn_left > 0 and random.random() < 0.04:
            self.spawn()
            self.spawn_left -= 1
        alive = []
        for b in self.bubbles:
            if b.step():
                alive.append(b)
            else:
                b.delete()
        self.bubbles = alive
        self.root.after(FRAME_MS, self.tick)

    def run(self):
        try:
            self.root.mainloop()
        finally:
            self.unhook()


if __name__ == "__main__":
    setup_autostart()
    make_sounds()
    App().run()
