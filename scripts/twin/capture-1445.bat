@echo off
rem Chapter 112: capture the gas plant's twin at 14:45 in Unreal. Run in a Command Prompt, in the
rem folder with BonsaiTwin.uproject. Change TWIN_OUT for each run: the script refuses a folder that
rem already has files in it. For 12:00, change TWIN_STAGE, TWIN_OUT and TWIN_TIME together.
set TWIN_STAGE=D:/twin/MBR-twin-1445.usda
set TWIN_OUT=D:/twin/ue/run-1/1445
set TWIN_TIME=2027-06-01T14:45:00
set TWIN_VIEWS=D:/twin/views-C01.json
set TWIN_CAMERAS=01-plant-from-the-south-west,02-compression-and-the-rack,06-slug-catcher-relief
UnrealEditor.exe BonsaiTwin.uproject -nosplash -RenderOffscreen
