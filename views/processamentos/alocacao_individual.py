# views/processamentos/alocacao_individual.py
import flet as ft
from services.redistribuicao_service import (
    listar_candidatos_nao_alocados,
    listar_setores_com_vagas,
    redistribuir_candidatos
)
from services.setor_service import obter_id_concurso_atual
import threading
import time


def alocacao_individual_view(page, conn, set_content, titulo_concurso):
    """
    Tela para alocação individual de candidatos não alocados
    """
    
    id_concurso = obter_id_concurso_atual(conn)
    
    # =========================================================
    # VARIÁVEIS DE ESTADO
    # =========================================================
    candidatos_selecionados = []
    alocacoes_pendentes = {}  # {id_insc: {'id_setor': int, 'id_sala': int}}
    candidato_atual_escolha = None
    
    # =========================================================
    # COMPONENTES DA INTERFACE
    # =========================================================
    carregando_text = ft.Text("Carregando dados...", size=12, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER)
    
    contador_text = ft.Text("0 candidatos não alocados", size=12, color=ft.Colors.GREY_400)
    status_text = ft.Text("Carregando...", size=12, color=ft.Colors.BLUE_400, text_align=ft.TextAlign.CENTER)
    selecionados_text = ft.Text("0 candidatos selecionados", size=12, color=ft.Colors.GREY_400)
    
    # Listas
    lista_candidatos = ft.Column(scroll=ft.ScrollMode.AUTO, height=350, spacing=5)
    lista_setores = ft.Column(scroll=ft.ScrollMode.AUTO, height=200, spacing=5)
    
    # Overlay
    overlay_carregamento = None
    overlay_escolha_vaga = None
    log_container = ft.Column(scroll=ft.ScrollMode.AUTO, height=200, spacing=5)
    log_ref = ft.Ref[ft.Column]()
    log_queue = []
    processamento_ativo = False
    dropdown_sala_overlay = None
    preview_container_ref = None
    
    # =========================================================
    # FUNÇÕES DE LOG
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
            except:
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
    # OVERLAY DE PROCESSAMENTO
    # =========================================================
    btn_fechar = None
    
    def mostrar_overlay(mensagem="Processando...", mostrar_log=False):
        nonlocal overlay_carregamento, btn_fechar
        
        btn_fechar = ft.FilledButton(
            "FECHAR",
            icon=ft.Icons.CLOSE,
            bgcolor=ft.Colors.GREY_800,
            color=ft.Colors.WHITE,
            on_click=lambda e: fechar_overlay(),
            width=150,
            height=40,
            visible=False,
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
                width=650,
                bgcolor="#1E1E2E",
                border_radius=15,
                padding=20,
                content=ft.Column([
                    ft.Row([
                        ft.ProgressRing(width=40, height=40, stroke_width=4, color=ft.Colors.BLUE_400),
                        ft.Text("PROCESSANDO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ], spacing=15, alignment=ft.MainAxisAlignment.CENTER),
                    ft.Divider(color=ft.Colors.GREY_800),
                    ft.Container(height=5),
                    ft.Container(content=log_container, bgcolor="#0A0E14", border_radius=8, padding=10, height=200),
                    ft.Container(height=10),
                    ft.Row([
                        ft.Text("", size=10, color=ft.Colors.AMBER),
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
        nonlocal btn_fechar
        if btn_fechar:
            btn_fechar.visible = True
            btn_fechar.update()
            page.update()
    
    def atualizar_titulo_overlay(titulo, cor):
        if overlay_carregamento and overlay_carregamento.content:
            try:
                coluna = overlay_carregamento.content
                if coluna and len(coluna.controls) >= 2:
                    linha_central = coluna.controls[1]
                    if linha_central and len(linha_central.controls) >= 1:
                        card = linha_central.controls[0]
                        if card and card.content and len(card.content.controls) >= 1:
                            titulo_row = card.content.controls[0]
                            if titulo_row and len(titulo_row.controls) >= 2:
                                titulo_row.controls[1].value = titulo
                                titulo_row.controls[1].color = cor
                            if titulo_row and len(titulo_row.controls) >= 1:
                                titulo_row.controls[0].visible = False
                            page.update()
            except Exception as e:
                print(f"Erro ao atualizar overlay: {e}")
    
    # =========================================================
    # OVERLAY DE ESCOLHA DE VAGA
    # =========================================================
    def mostrar_overlay_escolha_vaga(candidato):
        """Mostra overlay para escolher a vaga do candidato"""
        nonlocal overlay_escolha_vaga, dropdown_sala_overlay, candidato_atual_escolha, preview_container_ref
        
        candidato_atual_escolha = candidato
        
        # Opções de setores/salas com vagas
        opcoes = []
        for setor in setores_cache:
            for sala in setor['salas']:
                if sala['vagas_disponiveis'] > 0:
                    # Buscar próxima carteira disponível
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT COALESCE(MAX(CAST(CARTEIRA AS INTEGER)), 0) + 1
                        FROM CANDIDATO_CARTAO_INSC
                        WHERE ID_SETOR = ? AND ID_SALA = ?
                    """, (setor['id_setor'], sala['id_sala']))
                    proxima_carteira = cursor.fetchone()[0] or 1
                    carteira_formatada = f"{proxima_carteira:03d}"
                    
                    opcoes.append({
                        'label': f"Setor {setor['codigo']} - Sala {sala['referencia']} (Carteira {carteira_formatada})",
                        'id_setor': setor['id_setor'],
                        'id_sala': sala['id_sala'],
                        'turno': setor['turno'],
                        'cidade': setor['cidade'],
                        'setor_codigo': setor['codigo'],
                        'sala_ref': sala['referencia'],
                        'proxima_carteira': carteira_formatada,
                        'vagas_disponiveis': sala['vagas_disponiveis']
                    })
        
        if not opcoes:
            page.snack_bar = ft.SnackBar(
                content=ft.Text("⚠️ Nenhuma vaga disponível!"),
                bgcolor=ft.Colors.ORANGE_400,
                duration=3000
            )
            page.snack_bar.open = True
            page.update()
            return
        
        # Dropdown para escolher a sala
        dropdown_sala_overlay = ft.Dropdown(
            label="SELECIONE A VAGA",
            options=[
                ft.dropdown.Option(
                    key=f"{opcao['id_setor']}_{opcao['id_sala']}",
                    text=opcao['label']
                ) for opcao in opcoes
            ],
            width=500,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
        )
        
        # Criar o container de preview
        preview_container = ft.Container(
            content=ft.Column([
                ft.Text("📋 INFORMAÇÕES DA VAGA:", 
                       size=11, color=ft.Colors.GREY_500, weight=ft.FontWeight.BOLD),
                ft.Container(
                    content=ft.Row([
                        ft.Column([
                            ft.Text("Setor:", size=10, color=ft.Colors.GREY_400),
                            ft.Text("Sala:", size=10, color=ft.Colors.GREY_400),
                            ft.Text("Carteira:", size=10, color=ft.Colors.GREY_400),
                            ft.Text("Vagas Disp.:", size=10, color=ft.Colors.GREY_400),
                        ], spacing=3),
                        ft.Column([
                            ft.Text("---", size=10, color=ft.Colors.BLUE_400, weight=ft.FontWeight.BOLD),
                            ft.Text("---", size=10, color=ft.Colors.BLUE_400, weight=ft.FontWeight.BOLD),
                            ft.Text("---", size=10, color=ft.Colors.GREEN_400, weight=ft.FontWeight.BOLD),
                            ft.Text("---", size=10, color=ft.Colors.ORANGE_400, weight=ft.FontWeight.BOLD),
                        ], spacing=3, expand=True),
                    ], spacing=20),
                    padding=10,
                    bgcolor="#0A0E14",
                    border_radius=8,
                ),
            ], spacing=5),
            visible=False,
        )
        preview_container_ref = preview_container
        
        overlay_escolha_vaga = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.7, ft.Colors.BLACK),
            visible=True,
        )
        
        card = ft.Container(
            width=600,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.LOCATION_ON, size=32, color=ft.Colors.BLUE_400),
                    ft.Text("ESCOLHER VAGA", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Icon(ft.Icons.PERSON, size=16, color=ft.Colors.BLUE_400),
                            ft.Text(f"Candidato: {candidato['nome']}", 
                                   size=14, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                        ], spacing=8),
                        ft.Row([
                            ft.Icon(ft.Icons.WORK, size=16, color=ft.Colors.GREY_400),
                            ft.Text(f"Cargo: {candidato['curso']} - {candidato['nivel']}", 
                                   size=12, color=ft.Colors.GREY_400),
                        ], spacing=8),
                    ], spacing=5),
                    padding=10,
                    bgcolor="#2A2A3E",
                    border_radius=8,
                ),
                ft.Container(height=5),
                ft.Text("Selecione a vaga para alocar este candidato:", 
                       size=12, color=ft.Colors.GREY_300),
                ft.Container(height=5),
                dropdown_sala_overlay,
                ft.Container(height=5),
                preview_container,
                ft.Container(height=10),
                ft.Text("ℹ️ Apenas vagas disponíveis são mostradas", 
                       size=10, color=ft.Colors.BLUE_400),
                ft.Container(height=10),
                ft.Row([
                    ft.OutlinedButton(
                        "CANCELAR",
                        on_click=lambda e: fechar_overlay_escolha_vaga(),
                        style=ft.ButtonStyle(color=ft.Colors.GREY_400),
                        expand=True,
                    ),
                    ft.FilledButton(
                        "CONFIRMAR VAGA",
                        on_click=lambda e: confirmar_vaga_overlay(),
                        bgcolor=ft.Colors.BLUE_400,
                        color=ft.Colors.WHITE,
                        expand=True,
                    ),
                ], spacing=15),
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_escolha_vaga.content = ft.Column([
            ft.Container(expand=True),
            ft.Row([card], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(expand=True),
        ], expand=True)
        
        page.overlay.append(overlay_escolha_vaga)
        page.update()
        
        # Função para atualizar preview quando o dropdown mudar
        def on_dropdown_change(e):
            if dropdown_sala_overlay and dropdown_sala_overlay.value:
                sala_key = dropdown_sala_overlay.value
                partes = sala_key.split('_')
                id_setor = int(partes[0])
                id_sala = int(partes[1])
                
                # Buscar informações da vaga selecionada
                for opcao in opcoes:
                    if opcao['id_setor'] == id_setor and opcao['id_sala'] == id_sala:
                        # Atualizar preview
                        if preview_container_ref:
                            preview_container_ref.visible = True
                            # Atualizar os textos
                            colunas = preview_container_ref.content.controls[1].content.controls
                            if len(colunas) >= 2:
                                coluna_direita = colunas[1]
                                if coluna_direita and len(coluna_direita.controls) >= 4:
                                    coluna_direita.controls[0].value = opcao['setor_codigo']
                                    coluna_direita.controls[1].value = opcao['sala_ref']
                                    coluna_direita.controls[2].value = opcao['proxima_carteira']
                                    coluna_direita.controls[3].value = f"{opcao['vagas_disponiveis']} vaga(s)"
                        page.update()
                        break
            else:
                # Esconder preview se nada selecionado
                if preview_container_ref:
                    preview_container_ref.visible = False
                    page.update()
        
        dropdown_sala_overlay.on_change = on_dropdown_change
    
    def fechar_overlay_escolha_vaga():
        nonlocal overlay_escolha_vaga, dropdown_sala_overlay, candidato_atual_escolha, preview_container_ref
        if overlay_escolha_vaga and overlay_escolha_vaga in page.overlay:
            page.overlay.remove(overlay_escolha_vaga)
            page.update()
            overlay_escolha_vaga = None
            dropdown_sala_overlay = None
            preview_container_ref = None
    
    def confirmar_vaga_overlay():
        """Confirma a vaga escolhida para o candidato"""
        nonlocal dropdown_sala_overlay, candidato_atual_escolha
        
        sala_key = dropdown_sala_overlay.value if dropdown_sala_overlay else None
        
        if not sala_key:
            page.snack_bar = ft.SnackBar(
                content=ft.Text("Selecione uma sala!"),
                bgcolor=ft.Colors.ORANGE_400,
                duration=3000
            )
            page.snack_bar.open = True
            page.update()
            return
        
        if not candidato_atual_escolha:
            fechar_overlay_escolha_vaga()
            return
        
        # Salvar o candidato atual antes de fechar
        candidato = candidato_atual_escolha
        
        # Extrair IDs
        partes = sala_key.split('_')
        id_setor = int(partes[0])
        id_sala = int(partes[1])
        
        # Buscar informações da vaga para mostrar na confirmação
        setor_codigo = ""
        sala_ref = ""
        proxima_carteira = ""
        for setor in setores_cache:
            if setor['id_setor'] == id_setor:
                setor_codigo = setor['codigo']
                for sala in setor['salas']:
                    if sala['id_sala'] == id_sala:
                        sala_ref = sala['referencia']
                        # Buscar próxima carteira
                        cursor = conn.cursor()
                        cursor.execute("""
                            SELECT COALESCE(MAX(CAST(CARTEIRA AS INTEGER)), 0) + 1
                            FROM CANDIDATO_CARTAO_INSC
                            WHERE ID_SETOR = ? AND ID_SALA = ?
                        """, (id_setor, id_sala))
                        proxima_carteira = cursor.fetchone()[0] or 1
                        proxima_carteira = f"{proxima_carteira:03d}"
                        break
                break
        
        # Salvar a alocação pendente
        alocacoes_pendentes[candidato['id_insc']] = {
            'id_setor': id_setor,
            'id_sala': id_sala
        }
        
        # Fechar overlay
        fechar_overlay_escolha_vaga()
        
        # Resetar candidato atual
        candidato_atual_escolha = None
        
        # Atualizar a lista para mostrar que o candidato tem vaga escolhida
        atualizar_lista_candidatos(candidatos_cache)
        
        # Mostrar mensagem de sucesso com todos os detalhes
        page.snack_bar = ft.SnackBar(
            content=ft.Text(f"✅ Vaga definida:\n"
                           f"   Candidato: {candidato['nome']}\n"
                           f"   Setor: {setor_codigo}\n"
                           f"   Sala: {sala_ref}\n"
                           f"   Carteira: {proxima_carteira}"),
            bgcolor=ft.Colors.GREEN_400,
            duration=5000
        )
        page.snack_bar.open = True
        page.update()
    
    # =========================================================
    # CARREGAR DADOS
    # =========================================================
    def carregar_dados():
        """Carrega candidatos e setores em background"""
        
        def carregar():
            try:
                carregando_text.value = "🔄 Carregando dados..."
                carregando_text.color = ft.Colors.BLUE_400
                status_text.value = "🔄 Carregando..."
                status_text.color = ft.Colors.BLUE_400
                page.update()
                
                # Carregar candidatos não alocados
                candidatos = listar_candidatos_nao_alocados(conn, id_concurso)
                
                # Carregar setores com vagas
                setores = listar_setores_com_vagas(conn, id_concurso)
                
                # Atualizar interface
                def atualizar():
                    atualizar_lista_candidatos(candidatos)
                    atualizar_lista_setores(setores)
                    
                    contador_text.value = f"{len(candidatos)} candidatos não alocados"
                    carregando_text.value = f"✅ {len(candidatos)} candidatos não alocados"
                    carregando_text.color = ft.Colors.GREEN_400
                    status_text.value = f"✅ {len(candidatos)} candidatos não alocados"
                    status_text.color = ft.Colors.GREEN_400
                    page.update()
                
                page.run_thread(atualizar)
                
            except Exception as e:
                def erro():
                    carregando_text.value = f"❌ Erro: {str(e)[:100]}"
                    carregando_text.color = ft.Colors.RED_400
                    status_text.value = f"❌ Erro: {str(e)[:100]}"
                    status_text.color = ft.Colors.RED_400
                    page.update()
                page.run_thread(erro)
        
        threading.Thread(target=carregar, daemon=True).start()
    
    # =========================================================
    # ATUALIZAR LISTAS
    # =========================================================
    candidatos_cache = []
    setores_cache = []
    
    def atualizar_lista_candidatos(candidatos):
        nonlocal candidatos_cache
        candidatos_cache = candidatos
        lista_candidatos.controls.clear()
        
        if not candidatos:
            lista_candidatos.controls.append(
                ft.Text("✅ Todos os candidatos já estão alocados!", 
                       size=13, color=ft.Colors.GREEN_400)
            )
            return
        
        for candidato in candidatos:
            # Verificar se já está selecionado e se tem alocação pendente
            selecionado = any(c['id_insc'] == candidato['id_insc'] 
                             for c in candidatos_selecionados)
            
            # Verificar se já tem vaga escolhida
            tem_vaga = candidato['id_insc'] in alocacoes_pendentes
            
            # Cor do indicador de atendimento
            if candidato['tipo_atendimento']:
                cor_atendimento = ft.Colors.ORANGE_400
                icone_atendimento = ft.Icons.ACCESSIBILITY
            else:
                cor_atendimento = ft.Colors.GREY_400
                icone_atendimento = ft.Icons.PERSON
            
            # Texto da vaga escolhida
            vaga_texto = ""
            if tem_vaga:
                vaga_info = alocacoes_pendentes[candidato['id_insc']]
                for setor in setores_cache:
                    if setor['id_setor'] == vaga_info['id_setor']:
                        for sala in setor['salas']:
                            if sala['id_sala'] == vaga_info['id_sala']:
                                # Buscar carteira
                                cursor = conn.cursor()
                                cursor.execute("""
                                    SELECT CARTEIRA
                                    FROM CANDIDATO_CARTAO_INSC
                                    WHERE ID_INSCRICAO = ? AND ID_CONCURSO = ?
                                """, (candidato['id_insc'], id_concurso))
                                result = cursor.fetchone()
                                carteira = result[0] if result else "---"
                                
                                vaga_texto = f"Setor {setor['codigo']} | Sala {sala['referencia']} | Carteira {carteira}"
                                break
                        if vaga_texto:
                            break
            
            # Criar o container do candidato
            candidato_container = ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Checkbox(
                            value=selecionado,
                            on_change=lambda e, c=candidato: toggle_candidato(c, e.control.value),
                            fill_color=ft.Colors.BLUE_400,
                        ),
                        ft.Icon(icone_atendimento, size=16, color=cor_atendimento),
                        ft.Column([
                            ft.Text(candidato['nome'], size=13, color=ft.Colors.WHITE, weight=ft.FontWeight.W_500),
                            ft.Text(f"{candidato['curso']} - {candidato['nivel']}", 
                                   size=10, color=ft.Colors.GREY_400),
                        ], spacing=2, expand=True),
                        ft.Text(f"#{candidato['id_insc']}", size=10, color=ft.Colors.GREY_500),
                    ], spacing=10, alignment=ft.MainAxisAlignment.START),
                    # Linha do botão ESCOLHER VAGA com texto completo
                    ft.Container(
                        content=ft.Row([
                            ft.Container(expand=True),
                            ft.Container(
                                content=ft.Row([
                                    ft.Icon(
                                        ft.Icons.CHECK_CIRCLE if tem_vaga else ft.Icons.LOCATION_ON,
                                        size=14,
                                        color=ft.Colors.GREEN_400 if tem_vaga else ft.Colors.BLUE_400,
                                    ),
                                    ft.Text(
                                        vaga_texto if tem_vaga else "ESCOLHER VAGA",
                                        size=11,
                                        color=ft.Colors.GREEN_400 if tem_vaga else ft.Colors.BLUE_400,
                                        weight=ft.FontWeight.W_500,
                                    ),
                                ], spacing=5, alignment=ft.MainAxisAlignment.CENTER),
                                padding=ft.Padding(8, 4, 8, 4),
                                bgcolor=ft.Colors.with_opacity(
                                    0.1, ft.Colors.GREEN_400 if tem_vaga else ft.Colors.BLUE_400
                                ),
                                border_radius=8,
                                on_click=lambda e, c=candidato: escolher_vaga(c) if selecionado else None,
                            ),
                        ], spacing=5),
                        padding=ft.Padding(0, 5, 0, 5),
                    ),
                ], spacing=5),
                padding=ft.Padding(5, 5, 5, 5),
                border_radius=8,
                bgcolor="#2A2A3E" if selecionado else "#1E1E2E",
                opacity=1.0 if selecionado else 0.7,  # Destacar quando selecionado
            )
            
            lista_candidatos.controls.append(candidato_container)
        
        # Atualizar contador
        contador_text.value = f"{len(candidatos)} candidatos não alocados"
        page.update()
    
    def atualizar_lista_setores(setores):
        nonlocal setores_cache
        setores_cache = setores
        lista_setores.controls.clear()
        
        if not setores:
            lista_setores.controls.append(
                ft.Text("⚠️ Nenhuma vaga disponível!", size=13, color=ft.Colors.ORANGE_400)
            )
            return
        
        turno_nomes = {0: "MANHÃ", 1: "TARDE", 2: "NOITE"}
        turno_cores = {0: ft.Colors.ORANGE_400, 1: ft.Colors.BLUE_400, 2: ft.Colors.PURPLE_400}
        
        for setor in setores:
            total_vagas = sum(s['vagas_disponiveis'] for s in setor['salas'])
            
            if total_vagas == 0:
                continue
            
            salas_texto = []
            for sala in setor['salas'][:3]:
                if sala['vagas_disponiveis'] > 0:
                    salas_texto.append(f"Sala {sala['referencia']}: {sala['vagas_disponiveis']} vagas")
            
            if len(setor['salas']) > 3:
                salas_texto.append(f"... +{len(setor['salas'])-3} salas")
            
            lista_setores.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Icon(ft.Icons.LOCATION_ON, size=18, color=turno_cores.get(setor['turno'], ft.Colors.GREY_400)),
                            ft.Text(f"{setor['codigo']} - {setor['descricao']}", 
                                   size=13, color=ft.Colors.WHITE, weight=ft.FontWeight.W_500),
                            ft.Container(expand=True),
                            ft.Container(
                                content=ft.Text(f"{total_vagas} vagas", size=11, 
                                               color=ft.Colors.GREEN_400, weight=ft.FontWeight.BOLD),
                                bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.GREEN_400),
                                border_radius=10,
                                padding=ft.Padding(8, 4, 8, 4),
                            ),
                        ]),
                        ft.Column([
                            ft.Text(s, size=10, color=ft.Colors.GREY_400) 
                            for s in salas_texto
                        ], spacing=2),
                        ft.Text(f"Turno: {turno_nomes.get(setor['turno'], 'N/A')} | Cidade: {setor['cidade']}", 
                               size=9, color=ft.Colors.GREY_500),
                    ], spacing=5),
                    padding=10,
                    border_radius=8,
                    bgcolor="#1E1E2E",
                )
            )
        
        page.update()
    
    # =========================================================
    # FUNÇÕES DE SELEÇÃO
    # =========================================================
    def toggle_candidato(candidato, selecionado):
        nonlocal candidatos_selecionados
        
        if selecionado:
            if not any(c['id_insc'] == candidato['id_insc'] for c in candidatos_selecionados):
                candidatos_selecionados.append(candidato)
        else:
            candidatos_selecionados = [c for c in candidatos_selecionados 
                                      if c['id_insc'] != candidato['id_insc']]
            if candidato['id_insc'] in alocacoes_pendentes:
                del alocacoes_pendentes[candidato['id_insc']]
        
        atualizar_lista_candidatos(candidatos_cache)
        
        selecionados_text.value = f"{len(candidatos_selecionados)} candidatos selecionados"
        status_text.value = f"{len(candidatos_selecionados)} candidatos selecionados"
        status_text.color = ft.Colors.BLUE_400
        page.update()
    
    def selecionar_todos(e):
        nonlocal candidatos_selecionados
        if len(candidatos_cache) > 0:
            candidatos_selecionados = candidatos_cache.copy()
            atualizar_lista_candidatos(candidatos_cache)
            selecionados_text.value = f"{len(candidatos_selecionados)} candidatos selecionados"
            status_text.value = f"{len(candidatos_selecionados)} candidatos selecionados"
            status_text.color = ft.Colors.BLUE_400
            page.update()
    
    def limpar_selecao(e):
        nonlocal candidatos_selecionados, alocacoes_pendentes
        candidatos_selecionados = []
        alocacoes_pendentes = {}
        atualizar_lista_candidatos(candidatos_cache)
        selecionados_text.value = "0 candidatos selecionados"
        status_text.value = "Nenhum candidato selecionado"
        status_text.color = ft.Colors.GREY_400
        page.update()
    
    # =========================================================
    # ESCOLHER VAGA
    # =========================================================
    def escolher_vaga(candidato):
        """Mostra overlay para escolher a vaga específica para um candidato"""
        mostrar_overlay_escolha_vaga(candidato)
    
    # =========================================================
    # ALOCAR TODOS OS CANDIDATOS COM VAGA DEFINIDA
    # =========================================================
    def executar_alocacao(e):
        nonlocal processamento_ativo
        
        candidatos_com_vaga = []
        for candidato in candidatos_selecionados:
            if candidato['id_insc'] in alocacoes_pendentes:
                vaga = alocacoes_pendentes[candidato['id_insc']]
                candidatos_com_vaga.append({
                    'candidato': candidato,
                    'id_setor': vaga['id_setor'],
                    'id_sala': vaga['id_sala']
                })
        
        if not candidatos_com_vaga:
            page.snack_bar = ft.SnackBar(
                content=ft.Text("Selecione uma vaga para pelo menos um candidato! Clique em 'ESCOLHER VAGA'."),
                bgcolor=ft.Colors.ORANGE_400,
                duration=4000
            )
            page.snack_bar.open = True
            page.update()
            return
        
        selecionados_sem_vaga = []
        for candidato in candidatos_selecionados:
            if candidato['id_insc'] not in alocacoes_pendentes:
                selecionados_sem_vaga.append(candidato['nome'])
        
        if selecionados_sem_vaga:
            page.snack_bar = ft.SnackBar(
                content=ft.Text(f"⚠️ {len(selecionados_sem_vaga)} candidato(s) sem vaga. Apenas os com vaga serão alocados."),
                bgcolor=ft.Colors.ORANGE_400,
                duration=4000
            )
            page.snack_bar.open = True
            page.update()
            time.sleep(0.5)
            processar_alocacao(candidatos_com_vaga)
        else:
            processar_alocacao(candidatos_com_vaga)
    
    def processar_alocacao(alocacoes):
        nonlocal processamento_ativo
        
        limpar_log()
        mostrar_overlay(f"Alocando {len(alocacoes)} candidato(s)...", mostrar_log=True)
        processamento_ativo = True
        
        def callback_log(msg, tipo="info"):
            if processamento_ativo:
                adicionar_log_seguro(msg, tipo)
        
        def processar():
            try:
                sucesso, mensagem, detalhes = redistribuir_candidatos(
                    conn, id_concurso, alocacoes, callback_log
                )
                
                callback_log("=" * 60, "destaque")
                if sucesso:
                    callback_log(f"✅ {mensagem}", "sucesso")
                else:
                    callback_log(f"❌ {mensagem}", "erro")
                callback_log("=" * 60, "destaque")
                
                def finalizar():
                    nonlocal candidatos_selecionados, alocacoes_pendentes
                    candidatos_selecionados = []
                    alocacoes_pendentes = {}
                    
                    carregar_dados()
                    
                    mostrar_botao_fechar()
                    
                    if sucesso:
                        atualizar_titulo_overlay("✅ CONCLUÍDO", ft.Colors.GREEN_400)
                        
                        # Mostrar mensagem de sucesso com detalhes
                        page.snack_bar = ft.SnackBar(
                            content=ft.Text(mensagem[:200] if len(mensagem) > 200 else mensagem),
                            bgcolor=ft.Colors.GREEN_400,
                            duration=8000
                        )
                        page.snack_bar.open = True
                    else:
                        atualizar_titulo_overlay("❌ ERRO", ft.Colors.RED_400)
                        page.snack_bar = ft.SnackBar(
                            content=ft.Text(mensagem[:200] if len(mensagem) > 200 else mensagem),
                            bgcolor=ft.Colors.RED_400,
                            duration=8000
                        )
                        page.snack_bar.open = True
                    
                    selecionados_text.value = "0 candidatos selecionados"
                    page.update()
                
                page.run_thread(finalizar)
                
            except Exception as e:
                callback_log(f"❌ ERRO CRÍTICO: {str(e)}", "erro")
                import traceback
                callback_log(traceback.format_exc()[:500], "erro")
                
                def erro():
                    mostrar_botao_fechar()
                    atualizar_titulo_overlay("❌ ERRO", ft.Colors.RED_400)
                    page.snack_bar = ft.SnackBar(
                        content=ft.Text(f"Erro: {str(e)[:100]}"),
                        bgcolor=ft.Colors.RED_400,
                        duration=5000
                    )
                    page.snack_bar.open = True
                    page.update()
                
                page.run_thread(erro)
        
        threading.Thread(target=processar, daemon=True).start()
    
    # =========================================================
    # VOLTAR
    # =========================================================
    def voltar(e):
        from views.processamentos.locais_prova import locais_prova_view
        set_content(locais_prova_view(page, conn, set_content, titulo_concurso))
    
    # =========================================================
    # INTERFACE
    # =========================================================
    titulo_tela = ft.Text("ALOCAÇÃO INDIVIDUAL", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    subtitulo_tela = ft.Text("Selecione um candidato, escolha a vaga e confirme a alocação", 
                             size=13, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER)
    
    # Botões
    btn_selecionar_todos = ft.OutlinedButton(
        "SELECIONAR TODOS",
        icon=ft.Icons.SELECT_ALL,
        on_click=selecionar_todos,
        style=ft.ButtonStyle(color=ft.Colors.BLUE_400),
    )
    
    btn_limpar_selecao = ft.OutlinedButton(
        "LIMPAR SELEÇÃO",
        icon=ft.Icons.CLEAR_ALL,
        on_click=limpar_selecao,
        style=ft.ButtonStyle(color=ft.Colors.RED_400),
    )
    
    btn_alocar = ft.FilledButton(
        "ALOCAR COM VAGA DEFINIDA",
        icon=ft.Icons.PLAY_ARROW,
        bgcolor=ft.Colors.BLUE_400,
        color=ft.Colors.WHITE,
        on_click=executar_alocacao,
        width=300,
        height=45,
    )
    
    btn_voltar = ft.OutlinedButton(
        "VOLTAR",
        icon=ft.Icons.ARROW_BACK,
        on_click=voltar,
        style=ft.ButtonStyle(color=ft.Colors.GREY_400),
    )
    
    # Cards
    card_candidatos = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.PEOPLE, size=20, color=ft.Colors.BLUE_400),
                    ft.Text("CANDIDATOS NÃO ALOCADOS", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    contador_text,
                ]),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    btn_selecionar_todos,
                    btn_limpar_selecao,
                    ft.Container(expand=True),
                    ft.Text("Selecione e defina a vaga", size=10, color=ft.Colors.GREY_500, italic=True),
                ], spacing=10),
                ft.Container(
                    content=lista_candidatos,
                    bgcolor="#0A0E14",
                    border_radius=8,
                    padding=10,
                    height=350,
                ),
            ], spacing=10),
            padding=15,
            bgcolor="#1E1E2E",
            border_radius=10,
        ),
    )
    
    card_setores = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.LOCATION_ON, size=20, color=ft.Colors.GREEN_400),
                    ft.Text("SETORES COM VAGAS DISPONÍVEIS", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    ft.Text("", size=11, color=ft.Colors.GREY_400),
                ]),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Container(
                    content=lista_setores,
                    bgcolor="#0A0E14",
                    border_radius=8,
                    padding=10,
                    height=200,
                ),
            ], spacing=10),
            padding=15,
            bgcolor="#1E1E2E",
            border_radius=10,
        ),
    )
    
    # Status
    status_container = ft.Container(
        content=status_text,
        padding=8,
    )
    
    # Conteúdo principal
    conteudo = ft.Column([
        ft.Container(height=20),
        ft.Row([
            ft.Icon(ft.Icons.ASSIGNMENT_IND, size=40, color=ft.Colors.BLUE_400),
            titulo_tela,
        ], alignment=ft.MainAxisAlignment.CENTER),
        ft.Container(height=5),
        subtitulo_tela,
        ft.Container(height=10),
        ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
        ft.Container(height=5),
        carregando_text,
        ft.Container(height=15),
        card_candidatos,
        ft.Container(height=15),
        card_setores,
        ft.Container(height=15),
        status_container,
        ft.Container(height=15),
        ft.Row([
            btn_voltar,
            btn_alocar,
        ], alignment=ft.MainAxisAlignment.CENTER, spacing=20),
        ft.Container(height=30),
    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO, expand=True)
    
    # =========================================================
    # INICIAR CARREGAMENTO
    # =========================================================
    carregar_dados()
    
    return ft.Container(content=conteudo, expand=True, padding=20, bgcolor="#0A0E14")