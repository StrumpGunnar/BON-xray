from SMC100class import SMC100Controller
from PIL import Image
import cv2 
import time
import sys
import os  # Added for folder creation

sys.path.append(r'C:\Program Files\Daheng Imaging\GalaxySDK\Development\Samples\Python')

import gxipy as gx

# START MOTOR
# Customize these paths and COM port as needed
DLL_FOLDER = r'C:\Windows\Microsoft.NET\assembly\GAC_64\Newport.SMC100.CommandInterface\v4.0_2.0.0.3__d9d722840772240b\Newport.SMC100.CommandInterface.dll'
COM_PORT = 'COM3'
ctl = SMC100Controller(dll_folder=DLL_FOLDER, com_port=COM_PORT)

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



def test1():
    

    # region START CAMERA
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
    # endregion
    
    # RUN PROGRAM

    STEP_DEG   = 90
    TOTAL_STEPS = 4
    START_POS = -180

    ctl.execute('PA_Set', START_POS)
    #time.sleep(1)
    while ctl.is_moving():
        time.sleep(0.5)
        print("Is moving?", ctl.is_moving())
        print(F"going to{START_POS}")

    print("Starting stepping...")

    for i in range(TOTAL_STEPS):
        
        #time.sleep(0.5)
        cam.TriggerSoftware.send_command()

        # Calculate appropriate timeout value (exposure time + buffer)
        timeout_ms = int(exposure_time * 1000) + 1000  # exposure in ms + 1000ms buffer

        # Get raw image (this will block until image is ready)
        raw_image = cam.data_stream[0].get_image(timeout=timeout_ms)
        

        # create numpy array with data from raw image
        numpy_image = raw_image.get_numpy_array()
        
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

        print(f"  Step {i+1}/{TOTAL_STEPS} done (pos = {ctl.execute('TP')}°)")

        # Issue a 1° relative move
        if i == TOTAL_STEPS-1:
            continue
        else:
            ctl.execute('PR_Set', STEP_DEG)
        # Wait until that move completes
        #time.sleep(0.5)
        while ctl.is_moving():
            continue
        # Optional pause between steps


    # stop data acquisition
    cam.stream_off()

    # close device
    cam.close_device()
    
    print("Camera closed. Exiting.")

    print(f"Completed full {TOTAL_STEPS}° rotation.")
    print("Final position:", ctl.execute('TP'))
    print(f"Now moving to {START_POS}")
    ctl.execute('PA_Set', START_POS)
    time.sleep(0.5)
    print("position:", ctl.execute('TP'))


if __name__ == "__main__":
    test1()