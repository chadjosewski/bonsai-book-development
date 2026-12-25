@echo off
rem Chapter 112: capture the gas plant's twin at 14:45 in Unreal. Run in a Command Prompt, in the
rem folder with BonsaiTwin.uproject. Change TWIN_OUT for each run: the script refuses a folder that
rem already has files in it. For 12:00, change TWIN_STAGE, TWIN_OUT and TWIN_TIME together.
setlocal
rem Keep the examples folder structure. Run from project/gasplant/twin/unreal.
set "UE_PYTHONPATH=%~dp0;%UE_PYTHONPATH%"
for %%I in ("..\usd\MBR-twin-1445.usda") do set "TWIN_STAGE=%%~fI"
for %%I in ("..\..\deliverables\C01\views-C01.json") do set "TWIN_VIEWS=%%~fI"
for %%I in ("..\ue\run-1\1445") do set "TWIN_OUT=%%~fI"
set "TWIN_STAGE=%TWIN_STAGE:\=/%"
set "TWIN_VIEWS=%TWIN_VIEWS:\=/%"
set "TWIN_OUT=%TWIN_OUT:\=/%"
set TWIN_TIME=2027-06-01T14:45:00
set TWIN_CAMERAS=01-plant-from-the-south-west,02-compression-and-the-rack,06-slug-catcher-relief
UnrealEditor.exe BonsaiTwin.uproject -nosplash -RenderOffscreen
