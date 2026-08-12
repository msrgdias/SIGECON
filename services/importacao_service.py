# services/importacao_service.py
import fdb
import os
import re
import tempfile
import subprocess
from datetime import datetime, date, time


def normalizar_texto(texto):
    """Normaliza texto para maiúsculo sem acentos"""
    if not texto:
        return ""
    import unicodedata
    texto = unicodedata.normalize('NFKD', texto.upper())
    texto = ''.join(c for c in texto if not unicodedata.combining(c))
    return texto.strip()


def validar_cpf(cpf):
    """Valida se o CPF tem 11 dígitos"""
    cpf_limpo = re.sub(r'\D', '', str(cpf))
    return len(cpf_limpo) == 11


def formatar_cpf_banco(cpf):
    """Formata CPF para gravar no banco (apenas números)"""
    return re.sub(r'\D', '', str(cpf))


def limpar_espacos_duplicados(texto):
    """Remove espaços duplicados e espaços no início/fim"""
    if not texto:
        return texto
    return re.sub(r'\s+', ' ', texto).strip()


def splitCSV(linha):
    """
    Divide uma linha CSV respeitando aspas
    """
    valores = []
    atual = ""
    dentro_aspas = False
    tipo_aspas = None
    
    i = 0
    while i < len(linha):
        char = linha[i]
        
        if char == "'" and not dentro_aspas:
            dentro_aspas = True
            tipo_aspas = 'simples'
            i += 1
            continue
        
        if char == '"' and not dentro_aspas:
            dentro_aspas = True
            tipo_aspas = 'dupla'
            i += 1
            continue
        
        if dentro_aspas:
            if tipo_aspas == 'simples' and char == "'":
                dentro_aspas = False
                tipo_aspas = None
                i += 1
                valores.append(atual.strip())
                atual = ""
                if i < len(linha) and linha[i] == ',':
                    i += 1
                continue
            elif tipo_aspas == 'dupla' and char == '"':
                if i + 1 < len(linha) and linha[i + 1] == '"':
                    atual += '"'
                    i += 2
                    continue
                dentro_aspas = False
                tipo_aspas = None
                i += 1
                valores.append(atual.strip())
                atual = ""
                if i < len(linha) and linha[i] == ',':
                    i += 1
                continue
            else:
                atual += char
                i += 1
                continue
        
        if char == ',' and not dentro_aspas:
            valores.append(atual.strip())
            atual = ""
            i += 1
            continue
        
        if char == ' ' and not atual and i + 1 < len(linha):
            i += 1
            continue
        
        atual += char
        i += 1
    
    if atual:
        valores.append(atual.strip())
    
    return valores


def limpar_valor(valor):
    """Remove aspas, espaços duplicados e espaços extras de um valor"""
    if valor is None:
        return None
    valor = str(valor).strip()
    if not valor or valor.upper() == 'NULL':
        return None
    if (valor.startswith("'") and valor.endswith("'")) or (valor.startswith('"') and valor.endswith('"')):
        valor = valor[1:-1]
    valor = limpar_espacos_duplicados(valor)
    return valor if valor else None


