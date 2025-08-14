#============================================================
# SMC100Controller Class Definition
# Encapsulates CLR initialization, device connection, and common commands
import sys
import os
import clr  # pythonnet CLR module for .NET interoperability
import time
#import system


class SMC100Controller:
    def __init__(self, dll_folder, com_port, axis=1, printshow=False):
        """
        Initialize pythonnet CLR, load SMC100 DLL, and open connection.
        :param dll_folder: Folder path containing the DLL
        :param com_port: COM port string (e.g. 'COM4')
        :param axis: Axis number for commands (default=1)
        """
        self.axis = axis
        self.com_port = com_port

        clr.AddReference(dll_folder)

        # 3) Import the .NET class
        from CommandInterfaceSMC100 import SMC100 
        self._smc = SMC100()

        # 4) Open the instrument on specified COM port
        result = self._smc.OpenInstrument(self.com_port)
        if printshow == True:
            print(result)
        if result != 0:
            raise RuntimeError(f"Failed to open instrument on {self.com_port}, error code {result}")
    

    def execute(self, command, *params, debug=False):
        """
        Dynamically execute any SMC100 command by name.
        :param command: String name of method (e.g. 'TP_Get', 'VE')
        :param params: Additional parameters for the method
        :returns: Tuple(response_value(s)) on success
        :raises RuntimeError: if the command returns an error code
        """
        # Build method name: direct mapping to .NET API, e.g. 'TP_Get' or 'SR_Get'
        if not hasattr(self._smc, command):
            raise AttributeError(f"SMC100 has no command '{command}'")

        # Call the method with axis and any extra params
        method = getattr(self._smc, command)
        # Many methods follow signature: method(axis, *args)
        result_tuple = method(self.axis, *params)

        # At minimum: (resultCode, value), optionally ending with errString
        result_code = result_tuple[0]
        if result_code != 0:
            # Assume last element is error string if present
            err = result_tuple[-1] if len(result_tuple) > 1 else None
            raise RuntimeError(f"Error executing {command}: {err or 'code '+str(result_code)}")

        # On success, return all output elements except the result code
        # (could be a single value or multiple)
        if debug == True:
            return result_tuple
        outputs = result_tuple[1:]
        # If only one output, unwrap it
        if len(outputs) == 2:
            return outputs[0]
        return outputs[:-1]
    
    def is_moving(self):
        # TS_Get returns an integer status code
        ErrorCode, StatusCode = self.execute('TS')
        # 0x28 = moving, 0x1E/0x1F = homing; any other = idle
        return StatusCode in ('28', '1E', '1F')
    
    def motion_time(self, dist):
        # Returns motion time for a relative move dist
        self.execute("PT_Set", abs(dist))
        return self.execute("PT_Get")

if __name__ == '__main__':
    DLL_FOLDER = r'C:\Windows\Microsoft.NET\assembly\GAC_64\Newport.SMC100.CommandInterface\v4.0_2.0.0.3__d9d722840772240b\Newport.SMC100.CommandInterface.dll'
    COM_PORT   = 'COM6'
    AXIS       = 1

    ctl = SMC100Controller(dll_folder=DLL_FOLDER, com_port=COM_PORT, axis=AXIS, printshow=False)

    print("Device ID:", ctl.execute("ID_Get") )
    print("Firmware:", ctl.execute("VE") )
    print("Homing:", ctl.execute("OR") )

    print("position:", ctl.execute("TP"))

    ctl.execute("PA_Set", 0)

    if False:
        mot_time = ctl.motion_time(10)
        buffer = 0.005
        print("relative time to move 10 degres:", mot_time )
        
        ctl.execute("PR_Set", 10)
        time.sleep(mot_time + buffer)
        ctl.execute("PR_Set", -10)
        time.sleep(mot_time + buffer +1)

        print("position:", ctl.execute("TP"))

    
    
    

