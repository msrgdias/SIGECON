import flet as ft
from services.caderno_prova_service import (
    listar_cursos_por_nivel,
    listar_provas_por_nivel,
    verificar_caderno_existente,
    limpar_caderno_prova,
    gerar_caderno_prova,
    verificar_existencia_cadernos
)

def caderno_prova_view(page, conn, set_content, titulo_concurso):
    """Tela para geração de cadernos de prova"""
    
    # Buscar ID do concurso atual
    cursor = conn.cursor()
    cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO")
    id_concurso = cursor.fetchone()[0]
    
    # Buscar cursos e provas
    cursos = listar_cursos_por_nivel(conn, id_concurso)
    provas = listar_provas_por_nivel(conn, id_concurso)
    
    # Estado
    processando = False
    cadernos_existem = verificar_existencia_cadernos(conn, id_concurso)
    
    def mostrar_erro(mensagem):
        page.snack_bar = ft.SnackBar(ft.Text(f"❌ {mensagem}"), bgcolor=ft.Colors.RED_700, duration=3000)
        page.snack_bar.open = True
        page.update()
    
    def mostrar_sucesso(mensagem):
        page.snack_bar = ft.SnackBar(ft.Text(f"✓ {mensagem}"), bgcolor=ft.Colors.GREEN_700, duration=3000)
        page.snack_bar.open = True
        page.update()
    
    def mostrar_info(mensagem):
        page.snack_bar = ft.SnackBar(ft.Text(f"ℹ️ {mensagem}"), bgcolor=ft.Colors.BLUE_700, duration=3000)
        page.snack_bar.open = True
        page.update()
    
    def atualizar_interface():
        """Atualiza a interface baseado no estado dos cadernos"""
        nonlocal cadernos_existem
        cadernos_existem = verificar_existencia_cadernos(conn, id_concurso)
        
        btn_gerar.disabled = cadernos_existem
        btn_limpar.disabled = not cadernos_existem
        
        if cadernos_existem:
            btn_gerar.tooltip = "Cadernos já gerados. Use LIMPAR para gerar novos."
            btn_limpar.tooltip = "Limpar todos os cadernos gerados"
        else:
            btn_gerar.tooltip = "Gerar cadernos de prova para todos os cursos"
            btn_limpar.tooltip = "Nenhum caderno para limpar"
        
        page.update()
    
    def gerar_cadernos(e):
        nonlocal processando
        
        if processando:
            mostrar_info("Processamento em andamento...")
            return
        
        if cadernos_existem:
            mostrar_erro("Cadernos já foram gerados! Use LIMPAR CADERNOS primeiro.")
            return
        
        if not cursos:
            mostrar_erro("Nenhum curso encontrado para este concurso")
            return
        
        if not provas:
            mostrar_erro("Nenhuma prova cadastrada para este concurso")
            return
        
        processando = True
        btn_gerar.disabled = True
        btn_limpar.disabled = True
        progress_bar.visible = True
        page.update()
        
        try:
            total = gerar_caderno_prova(conn, id_concurso, cursos, provas)
            
            if total > 0:
                mostrar_sucesso(f"✓ {total} cadernos de prova gerados com sucesso!")
                atualizar_interface()
                atualizar_resumo()
            else:
                mostrar_erro("Nenhum caderno foi gerado")
        except Exception as ex:
            mostrar_erro(f"Erro ao gerar cadernos: {str(ex)[:100]}")
        finally:
            processando = False
            progress_bar.visible = False
            atualizar_interface()
            page.update()
    
    def limpar_cadernos(e):
        nonlocal processando
        
        print("=== CLICOU EM LIMPAR CADERNOS ===")
        
        if processando:
            mostrar_info("Processamento em andamento...")
            return
        
        if not cadernos_existem:
            mostrar_erro("Não há cadernos para limpar!")
            return
        
        # Criar overlay container igual ao usado em Setores e Provas
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        mensagem = "TEM CERTEZA QUE DESEJA LIMPAR TODOS OS CADERNOS DE PROVA?\n\n⚠️ ATENÇÃO: ESTA AÇÃO IRÁ REMOVER TODOS OS CADERNOS GERADOS!"
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), ft.Text("CONFIRMAR LIMPEZA", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=25),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda e: fechar_overlay(), style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                    ft.FilledButton("LIMPAR", on_click=lambda e: confirmar_limpeza(), bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        def fechar_overlay():
            page.overlay.remove(overlay_container)
            page.update()
        
        def confirmar_limpeza():
            nonlocal processando, cadernos_existem
            print("Confirmando limpeza...")
            
            processando = True
            btn_gerar.disabled = True
            btn_limpar.disabled = True
            progress_bar.visible = True
            fechar_overlay()
            page.update()
            
            try:
                # Executar a limpeza diretamente
                cursor = conn.cursor()
                cursor.execute("DELETE FROM CADERNO_PROVA WHERE ID_CONCURSO = ?", (id_concurso,))
                conn.commit()
                
                # Verificar se removeu
                cursor.execute("SELECT COUNT(*) FROM CADERNO_PROVA WHERE ID_CONCURSO = ?", (id_concurso,))
                count = cursor.fetchone()[0]
                
                if count == 0:
                    cadernos_existem = False
                    mostrar_sucesso("✓ TODOS OS CADERNOS DE PROVA FORAM REMOVIDOS!")
                    atualizar_resumo()
                    atualizar_interface()
                else:
                    mostrar_erro(f"Erro: Ainda existem {count} cadernos")
            except Exception as ex:
                print(f"Erro na limpeza: {ex}")
                mostrar_erro(f"Erro: {str(ex)[:100]}")
            finally:
                processando = False
                progress_bar.visible = False
                atualizar_interface()
                page.update()
        
        page.overlay.append(overlay_container)
        page.update()
    
    def atualizar_resumo():
        """Atualiza as informações de resumo"""
        resumo_texto.controls.clear()
        
        # Status
        if cadernos_existem:
            status_text = ft.Text("✓ CADERNOS GERADOS", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400)
        else:
            status_text = ft.Text("⏳ NENHUM CADERNO GERADO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE_400)
        
        resumo_texto.controls.append(status_text)
        resumo_texto.controls.append(ft.Divider(height=10, color=ft.Colors.TRANSPARENT))
        
        # Total de cursos
        resumo_texto.controls.append(ft.Text(f"📚 Total de Cursos: {len(cursos)}", size=13, color=ft.Colors.WHITE))
        
        # Cursos por nível
        niveis = {}
        for curso in cursos:
            nivel = curso[3] or "NÃO INFORMADO"
            if nivel not in niveis:
                niveis[nivel] = []
            niveis[nivel].append(curso)
        
        for nivel, cursos_list in sorted(niveis.items()):
            resumo_texto.controls.append(ft.Text(f"   • {nivel}: {len(cursos_list)} curso(s)", size=12, color=ft.Colors.BLUE_400))
        
        resumo_texto.controls.append(ft.Divider(height=5, color=ft.Colors.GREY_800))
        
        # Total de provas
        resumo_texto.controls.append(ft.Text(f"📝 Total de Provas: {len(provas)}", size=13, color=ft.Colors.WHITE))
        
        # Provas por nível
        provas_por_nivel = {}
        for prova in provas:
            nivel = prova[6] or "NÃO INFORMADO"
            if nivel not in provas_por_nivel:
                provas_por_nivel[nivel] = []
            provas_por_nivel[nivel].append(prova)
        
        for nivel, provas_list in sorted(provas_por_nivel.items()):
            resumo_texto.controls.append(ft.Text(f"   • {nivel}: {len(provas_list)} prova(s)", size=12, color=ft.Colors.GREEN_400))
        
        resumo_texto.controls.append(ft.Divider(height=5, color=ft.Colors.GREY_800))
        
        # Provas detalhadas
        resumo_texto.controls.append(ft.Text("📋 Provas Cadastradas:", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE))
        for prova in provas:
            nome = prova[1]
            nivel = prova[6]
            questoes = f"{prova[4]} a {prova[5]}"
            resumo_texto.controls.append(ft.Text(f"   • {nome} ({nivel}) - Questões: {questoes}", size=11, color=ft.Colors.GREY_400))
        
        page.update()
    
    # Layout da tela
    titulo_tela = ft.Text("GERAR CADERNO DE PROVA", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Texto de status
    status_text = ft.Text("", size=14, weight=ft.FontWeight.BOLD)
    
    # Card de resumo
    resumo_texto = ft.Column(spacing=5, scroll=ft.ScrollMode.AUTO)
    
    card_resumo = ft.Card(
        elevation=3,
        content=ft.Container(
            content=resumo_texto,
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=600,
            height=400,
        ),
    )
    
    # Barra de progresso
    progress_bar = ft.ProgressBar(width=400, visible=False)
    
    # Botões
    btn_gerar = ft.ElevatedButton(
        "GERAR CADERNOS",
        icon=ft.Icons.PLAY_ARROW,
        bgcolor=ft.Colors.BLUE_400,
        color=ft.Colors.WHITE,
        on_click=gerar_cadernos,
        width=200,
        height=45,
        disabled=cadernos_existem,
    )
    
    btn_limpar = ft.ElevatedButton(
        "LIMPAR CADERNOS",
        icon=ft.Icons.DELETE,
        bgcolor=ft.Colors.RED_400,
        color=ft.Colors.WHITE,
        on_click=limpar_cadernos,
        width=200,
        height=45,
        disabled=not cadernos_existem,
    )
    
    # Carregar resumo inicial
    atualizar_resumo()
    atualizar_interface()
    
    # Container principal
    conteudo_principal = ft.Column([
        ft.Container(height=20),
        ft.Row([ft.Icon(ft.Icons.BOOK, size=40, color=ft.Colors.BLUE_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
        ft.Container(height=10),
        ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
        ft.Container(height=20),
        ft.Row([card_resumo], alignment=ft.MainAxisAlignment.CENTER),
        ft.Container(height=20),
        ft.Row([progress_bar], alignment=ft.MainAxisAlignment.CENTER),
        ft.Container(height=15),
        ft.Row([btn_gerar, btn_limpar], alignment=ft.MainAxisAlignment.CENTER, spacing=10),
        ft.Container(height=15),
    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO)
    
    return ft.Container(
        content=conteudo_principal,
        expand=True,
    )