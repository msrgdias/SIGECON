# views/home.py
import flet as ft
from services.sistema_service import listar_concursos
from services.concurso_service import criar_concurso
import threading
import traceback


def HomeView(page, abrir_callback, conexao_base):
    
    dados = listar_concursos()
    dados = sorted(dados, key=lambda x: x[0], reverse=True)
    
    # =========================================================
    # MAPA: Usa o texto completo como chave (com tipo)
    # =========================================================
    mapa = {}
    for d in dados:
        chave = f"{d[0]} - {d[1]} ({d[2] if d[2] else 'CONCURSO'})"
        mapa[chave] = d[3]
    
    # =========================================================
    # DROPDOWN COM TAMANHO AJUSTADO
    # =========================================================
    dropdown = ft.Dropdown(
        label="Selecione o Concurso",
        hint_text="Clique aqui para escolher o concurso",
        options=[
            ft.dropdown.Option(f"{d[0]} - {d[1]} ({d[2] if d[2] else 'CONCURSO'})")
            for d in dados
        ],
        width=650,
        text_size=15,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        border_width=1.5,
        filled=True,
        content_padding=ft.Padding.symmetric(horizontal=20, vertical=15),  # CORRIGIDO
    )
    
    def abrir_concurso(e):
        if dropdown.value:
            abrir_callback(mapa[dropdown.value], dropdown.value)
    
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
            width=400,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), 
                    ft.Text("ATENÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
                ], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton(
                        "OK", 
                        on_click=lambda ev: fechar_overlay(overlay_container), 
                        bgcolor=ft.Colors.BLUE_400, 
                        color=ft.Colors.WHITE, 
                        expand=True
                    ),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([
            ft.Container(expand=True), 
            ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), 
            ft.Container(expand=True)
        ], expand=True)
        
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
            width=400,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.CHECK_CIRCLE, size=32, color=ft.Colors.GREEN_400), 
                    ft.Text("SUCESSO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
                ], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton(
                        "OK", 
                        on_click=lambda ev: fechar_overlay(overlay_container), 
                        bgcolor=ft.Colors.GREEN_400, 
                        color=ft.Colors.WHITE, 
                        expand=True
                    ),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([
            ft.Container(expand=True), 
            ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), 
            ft.Container(expand=True)
        ], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def recarregar_dropdown():
        """Recarrega a lista de concursos no dropdown"""
        try:
            novos_dados = listar_concursos()
            novos_dados = sorted(novos_dados, key=lambda x: x[0], reverse=True)
            
            dropdown.options.clear()
            dropdown.options = [
                ft.dropdown.Option(f"{d[0]} - {d[1]} ({d[2] if d[2] else 'CONCURSO'})")
                for d in novos_dados
            ]
            
            mapa.clear()
            for d in novos_dados:
                chave = f"{d[0]} - {d[1]} ({d[2] if d[2] else 'CONCURSO'})"
                mapa[chave] = d[3]
            
            dropdown.update()
            print("✅ Dropdown atualizado com sucesso")
        except Exception as e:
            print(f"❌ Erro ao recarregar dropdown: {e}")
            import traceback
            traceback.print_exc()
    
    def criar_concurso_click(e):
        if not conexao_base:
            mostrar_mensagem_aviso("Banco de dados base não disponível!")
            return
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        campo_id = ft.TextField(
            label="ID DO CONCURSO",
            hint_text="Digite o ID do concurso (ex: 181)",
            width=400,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
            focused_border_color=ft.Colors.BLUE_300,
            text_size=14,
        )
        
        campo_descricao = ft.TextField(
            label="DESCRIÇÃO (NOME DO CONCURSO)",
            hint_text="Ex: PREFEITURA MUNICIPAL DE SÃO JOSÉ DOS CORDEIROS",
            width=400,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
            focused_border_color=ft.Colors.BLUE_300,
            text_size=14,
        )
        
        dropdown_tipo = ft.Dropdown(
            label="TIPO DO CONCURSO",
            value="CONCURSO PÚBLICO",
            options=[
                ft.dropdown.Option("CONCURSO PÚBLICO", "CONCURSO PÚBLICO"),
                ft.dropdown.Option("PROCESSO SELETIVO", "PROCESSO SELETIVO"),
            ],
            width=400,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
            focused_border_color=ft.Colors.BLUE_300,
            text_size=14,
        )
        
        dialog_card = ft.Container(
            width=550,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.ADD_CIRCLE, size=40, color=ft.Colors.BLUE_400), 
                    ft.Text("CRIAR NOVO CONCURSO", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
                ], spacing=15, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Informe os dados do novo concurso:", size=13, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ft.Container(height=10),
                campo_id,
                campo_descricao,
                dropdown_tipo,
                ft.Container(height=10),
                ft.Text("O sistema criará automaticamente:", size=11, color=ft.Colors.BLUE_400),
                ft.Text("• Arquivo do banco de dados (.FDB)", size=10, color=ft.Colors.GREY_500),
                ft.Text("• Todas as tabelas necessárias", size=10, color=ft.Colors.GREY_500),
                ft.Text("• Registro na base de concursos", size=10, color=ft.Colors.GREY_500),
                ft.Container(height=15),
                ft.Row([
                    ft.OutlinedButton(
                        "CANCELAR", 
                        on_click=lambda ev: fechar_overlay(overlay_container), 
                        style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600)), 
                        expand=True
                    ),
                    ft.FilledButton(
                        "CRIAR", 
                        on_click=lambda ev: [fechar_overlay(overlay_container), confirmar_criacao(campo_id, campo_descricao, dropdown_tipo)], 
                        bgcolor=ft.Colors.GREEN_400, 
                        color=ft.Colors.WHITE, 
                        expand=True
                    ),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([
            ft.Container(expand=True), 
            ft.Row([dialog_card], alignment=ft.MainAxisAlignment.CENTER), 
            ft.Container(expand=True)
        ], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def confirmar_criacao(campo_id, campo_descricao, dropdown_tipo):
        try:
            id_concurso = int(campo_id.value.strip())
            if id_concurso <= 0:
                campo_id.error_text = "ID deve ser um número positivo!"
                campo_id.update()
                return
        except ValueError:
            campo_id.error_text = "Digite um número válido para o ID!"
            campo_id.update()
            return
        
        descricao = campo_descricao.value.strip()
        tipo = dropdown_tipo.value
        
        if not descricao:
            campo_descricao.error_text = "Informe a descrição do concurso!"
            campo_descricao.update()
            return
        
        # Mostrar loading
        loading_overlay = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.7, ft.Colors.BLACK),
            visible=True,
        )
        
        loading_card = ft.Container(
            width=350,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.ProgressRing(width=40, height=40, stroke_width=4)], alignment=ft.MainAxisAlignment.CENTER),
                ft.Text("AGUARDE...", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Criando banco de dados e estruturas...", size=12, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        loading_overlay.content = ft.Column([
            ft.Container(expand=True),
            ft.Row([loading_card], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(expand=True),
        ], expand=True)
        
        page.overlay.append(loading_overlay)
        page.update()
        
        def criar():
            try:
                print("🔄 Iniciando criação do concurso...")
                sucesso, mensagem = criar_concurso(conexao_base, id_concurso, descricao, tipo)
                print(f"✅ Criação concluída: sucesso={sucesso}, mensagem={mensagem}")
                
                def finalizar():
                    print("🔄 Finalizando - removendo loading overlay...")
                    fechar_overlay(loading_overlay)
                    
                    if sucesso:
                        print("🔄 Recarregando dropdown...")
                        recarregar_dropdown()
                        print("🔄 Mostrando mensagem de sucesso...")
                        mostrar_mensagem_sucesso(mensagem)
                    else:
                        print(f"🔄 Mostrando mensagem de erro: {mensagem}")
                        mostrar_mensagem_aviso(mensagem)
                    print("✅ Finalização concluída")
                
                page.run_thread(finalizar)
                
            except Exception as e:
                print(f"❌ Erro na criação: {e}")
                traceback.print_exc()
                
                def tratar_erro():
                    fechar_overlay(loading_overlay)
                    mostrar_mensagem_aviso(f"Erro: {str(e)}")
                
                page.run_thread(tratar_erro)
        
        threading.Thread(target=criar, daemon=True).start()
    
    return ft.Container(
        expand=True,
        bgcolor="#0A0E14",
        content=ft.Column(
            [
                ft.Container(height=60),
                ft.Icon(ft.Icons.SCHOOL, size=80, color=ft.Colors.BLUE_400),
                ft.Container(height=10),
                ft.Text("SIGECON", size=54, weight="bold", color=ft.Colors.BLUE_400),
                ft.Text("Sistema de Gerenciamento de Concursos", size=18, color=ft.Colors.GREY_300),
                ft.Container(height=40),
                ft.Container(
                    width=700,
                    padding=40,
                    bgcolor="#1E1E2E",
                    border_radius=20,
                    border=ft.Border(
                        top=ft.BorderSide(1, ft.Colors.BLUE_400),
                        bottom=ft.BorderSide(1, ft.Colors.BLUE_400),
                        left=ft.BorderSide(1, ft.Colors.BLUE_400),
                        right=ft.BorderSide(1, ft.Colors.BLUE_400)
                    ),
                    content=ft.Column([
                        ft.Text(
                            "Selecione um Concurso", 
                            size=22, 
                            weight="bold",
                            color=ft.Colors.WHITE,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                        dropdown,
                        ft.Divider(height=15, color=ft.Colors.TRANSPARENT),
                        ft.FilledButton(
                            "Abrir Concurso", 
                            on_click=abrir_concurso,
                            width=450,
                            height=45,
                            bgcolor="#0F3460",
                            color=ft.Colors.WHITE,
                            icon=ft.Icons.ARROW_FORWARD,
                        ),
                        ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                        ft.TextButton(
                            "CRIAR CONCURSO", 
                            on_click=criar_concurso_click,
                            style=ft.ButtonStyle(
                                color=ft.Colors.GREY_400,
                                text_style=ft.TextStyle(size=12),
                            ),
                        ),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )