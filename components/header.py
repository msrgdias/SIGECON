# components/header.py
import flet as ft


class Header(ft.Container):
    """Cabeçalho da aplicação"""
    
    def __init__(self, page: ft.Page, titulo_concurso=None, on_menu_click=None):
        super().__init__()
        
        self.page = page
        self.titulo_concurso = titulo_concurso
        self.on_menu_click = on_menu_click
        
        self.height = 60
        self.bgcolor = "#1A1A2E"
        self.padding = ft.Padding(0, 0, 0, 0)
        self.margin = ft.Margin(0, 0, 0, 0)
        
        self.build_header()
    
    def build_header(self):
        """Constrói o cabeçalho"""
        
        # Botão de menu (três traços)
        self.menu_button = ft.IconButton(
            icon=ft.Icons.MENU,
            icon_size=24,
            icon_color=ft.Colors.WHITE,
            on_click=self.on_menu_click,
            tooltip="Menu",
        )
        
        # Título do concurso
        titulo_text = ft.Text(
            self.titulo_concurso if self.titulo_concurso else "SIGECON",
            size=16,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.WHITE,
        )
        
        # Conteúdo do cabeçalho
        self.content = ft.Row(
            [
                self.menu_button,
                ft.Container(width=10),
                titulo_text,
                ft.Container(expand=True),
                ft.Icon(ft.Icons.NOTIFICATIONS_NONE, size=20, color=ft.Colors.GREY_400),
                ft.Container(width=15),
                ft.CircleAvatar(
                    content=ft.Text("U", size=14, color=ft.Colors.WHITE),
                    bgcolor=ft.Colors.BLUE_400,
                    radius=16,
                ),
                ft.Container(width=15),
            ],
            alignment=ft.MainAxisAlignment.START,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        
        # Adicionar borda inferior
        self.border = ft.Border(bottom=ft.BorderSide(1, ft.Colors.GREY_800))