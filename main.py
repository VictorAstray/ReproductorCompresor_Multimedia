import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
import sys
import vlc
import time
import subprocess
import threading

# --- CONFIGURACIÓN VLC (WINDOWS) ---
if os.name == 'nt':
    try:
        os.add_dll_directory(r"C:\Program Files\VideoLAN\VLC")
    except Exception:
        try:
            os.add_dll_directory(r"C:\Program Files (x86)\VideoLAN\VLC")
        except Exception:
            pass

# --- PALETA DE COLORES ---
COLORS = {
    "bg_main": "#121212",       
    "bg_card": "#1E1E1E",       
    "bg_hover": "#2A2A2A",      
    "accent": "#1DB954",        
    "text_main": "#FFFFFF",     
    "text_dim": "#B3B3B3",      
    "danger": "#E74C3C"         
}

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")

class SistemaMultimedia(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Configuración de Ventana ---
        self.title("Media Station Pro | Astray & Callejas")
        self.geometry("1100x800")
        self.minsize(900, 650)
        self.configure(fg_color=COLORS["bg_main"])
        
        # Variables de estado
        self.fullscreen_state = False
        self.bind("<Escape>", self.salir_pantalla_completa) # Tecla ESC para salir

        # --- CABECERA DE PESTAÑAS ---
        self.tab_view = ctk.CTkTabview(self, width=1100, height=800, corner_radius=15, 
                                       fg_color=COLORS["bg_main"], 
                                       segmented_button_fg_color=COLORS["bg_card"],
                                       segmented_button_selected_color=COLORS["accent"],
                                       segmented_button_selected_hover_color=COLORS["accent"],
                                       segmented_button_unselected_hover_color=COLORS["bg_hover"],
                                       text_color=COLORS["text_main"])
        self.tab_view.pack(fill="both", expand=True, padx=20, pady=20)

        self.tab_player = self.tab_view.add("   📺 REPRODUCTOR   ")
        self.tab_tools = self.tab_view.add("   🛠️ COMPRESOR   ")

        self.tab_view._segmented_button.configure(font=("Roboto Medium", 13))

        # --- INICIALIZAR MÓDULOS ---
        self.inicializar_reproductor(self.tab_player)
        self.inicializar_compresor(self.tab_tools)

    # =========================================================================
    # MÓDULO 1: REPRODUCTOR
    # =========================================================================
    def inicializar_reproductor(self, parent_frame):
        self.video_path = ""
        self.dragging_slider = False 
        
        self.vlc_instance = vlc.Instance("--no-xlib", "--avcodec-hw=none")
        self.player = self.vlc_instance.media_player_new()

        # 1. ÁREA DE VIDEO (Contenedor principal)
        self.video_container = ctk.CTkFrame(parent_frame, fg_color="#000000", corner_radius=10, border_width=1, border_color="#333333")
        # Le damos un nombre interno para poder referenciarlo luego
        self.video_container.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.video_canvas = ctk.CTkCanvas(self.video_container, bg="black", highlightthickness=0)
        self.video_canvas.pack(fill="both", expand=True, padx=2, pady=2)
        
        # Aviso flotante para ESC (Oculto por defecto)
        self.lbl_esc = ctk.CTkLabel(self.video_container, text="Pulsa ESC para salir", font=("Arial", 14), 
                                    text_color="white", bg_color="black")

        # 2. BARRA DE CONTROL
        self.controls_panel = ctk.CTkFrame(parent_frame, fg_color=COLORS["bg_card"], corner_radius=15, height=90)
        self.controls_panel.pack(fill="x", padx=10, pady=10)

        # --- Fila Superior: Timeline ---
        self.timeline_frame = ctk.CTkFrame(self.controls_panel, fg_color="transparent")
        self.timeline_frame.pack(fill="x", padx=20, pady=(15, 5))

        self.lbl_time_now = ctk.CTkLabel(self.timeline_frame, text="00:00", font=("Roboto Mono", 12), text_color=COLORS["accent"])
        self.lbl_time_now.pack(side="left", padx=(0, 10))

        self.time_slider = ctk.CTkSlider(self.timeline_frame, from_=0, to=100, height=18,
                                         fg_color="#404040", progress_color=COLORS["accent"], 
                                         button_color="white", button_hover_color="#E0E0E0",
                                         command=self.on_seek_start)
        self.time_slider.bind("<ButtonRelease-1>", self.on_seek_end)
        self.time_slider.set(0)
        self.time_slider.pack(side="left", fill="x", expand=True)

        self.lbl_time_total = ctk.CTkLabel(self.timeline_frame, text="00:00", font=("Roboto Mono", 12), text_color=COLORS["text_dim"])
        self.lbl_time_total.pack(side="left", padx=(10, 0))

        # --- Fila Inferior: Botonera ---
        self.buttons_frame = ctk.CTkFrame(self.controls_panel, fg_color="transparent")
        self.buttons_frame.pack(fill="x", padx=20, pady=(0, 15))

        # Izquierda
        self.left_group = ctk.CTkFrame(self.buttons_frame, fg_color="transparent")
        self.left_group.pack(side="left")

        ctk.CTkButton(self.left_group, text="📂 ABRIR", width=80, height=30, corner_radius=8,
                      fg_color=COLORS["bg_hover"], hover_color="#3A3A3A", 
                      font=("Roboto", 11, "bold"), command=self.cargar_archivo).pack(side="left", padx=(0, 10))
        
        self.speed_menu = ctk.CTkOptionMenu(self.left_group, values=["0.5x", "1.0x", "1.5x", "2.0x"],
                                            width=70, height=30, corner_radius=8,
                                            fg_color=COLORS["bg_hover"], button_color="#333333",
                                            font=("Roboto", 11), command=self.cambiar_velocidad)
        self.speed_menu.set("1.0x")
        self.speed_menu.pack(side="left")

        # Centro
        self.center_group = ctk.CTkFrame(self.buttons_frame, fg_color="transparent")
        self.center_group.pack(side="left", expand=True)

        ctk.CTkButton(self.center_group, text="⏪ 10s", width=50, fg_color="transparent", hover_color=COLORS["bg_hover"], 
                      text_color=COLORS["text_dim"], command=lambda: self.seek_delta(-10000)).pack(side="left", padx=5)

        ctk.CTkButton(self.center_group, text="⏹", width=40, fg_color="transparent", hover_color=COLORS["bg_hover"], 
                      text_color=COLORS["danger"], font=("Arial", 22), command=self.stop_video).pack(side="left", padx=10)

        self.btn_play = ctk.CTkButton(self.center_group, text="▶", width=55, height=55, corner_radius=28, 
                                      fg_color="white", text_color="black", hover_color="#DDDDDD",
                                      font=("Arial", 22, "bold"), command=self.toggle_play)
        self.btn_play.pack(side="left", padx=15)

        ctk.CTkButton(self.center_group, text="10s ⏩", width=50, fg_color="transparent", hover_color=COLORS["bg_hover"], 
                      text_color=COLORS["text_dim"], command=lambda: self.seek_delta(10000)).pack(side="left", padx=5)

        # Derecha
        self.right_group = ctk.CTkFrame(self.buttons_frame, fg_color="transparent")
        self.right_group.pack(side="right")

        self.lbl_vol_icon = ctk.CTkLabel(self.right_group, text="🔊", font=("Segoe UI Emoji", 16), text_color=COLORS["text_dim"])
        self.lbl_vol_icon.pack(side="left", padx=5)
        
        self.vol_slider = ctk.CTkSlider(self.right_group, width=80, height=16, from_=0, to=100, 
                                        fg_color="#404040", progress_color="white", button_color="white",
                                        command=self.set_volume)
        self.vol_slider.set(70)
        self.vol_slider.pack(side="left", padx=10)
        
        self.lbl_vol_percent = ctk.CTkLabel(self.right_group, text="70%", width=35, font=("Roboto Mono", 11), text_color=COLORS["text_dim"])
        self.lbl_vol_percent.pack(side="left", padx=(0, 10))
        
        # BOTÓN PANTALLA COMPLETA
        ctk.CTkButton(self.right_group, text="⛶", width=30, height=30, fg_color="transparent", 
                      hover_color=COLORS["bg_hover"], font=("Arial", 16),
                      command=self.toggle_fullscreen).pack(side="left", padx=5)

        # PANTALLA DE INICIO
        self.start_screen = ctk.CTkFrame(self.video_container, fg_color="#0F0F0F", corner_radius=10)
        self.start_screen.place(relx=0, rely=0, relwidth=1, relheight=1)
        
        center_box = ctk.CTkFrame(self.start_screen, fg_color="transparent")
        center_box.place(relx=0.5, rely=0.5, anchor="center")
        
        ctk.CTkLabel(center_box, text="REPRODUCTOR MULTIMEDIA", font=("Montserrat", 32, "bold"), text_color="white").pack(pady=(0,5))
        ctk.CTkLabel(center_box, text="Víctor Astray Roma  •  Jesús Callejas Soto", font=("Roboto", 12), text_color=COLORS["text_dim"]).pack(pady=(0,30))
        
        ctk.CTkButton(center_box, text="SELECCIONAR ARCHIVO", height=45, width=220, corner_radius=22,
                      fg_color=COLORS["accent"], hover_color="#1ed760", text_color="white", font=("Roboto", 13, "bold"),
                      command=self.cargar_archivo).pack()

        self.update_interface_loop()

    # =========================================================================
    # MÓDULO 2: COMPRESOR
    # =========================================================================
    def inicializar_compresor(self, parent_frame):
        self.source_file = ""
        self.output_mode = ctk.StringVar(value="compress")
        
        main_layout = ctk.CTkFrame(parent_frame, fg_color="transparent")
        main_layout.pack(fill="both", expand=True, padx=40, pady=20)

        ctk.CTkLabel(main_layout, text="HERRAMIENTA DE COMPRESIÓN", font=("Montserrat", 24, "bold"), text_color="white").pack(pady=(10, 30))

        # TARJETA 1
        card_input = ctk.CTkFrame(main_layout, fg_color=COLORS["bg_card"], corner_radius=15, border_width=1, border_color="#333333")
        card_input.pack(fill="x", pady=10, ipady=15)
        
        ctk.CTkLabel(card_input, text="1. ORIGEN", font=("Roboto", 12, "bold"), text_color=COLORS["accent"]).pack(anchor="w", padx=20, pady=(10,5))
        self.lbl_source = ctk.CTkLabel(card_input, text="Ningún archivo seleccionado", font=("Roboto", 14), text_color=COLORS["text_dim"])
        self.lbl_source.pack(pady=5)
        ctk.CTkButton(card_input, text="📂 Buscar Vídeo", width=200, height=35, corner_radius=18,
                      fg_color=COLORS["bg_hover"], hover_color="#3A3A3A", font=("Roboto", 12),
                      command=self.seleccionar_para_comprimir).pack(pady=10)

        # TARJETA 2
        card_opts = ctk.CTkFrame(main_layout, fg_color=COLORS["bg_card"], corner_radius=15, border_width=1, border_color="#333333")
        card_opts.pack(fill="x", pady=10, ipady=15)

        ctk.CTkLabel(card_opts, text="2. OPERACIÓN", font=("Roboto", 12, "bold"), text_color=COLORS["accent"]).pack(anchor="w", padx=20, pady=(10,5))
        grid_opts = ctk.CTkFrame(card_opts, fg_color="transparent")
        grid_opts.pack(pady=10)
        
        ctk.CTkRadioButton(grid_opts, text="Compresión Equilibrada (H.264 / Fast)", variable=self.output_mode, value="compress",
                           font=("Roboto", 13), fg_color=COLORS["accent"], hover_color=COLORS["accent"]).pack(anchor="w", pady=5)
        ctk.CTkRadioButton(grid_opts, text="Extracción de Audio (MP3 192kbps)", variable=self.output_mode, value="audio",
                           font=("Roboto", 13), fg_color=COLORS["accent"], hover_color=COLORS["accent"]).pack(anchor="w", pady=5)

        # TARJETA 3
        self.btn_convert = ctk.CTkButton(main_layout, text="🚀 INICIAR PROCESAMIENTO", width=300, height=50, corner_radius=25,
                                         fg_color=COLORS["bg_card"], text_color=COLORS["text_dim"], 
                                         font=("Roboto", 14, "bold"), state="disabled", border_width=2, border_color="#333333",
                                         command=self.iniciar_conversion)
        self.btn_convert.pack(pady=30)
        self.status_label = ctk.CTkLabel(main_layout, text="", font=("Roboto Mono", 12))
        self.status_label.pack(pady=5)

    # =========================================================================
    # LÓGICA
    # =========================================================================
    
    # --- PANTALLA COMPLETA FIXED ---
    def toggle_fullscreen(self, event=None):
        self.fullscreen_state = not self.fullscreen_state
        self.attributes("-fullscreen", self.fullscreen_state)

        if self.fullscreen_state:
            # 1. El video pasa a ocupar TODO (tapa la barra)
            self.video_container.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.video_container.lift() # Nos aseguramos que esté encima de todo
            
            # 2. Mostramos aviso de ESC brevemente
            self.lbl_esc.place(relx=0.5, rely=0.9, anchor="center")
            self.after(3000, lambda: self.lbl_esc.place_forget())
            
        else:
            # 1. Ocultar modo place
            self.video_container.place_forget()
            self.lbl_esc.place_forget()
            
            # 2. RESTAURAR (Aquí estaba el fallo de "se descoloca")
            # Usamos 'before' para decirle que se ponga ENCIMA de los controles
            self.video_container.pack(in_=self.tab_player, before=self.controls_panel, fill="both", expand=True, padx=10, pady=(0, 10))

    def salir_pantalla_completa(self, event=None):
        if self.fullscreen_state:
            self.toggle_fullscreen()

    # --- REPRODUCTOR ---
    def cargar_archivo(self):
        path = filedialog.askopenfilename()
        if path:
            self.reset_player()
            time.sleep(0.1)
            self.video_path = path
            self.start_screen.place_forget()
            
            self.player = self.vlc_instance.media_player_new()
            self.player.set_media(self.vlc_instance.media_new(path))
            
            if os.name == "nt": self.player.set_hwnd(self.video_canvas.winfo_id())
            else: self.player.set_xwindow(self.video_canvas.winfo_id())
            
            self.player.play()
            self.btn_play.configure(text="⏸")
            self.speed_menu.set("1.0x")

    def reset_player(self):
        if self.player:
            self.player.stop()
            if os.name == "nt": self.player.set_hwnd(0)
            self.player.release()
            self.player = None

    def toggle_play(self):
        if self.player:
            if self.player.is_playing():
                self.player.pause()
                self.btn_play.configure(text="▶")
            else:
                self.player.play()
                self.btn_play.configure(text="⏸")

    def stop_video(self):
        if self.player:
            self.player.stop()
            self.btn_play.configure(text="▶")
            self.time_slider.set(0)
            self.lbl_time_now.configure(text="00:00")

    def set_volume(self, v):
        if self.player:
            vol = int(v)
            self.player.audio_set_volume(vol)
            self.lbl_vol_percent.configure(text=f"{vol}%")
            if vol == 0: self.lbl_vol_icon.configure(text="🔇")
            elif vol < 50: self.lbl_vol_icon.configure(text="🔉")
            else: self.lbl_vol_icon.configure(text="🔊")

    def cambiar_velocidad(self, v):
        if self.player: self.player.set_rate(float(v.replace("x","")))

    def seek_delta(self, delta):
        if self.player and self.player.is_playing():
            curr = self.player.get_time()
            tot = self.player.get_length()
            new_t = max(0, min(curr + delta, tot - 100))
            self.player.set_time(new_t)

    def on_seek_start(self, v): self.dragging_slider = True
    def on_seek_end(self, v):
        if self.player:
            dur = self.player.get_length()
            self.player.set_time(int(dur * (self.time_slider.get()/100)))
        self.dragging_slider = False

    def update_interface_loop(self):
        if self.player and self.player.is_playing() and not self.dragging_slider:
            curr = self.player.get_time()
            tot = self.player.get_length()
            if tot > 0:
                self.time_slider.set((curr/tot)*100)
                self.lbl_time_now.configure(text=self.format_time(curr))
                self.lbl_time_total.configure(text=self.format_time(tot))
        self.after(500, self.update_interface_loop)

    def format_time(self, ms):
        if ms < 0: ms = 0
        s = int(ms/1000)
        return f"{s//60:02}:{s%60:02}"

    # --- COMPRESOR ---
    def seleccionar_para_comprimir(self):
        path = filedialog.askopenfilename(filetypes=[("Video", "*.mp4 *.avi *.mkv *.mov")])
        if path:
            self.source_file = path
            self.lbl_source.configure(text=f"...{os.path.basename(path)[-30:]}", text_color="white")
            self.btn_convert.configure(state="normal", fg_color=COLORS["accent"], text_color="white")

    def iniciar_conversion(self):
        if not self.source_file: return
        if not os.path.exists("ffmpeg.exe"):
            messagebox.showerror("Error", "No se encuentra ffmpeg.exe.")
            return

        mode = self.output_mode.get()
        base = os.path.splitext(self.source_file)[0]
        
        if mode == "compress":
            out = base + "_optimized.mp4"
            cmd = f'ffmpeg.exe -y -i "{self.source_file}" -vcodec libx264 -crf 28 -preset fast "{out}"'
            msg = "⚡ Comprimiendo (Modo Equilibrado)..."
        else:
            out = base + ".mp3"
            cmd = f'ffmpeg.exe -y -i "{self.source_file}" -vn -ab 192k "{out}"'
            msg = "🎵 Extrayendo audio..."

        self.status_label.configure(text=msg, text_color=COLORS["accent"])
        self.btn_convert.configure(state="disabled", text="PROCESANDO...", fg_color=COLORS["bg_card"])
        
        threading.Thread(target=self.ejecutar_ffmpeg, args=(cmd, out)).start()

    def ejecutar_ffmpeg(self, cmd, out):
        try:
            info = subprocess.STARTUPINFO()
            info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            subprocess.Popen(cmd, startupinfo=info).wait()
            self.status_label.configure(text=f"✅ COMPLETADO: {os.path.basename(out)}", text_color=COLORS["accent"])
        except Exception as e:
            self.status_label.configure(text=f"❌ Error: {e}", text_color="red")
        
        self.btn_convert.configure(state="normal", text="🚀 INICIAR PROCESAMIENTO", fg_color=COLORS["accent"])

if __name__ == "__main__":
    app = SistemaMultimedia()
    app.mainloop()