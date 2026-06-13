import pyautogui
import datetime
import tkinter as tk
from tkinter import StringVar, messagebox
import random
import pystray
from PIL import Image, ImageDraw
import threading
from pynput import keyboard

# ================= CONFIGURAZIONE =================
USER_IDLE_SECONDS = 10
CHECK_INTERVAL = 1000
STEALTH_RANGE = (-2, 2)
STEALTH_DURATION = (0.1, 0.3)
STOP_TIMES = [(16, 30)]
RESUME_BUFFER = 0.5  # secondi di buffer dopo la ripresa
MAX_MOUSE_DIFF = 10  # Pixel massimi per micro-movimento
# ==================================================

pyautogui.FAILSAFE = False

is_running = True
paused = False
start_time = datetime.datetime.now()
last_mouse_pos = pyautogui.position()
last_user_move_time = datetime.datetime.now() - datetime.timedelta(seconds=USER_IDLE_SECONDS)
resume_buffer_time = None
tray_icon = None

# ================= STEALTH MOUSE =================

def safe_move_mouse():
    if paused or not is_running:
        return
    x, y = pyautogui.position()
    dx = random.randint(*STEALTH_RANGE)
    dy = random.randint(*STEALTH_RANGE)
    duration = random.uniform(*STEALTH_DURATION)
    pyautogui.moveTo(x + dx, y + dy, duration=duration)
    pyautogui.moveTo(x, y, duration=duration)

def update_tray_icon():
    if tray_icon is None:
        return
    image = Image.new('RGB', (64, 64), color='black')
    draw = ImageDraw.Draw(image)
    if not is_running:
        color = 'red'
    elif paused:
        color = 'orange'
    else:
        color = 'green'
    draw.rectangle([16, 16, 48, 48], fill=color)
    tray_icon.icon = image

def monitor_mouse():
    global last_mouse_pos, last_user_move_time, resume_buffer_time
    if not is_running:
        update_tray_icon()
        root.after(CHECK_INTERVAL, monitor_mouse)
        return

    current_pos = pyautogui.position()
    dx = abs(current_pos.x - last_mouse_pos.x)
    dy = abs(current_pos.y - last_mouse_pos.y)

    if paused:
        status_str.set("Fermo (pausa manuale)")
        status_label.config(bg="#e67e22")

    elif resume_buffer_time:
        last_mouse_pos = current_pos
        if (datetime.datetime.now() - resume_buffer_time).total_seconds() >= RESUME_BUFFER:
            resume_buffer_time = None

    elif dx > 2 or dy > 2:
        last_user_move_time = datetime.datetime.now()
        status_str.set("Sospeso (utente attivo)")
        status_label.config(bg="#e67e22")

    else:
        idle_time = (datetime.datetime.now() - last_user_move_time).seconds
        if idle_time >= USER_IDLE_SECONDS:
            status_str.set("Attivo")
            status_label.config(bg="#2ecc71")
            if dx <= MAX_MOUSE_DIFF and dy <= MAX_MOUSE_DIFF:
                safe_move_mouse()
        else:
            status_str.set("Sospeso (utente attivo)")
            status_label.config(bg="#e67e22")

    last_mouse_pos = current_pos
    update_tray_icon()
    root.after(CHECK_INTERVAL, monitor_mouse)

# ================= CONTROLLO ORARIO =================

def check_stop_time():
    now = datetime.datetime.now()
    for hour, minute in STOP_TIMES:
        if now.hour == hour and now.minute == minute:
            stop_script()
            root.quit()
            return
    root.after(1000, check_stop_time)

# ================= SCRIPT CONTROL =================

def toggle_pause():
    global paused, resume_buffer_time, last_mouse_pos, last_user_move_time
    paused = not paused
    update_tray_icon()
    if paused:
        status_str.set("Fermo (pausa manuale)")
        status_label.config(bg="#e67e22")
        show_notification("Stealth sospeso")
    else:
        last_mouse_pos = pyautogui.position()
        last_user_move_time = datetime.datetime.now() - datetime.timedelta(seconds=USER_IDLE_SECONDS)
        resume_buffer_time = datetime.datetime.now()
        status_str.set("Attivo")
        status_label.config(bg="#2ecc71")
        show_notification("Stealth ripreso")
    if tray_icon:
        tray_icon.update_menu()

