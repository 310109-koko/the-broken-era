"""Pygame 主迴圈與畫面狀態管理。"""
import random
from pathlib import Path
import pygame
from . import state
from .city import City
from .buildings import construct, building_at, upgrade
from .countries import create_world
from .diplomacy import player_diplomatic_action
from .economy import MarketState, trade
from .events import resolve_event, roll_daily_event
from .input_handler import action_for
from .npc import advance_nations
from .time_system import advance_day
from .technology import advance_research, start_research
from .save_system import SaveFormatError, load_game as load_saved_game, save_game
from .world import create_map
from .ui.menu import MenuView
from .ui.map_view import MapView


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("失序紀元 The Broken Era")
        self.screen = pygame.display.set_mode((1200, 640))
        self.clock = pygame.time.Clock()
        # 使用系統字型避免依賴未提供的字型資產；支援繁體中文的系統會自動選用。
        self.font = pygame.font.SysFont("microsoftjhenghei,notosanstc,cjk", 22)
        self.small_font = pygame.font.SysFont("microsoftjhenghei,notosanstc,cjk", 18)
        self.title_font = pygame.font.SysFont("microsoftjhenghei,notosanstc,cjk", 54, bold=True)
        self.menu = MenuView()
        self.map_view = MapView()
        self.city = City()
        self.world = create_world()
        self.market = MarketState()
        self.tiles = create_map()
        self.rng = random.Random(2026)
        self.save_path = Path("saves/ash-city.json")
        self.message = "選建築，再點符合地形的地圖格。"
        self.screen_state = state.MENU

    def run(self) -> None:
        # while 主迴圈負責收集輸入、更新狀態與繪圖，直到玩家離開。
        while self.screen_state != state.RUNNING:
            # for 迴圈逐一處理本幀收到的事件，讓每個按鍵與滑鼠操作都能更新遊戲狀態。
            for event in pygame.event.get():
                self._handle_event(event)
            self._draw()
            pygame.display.flip()
            self.clock.tick(60)
        pygame.quit()

    def _handle_event(self, event: pygame.event.Event) -> None:
        action = action_for(event)
        if action == "quit":
            self.screen_state = state.RUNNING
        elif self.screen_state == state.PLAYING:
            if action == "back":
                self.screen_state = state.MENU
            elif action == "advance_day":
                if self.map_view.pending_event:
                    self.message = "請先選擇事件處置，再推進下一日。"
                    return
                advance_day(self.city, self.rng)
                research_message = advance_research(self.city)
                if research_message:
                    self.city.last_report.append(research_message)
                    self.message = research_message
                self.market.update(self.city.resources)
                if not research_message:
                    self.message = self.city.last_report[0] if self.city.last_report else "新的一天開始了。"
                pending_event = roll_daily_event(self.city, self.rng, self.world)
                if pending_event:
                    self.map_view.set_pending_event(pending_event)
                    self.message = f"事件發生：{pending_event.title}。請選擇處置。"
                if (self.city.day - 1) % 7 == 0:
                    nation_log = advance_nations(self.world, self.city.resources.get("糧食", 0), self.rng)
                    if nation_log:
                        self.city.last_report.append(nation_log[0])
                        if not pending_event:
                            self.message = nation_log[0]
            elif action == "save_game":
                try:
                    save_game(self.save_path, self.city, self.world, self.market,
                              self.rng, self.map_view.pending_event)
                    self.message = f"已存檔：{self.save_path}。"
                except (OSError, ValueError) as error:
                    self.message = f"存檔失敗：{error}"
            elif action == "load_game":
                try:
                    loaded = load_saved_game(self.save_path)
                    self.city, self.world, self.market = loaded.city, loaded.world, loaded.market
                    self.rng.setstate(loaded.rng_state)
                    self.map_view.set_pending_event(loaded.pending_event)
                    self.map_view.world_tiles = None
                    self.map_view.selected = None
                    self.map_view.selected_country = None
                    self.map_view.diplomacy_mode = False
                    self.map_view.market_mode = False
                    self.map_view.world_map_mode = False
                    self.map_view.technology_mode = False
                    self.message = f"已讀取王都存檔：第 {self.city.day} 日。"
                except (OSError, SaveFormatError) as error:
                    self.message = f"讀檔失敗：{error}"
            elif action == "toggle_diplomacy":
                self.map_view.toggle_diplomacy()
                self.message = "已切換外交面板。" if self.map_view.diplomacy_mode else "已返回城市面板。"
            elif action == "toggle_world_map":
                self.map_view.toggle_world_map()
                self.message = "已開啟世界疆域圖。" if self.map_view.world_map_mode else "已返回城市地圖。"
            elif action == "toggle_market":
                self.map_view.toggle_market()
                self.message = "已開啟市場面板。" if self.map_view.market_mode else "已返回城市面板。"
            elif action == "toggle_technology":
                self.map_view.toggle_technology()
                self.message = "已開啟學院研究面板。" if self.map_view.technology_mode else "已返回城市面板。"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                result = self.map_view.click(event.pos, self.tiles, self.world)
                if result:
                    self._handle_map_action(result)
        elif self.screen_state == state.MENU and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            result = self.menu.click(event.pos)
            if result == "start":
                self.screen_state = state.PLAYING
            elif result == "quit":
                self.screen_state = state.RUNNING

    def _draw(self) -> None:
        if self.screen_state == state.MENU:
            self.menu.draw(self.screen, self.title_font, self.font)
        elif self.screen_state == state.PLAYING:
            self.map_view.draw(self.screen, self.font, self.small_font,
                               self.city, self.tiles, self.message, self.world, self.market)

    def _handle_map_action(self, result: dict[str, object]) -> None:
        """處理 UI 傳回的意圖；城市規則留在遊戲系統模組執行。"""
        action = result["action"]
        if action == "build_mode":
            self.message = f"選定{result['kind']}，再點地圖選址。"
        elif action == "construct":
            kind = str(result["kind"])
            x, y = result["tile"]
            town_center = (len(self.tiles[0]) // 2, len(self.tiles) // 2)
            if (x, y) == town_center:
                self.message = "城鎮中心保留作為城市核心，請選擇周圍地圖格。"
                return
            _, self.message = construct(
                kind, (x, y), self.tiles[y][x], self.city.buildings, self.city.resources,
                self.city.technology_modifiers,
            )
            if self.message.startswith("已在地圖"):
                self.map_view.clear_build_mode()
        elif action == "upgrade":
            building = building_at(self.city.buildings, self.map_view.selected) if self.map_view.selected else None
            if building is None:
                self.message = "請先選取一棟已建建築。"
            else:
                _, self.message = upgrade(building, self.city.resources, self.city.technology_modifiers)
        elif action == "change_defense":
            postures = ("日常", "警戒", "戒備")
            current = postures.index(self.city.defense_posture)
            self.city.defense_posture = postures[(current + 1) % len(postures)]
            self.message = f"防務姿態調整為{self.city.defense_posture}；較高戒備會增加軍需消耗。"
        elif action == "select_tile":
            x, y = result["tile"]
            building = building_at(self.city.buildings, (x, y))
            self.message = (f"{building.kind} Lv.{building.level}，可使用升級按鈕。"
                            if building else f"地形：{self.tiles[y][x]}。")
        elif action == "select_country":
            self.message = f"已選取{result['nation']}，可選擇外交行動。"
        elif action == "select_region":
            region = result["tile"]
            details = [f"疆域：{region.owner}", f"地形：{region.terrain}"]
            if region.resource:
                details.append(f"資源：{region.resource}")
            if region.city:
                details.append(f"城市：{region.city}")
            self.message = "；".join(details)
        elif action == "diplomacy":
            nation_name = result.get("nation")
            if nation_name is None:
                self.message = "請先選取一個國家。"
            else:
                self.message = player_diplomatic_action(self.world, str(nation_name), str(result["kind"]))
        elif action == "market_trade":
            nation = None
            # for 迴圈依外交選取結果找到貿易對象，再由經濟系統處理資源和黃金雙向結算。
            for candidate in self.world.nations:
                if candidate.name == self.map_view.selected_country:
                    nation = candidate
                    break
            if nation is None:
                self.message = "請先在外交面板選擇貿易對象。"
            else:
                _, self.message = trade(
                    self.city, self.world, nation, str(result["resource"]), 10,
                    str(result["direction"]), self.market,
                )
        elif action == "resolve_event":
            event = self.map_view.pending_event
            if event is None:
                self.message = "目前沒有待處理事件。"
            else:
                resolved, self.message = resolve_event(self.city, event, str(result["option"]))
                if resolved:
                    self.city.last_report.insert(0, self.message)
                    self.map_view.set_pending_event(None)
        elif action == "start_research":
            _, self.message = start_research(self.city, str(result["technology"]))
