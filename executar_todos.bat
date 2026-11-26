@echo off
echo ==============================================================
echo        GERADOR DE RELATORIOS - PRODUTOS 1 E 4
echo ==============================================================
echo.
echo Executando o script do Anexo I (P4) - Relatorio fotografico...
python scripts\gerar_anexo_I_P4.py
echo.

echo Executando o script do Anexo II (P4) - Planilhas de Materiais...
python scripts\gerar_anexo_II_P4.py
echo.

echo Executando o script do Anexo III (P1) - Fotos da Atividade...
python scripts\gerar_anexo_III_P1.py
echo.

echo Executando o script do Anexo III (P4) - Mesclar PDFs e Imagens...
python scripts\gerar_anexo_III_P4.py
echo.

echo Executando o script do Anexo IV (P1) - Tabelas de Frequencia...
python scripts\gerar_anexo_IV_P1.py
echo.

echo ==============================================================
echo Todos os relatorios concluidos! Verifique a pasta "saidas".
echo ==============================================================
pause