def gui_toggle_pause():
    toggle_pause()
    if paused:
        pause_button_text.set("Riprendi")
    else:
        pause_button_text.set("Pausa")

def start_script():
    global is_running
    is_running = True
    monitor_mouse()
    show_notification("Stealth attivo")
    update_tray_icon()

def stop_script():
    global is_running
    is_running = False
    status_str.set("Disattivo")
    status_label.config(bg="#e74c3c")
    show_notification("Script fermo")
    update_tray_icon()

# ================= TASTIERA =================

def on_key_press(key):
    global last_user_move_time
    last_user_move_time = datetime.datetime.now()

keyboard_listener = keyboard.Listener(on_press=on_key_press)
keyboard_listener.start()

# ================= UI =================

def show_notification(message):
    notification_label.config(text=message)
    notification_label.place(relx=0.5, rely=0.92, anchor=tk.CENTER)
    root.after(3000, notification_label.place_forget)

def update_clock():
    now = datetime.datetime.now()
    current_time_str.set(now.strftime("%H:%M:%S"))

    if start_time:
        time_start_str.set(f"{start_time.strftime('%H:%M:%S')}")
    else:
        time_start_str.set("---")

    if STOP_TIMES:
        target_hour, target_minute = STOP_TIMES[0]
        target = now.replace(hour=target_hour, minute=target_minute, second=0, microsecond=0)
        if now < target:
            delta = target - now
            h, r = divmod(delta.seconds, 3600)
            m, s = divmod(r, 60)
            time_left_str.set(f"{h:02}:{m:02}:{s:02}")
        else:
            time_left_str.set("00:00:00")
    else:
        time_left_str.set("---")

    root.after(1000, update_clock)

def on_closing():
    root.withdraw()
    show_notification("GUI nascosta. Usa tray per aprirla.")

# ================= PARAMETRI GUI =================

def open_settings():
    settings_win = tk.Toplevel(root)
    settings_win.title("Impostazioni")
    settings_win.geometry("400x300")
    settings_win.configure(bg="#2e2e2e")

    tk.Label(settings_win, text="Intervallo inattività (sec):", fg="white", bg="#2e2e2e").pack(pady=5)
    idle_entry = tk.Entry(settings_win)
    idle_entry.insert(0, str(USER_IDLE_SECONDS))
    idle_entry.pack(pady=5)

    tk.Label(settings_win, text="Range movimento stealth:", fg="white", bg="#2e2e2e").pack(pady=5)
    stealth_entry = tk.Entry(settings_win)
    stealth_entry.insert(0, f"{STEALTH_RANGE[0]},{STEALTH_RANGE[1]}")
    stealth_entry.pack(pady=5)

    tk.Label(settings_win, text="Durata movimento stealth (sec):", fg="white", bg="#2e2e2e").pack(pady=5)
    duration_entry = tk.Entry(settings_win)
    duration_entry.insert(0, f"{STEALTH_DURATION[0]},{STEALTH_DURATION[1]}")
    duration_entry.pack(pady=5)

    def save_settings():
        global USER_IDLE_SECONDS, STEALTH_RANGE, STEALTH_DURATION
        try:
            USER_IDLE_SECONDS = int(idle_entry.get())
            r = tuple(map(int, stealth_entry.get().split(',')))
            STEALTH_RANGE = r
            d = tuple(map(float, duration_entry.get().split(',')))
            STEALTH_DURATION = d
            settings_win.destroy()
        except Exception as e:
            messagebox.showerror("Errore", f"Valori non validi: {e}")

    tk.Button(settings_win, text="Salva", command=save_settings, bg="#4caf50", fg="white").pack(pady=20)

# ================= GUI PRINCIPALE =================

root = tk.Tk()
root.title("Mouse Automation Control — Stealth")
root.geometry("600x550")
root.configure(bg="#1e1f29")
root.grid_columnconfigure(0, weight=1)
root.withdraw()

