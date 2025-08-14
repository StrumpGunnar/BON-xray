### Important: Install pythonnet package ####



import sys

import time

# print("Adding location of Newport.SMC100.CommandInterface.dll to sys.path")

# sys.path.append(r'C:\Windows\Microsoft.NET\assembly\GAC_64\Newport.SMC100.CommandInterface\v4.0_2.0.0.3__d9d722840772240b')



# importing the path to the assembly does not work



import clr



print("Importing location of Newport.SMC100.CommandInterface.dll")



clr.AddReference(r'C:\Windows\Microsoft.NET\assembly\GAC_64\Newport.SMC100.CommandInterface\v4.0_2.0.0.3__d9d722840772240b\Newport.SMC100.CommandInterface.dll')

from CommandInterfaceSMC100 import SMC100

#import System



instrument="COM3"

print ('Instrument Key=>', instrument)



SMC = SMC100()

result = SMC.OpenInstrument(instrument)



result, response, errString = SMC.VE(1,str(),str())



result,errString = SMC.OR(1,str())



time.sleep(4)





if result == 0 :

 print('controller revision=>', response)

else:

 print('Error=>',errString)



result, Position, errString = SMC.TP(1,float(),str())



if result == 0 :

 print('position=>', Position)

else:

 print('Error=>',errString)



displacement1=2.5



result, errString = SMC.PT_Set(1,displacement1,str())

if result == 0 :

 result, Motiontime, errString = SMC.PT_Get(1,float(),str())

 if result == 0 :

  print('Motiontime=>', Motiontime)

 else:

  print('Error=>',errString)

else:

 print('Error=>',errString)



displacement2=25



result, errString = SMC.PT_Set(1,displacement2,str())

if result == 0 :

 result, Motiontime, errString = SMC.PT_Get(1,float(),str())

 if result == 0 :

  print('Motiontime=>', Motiontime)

 else:

  print('Error=>',errString)

else:

 print('Error=>',errString)



result,errString = SMC.PR_Set(1,displacement2,str())

if result == 0 :

 result, Position, errString = SMC.TP(1,float(),str())

 if result == 0 :

  print('position=>', Position)

 else:

  print('Error=>',errString)

else:

 print('Error=>',errString)



 SMC.CloseInstrument()
