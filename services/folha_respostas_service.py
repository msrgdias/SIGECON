from datetime import datetime
import re


def listar_setores_folha(conn):
    """Lista os setores distintos da tabela TELEFORM_FOLHA_RESPOSTA"""
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT DISTINCT SETOR 
            FROM TELEFORM_FOLHA_RESPOSTA 
            WHERE SETOR IS NOT NULL AND SETOR != ''
            ORDER BY SETOR
        """)
        return [row[0] for row in cursor.fetchall()]
    except Exception as e:
        print(f"Erro ao listar setores: {e}")
        return []


def contar_registros_folha(conn):
    """Conta o total de registros na tabela TELEFORM_FOLHA_RESPOSTA"""
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM TELEFORM_FOLHA_RESPOSTA")
        return cursor.fetchone()[0]
    except Exception as e:
        print(f"Erro ao contar registros: {e}")
        return 0


def alimentar_folha_respostas(conn, id_concurso, callback_log=None):
    """Alimenta a tabela TELEFORM_FOLHA_RESPOSTA com os dados dos candidatos ordenados por NUM_INSC"""
    
    def log(mensagem, tipo="info"):
        print(mensagem)
        if callback_log:
            callback_log(mensagem, tipo)
    
    try:
        cursor = conn.cursor()
        
        # Verificar se a tabela existe
        try:
            cursor.execute("SELECT COUNT(*) FROM TELEFORM_FOLHA_RESPOSTA")
        except Exception as e:
            log("❌ Tabela TELEFORM_FOLHA_RESPOSTA não existe! Verifique a criação da tabela.", "erro")
            return False, "Tabela não existe. Execute o script de criação primeiro."
        
        log("🚀 INICIANDO ALIMENTAÇÃO DA TABELA TELEFORM_FOLHA_RESPOSTA", "destaque")
        log(f"📌 Concurso ID: {id_concurso}", "info")
        log("=" * 60, "info")
        
        # Limpar dados existentes
        log("🔍 Removendo dados antigos...", "info")
        cursor.execute("DELETE FROM TELEFORM_FOLHA_RESPOSTA")
        conn.commit()
        log(f"   ✅ Registros antigos removidos", "sucesso")
        
        # =========================================================
        # CONSULTA COM ORDENAÇÃO POR NUM_INSC
        # =========================================================
        log("📊 Buscando candidatos alocados (ordenados por NUM_INSC)...", "info")
        cursor.execute("""
            SELECT 
                cci.NUM_INSC as CARTAO_INSC,
                c.DESCRICAO as CONCURSO,
                cu.CURSO,
                ci.NOME,
                cci.CIDADE as CIDADEPROVA,
                cci.SETOR,
                cs.DESCRICAO as ESCOLA,
                cci.SALA,
                cci.CARTEIRA,
                ci.CPF,
                ci.RG_NUMERO
            FROM CANDIDATO_CARTAO_INSC cci
            INNER JOIN CANDIDATO_INSCRICAO ci ON cci.ID_INSCRICAO = ci.ID_INSC
            INNER JOIN CURSOS cu ON ci.ID_CURSO = cu.ID_CURSO
            INNER JOIN CONCURSO_SETOR cs ON cci.ID_SETOR = cs.ID_SETOR
            CROSS JOIN CONCURSO c
            WHERE cci.ID_CONCURSO = ?
            ORDER BY cci.NUM_INSC
        """, (id_concurso,))
        
        candidatos = cursor.fetchall()
        log(f"   ✅ Encontrados {len(candidatos)} candidatos", "sucesso")
        
        if not candidatos:
            return False, "Nenhum candidato alocado encontrado!"
        
        # Inserir dados
        log("💾 Inserindo dados na tabela...", "info")
        inseridos = 0
        erros = 0
        
        for candidato in candidatos:
            try:
                cartao_insc = str(candidato[0]) if candidato[0] else ""
                concurso = str(candidato[1]) if candidato[1] else ""
                curso = str(candidato[2]) if candidato[2] else ""
                nome = str(candidato[3]) if candidato[3] else ""
                cidadeprova = str(candidato[4]) if candidato[4] else ""
                setor = str(candidato[5]) if candidato[5] else ""
                escola = str(candidato[6]) if candidato[6] else ""
                sala = str(candidato[7]) if candidato[7] else ""
                carteira = str(candidato[8]) if candidato[8] else ""
                cpf = str(candidato[9]) if candidato[9] else ""
                rg_numero = str(candidato[10]) if candidato[10] else ""
                
                # Limpar CPF (remover pontos e traços)
                if cpf:
                    cpf = re.sub(r'[^0-9]', '', cpf)
                
                cursor.execute("""
                    INSERT INTO TELEFORM_FOLHA_RESPOSTA (
                        CARTAO_INSC, CONCURSO, CURSO, RECORD_STA, REMOTE_CMP,
                        BAR_CODE, NOME, CIDADEPROVA, SETOR, ESCOLA, SALA,
                        CARTEIRA, PROVA, CPF, RG_NUMERO
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    cartao_insc,
                    concurso,
                    curso,
                    0,  # RECORD_STA = 0 (aguardando)
                    cartao_insc,  # REMOTE_CMP
                    cartao_insc,  # BAR_CODE
                    nome,
                    cidadeprova,
                    setor,
                    escola,
                    sala,
                    carteira,
                    '1',  # PROVA = 1
                    cpf,
                    rg_numero
                ))
                inseridos += 1
                
                if inseridos % 500 == 0:
                    log(f"   📝 {inseridos} registros inseridos...", "info")
                    
            except Exception as e:
                erros += 1
                log(f"   ❌ Erro ao inserir cartão {cartao_insc}: {str(e)[:50]}", "erro")
        
        conn.commit()
        
        log("=" * 60, "info")
        log(f"📊 RESUMO FINAL:", "destaque")
        log(f"   ✅ Registros inseridos: {inseridos}", "sucesso")
        if erros > 0:
            log(f"   ❌ Registros com erro: {erros}", "erro")
        log(f"   📌 Status: 0 = Aguardando", "info")
        log("=" * 60, "destaque")
        
        return True, f"{inseridos} registros inseridos com sucesso!"
        
    except Exception as e:
        log(f"❌ Erro crítico: {str(e)}", "erro")
        import traceback
        traceback.print_exc()
        conn.rollback()
        return False, f"Erro: {str(e)[:100]}"


