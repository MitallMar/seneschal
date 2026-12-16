@echo off
call "C:\Program Files\Microsoft Visual Studio\18\Enterprise\VC\Auxiliary\Build\vcvars64.bat"
set "T=%USERPROFILE%\Epic Games\UE_5.9\Engine\Source\ThirdParty"
set "A=%T%\Alembic\Deploy\alembic-1.8.9"
set "M=%T%\Imath\Deploy\Imath-3.2.2"
cl /nologo /std:c++17 /EHsc /MD /O2 /I"%A%\include" /I"%M%\include" /I"%M%\include\Imath" abc.cpp "%A%\VS2015\x64\lib\Alembic.lib" "%M%\VS2015\x64\lib\Imath-3_2.lib"
