"""把 Pygame 輸入轉成簡單遊戲動作。"""
import pygame


def action_for(event: pygame.event.Event) -> str | None:
    if event.type == pygame.QUIT:
        return "quit"
    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
        return "back"
    if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
        return "advance_day"
    if event.type == pygame.KEYDOWN and event.key == pygame.K_d:
        return "toggle_diplomacy"
    if event.type == pygame.KEYDOWN and event.key == pygame.K_w:
        return "toggle_world_map"
    if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
        return "toggle_market"
    if event.type == pygame.KEYDOWN and event.key == pygame.K_t:
        return "toggle_technology"
    if event.type == pygame.KEYDOWN and event.key == pygame.K_F5:
        return "save_game"
    if event.type == pygame.KEYDOWN and event.key == pygame.K_F9:
        return "load_game"
    return None
