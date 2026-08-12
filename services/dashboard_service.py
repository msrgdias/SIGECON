from services.db import get_connection

def get_dashboard_data(conn):
    """Obtém todos os dados necessários para o dashboard"""
    cursor = conn.cursor()
    
    # Informações do concurso
    cursor.execute("""
        SELECT DESCRICAO, GRUPO, DATA_INICIO, DATA_FIM, 
               ANO_REFERENCIA, NUMERO_ETAPAS
        FROM CONCURSO 
        WHERE ID_CONCURSO = 1
    """)
    concurso = cursor.fetchone()
    
    if concurso:
        info_concurso = {
            'descricao': str(concurso[0]) if concurso[0] else 'N/A',
            'grupo': str(concurso[1]) if concurso[1] else 'N/A',
            'data_inicio': str(concurso[2]) if concurso[2] else 'N/A',
            'data_fim': str(concurso[3]) if concurso[3] else 'N/A',
            'ano_referencia': str(concurso[4]) if concurso[4] else 'N/A',
            'numero_etapas': str(concurso[5]) if concurso[5] else '0',
        }
    else:
        info_concurso = {
            'descricao': 'N/A',
            'grupo': 'N/A',
            'data_inicio': 'N/A',
            'data_fim': 'N/A',
            'ano_referencia': 'N/A',
            'numero_etapas': '0',
        }
    
    # Total de candidatos
    cursor.execute("SELECT COUNT(*) FROM CANDIDATO_INSCRICAO")
    total_candidatos = cursor.fetchone()[0] or 0
    
    # Total de cargos (cursos)
    cursor.execute("SELECT COUNT(*) FROM CURSOS")
    total_cargos = cursor.fetchone()[0] or 0
    
    # Total de setores
    cursor.execute("SELECT COUNT(*) FROM CONCURSO_SETOR")
    total_setores = cursor.fetchone()[0] or 0
    
    # Total de salas
    cursor.execute("SELECT COUNT(*) FROM CONCURSO_SETOR_SALAS")
    total_salas = cursor.fetchone()[0] or 0
    
    # Total de salas reservadas
    cursor.execute("""
        SELECT COUNT(*) 
        FROM CONCURSO_SETOR_SALAS 
        WHERE RESERVAR = 'SIM'
    """)
    total_salas_reservadas = cursor.fetchone()[0] or 0
    
    # Total de carteiras
    cursor.execute("SELECT SUM(QUANT_CARTEIRA) FROM CONCURSO_SETOR_SALAS")
    total_carteiras = cursor.fetchone()[0] or 0
    
    # Total de carteiras reservadas
    cursor.execute("""
        SELECT SUM(QUANT_CARTEIRA) 
        FROM CONCURSO_SETOR_SALAS 
        WHERE RESERVAR = 'SIM'
    """)
    total_carteiras_reservadas = cursor.fetchone()[0] or 0
    
    # Carteiras por turno
    cursor.execute("""
        SELECT cs.ID_GRUPO_DISTRIBUICAO as turno, SUM(css.QUANT_CARTEIRA) as total_carteiras
        FROM CONCURSO_SETOR cs
        INNER JOIN CONCURSO_SETOR_SALAS css ON cs.ID_SETOR = css.ID_SETOR
        GROUP BY cs.ID_GRUPO_DISTRIBUICAO
    """)
    
    carteiras_por_turno = {
        0: 0,  # Manhã
        1: 0,  # Tarde
        2: 0,  # Noite
    }
    
    for row in cursor.fetchall():
        turno = row[0]
        total = row[1] or 0
        if turno in carteiras_por_turno:
            carteiras_por_turno[turno] = total
    
    # Carteiras reservadas por turno
    cursor.execute("""
        SELECT cs.ID_GRUPO_DISTRIBUICAO as turno, SUM(css.QUANT_CARTEIRA) as total_reservadas
        FROM CONCURSO_SETOR cs
        INNER JOIN CONCURSO_SETOR_SALAS css ON cs.ID_SETOR = css.ID_SETOR
        WHERE css.RESERVAR = 'SIM'
        GROUP BY cs.ID_GRUPO_DISTRIBUICAO
    """)
    
    carteiras_reservadas_por_turno = {
        0: 0,  # Manhã
        1: 0,  # Tarde
        2: 0,  # Noite
    }
    
    for row in cursor.fetchall():
        turno = row[0]
        total = row[1] or 0
        if turno in carteiras_reservadas_por_turno:
            carteiras_reservadas_por_turno[turno] = total
    
    # Inscritos por nível
    cursor.execute("""
        SELECT c.NIVEL, COUNT(ci.ID_INSC) as total_inscritos
        FROM CURSOS c
        LEFT JOIN CANDIDATO_INSCRICAO ci ON ci.ID_CURSO = c.ID_CURSO
        WHERE c.NIVEL IS NOT NULL AND c.NIVEL != ''
        GROUP BY c.NIVEL
        ORDER BY total_inscritos DESC
    """)
    
    inscritos_por_nivel = []
    for row in cursor.fetchall():
        inscritos_por_nivel.append({
            'nivel': str(row[0]) if row[0] else 'Não informado',
            'total': row[1] if row[1] else 0
        })
    
    if not inscritos_por_nivel:
        inscritos_por_nivel = [
            {'nivel': 'Fundamental', 'total': 0},
            {'nivel': 'Médio', 'total': 0},
            {'nivel': 'Superior', 'total': 0},
            {'nivel': 'Pós-graduação', 'total': 0},
        ]
    
    # Candidatos por sexo
    cursor.execute("""
        SELECT SEXO, COUNT(*) 
        FROM CANDIDATO_INSCRICAO 
        WHERE SEXO IN ('M', 'F')
        GROUP BY SEXO
    """)
    sexo_data = cursor.fetchall()
    candidatos_por_sexo = {'M': 0, 'F': 0}
    for sexo, count in sexo_data:
        if sexo in candidatos_por_sexo:
            candidatos_por_sexo[sexo] = count
    
    # Top cargos com mais inscrições
    cursor.execute("""
        SELECT FIRST 5 c.CURSO, COUNT(ci.ID_INSC) as total
        FROM CURSOS c
        LEFT JOIN CANDIDATO_INSCRICAO ci ON ci.ID_CURSO = c.ID_CURSO
        GROUP BY c.ID_CURSO, c.CURSO
        ORDER BY total DESC
    """)
    top_cargos = []
    for row in cursor.fetchall():
        top_cargos.append({
            'curso': str(row[0]) if row[0] else 'Sem nome',
            'total': row[1] if row[1] else 0
        })
    
    return {
        'info_concurso': info_concurso,
        'total_candidatos': total_candidatos,
        'total_cargos': total_cargos,
        'total_setores': total_setores,
        'total_salas': total_salas,
        'total_salas_reservadas': total_salas_reservadas,
        'total_carteiras': total_carteiras,
        'total_carteiras_reservadas': total_carteiras_reservadas,
        'carteiras_por_turno': carteiras_por_turno,
        'carteiras_reservadas_por_turno': carteiras_reservadas_por_turno,
        'inscritos_por_nivel': inscritos_por_nivel,
        'candidatos_por_sexo': candidatos_por_sexo,
        'top_cargos': top_cargos,
    }