def gerar_relatorio_importacao(detalhes, nome_arquivo, id_concurso, sql_insert):
    """Gera um arquivo de log com o relatório detalhado"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    nome_log = f"relatorio_importacao_{timestamp}.txt"
    caminho_log = os.path.join(tempfile.gettempdir(), nome_log)
    
    with open(caminho_log, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("RELATÓRIO DE IMPORTAÇÃO - CANDIDATOS\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Arquivo: {nome_arquivo}\n")
        f.write(f"ID do Concurso: {id_concurso}\n")
        f.write(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
        f.write("\n" + "-" * 80 + "\n")
        f.write(f"Total de linhas no arquivo: {detalhes['total_linhas']}\n")
        f.write(f"✅ Registros inseridos: {detalhes['inseridos']}\n")
        f.write(f"❌ Linhas com erro: {len(detalhes['erros'])}\n")
        f.write(f"📊 Diferença: {detalhes['total_linhas'] - detalhes['inseridos'] - len(detalhes['erros'])}\n")
        f.write("\n" + "=" * 80 + "\n\n")
        
        if sql_insert:
            f.write("=" * 80 + "\n")
            f.write("📝 SQL DO INSERT UTILIZADO\n")
            f.write("=" * 80 + "\n\n")
            f.write(sql_insert)
            f.write("\n\n" + "=" * 80 + "\n\n")
        
        if detalhes['erros']:
            f.write("=" * 80 + "\n")
            f.write("❌ DETALHES DOS ERROS\n")
            f.write("=" * 80 + "\n\n")
            
            for i, erro in enumerate(detalhes['erros'], 1):
                f.write(f"ERRO #{i}\n")
                f.write("-" * 60 + "\n")
                f.write(f"Linha: {erro.get('linha', 'N/A')}\n")
                f.write(f"ID_INSC: {erro.get('id_insc', 'N/A')}\n")
                f.write(f"NOME: {erro.get('nome', 'N/A')}\n")
                f.write(f"CPF: {erro.get('cpf', 'N/A')}\n")
                f.write(f"Motivo: {erro.get('motivo', 'Desconhecido')}\n")
                if erro.get('linha_original'):
                    f.write(f"Original: {erro.get('linha_original')[:300]}...\n")
                f.write("\n")
        
        f.write("=" * 80 + "\n")
        f.write(f"Relatório gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
        f.write("=" * 80 + "\n")
    
    return caminho_log


def abrir_arquivo(caminho):
    """Abre o arquivo no sistema operacional"""
    try:
        if os.name == 'nt':
            os.startfile(caminho)
        elif os.name == 'posix':
            subprocess.run(['xdg-open', caminho])
    except Exception as e:
        print(f"⚠️ Não foi possível abrir o arquivo: {e}")


def processar_arquivo_cargos(conn, caminho_arquivo, id_concurso, callback_progresso=None):
    """Processa arquivo de cargos"""
    cursor = conn.cursor()
    
    if not os.path.exists(caminho_arquivo):
        return False, f"Arquivo não encontrado: {caminho_arquivo}", 0
    
    try:
        with open(caminho_arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        linhas = conteudo.split('\n')
        
        total_processados = 0
        total_erros = 0
        erros_detalhados = []
        
        cursor.execute("SELECT COALESCE(MAX(ID_CURSO), 0) + 1 FROM CURSOS")
        resultado = cursor.fetchone()
        next_id_curso = resultado[0] if resultado else 1
        
        for num_linha, linha in enumerate(linhas, 1):
            linha = linha.strip()
            
            if not linha:
                continue
                
            if not linha.startswith("("):
                continue
            
            if linha.endswith(";"):
                linha = linha[:-1]
            
            linha = linha[1:-1]
            valores = splitCSV(linha)
            
            while len(valores) < 10:
                valores.append(None)
            
            try:
                v0 = limpar_valor(valores[0])
                id_curso_java = int(v0) if v0 else None
                
                v1 = limpar_valor(valores[1])
                id_concurso_java = int(v1) if v1 else int(id_concurso)
                
                v2 = limpar_valor(valores[2])
                codigo = int(v2) if v2 else 0
                
                v3 = limpar_valor(valores[3])
                curso = v3 if v3 else None
                
                v4 = limpar_valor(valores[4])
                num_vagas = int(v4) if v4 else 0

                v5 = limpar_valor(valores[5])
                cota_inclusao = int(v5) if v5 else 0
                
                v6 = limpar_valor(valores[6])
                nivel = v6 if v6 else None
                
                v7 = limpar_valor(valores[7])
                objetiva = v7 if v7 else None
                
                v8 = limpar_valor(valores[8])
                pratica = v8 if v8 else None
                
                v9 = limpar_valor(valores[9])
                titulos = v9 if v9 else None
                
                if not curso:
                    total_erros += 1
                    continue
                
                curso = limpar_espacos_duplicados(curso)
                
                cursor.execute("""
                    SELECT ID_CURSO FROM CURSOS 
                    WHERE ID_CONCURSO = ? AND CURSO = ?
                """, (int(id_concurso), curso))
                existente = cursor.fetchone()
                
                if existente:
                    cursor.execute("""
                        UPDATE CURSOS 
                        SET CODIGO = ?, NUMERO_VAGAS = ?, COTA_INCLUSAO = ?, NIVEL = ?,
                            OBJETIVA = ?, PRATICA = ?, TITULOS = ?
                        WHERE ID_CURSO = ?
                    """, (codigo, num_vagas, cota_inclusao, nivel, objetiva, pratica, titulos, existente[0]))
                else:
                    id_curso_final = id_curso_java if id_curso_java else next_id_curso
                    cursor.execute("""
                        INSERT INTO CURSOS 
                        (ID_CURSO, ID_CONCURSO, CODIGO, CURSO, NUMERO_VAGAS, NIVEL, COTA_INCLUSAO,
                         OBJETIVA, PRATICA, TITULOS)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (id_curso_final, int(id_concurso), codigo, curso, num_vagas, nivel, cota_inclusao,
                          objetiva, pratica, titulos))
                    next_id_curso = max(next_id_curso, id_curso_final + 1)
                
                total_processados += 1
                
                if callback_progresso and total_processados % 10 == 0:
                    callback_progresso((total_processados / len(linhas)) * 100, f"Processando cargos: {total_processados}")
                
            except Exception as e:
                erros_detalhados.append({
                    'linha': num_linha,
                    'tipo': 'ERRO_PROCESSAMENTO',
                    'mensagem': str(e),
                })
                total_erros += 1
        
        conn.commit()
        
        mensagem = f"Processados: {total_processados} cargos | Erros: {total_erros}"
        
        if erros_detalhados:
            caminho_log = gerar_relatorio_importacao(erros_detalhados, caminho_arquivo, id_concurso)
            print(f"\n📄 Relatório de erros detalhado salvo em: {caminho_log}")
            abrir_arquivo(caminho_log)
        
        return True, mensagem, total_processados
        
    except Exception as e:
        conn.rollback()
        return False, f"Erro ao processar arquivo: {str(e)}", 0


