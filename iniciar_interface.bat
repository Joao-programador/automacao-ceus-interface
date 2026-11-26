@echo off
echo ==============================================================
echo        INICIANDO O PAINEL DE AUTOMAÇÃO DE RELATÓRIOS
echo ==============================================================
echo.
echo O servidor esta iniciando. Seu navegador sera aberto automaticamente.
echo Por favor, mantenha esta janela preta aberta enquanto usar a interface.
echo.

:: Inicia o servidor uvicorn em background
start /b python -m uvicorn app:app --host 127.0.0.1 --port 8001

:: Aguarda 2 segundos para dar tempo do servidor subir
timeout /t 2 /nobreak > NUL

:: Abre o navegador padrao na URL
start http://127.0.0.1:8001

echo Servidor rodando em http://127.0.0.1:8001
pause
