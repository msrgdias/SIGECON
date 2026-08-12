# views/processamentos/calculo_notas.py
import flet as ft
from services.calculo_notas_service import (
    calcular_notas_concurso,
    limpar_calculo_notas,
    verificar_existencia_calculo,
    obter_resumo_calculo,
    verificar_dados_para_calculo,
    obter_estatisticas_pre_calculo
)
from services.setor_service import obter_id_concurso_atual
import asyncio


def calculo_notas_view(page: ft.Page, conn, set_content, titulo_concurso):
    
    id_concurso = obter_id_concurso_atual(conn)
    status_text = ft.Text("", size=13)
    resumo_text = ft.Text("", size=12, color=ft.Colors.GREY_400)
    
    # Barra de progresso
    progress_bar = ft.ProgressBar(
        width=500,
        height=8,
        visible=False,
        bar_height=8,
        color=ft.Colors.BLUE_400,
        bgcolor=ft.Colors.GREY_800,
    )
    
    progress_text = ft.Text("", size=12, color=ft.Colors.BLUE_400)
    progress_percent = ft.Text("0%", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)
    
    # Container para o progresso
    progress_container = ft.Container(
        content=ft.Column([
            ft.Row([progress_bar, progress_percent], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            progress_text,
        ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        visible=False,
        padding=20,
        bgcolor="#2A2A3E",
        border_radius=10,
    )
    
    # Variáveis para controle
    processando = False
    
    def fechar_overlay(overlay):
        if overlay in page.overlay:
            page.overlay.remove(overlay)
            page.update()
    
    def mostrar_mensagem_aviso(mensagem):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        confirm_card = ft.Container(
            width=500,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), 
                       ft.Text("ATENÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), 
                                   bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    def mostrar_mensagem_sucesso(mensagem):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        confirm_card = ft.Container(
            width=500,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, size=32, color=ft.Colors.GREEN_400), 
                       ft.Text("SUCESSO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), 
                                   bgcolor=ft.Colors.GREEN_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    def mostrar_dialogo_confirmacao(titulo, mensagem, cor_icone, cor_botao, ao_confirmar):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        icon_color = ft.Colors.BLUE_400
        if cor_icone == ft.Icons.WARNING:
            icon_color = ft.Colors.ORANGE_400
        elif cor_icone == ft.Icons.CHECK_CIRCLE:
            icon_color = ft.Colors.GREEN_400
        elif cor_icone == ft.Icons.ERROR:
            icon_color = ft.Colors.RED_400
        
        confirm_card = ft.Container(
            width=500,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(cor_icone, size=32, color=icon_color), 
                       ft.Text(titulo, size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), 
                                     style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), 
                                     expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: [fechar_overlay(overlay_container), ao_confirmar()], 
                                   bgcolor=cor_botao, color=ft.Colors.WHITE, 
                                   style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    def atualizar_resumo():
        try:
            existe = verificar_existencia_calculo(conn, id_concurso)
            if existe:
                resumo = obter_resumo_calculo(conn, id_concurso)
                resumo_text.value = f"📊 {resumo['total_registros']} registros | {resumo['total_candidatos']} candidatos | {resumo['total_provas']} provas | Média: {resumo['media_geral']:.2f}"
                resumo_text.color = ft.Colors.GREEN_400
            else:
                resumo_text.value = "📊 Nenhum cálculo realizado ainda."
                resumo_text.color = ft.Colors.GREY_400
        except Exception as e:
            print(f"Erro ao atualizar resumo: {e}")
            resumo_text.value = "📊 Erro ao carregar resumo."
            resumo_text.color = ft.Colors.RED_400
        page.update()
    
    def verificar_e_executar_calculo(e):
        """Verifica se há dados suficientes antes de executar o cálculo"""
        nonlocal processando
        
        if processando:
            mostrar_mensagem_aviso("Processamento já em andamento!")
            return
        
        # Verificar dados
        verificacao = verificar_dados_para_calculo(conn, id_concurso)
        
        # Verificar se todas as tabelas têm dados
        dados_ok = (verificacao['candidato_respostas'] and 
                    verificacao['candidato_inscricao'] and 
                    verificacao['concurso_gabarito'] and 
                    verificacao['caderno_prova'] and 
                    verificacao['cursos'])
        
        if not dados_ok:
            # Montar mensagem de erro
            mensagem_erro = "⚠️ DADOS INSUFICIENTES PARA CALCULAR NOTAS!\n\n"
            for msg in verificacao['mensagens']:
                if msg.startswith("❌"):
                    mensagem_erro += f"\n{msg}"
            
            mensagem_erro += "\n\nPor favor, verifique se:\n"
            mensagem_erro += "• As respostas dos candidatos foram importadas\n"
            mensagem_erro += "• Os candidatos estão cadastrados\n"
            mensagem_erro += "• Os gabaritos das provas estão cadastrados\n"
            mensagem_erro += "• Os cadernos de prova estão configurados\n"
            mensagem_erro += "• Existem cursos com prova objetiva"
            
            mostrar_mensagem_aviso(mensagem_erro)
            return
        
        # Obter estatísticas para mostrar ao usuário
        stats = obter_estatisticas_pre_calculo(conn, id_concurso)
        
        mensagem_confirmacao = f"📊 DADOS ENCONTRADOS:\n\n"
        mensagem_confirmacao += f"• Respostas importadas: {stats['total_respostas']}\n"
        mensagem_confirmacao += f"• Candidatos cadastrados: {stats['total_candidatos']}\n"
        mensagem_confirmacao += f"• Cursos com prova objetiva: {stats['total_cursos_objetiva']}\n\n"
        mensagem_confirmacao += "Deseja calcular as notas de todos os candidatos?\n\n"
        mensagem_confirmacao += "Este processo pode levar alguns minutos."
        
        mostrar_dialogo_confirmacao(
            titulo="CONFIRMAR CÁLCULO",
            mensagem=mensagem_confirmacao,
            cor_icone=ft.Icons.CALCULATE,
            cor_botao=ft.Colors.GREEN_400,
            ao_confirmar=iniciar_calculo
        )
    
    def iniciar_calculo():
        nonlocal processando
        processando = True
        
        # Mostrar barra de progresso
        progress_container.visible = True
        progress_bar.value = 0
        progress_percent.value = "0%"
        progress_text.value = "⏳ Iniciando cálculo..."
        btn_calcular.disabled = True
        btn_limpar.disabled = True
        page.update()
        
        async def calcular_async():
            nonlocal processando
            try:
                def update_progress(percent, message):
                    progress_bar.value = percent / 100
                    progress_percent.value = f"{percent:.0f}%"
                    progress_text.value = message
                    page.update()
                
                loop = asyncio.get_running_loop()
                sucesso, mensagem, total = await loop.run_in_executor(
                    None,
                    lambda: calcular_notas_concurso(conn, id_concurso, update_progress)
                )
                
                progress_container.visible = False
                btn_calcular.disabled = False
                btn_limpar.disabled = False
                processando = False
                
                if sucesso:
                    atualizar_resumo()
                    mostrar_mensagem_sucesso(f"✅ Cálculo concluído!\n{mensagem}")
                else:
                    mostrar_mensagem_aviso(f"❌ Erro no cálculo!\n{mensagem}")
                page.update()
                
            except Exception as ex:
                progress_container.visible = False
                btn_calcular.disabled = False
                btn_limpar.disabled = False
                processando = False
                mostrar_mensagem_aviso(f"Erro: {str(ex)}")
                page.update()
        
        asyncio.create_task(calcular_async())
    
    def verificar_e_executar_limpeza(e):
        nonlocal processando
        
        if processando:
            mostrar_mensagem_aviso("Aguarde o cálculo atual terminar...")
            return
        
        # Verificar se existem cálculos para limpar
        existe = verificar_existencia_calculo(conn, id_concurso)
        
        if not existe:
            mostrar_mensagem_aviso("Não há cálculos de notas para remover!")
            return
        
        # Obter estatísticas para mostrar
        resumo = obter_resumo_calculo(conn, id_concurso)
        
        mensagem_confirmacao = f"📊 SERÃO REMOVIDOS:\n\n"
        mensagem_confirmacao += f"• {resumo['total_registros']} registros de desempenho\n"
        mensagem_confirmacao += f"• {resumo['total_candidatos']} candidatos\n"
        mensagem_confirmacao += f"• {resumo['total_provas']} provas\n\n"
        mensagem_confirmacao += "Tem certeza que deseja remover TODOS os cálculos de notas?\n\n"
        mensagem_confirmacao += "Esta ação não pode ser desfeita."
        
        mostrar_dialogo_confirmacao(
            titulo="CONFIRMAR LIMPEZA",
            mensagem=mensagem_confirmacao,
            cor_icone=ft.Icons.WARNING,
            cor_botao=ft.Colors.RED_400,
            ao_confirmar=iniciar_limpeza
        )
    
    def iniciar_limpeza():
        nonlocal processando
        processando = True
        
        progress_container.visible = True
        progress_bar.value = 0.5
        progress_percent.value = "50%"
        progress_text.value = "⏳ Removendo cálculos..."
        btn_calcular.disabled = True
        btn_limpar.disabled = True
        page.update()
        
        async def limpar_async():
            nonlocal processando
            try:
                loop = asyncio.get_running_loop()
                sucesso, mensagem = await loop.run_in_executor(
                    None,
                    lambda: limpar_calculo_notas(conn, id_concurso)
                )
                
                progress_container.visible = False
                btn_calcular.disabled = False
                btn_limpar.disabled = False
                processando = False
                
                if sucesso:
                    atualizar_resumo()
                    mostrar_mensagem_sucesso(f"✅ Limpeza concluída!\n{mensagem}")
                else:
                    mostrar_mensagem_aviso(f"❌ Erro na limpeza!\n{mensagem}")
                page.update()
                
            except Exception as ex:
                progress_container.visible = False
                btn_calcular.disabled = False
                btn_limpar.disabled = False
                processando = False
                mostrar_mensagem_aviso(f"Erro: {str(ex)}")
                page.update()
        
        asyncio.create_task(limpar_async())
    
    # Título
    titulo_tela = ft.Text("CALCULAR NOTAS", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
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
                    "📋 O sistema irá calcular as notas dos candidatos considerando:\n\n"
                    "• Gabarito oficial de cada prova\n"
                    "• Respostas dos candidatos\n"
                    "• PRESENTES (faltosos=1) e NÃO ELIMINADOS (eliminado=1) têm notas calculadas\n"
                    "• AUSENTES (faltosos=0) ou ELIMINADOS (eliminado=0) recebem nota zero\n"
                    "• Fórmula: (Acertos × Peso) / Total de Questões",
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
    
    # Card de progresso
    progress_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.HOURGLASS_EMPTY, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("PROCESSAMENTO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                progress_container,
            ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=650,
        ),
        visible=True,
    )
    
    # Card de resumo
    resumo_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=resumo_text,
            padding=15,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=550,
        ),
    )
    
    # Botões
    btn_calcular = ft.FilledButton(
        "CALCULAR NOTAS",
        icon=ft.Icons.CALCULATE,
        bgcolor=ft.Colors.GREEN_400,
        color=ft.Colors.WHITE,
        on_click=verificar_e_executar_calculo,
        width=220,
        height=45,
    )
    
    btn_limpar = ft.FilledButton(
        "LIMPAR CÁLCULOS",
        icon=ft.Icons.DELETE,
        bgcolor=ft.Colors.RED_400,
        color=ft.Colors.WHITE,
        on_click=verificar_e_executar_limpeza,
        width=220,
        height=45,
    )
    
    # Carregar resumo inicial
    atualizar_resumo()
    
    return ft.Container(
        content=ft.Column([
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.CALCULATE, size=40, color=ft.Colors.GREEN_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=30),
            info_card,
            ft.Container(height=20),
            progress_card,
            ft.Container(height=20),
            ft.Text("RESUMO", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=10),
            resumo_card,
            ft.Container(height=20),
            ft.Row([btn_calcular, btn_limpar], alignment=ft.MainAxisAlignment.CENTER, spacing=30),
            ft.Container(height=20),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO, expand=True),
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )