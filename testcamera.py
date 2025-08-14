import sys
import time

import cv2
import numpy as np
import matplotlib.pyplot as plt

# Path to your GalaxySDK Python samples
sys.path.append(r'C:\Program Files\Daheng Imaging\GalaxySDK\Development\Samples\Python')
import gxipy as gx

def init_camera(exposure_s=0.1, gain=0, pixel_format=gx.GxPixelFormatEntry.MONO12):
    """Initialize the first connected Daheng camera in free‑run mode."""
    dev_mgr = gx.DeviceManager()
    num, _ = dev_mgr.update_device_list()
    if num == 0:
        raise RuntimeError("No camera detected!")
    # Open the first device (index 1, since gxipy is 1-based)
    cam = dev_mgr.open_device_by_index(1)

    cam.RemoveParameterLimit.set(1)                    # allow long exposures
    cam.TriggerMode.set(gx.GxSwitchEntry.OFF)         # free‑run (no trigger)
    cam.ExposureTime.set(int(exposure_s * 1e6))       # in µs
    cam.Gain.set(gain)
    cam.PixelFormat.set(pixel_format)
    cam.stream_on()
    return cam

def live_view(cam, rotate_flag=True):
    """Grab frames in free‑run and show in matplotlib."""
    # Grab one frame to get shape
    raw = cam.data_stream[0].get_image(timeout=2000)
    frame = raw.get_numpy_array()
    if rotate_flag:
        frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
    h, w = frame.shape

    plt.ion()
    fig, ax = plt.subplots(figsize=(6, 6*h/w))
    img = ax.imshow(frame, cmap='gray', vmin=0, vmax=2**12 - 1)
    ax.axis('off')
    cbar = fig.colorbar(img, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('Pixel value')

    print("Live view started. Close window or Ctrl+C to stop.")
    try:
        while True:
            raw = cam.data_stream[0].get_image(timeout=2000)
            frame = raw.get_numpy_array()
            if rotate_flag:
                frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)

            img.set_data(frame)
            # If you want auto‑scaling:
            # img.set_clim(frame.min(), frame.max())

            fig.canvas.draw_idle()
            fig.canvas.flush_events()
            plt.pause(0.001)
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    finally:
        plt.ioff()
        plt.close(fig)

def main():
    print("\nInitializing camera...")
    cam = init_camera(exposure_s=0.1, gain=0)
    print("Camera ready. Entering live view.")
    live_view(cam, rotate_flag=True)
    print("Shutting down...")
    cam.stream_off()
    cam.close_device()
    print("Done.")

if __name__ == "__main__":
    main()
