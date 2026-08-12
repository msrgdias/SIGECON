# services/db.py
import fdb
import os
import sys


def resource_path(relative_path):
    """Obtém o caminho correto para um arquivo, tanto no código-fonte quanto no executável."""
    try:
        if getattr(sys, 'frozen', False):
            base_path = os.path.dirname(sys.executable)
        else:
            base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    except Exception:
        base_path = os.path.abspath(".")
    
    return os.path.join(base_path, relative_path)


def get_connection(caminho_arquivo=None):
    """Retorna uma conexão com o banco de dados Firebird"""
    
    # Tentar carregar a API do Firebird
    fbclient_paths = [
        resource_path("fbclient.dll"),
        os.path.join(os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.getcwd(), "fbclient.dll"),
        os.path.join(os.getcwd(), "fbclient.dll"),
        r"C:\Windows\System32\fbclient.dll",
        r"C:\Program Files\Firebird\Firebird_2_5\bin\fbclient.dll",
        r"C:\Program Files (x86)\Firebird\Firebird_2_5\bin\fbclient.dll",
    ]
    
    fbclient_loaded = False
    for path in fbclient_paths:
        if os.path.exists(path):
            try:
                fdb.load_api(path)
                print(f"fbclient.dll carregado de: {path}")
                fbclient_loaded = True
                break
            except Exception as e:
                print(f"Erro ao carregar {path}: {e}")
                continue
    
    if not fbclient_loaded:
        print("AVISO: Não foi possível carregar fbclient.dll")
    
    # Obter o diretório base
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.dirname(os.path.dirname(__file__))
    
    # Caminho da pasta Concursos
    pasta_concursos = os.path.join(base_dir, "Concursos")
    
    if not os.path.exists(pasta_concursos):
        try:
            os.makedirs(pasta_concursos)
            print(f"Pasta Concursos criada em: {pasta_concursos}")
        except Exception as e:
            print(f"Erro ao criar pasta Concursos: {e}")
    
    if caminho_arquivo:
        # Para arquivos de concurso
        nome_arquivo = os.path.basename(caminho_arquivo)
        caminho_completo = os.path.join(pasta_concursos, nome_arquivo)
        
        print(f"Conectando ao banco do concurso: {caminho_completo}")
        
        if not os.path.exists(caminho_completo):
            raise FileNotFoundError(f"Arquivo do concurso não encontrado: {caminho_completo}")
        
        return fdb.connect(
            dsn=caminho_completo,
            user='SYSDBA',
            password='masterkey',
            charset='WIN1252'
        )
    else:
        # Banco mestre
        db_mestre_path = os.path.join(pasta_concursos, "base.gdb")
        print(f"Conectando ao banco mestre: {db_mestre_path}")
        
        if not os.path.exists(db_mestre_path):
            raise FileNotFoundError(f"Banco mestre não encontrado: {db_mestre_path}")
        
        return fdb.connect(
            dsn=db_mestre_path,
            user='SYSDBA',
            password='masterkey',
            charset='WIN1252'
        )


def get_pasta_concursos():
    """Retorna o caminho da pasta Concursos"""
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.dirname(os.path.dirname(__file__))
    
    pasta_concursos = os.path.join(base_dir, "Concursos")
    
    if not os.path.exists(pasta_concursos):
        try:
            os.makedirs(pasta_concursos)
        except Exception:
            pass
    
    return pasta_concursos