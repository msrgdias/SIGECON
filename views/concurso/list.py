# views/concurso/list.py
import flet as ft
from services.sistema_service import listar_concursos


def concurso_list(page, conn, set_content, atualizar_header_callback):
    
    def voltar():
        from views.dashboard import dashboard_view
        set_content(dashboard_view(page, conn, set_content, "Concurso"))
    
    def editar_concurso(e, id_concurso, nome_atual):
        # Diálogo para editar
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        # Buscar dados completos do concurso
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT DESCRICAO, TIPO, PONTO_CORTE, MULTIPLICADOR_VAGAS 
                FROM CONCURSO 
                WHERE ID_CONCURSO = ?
            """, (id_concurso,))
            row = cursor.fetchone()
            
            if row:
                descricao_atual = row[0] or ""
                grupo_atual = row[1] or ""
                ponto_corte_atual = row[2] if row[2] is not None else 50
                multiplicador_atual = row[3] if row[3] is not None else 3
            else:
                descricao_atual = nome_atual
                grupo_atual = ""
                ponto_corte_atual = 50
                multiplicador_atual = 3
        except Exception as ex:
            print(f"Erro ao buscar dados do concurso: {ex}")
            descricao_atual = nome_atual
            grupo_atual = ""
            ponto_corte_atual = 50
            multiplicador_atual = 3
        
        campo_descricao = ft.TextField(
            label="DESCRIÇÃO DO CONCURSO",
            value=descricao_atual,
            width=400,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
        )
        
        campo_grupo = ft.TextField(
            label="GRUPO",
            value=grupo_atual,
            width=400,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
        )
        
        campo_ponto_corte = ft.TextField(
            label="PONTO DE CORTE",
            value=str(ponto_corte_atual),
            width=210,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        
        campo_multiplicador = ft.TextField(
            label="MULTIPLICADOR DE VAGAS",
            value=str(multiplicador_atual),
            width=210,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        
        def fechar_overlay():
            page.overlay.remove(overlay_container)
            page.update()
        
        def salvar_edicao():
            nova_descricao = campo_descricao.value.strip()
            novo_grupo = campo_grupo.value.strip()
            
            if not nova_descricao:
                page.snack_bar = ft.SnackBar(ft.Text("❌ Descrição é obrigatória!"), bgcolor=ft.Colors.RED_400)
                page.snack_bar.open = True
                page.update()
                return
            
            try:
                ponto_corte = int(campo_ponto_corte.value) if campo_ponto_corte.value else 50
                multiplicador = int(campo_multiplicador.value) if campo_multiplicador.value else 3
            except ValueError:
                page.snack_bar = ft.SnackBar(ft.Text("❌ Valores numéricos inválidos!"), bgcolor=ft.Colors.RED_400)
                page.snack_bar.open = True
                page.update()
                return
            
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE CONCURSO 
                    SET DESCRICAO = ?, TIPO = ?, PONTO_CORTE = ?, MULTIPLICADOR_VAGAS = ?
                    WHERE ID_CONCURSO = ?
                """, (nova_descricao, novo_grupo, ponto_corte, multiplicador, id_concurso))
                conn.commit()
                
                fechar_overlay()
                carregar_lista()
                
                if atualizar_header_callback:
                    atualizar_header_callback(f"{id_concurso} - {nova_descricao}")
                
                page.snack_bar = ft.SnackBar(ft.Text("✅ Concurso atualizado!"), bgcolor=ft.Colors.GREEN_400)
                page.snack_bar.open = True
                page.update()
                
            except Exception as ex:
                print(f"Erro ao atualizar: {ex}")
                page.snack_bar = ft.SnackBar(ft.Text(f"❌ Erro: {str(ex)[:50]}"), bgcolor=ft.Colors.RED_400)
                page.snack_bar.open = True
                page.update()
        
        dialog_card = ft.Container(
            width=500,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.EDIT, size=32, color=ft.Colors.BLUE_400), 
                       ft.Text("EDITAR CONCURSO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                campo_descricao,
                ft.Container(height=10),
                campo_grupo,
                ft.Container(height=10),
                ft.Row([
                    campo_ponto_corte,
                    campo_multiplicador,
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=10),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay()),
                    ft.FilledButton("SALVAR", on_click=lambda ev: salvar_edicao(), bgcolor=ft.Colors.GREEN_400),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([dialog_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    # Buscar dados da tabela CONCURSO
    dados = []
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ID_CONCURSO, DESCRICAO, TIPO, PONTO_CORTE, MULTIPLICADOR_VAGAS
            FROM CONCURSO
            ORDER BY ID_CONCURSO
        """)
        dados = cursor.fetchall()
        print(f"✅ Concurso encontrados: {len(dados)}")
        for d in dados:
            print(f"   - ID: {d[0]}, Descrição: {d[1]}")
    except Exception as e:
        print(f"❌ Erro ao buscar concursos: {e}")
        dados = []
    
    # Construir tabela
    tabela = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)
    
    # Cabeçalho
    cabecalho = ft.Container(
        content=ft.Row([
            ft.Container(width=60, content=ft.Text("ID", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER)),
            ft.Container(expand=True, content=ft.Text("DESCRIÇÃO", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)),
            ft.Container(width=100, content=ft.Text("PONTO CORTE", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER)),
            ft.Container(width=150, content=ft.Text("MULTIPLICADOR", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER)),
            ft.Container(width=80, content=ft.Text("AÇÕES", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER)),
        ], spacing=10),
        padding=ft.Padding(12, 12, 12, 12),
        bgcolor="#2A2A3E",
        border_radius=8,
    )
    tabela.controls.append(cabecalho)
    
    def carregar_lista():
        nonlocal dados
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT ID_CONCURSO, DESCRICAO, TIPO, PONTO_CORTE, MULTIPLICADOR_VAGAS
                FROM CONCURSO
                ORDER BY ID_CONCURSO
            """)
            dados = cursor.fetchall()
            
            # Reconstruir linhas
            linhas = []
            for idx, row in enumerate(dados):
                id_concurso = row[0]
                descricao = row[1] if row[1] else "Sem descrição"
                ponto_corte = row[3] if row[3] is not None else 50
                multiplicador = row[4] if row[4] is not None else 3
                
                linha = ft.Container(
                    content=ft.Row([
                        ft.Container(width=60, content=ft.Text(str(id_concurso), size=12, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER)),
                        ft.Container(expand=True, content=ft.Text(descricao, size=12, color=ft.Colors.WHITE)),
                        ft.Container(width=100, content=ft.Text(str(ponto_corte), size=12, color=ft.Colors.GREEN_400, text_align=ft.TextAlign.CENTER)),
                        ft.Container(width=100, content=ft.Text(str(multiplicador), size=12, color=ft.Colors.AMBER_400, text_align=ft.TextAlign.CENTER)),
                        ft.Container(width=80, content=ft.IconButton(icon=ft.Icons.EDIT, icon_size=18, icon_color=ft.Colors.BLUE_400, on_click=lambda e, id_c=id_concurso, desc=descricao: editar_concurso(e, id_c, desc))),
                    ], spacing=10),
                    padding=ft.Padding(10, 10, 10, 10),
                    bgcolor="#252536" if idx % 2 == 0 else "#1E1E2E",
                    border_radius=5,
                )
                linhas.append(linha)
            
            # Remover linhas antigas (manter apenas cabeçalho)
            while len(tabela.controls) > 1:
                tabela.controls.pop()
            
            for linha in linhas:
                tabela.controls.append(linha)
            
            page.update()
            
        except Exception as e:
            print(f"Erro ao carregar lista: {e}")
    
    # Título
    titulo_tela = ft.Text("CADASTRO DE CONCURSOS", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Adicionar linhas iniciais
    for idx, row in enumerate(dados):
        id_concurso = row[0]
        descricao = row[1] if row[1] else "Sem descrição"
        ponto_corte = row[3] if len(row) > 3 and row[3] is not None else 50
        multiplicador = row[4] if len(row) > 4 and row[4] is not None else 3
        
        linha = ft.Container(
            content=ft.Row([
                ft.Container(width=60, content=ft.Text(str(id_concurso), size=12, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER)),
                ft.Container(expand=True, content=ft.Text(descricao, size=12, color=ft.Colors.WHITE)),
                ft.Container(width=100, content=ft.Text(str(ponto_corte), size=12, color=ft.Colors.GREEN_400, text_align=ft.TextAlign.CENTER)),
                ft.Container(width=100, content=ft.Text(str(multiplicador), size=12, color=ft.Colors.AMBER_400, text_align=ft.TextAlign.CENTER)),
                ft.Container(width=80, content=ft.IconButton(icon=ft.Icons.EDIT, icon_size=18, icon_color=ft.Colors.BLUE_400, on_click=lambda e, id_c=id_concurso, desc=descricao: editar_concurso(e, id_c, desc))),
            ], spacing=10),
            padding=ft.Padding(10, 10, 10, 10),
            bgcolor="#252536" if idx % 2 == 0 else "#1E1E2E",
            border_radius=5,
        )
        tabela.controls.append(linha)
    
    return ft.Container(
        content=ft.Column([
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.LIST_ALT, size=40, color=ft.Colors.BLUE_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=20),
            ft.Row([
                ft.IconButton(icon=ft.Icons.ARROW_BACK, icon_color=ft.Colors.BLUE_400, on_click=lambda e: voltar(), tooltip="Voltar"),
            ]),
            ft.Container(height=10),
            ft.Text(f"Total de concursos cadastrados: {len(dados)}", size=14, color=ft.Colors.GREY_400),
            ft.Container(height=20),
            tabela,
        ], expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )