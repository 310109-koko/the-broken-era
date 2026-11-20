"""主選單畫面。"""
import pygame
from .widgets import Button


class MenuView:
    def __init__(self):
        self.start_button = Button(pygame.Rect(480, 310, 240, 54), "開始治理")
        self.quit_button = Button(pygame.Rect(480, 382, 240, 54), "離開遊戲")

    def draw(self, surface: pygame.Surface, title_font: pygame.font.Font, font: pygame.font.Font) -> None:
        surface.fill((25, 31, 34))
        title = title_font.render("失序紀元", True, (224, 208, 164))
        subtitle = font.render("THE BROKEN ERA  ·  單機策略經營 RPG", True, (185, 190, 177))
        surface.blit(title, title.get_rect(center=(600, 190)))
        surface.blit(subtitle, subtitle.get_rect(center=(600, 245)))
        mouse = pygame.mouse.get_pos()
        self.start_button.draw(surface, font, mouse)
        self.quit_button.draw(surface, font, mouse)

    def click(self, position: tuple[int, int]) -> str | None:
        if self.start_button.clicked(position):
            return "start"
        if self.quit_button.clicked(position):
            return "quit"
        return None
