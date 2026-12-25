import tkinter as tk
from tkinter import filedialog, messagebox
import numpy as np
from PIL import Image, ImageTk

# Современная тёмная палитра с акцентом нового YouTube (#FF0033)
BG_MAIN = "#14161A"
BG_CARD = "#1E2128"
BG_INPUT = "#282C35"
ACCENT_YT = "#FF0033"      # RGB: (255, 0, 51)
ACCENT_HOVER = "#D9002B"
TEXT_PRIMARY = "#F3F4F6"
TEXT_MUTED = "#9CA3AF"

def parse_color(text):
    text = text.strip()
    if text.startswith("#"):
        hex_str = text.lstrip("#")
        if len(hex_str) != 6:
            raise ValueError("HEX должен содержать 6 символов (например, #FF0033)")
        r = int(hex_str[0:2], 16)
        g = int(hex_str[2:4], 16)
        b = int(hex_str[4:6], 16)
        return (r, g, b)
    else:
        parts = text.replace(";", ",").replace(" ", ",").split(",")
        nums = [int(p) for p in parts if p.strip() != ""]
        if len(nums) != 3 or any(n < 0 or n > 255 for n in nums):
            raise ValueError("RGB должен состоять из 3 чисел от 0 до 255 (например: 255, 0, 51)")
        return tuple(nums)

class ModernColorCounterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Pixel Counter & Eyedropper")
        self.root.geometry("640x610")
        self.root.configure(bg=BG_MAIN)
        self.root.resizable(False, False)

        self.orig_img = None
        self.img_array = None
        self.scale_ratio = 1.0
        self.tk_img = None

        # Заголовок и кнопка открытия файла
        header = tk.Frame(root, bg=BG_MAIN)
        header.pack(fill=tk.X, padx=24, pady=(18, 10))

        tk.Label(
            header, text="PIXEL COUNTER", font=("Segoe UI", 16, "bold"),
            bg=BG_MAIN, fg=TEXT_PRIMARY
        ).pack(side=tk.LEFT)

        self.btn_open = tk.Button(
            header, text="Открыть картинку", command=self.load_image,
            font=("Segoe UI", 10, "bold"), bg=BG_CARD, fg=TEXT_PRIMARY,
            activebackground=BG_INPUT, activeforeground=TEXT_PRIMARY,
            relief="flat", padx=16, pady=6, cursor="hand2"
        )
        self.btn_open.pack(side=tk.RIGHT)

        self.lbl_file = tk.Label(
            root, text="Файл не выбран — загрузите PNG или JPG для анализа",
            bg=BG_MAIN, fg=TEXT_MUTED, font=("Segoe UI", 9)
        )
        self.lbl_file.pack(anchor="w", padx=24, pady=(0, 8))

        # Карточка с холстом для пипетки
        canvas_card = tk.Frame(root, bg=BG_CARD, padx=10, pady=10)
        canvas_card.pack(padx=24, fill=tk.X)

        tk.Label(
            canvas_card, text="Пипетка: кликните в любую точку изображения",
            bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(0, 6))

        self.canvas = tk.Canvas(
            canvas_card, width=570, height=270, bg="#0F1115",
            highlightthickness=1, highlightbackground="#2E333D", cursor="crosshair"
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.pick_color_from_image)

        # Карточка управления цветом
        ctrl_card = tk.Frame(root, bg=BG_CARD, padx=16, pady=14)
        ctrl_card.pack(padx=24, pady=14, fill=tk.X)

        row1 = tk.Frame(ctrl_card, bg=BG_CARD)
        row1.pack(fill=tk.X)

        tk.Label(row1, text="Код цвета:", bg=BG_CARD, fg=TEXT_PRIMARY, font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT)

        self.entry_color = tk.Entry(
            row1, font=("Consolas", 12, "bold"), width=16, justify="center",
            bg=BG_INPUT, fg=TEXT_PRIMARY, insertbackground=TEXT_PRIMARY, relief="flat"
        )
        self.entry_color.insert(0, "#FF0033")
        self.entry_color.pack(side=tk.LEFT, padx=10, ipady=4)

        self.preview_box = tk.Label(
            row1, width=4, height=1, bg=ACCENT_YT,
            highlightthickness=1, highlightbackground="#4B5563"
        )
        self.preview_box.pack(side=tk.LEFT, padx=4, ipady=3)

        self.lbl_rgb_info = tk.Label(row1, text="RGB: (255, 0, 51)", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 9))
        self.lbl_rgb_info.pack(side=tk.LEFT, padx=10)

        # Ползунок допуска оттенка
        row2 = tk.Frame(ctrl_card, bg=BG_CARD)
        row2.pack(fill=tk.X, pady=(10, 0))

        tk.Label(row2, text="Допуск оттенка:", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.tolerance = tk.Scale(
            row2, from_=0, to=60, orient=tk.HORIZONTAL, length=240,
            bg=BG_CARD, fg=TEXT_PRIMARY, troughcolor=BG_INPUT,
            highlightthickness=0, sliderrelief="flat"
        )
        self.tolerance.set(0)
        self.tolerance.pack(side=tk.LEFT, padx=12)

        # Главная кнопка подсчёта в цвете #FF0033
        self.btn_calc = tk.Button(
            root, text="ПОСЧИТАТЬ ПИКСЕЛИ", command=self.count_pixels,
            font=("Segoe UI", 11, "bold"), bg=ACCENT_YT, fg="#FFFFFF",
            activebackground=ACCENT_HOVER, activeforeground="#FFFFFF",
            relief="flat", padx=24, pady=8, cursor="hand2"
        )
        self.btn_calc.pack()

        self.lbl_result = tk.Label(
            root, text="Готово к сканированию",
            font=("Segoe UI", 12, "bold"), bg=BG_MAIN, fg=TEXT_PRIMARY
        )
        self.lbl_result.pack(pady=(12, 0))

    def load_image(self):
        path = filedialog.askopenfilename(
            title="Выберите картинку",
            filetypes=[("Изображения", "*.png *.jpg *.jpeg *.bmp *.webp")]
        )
        if not path:
            return

        self.orig_img = Image.open(path).convert("RGB")
        self.img_array = np.array(self.orig_img, dtype=np.int16)

        short_name = path.split("/")[-1].split("\\")[-1]
        w, h = self.orig_img.size
        self.lbl_file.config(text=f"Файл: {short_name}  •  Размер: {w} × {h} px", fg="#34D399")

        self.scale_ratio = min(570 / w, 190 / h, 1.0)
        disp_w = int(w * self.scale_ratio)
        disp_h = int(h * self.scale_ratio)
        resized = self.orig_img.resize((disp_w, disp_h), Image.Resampling.NEAREST)
        self.tk_img = ImageTk.PhotoImage(resized)

        self.canvas.delete("all")
        self.canvas.config(width=disp_w, height=disp_h)
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.tk_img)

    def pick_color_from_image(self, event):
        if self.img_array is None:
            return
        orig_x = min(self.orig_img.width - 1, max(0, int(event.x / self.scale_ratio)))
        orig_y = min(self.orig_img.height - 1, max(0, int(event.y / self.scale_ratio)))

        r, g, b = self.img_array[orig_y, orig_x]
        hex_str = f"#{r:02X}{g:02X}{b:02X}"

        self.entry_color.delete(0, tk.END)
        self.entry_color.insert(0, hex_str)
        self.preview_box.config(bg=hex_str)
        self.lbl_rgb_info.config(text=f"RGB: ({r}, {g}, {b})")
        self.count_pixels()

    def count_pixels(self):
        if self.img_array is None:
            messagebox.showwarning("Внимание", "Сначала выберите картинку!")
            return

        try:
            target_rgb = parse_color(self.entry_color.get())
            hex_preview = f"#{target_rgb[0]:02x}{target_rgb[1]:02x}{target_rgb[2]:02x}"
            self.preview_box.config(bg=hex_preview)
            self.lbl_rgb_info.config(text=f"RGB: {target_rgb}")
        except ValueError as err:
            messagebox.showerror("Ошибка цвета", str(err))
            return

        tol = self.tolerance.get()
        diff = np.abs(self.img_array - np.array(target_rgb, dtype=np.int16))
        matches = np.all(diff <= tol, axis=-1)

        matched_count = int(np.sum(matches))
        total_pixels = self.img_array.shape[0] * self.img_array.shape[1]
        percent = (matched_count / total_pixels) * 100

        self.lbl_result.config(
            text=f"Найдено: {matched_count:,} пикс.  ({percent:.2f}% от {total_pixels:,})".replace(",", " "),
            fg="#F9FAFB"
        )

if __name__ == "__main__":
    root = tk.Tk()
    app = ModernColorCounterApp(root)
    root.mainloop()
