import os
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

import gxipy as gx
import cv2
import numpy as np
from PIL import Image, ImageTk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from SMC100class import SMC100Controller

# Hardcoded DLL path
DLL_PATH = r"C:\Windows\Microsoft.NET\assembly\GAC_64\Newport.SMC100.CommandInterface\v4.0_2.0.0.3__d9d722840772240b\Newport.SMC100.CommandInterface.dll"

class RotationAcquisitionGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Rotation & Image Acquisition with Median Averaging")
        self.geometry("1800x800")

        # GRID CONFIG
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=8)
        self.grid_rowconfigure(0, weight=1)

        # LEFT PANEL
        left = tk.Frame(self)
        left.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        left.grid_rowconfigure(8, weight=1)

        # Motor Settings
        motor_frame = tk.LabelFrame(left, text="Motor Settings", padx=10, pady=10)
        motor_frame.grid(row=0, column=0, sticky="ew", pady=5)
        tk.Label(motor_frame, text="COM Port:").grid(row=0, column=0, sticky="e")
        self.com_entry = tk.Entry(motor_frame)
        self.com_entry.insert(0, "COM6")
        self.com_entry.grid(row=0, column=1, sticky="w")
        tk.Button(motor_frame, text="Init Motor", command=self.init_motor).grid(row=1, column=0, columnspan=2, pady=5)

        # Camera Settings
        cam_frame = tk.LabelFrame(left, text="Camera Settings", padx=10, pady=10)
        cam_frame.grid(row=1, column=0, sticky="ew", pady=5)
        tk.Label(cam_frame, text="Exposure (s):").grid(row=0, column=0, sticky="e")
        self.exp_entry = tk.Entry(cam_frame); self.exp_entry.insert(0, "0.1"); self.exp_entry.grid(row=0, column=1, sticky="w")
        tk.Label(cam_frame, text="Gain:").grid(row=1, column=0, sticky="e")
        self.gain_entry = tk.Entry(cam_frame); self.gain_entry.insert(0, "0"); self.gain_entry.grid(row=1, column=1, sticky="w")
        btn_frame = tk.Frame(cam_frame)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=5)
        tk.Button(btn_frame, text="Init Camera", command=self.init_camera).grid(row=0, column=0, padx=5)
        self.start_btn = tk.Button(btn_frame, text="Start Live", command=self.start_stream, state='disabled'); self.start_btn.grid(row=0, column=1, padx=5)
        self.stop_btn  = tk.Button(btn_frame, text="Stop Live",  command=self.stop_stream,  state='disabled'); self.stop_btn.grid(row=0, column=2, padx=5)
        self.disable_btn = tk.Button(btn_frame, text="Disable Camera", command=self.disable_camera, state='disabled'); self.disable_btn.grid(row=0, column=3, padx=5)

        # Acquisition Settings
        acq_frame = tk.LabelFrame(left, text="Acquisition", padx=10, pady=10)
        acq_frame.grid(row=2, column=0, sticky="ew", pady=5)
        params = ["Step (°):", "# Steps:", "Images/Step:", "Pixel Size (µm):", "SDD:", "SOD:"]
        for i, txt in enumerate(params): tk.Label(acq_frame, text=txt).grid(row=i, column=0, sticky="e")
        self.step_entry = tk.Entry(acq_frame); self.step_entry.insert(0, "90"); self.step_entry.grid(row=0, column=1, sticky="w")
        self.count_entry= tk.Entry(acq_frame); self.count_entry.insert(0, "4"); self.count_entry.grid(row=1, column=1, sticky="w")
        self.nimgs_entry= tk.Entry(acq_frame); self.nimgs_entry.insert(0, "5"); self.nimgs_entry.grid(row=2, column=1, sticky="w")
        self.pixel_size_entry = tk.Entry(acq_frame); self.pixel_size_entry.insert(0, "3"); self.pixel_size_entry.grid(row=3, column=1, sticky="w")
        self.sdd_entry  = tk.Entry(acq_frame); self.sdd_entry.insert(0, "100"); self.sdd_entry.grid(row=4, column=1, sticky="w")
        self.sod_entry  = tk.Entry(acq_frame); self.sod_entry.insert(0, "50"); self.sod_entry.grid(row=5, column=1, sticky="w")
        tk.Button(acq_frame, text="Calc Mag", command=self.calc_magnification).grid(row=6, column=1, pady=5)
        self.mag_label = tk.Label(acq_frame, text="Mag: 0.00"); self.mag_label.grid(row=7, column=0, columnspan=2)
        tk.Label(acq_frame, text="Start Pos (°):").grid(row=8, column=0, sticky="e")
        self.startpos_entry = tk.Entry(acq_frame); self.startpos_entry.insert(0, "-180"); self.startpos_entry.grid(row=8, column=1, sticky="w")
        tk.Label(acq_frame, text="Base Folder:").grid(row=9, column=0, sticky="e")
        self.base_entry = tk.Entry(acq_frame); self.base_entry.insert(0, "C:/Users/uuvog/Pictures/X-ray images"); self.base_entry.grid(row=9, column=1, sticky="ew")
        tk.Button(acq_frame, text="Browse...", command=self.browse_base).grid(row=9, column=2)
        tk.Button(acq_frame, text="Start", command=self.start_acquisition, bg="green", fg="white").grid(row=10, column=1, pady=10)

        # Log area
        self.log = scrolledtext.ScrolledText(left, state='disabled')
        self.log.grid(row=8, column=0, sticky="nsew", pady=5)

        # RIGHT PANEL
        right = tk.Frame(self)
        right.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        right.grid_rowconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        # Live preview (tkinter)
        live_frame = tk.LabelFrame(right, text="Live Preview", padx=10, pady=10)
        live_frame.grid(row=0, column=0, sticky="nsew", pady=(0,5))
        self.live_label = tk.Label(live_frame)
        self.live_label.pack(expand=True, fill="both")

        # Snapshot preview (Matplotlib, compact)
        snap_frame = tk.LabelFrame(right, text="Last Saved Image", padx=10, pady=10)
        snap_frame.grid(row=1, column=0, sticky="nsew", pady=(5,0))
        # Create a very small figure and canvas
        self.fig = Figure(figsize=(4,3), dpi=100, layout="constrained")
        self.ax_snap = self.fig.add_subplot(111)
        self.ax_snap.axis('off')
        blank = np.zeros((3036,4024), dtype='uint16')
        self.snap_im = self.ax_snap.imshow(blank, cmap='gray', vmin=0, vmax=4096, aspect='auto')
        self.canvas = FigureCanvasTkAgg(self.fig, master=snap_frame)
        toolbar = NavigationToolbar2Tk(self.canvas, snap_frame)
        toolbar.update()
        widget = self.canvas.get_tk_widget()
        widget.config(width=540, height=405)
        widget.pack()

        self.ctl = None
        self.cam = None
        self.device_manager = None
        self.streaming = False

    def calc_magnification(self):
        try:
            sdd = float(self.sdd_entry.get()); sod = float(self.sod_entry.get())
            mag = sdd/sod if sod else float('inf')
            self.mag_label.config(text=f"Mag: {mag:.3f}")
            self.mag = mag
            self.log_msg(f"Calculated magnification: {mag:.3f}")
        except Exception as e:
            messagebox.showerror("Calc Error", str(e))

    def log_msg(self, msg):
        self.log.config(state='normal')
        self.log.insert(tk.END, f"{time.strftime('%H:%M:%S')} - {msg}\n")
        self.log.see(tk.END)
        self.log.config(state='disabled')

    def browse_base(self):
        path = filedialog.askdirectory(title="Select Base Folder")
        if path:
            self.base_entry.delete(0, tk.END)
            self.base_entry.insert(0, path)

    def init_motor(self):
        try:
            if not os.path.isfile(DLL_PATH): raise FileNotFoundError(f"DLL not found: {DLL_PATH}")
            sys.path.append(os.path.dirname(DLL_PATH))
            com = self.com_entry.get().strip()
            self.ctl = SMC100Controller(dll_folder=DLL_PATH, com_port=com)
            self.log_msg("Motor initialized")
        except Exception as e:
            messagebox.showerror("Motor Init Error", str(e))
            self.log_msg(f"Motor init failed: {e}")

    def init_camera(self):
        try:
            self.device_manager = gx.DeviceManager()
            num, _ = self.device_manager.update_device_list()
            if num == 0: raise RuntimeError("No camera found")
            self.cam = self.device_manager.open_device_by_index(1)
            self.cam.RemoveParameterLimit.set(1)
            self.cam.TriggerMode.set(gx.GxSwitchEntry.OFF)
            self.cam.PixelFormat.set(gx.GxPixelFormatEntry.MONO12)
            self.apply_cam_settings()
            self.cam.stream_on()
            self.log_msg("Camera initialized")
            self.start_btn.config(state='normal')
            self.disable_btn.config(state='normal')
        except Exception as e:
            messagebox.showerror("Camera Init Error", str(e))
            self.log_msg(f"Camera init failed: {e}")

    def apply_cam_settings(self):
        exp = float(self.exp_entry.get()); gain = float(self.gain_entry.get())
        self.cam.ExposureTime.set(int(exp*1e6))
        self.cam.Gain.set(gain)
        self.log_msg(f"Applied camera settings: Exp={exp}s, Gain={gain}")

    def disable_camera(self):
        self.stop_stream()
        try:
            self.cam.stream_off()
            self.cam.close_device()
        except: pass
        self.cam=None
        self.start_btn.config(state='disabled')
        self.disable_btn.config(state='disabled')
        self.log_msg("Camera disabled")

    def start_stream(self):
        if not self.cam or self.streaming: return
        self.apply_cam_settings()
        self.cam.stream_on()
        self.streaming=True
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        threading.Thread(target=self._live_stream, daemon=True).start()

    def stop_stream(self):
        self.streaming=False
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.log_msg("Live stream stopped")

    def _live_stream(self):
        while self.streaming:
            try:
                img = self.cam.data_stream[0].get_image(timeout=10000)
                arr = img.get_numpy_array()
                if arr.dtype=='uint16': arr=(arr>>4).astype('uint8')
                elif arr.dtype!='uint8': arr=arr.astype('uint8')
                pil = Image.fromarray(arr).convert('RGB')
                pil.thumbnail((540,405))  # reduced live preview size  # smaller live preview
                self.live_image = ImageTk.PhotoImage(pil)
                self.live_label.after(0, lambda img=self.live_image: self.live_label.config(image=img))
            except Exception as e:
                self.log_msg(f"Live error: {e}")
                break

    def update_preview(self, path):
        try:
            arr = cv2.imread(path, cv2.IMREAD_UNCHANGED)
            if arr.dtype!='uint16': arr = arr.astype('uint16')
            self.snap_im.set_data(arr)
            self.snap_im.set_clim(0,4096)
            self.canvas.draw_idle()
        except Exception as e:
            self.log_msg(f"Snapshot preview failed: {e}")

    def start_acquisition(self):
        if not(self.ctl and self.cam): messagebox.showwarning("Not Ready","Initialize motor and camera first"); return
        threading.Thread(target=self._run_sequence,daemon=True).start()

    def _run_sequence(self):
        try:
            base=self.base_entry.get().strip()
            raw_folder=os.path.join(base,"raw")
            os.makedirs(raw_folder,exist_ok=True)
            meta_path=os.path.join(base,"metadata.txt")
            with open(meta_path,"w") as mfile:
                sdd=float(self.sdd_entry.get()); sod=float(self.sod_entry.get())
                mag=getattr(self,'mag',sdd/sod if sod else float('inf'))
                pix=float(self.pixel_size_entry.get()); exp=float(self.exp_entry.get())
                gain=float(self.gain_entry.get()); nimgs=int(self.nimgs_entry.get())
                start_pos=float(self.startpos_entry.get()); step=float(self.step_entry.get())
                total=int(self.count_entry.get())
                mfile.write(f"SDD: {sdd}\n")
                mfile.write(f"SOD: {sod}\n")
                mfile.write(f"Magnification: {mag:.3f}\n")
                mfile.write(f"Pixel Size (µm): {pix}\n")
                mfile.write(f"Gain: {gain}\n")
                mfile.write(f"Exposure: {exp}\n")
                mfile.write(f"Images/step: {nimgs}\n")
                mfile.write(f"Start position: {start_pos}\n")
                mfile.write("#    | degrees       | path\n")
                self.ctl.execute('PA_Set',start_pos)
                self.log_msg(f"Moving to start pos {start_pos}")
                while self.ctl.is_moving(): time.sleep(0.2)
                for i in range(1,total+1):
                    stack=[self.cam.data_stream[0].get_image(timeout=20000).get_numpy_array() for _ in range(nimgs)]
                    arr_stack=np.stack(stack,axis=0)
                    mean_arr=np.mean(arr_stack,axis=0).astype(arr_stack.dtype)
                    pos=self.ctl.execute('TP')
                    fname=f"Im{i:02d}_mean.tif"; path=os.path.join(raw_folder,fname)
                    cv2.imwrite(path,mean_arr)
                    mfile.write(f"{i:<6}| {pos:<14.6f}| {path}\n")
                    self.log_msg(f"Saved mean image {fname} at {path}")
                    self.after(0,self.update_preview,path)
                    self.log_msg(f"Step {i}/{total} at pos {pos}")
                    if i<total:
                        self.ctl.execute('PR_Set',step)
                        while self.ctl.is_moving(): time.sleep(0.1)
                self.ctl.execute('PA_Set',start_pos)
                while self.ctl.is_moving(): time.sleep(0.2)
                self.log_msg("Sequence complete, metadata saved.")
        except Exception as e:
            messagebox.showerror("Acquisition Error",str(e))
            self.log_msg(f"Acquisition failed: {e}")

if __name__ == '__main__':
    app = RotationAcquisitionGUI()
    app.mainloop()
