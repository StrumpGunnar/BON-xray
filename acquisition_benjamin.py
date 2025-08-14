# Script to acquire sequential images with the Daheng imaging camera
# Kian Shaker, June 2025


from PIL import Image
import cv2 
import time
import sys
import os  # Added for folder creation

# Put in the path where gxipy is.
sys.path.append(r'C:\Program Files\Daheng Imaging\GalaxySDK\Development\Samples\Python')

import gxipy as gx


def create_folders():
    """Create folder structure for storing raw and filtered images"""
    base_folder = "test"
    raw_folder = os.path.join(base_folder, "raw")

    # Create all folders if they don't exist
    for folder in [base_folder, raw_folder]:
        if not os.path.exists(folder):
            os.makedirs(folder)
            print(f"Created folder: {folder}")
        else:
            print(f"Folder already exists: {folder}")
    
    return raw_folder

def main():
    print("")
    print("Initializing camera and settings...")
    print("")
    
    # Create folder structure before starting acquisition
    raw_folder = create_folders()
    
    # Counter for image numbering
    image_counter = 1

    # Create a device manager
    device_manager = gx.DeviceManager()
    dev_num, dev_info_list = device_manager.update_device_list()
    if dev_num == 0:
        print("Number of enumerated devices is 0")
        return

    # Open the first device
    cam = device_manager.open_device_by_index(1)

    # Remove parameter limit (to allow for exposures up to 15 s)
    cam.RemoveParameterLimit.set(1)  # 1 = 'On'

    # Set trigger mode ON
    cam.TriggerMode.set(gx.GxSwitchEntry.ON)
    
    # Set trigger source to software
    cam.TriggerSource.set(gx.GxTriggerSourceEntry.SOFTWARE)

    # Set exposure
    exposure_time = 0.1 # seconds

    cam.ExposureTime.set(exposure_time*1e6) # Convert from s to us

    # Set gain
    cam.Gain.set(0)

    # set pixel format to MONO and 12 bit
    cam.PixelFormat.set(gx.GxPixelFormatEntry.MONO12)

    # Start data acquisition
    print("Starting data stream...")
    cam.stream_on()
    print("Camera ready.")
    
    while True:
        # Non-blocking key press detection (more accurate than input())
        print(f"\nWaiting for keypress to capture image #{image_counter}...")
        sys.stdout.flush()  # Ensure the message is displayed immediately
        
        # Wait for Enter key (blocking)
        input("")
        
        # Send software trigger command
        cam.TriggerSoftware.send_command()
        
        # Calculate appropriate timeout value (exposure time + buffer)
        timeout_ms = int(exposure_time * 1000) + 1000  # exposure in ms + 1000ms buffer

        # Get raw image (this will block until image is ready)
        raw_image = cam.data_stream[0].get_image(timeout=timeout_ms)
        

        # create numpy array with data from raw image
        numpy_image = raw_image.get_numpy_array()
        
        # Rotate image
        numpy_image = cv2.rotate(numpy_image, cv2.ROTATE_90_COUNTERCLOCKWISE)
        
        # Generate filename with sequential numbering (2 digits)
        filename = f'Im{image_counter:02d}.tif'
        
        # Save raw image
        raw_path = os.path.join(raw_folder, filename)
        cv2.imwrite(raw_path, numpy_image)
        
        
        # print image metadata
        print("\n=== IMAGE METADATA ===")
        print(f"Frame ID: {raw_image.get_frame_id()}")
        print(f"Dimensions: {raw_image.get_width()} × {raw_image.get_height()}")
        print(f"Images saved as:")
        print(f"  Raw: {raw_path}")
        
        # Increment image counter
        image_counter += 1
        
        # Ask if the user wants to capture another image
        response = input("\nCapture another image? (y/n): ")
        if response.lower() == 'n':
            break

    # stop data acquisition
    cam.stream_off()

    # close device
    cam.close_device()
    
    print("Camera closed. Exiting.")

if __name__ == "__main__":
    main()
