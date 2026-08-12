# views/concurso/view.py
import flet as ft
from components.sidebar import Sidebar
from views.dashboard.view import dashboard_view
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
from views.integracao.importar_candidatos_cargos import importar_candidatos_cargos_view
from views.integracao.importar_teleform import importar_teleform_view


class ConcursoView:
    """View principal do concurso com sidebar e conteúdo"""
    
    def __init__(self, page: ft.Page, conn, set_content, voltar_home):
        self.page = page
        self.conn = conn
        self.set_content = set_content
        self.voltar_home = voltar_home
        self.current_view = "dashboard"
        self.sidebar = None
        self.content_container = None
        self.titulo_concurso = None
        self._views_map = None
    
    def get_concurso_titulo(self):
        """Obtém o título do concurso atual"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT ID_CONCURSO, DESCRICAO FROM CONCURSO ROWS 1")
            row = cursor.fetchone()
            if row:
                self.titulo_concurso = f"{row[0]} - {row[1]}"
                return self.titulo_concurso
        except Exception as e:
            print(f"Erro ao obter título do concurso: {e}")
        self.titulo_concurso = "Concurso"
        return self.titulo_concurso
    
    def get_view_by_route(self, route):
        """Retorna a view correspondente à rota"""
        titulo = self.get_concurso_titulo()
        
        if self._views_map is None:
            self._views_map = {
                "dashboard": lambda: dashboard_view(self.page, self.conn, self.set_content, titulo),
                "concurso_list": lambda: concurso_list(self.page, self.conn, self.set_content, None),
                "candidato_list": lambda: candidato_list(self.page, self.conn, self.set_content),
                "cargo_list": lambda: cargo_list(self.page, self.conn, self.set_content),
                "atendimento_tipo": lambda: atendimento_tipo_view(self.page, self.conn, self.set_content, titulo),
                "setor_list": lambda: setor_list(self.page, self.conn, self.set_content),
                "gabarito": lambda: gabarito_view(self.page, self.conn, self.set_content, titulo),
                "provas": lambda: provas_view(self.page, self.conn, self.set_content, titulo),
                "lista_parede": lambda: lista_parede_view(self.page, self.conn, self.set_content, titulo),
                "lista_presenca": lambda: lista_presenca_view(self.page, self.conn, self.set_content, titulo),
                "capa_prova": lambda: capa_prova_view(self.page, self.conn, self.set_content, titulo),
                "cargos_cadastrados": lambda: cargos_cadastrados_view(self.page, self.conn, self.set_content, titulo),
                "atendimento_especial": lambda: atendimento_especial_view(self.page, self.conn, self.set_content, titulo),
                "candidatos_pcd": lambda: candidatos_pcd_relatorio_view(self.page, self.conn, self.set_content, titulo),
                "mapa_setor": lambda: mapa_setor_view(self.page, self.conn, self.set_content, titulo),
                "distribuicao_provas": lambda: distribuicao_provas_view(self.page, self.conn, self.set_content, titulo),
                "mapa_notas": lambda: mapa_notas_view(self.page, self.conn, self.set_content, titulo),
                "inscricoes_homologadas": lambda: inscricoes_homologadas_view(self.page, self.conn, self.set_content, titulo),
                "concorrencia": lambda: concorrencia_view(self.page, self.conn, self.set_content, titulo),
                "gabarito_relatorio": lambda: gabarito_relatorio_view(self.page, self.conn, self.set_content, titulo),
                "resultado_prova": lambda: resultado_prova_view(self.page, self.conn, self.set_content, titulo),
                "resultado_prova_pratica_titulos": lambda: resultado_prova_pratica_titulos_view(self.page, self.conn, self.set_content, titulo),
                "atendimento_especial_processamento": lambda: atendimento_especial_processamento(self.page, self.conn, self.set_content, titulo),
                "candidatos_pcd_processamento": lambda: candidatos_pcd_view(self.page, self.conn, self.set_content, titulo),
                "locais_prova": lambda: locais_prova_view(self.page, self.conn, self.set_content, titulo),
                "caderno_prova": lambda: caderno_prova_view(self.page, self.conn, self.set_content, titulo),
                "calculo_notas": lambda: calculo_notas_view(self.page, self.conn, self.set_content, titulo),
                "criterios_desempate": lambda: criterios_desempate_view(self.page, self.conn, self.set_content, titulo),
                "classificacao": lambda: classificacao_view(self.page, self.conn, self.set_content, titulo),
                "candidatos_pratica_titulos": lambda: candidatos_pratica_titulos_view(self.page, self.conn, self.set_content, titulo),
                "digitacao_notas": lambda: digitacao_notas_view(self.page, self.conn, self.set_content, titulo),
                "importar_candidatos_cargos": lambda: importar_candidatos_cargos_view(self.page, self.conn, self.set_content, titulo),
                "importar_teleform": lambda: importar_teleform_view(self.page, self.conn, self.set_content, titulo),
                "conferencia": lambda: conferencia_view(self.page, self.conn, self.set_content, titulo),
            }
        
        if route in self._views_map:
            return self._views_map[route]()
        return None
    
    def on_menu_click(self, route_or_view):
        """Gerencia cliques no menu - aceita tanto rota string quanto view direta"""
        
        # Se for uma view diretamente (Container), atualiza o conteúdo
        if not isinstance(route_or_view, str):
            if self.content_container:
                self.content_container.content = route_or_view
                self.content_container.update()
            return
        
        self.current_view = route_or_view
        
        if route_or_view == "sair":
            self.voltar_home()
            return
        
        self.update_content()
    
    def update_content(self):
        """Atualiza apenas o conteúdo, mantendo a sidebar"""
        new_content = self.get_view_by_route(self.current_view)
        
        if new_content is None:
            new_content = ft.Container(
                content=ft.Column([
                    ft.Icon(ft.Icons.CONSTRUCTION, size=80, color=ft.Colors.ORANGE_400),
                    ft.Text(f"Em desenvolvimento: {self.current_view}", size=20, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                expand=True,
            )
        
        if self.content_container:
            self.content_container.content = new_content
            self.content_container.update()
    
    def build(self):
        """Constrói e retorna a view completa"""
        titulo_concurso = self.get_concurso_titulo()
        
        self.sidebar = Sidebar(
            page=self.page,
            conn=self.conn,
            set_content=self.on_menu_click,
            voltar=self.voltar_home,
            titulo_concurso=titulo_concurso,
            atualizar_header_callback=None
        )
        
        self.content_container = ft.Container(
            content=self.get_view_by_route("dashboard"),
            expand=True,
            padding=20,
            bgcolor="#0A0E14",
        )
        
        main_container = ft.Row(
            [
                self.sidebar,
                self.content_container,
            ],
            spacing=0,
            expand=True,
        )
       
        return main_container