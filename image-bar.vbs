Option Explicit
Dim sh, fs, dir, cmd, rc
Set sh = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
dir = fs.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = dir
cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & dir & "\native\direct.ps1"" Point"
rc = sh.Run(cmd, 0, True)
If rc <> 0 Then MsgBox "DeskDive could not start. Check the active session and SSH connection.", 48, "MedGemma"
