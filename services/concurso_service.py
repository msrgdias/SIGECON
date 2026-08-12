# services/concurso_service.py
import os
import fdb
from datetime import datetime
from pathlib import Path
import sys


def get_base_dir():
    """Obtém o diretório base do sistema"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_pasta_concursos():
    """Retorna o caminho da pasta Concursos"""
    base_dir = get_base_dir()
    pasta_concursos = os.path.join(base_dir, "Concursos")
    
    if not os.path.exists(pasta_concursos):
        try:
            os.makedirs(pasta_concursos)
            print(f"Pasta Concursos criada em: {pasta_concursos}")
        except Exception as e:
            print(f"Erro ao criar pasta Concursos: {e}")
    
    return pasta_concursos


def listar_concursos_db(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT ID_CONCURSO, DESCRICAO, TIPO FROM CONCURSO ORDER BY ID_CONCURSO")
    return cursor.fetchall()


def atualizar_concurso(conn, id_c, descricao, grupo):
    try:
        cursor = conn.cursor()
        print(f"=== ATUALIZANDO CONCURSO ===")
        print(f"ID: {id_c}")
        print(f"Descrição: {descricao}")
        print(f"Grupo: {grupo}")
        
        cursor.execute(
            "UPDATE CONCURSO SET DESCRICAO = ?, TIPO = ? WHERE ID_CONCURSO = ?",
            (descricao, grupo, id_c)
        )
        conn.commit()
        
        linhas_afetadas = cursor.rowcount
        print(f"Linhas afetadas: {linhas_afetadas}")
        
        return True
            
    except Exception as e:
        print(f"❌ Erro ao atualizar: {e}")
        import traceback
        traceback.print_exc()
        return False


def listar_concursos_sistema(conn_base):
    """Lista concursos da tabela SISTEMA_MODELOS"""
    cursor = conn_base.cursor()
    cursor.execute("""
        SELECT ID_MODELO, DESCRICAO, TIPO, CAMINHO_ARQUIVO 
        FROM SISTEMA_MODELOS 
        ORDER BY ID_MODELO DESC
    """)
    return cursor.fetchall()


def gerar_proximo_id_concurso(conn_base):
    """Gera o próximo ID disponível para concurso"""
    cursor = conn_base.cursor()
    cursor.execute("SELECT COALESCE(MAX(ID_MODELO), 0) + 1 FROM SISTEMA_MODELOS")
    return cursor.fetchone()[0]


def verificar_id_existe(conn_base, id_concurso):
    """Verifica se o ID já existe na tabela SISTEMA_MODELOS"""
    cursor = conn_base.cursor()
    cursor.execute("SELECT COUNT(*) FROM SISTEMA_MODELOS WHERE ID_MODELO = ?", (id_concurso,))
    return cursor.fetchone()[0] > 0


def criar_estrutura_banco(conn_novo):
    """Cria todas as tabelas no novo banco de dados"""
    cursor_novo = conn_novo.cursor()
    
    sql_tabelas = """
    CREATE TABLE ATENDIMENTO_ESPECIAL (
        ID_INSC      INTEGER NOT NULL,
        ID_CONCURSO  INTEGER NOT NULL,
        ID_CPF       VARCHAR(20) NOT NULL,
        ID_CURSO     INTEGER NOT NULL,
        DEFICIENCIA  VARCHAR(100),
        NECESSIDADE  VARCHAR(100),
        STATUS       VARCHAR(3)
    );

    CREATE TABLE ATENDIMENTO_ESPECIAL_TIPOS (
        ID_ATENDIMENTO_ESPECIAL  INTEGER NOT NULL,
        ID_CONCURSO              INTEGER,
        DESCRICAO                VARCHAR(255),
        RESERVAR                 VARCHAR(3)
    );

    CREATE TABLE CADERNO_PROVA (
        ID_CADERNO_PROVA   INTEGER NOT NULL,
        ID_CONCURSO        INTEGER,
        ID_CADERNO         INTEGER,
        ID_CONCURSO_PROVA  INTEGER,
        PROVA              VARCHAR(255),
        PONTUACAO          INTEGER,
        VINCULAR           VARCHAR(3),
        ID_PROVA_VINCULO   INTEGER,
        PROVA_VINCULO      VARCHAR(255),
        TIPO               VARCHAR(50),
        ID_GABARITO        INTEGER,
        QUANT_QUESTOES     INTEGER,
        QUESTAO_INICIAL    INTEGER,
        QUESTAO_FINAL      INTEGER,
        PESO               DOUBLE PRECISION
    );

    CREATE TABLE CANDIDATO_CARTAO_INSC (
        ID_CARTAO     INTEGER NOT NULL,
        ID_CONCURSO   INTEGER,
        ID_INSCRICAO  INTEGER,
        ID_SETOR      INTEGER,
        ID_SALA       INTEGER,
        CIDADE        VARCHAR(255),
        SETOR         VARCHAR(10),
        SALA          VARCHAR(10),
        CARTEIRA      VARCHAR(10),
        NUM_INSC      VARCHAR(50),
        DATA          DATE,
        HORA          TIME
    );

    CREATE TABLE CANDIDATO_DESEMPENHO (
        ID_DESEMPENHO      INTEGER NOT NULL,
        ID_CONCURSO        INTEGER,
        ID_INSC            INTEGER,
        ID_RESPOSTA        INTEGER,
        ID_GABARITO        INTEGER,
        ID_PROVA           INTEGER,
        PROVA              VARCHAR(255),
        QUANT_QUEST_ACERT  INTEGER,
        NOTA               DOUBLE PRECISION,
        TIPO               VARCHAR(50),
        NOTA_COMPARA       DOUBLE PRECISION
    );

    CREATE TABLE CANDIDATO_INSCRICAO (
        ID_INSC                 INTEGER NOT NULL,
        ID_CONCURSO             INTEGER,
        REQUERIMENTO            INTEGER,
        NOME                    VARCHAR(100),
        SEXO                    VARCHAR(10),
        DATANASC                DATE,
        RG_NUMERO               VARCHAR(20),
        RG_ORGAO                VARCHAR(20),
        RG_UF                   VARCHAR(10),
        ENDERECO                VARCHAR(100),
        NUMERO                  VARCHAR(10),
        COMPLEMENTO             VARCHAR(200),
        BAIRRO                  VARCHAR(50),
        CIDADE                  VARCHAR(50),
        UF                      VARCHAR(2),
        CEP                     VARCHAR(15),
        TELEFONE                VARCHAR(15),
        CELULAR                 VARCHAR(15),
        ID_CURSO                INTEGER,
        LINGUA                  VARCHAR(20),
        DEFVISUAL               VARCHAR(3),
        DEFAUDITIVA             VARCHAR(3),
        DEFFISICA               VARCHAR(3),
        SINISTRO                VARCHAR(3),
        CIDADEPROVA             VARCHAR(150),
        ESCOLAPUBLIC            VARCHAR(3),
        DATACAD                 DATE,
        HORACAD                 TIME,
        CARTAO_INSC             VARCHAR(20),
        ID_USUARIO              INTEGER,
        LOGIN                   VARCHAR(30),
        STATUS                  VARCHAR(20),
        PACOTE                  INTEGER,
        MEDIA_GERAL             DOUBLE PRECISION,
        TREINANDO               VARCHAR(50),
        COTA_INCLUSAO           VARCHAR(3),
        ID_PRECADASTRO          INTEGER,
        MOTIVO_ELIMIN           VARCHAR(100),
        ELIMINADO               VARCHAR(3),
        ID_GRUPO_DISTRIBUICAO   INTEGER DEFAULT 0,
        CPF                     VARCHAR(20),
        NOSSONUMERO             VARCHAR(20),
        NOSSONUMEROBANCO        VARCHAR(20),
        PONTUACAO_ESPECIAL      SMALLINT DEFAULT 0,
        NOME_PAI                VARCHAR(255),
        NOME_MAE                VARCHAR(255),
        DEFICIENCIA             VARCHAR(255),
        NESSECIDADE             VARCHAR(255),
        COR_RACA                SMALLINT,
        EMAIL                   VARCHAR(150),
        PAGAMENTO               VARCHAR(2),
        SALA                    VARCHAR(5),
        CADEIRA                 VARCHAR(5),
        TURNO                   VARCHAR(10),
        LOCALDEPROVA            INTEGER,
        FOTO                    VARCHAR(255),
        QRCODEPATH              VARCHAR(50),
        EMV                     VARCHAR(255),
        LINHADIGITAVEL          VARCHAR(50),
        VALORORIGINALPAGAMENTO  DOUBLE PRECISION,
        VALORLIQUIDORECEBEDOR   DOUBLE PRECISION,
        VALORTARIFARECEBEDOR    DOUBLE PRECISION,
        TIMESTAMPPAGAMENTO      VARCHAR(19),
        PROVA_TITULO            VARCHAR(3),
        PROVA_PRATICA           VARCHAR(3)
    );

    CREATE TABLE CANDIDATO_RESPOSTAS (
        ID_RESPOSTA  INTEGER NOT NULL,
        ID_CONCURSO  INTEGER,
        ID_GABARITO  INTEGER,
        ID_CADERNO   INTEGER,
        ID_INSC      INTEGER,
        NUM_INSC     VARCHAR(50),
        RESPOSTAS    VARCHAR(255),
        SENSOR       VARCHAR(10),
        STATUS       VARCHAR(10),
        FALTOSOS     VARCHAR(10),
        ELIMINADO    VARCHAR(10)
    );

    CREATE TABLE CONCURSO (
        ID_CONCURSO         INTEGER NOT NULL,
        DESCRICAO           VARCHAR(255),
        GRUPO               VARCHAR(50),
        NUMERO_ETAPAS       INTEGER,
        DATA_INICIO         DATE,
        DATA_FIM            DATE,
        TIPO                VARCHAR(255),
        ID_USER_CRIADOR     INTEGER,
        USER_NOME           VARCHAR(255),
        DATA_HORARIO_PROVA  VARCHAR(255),
        ANO_REFERENCIA      VARCHAR(3),
        PONTO_CORTE         INTEGER DEFAULT 50,
        MULTIPLICADOR_VAGAS INTEGER DEFAULT 3
    );

    CREATE TABLE CONCURSO_NIVEL_TURNO (
        ID_NIVEL_TURNO  INTEGER NOT NULL,
        ID_CONCURSO     INTEGER,
        NIVEL           VARCHAR(50),
        TURNO           VARCHAR(20)
    );

    CREATE TABLE CONCURSO_CRITERIO_DESEMPATE (
        ID_CRITERIO  INTEGER NOT NULL,
        ID_CONCURSO  INTEGER,
        NIVEL        VARCHAR(50),
        ORDEM        INTEGER,
        ID_PROVA     INTEGER,
        CRITERIO     VARCHAR(100)
    );

    CREATE TABLE CONCURSO_GABARITO (
        ID_GABARITO  INTEGER NOT NULL,
        DESCRICAO    VARCHAR(255),
        ID_CONCURSO  INTEGER,
        ID_ETAPA     INTEGER,
        ID_PROVA     INTEGER,
        GABARITO     VARCHAR(255),
        DATA         DATE,
        HORA         TIME
    );

    CREATE TABLE CONCURSO_PROVA (
        ID_CONCURSO_PROVA  INTEGER NOT NULL,
        ID_CONCURSO        INTEGER,
        PROVA              VARCHAR(255),
        TIPO               VARCHAR(50),
        ASSOCIA_LINGUA     VARCHAR(3),
        PESO               DOUBLE PRECISION,
        QUESTAO            VARCHAR(3),
        INICIAL            VARCHAR(3),
        FINAL              VARCHAR(3),
        NIVEL              VARCHAR(50)
    );

    CREATE TABLE CONCURSO_SETOR (
        ID_SETOR               INTEGER NOT NULL,
        ID_CONCURSO            INTEGER,
        CODIGO                 VARCHAR(50),
        DESCRICAO              VARCHAR(255),
        ENDERECO               VARCHAR(255),
        NUMERO                 VARCHAR(20),
        BAIRRO                 VARCHAR(255),
        COMPLEMENTO            VARCHAR(255),
        CIDADE                 VARCHAR(255),
        UF                     VARCHAR(2),
        CEP                    VARCHAR(10),
        FONE1                  VARCHAR(20),
        FONE2                  VARCHAR(20),
        FAX                    VARCHAR(20),
        DIRETOR                VARCHAR(255),
        QUANT_SALA             INTEGER,
        ID_GRUPO_DISTRIBUICAO  INTEGER
    );

    CREATE TABLE CONCURSO_SETOR_SALAS (
        ID_SALA            INTEGER NOT NULL,
        ID_CONCURSO        INTEGER,
        ID_SETOR           INTEGER,
        SEQUENCIAL         INTEGER,
        DESCRICAO          VARCHAR(255),
        REFERENCIA         VARCHAR(255),
        LOCALIZACAO        VARCHAR(255),
        QUANT_CARTEIRA     INTEGER,
        QUANT_MESACADEIRA  INTEGER,
        QUANT_UTILIZAR     INTEGER,
        RESERVAR           VARCHAR(3),
        TIPO_RESERVA       VARCHAR(255)
    );

    CREATE TABLE CURSOS (
        ID_CURSO         INTEGER NOT NULL,
        ID_CONCURSO      INTEGER,
        CODIGO           INTEGER,
        CURSO            VARCHAR(255),
        NUMERO_VAGAS     INTEGER,
        COTA_INCLUSAO    INTEGER,
        COTA_UNIVERSAL   INTEGER,
        ID_CAMPUS        INTEGER,
        ID_AREA          INTEGER,
        COTA_UNIVERSAL2  INTEGER,
        COTA_INCLUSAO2   INTEGER,
        COD_GRADUACAO    VARCHAR(20),
        NIVEL            VARCHAR(20),
        SEQUENCIAL       INTEGER,
        TURNO            VARCHAR(10),
        OBJETIVA         VARCHAR(5),
        PRATICA          VARCHAR(5),
        TITULOS          VARCHAR(5),
        CODIGOTCE        VARCHAR(20),
        CURSOTCE         VARCHAR(60)
    );

    CREATE TABLE DEFICIENCIA (
        ID_INSC      INTEGER NOT NULL,
        ID_CONCURSO  INTEGER NOT NULL,
        ID_CPF       VARCHAR(20) NOT NULL,
        ID_CURSO     INTEGER NOT NULL,
        DEFICIENCIA  VARCHAR(100),
        NECESSIDADE  VARCHAR(100),
        STATUS       VARCHAR(3)
    );

    CREATE TABLE LISTAGEM_CANDIDATOS (
        ID_LISTAGEM_CANDIDATOS   INTEGER NOT NULL,
        ID_CONCURSO              INTEGER,
        ID_LISTAGEM              INTEGER,
        ID_INSC                  INTEGER,
        ID_CURSO                 INTEGER,
        ENTRADA                  INTEGER,
        COTA                     VARCHAR(50),
        STATUS                   VARCHAR(20),
        POSICAO                  INTEGER,
        MEDIA_GERAL              DOUBLE PRECISION,
        SITUACAO                 VARCHAR(20),
        SEQUENCIAL               INTEGER,
        POSICAO_GERAL            INTEGER,
        ENTRADA_ANT              INTEGER,
        POSICAO_ANT              INTEGER,
        SEQUENCIAL_ANT           INTEGER,
        POSICAO_GERAL_ANT        INTEGER,
        OBS                      VARCHAR(255),
        NOTAOBJETIVA             DOUBLE PRECISION,
        NOTAPRATICA              DOUBLE PRECISION,
        NOTATITULOS              DOUBLE PRECISION,
        TITLOSPOSGRADUACAO       DOUBLE PRECISION,
        ATIVIDADESPROFISSIONAIS  DOUBLE PRECISION,
        OUTRASATIVIDADES         DOUBLE PRECISION,
        ELIMINADO                INTEGER DEFAULT 0
    );

    CREATE TABLE TELEFORM_FOLHA_RESPOSTA (
        CARTAO_INSC  VARCHAR(20) NOT NULL,
        CONCURSO     VARCHAR(255),
        CURSO        VARCHAR(255),
        RECORD_STA   INTEGER,
        REMOTE_CMP   INTEGER,
        BAR_CODE     VARCHAR(20),
        NOME         VARCHAR(255),
        CIDADEPROVA  VARCHAR(255),
        SETOR        VARCHAR(10),
        ESCOLA       VARCHAR(255),
        SALA         VARCHAR(10),
        CARTEIRA     VARCHAR(10),
        PROVA        VARCHAR(2),
        CPF          VARCHAR(20),
        RG_NUMERO    VARCHAR(20)
    );
    """
    
    # Executar criação das tabelas
    for comando in sql_tabelas.split(';'):
        comando = comando.strip()
        if comando:
            try:
                cursor_novo.execute(comando)
            except Exception as e:
                print(f"Erro ao criar tabela: {e}")
                continue
    
    conn_novo.commit()


# services/concurso_service.py - Função criar_concurso corrigida

def criar_concurso(conn_base, id_concurso, descricao, tipo):
    """
    Cria um novo concurso no banco base e no sistema de arquivos
    """
    print(f"DEBUG - criar_concurso chamada com: id={id_concurso}, desc={descricao}, tipo={tipo}")
    
    if conn_base is None:
        print("DEBUG - conn_base é None!")
        return False, "Conexão com banco base não disponível"
    
    cursor = conn_base.cursor()
    
    try:
        # 1. Verificar se ID já existe
        if verificar_id_existe(conn_base, id_concurso):
            return False, f"ID_CONCURSO {id_concurso} já existe!"
        
        print("DEBUG - ID verificado, prosseguindo...")
        
        # 2. Criar nome do arquivo .FDB (sem a pasta)
        import unicodedata
        descricao_limpa = descricao.upper()
        descricao_limpa = unicodedata.normalize('NFKD', descricao_limpa)
        descricao_limpa = ''.join(c for c in descricao_limpa if not unicodedata.combining(c))
        descricao_limpa = descricao_limpa.replace(' ', '').replace('-', '').replace('_', '')
        descricao_limpa = ''.join(c for c in descricao_limpa if c.isalnum())
        
        nome_arquivo = f"{id_concurso}{descricao_limpa[:50]}.FDB"
        
        # Caminho completo para criar o arquivo (sistema de arquivos)
        pasta_concursos = get_pasta_concursos()
        caminho_completo = os.path.join(pasta_concursos, nome_arquivo)
        
        # ⭐ CAMINHO PARA GRAVAR NO BANCO - formato exato: Concursos\NOME_ARQUIVO.FDB
        caminho_banco = f"Concursos\\{nome_arquivo}"
        
        print(f"DEBUG - Nome do arquivo: {nome_arquivo}")
        print(f"DEBUG - Caminho completo: {caminho_completo}")
        print(f"DEBUG - Caminho para gravar no banco: {caminho_banco}")
        
        # 3. Criar arquivo .FDB
        try:
            conn_novo = fdb.create_database(
                host='localhost',
                database=caminho_completo,
                user='sysdba',
                password='masterkey',
                page_size=8192,
                sql_dialect=3
            )
            conn_novo.close()
            print(f"DEBUG - Banco criado com sucesso: {caminho_completo}")
        except Exception as e:
            print(f"Erro ao criar banco: {e}")
            return False, f"Erro ao criar arquivo do banco: {str(e)}"
        
        # 4. Conectar ao novo banco e criar tabelas
        try:
            conn_novo = fdb.connect(
                host='localhost',
                database=caminho_completo,
                user='sysdba',
                password='masterkey'
            )
            
            criar_estrutura_banco(conn_novo)
            
            cursor_novo = conn_novo.cursor()
            cursor_novo.execute("""
                INSERT INTO CONCURSO (ID_CONCURSO, DESCRICAO, TIPO)
                VALUES (?, ?, ?)
            """, (id_concurso, descricao, tipo))
            conn_novo.commit()
            conn_novo.close()
            print("DEBUG - Estrutura do banco criada com sucesso")
            
        except Exception as e:
            print(f"Erro ao criar tabelas: {e}")
            return False, f"Erro ao criar tabelas: {str(e)}"
        
        # 5. ⭐ GRAVAR NA TABELA SISTEMA_MODELOS com o caminho no formato correto
        from datetime import datetime
        data_atual = datetime.now().date()
        cursor.execute("""
            INSERT INTO SISTEMA_MODELOS 
            (ID_MODELO, ID_CONCURSO, DESCRICAO, TIPO, ALIAS, CAMINHO_ARQUIVO, DATA_CRIACAO, ID_USER_CRIADOR)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (id_concurso, id_concurso, descricao, tipo, descricao, caminho_banco, data_atual, 0))
        
        conn_base.commit()
        
        return True, f"Concurso criado com sucesso!\nArquivo: {caminho_banco}"
        
    except Exception as e:
        conn_base.rollback()
        print(f"Erro ao criar concurso: {e}")
        import traceback
        traceback.print_exc()
        return False, f"Erro ao criar concurso: {str(e)}"