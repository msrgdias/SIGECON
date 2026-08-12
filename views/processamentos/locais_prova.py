import flet as ft
from services.local_prova_service import (
    gerar_locais_prova_por_turno,
    limpar_locais_prova,
    gerar_locais_prova_por_turno_com_callback,
)
from services.setor_service import obter_id_concurso_atual
from views.processamentos.configurar_turnos_niveis import configurar_turnos_niveis_view
import threading
import time

# Cache global - válido por 30 segundos
_cache_dados = {}
_cache_timestamp = {}


def locais_prova_view(page, conn, set_content, titulo_concurso):
    
    id_concurso = obter_id_concurso_atual(conn)
    cache_key = f"dados_{id_concurso}"
    
    # =========================================================
    # COMPONENTES DA INTERFACE
    # =========================================================
    status_text = ft.Text("Carregando...", size=12, color=ft.Colors.BLUE_400)
    resumo_text = ft.Text("📊 Aguarde...", size=12, color=ft.Colors.GREY_400)
    
    salas_text = ft.Text("...", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    capacidade_text = ft.Text("...", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    pendentes_text = ft.Text("...", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    alocados_text = ft.Text("...", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    salas_reservadas_text = ft.Text("...", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE_400)
    salas_comuns_text = ft.Text("...", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)
    
    turno_cores = {0: ft.Colors.ORANGE_400, 1: ft.Colors.BLUE_400, 2: ft.Colors.PURPLE_400}
    turno_icones = {0: ft.Icons.SUNNY, 1: ft.Icons.WB_SUNNY, 2: ft.Icons.NIGHTLIGHT}
    turno_nomes = {0: "MANHÃ", 1: "TARDE", 2: "NOITE"}
    
    turno_cards = ft.Row(spacing=15, alignment=ft.MainAxisAlignment.CENTER, wrap=True)
    
    # Overlay de processamento
    overlay_carregamento = None
    log_container = ft.Column(scroll=ft.ScrollMode.AUTO, height=250, spacing=5)
    log_ref = ft.Ref[ft.Column]()
    
    log_queue = []
    processamento_ativo = False
    processamento_finalizado = False
    erro_ocorreu = False
    mensagem_final = ""
    
    # =========================================================
    # FUNÇÃO DE LOG COM SCROLL AUTOMÁTICO
    # =========================================================
    def adicionar_log(mensagem, tipo="info"):
        cor = {
            "info": ft.Colors.GREY_400,
            "sucesso": ft.Colors.GREEN_400,
            "erro": ft.Colors.RED_400,
            "aviso": ft.Colors.ORANGE_400,
            "destaque": ft.Colors.BLUE_400
        }.get(tipo, ft.Colors.GREY_400)
        
        log_container.controls.append(ft.Text(f"{mensagem}", size=11, color=cor, selectable=True))
        
        if log_ref.current:
            try:
                log_ref.current.scroll_to(offset=-1, duration=200)
            except Exception:
                pass
        
        try:
            page.update()
        except:
            pass
    
    def processar_logs_pendentes():
        if log_queue:
            logs = log_queue.copy()
            log_queue.clear()
            for msg, tipo in logs:
                adicionar_log(msg, tipo)
            try:
                page.update()
            except:
                pass
    
    def adicionar_log_seguro(mensagem, tipo="info"):
        log_queue.append((mensagem, tipo))
        try:
            page.run_thread(processar_logs_pendentes)
        except:
            pass
    
    def limpar_log():
        log_container.controls.clear()
        try:
            page.update()
        except:
            pass
    
    # =========================================================
    # OVERLAY DE CARREGAMENTO COM BOTÃO FECHAR - REMOVIDO "Processando..."
    # =========================================================
    btn_fechar = None  # Referência global para o botão
    
    def mostrar_overlay(mensagem="Processando...", mostrar_log=False):
        nonlocal overlay_carregamento, btn_fechar
        
        # Criar o botão FECHAR
        btn_fechar = ft.FilledButton(
            "FECHAR",
            icon=ft.Icons.CLOSE,
            bgcolor=ft.Colors.GREY_800,
            color=ft.Colors.WHITE,
            on_click=lambda e: fechar_overlay(),
            width=150,
            height=40,
            visible=False,  # Começa invisível
        )
        
        overlay_carregamento = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.85, ft.Colors.BLACK),
            visible=True,
        )
        
        if mostrar_log:
            log_container.ref = log_ref
            card = ft.Container(
                width=700,
                bgcolor="#1E1E2E",
                border_radius=15,
                padding=20,
                content=ft.Column([
                    ft.Row([
                        ft.ProgressRing(width=40, height=40, stroke_width=4, color=ft.Colors.BLUE_400),
                        ft.Text("PROCESSANDO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ], spacing=15, alignment=ft.MainAxisAlignment.CENTER),
                    ft.Divider(color=ft.Colors.GREY_800),
                    # Texto "Processando..." REMOVIDO - apenas o log abaixo
                    ft.Container(height=5),
                    ft.Container(content=log_container, bgcolor="#0A0E14", border_radius=8, padding=10, height=280),
                    ft.Container(height=10),
                    ft.Row([
                        ft.Text("", size=10, color=ft.Colors.AMBER),  # Texto vazio
                        ft.Container(expand=True),
                        btn_fechar,
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            )
        else:
            card = ft.Container(
                width=350,
                bgcolor="#1E1E2E",
                border_radius=15,
                padding=25,
                content=ft.Column([
                    ft.Row([
                        ft.ProgressRing(width=40, height=40, stroke_width=4, color=ft.Colors.BLUE_400),
                        ft.Text("AGUARDE", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ], spacing=15, alignment=ft.MainAxisAlignment.CENTER),
                    ft.Divider(color=ft.Colors.GREY_800),
                    ft.Text(mensagem, size=13, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                    ft.Container(height=10),
                    btn_fechar,
                ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            )
        
        overlay_carregamento.content = ft.Column([
            ft.Container(expand=True),
            ft.Row([card], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(expand=True),
        ], expand=True)
        
        page.overlay.append(overlay_carregamento)
        page.update()
    
    def fechar_overlay():
        nonlocal overlay_carregamento, processamento_ativo
        processamento_ativo = False
        if overlay_carregamento and overlay_carregamento in page.overlay:
            page.overlay.remove(overlay_carregamento)
            page.update()
            overlay_carregamento = None
    
    def mostrar_botao_fechar():
        """Mostra o botão FECHAR no overlay"""
        nonlocal btn_fechar
        if btn_fechar:
            btn_fechar.visible = True
            btn_fechar.update()
            page.update()
    
    def atualizar_titulo_overlay(titulo, cor, mostrar_check=True):
        """Atualiza o título e oculta o progress ring"""
        if overlay_carregamento and overlay_carregamento.content:
            try:
                coluna = overlay_carregamento.content
                if coluna and len(coluna.controls) >= 2:
                    linha_central = coluna.controls[1]
                    if linha_central and len(linha_central.controls) >= 1:
                        card = linha_central.controls[0]
                        if card and card.content and len(card.content.controls) >= 1:
                            # Atualizar o título
                            titulo_row = card.content.controls[0]
                            if titulo_row and len(titulo_row.controls) >= 2:
                                titulo_row.controls[1].value = titulo
                                titulo_row.controls[1].color = cor
                            # Ocultar o progress ring
                            if titulo_row and len(titulo_row.controls) >= 1:
                                titulo_row.controls[0].visible = False
                            # Atualizar o texto de status (agora é o texto do log)
                            if len(card.content.controls) >= 3:
                                # O terceiro controle é o Container do log
                                pass
                            page.update()
            except Exception as e:
                print(f"Erro ao atualizar overlay: {e}")
    
    # =========================================================
    # CONSULTA ÚNICA OTIMIZADA
    # =========================================================
    def carregar_dados_async():
        """Carrega dados em background"""
        
        if cache_key in _cache_dados:
            tempo_cache = _cache_timestamp.get(cache_key, 0)
            if time.time() - tempo_cache < 30:
                print("📦 Usando cache")
                dados = _cache_dados[cache_key]
                page.run_thread(lambda: atualizar_interface(dados))
                return
        
        def carregar():
            try:
                print("🔄 Buscando dados no banco...")
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT COALESCE(COUNT(*), 0) FROM CANDIDATO_INSCRICAO
                """)
                total_candidatos = cursor.fetchone()[0] or 0
                print(f"   Total de candidatos: {total_candidatos}")
                
                cursor.execute("""
                    SELECT COALESCE(COUNT(*), 0) FROM CANDIDATO_CARTAO_INSC WHERE ID_CONCURSO = ?
                """, (id_concurso,))
                alocados = cursor.fetchone()[0] or 0
                print(f"   Candidatos alocados: {alocados}")
                
                pendentes = total_candidatos - alocados
                print(f"   Candidatos pendentes: {pendentes} (calculado)")
                
                cursor.execute("""
                    SELECT 
                        COUNT(DISTINCT sl.ID_SALA) as TOTAL_SALAS,
                        COALESCE(SUM(sl.QUANT_CARTEIRA), 0) as TOTAL_VAGAS,
                        COALESCE(SUM(CASE WHEN sl.TIPO_RESERVA IS NOT NULL AND sl.TIPO_RESERVA != '' THEN 1 ELSE 0 END), 0) as SALAS_RESERVADAS,
                        COALESCE(SUM(CASE WHEN COALESCE(s.ID_GRUPO_DISTRIBUICAO, 0) = 0 THEN sl.QUANT_CARTEIRA ELSE 0 END), 0) as VAGAS_MANHA,
                        COALESCE(SUM(CASE WHEN COALESCE(s.ID_GRUPO_DISTRIBUICAO, 0) = 1 THEN sl.QUANT_CARTEIRA ELSE 0 END), 0) as VAGAS_TARDE,
                        COALESCE(SUM(CASE WHEN COALESCE(s.ID_GRUPO_DISTRIBUICAO, 0) = 2 THEN sl.QUANT_CARTEIRA ELSE 0 END), 0) as VAGAS_NOITE
                    FROM CONCURSO_SETOR s
                    INNER JOIN CONCURSO_SETOR_SALAS sl ON s.ID_SETOR = sl.ID_SETOR
                    WHERE sl.QUANT_CARTEIRA > 0
                """)
                
                row_salas = cursor.fetchone()
                
                cursor.execute("""
                    SELECT 
                        COALESCE(COUNT(*), 0) as ALOCADOS_RESUMO,
                        COALESCE(COUNT(DISTINCT ID_SALA), 0) as SALAS_RESUMO
                    FROM CANDIDATO_CARTAO_INSC 
                    WHERE ID_CONCURSO = ?
                """, (id_concurso,))
                row_resumo = cursor.fetchone()
                
                dados = {
                    'total_salas': row_salas[0] or 0,
                    'total_vagas': row_salas[1] or 0,
                    'salas_reservadas': row_salas[2] or 0,
                    'vagas_manha': row_salas[3] or 0,
                    'vagas_tarde': row_salas[4] or 0,
                    'vagas_noite': row_salas[5] or 0,
                    'alocados': alocados,
                    'pendentes': pendentes,
                    'alocados_resumo': row_resumo[0] or 0,
                    'salas_resumo': row_resumo[1] or 0
                }
                
                _cache_dados[cache_key] = dados
                _cache_timestamp[cache_key] = time.time()
                
                print(f"✅ Dados carregados: {dados['total_salas']} salas, {dados['total_vagas']} vagas, {dados['alocados']} alocados, {dados['pendentes']} pendentes")
                
                page.run_thread(lambda: atualizar_interface(dados))
                
            except Exception as e:
                print(f"Erro ao carregar dados: {e}")
                import traceback
                traceback.print_exc()
                dados_padrao = {
                    'total_salas': 0, 'total_vagas': 0, 'salas_reservadas': 0,
                    'vagas_manha': 0, 'vagas_tarde': 0, 'vagas_noite': 0,
                    'alocados': 0, 'pendentes': 0, 'alocados_resumo': 0, 'salas_resumo': 0
                }
                page.run_thread(lambda: atualizar_interface(dados_padrao))
        
        threading.Thread(target=carregar, daemon=True).start()
    
    def atualizar_interface(dados):
        """Atualiza a interface com os dados carregados"""
        if not dados:
            status_text.value = "❌ Erro ao carregar"
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        salas_text.value = str(dados['total_salas'])
        capacidade_text.value = str(dados['total_vagas'])
        pendentes_text.value = str(dados['pendentes'])
        alocados_text.value = str(dados['alocados'])
        salas_reservadas_text.value = str(dados['salas_reservadas'])
        salas_comuns_text.value = str(dados['total_salas'] - dados['salas_reservadas'])
        
        if dados['alocados_resumo'] > 0:
            resumo_text.value = f"📊 {dados['alocados_resumo']} candidatos alocados em {dados['salas_resumo']} salas"
            resumo_text.color = ft.Colors.GREEN_400
        else:
            resumo_text.value = "📊 Nenhum local gerado"
            resumo_text.color = ft.Colors.GREY_400
        
        total_geral = dados['alocados'] + dados['pendentes']
        if dados['total_vagas'] == total_geral:
            status_text.value = f"✅ OK: {dados['total_vagas']} vagas"
            status_text.color = ft.Colors.GREEN_400
        elif dados['total_vagas'] > total_geral:
            diff = dados['total_vagas'] - total_geral
            status_text.value = f"⚠️ {diff} vagas sobrando"
            status_text.color = ft.Colors.ORANGE_400
        else:
            diff = total_geral - dados['total_vagas']
            status_text.value = f"❌ FALTAM {diff} vagas!"
            status_text.color = ft.Colors.RED_400
        
        turno_cards.controls.clear()
        for turno in [0, 1, 2]:
            vagas = dados[f'vagas_{"manha" if turno == 0 else "tarde" if turno == 1 else "noite"}']
            turno_cards.controls.append(
                ft.Card(
                    elevation=2,
                    content=ft.Container(
                        content=ft.Column([
                            ft.Row([ft.Icon(turno_icones[turno], size=20, color=turno_cores[turno]), 
                                   ft.Text(turno_nomes[turno], size=14, weight=ft.FontWeight.BOLD, color=turno_cores[turno])], spacing=8),
                            ft.Divider(color=ft.Colors.GREY_800),
                            ft.Text(str(vagas), size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                            ft.Text("VAGAS", size=10, color=ft.Colors.GREY_400),
                        ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=15,
                        bgcolor="#1E1E2E",
                        border_radius=10,
                        width=130,
                    ),
                )
            )
        
        page.update()
    
    # =========================================================
    # PROCESSAMENTO DE GERAÇÃO
    # =========================================================
    def executar_geracao():
        nonlocal processamento_ativo, processamento_finalizado, erro_ocorreu, mensagem_final
        
        limpar_log()
        mostrar_overlay("Gerando locais de prova...\nAguarde enquanto os candidatos são distribuídos.", mostrar_log=True)
        processamento_ativo = True
        processamento_finalizado = False
        erro_ocorreu = False
        mensagem_final = ""
        
        def callback_log(msg, tipo="info"):
            if processamento_ativo:
                adicionar_log_seguro(msg, tipo)
        
        def processar():
            nonlocal processamento_finalizado, erro_ocorreu, mensagem_final
            
            try:
                # Adicionar logs iniciais
                callback_log("=" * 60, "destaque")
                callback_log("🚀 INICIANDO GERAÇÃO DE LOCAIS DE PROVA", "destaque")
                callback_log(f"📋 Concurso ID: {id_concurso}", "info")
                callback_log("=" * 60, "destaque")
                
                # Chamar a função de geração
                sucesso, mensagem = gerar_locais_prova_por_turno_com_callback(
                    conn, id_concurso, callback_log
                )
                
                mensagem_final = mensagem
                
                callback_log("=" * 60, "destaque")
                if sucesso:
                    callback_log(f"✅ {mensagem}", "sucesso")
                else:
                    erro_ocorreu = True
                    callback_log(f"❌ {mensagem}", "erro")
                callback_log("=" * 60, "destaque")
                
                processamento_finalizado = True
                
                def finalizar():
                    # Limpar cache
                    if cache_key in _cache_dados:
                        del _cache_dados[cache_key]
                    # Recarregar dados
                    carregar_dados_async()
                    
                    # Mostrar botão FECHAR
                    mostrar_botao_fechar()
                    
                    # Atualizar o overlay
                    if erro_ocorreu:
                        atualizar_titulo_overlay("❌ ERRO", ft.Colors.RED_400)
                    else:
                        atualizar_titulo_overlay("✅ CONCLUÍDO", ft.Colors.GREEN_400)
                    
                    page.update()
                
                page.run_thread(finalizar)
                
            except Exception as e:
                import traceback
                error_msg = traceback.format_exc()
                erro_ocorreu = True
                mensagem_final = str(e)
                callback_log(f"❌ ERRO CRÍTICO: {str(e)}", "erro")
                callback_log(f"📋 Detalhes: {error_msg[:500]}", "erro")
                processamento_finalizado = True
                
                def erro():
                    mostrar_botao_fechar()
                    atualizar_titulo_overlay("❌ ERRO", ft.Colors.RED_400)
                    page.update()
                
                page.run_thread(erro)
        
        threading.Thread(target=processar, daemon=True).start()
    
    def executar_limpeza():
        mostrar_overlay("Removendo locais de prova...\nAguarde um momento.", mostrar_log=False)
        
        def limpar():
            try:
                sucesso, mensagem = limpar_locais_prova(conn, id_concurso)
                
                if cache_key in _cache_dados:
                    del _cache_dados[cache_key]
                
                carregar_dados_async()
                
                def finalizar():
                    fechar_overlay()
                    status_text.value = f"{'✅' if sucesso else '❌'} {mensagem}"
                    status_text.color = ft.Colors.GREEN_400 if sucesso else ft.Colors.RED_400
                    page.snack_bar = ft.SnackBar(content=ft.Text(mensagem), bgcolor=ft.Colors.GREEN_400 if sucesso else ft.Colors.RED_400, duration=3000)
                    page.snack_bar.open = True
                    page.update()
                
                page.run_thread(finalizar)
                
            except Exception as e:
                def erro():
                    fechar_overlay()
                    status_text.value = f"❌ Erro: {str(e)[:100]}"
                    status_text.color = ft.Colors.RED_400
                    page.update()
                page.run_thread(erro)
        
        threading.Thread(target=limpar, daemon=True).start()
    
    # =========================================================
    # CONFIRMAÇÕES
    # =========================================================
    def mostrar_confirmacao_geracao(e):
        overlay = ft.Container(width=page.window.width, height=page.window.height, bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK), visible=True)
        card = ft.Container(
            width=min(400, page.window.width - 40), bgcolor="#1E1E2E", border_radius=15, padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=32, color=ft.Colors.BLUE_400), ft.Text("CONFIRMAR GERAÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Deseja gerar os locais de prova para todos os candidatos pendentes?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=25),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar(), expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: [fechar(), executar_geracao()], bgcolor=ft.Colors.BLUE_400, expand=True),
                ], spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        overlay.content = ft.Column([ft.Container(expand=True), ft.Row([card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        def fechar():
            page.overlay.remove(overlay)
            page.update()
        page.overlay.append(overlay)
        page.update()
    
    def mostrar_confirmacao_limpeza(e):
        overlay = ft.Container(width=page.window.width, height=page.window.height, bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK), visible=True)
        card = ft.Container(
            width=min(420, page.window.width - 40), bgcolor="#1E1E2E", border_radius=15, padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), ft.Text("CONFIRMAR LIMPEZA", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Tem certeza que deseja remover todos os locais de prova gerados?\nEsta ação não pode ser desfeita.", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=25),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar(), expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: [fechar(), executar_limpeza()], bgcolor=ft.Colors.RED_400, expand=True),
                ], spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        overlay.content = ft.Column([ft.Container(expand=True), ft.Row([card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        def fechar():
            page.overlay.remove(overlay)
            page.update()
        page.overlay.append(overlay)
        page.update()
    
    def abrir_configuracao_turnos(e):
        set_content(configurar_turnos_niveis_view(page, conn, set_content, id_concurso, 
                                                   lambda: set_content(locais_prova_view(page, conn, set_content, titulo_concurso))))
    
    # =========================================================
    # INTERFACE
    # =========================================================
    info_cards = ft.Row([
        ft.Card(elevation=2, content=ft.Container(content=ft.Column([ft.Text("SALAS", size=11, color=ft.Colors.GREY_400), salas_text], spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=12, bgcolor="#1E1E2E", border_radius=8, width=110)),
        ft.Card(elevation=2, content=ft.Container(content=ft.Column([ft.Text("CAPACIDADE", size=11, color=ft.Colors.GREY_400), capacidade_text], spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=12, bgcolor="#1E1E2E", border_radius=8, width=110)),
        ft.Card(elevation=2, content=ft.Container(content=ft.Column([ft.Text("PENDENTES", size=11, color=ft.Colors.GREY_400), pendentes_text], spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=12, bgcolor="#1E1E2E", border_radius=8, width=110)),
        ft.Card(elevation=2, content=ft.Container(content=ft.Column([ft.Text("ALOCADOS", size=11, color=ft.Colors.GREY_400), alocados_text], spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=12, bgcolor="#1E1E2E", border_radius=8, width=110)),
    ], alignment=ft.MainAxisAlignment.CENTER, spacing=15, wrap=True)
    
    info_cards_adicionais = ft.Row([
        ft.Card(elevation=2, content=ft.Container(content=ft.Column([ft.Text("SALAS RESERVADAS", size=11, color=ft.Colors.ORANGE_400), salas_reservadas_text], spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=12, bgcolor="#1E1E2E", border_radius=8, width=130)),
        ft.Card(elevation=2, content=ft.Container(content=ft.Column([ft.Text("SALAS COMUNS", size=11, color=ft.Colors.BLUE_400), salas_comuns_text], spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=12, bgcolor="#1E1E2E", border_radius=8, width=130)),
    ], alignment=ft.MainAxisAlignment.CENTER, spacing=15, wrap=True)
    
    btn_config = ft.FilledButton("CONFIGURAR TURNOS", icon=ft.Icons.SETTINGS, bgcolor=ft.Colors.PURPLE_400, color=ft.Colors.WHITE, on_click=abrir_configuracao_turnos, width=220, height=45)
    btn_gerar = ft.FilledButton("GERAR LOCAIS", icon=ft.Icons.PLAY_ARROW, bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, on_click=mostrar_confirmacao_geracao, width=200, height=45)
    btn_limpar = ft.FilledButton("LIMPAR LOCAIS", icon=ft.Icons.DELETE, bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE, on_click=mostrar_confirmacao_limpeza, width=200, height=45)
    
    titulo_tela = ft.Text("GERAR LOCAIS DE PROVA", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    resumo_card = ft.Card(elevation=2, content=ft.Container(content=ft.Column([ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), ft.Text("RESUMO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)], spacing=8, alignment=ft.MainAxisAlignment.CENTER), ft.Container(content=resumo_text, padding=12)], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=15, bgcolor="#1E1E2E", border_radius=10))
    
    conteudo = ft.Column([
        ft.Container(height=20),
        ft.Row([ft.Icon(ft.Icons.LOCATION_ON, size=40, color=ft.Colors.BLUE_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
        ft.Container(height=10),
        ft.Text(f"Concurso: {titulo_concurso[:50]}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
        ft.Container(height=30),
        info_cards,
        ft.Container(height=15),
        info_cards_adicionais,
        ft.Container(height=20),
        ft.Text("DISTRIBUIÇÃO POR TURNO", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400, text_align=ft.TextAlign.CENTER),
        ft.Container(height=10),
        turno_cards,
        ft.Container(height=25),
        resumo_card,
        ft.Container(height=15),
        ft.Container(content=status_text, padding=8),
        ft.Container(height=15),
        ft.Row([btn_config, btn_gerar, btn_limpar], alignment=ft.MainAxisAlignment.CENTER, spacing=15, wrap=True),
        ft.Container(height=20),
    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO, expand=True)
    
    # =========================================================
    # INICIAR CARREGAMENTO EM BACKGROUND
    # =========================================================
    carregar_dados_async()
    
    return ft.Container(content=conteudo, expand=True, padding=20, bgcolor="#0A0E14")