def limpar_folha_respostas(conn, callback_log=None):
    """Limpa todos os registros da tabela TELEFORM_FOLHA_RESPOSTA"""
    
    def log(mensagem, tipo="info"):
        print(mensagem)
        if callback_log:
            callback_log(mensagem, tipo)
    
    try:
        cursor = conn.cursor()
        
        log("🚀 LIMPANDO TABELA TELEFORM_FOLHA_RESPOSTA", "destaque")
        
        # Verificar quantos registros existem
        cursor.execute("SELECT COUNT(*) FROM TELEFORM_FOLHA_RESPOSTA")
        total = cursor.fetchone()[0]
        log(f"📊 Registros encontrados: {total}", "info")
        
        if total == 0:
            log("⚠️ Nenhum registro para remover.", "aviso")
            return True, "Nenhum registro para remover"
        
        # Remover todos os registros
        cursor.execute("DELETE FROM TELEFORM_FOLHA_RESPOSTA")
        conn.commit()
        
        log(f"✅ {total} registros removidos com sucesso!", "sucesso")
        return True, f"{total} registros removidos"
        
    except Exception as e:
        log(f"❌ Erro ao limpar: {str(e)}", "erro")
        conn.rollback()
        return False, f"Erro: {str(e)[:100]}"


def atualizar_status_20_por_setor(conn, setor):
    """Atualiza o RECORD_STA para 20 nos registros do setor especificado (feito)"""
    
    try:
        cursor = conn.cursor()
        
        # Verificar quantos registros serão atualizados
        cursor.execute("SELECT COUNT(*) FROM TELEFORM_FOLHA_RESPOSTA WHERE SETOR = ?", (setor,))
        total = cursor.fetchone()[0]
        
        if total == 0:
            return False, f"Nenhum registro encontrado para o setor '{setor}'"
        
        # Atualizar status para 20 (feito)
        cursor.execute("""
            UPDATE TELEFORM_FOLHA_RESPOSTA 
            SET RECORD_STA = 20 
            WHERE SETOR = ?
        """, (setor,))
        
        conn.commit()
        return True, f"{total} registros do setor '{setor}' atualizados para status 20 (feito)"
        
    except Exception as e:
        print(f"Erro ao atualizar status: {e}")
        conn.rollback()
        return False, f"Erro: {str(e)[:100]}"


def atualizar_status_23_por_setor(conn, setor):
    """Atualiza o RECORD_STA para 23 nos registros do setor especificado (pronto para impressão)"""
    
    try:
        cursor = conn.cursor()
        
        # Verificar quantos registros serão atualizados
        cursor.execute("SELECT COUNT(*) FROM TELEFORM_FOLHA_RESPOSTA WHERE SETOR = ?", (setor,))
        total = cursor.fetchone()[0]
        
        if total == 0:
            return False, f"Nenhum registro encontrado para o setor '{setor}'"
        
        # Atualizar status para 23 (pronto para impressão)
        cursor.execute("""
            UPDATE TELEFORM_FOLHA_RESPOSTA 
            SET RECORD_STA = 23 
            WHERE SETOR = ?
        """, (setor,))
        
        conn.commit()
        return True, f"{total} registros do setor '{setor}' atualizados para status 23 (pronto para impressão)"
        
    except Exception as e:
        print(f"Erro ao atualizar status: {e}")
        conn.rollback()
        return False, f"Erro: {str(e)[:100]}"

def atualizar_status_23_por_cartao(conn, cartao_insc):
    """Atualiza o RECORD_STA para 23 no registro com o CARTAO_INSC especificado"""
    try:
        cursor = conn.cursor()
        
        # Verificar se o registro existe
        cursor.execute(
            "SELECT COUNT(*) FROM TELEFORM_FOLHA_RESPOSTA WHERE CARTAO_INSC = ?", 
            (cartao_insc,)
        )
        total = cursor.fetchone()[0]
        
        if total == 0:
            return False, f"Nenhum registro encontrado para o cartão '{cartao_insc}'"
        
        # Atualizar status para 23 (pronto para impressão)
        cursor.execute(
            "UPDATE TELEFORM_FOLHA_RESPOSTA SET RECORD_STA = 23 WHERE CARTAO_INSC = ?",
            (cartao_insc,)
        )
        
        conn.commit()
        return True, f"Registro do cartão '{cartao_insc}' atualizado para status 23 (pronto para impressão)"
        
    except Exception as e:
        print(f"Erro ao atualizar status: {e}")
        conn.rollback()
        return False, f"Erro: {str(e)[:100]}"