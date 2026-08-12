# services/sistema_service.py
from services.db import get_connection, get_pasta_concursos
import os


def listar_concursos():
    """Lista todos os concursos disponíveis"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM RDB$RELATIONS WHERE RDB$RELATION_NAME = 'SISTEMA_MODELOS'")
        if cursor.fetchone()[0] == 0:
            conn.close()
            return []
        
        cursor.execute("""
            SELECT ID_MODELO, DESCRICAO, TIPO, CAMINHO_ARQUIVO
            FROM SISTEMA_MODELOS
            ORDER BY ID_MODELO DESC
        """)
        
        dados = cursor.fetchall()
        conn.close()
        
        pasta_concursos = get_pasta_concursos()
        dados_convertidos = []
        
        for d in dados:
            id_modelo = d[0]
            descricao = d[1]
            tipo = d[2] if d[2] else "CONCURSO PÚBLICO"  # Valor padrão se vazio
            caminho = d[3]
            
            # O caminho já está no formato "Concursos\NOME_ARQUIVO.FDB"
            if caminho and '\\' in caminho:
                nome_arquivo = caminho.split('\\')[-1]
            else:
                nome_arquivo = caminho
            
            caminho_completo = os.path.join(pasta_concursos, nome_arquivo)
            
            dados_convertidos.append((id_modelo, descricao, tipo, caminho_completo))
        
        return dados_convertidos
        
    except Exception as e:
        print(f"Erro ao listar concursos: {e}")
        return []