def processar_arquivo_candidatos(conn, caminho_arquivo, id_concurso, callback_progresso=None):
    """
    Processa arquivo de candidatos - COM DIAGNÓSTICO DETALHADO
    """
    cursor = conn.cursor()
    
    if not os.path.exists(caminho_arquivo):
        return False, f"Arquivo não encontrado: {caminho_arquivo}", 0
    
    try:
        with open(caminho_arquivo, 'r', encoding='utf-8') as f:
            linhas = f.readlines()
        
        total_inseridos = 0
        total_erros = 0
        erros_detalhados = []
        
        # =========================================================
        # PRIMEIRA PASSADA: DIAGNÓSTICO DETALHADO
        # =========================================================
        print("\n" + "="*70)
        print("🔍 DIAGNÓSTICO PRELIMINAR")
        print("="*70)
        
        total_linhas_arquivo = 0
        total_linhas_validas = 0
        linhas_com_problema = []
        
        for num_linha, linha in enumerate(linhas, 1):
            linha = linha.strip()
            if not linha:
                continue
            if not linha.startswith("("):
                continue
            
            total_linhas_arquivo += 1
            
            # Verificar estrutura básica
            linha_tmp = linha
            if linha_tmp.endswith(";"):
                linha_tmp = linha_tmp[:-1]
            
            try:
                # Contar campos
                linha_tmp = linha_tmp[1:-1]
                valores = splitCSV(linha_tmp)
                
                if len(valores) != 61:
                    linhas_com_problema.append({
                        'linha': num_linha,
                        'motivo': f'Campos incorretos: {len(valores)} (esperado 61)',
                        'original': linha[:200]
                    })
                else:
                    total_linhas_validas += 1
                    
                    # Verificar CPF
                    if len(valores) > 40:
                        cpf = valores[40]
                        if cpf:
                            cpf_clean = re.sub(r'\D', '', str(cpf))
                            if len(cpf_clean) != 11:
                                linhas_com_problema.append({
                                    'linha': num_linha,
                                    'motivo': f'CPF inválido: {cpf}',
                                    'original': linha[:200]
                                })
                    
                    # Verificar ID_CURSO
                    if len(valores) > 18:
                        id_curso = valores[18]
                        if id_curso:
                            try:
                                int(id_curso)
                            except:
                                linhas_com_problema.append({
                                    'linha': num_linha,
                                    'motivo': f'ID_CURSO inválido: {id_curso}',
                                    'original': linha[:200]
                                })
            except Exception as e:
                linhas_com_problema.append({
                    'linha': num_linha,
                    'motivo': f'Erro ao processar: {str(e)[:50]}',
                    'original': linha[:200]
                })
        
        print(f"\n📊 DIAGNÓSTICO:")
        print(f"   Total de linhas no arquivo: {total_linhas_arquivo}")
        print(f"   Linhas com 61 campos: {total_linhas_validas}")
        print(f"   Linhas com problemas detectados: {len(linhas_com_problema)}")
        
        if linhas_com_problema:
            print(f"\n⚠️ PROBLEMAS DETECTADOS (PRIMEIROS 5):")
            for prob in linhas_com_problema[:5]:
                print(f"   Linha {prob['linha']}: {prob['motivo']}")
                print(f"      {prob['original'][:100]}...")
        
        # =========================================================
        # BUSCAR CURSOS
        # =========================================================
        cursor.execute("SELECT ID_CURSO, CURSO FROM CURSOS WHERE ID_CONCURSO = ?", (id_concurso,))
        cursos = cursor.fetchall()
        
        if not cursos:
            return False, "Nenhum curso cadastrado. Importe os cargos primeiro.", 0
        
        print(f"\n📚 Cursos disponíveis para o concurso {id_concurso}:")
        for curso_id, curso_nome in cursos:
            print(f"   - {curso_nome} (ID: {curso_id})")
        
        # =========================================================
        # DEFINIR O SQL
        # =========================================================
        colunas_arquivo = [
            'ID_INSC', 'ID_CONCURSO', 'REQUERIMENTO', 'NOME', 'SEXO', 'DATANASC',
            'RG_NUMERO', 'RG_ORGAO', 'RG_UF', 'ENDERECO', 'NUMERO', 'COMPLEMENTO',
            'BAIRRO', 'CIDADE', 'UF', 'CEP', 'TELEFONE', 'CELULAR', 'ID_CURSO',
            'LINGUA', 'DEFVISUAL', 'DEFAUDITIVA', 'DEFFISICA', 'SINISTRO',
            'CIDADEPROVA', 'ESCOLAPUBLIC', 'DATACAD', 'HORACAD', 'ID_USUARIO',
            'LOGIN', 'STATUS', 'PACOTE', 'CARTAO_INSC', 'MEDIA_GERAL', 'TREINANDO',
            'COTA_INCLUSAO', 'ID_PRECADASTRO', 'MOTIVO_ELIMIN', 'ELIMINADO',
            'ID_GRUPO_DISTRIBUICAO', 'CPF', 'NOSSONUMERO', 'NOSSONUMEROBANCO',
            'PONTUACAO_ESPECIAL', 'NOME_PAI', 'NOME_MAE', 'DEFICIENCIA',
            'NESSECIDADE', 'COR_RACA', 'EMAIL', 'PAGAMENTO', 'FOTO', 'QRCODEPATH',
            'EMV', 'LINHADIGITAVEL', 'VALORORIGINALPAGAMENTO',
            'VALORLIQUIDORECEBEDOR', 'VALORTARIFARECEBEDOR', 'TIMESTAMPPAGAMENTO',
            'PROVA_TITULO', 'PROVA_PRATICA'
        ]
        
        colunas_str = ', '.join(colunas_arquivo)
        placeholders = ', '.join(['?'] * len(colunas_arquivo))
        sql_insert = f"INSERT INTO CANDIDATO_INSCRICAO ({colunas_str}) VALUES ({placeholders})"
        
        print(f"\n📝 SQL INSERT gerado com {len(colunas_arquivo)} colunas")
        print("="*70 + "\n")
        
        # =========================================================
        # SEGUNDA PASSADA: INSERIR REGISTROS
        # =========================================================
        print("📄 PROCESSANDO ARQUIVO...")
        print("-" * 50)
        
        # Contador para progresso
        linhas_validas_contadas = 0
        
        for num_linha, linha in enumerate(linhas, 1):
            linha = linha.strip()
            
            if not linha:
                continue
            
            if not linha.startswith("("):
                continue
            
            linha_original = linha
            linhas_validas_contadas += 1
            
            # Remover ponto e vírgula
            if linha.endswith(";"):
                linha = linha[:-1]
            
            # Remover parênteses
            try:
                linha = linha[1:-1]
            except:
                erros_detalhados.append({
                    'linha': num_linha,
                    'id_insc': 'N/A',
                    'nome': 'N/A',
                    'cpf': 'N/A',
                    'motivo': 'Formato inválido - não foi possível remover parênteses',
                    'linha_original': linha_original[:300]
                })
                total_erros += 1
                continue
            
            valores = splitCSV(linha)
            
            # Se não tiver 61 campos, completar com None
            while len(valores) < 61:
                valores.append(None)
            
            if len(valores) > 61:
                valores = valores[:61]
            
            try:
                # Limpar valores
                valores_limpos = []
                for v in valores:
                    if v is None:
                        valores_limpos.append(None)
                        continue
                    v = v.strip()
                    if not v or v.upper() == 'NULL':
                        valores_limpos.append(None)
                        continue
                    if (v.startswith("'") and v.endswith("'")) or (v.startswith('"') and v.endswith('"')):
                        v = v[1:-1]
                    v = limpar_espacos_duplicados(v)
                    valores_limpos.append(v if v else None)
                
                # Extrair campos para diagnóstico
                id_insc = valores_limpos[0] if len(valores_limpos) > 0 else None
                nome = valores_limpos[3] if len(valores_limpos) > 3 else None
                cpf = valores_limpos[40] if len(valores_limpos) > 40 else None
                
                # =========================================================
                # EXTRAIR TODOS OS 61 CAMPOS
                # =========================================================
                def get_valor(idx, default=None):
                    try:
                        return valores_limpos[idx] if idx < len(valores_limpos) else default
                    except:
                        return default
                
                # ID_INSC
                try:
                    id_insc_int = int(id_insc) if id_insc else None
                    if id_insc_int is None:
                        id_insc_int = num_linha + 1000000
                except (ValueError, TypeError):
                    id_insc_int = num_linha + 1000000
                
                # ID_CONCURSO
                id_concurso_val = int(id_concurso)
                
                # REQUERIMENTO
                try:
                    requerimento = int(get_valor(2)) if get_valor(2) else 0
                except (ValueError, TypeError):
                    requerimento = 0
                
                # NOME
                nome_clean = get_valor(3)
                if nome_clean:
                    nome_clean = limpar_espacos_duplicados(nome_clean)
                    if len(nome_clean) > 100:
                        nome_clean = nome_clean[:100]
                
                # SEXO
                sexo = get_valor(4)
                if sexo and len(sexo) > 10:
                    sexo = sexo[:10]
                
                # DATANASC
                data_nasc = get_valor(5)
                if data_nasc:
                    if '/' in data_nasc:
                        partes = data_nasc.split('/')
                        if len(partes) == 3:
                            data_nasc = f"{partes[2]}-{partes[1]}-{partes[0]}"
                
                # RG_NUMERO
                rg_numero = get_valor(6)
                if rg_numero and len(rg_numero) > 20:
                    rg_numero = rg_numero[:20]
                
                # RG_ORGAO
                rg_orgao = get_valor(7)
                if rg_orgao and len(rg_orgao) > 20:
                    rg_orgao = rg_orgao[:20]
                
                # RG_UF
                rg_uf = get_valor(8)
                if rg_uf and len(rg_uf) > 10:
                    rg_uf = rg_uf[:10]
                
                # ENDERECO
                endereco = get_valor(9)
                if endereco and len(endereco) > 100:
                    endereco = endereco[:100]
                
                # NUMERO
                numero = get_valor(10)
                if numero and len(numero) > 10:
                    numero = numero[:10]
                
                # COMPLEMENTO
                complemento = get_valor(11)
                if complemento and len(complemento) > 200:
                    complemento = complemento[:200]
                
                # BAIRRO
                bairro = get_valor(12)
                if bairro and len(bairro) > 50:
                    bairro = bairro[:50]
                
                # CIDADE
                cidade = get_valor(13)
                if cidade and len(cidade) > 50:
                    cidade = cidade[:50]
                
                # UF
                uf = get_valor(14)
                if uf and len(uf) > 2:
                    uf = uf[:2]
                
                # CEP
                cep = get_valor(15)
                if cep and len(cep) > 15:
                    cep = cep[:15]
                
                # TELEFONE
                telefone = get_valor(16)
                if telefone and len(telefone) > 15:
                    telefone = telefone[:15]
                
                # CELULAR
                celular = get_valor(17)
                if celular and len(celular) > 15:
                    celular = celular[:15]
                
                # ID_CURSO
                id_curso = get_valor(18)
                if id_curso:
                    try:
                        id_curso = int(id_curso)
                        cursos_ids = [c[0] for c in cursos]
                        if id_curso not in cursos_ids:
                            id_curso = cursos[0][0]
                    except (ValueError, TypeError):
                        id_curso = cursos[0][0]
                else:
                    id_curso = cursos[0][0]
                
                # LINGUA
                lingua = get_valor(19)
                if lingua and len(lingua) > 20:
                    lingua = lingua[:20]
                
                # DEFVISUAL
                defvisual = get_valor(20)
                if defvisual and len(defvisual) > 3:
                    defvisual = defvisual[:3]
                
                # DEFAUDITIVA
                defauditiva = get_valor(21)
                if defauditiva and len(defauditiva) > 3:
                    defauditiva = defauditiva[:3]
                
                # DEFFISICA
                deffisica = get_valor(22)
                if deffisica and len(deffisica) > 3:
                    deffisica = deffisica[:3]
                
                # SINISTRO
                sinistro = get_valor(23)
                if sinistro and len(sinistro) > 3:
                    sinistro = sinistro[:3]
                
                # CIDADEPROVA
                cidadeprova = get_valor(24)
                if cidadeprova and len(cidadeprova) > 150:
                    cidadeprova = cidadeprova[:150]
                
                # ESCOLAPUBLIC
                escolapublic = get_valor(25)
                if escolapublic and len(escolapublic) > 3:
                    escolapublic = escolapublic[:3]
                
                # DATACAD
                datacad = get_valor(26)
                if datacad:
                    if '/' in datacad:
                        partes = datacad.split('/')
                        if len(partes) == 3:
                            datacad = f"{partes[2]}-{partes[1]}-{partes[0]}"
                
                # HORACAD
                horacad = get_valor(27)
                if horacad and len(horacad) > 8:
                    horacad = horacad[:8]
                
                # ID_USUARIO
                try:
                    id_usuario = int(get_valor(28)) if get_valor(28) else 0
                except (ValueError, TypeError):
                    id_usuario = 0
                
                # LOGIN
                login = get_valor(29)
                if login and len(login) > 30:
                    login = login[:30]
                
                # STATUS
                status = get_valor(30)
                if status and len(status) > 20:
                    status = status[:20]
                
                # PACOTE
                try:
                    pacote = int(get_valor(31)) if get_valor(31) else 0
                except (ValueError, TypeError):
                    pacote = 0
                
                # CARTAO_INSC
                cartao_insc = get_valor(32)
                if cartao_insc and len(cartao_insc) > 20:
                    cartao_insc = cartao_insc[:20]
                
                # MEDIA_GERAL
                try:
                    media_geral = float(get_valor(33)) if get_valor(33) else 0.0
                except (ValueError, TypeError):
                    media_geral = 0.0
                
                # TREINANDO
                treinando = get_valor(34)
                if treinando and len(treinando) > 50:
                    treinando = treinando[:50]
                
                # COTA_INCLUSAO
                cota_inclusao = get_valor(35)
                if cota_inclusao and len(cota_inclusao) > 3:
                    cota_inclusao = cota_inclusao[:3]
                
                # ID_PRECADASTRO
                try:
                    id_precadastro = int(get_valor(36)) if get_valor(36) else 0
                except (ValueError, TypeError):
                    id_precadastro = 0
                
                # MOTIVO_ELIMIN
                motivo_elimin = get_valor(37)
                if motivo_elimin and len(motivo_elimin) > 100:
                    motivo_elimin = motivo_elimin[:100]
                
                # ELIMINADO
                eliminado = get_valor(38)
                if eliminado and len(eliminado) > 3:
                    eliminado = eliminado[:3]
                
                # ID_GRUPO_DISTRIBUICAO
                try:
                    id_grupo_distribuicao = int(get_valor(39)) if get_valor(39) else 0
                except (ValueError, TypeError):
                    id_grupo_distribuicao = 0
                
                # CPF
                cpf_clean = get_valor(40)
                if cpf_clean:
                    cpf_clean = re.sub(r'\D', '', str(cpf_clean))
                    if not cpf_clean:
                        cpf_clean = None
                
                # NOSSONUMERO
                nossnumero = get_valor(41)
                if nossnumero and len(nossnumero) > 20:
                    nossnumero = nossnumero[:20]
                
                # NOSSONUMEROBANCO
                nossnumerobanco = get_valor(42)
                if nossnumerobanco and len(nossnumerobanco) > 20:
                    nossnumerobanco = nossnumerobanco[:20]
                
                # PONTUACAO_ESPECIAL
                try:
                    pontuacao_especial = int(get_valor(43)) if get_valor(43) else 0
                except (ValueError, TypeError):
                    pontuacao_especial = 0
                
                # NOME_PAI
                nome_pai = get_valor(44)
                if nome_pai and len(nome_pai) > 255:
                    nome_pai = nome_pai[:255]
                
                # NOME_MAE
                nome_mae = get_valor(45)
                if nome_mae and len(nome_mae) > 255:
                    nome_mae = nome_mae[:255]
                
                # DEFICIENCIA
                deficiencia = get_valor(46)
                if deficiencia and len(deficiencia) > 255:
                    deficiencia = deficiencia[:255]
                
                # NESSECIDADE
                necessidade = get_valor(47)
                if necessidade and len(necessidade) > 255:
                    necessidade = necessidade[:255]
                
                # COR_RACA
                try:
                    cor_raca = int(get_valor(48)) if get_valor(48) else 0
                except (ValueError, TypeError):
                    cor_raca = 0
                
                # EMAIL
                email = get_valor(49)
                if email and len(email) > 150:
                    email = email[:150]
                
                # PAGAMENTO
                pagamento = get_valor(50)
                if pagamento and len(pagamento) > 2:
                    pagamento = pagamento[:2]
                
                # FOTO
                foto = get_valor(51)
                if foto and len(foto) > 255:
                    foto = foto[:255]
                
                # QRCODEPATH
                qrcodepath = get_valor(52)
                if qrcodepath and len(qrcodepath) > 50:
                    qrcodepath = qrcodepath[:50]
                
                # EMV
                emv = get_valor(53)
                if emv and len(emv) > 255:
                    emv = emv[:255]
                
                # LINHADIGITAVEL
                linha_digitavel = get_valor(54)
                if linha_digitavel and len(linha_digitavel) > 50:
                    linha_digitavel = linha_digitavel[:50]
                
                # VALORORIGINALPAGAMENTO
                try:
                    valor_original_pagamento = float(get_valor(55)) if get_valor(55) else None
                except (ValueError, TypeError):
                    valor_original_pagamento = None
                
                # VALORLIQUIDORECEBEDOR
                try:
                    valor_liquido_recebedor = float(get_valor(56)) if get_valor(56) else None
                except (ValueError, TypeError):
                    valor_liquido_recebedor = None
                
                # VALORTARIFARECEBEDOR
                try:
                    valor_tarifa_recebedor = float(get_valor(57)) if get_valor(57) else None
                except (ValueError, TypeError):
                    valor_tarifa_recebedor = None
                
                # TIMESTAMPPAGAMENTO
                timestamp_pagamento = get_valor(58)
                if timestamp_pagamento:
                    if '.' in timestamp_pagamento:
                        timestamp_pagamento = timestamp_pagamento[:timestamp_pagamento.index('.')]
                    timestamp_pagamento = timestamp_pagamento.replace('T', ' ')
                    if len(timestamp_pagamento) > 19:
                        timestamp_pagamento = timestamp_pagamento[:19]
                
                # PROVA_TITULO
                prova_titulo = get_valor(59)
                if prova_titulo and len(prova_titulo) > 3:
                    prova_titulo = prova_titulo[:3]
                elif not prova_titulo:
                    prova_titulo = 'F'
                
                # PROVA_PRATICA
                prova_pratica = get_valor(60)
                if prova_pratica and len(prova_pratica) > 3:
                    prova_pratica = prova_pratica[:3]
                elif not prova_pratica:
                    prova_pratica = 'F'
                
                # =========================================================
                # MONTAR PARÂMETROS PARA O INSERT
                # =========================================================
                params_insert = [
                    id_insc_int, id_concurso_val, requerimento, nome_clean, sexo, data_nasc,
                    rg_numero, rg_orgao, rg_uf, endereco, numero, complemento,
                    bairro, cidade, uf, cep, telefone, celular, id_curso,
                    lingua, defvisual, defauditiva, deffisica, sinistro,
                    cidadeprova, escolapublic, datacad, horacad, id_usuario,
                    login, status, pacote, cartao_insc, media_geral, treinando,
                    cota_inclusao, id_precadastro, motivo_elimin, eliminado,
                    id_grupo_distribuicao, cpf_clean, nossnumero, nossnumerobanco,
                    pontuacao_especial, nome_pai, nome_mae, deficiencia,
                    necessidade, cor_raca, email, pagamento, foto, qrcodepath,
                    emv, linha_digitavel, valor_original_pagamento,
                    valor_liquido_recebedor, valor_tarifa_recebedor,
                    timestamp_pagamento, prova_titulo, prova_pratica
                ]
                
                # =========================================================
                # EXECUTAR O INSERT
                # =========================================================
                try:
                    cursor.execute(sql_insert, params_insert)
                    total_inseridos += 1
                    if total_inseridos % 100 == 0:
                        print(f"   ✅ {total_inseridos} registros inseridos...")
                except Exception as e:
                    erro_msg = str(e)
                    erros_detalhados.append({
                        'linha': num_linha,
                        'id_insc': id_insc_int,
                        'nome': nome_clean or 'N/A',
                        'cpf': cpf_clean or 'N/A',
                        'motivo': f'ERRO: {erro_msg[:150]}',
                        'linha_original': linha_original[:300]
                    })
                    total_erros += 1
                
                if callback_progresso and total_inseridos % 50 == 0:
                    callback_progresso((total_inseridos / total_linhas_arquivo) * 100, 
                                     f"Processando: {total_inseridos} inseridos, {total_erros} erros")
                
            except Exception as e:
                erros_detalhados.append({
                    'linha': num_linha,
                    'id_insc': 'N/A',
                    'nome': 'N/A',
                    'cpf': 'N/A',
                    'motivo': f'ERRO_PROCESSAMENTO: {str(e)[:150]}',
                    'linha_original': linha_original[:300]
                })
                total_erros += 1
        
        conn.commit()
        
        # =========================================================
        # RELATÓRIO FINAL
        # =========================================================
        print(f"\n{'='*50}")
        print(f"📊 RESUMO DA IMPORTAÇÃO")
        print(f"{'='*50}")
        print(f"   Total de linhas no arquivo: {total_linhas_arquivo}")
        print(f"   ✅ Registros inseridos: {total_inseridos}")
        print(f"   ❌ Linhas com erro: {total_erros}")
        print(f"   📊 Taxa de sucesso: { (total_inseridos / total_linhas_arquivo * 100):.2f}%")
        print(f"   📊 Diferença: {total_linhas_arquivo - total_inseridos - total_erros}")
        print(f"{'='*50}")
        
        detalhes = {
            'total_linhas': total_linhas_arquivo,
            'inseridos': total_inseridos,
            'erros': erros_detalhados
        }
        
        if erros_detalhados:
            caminho_log = gerar_relatorio_importacao(detalhes, caminho_arquivo, id_concurso, sql_insert)
            print(f"\n📄 Relatório detalhado salvo em: {caminho_log}")
            print(f"   Total de erros: {len(erros_detalhados)}")
            abrir_arquivo(caminho_log)
        else:
            print("\n✅ TODAS AS LINHAS FORAM INSERIDAS COM SUCESSO!")
        
        return True, f"Inseridos: {total_inseridos} | Erros: {total_erros}", total_inseridos
        
    except Exception as e:
        conn.rollback()
        print(f"❌ ERRO FATAL: {str(e)}")
        import traceback
        traceback.print_exc()
        return False, f"Erro ao processar arquivo: {str(e)}", 0


def limpar_todos_cargos(conn, id_concurso):
    """Remove todos os cargos do concurso"""
    cursor = conn.cursor()
    cursor.execute("DELETE FROM CURSOS WHERE ID_CONCURSO = ?", (id_concurso,))
    registros = cursor.rowcount
    conn.commit()
    return registros


def limpar_todos_candidatos(conn, id_concurso):
    """Remove todos os candidatos do concurso"""
    cursor = conn.cursor()
    cursor.execute("DELETE FROM CANDIDATO_INSCRICAO WHERE ID_CONCURSO = ?", (id_concurso,))
    registros = cursor.rowcount
    conn.commit()
    return registros