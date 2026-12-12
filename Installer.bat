@echo off
rem Installation (une seule fois) : bibliotheques Python + raccourci sur le Bureau
where py >nul 2>nul || (echo Python n'est pas installe : voir README.md & pause & exit /b)
py --version
py -m pip install --upgrade pywebview requests
py -c "import webview, clr, requests" 2>nul || (
  echo.
  echo ERREUR : pywebview ne s'est pas installe (voir les messages ci-dessus).
  echo Installe Python depuis python.org (pas le Microsoft Store) puis relance Installer.bat.
  echo Voir README.md, section Depannage.
  pause & exit /b
)
for /f "delims=" %%P in ('py -c "import sys,os;print(os.path.join(os.path.dirname(sys.executable),'pythonw.exe'))"') do set PYW=%%P
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Roblox Account Manager.lnk'); $s.TargetPath='%PYW%'; $s.Arguments='\"%~dp0roblox_comptes.pyw\"'; $s.WorkingDirectory='%~dp0'; $s.IconLocation='%~dp0icone.ico,0'; $s.Save()"
echo.
echo Installation terminee : raccourci "Roblox Account Manager" cree sur le Bureau.
pause
