import flet as ft
import os
import tempfile
from datetime import datetime
import re


def exportar_dados_view(page, conn, set_content, titulo_concurso):
    """
    Tela para exportar dados do concurso para arquivo .txt com INSERTs no formato Java
    """
    
    # =========================================================
    # VARIÁVEIS DE ESTADO
    # =========================================================
    status_text = ft.Text("", size=13, color=ft.Colors.GREY_400)
    
    # =========================================================
    # CAMPO DE INSCRIÇÕES - SEMPRE VISÍVEL
    # =========================================================
    input_inscricoes = ft.TextField(
        label="NÚMEROS DE INSCRIÇÃO (opcional)",
        hint_text="Exemplo: 0101001, 1810002, 0501003",
        multiline=True,
        min_lines=2,
        max_lines=4,
        width=550,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
        visible=True,
    )
    
    # Texto de ajuda abaixo do campo
    helper_text = ft.Text(
        "Digite os números de inscrição (NUM_INSC) separados por vírgula ou espaço",
        size=10,
        color=ft.Colors.GREY_500,
        italic=True,
    )
    
    # Checkboxes para selecionar tabelas
    exportar_concurso = ft.Checkbox(label="CONCURSO", value=True, fill_color=ft.Colors.BLUE_400)
    exportar_cursos = ft.Checkbox(label="CURSOS", value=True, fill_color=ft.Colors.BLUE_400)
    exportar_concurso_setor = ft.Checkbox(label="CONCURSO_SETOR", value=True, fill_color=ft.Colors.BLUE_400)
    exportar_candidato_inscricao = ft.Checkbox(label="CANDIDATO_INSCRICAO", value=True, fill_color=ft.Colors.BLUE_400)
    exportar_candidato_cartao_insc = ft.Checkbox(label="CANDIDATO_CARTAO_INSC", value=True, fill_color=ft.Colors.BLUE_400)
    
    # Checkbox para filtrar por inscrições
    filtrar_por_inscricoes = ft.Checkbox(
        label="FILTRAR POR INSCRIÇÕES ESPECÍFICAS (use o campo abaixo)", 
        value=False, 
        fill_color=ft.Colors.ORANGE_400
    )
    
    # =========================================================
    # FUNÇÕES AUXILIARES
    # =========================================================
    
    def limpar_cpf(cpf):
        """Remove pontos, traços, espaços e qualquer caractere não numérico do CPF"""
        if cpf is None:
            return None
        cpf_str = str(cpf)
        cpf_limpo = re.sub(r'[^0-9]', '', cpf_str)
        if not cpf_limpo:
            return None
        return cpf_limpo
    
    def formatar_valor_sql(valor):
        """Formata valor para SQL no formato Java"""
        if valor is None:
            return "null"
        
        if isinstance(valor, datetime):
            return f"'{valor.strftime('%Y-%m-%d %H:%M:%S')}'"
        
        if isinstance(valor, (int, float)):
            return str(valor)
        
        valor_str = str(valor)
        if valor_str.strip() == "":
            return "null"
        
        # Escapar aspas simples
        valor_escapado = valor_str.replace("'", "''")
        return f"'{valor_escapado}'"
    
    def formatar_data_sql(data):
        """Formata data para SQL"""
        if data is None:
            return "null"
        return f"'{data.strftime('%Y-%m-%d')}'"
    
    def formatar_hora_sql(hora):
        """Formata hora para SQL"""
        if hora is None:
            return "null"
        return f"'{hora.strftime('%H:%M:%S')}'"
    
    def formatar_media_geral(valor):
        """Formata MEDIA_GERAL com 4 casas decimais usando ponto"""
        if valor is None:
            return "0.0000"
        return f"{float(valor):.4f}".replace(',', '.')
    
    def parse_inscricoes(texto):
        """
        Extrai números de inscrição de um texto.
        O número de inscrição é o NUM_INSC da tabela CANDIDATO_CARTAO_INSC
        """
        if not texto or texto.strip() == "":
            return []
        
        # Separar por vírgula, espaço ou quebra de linha
        numeros = re.findall(r'\d+', texto)
        # Os números podem ter letras, mas vamos extrair apenas os dígitos
        # Retornar como string para corresponder ao NUM_INSC
        return [n for n in numeros if n]
    
    def buscar_candidato_por_num_insc(cursor, num_insc):
        """Busca o ID_INSC a partir do NUM_INSC"""
        cursor.execute("""
            SELECT ID_INSCRICAO 
            FROM CANDIDATO_CARTAO_INSC 
            WHERE NUM_INSC = ?
        """, (num_insc,))
        resultado = cursor.fetchone()
        if resultado:
            return resultado[0]
        return None
    
    def buscar_ids_insc_por_numeros(cursor, numeros_insc):
        """Busca os IDs de inscrição a partir dos números de inscrição"""
        ids_insc = []
        nao_encontrados = []
        
        for num in numeros_insc:
            id_insc = buscar_candidato_por_num_insc(cursor, num)
            if id_insc:
                ids_insc.append(id_insc)
            else:
                nao_encontrados.append(num)
        
        return ids_insc, nao_encontrados
    
    def exportar_tabela_concurso(cursor, linhas):
        """Exporta dados da tabela CONCURSO no formato Java"""
        cursor.execute("""
            SELECT ID_CONCURSO, DESCRICAO, GRUPO, NUMERO_ETAPAS, DATA_INICIO, DATA_FIM, TIPO,
                   ID_USER_CRIADOR, USER_NOME, DATA_HORARIO_PROVA, ANO_REFERENCIA
            FROM CONCURSO
        """)
        registros = cursor.fetchall()
        
        if not registros:
            linhas.append("-- Nenhum registro encontrado em CONCURSO")
            return
        
        for reg in registros:
            sql = f"""INSERT INTO concurso (ID_CONCURSO, DESCRICAO, GRUPO, NUMERO_ETAPAS, DATA_INICIO, DATA_FIM, TIPO, ID_USER_CRIADOR, USER_NOME, DATA_HORARIO_PROVA, ANO_REFERENCIA) VALUES ({reg[0]}, {formatar_valor_sql(reg[1])}, {formatar_valor_sql(reg[2])}, {reg[3] if reg[3] else 'null'}, {formatar_data_sql(reg[4])}, {formatar_data_sql(reg[5])}, {formatar_valor_sql(reg[6])}, {reg[7] if reg[7] else 'null'}, {formatar_valor_sql(reg[8])}, {formatar_valor_sql(reg[9])}, {formatar_valor_sql(reg[10])});"""
            linhas.append(sql)
    
    def exportar_tabela_cursos(cursor, linhas):
        """Exporta dados da tabela CURSOS no formato Java"""
        cursor.execute("""
            SELECT ID_CURSO, ID_CONCURSO, CODIGO, CURSO, NUMERO_VAGAS, COTA_INCLUSAO,
                   NIVEL, TURNO, OBJETIVA, PRATICA, TITULOS, CODIGOTCE
            FROM CURSOS
        """)
        registros = cursor.fetchall()
        
        if not registros:
            linhas.append("-- Nenhum registro encontrado em CURSOS")
            return
        
        for reg in registros:
            sql = f"""INSERT INTO cursos (ID_CURSO, ID_CONCURSO, CODIGO, CURSO, NUMERO_VAGAS, COTA_INCLUSAO, NIVEL, TURNO, OBJETIVA, PRATICA, TITULOS, CODIGOTCE) VALUES ({reg[0]}, {reg[1]}, {reg[2] if reg[2] else 'null'}, {formatar_valor_sql(reg[3])}, {reg[4] if reg[4] else 0}, {reg[5] if reg[5] else 0}, {formatar_valor_sql(reg[6])}, {formatar_valor_sql(reg[7])}, {formatar_valor_sql(reg[8])}, {formatar_valor_sql(reg[9])}, {formatar_valor_sql(reg[10])}, {formatar_valor_sql(reg[11])});"""
            linhas.append(sql)
    
    def exportar_tabela_concurso_setor(cursor, linhas):
        """Exporta dados da tabela CONCURSO_SETOR no formato Java"""
        cursor.execute("""
            SELECT ID_SETOR, ID_CONCURSO, CODIGO, DESCRICAO, ENDERECO, NUMERO, BAIRRO,
                   COMPLEMENTO, CIDADE, UF, CEP, FONE1, FONE2, DIRETOR, QUANT_SALA,
                   ID_GRUPO_DISTRIBUICAO
            FROM CONCURSO_SETOR
        """)
        registros = cursor.fetchall()
        
        if not registros:
            linhas.append("-- Nenhum registro encontrado em CONCURSO_SETOR")
            return
        
        for reg in registros:
            sql = f"""INSERT INTO concurso_setor (ID_SETOR, ID_CONCURSO, CODIGO, DESCRICAO, ENDERECO, NUMERO, BAIRRO, COMPLEMENTO, CIDADE, UF, CEP, FONE1, FONE2, DIRETOR, QUANT_SALA, ID_GRUPO_DISTRIBUICAO) VALUES ({reg[0]}, {reg[1]}, {formatar_valor_sql(reg[2])}, {formatar_valor_sql(reg[3])}, {formatar_valor_sql(reg[4])}, {formatar_valor_sql(reg[5])}, {formatar_valor_sql(reg[6])}, {formatar_valor_sql(reg[7])}, {formatar_valor_sql(reg[8])}, {formatar_valor_sql(reg[9])}, {formatar_valor_sql(reg[10])}, {formatar_valor_sql(reg[11])}, {formatar_valor_sql(reg[12])}, {formatar_valor_sql(reg[13])}, {reg[14] if reg[14] else 0}, {reg[15] if reg[15] else 0});"""
            linhas.append(sql)
    
    def exportar_tabela_candidato_inscricao(cursor, linhas, ids_insc_filtro=None):
        """Exporta dados da tabela CANDIDATO_INSCRICAO no formato Java (sqlVisual)"""
        
        # Construir query com filtro se necessário
        if ids_insc_filtro:
            placeholders = ','.join(['?' for _ in ids_insc_filtro])
            query = f"""
                SELECT 
                    ID_INSC, ID_CONCURSO, REQUERIMENTO, NOME, SEXO, DATANASC, RG_NUMERO, RG_ORGAO,
                    RG_UF, ENDERECO, NUMERO, COMPLEMENTO, BAIRRO, CIDADE, UF, CEP, TELEFONE, CELULAR,
                    ID_CURSO, LINGUA, DEFVISUAL, DEFAUDITIVA, DEFFISICA, SINISTRO, CIDADEPROVA,
                    ESCOLAPUBLIC, DATACAD, HORACAD, CARTAO_INSC, ID_USUARIO, LOGIN, STATUS, PACOTE,
                    MEDIA_GERAL, TREINANDO, COTA_INCLUSAO, ID_PRECADASTRO, MOTIVO_ELIMIN, ELIMINADO,
                    ID_GRUPO_DISTRIBUICAO, CPF, NOSSONUMERO, NOSSONUMEROBANCO, PONTUACAO_ESPECIAL,
                    NOME_PAI, NOME_MAE, DEFICIENCIA, NESSECIDADE, COR_RACA, EMAIL, PAGAMENTO,
                    SALA, CADEIRA, TURNO, LOCALDEPROVA
                FROM CANDIDATO_INSCRICAO
                WHERE ID_INSC IN ({placeholders})
            """
            cursor.execute(query, ids_insc_filtro)
        else:
            cursor.execute("""
                SELECT 
                    ID_INSC, ID_CONCURSO, REQUERIMENTO, NOME, SEXO, DATANASC, RG_NUMERO, RG_ORGAO,
                    RG_UF, ENDERECO, NUMERO, COMPLEMENTO, BAIRRO, CIDADE, UF, CEP, TELEFONE, CELULAR,
                    ID_CURSO, LINGUA, DEFVISUAL, DEFAUDITIVA, DEFFISICA, SINISTRO, CIDADEPROVA,
                    ESCOLAPUBLIC, DATACAD, HORACAD, CARTAO_INSC, ID_USUARIO, LOGIN, STATUS, PACOTE,
                    MEDIA_GERAL, TREINANDO, COTA_INCLUSAO, ID_PRECADASTRO, MOTIVO_ELIMIN, ELIMINADO,
                    ID_GRUPO_DISTRIBUICAO, CPF, NOSSONUMERO, NOSSONUMEROBANCO, PONTUACAO_ESPECIAL,
                    NOME_PAI, NOME_MAE, DEFICIENCIA, NESSECIDADE, COR_RACA, EMAIL, PAGAMENTO,
                    SALA, CADEIRA, TURNO, LOCALDEPROVA
                FROM CANDIDATO_INSCRICAO
            """)
        
        registros = cursor.fetchall()
        
        if not registros:
            linhas.append("-- Nenhum registro encontrado em CANDIDATO_INSCRICAO")
            return
        
        for reg in registros:
            # Extrair valores
            ID_INSC = reg[0]
            ID_CONCURSO = reg[1]
            REQUERIMENTO = reg[2] if reg[2] is not None else 0
            NOME = reg[3] if reg[3] else ""
            SEXO = reg[4] if reg[4] else ""
            DATANASC = formatar_data_sql(reg[5])
            RG_NUMERO = reg[6] if reg[6] else ""
            RG_ORGAO = reg[7] if reg[7] else ""
            RG_UF = reg[8] if reg[8] else ""
            ENDERECO = reg[9] if reg[9] else ""
            NUMERO = reg[10] if reg[10] else ""
            COMPLEMENTO = reg[11] if reg[11] else ""
            BAIRRO = reg[12] if reg[12] else ""
            CIDADE = reg[13] if reg[13] else ""
            UF = reg[14] if reg[14] else ""
            CEP = reg[15] if reg[15] else ""
            TELEFONE = reg[16] if reg[16] else ""
            CELULAR = reg[17] if reg[17] else ""
            ID_CURSO = reg[18] if reg[18] else 0
            LINGUA = reg[19] if reg[19] else ""
            DEFVISUAL = reg[20] if reg[20] else "NAO"
            DEFAUDITIVA = reg[21] if reg[21] else "NAO"
            DEFFISICA = reg[22] if reg[22] else "NAO"
            SINISTRO = reg[23] if reg[23] else "NAO"
            CIDADEPROVA = reg[24] if reg[24] else ""
            ESCOLAPUBLIC = reg[25] if reg[25] else ""
            DATACAD = formatar_data_sql(reg[26])
            HORACAD = formatar_hora_sql(reg[27])
            CARTAO_INSC = reg[28] if reg[28] else ""
            ID_USUARIO = reg[29] if reg[29] else 0
            LOGIN = reg[30] if reg[30] else ""
            STATUS = reg[31] if reg[31] else ""
            PACOTE = reg[32] if reg[32] else 0
            MEDIA_GERAL = formatar_media_geral(reg[33])
            TREINANDO = reg[34] if reg[34] else "NAO"
            COTA_INCLUSAO = reg[35] if reg[35] else "NAO"
            ID_PRECADASTRO = reg[36] if reg[36] else 0
            MOTIVO_ELIMIN = reg[37] if reg[37] else ""
            ELIMINADO = reg[38] if reg[38] else ""
            ID_GRUPO_DISTRIBUICAO = reg[39] if reg[39] else 0
            
            # CPF - limpar pontos e traços
            CPF_ORIGINAL = reg[40]
            if CPF_ORIGINAL:
                CPF_LIMPO = limpar_cpf(CPF_ORIGINAL)
                CPF = f"'{CPF_LIMPO}'" if CPF_LIMPO else "null"
            else:
                CPF = "null"
            
            NOSSONUMERO = reg[41] if reg[41] else ""
            NOSSONUMEROBANCO = reg[42] if reg[42] else ""
            PONTUACAO_ESPECIAL = reg[43] if reg[43] else 0
            NOME_PAI = reg[44] if reg[44] else ""
            NOME_MAE = reg[45] if reg[45] else ""
            DEFICIENCIA = reg[46] if reg[46] else ""
            NESSECIDADE = reg[47] if reg[47] else ""
            COR_RACA = reg[48] if reg[48] else 0
            EMAIL = reg[49] if reg[49] else ""
            PAGAMENTO = reg[50] if reg[50] else ""
            SALA = reg[51] if reg[51] else ""
            CADEIRA = reg[52] if reg[52] else ""
            TURNO = reg[53] if reg[53] else ""
            LOCALDEPROVA = reg[54] if reg[54] else 0
            
            # Montar o INSERT no formato Java (sqlVisual)
            sql = f"""INSERT INTO candidato_inscricao (ID_INSC, ID_CONCURSO, REQUERIMENTO, NOME, SEXO, DATANASC, RG_NUMERO, RG_ORGAO, RG_UF, ENDERECO, NUMERO, COMPLEMENTO, BAIRRO, CIDADE, UF, CEP, TELEFONE, CELULAR, ID_CURSO, LINGUA, DEFVISUAL, DEFAUDITIVA, DEFFISICA, SINISTRO, CIDADEPROVA, ESCOLAPUBLIC, DATACAD, HORACAD, CARTAO_INSC, ID_USUARIO, LOGIN, STATUS, PACOTE, MEDIA_GERAL, TREINANDO, COTA_INCLUSAO, ID_PRECADASTRO, MOTIVO_ELIMIN, ELIMINADO, ID_GRUPO_DISTRIBUICAO, CPF, NOSSONUMERO, NOSSONUMEROBANCO, PONTUACAO_ESPECIAL, NOME_PAI, NOME_MAE, DEFICIENCIA, NESSECIDADE, COR_RACA, EMAIL, PAGAMENTO, SALA, CADEIRA, TURNO, LOCALDEPROVA) VALUES ({ID_INSC}, {ID_CONCURSO}, {REQUERIMENTO}, '{NOME.replace("'", "''")}', '{SEXO.replace("'", "''")}', {DATANASC}, '{RG_NUMERO.replace("'", "''")}', '{RG_ORGAO.replace("'", "''")}', '{RG_UF.replace("'", "''")}', '{ENDERECO.replace("'", "''")}', '{NUMERO.replace("'", "''")}', {formatar_valor_sql(COMPLEMENTO)}, '{BAIRRO.replace("'", "''")}', '{CIDADE.replace("'", "''")}', '{UF.replace("'", "''")}', '{CEP.replace("'", "''")}', '{TELEFONE.replace("'", "''")}', '{CELULAR.replace("'", "''")}', {ID_CURSO}, '{LINGUA.replace("'", "''")}', '{DEFVISUAL.replace("'", "''")}', '{DEFAUDITIVA.replace("'", "''")}', '{DEFFISICA.replace("'", "''")}', '{SINISTRO.replace("'", "''")}', {formatar_valor_sql(CIDADEPROVA)}, {formatar_valor_sql(ESCOLAPUBLIC)}, {DATACAD}, {HORACAD}, '{CARTAO_INSC.replace("'", "''")}', {ID_USUARIO}, '{LOGIN.replace("'", "''")}', '{STATUS.replace("'", "''")}', {PACOTE}, {MEDIA_GERAL}, '{TREINANDO.replace("'", "''")}', '{COTA_INCLUSAO.replace("'", "''")}', {ID_PRECADASTRO}, {formatar_valor_sql(MOTIVO_ELIMIN)}, {formatar_valor_sql(ELIMINADO)}, {ID_GRUPO_DISTRIBUICAO}, {CPF}, '{NOSSONUMERO.replace("'", "''")}', '{NOSSONUMEROBANCO.replace("'", "''")}', {PONTUACAO_ESPECIAL}, '{NOME_PAI.replace("'", "''")}', '{NOME_MAE.replace("'", "''")}', {formatar_valor_sql(DEFICIENCIA)}, {formatar_valor_sql(NESSECIDADE)}, {COR_RACA}, '{EMAIL.replace("'", "''")}', '{PAGAMENTO.replace("'", "''")}', '{SALA.replace("'", "''")}', '{CADEIRA.replace("'", "''")}', '{TURNO.replace("'", "''")}', {LOCALDEPROVA});"""
            
            linhas.append(sql)
    
    def exportar_tabela_candidato_cartao_insc(cursor, linhas, ids_insc_filtro=None):
        """Exporta dados da tabela CANDIDATO_CARTAO_INSC no formato Java"""
        
        # Construir query com filtro se necessário
        if ids_insc_filtro:
            placeholders = ','.join(['?' for _ in ids_insc_filtro])
            query = f"""
                SELECT ID_CARTAO, ID_CONCURSO, ID_INSCRICAO, ID_SETOR, ID_SALA,
                       CIDADE, SETOR, SALA, CARTEIRA, NUM_INSC, DATA, HORA
                FROM CANDIDATO_CARTAO_INSC
                WHERE ID_INSCRICAO IN ({placeholders})
            """
            cursor.execute(query, ids_insc_filtro)
        else:
            cursor.execute("""
                SELECT ID_CARTAO, ID_CONCURSO, ID_INSCRICAO, ID_SETOR, ID_SALA,
                       CIDADE, SETOR, SALA, CARTEIRA, NUM_INSC, DATA, HORA
                FROM CANDIDATO_CARTAO_INSC
            """)
        
        registros = cursor.fetchall()
        
        if not registros:
            linhas.append("-- Nenhum registro encontrado em CANDIDATO_CARTAO_INSC")
            return
        
        for reg in registros:
            sql = f"""INSERT INTO candidato_cartao_insc (ID_CARTAO, ID_CONCURSO, ID_INSCRICAO, ID_SETOR, ID_SALA, CIDADE, SETOR, SALA, CARTEIRA, NUM_INSC, DATA, HORA) VALUES ({reg[0]}, {reg[1]}, {reg[2]}, {reg[3]}, {reg[4]}, {formatar_valor_sql(reg[5])}, {formatar_valor_sql(reg[6])}, {formatar_valor_sql(reg[7])}, {formatar_valor_sql(reg[8])}, {formatar_valor_sql(reg[9])}, {formatar_data_sql(reg[10])}, {formatar_hora_sql(reg[11])});"""
            linhas.append(sql)
    
    # =========================================================
    # FUNÇÃO PRINCIPAL DE EXPORTAÇÃO
    # =========================================================
    
    def executar_exportacao(e):
        try:
            cursor = conn.cursor()
            linhas = []
            
            # Verificar se deve filtrar por inscrições
            ids_insc_filtro = None
            numeros_nao_encontrados = []
            
            if filtrar_por_inscricoes.value:
                inscricoes_texto = input_inscricoes.value or ""
                numeros_insc = parse_inscricoes(inscricoes_texto)
                
                if not numeros_insc:
                    status_text.value = "⚠️ Digite pelo menos um número de inscrição válido!"
                    status_text.color = ft.Colors.ORANGE_400
                    page.update()
                    return
                
                # Buscar os ID_INSC correspondentes aos NUM_INSC
                ids_insc_filtro, numeros_nao_encontrados = buscar_ids_insc_por_numeros(cursor, numeros_insc)
                
                if not ids_insc_filtro:
                    status_text.value = f"⚠️ Nenhum número de inscrição encontrado! Verifique os números digitados."
                    status_text.color = ft.Colors.RED_400
                    page.update()
                    return
                
                if numeros_nao_encontrados:
                    status_text.value = f"⚠️ {len(numeros_nao_encontrados)} número(s) não encontrado(s): {', '.join(numeros_nao_encontrados[:5])}"
                    status_text.color = ft.Colors.ORANGE_400
                    page.update()
                
                status_text.value = f"🔍 Exportando {len(ids_insc_filtro)} inscrição(ões) selecionada(s)"
                status_text.color = ft.Colors.BLUE_400
                page.update()
            
            # Cabeçalho do arquivo
            data_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            linhas.append("-- ============================================================")
            linhas.append(f"-- EXPORTAÇÃO DE DADOS DO CONCURSO")
            linhas.append(f"-- Concurso: {titulo_concurso}")
            linhas.append(f"-- Data/Hora: {data_hora}")
            
            if ids_insc_filtro:
                linhas.append(f"-- FILTRO: Apenas {len(ids_insc_filtro)} inscrição(ões)")
                if numeros_nao_encontrados:
                    linhas.append(f"-- Números NÃO encontrados: {', '.join(numeros_nao_encontrados)}")
            
            linhas.append("-- ============================================================")
            linhas.append("")
            
            # Exportar tabelas selecionadas
            if exportar_concurso.value:
                linhas.append("-- ============================================================")
                linhas.append("-- TABELA: CONCURSO")
                linhas.append("-- ============================================================")
                exportar_tabela_concurso(cursor, linhas)
                linhas.append("")
            
            if exportar_cursos.value:
                linhas.append("-- ============================================================")
                linhas.append("-- TABELA: CURSOS")
                linhas.append("-- ============================================================")
                exportar_tabela_cursos(cursor, linhas)
                linhas.append("")
            
            if exportar_concurso_setor.value:
                linhas.append("-- ============================================================")
                linhas.append("-- TABELA: CONCURSO_SETOR")
                linhas.append("-- ============================================================")
                exportar_tabela_concurso_setor(cursor, linhas)
                linhas.append("")
            
            if exportar_candidato_inscricao.value:
                linhas.append("-- ============================================================")
                linhas.append("-- TABELA: CANDIDATO_INSCRICAO")
                linhas.append("-- ============================================================")
                exportar_tabela_candidato_inscricao(cursor, linhas, ids_insc_filtro)
                linhas.append("")
            
            if exportar_candidato_cartao_insc.value:
                linhas.append("-- ============================================================")
                linhas.append("-- TABELA: CANDIDATO_CARTAO_INSC")
                linhas.append("-- ============================================================")
                exportar_tabela_candidato_cartao_insc(cursor, linhas, ids_insc_filtro)
                linhas.append("")
            
            # Criar arquivo temporário
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.txt', delete=False) as f:
                f.write('\n'.join(linhas))
                caminho_temp = f.name
            
            # Abrir o arquivo no bloco de notas
            os.startfile(caminho_temp)
            
            if numeros_nao_encontrados:
                status_text.value = f"✅ Arquivo gerado! {len(ids_insc_filtro)} encontrados, {len(numeros_nao_encontrados)} não encontrados."
                status_text.color = ft.Colors.ORANGE_400
            else:
                status_text.value = f"✅ Arquivo gerado com sucesso! {len(linhas)} linhas exportadas."
                status_text.color = ft.Colors.GREEN_400
            
        except Exception as ex:
            print(f"Erro na exportação: {ex}")
            import traceback
            traceback.print_exc()
            status_text.value = f"❌ Erro ao exportar: {str(ex)[:100]}"
            status_text.color = ft.Colors.RED_400
        
        page.update()
    
    # =========================================================
    # INTERFACE
    # =========================================================
    
    titulo_tela = ft.Text("EXPORTAÇÃO DE DADOS", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Card de seleção de tabelas
    tabelas_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.TABLE_CHART, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("TABELAS PARA EXPORTAR", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                      spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                
                # Tabelas
                ft.Row([
                    ft.Column([exportar_concurso, exportar_cursos, exportar_concurso_setor], spacing=10),
                    ft.Column([exportar_candidato_inscricao, exportar_candidato_cartao_insc], spacing=10),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=30, wrap=True),
                
                ft.Divider(color=ft.Colors.GREY_800),
                
                # Filtros
                ft.Row([
                    ft.Icon(ft.Icons.FILTER_LIST, size=18, color=ft.Colors.ORANGE_400),
                    ft.Text("FILTROS", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE_400),
                ], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                
                ft.Row([
                    filtrar_por_inscricoes,
                ], alignment=ft.MainAxisAlignment.CENTER),
                
                # CAMPO DE INSCRIÇÕES - SEMPRE VISÍVEL
                ft.Container(
                    content=input_inscricoes,
                    padding=ft.Padding(0, 10, 0, 10),
                ),
                
                # Texto de ajuda
                ft.Row([
                    ft.Icon(ft.Icons.INFO, size=14, color=ft.Colors.GREY_500),
                    helper_text,
                ], spacing=5, alignment=ft.MainAxisAlignment.CENTER),
                
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=650,
        ),
    )
    
    # Card de informações
    info_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("INFORMAÇÕES", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                      spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(
                    "📋 Este recurso gera um arquivo .txt com comandos INSERT\n"
                    "no formato compatível para importação na consulta dos locais de prova.\n\n"
                    "📄 O arquivo será aberto automaticamente no Bloco de Notas.\n"
                    "💡 Os dados podem ser copiados e importados em outro banco.\n\n"
                    "🔍 Marque 'FILTRAR POR INSCRIÇÕES ESPECÍFICAS' para exportar\n"
                    "apenas os candidatos com os números de inscrição informados.\n\n",
                    size=12,
                    color=ft.Colors.GREY_400,
                    text_align=ft.TextAlign.CENTER,
                ),
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=650,
        ),
    )
    
    btn_exportar = ft.FilledButton(
        "GERAR E ABRIR ARQUIVO",
        icon=ft.Icons.DOWNLOAD,
        bgcolor=ft.Colors.GREEN_400,
        color=ft.Colors.WHITE,
        on_click=executar_exportacao,
        width=280,
        height=45,
    )
    
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.UPLOAD_FILE, size=40, color=ft.Colors.GREEN_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=30),
            
            tabelas_card,
            ft.Container(height=20),
            info_card,
            ft.Container(height=30),
            btn_exportar,
            ft.Container(height=10),
            ft.Container(content=status_text, padding=10),
            ft.Container(height=20),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    
    return ft.Container(
        content=conteudo_principal,
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )