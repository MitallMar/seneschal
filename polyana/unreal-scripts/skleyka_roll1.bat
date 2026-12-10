@echo off
rem Склейка ролика 1 Полянки: PNG-кадры чистового рендера + звук v5 -> mp4 (просмотр/YouTube) и mov (мастер).
rem Запускается сам после ночного рендера (gf_final_night.py), можно и руками двойным щелчком.
chcp 65001 >nul
set FF=C:\Users\Admin\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe
set FR=C:\Polyana\Renders\Flight_Final
set WAV=C:\Polyana\Export\_audio\mix\roll1_zvuk_v4c_5.wav
set OUT=C:\Polyana\Export\_video
set LOG=%OUT%\Polyana_Roll1_skleyka.log

echo start %date% %time% > "%LOG%"
echo png frames: >> "%LOG%"
dir /b "%FR%\*.png" | find /c ".png" >> "%LOG%"

"%FF%" -y -hide_banner -framerate 30 -start_number 0 -i "%FR%\LS_GF_Flight.%%04d.png" -i "%WAV%" ^
  -map 0:v:0 -map 1:a:0 -c:v libx264 -preset slow -crf 14 -profile:v high -pix_fmt yuv420p -r 30 ^
  -c:a aac -b:a 320k -ar 48000 -movflags +faststart -shortest "%OUT%\Polyana_Roll1_final.mp4" >> "%LOG%" 2>&1
echo mp4 exit %errorlevel% %time% >> "%LOG%"

"%FF%" -y -hide_banner -framerate 30 -start_number 0 -i "%FR%\LS_GF_Flight.%%04d.png" -i "%WAV%" ^
  -map 0:v:0 -map 1:a:0 -c:v prores_ks -profile:v 3 -pix_fmt yuv422p10le -r 30 ^
  -c:a pcm_s24le -ar 48000 -shortest "%OUT%\Polyana_Roll1_master.mov" >> "%LOG%" 2>&1
echo mov exit %errorlevel% %time% >> "%LOG%"

echo done %date% %time% >> "%LOG%"
dir "%OUT%\Polyana_Roll1_final.mp4" "%OUT%\Polyana_Roll1_master.mov" >> "%LOG%" 2>&1

rem Выключение ПК через 2 минуты (просьба пользователя 09.12). Отменить: shutdown /a
echo shutdown in 120 s %time% >> "%LOG%"
shutdown /s /f /t 120 /c "Polyana roll 1 done. PC shuts down in 2 min. Cancel: shutdown /a"
