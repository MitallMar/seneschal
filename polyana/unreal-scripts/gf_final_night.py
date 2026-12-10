# Ночной чистовой рендер ролика 1 Полянки с автосклейкой (09.12.2026).
# Запуск в Unreal: import gf_final_night as N; N.go()
# По окончании рендера Movie Render Queue запускает skleyka_roll1.bat (ffmpeg: PNG + звук v5 -> mp4 и mov).
# Состояние: N._state (start, done, success). Журнал склейки: C:/Polyana/Export/_video/Polyana_Roll1_skleyka.log
import sys
import time
import subprocess
import unreal

sys.path.append('C:/Polyana/Unreal/Polyana/Saved/Scripts')

BAT = r'C:\Polyana\Export\_scripts\skleyka_roll1.bat'
_state = {}


def _done(executor, success):
    _state['done'] = time.ctime()
    _state['success'] = bool(success)
    unreal.log('gf_final_night: render finished, success=%s' % success)
    try:
        subprocess.Popen(['cmd.exe', '/c', BAT], creationflags=0x10)   # новая консоль, не ждём
        _state['mux'] = 'started ' + time.ctime()
        unreal.log('gf_final_night: mux started')
    except Exception as e:
        _state['mux'] = 'error %s' % e
        unreal.log_error('gf_final_night: mux error %s' % e)


def go(fps=30, spatial=8):
    import gf_flight as FL
    ex = FL.final(fps=fps, spatial=spatial)
    _state['executor'] = ex
    _state['start'] = time.ctime()
    ex.on_executor_finished_delegate.add_callable_unique(_done)
    print('night render started', _state['start'])
    return ex
