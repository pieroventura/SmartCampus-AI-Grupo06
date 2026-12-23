@echo off
cd /d "%~dp0"
where php >nul 2>&1 || set "PATH=C:\xampp\php;%PATH%"
if not exist vendor\autoload.php call composer install --no-dev
if not exist vendor\autoload.php goto fallo
if not exist .env (
 copy .env.example .env
 php artisan key:generate || goto fallo
 echo Revisa los datos de MySQL en .env, guarda y cierra el editor.
 start /wait notepad .env
)
php artisan config:clear
php -d upload_max_filesize=5M -d post_max_size=10M artisan serve --host=127.0.0.1 --port=8000
:fallo
pause
