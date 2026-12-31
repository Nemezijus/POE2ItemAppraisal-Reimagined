@echo off
cd /d "%~dp0"
set "WV=%ProgramFiles(x86)%\Microsoft Office\root\Office16\ADDINS\Microsoft Power Query for Excel Integrated\bin"
if not exist "%WV%\WebView2Loader.dll" exit /b 2
"%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe" /nologo /codepage:65001 /target:winexe /platform:x86 /out:Collector.exe /r:"%WV%\Microsoft.Web.WebView2.Core.dll" /r:"%WV%\Microsoft.Web.WebView2.WinForms.dll" /r:System.Web.Extensions.dll Collector.cs

