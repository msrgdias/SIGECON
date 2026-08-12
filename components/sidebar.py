# components/sidebar.py
import flet as ft
from views.dashboard import dashboard_view
from views.concurso.list import concurso_list
from views.candidato.list import candidato_list
from views.cargo.list import cargo_list
from views.relatorio.inscricoes_homologadas import inscricoes_homologadas_view
from views.relatorio.concorrencia import concorrencia_view
from views.relatorio.cargos_cadastrados import cargos_cadastrados_view
from views.relatorio.atendimento_especial import atendimento_especial_view
from views.relatorio.candidatos_pcd import candidatos_pcd_relatorio_view
from views.relatorio.capa_prova import capa_prova_view
from views.processamentos.candidatos_pcd import candidatos_pcd_view
from views.cadastro.setor.list import setor_list
from views.processamentos.locais_prova import locais_prova_view
from views.relatorio.mapa_setor import mapa_setor_view
from views.relatorio.lista_parede import lista_parede_view
from views.relatorio.lista_presenca import lista_presenca_view
from views.cadastro.gabarito import gabarito_view
from views.relatorio.gabarito import gabarito_relatorio_view
from views.cadastro.prova import provas_view
from views.processamentos.caderno_prova import caderno_prova_view
from views.processamentos.atendimento_especial import atendimento_especial_view as atendimento_especial_processamento
from views.cadastro.atendimento_tipo import atendimento_tipo_view
from views.relatorio.distribuicao_provas import distribuicao_provas_view
from views.processamentos.calculo_notas import calculo_notas_view
from views.processamentos.criterios_desempate import criterios_desempate_view
from views.processamentos.classificacao import classificacao_view
from views.relatorio.resultado_prova import resultado_prova_view
from views.relatorio.mapa_notas import mapa_notas_view
from views.conferencia.view import conferencia_view
from views.processamentos.candidatos_pratica_titulos import candidatos_pratica_titulos_view
from views.processamentos.digitacao_notas import digitacao_notas_view
from views.relatorio.resultado_prova_pratica_titulos import resultado_prova_pratica_titulos_view
from views.relatorio.resultado_final import resultado_final_view
from views.integracao.importar_candidatos_cargos import importar_candidatos_cargos_view
from views.integracao.importar_teleform import importar_teleform_view
from views.integracao.exportar_dados import exportar_dados_view
from views.relatorio.etiqueta_carteira import etiqueta_carteira_view
from views.integracao.folha_respostas import folha_respostas_view
from views.relatorio.lista_atendimento_especial import lista_atendimento_especial_view
from views.relatorio.geracao_arquivo_csv import geracao_arquivo_csv_view
from views.relatorio.geracao_arquivo_xls import geracao_arquivo_xls_view
from views.processamentos.alocacao_individual import alocacao_individual_view
from views.relatorio.geracao_xls_candidatos import geracao_xls_candidatos_view

def Sidebar(page: ft.Page, conn, set_content, voltar, titulo_concurso="", atualizar_header_callback=None):
    
    # =========================================================
    # VERIFICAÇÃO DE SEGURANÇA - Garantir que set_content é uma função
    # =========================================================
    if set_content is None:
        print("❌ ERRO: set_content é None no Sidebar! Criando fallback...")
        def fallback_set_content(content):
            print(f"⚠️ Fallback acionado para carregar: {type(content)}")
            page.controls.clear()
            page.add(content)
            page.update()
        set_content = fallback_set_content

    # Controle de submenus principais
    cadastro_expanded = ft.Ref[ft.Column]()
    relatorios_expanded = ft.Ref[ft.Column]()
    processamentos_expanded = ft.Ref[ft.Column]()
    integracao_expanded = ft.Ref[ft.Column]()
    
    # Controles de submenus de relatórios
    lista_expanded = ft.Ref[ft.Column]()
    analise_expanded = ft.Ref[ft.Column]()
    publicacao_expanded = ft.Ref[ft.Column]()
    geracao_arquivos_expanded = ft.Ref[ft.Column]()  # NOVO
    
    # Controles de submenus de processamentos
    atendimento_expanded = ft.Ref[ft.Column]()
    provas_expanded = ft.Ref[ft.Column]()
    resultados_expanded = ft.Ref[ft.Column]()
    provas_complementares_expanded = ft.Ref[ft.Column]()
    
    # Controles de submenus de integração
    importacao_expanded = ft.Ref[ft.Column]()
    exportacao_expanded = ft.Ref[ft.Column]()
    teleform_expanded = ft.Ref[ft.Column]()
    
    # Extrair nome do concurso para exibição (sem o ID)
    nome_concurso_exibicao = titulo_concurso.split(' - ')[1] if ' - ' in titulo_concurso else titulo_concurso
    
    # =========================================================
    # FUNÇÃO SECRETA PARA ACESSAR A TELA DE CONFERÊNCIA
    # =========================================================
    def abrir_conferencia(e=None):
        """Abre a tela secreta de conferência"""
        set_content(conferencia_view(page, conn, set_content, titulo_concurso))
    
    def toggle_cadastro(e):
        if relatorios_expanded.current and relatorios_expanded.current.visible:
            relatorios_expanded.current.visible = False
        if processamentos_expanded.current and processamentos_expanded.current.visible:
            processamentos_expanded.current.visible = False
        if integracao_expanded.current and integracao_expanded.current.visible:
            integracao_expanded.current.visible = False
        if cadastro_expanded.current:
            cadastro_expanded.current.visible = not cadastro_expanded.current.visible
        page.update()
    
    def toggle_relatorios(e):
        if cadastro_expanded.current and cadastro_expanded.current.visible:
            cadastro_expanded.current.visible = False
        if processamentos_expanded.current and processamentos_expanded.current.visible:
            processamentos_expanded.current.visible = False
        if integracao_expanded.current and integracao_expanded.current.visible:
            integracao_expanded.current.visible = False
        if relatorios_expanded.current:
            relatorios_expanded.current.visible = not relatorios_expanded.current.visible
        page.update()
    
    def toggle_processamentos(e):
        if cadastro_expanded.current and cadastro_expanded.current.visible:
            cadastro_expanded.current.visible = False
        if relatorios_expanded.current and relatorios_expanded.current.visible:
            relatorios_expanded.current.visible = False
        if integracao_expanded.current and integracao_expanded.current.visible:
            integracao_expanded.current.visible = False
        if processamentos_expanded.current:
            processamentos_expanded.current.visible = not processamentos_expanded.current.visible
        page.update()
    
    def toggle_integracao(e):
        if cadastro_expanded.current and cadastro_expanded.current.visible:
            cadastro_expanded.current.visible = False
        if relatorios_expanded.current and relatorios_expanded.current.visible:
            relatorios_expanded.current.visible = False
        if processamentos_expanded.current and processamentos_expanded.current.visible:
            processamentos_expanded.current.visible = False
        if integracao_expanded.current:
            integracao_expanded.current.visible = not integracao_expanded.current.visible
        page.update()
    
    def toggle_lista(e):
        if analise_expanded.current and analise_expanded.current.visible:
            analise_expanded.current.visible = False
        if publicacao_expanded.current and publicacao_expanded.current.visible:
            publicacao_expanded.current.visible = False
        if lista_expanded.current:
            lista_expanded.current.visible = not lista_expanded.current.visible
        page.update()
    
    def toggle_analise(e):
        if lista_expanded.current and lista_expanded.current.visible:
            lista_expanded.current.visible = False
        if publicacao_expanded.current and publicacao_expanded.current.visible:
            publicacao_expanded.current.visible = False
        if analise_expanded.current:
            analise_expanded.current.visible = not analise_expanded.current.visible
        page.update()
    
    def toggle_publicacao(e):
        if lista_expanded.current and lista_expanded.current.visible:
            lista_expanded.current.visible = False
        if analise_expanded.current and analise_expanded.current.visible:
            analise_expanded.current.visible = False
        if publicacao_expanded.current:
            publicacao_expanded.current.visible = not publicacao_expanded.current.visible
        page.update()
    
    # =========================================================
    # FUNÇÃO TOGGLE PARA GERAÇÃO DE ARQUIVOS
    # =========================================================
    def toggle_geracao_arquivos(e):
        if geracao_arquivos_expanded.current:
            geracao_arquivos_expanded.current.visible = not geracao_arquivos_expanded.current.visible
        page.update()
    
    # =========================================================
    # FUNÇÕES TOGGLE PARA SUBMENUS DE PROCESSAMENTOS
    # =========================================================
    
    def toggle_atendimento(e):
        if provas_expanded.current and provas_expanded.current.visible:
            provas_expanded.current.visible = False
        if resultados_expanded.current and resultados_expanded.current.visible:
            resultados_expanded.current.visible = False
        if provas_complementares_expanded.current and provas_complementares_expanded.current.visible:
            provas_complementares_expanded.current.visible = False
        if atendimento_expanded.current:
            atendimento_expanded.current.visible = not atendimento_expanded.current.visible
        page.update()
    
    def toggle_provas(e):
        if atendimento_expanded.current and atendimento_expanded.current.visible:
            atendimento_expanded.current.visible = False
        if resultados_expanded.current and resultados_expanded.current.visible:
            resultados_expanded.current.visible = False
        if provas_complementares_expanded.current and provas_complementares_expanded.current.visible:
            provas_complementares_expanded.current.visible = False
        if provas_expanded.current:
            provas_expanded.current.visible = not provas_expanded.current.visible
        page.update()
    
    def toggle_resultados(e):
        if atendimento_expanded.current and atendimento_expanded.current.visible:
            atendimento_expanded.current.visible = False
        if provas_expanded.current and provas_expanded.current.visible:
            provas_expanded.current.visible = False
        if provas_complementares_expanded.current and provas_complementares_expanded.current.visible:
            provas_complementares_expanded.current.visible = False
        if resultados_expanded.current:
            resultados_expanded.current.visible = not resultados_expanded.current.visible
        page.update()
    
    def toggle_provas_complementares(e):
        if atendimento_expanded.current and atendimento_expanded.current.visible:
            atendimento_expanded.current.visible = False
        if provas_expanded.current and provas_expanded.current.visible:
            provas_expanded.current.visible = False
        if resultados_expanded.current and resultados_expanded.current.visible:
            resultados_expanded.current.visible = False
        if provas_complementares_expanded.current:
            provas_complementares_expanded.current.visible = not provas_complementares_expanded.current.visible
        page.update()
    
    # =========================================================
    # FUNÇÕES TOGGLE PARA SUBMENUS DE INTEGRAÇÃO
    # =========================================================
    
    def toggle_importacao(e):
        if exportacao_expanded.current and exportacao_expanded.current.visible:
            exportacao_expanded.current.visible = False
        if teleform_expanded.current and teleform_expanded.current.visible:
            teleform_expanded.current.visible = False
        if importacao_expanded.current:
            importacao_expanded.current.visible = not importacao_expanded.current.visible
        page.update()
    
    def toggle_exportacao(e):
        if importacao_expanded.current and importacao_expanded.current.visible:
            importacao_expanded.current.visible = False
        if teleform_expanded.current and teleform_expanded.current.visible:
            teleform_expanded.current.visible = False
        if exportacao_expanded.current:
            exportacao_expanded.current.visible = not exportacao_expanded.current.visible
        page.update()
    
    def toggle_teleform(e):
        if importacao_expanded.current and importacao_expanded.current.visible:
            importacao_expanded.current.visible = False
        if exportacao_expanded.current and exportacao_expanded.current.visible:
            exportacao_expanded.current.visible = False
        if teleform_expanded.current:
            teleform_expanded.current.visible = not teleform_expanded.current.visible
        page.update()
    
    def mostrar_mensagem(mensagem):
        page.snack_bar = ft.SnackBar(ft.Text(mensagem))
        page.snack_bar.open = True
        page.update()
    
    # =========================================================
    # FUNÇÕES DE CRIAÇÃO DE ITENS
    # =========================================================
    
    def criar_item_submenu(texto, icone, acao):
        return ft.Container(
            content=ft.Row([
                ft.Icon(icone, size=18, color=ft.Colors.GREY_500),
                ft.Text(texto, size=13, color=ft.Colors.GREY_400),
            ]),
            padding=ft.Padding(55, 8, 0, 8),
            on_click=acao,
            ink=True,
            border_radius=8,
        )
    
    def criar_item_submenu_nivel2(texto, icone, acao):
        return ft.Container(
            content=ft.Row([
                ft.Icon(icone, size=16, color=ft.Colors.GREY_600),
                ft.Text(texto, size=12, color=ft.Colors.GREY_500),
            ]),
            padding=ft.Padding(75, 6, 0, 6),
            on_click=acao,
            ink=True,
            border_radius=8,
        )
    
    def criar_item_submenu_nivel3(texto, icone, acao):
        return ft.Container(
            content=ft.Row([
                ft.Icon(icone, size=14, color=ft.Colors.GREY_600),
                ft.Text(texto, size=11, color=ft.Colors.GREY_500),
            ]),
            padding=ft.Padding(95, 5, 0, 5),
            on_click=acao,
            ink=True,
            border_radius=8,
        )
    
    def criar_item_menu(texto, icone, acao):
        return ft.Container(
            content=ft.Row([
                ft.Icon(icone, size=20, color=ft.Colors.BLUE_400),
                ft.Text(texto, size=15, weight=ft.FontWeight.W_500, color=ft.Colors.WHITE),
            ]),
            padding=ft.Padding(15, 15, 15, 15),
            on_click=acao,
            ink=True,
            border_radius=8,
        )
    
    def criar_item_menu_com_submenu(texto, icone, acao_toggle):
        return ft.Container(
            content=ft.Row([
                ft.Icon(icone, size=20, color=ft.Colors.GREEN_400),
                ft.Text(texto, size=15, weight=ft.FontWeight.W_500, color=ft.Colors.WHITE),
                ft.Icon(ft.Icons.ARROW_DROP_DOWN, size=20, color=ft.Colors.GREY_400),
            ]),
            padding=ft.Padding(15, 15, 15, 15),
            on_click=acao_toggle,
            ink=True,
        )
    
    # Submenu de Cadastro
    submenu_cadastro = ft.Column(
        [
            criar_item_submenu("Concurso", ft.Icons.LIST_ALT, 
                              lambda e: set_content(concurso_list(page, conn, set_content, atualizar_header_callback))),
            criar_item_submenu("Candidatos", ft.Icons.PERSON, 
                              lambda e: set_content(candidato_list(page, conn, set_content))),
            criar_item_submenu("Cargos", ft.Icons.WORK, 
                              lambda e: set_content(cargo_list(page, conn, set_content))),
            criar_item_submenu("Tipos de Atendimento Especial", ft.Icons.ACCESSIBILITY_NEW, 
                              lambda e: set_content(atendimento_tipo_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu("Setores", ft.Icons.LOCATION_ON, 
                              lambda e: set_content(setor_list(page, conn, set_content))),
            criar_item_submenu("Gabaritos", ft.Icons.QUESTION_ANSWER, 
                              lambda e: set_content(gabarito_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu("Provas", ft.Icons.QUIZ, 
                              lambda e: set_content(provas_view(page, conn, set_content, titulo_concurso))),                                          
        ],
        spacing=5,
        visible=False,
        ref=cadastro_expanded,
    )
    
    # Submenu de Integração - IMPORTACAO
    submenu_importacao = ft.Column(
        [
            criar_item_submenu_nivel2("Candidatos/Cargos", ft.Icons.CLOUD_DOWNLOAD, 
                            lambda e: set_content(importar_candidatos_cargos_view(page, conn, set_content, titulo_concurso))),
        ],
        spacing=5,
        visible=False,
        ref=importacao_expanded,
    )
    
    # Submenu de Integração - EXPORTACAO
    submenu_exportacao = ft.Column(
        [
            criar_item_submenu_nivel2("Exportar Dados", ft.Icons.UPLOAD_FILE, 
                            lambda e: set_content(exportar_dados_view(page, conn, set_content, titulo_concurso))),
        ],
        spacing=5,
        visible=False,
        ref=exportacao_expanded,
    )
    
    # Submenu de Integração - TELEFORM
    submenu_teleform = ft.Column(
        [
            criar_item_submenu_nivel2("Folha de Respostas", ft.Icons.ASSIGNMENT, 
                            lambda e: set_content(folha_respostas_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Importar Respostas Candidatos", ft.Icons.UPLOAD_FILE, 
                            lambda e: set_content(importar_teleform_view(page, conn, set_content, titulo_concurso))),
        ],
        spacing=5,
        visible=False,
        ref=teleform_expanded,
    )
    
    # Submenu de Integração (pai)
    submenu_integracao = ft.Column(
        [
            criar_item_submenu("Importação", ft.Icons.CLOUD_DOWNLOAD, toggle_importacao),
            submenu_importacao,
            criar_item_submenu("Exportação", ft.Icons.UPLOAD_FILE, toggle_exportacao),
            submenu_exportacao,
            criar_item_submenu("TeleForm", ft.Icons.QUEUE, toggle_teleform),
            submenu_teleform,
        ],
        spacing=5,
        visible=False,
        ref=integracao_expanded,
    )
    
    # Submenu LISTAS (dentro de Relatórios)
    submenu_listas = ft.Column(
        [
            criar_item_submenu_nivel2("Lista de Parede", ft.Icons.LIST_ALT, 
                                lambda e: set_content(lista_parede_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Lista de Presença", ft.Icons.CHECKLIST, 
                                lambda e: set_content(lista_presenca_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Lista de Atendimento Especial", ft.Icons.ACCESSIBILITY_NEW,
                                lambda e: set_content(lista_atendimento_especial_view(page, conn, set_content, titulo_concurso))),                                
            criar_item_submenu_nivel2("Capa de Prova", ft.Icons.ARTICLE, 
                                lambda e: set_content("capa_prova")),        
            criar_item_submenu_nivel2("Etiqueta de Carteira", ft.Icons.LOCAL_PRINT_SHOP, 
                                lambda e: set_content(etiqueta_carteira_view(page, conn, set_content, titulo_concurso))),                                                        
        ],
        spacing=5,
        visible=False,
        ref=lista_expanded,
    )
    
    # Submenu ANÁLISE (dentro de Relatórios)
    submenu_analise = ft.Column(
        [
            criar_item_submenu_nivel2("Cargos Cadastrados", ft.Icons.LIST_ALT, 
                                lambda e: set_content(cargos_cadastrados_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Atendimento Especial", ft.Icons.ACCESSIBILITY, 
                                lambda e: set_content(atendimento_especial_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Mapa de Setores", ft.Icons.MAP, 
                                lambda e: set_content(mapa_setor_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Distribuição de Provas", ft.Icons.GRID_VIEW, 
                                lambda e: set_content(distribuicao_provas_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Mapa de Notas", ft.Icons.BAR_CHART, 
                                lambda e: set_content(mapa_notas_view(page, conn, set_content, titulo_concurso))),
        ],
        spacing=5,
        visible=False,
        ref=analise_expanded,
    )
    
    # Submenu PUBLICAÇÃO (dentro de Relatórios)
    submenu_publicacao = ft.Column(
        [
            criar_item_submenu_nivel2("Inscrições Homologadas", ft.Icons.ASSIGNMENT, 
                                lambda e: set_content(inscricoes_homologadas_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Candidatos PCD", ft.Icons.ACCESSIBILITY_NEW, 
                                lambda e: set_content(candidatos_pcd_relatorio_view(page, conn, set_content, titulo_concurso))),                                
            criar_item_submenu_nivel2("Concorrência", ft.Icons.BAR_CHART, 
                                lambda e: set_content(concorrencia_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Gabaritos", ft.Icons.GRADE, 
                                lambda e: set_content(gabarito_relatorio_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Resultado Prova Objetiva", ft.Icons.INSERT_CHART, 
                                lambda e: set_content(resultado_prova_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Resultado Prova Prática/Títulos", ft.Icons.SPORTS_SCORE, 
                                lambda e: set_content(resultado_prova_pratica_titulos_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Resultado Final", ft.Icons.ASSESSMENT, 
                                lambda e: set_content(resultado_final_view(page, conn, set_content, titulo_concurso))),
        ],
        spacing=5,
        visible=False,
        ref=publicacao_expanded,
    )
    
    # Submenu GERAÇÃO DE ARQUIVOS (dentro de Relatórios)
    submenu_geracao_arquivos = ft.Column(
        [
            criar_item_submenu_nivel2("Arquivo CSV (TCE)", ft.Icons.FILE_DOWNLOAD, 
                                lambda e: set_content(geracao_arquivo_csv_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Planilha XLS (Resultados)", ft.Icons.TABLE_CHART, 
                                lambda e: set_content(geracao_arquivo_xls_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Planilha XLS (Dados Candidatos)", ft.Icons.TABLE_CHART, 
                                lambda e: set_content(geracao_xls_candidatos_view(page, conn, set_content, titulo_concurso))),                                
        ],
        spacing=5,
        visible=False,
        ref=geracao_arquivos_expanded,
    )
    
    # Submenu de Relatórios (com submenus)
    submenu_relatorios = ft.Column(
        [
            criar_item_submenu("Materiais de Aplicação", ft.Icons.LIST, toggle_lista),
            submenu_listas,
            criar_item_submenu("Análises de Dados", ft.Icons.ANALYTICS, toggle_analise),
            submenu_analise,
            criar_item_submenu("Publicações", ft.Icons.PRINT, toggle_publicacao),
            submenu_publicacao,
            criar_item_submenu("Geração de Arquivos", ft.Icons.FOLDER_OPEN, toggle_geracao_arquivos),  # NOVO
            submenu_geracao_arquivos,  # NOVO
        ],
        spacing=5,
        visible=False,
        ref=relatorios_expanded,
    )
    
    # =========================================================
    # SUBMENU ATENDIMENTO (dentro de Processamentos)
    # =========================================================
    submenu_atendimento = ft.Column(
        [
            criar_item_submenu_nivel2("Atendimento Especial", ft.Icons.ACCESSIBILITY, 
                                lambda e: set_content(atendimento_especial_processamento(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Candidatos PCD", ft.Icons.ACCESSIBILITY_NEW, 
                                lambda e: set_content(candidatos_pcd_view(page, conn, set_content, titulo_concurso))),
        ],
        spacing=5,
        visible=False,
        ref=atendimento_expanded,
    )
    
    # =========================================================
    # SUBMENU PROVAS (dentro de Processamentos)
    # =========================================================
    submenu_provas = ft.Column(
        [
            criar_item_submenu_nivel2("Gerar Locais de Prova", ft.Icons.LOCATION_ON, 
                                lambda e: set_content(locais_prova_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Alocação Individual", ft.Icons.ASSIGNMENT_IND, 
                                lambda e: set_content(alocacao_individual_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Gerar Caderno de Prova", ft.Icons.MENU_BOOK, 
                                lambda e: set_content(caderno_prova_view(page, conn, set_content, titulo_concurso))),
        ],
        spacing=5,
        visible=False,
        ref=provas_expanded,
    )
    
    # =========================================================
    # SUBMENU RESULTADOS (dentro de Processamentos)
    # =========================================================
    submenu_resultados = ft.Column(
        [
            criar_item_submenu_nivel2("Processamento de Notas", ft.Icons.CALCULATE, 
                                lambda e: set_content(calculo_notas_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Regras de Desempate", ft.Icons.SCALE, 
                                lambda e: set_content(criterios_desempate_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Gerar Classificação", ft.Icons.ASSIGNMENT, 
                                lambda e: set_content(classificacao_view(page, conn, set_content, titulo_concurso))),
        ],
        spacing=5,
        visible=False,
        ref=resultados_expanded,
    )
    
    # =========================================================
    # SUBMENU PROVAS COMPLEMENTARES (dentro de Processamentos)
    # =========================================================
    submenu_provas_complementares = ft.Column(
        [
            criar_item_submenu_nivel2("Convocação", ft.Icons.SPORTS_SCORE, 
                                lambda e: set_content(candidatos_pratica_titulos_view(page, conn, set_content, titulo_concurso))),
            criar_item_submenu_nivel2("Lançar Notas", ft.Icons.EDIT_NOTE, 
                                lambda e: set_content(digitacao_notas_view(page, conn, set_content, titulo_concurso))),
        ],
        spacing=5,
        visible=False,
        ref=provas_complementares_expanded,
    )
    
    # Submenu de Processamentos (com submenus organizados)
    submenu_processamentos = ft.Column(
        [
            criar_item_submenu("Atendimento", ft.Icons.ACCESSIBILITY, toggle_atendimento),
            submenu_atendimento,
            criar_item_submenu("Provas", ft.Icons.MENU_BOOK, toggle_provas),
            submenu_provas,
            criar_item_submenu("Resultados", ft.Icons.BAR_CHART, toggle_resultados),
            submenu_resultados,
            criar_item_submenu("Prova (Prática/Títulos)", ft.Icons.SPORTS_SCORE, toggle_provas_complementares),
            submenu_provas_complementares,
        ],
        spacing=5,
        visible=False,
        ref=processamentos_expanded,
    )
    
    # =========================================================
    # CABEÇALHO DA SIDEBAR - Logo com acesso à conferência
    # =========================================================
    
    logo_container = ft.GestureDetector(
        content=ft.Container(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.SCHOOL, size=28, color=ft.Colors.BLUE_400),
                    ft.Text("SIGECON", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            padding=ft.Padding(15, 20, 15, 20),
            border=ft.Border(bottom=ft.BorderSide(1, ft.Colors.GREY_800)),
        ),
        on_double_tap=abrir_conferencia,
    )
    
    # =========================================================
    # RETORNO DO SIDEBAR
    # =========================================================
    
    return ft.Container(
        width=280,
        bgcolor="#1E1E2E",
        border_radius=ft.BorderRadius(top_left=0, top_right=12, bottom_left=0, bottom_right=12),
        content=ft.Column([
            logo_container,
            
            ft.Container(
                content=ft.Column([
                    criar_item_menu("Dashboard", ft.Icons.DASHBOARD, 
                                   lambda e: set_content(dashboard_view(page, conn, set_content, titulo_concurso))),
                    
                    ft.Divider(height=1, color=ft.Colors.GREY_800),
                    
                    ft.Container(
                        content=ft.Row([
                            ft.Icon(ft.Icons.FOLDER, size=20, color=ft.Colors.BLUE_400),
                            ft.Text("Cadastro", size=15, weight=ft.FontWeight.W_500, color=ft.Colors.WHITE),
                            ft.Icon(ft.Icons.ARROW_DROP_DOWN, size=20, color=ft.Colors.GREY_400),
                        ]),
                        padding=ft.Padding(15, 15, 15, 15),
                        on_click=toggle_cadastro,
                        ink=True,
                    ),
                    submenu_cadastro,
                    
                    ft.Divider(height=1, color=ft.Colors.GREY_800),
                    
                    ft.Container(
                        content=ft.Row([
                            ft.Icon(ft.Icons.BAR_CHART, size=20, color=ft.Colors.GREEN_400),
                            ft.Text("Relatórios", size=15, weight=ft.FontWeight.W_500, color=ft.Colors.WHITE),
                            ft.Icon(ft.Icons.ARROW_DROP_DOWN, size=20, color=ft.Colors.GREY_400),
                        ]),
                        padding=ft.Padding(15, 15, 15, 15),
                        on_click=toggle_relatorios,
                        ink=True,
                    ),
                    submenu_relatorios,
                    
                    ft.Divider(height=1, color=ft.Colors.GREY_800),
                    
                    ft.Container(
                        content=ft.Row([
                            ft.Icon(ft.Icons.SETTINGS, size=20, color=ft.Colors.PURPLE_400),
                            ft.Text("Processamentos", size=15, weight=ft.FontWeight.W_500, color=ft.Colors.WHITE),
                            ft.Icon(ft.Icons.ARROW_DROP_DOWN, size=20, color=ft.Colors.GREY_400),
                        ]),
                        padding=ft.Padding(15, 15, 15, 15),
                        on_click=toggle_processamentos,
                        ink=True,
                    ),
                    submenu_processamentos,
                    
                    ft.Divider(height=1, color=ft.Colors.GREY_800),
                    
                    ft.Container(
                        content=ft.Row([
                            ft.Icon(ft.Icons.SYNC, size=20, color=ft.Colors.CYAN_400),
                            ft.Text("Integração", size=15, weight=ft.FontWeight.W_500, color=ft.Colors.WHITE),
                            ft.Icon(ft.Icons.ARROW_DROP_DOWN, size=20, color=ft.Colors.GREY_400),
                        ]),
                        padding=ft.Padding(15, 15, 15, 15),
                        on_click=toggle_integracao,
                        ink=True,
                    ),
                    submenu_integracao,
                    
                    ft.Container(expand=True),
                    
                    # Informações do concurso atual (rodapé)
                    ft.Container(
                        content=ft.Column([
                            ft.Divider(color=ft.Colors.GREY_800),
                            ft.Container(
                                content=ft.Row([
                                    ft.Icon(ft.Icons.SCHOOL, size=16, color=ft.Colors.GREY_500),
                                    ft.Text(nome_concurso_exibicao[:35] if nome_concurso_exibicao else "Nenhum concurso", 
                                           size=11, color=ft.Colors.GREY_500),
                                ], spacing=8),
                                padding=ft.Padding(12, 12, 12, 12),
                            ),
                        ], spacing=0),
                    ),
                    
                    ft.Divider(height=1, color=ft.Colors.GREY_800),
                    
                    ft.Container(
                        content=ft.Row([
                            ft.Icon(ft.Icons.ARROW_BACK, size=20, color=ft.Colors.ORANGE_400),
                            ft.Text("Voltar", size=15, weight=ft.FontWeight.W_500, color=ft.Colors.WHITE),
                        ]),
                        padding=ft.Padding(15, 15, 15, 15),
                        on_click=lambda e: voltar(),
                        ink=True,
                    ),
                ], spacing=5, expand=True),
                expand=True,
            ),
            
        ], spacing=0, expand=True),
    )