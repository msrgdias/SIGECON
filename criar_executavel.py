import os
import shutil
import subprocess
import sys

def criar_executavel():
    """Cria o executável do SIGECON"""
    
    print("=" * 60)
    print("CRIANDO EXECUTÁVEL DO SIGECON")
    print("=" * 60)
    
    # 1. Limpar builds anteriores
    print("\n1. Limpando builds anteriores...")
    pastas = ['build', 'dist']
    for pasta in pastas:
        if os.path.exists(pasta):
            shutil.rmtree(pasta)
            print(f"   ✓ {pasta} removida")
    
    # 2. Criar executável
    print("\n2. Gerando executável (pode levar alguns minutos)...")
    
    comando = [
        sys.executable, '-m', 'PyInstaller',
        '--name', 'SIGECON',
        '--onefile',
        '--windowed',
        '--add-data', f'fbclient.dll{os.pathsep}.',
        '--hidden-import', 'fdb',
        '--hidden-import', 'flet',
        '--hidden-import', 'reportlab',
        '--hidden-import', 'PIL',
        'main.py'
    ]
    
    resultado = subprocess.run(comando)
    
    if resultado.returncode != 0:
        print("\n❌ Erro ao criar executável!")
        return False
    
    print("   ✓ Executável criado em dist/SIGECON.exe")
    return True

def preparar_entrega():
    """Prepara a pasta para enviar ao cliente"""
    
    print("\n3. Preparando pasta de entrega...")
    
    pasta_entrega = "SIGECON_PARA_ENVIAR"
    
    # Remover pasta antiga
    if os.path.exists(pasta_entrega):
        shutil.rmtree(pasta_entrega)
    
    # Criar nova pasta
    os.makedirs(pasta_entrega)
    
    # Criar subpastas
    os.makedirs(os.path.join(pasta_entrega, 'Concursos'))
    os.makedirs(os.path.join(pasta_entrega, 'assets'))
    
    # Copiar executável
    shutil.copy('dist/SIGECON.exe', pasta_entrega)
    print("   ✓ SIGECON.exe copiado")
    
    # Copiar DLL do Firebird
    if os.path.exists('fbclient.dll'):
        shutil.copy('fbclient.dll', pasta_entrega)
        print("   ✓ fbclient.dll copiado")
    
    # Copiar assets
    if os.path.exists('assets'):
        for item in os.listdir('assets'):
            origem = os.path.join('assets', item)
            destino = os.path.join(pasta_entrega, 'assets', item)
            if os.path.isdir(origem):
                shutil.copytree(origem, destino)
            else:
                shutil.copy(origem, destino)
        print("   ✓ assets copiados")
    
    # Copiar banco de dados exemplo (se existir)
    if os.path.exists('Concursos/base.gdb'):
        shutil.copy('Concursos/base.gdb', os.path.join(pasta_entrega, 'Concursos/'))
        print("   ✓ base.gdb copiado")
    
    # Criar arquivo de instruções
    criar_instrucoes(pasta_entrega)
    
    # Criar script de instalação
    criar_instalador(pasta_entrega)
    
    print(f"\n✅ Pasta de entrega pronta: {pasta_entrega}/")
    return True

def criar_instrucoes(pasta):
    """Cria arquivo de instruções para o cliente"""
    
    texto = """
========================================
         SIGECON - INSTRUÇÕES
========================================

PARA INSTALAR:

1. Copie a pasta SIGECON_PARA_ENVIAR para o computador do cliente

2. Cole onde desejar (ex: C:\\SIGECON ou Desktop)

3. Execute o arquivo "INSTALAR.bat" como Administrador

OU MANUALMENTE:

1. Execute o arquivo "SIGECON.exe"

2. Se pedir permissão, clique em "Permitir"

REQUISITOS:

- Windows 7, 8, 10 ou 11
- Conexão com internet (primeira execução)

ESTRUTURA DE PASTAS:

SIGECON_PARA_ENVIAR/
├── SIGECON.exe          # Programa principal
├── INSTALAR.bat         # Instalador automático
├── fbclient.dll         # Driver do Firebird
├── Concursos/           # Bancos de dados
│   └── base.gdb         # Banco mestre
└── assets/              # Imagens e recursos

SOLUÇÃO DE PROBLEMAS:

1. "DLL não encontrada":
   - O arquivo fbclient.dll está na mesma pasta?

2. "Banco de dados não encontrado":
   - A pasta Concursos existe?
   - O arquivo base.gdb está lá?

3. "Erro de permissão":
   - Execute como Administrador (botão direito)

4. Para ver o erro detalhado:
   - Abra o CMD na pasta
   - Digite: SIGECON.exe
   - Veja a mensagem de erro

------------------------------------------------
Suporte: [seu contato]
------------------------------------------------
"""
    
    with open(os.path.join(pasta, 'LEIA-ME.txt'), 'w', encoding='utf-8') as f:
        f.write(texto)
    print("   ✓ LEIA-ME.txt criado")

def criar_instalador(pasta):
    """Cria script de instalação automática"""
    
    script = """
@echo off
title Instalador SIGECON
color 0A

echo ========================================
echo      SIGECON - INSTALADOR
echo ========================================
echo.

:: Verificar se é administrador
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [AVISO] Execute este arquivo como Administrador!
    echo Clique com botao direito e escolha "Executar como administrador"
    echo.
    pause
    exit
)

echo Instalando SIGECON...
echo.

:: Criar pasta no Program Files
set DESTINO=%ProgramFiles%\\SIGECON

if not exist "%DESTINO%" (
    mkdir "%DESTINO%"
    echo Pasta criada: %DESTINO%
)

:: Copiar arquivos
echo Copiando arquivos...
xcopy /E /I /Y "*" "%DESTINO%"

:: Criar atalho na área de trabalho
set SCRIPT="%temp%\\criar_atalho.vbs"
echo Set oWS = WScript.CreateObject("WScript.Shell") > %SCRIPT%
echo sLinkFile = "%USERPROFILE%\\Desktop\\SIGECON.lnk" >> %SCRIPT%
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> %SCRIPT%
echo oLink.TargetPath = "%DESTINO%\\SIGECON.exe" >> %SCRIPT%
echo oLink.WorkingDirectory = "%DESTINO%" >> %SCRIPT%
echo oLink.Save >> %SCRIPT%
cscript /nologo %SCRIPT%
del %SCRIPT%

echo.
echo ========================================
echo     INSTALACAO CONCLUIDA!
echo ========================================
echo.
echo O SIGECON foi instalado em: %DESTINO%
echo Um atalho foi criado na area de trabalho.
echo.
echo Pressione qualquer tecla para sair...
pause > nul
"""
    
    with open(os.path.join(pasta, 'INSTALAR.bat'), 'w', encoding='utf-8') as f:
        f.write(script)
    print("   ✓ INSTALAR.bat criado")

def criar_arquivo_zip():
    """Cria um arquivo ZIP para enviar"""
    
    try:
        import zipfile
        
        print("\n4. Criando arquivo ZIP...")
        
        zip_name = 'SIGECON_Instalador.zip'
        
        with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk('SIGECON_PARA_ENVIAR'):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, 'SIGECON_PARA_ENVIAR')
                    zipf.write(file_path, arcname)
        
        print(f"   ✓ ZIP criado: {zip_name}")
        return True
    except Exception as e:
        print(f"   ⚠️ Não foi possível criar ZIP: {e}")
        return False

if __name__ == "__main__":
    print()
    if criar_executavel():
        if preparar_entrega():
            criar_arquivo_zip()
            print("\n" + "=" * 60)
            print("✅ PROCESSO CONCLUÍDO COM SUCESSO!")
            print("=" * 60)
            print("\n📦 Arquivo para enviar: SIGECON_Instalador.zip")
            print("\n📌 O cliente deve:")
            print("   1. Extrair o arquivo ZIP")
            print("   2. Executar INSTALAR.bat como Administrador")
            print("   3. Usar o atalho na área de trabalho")
            print("\n" + "=" * 60)
        else:
            print("\n❌ Erro ao preparar pasta de entrega")
    else:
        print("\n❌ Erro ao criar executável")