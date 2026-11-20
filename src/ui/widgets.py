"""簡單可重用按鈕。"""
import pygame


class Button:
    def __init__(self, rect: pygame.Rect, label: str):
        self.rect = rect
        self.label = label

    def draw(self, surface: pygame.Surface, font: pygame.font.Font, mouse_pos: tuple[int, int]) -> None:
        color = (94, 113, 88) if self.rect.collidepoint(mouse_pos) else (65, 79, 70)
        pygame.draw.rect(surface, color, self.rect, border_radius=7)
        pygame.draw.rect(surface, (190, 177, 135), self.rect, 2, border_radius=7)
        text = font.render(self.label, True, (244, 238, 218))
        surface.blit(text, text.get_rect(center=self.rect.center))

    def clicked(self, position: tuple[int, int]) -> bool:
        return self.rect.collidepoint(position)