# Menu GUI
menubar = tk.Menu(root)
param_menu = tk.Menu(menubar, tearoff=0)
param_menu.add_command(label="Impostazioni", command=open_settings)
param_menu.add_command(label="Pausa/Riprendi", command=gui_toggle_pause)
param_menu.add_command(label="Mostra GUI", command=lambda: root.deiconify())
menubar.add_cascade(label="Parametri", menu=param_menu)
root.config(menu=menubar)

current_time_str = StringVar()
time_start_str = StringVar()
time_left_str = StringVar()
status_str = StringVar(value="Attivo")

# Orario corrente
tk.Label(root, textvariable=current_time_str,
         font=("Helvetica", 22, "bold"),
         fg="white", bg="#1e1f29").grid(row=0, column=0, pady=(20, 10))

# Label Stop previsto + countdown
stop_label_title = tk.Label(root, text="Stop previsto:", font=("Helvetica", 14),
                            fg="#dcdcdc", bg="#1e1f29")
stop_label_title.grid(row=1, column=0, sticky="w", padx=20)

time_left_label = tk.Label(root, textvariable=time_left_str,
                           font=("Helvetica", 32, "bold"),
                           fg="#61dafb", bg="#1e1f29")
time_left_label.grid(row=1, column=0, sticky="e", padx=20)

# Label Start time
start_label_title = tk.Label(root, text="Start:", font=("Helvetica", 14),
                             fg="#dcdcdc", bg="#1e1f29")
start_label_title.grid(row=2, column=0, sticky="w", padx=20)

start_time_label = tk.Label(root, textvariable=time_start_str,
                            font=("Helvetica", 14), fg="#dcdcdc", bg="#1e1f29")
start_time_label.grid(row=2, column=0, sticky="e", padx=20)

# Stato
status_label = tk.Label(root, textvariable=status_str,
                        font=("Helvetica", 16, "bold"),
                        fg="white", bg="#2ecc71",
                        width=22, pady=10)
status_label.grid(row=3, column=0, pady=20)

# Notifica
notification_label = tk.Label(root, text="",
                              font=("Helvetica", 12),
                              bg="#ff9800", fg="white",
                              padx=10, pady=5)

# Pulsante Stop GUI
stop_button = tk.Button(root, text="Stop", command=stop_script,
                        font=("Helvetica", 12, "bold"),
                        bg="#e74c3c", fg="white", width=15)
stop_button.grid(row=5, column=0, pady=5)

# Pulsante Pausa/Riprendi GUI
pause_button_text = StringVar()
pause_button_text.set("Pausa")
pause_button = tk.Button(root, textvariable=pause_button_text, command=gui_toggle_pause,
                         font=("Helvetica", 12, "bold"), bg="#e67e22", fg="white", width=15)
pause_button.grid(row=6, column=0, pady=5)

# ================= ICONA TRAY =================

def create_image(color='green'):
    image = Image.new('RGB', (64, 64), color='black')
    draw = ImageDraw.Draw(image)
    draw.rectangle([16, 16, 48, 48], fill=color)
    return image

def tray_toggle_pause(icon, item):
    gui_toggle_pause()

def tray_show_gui(icon, item):
    root.deiconify()

def tray_quit(icon, item):
    stop_script()
    icon.stop()
    root.quit()

def setup_tray():
    global tray_icon
    tray_icon = pystray.Icon("MouseStealth", create_image(), "Attivo")
    tray_icon.menu = pystray.Menu(
        pystray.MenuItem(lambda item: "Riprendi" if paused else "Pausa", tray_toggle_pause),
        pystray.MenuItem("Mostra GUI", tray_show_gui),
        pystray.MenuItem("Esci", tray_quit)
    )

    def update_tooltip():
        if not is_running:
            tray_icon.title = "Fermo (script stoppato)"
        elif paused:
            tray_icon.title = "Fermo (pausa manuale)"
        else:
            tray_icon.title = status_str.get()
        threading.Timer(1.0, update_tooltip).start()

    threading.Thread(target=tray_icon.run, daemon=True).start()
    update_tooltip()

# ================= AVVIO =================

update_clock()
check_stop_time()
threading.Thread(target=setup_tray, daemon=True).start()
monitor_mouse()
root.mainloop()
