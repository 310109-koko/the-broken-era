"""地圖、城市資訊、建造與升級操作介面。"""
import pygame
from ..buildings import ACTIVE_BUILDINGS, building_at
from ..city import City
from ..countries import WorldDiplomacy
from ..diplomacy import relation_label
from ..economy import MarketState, TRADEABLE_RESOURCES
from ..events import GameEvent
from ..population import house_capacity
from ..region_map import PLAYER_REGION, WorldTile, create_world_map
from ..resources import display_amount
from ..technology import TECHNOLOGIES
from ..world import COLORS
from .widgets import Button


class MapView:
    def __init__(self):
        self.selected: tuple[int, int] | None = None
        self.build_mode: str | None = None
        self.diplomacy_mode = False
        self.world_map_mode = False
        self.market_mode = False
        self.technology_mode = False
        self.pending_event: GameEvent | None = None
        self.event_buttons: list[Button] = []
        self.selected_country: str | None = None
        self.selected_world_tile: tuple[int, int] | None = None
        self.world_tiles: list[list[WorldTile]] | None = None
        self.tile_size = 64
        self.origin = (54, 145)
        self.build_buttons: dict[str, Button] = {}
        # for 迴圈依建築規格建立操作按鈕，讓畫面選項和可建造資料維持一致。
        for index, (kind, spec) in enumerate(ACTIVE_BUILDINGS.items()):
            column, row = index % 2, index // 2
            x, y = 697 + column * 220, 386 + row * 34
            # 生成式迴圈將該建築各項成本縮寫成按鈕文字，玩家可直接比較建造門檻。
            costs = " ".join(f"{key[:1]}{display_amount(value)}" for key, value in spec.costs.items())
            self.build_buttons[kind] = Button(pygame.Rect(x, y, 210, 30), f"{kind}  {costs}")
        self.defense_button = Button(pygame.Rect(697, 523, 430, 30), "切換防務姿態")
        self.upgrade_button = Button(pygame.Rect(697, 558, 430, 30), "升級選取建築")
        self.trade_button = Button(pygame.Rect(697, 514, 136, 38), "建立貿易")
        self.alliance_button = Button(pygame.Rect(844, 514, 136, 38), "提議同盟")
        self.hostile_button = Button(pygame.Rect(991, 514, 136, 38), "宣告敵對")
        self.market_buttons: dict[tuple[str, str], Button] = {}
        # 巢狀 for 為每種可交易物資建立買入/賣出按鈕，讓 UI 操作直接對應交易方向。
        for index, resource in enumerate(TRADEABLE_RESOURCES):
            y = 242 + index * 53
            self.market_buttons[(resource, "buy")] = Button(pygame.Rect(916, y, 96, 34), "買入 10")
            self.market_buttons[(resource, "sell")] = Button(pygame.Rect(1020, y, 106, 34), "賣出 10")
        self.technology_buttons = {
            name: Button(pygame.Rect(697, 258 + index * 82, 430, 34), f"研究：{name}")
            for index, name in enumerate(TECHNOLOGIES)
        }

    def draw(self, surface: pygame.Surface, font: pygame.font.Font, small_font: pygame.font.Font,
             city: City, tiles: list[list[str]], message: str, world: WorldDiplomacy,
             market: MarketState) -> None:
        surface.fill((29, 36, 35))
        pygame.draw.rect(surface, (42, 51, 49), (30, 24, 1140, 82), border_radius=8)
        self._text(surface, font, f"{city.name}  ·  第 {city.day} 日", (52, 39), (239, 226, 193))
        tab_name = ("外交" if self.diplomacy_mode else "市場" if self.market_mode
                    else "學院" if self.technology_mode
                    else "世界" if self.world_map_mode else "城市")
        self._text(surface, small_font,
                   f"空白鍵：結算一天  |  W：世界圖 D：外交 M：市場 T：研究 | F5：存檔 F9：讀檔 | Esc：返回",
                   (54, 76), (190, 198, 183))

        if self.world_map_mode:
            self._draw_world_map(surface, small_font, world)
        else:
            self._draw_city_map(surface, small_font, city, tiles)

        panel = pygame.Rect(680, 145, 468, 475)
        pygame.draw.rect(surface, (42, 51, 49), panel, border_radius=8)
        if self.diplomacy_mode:
            self._draw_diplomacy_panel(surface, font, small_font, world, message)
        elif self.market_mode:
            self._draw_market_panel(surface, small_font, city, world, market, message)
        elif self.technology_mode:
            self._draw_technology_panel(surface, small_font, city, message)
        elif self.world_map_mode:
            self._draw_world_panel(surface, small_font, message, world)
        else:
            self._draw_city_panel(surface, small_font, city, tiles, message)

        # 每日結算摘要在地圖上緣顯示，說明口糧、人口變化或建築停工原因。
        if city.last_report:
            self._text(surface, small_font, " · ".join(city.last_report[:2])[:55],
                       (360, 113), (193, 203, 180))
        if self.pending_event:
            self._draw_event_overlay(surface, font, small_font)

    def set_pending_event(self, event: GameEvent | None) -> None:
        self.pending_event = event
        self.event_buttons = []
        if event:
            # for 迴圈依事件選項建立按鈕，玩家的選擇會回傳事件模型結算。
            for index, option in enumerate(event.options):
                self.event_buttons.append(Button(pygame.Rect(300, 350 + index * 52, 600, 42), option.label))

    def _draw_event_overlay(self, surface: pygame.Surface, font: pygame.font.Font,
                            small_font: pygame.font.Font) -> None:
        event = self.pending_event
        if event is None:
            return
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill((8, 10, 8, 205))
        surface.blit(shade, (0, 0))
        card = pygame.Rect(220, 132, 760, 396)
        pygame.draw.rect(surface, (34, 40, 34), card, border_radius=12)
        pygame.draw.rect(surface, (190, 166, 106), card, 2, border_radius=12)
        self._text(surface, font, event.title, (260, 164), (241, 220, 170))
        # 逐字累積事件說明並在超過卡片寬度時換行，避免繁體中文敘述超出面板。
        lines: list[str] = []
        line = ""
        for character in event.description:
            candidate = line + character
            if small_font.size(candidate)[0] > 670 and line:
                lines.append(line)
                line = character
            else:
                line = candidate
        if line:
            lines.append(line)
        for index, text in enumerate(lines[:3]):
            self._text(surface, small_font, text, (260, 218 + index * 25), (218, 215, 196))
        self._text(surface, small_font, "選擇一項處置；資源不足時可改選其他方案。",
                   (260, 308), (186, 192, 174))
        mouse = pygame.mouse.get_pos()
        # for 迴圈繪製可用處置，讓事件持續等待玩家作出明確決定。
        for button in self.event_buttons:
            button.draw(surface, small_font, mouse)

    def _draw_technology_panel(self, surface: pygame.Surface, small_font: pygame.font.Font,
                               city: City, message: str) -> None:
        self._text(surface, small_font, "學院研究", (702, 158), (224, 208, 164))
        if city.active_research:
            self._text(surface, small_font,
                       f"研究中：{city.active_research}　尚需 {city.research_days_remaining} 日",
                       (702, 190), (247, 220, 133))
        else:
            self._text(surface, small_font, "選擇一項研究；研究會在每日結算時推進。",
                       (702, 190), (190, 198, 183))
        mouse = pygame.mouse.get_pos()
        # for 迴圈展示科技效果、研究成本與完成狀態，讓研究選擇有清楚的取捨資訊。
        for index, (name, spec) in enumerate(TECHNOLOGIES.items()):
            y = 215 + index * 82
            status = ("已完成" if name in city.researched_technologies else
                      f"{spec.days} 日　·　" + "　".join(
                          f"{resource} {display_amount(amount)}" for resource, amount in spec.costs.items()
                      ))
            self._text(surface, small_font, f"{name}　{status}"[:43], (702, y), (235, 232, 215))
            self._text(surface, small_font, spec.description, (702, y + 21), (190, 198, 183))
            self.technology_buttons[name].draw(surface, small_font, mouse)
        self._text(surface, small_font, message[:34], (702, 594), (236, 218, 166))

    def _draw_city_map(self, surface: pygame.Surface, small_font: pygame.font.Font,
                       city: City, tiles: list[list[str]]) -> None:
        # 外層 for 遍歷地圖列；內層 for 遍歷列內地形格，負責繪製地圖和格位選取框。
        for row_index, row in enumerate(tiles):
            for col_index, terrain in enumerate(row):
                rect = pygame.Rect(self.origin[0] + col_index * self.tile_size,
                                   self.origin[1] + row_index * self.tile_size,
                                   self.tile_size - 3, self.tile_size - 3)
                pygame.draw.rect(surface, COLORS[terrain], rect, border_radius=5)
                if self.selected == (col_index, row_index):
                    pygame.draw.rect(surface, (247, 220, 133), rect, 3, border_radius=5)
        # for 迴圈依建築座標繪出標記，讓玩家辨識建築所在位置與已佔用格位。
        for building in city.buildings:
            bx, by = building.tile
            center = (self.origin[0] + bx * self.tile_size + 30,
                      self.origin[1] + by * self.tile_size + 30)
            pygame.draw.circle(surface, (35, 39, 34), center, 13)
            marker = small_font.render(building.kind[0], True, (249, 225, 165))
            surface.blit(marker, marker.get_rect(center=center))
        # 城鎮核心標記；它不是可建築格，供玩家辨識城市中心。
        center_tile = (len(tiles[0]) // 2, len(tiles) // 2)
        cx = self.origin[0] + center_tile[0] * self.tile_size + 30
        cy = self.origin[1] + center_tile[1] * self.tile_size + 30
        pygame.draw.circle(surface, (207, 183, 121), (cx, cy), 16)
        pygame.draw.circle(surface, (60, 47, 38), (cx, cy), 7)
        self._text(surface, small_font, "灰燼邊城", (cx - 20, cy + 18), (248, 238, 210))

    def _draw_world_map(self, surface: pygame.Surface, small_font: pygame.font.Font,
                        world: WorldDiplomacy) -> None:
        if self.world_tiles is None:
            self.world_tiles = create_world_map(world)
        owner_names = [nation.name for nation in world.nations] + [PLAYER_REGION]
        colors = [(123, 78, 66), (71, 108, 133), (68, 117, 78), (168, 135, 63),
                  (144, 79, 59), (117, 94, 147), (179, 165, 126), (208, 185, 119)]
        # 巢狀 for 繪製各國疆域、地形、資源標記與首都，呈現世界資源/政治分布。
        for y, row in enumerate(self.world_tiles):
            for x, tile in enumerate(row):
                rect = pygame.Rect(self.origin[0] + x * self.tile_size,
                                   self.origin[1] + y * self.tile_size,
                                   self.tile_size - 3, self.tile_size - 3)
                pygame.draw.rect(surface, COLORS[tile.terrain], rect, border_radius=5)
                owner_index = owner_names.index(tile.owner)
                pygame.draw.rect(surface, colors[owner_index], rect, 4, border_radius=5)
                if tile.resource:
                    pygame.draw.circle(surface, (232, 211, 138), (rect.right - 11, rect.top + 11), 5)
                if tile.city:
                    self._text(surface, small_font, tile.city[:4], (rect.x + 3, rect.y + 21),
                               (255, 245, 218))
                if self.selected_world_tile == (x, y):
                    pygame.draw.rect(surface, (255, 244, 184), rect, 3, border_radius=5)
        # for 迴圈依序繪製圖例，讓相同顏色可以對應到具名國家。
        legend_y = 612
        for index, name in enumerate(owner_names):
            x = 54 + index * 140
            pygame.draw.rect(surface, colors[index], pygame.Rect(x, legend_y, 12, 12), border_radius=2)
            self._text(surface, small_font, name[:5], (x + 17, legend_y - 4), (211, 213, 195))

    def _draw_world_panel(self, surface: pygame.Surface, small_font: pygame.font.Font,
                          message: str, world: WorldDiplomacy) -> None:
        self._text(surface, small_font, "世界疆域", (702, 158), (224, 208, 164))
        self._text(surface, small_font, f"七國勢力與邊境城市 · {len(world.nations)} 個國家",
                   (702, 193), (190, 198, 183))
        selected = None
        if self.selected_world_tile and self.world_tiles:
            x, y = self.selected_world_tile
            selected = self.world_tiles[y][x]
        if selected:
            self._text(surface, small_font, f"疆域：{selected.owner}", (702, 241), (239, 232, 210))
            self._text(surface, small_font, f"地形：{selected.terrain}", (702, 276), (239, 232, 210))
            self._text(surface, small_font, f"資源：{selected.resource or '尚未勘查'}",
                       (702, 311), (239, 232, 210))
            self._text(surface, small_font, f"城市：{selected.city or '無'}",
                       (702, 346), (239, 232, 210))
        self._text(surface, small_font, "W 返回城市地圖；D 查看外交與國家行動。",
                   (702, 414), (190, 198, 183))
        self._text(surface, small_font, message[:34], (702, 574), (236, 218, 166))

    def _draw_market_panel(self, surface: pygame.Surface, small_font: pygame.font.Font,
                           city: City, world: WorldDiplomacy,
                           market: MarketState, message: str) -> None:
        self._text(surface, small_font, "邊境市場", (702, 158), (224, 208, 164))
        partner = None
        # for 迴圈找出目前外交選取的國家，與其條約一起顯示在市場面板。
        for nation in world.nations:
            if nation.name == self.selected_country:
                partner = nation
                break
        treaty = world.treaties.get(self.selected_country or "", "無")
        partner_text = f"交易對象：{partner.name}（{treaty}）" if partner else "先在外交面板選擇交易對象。"
        # for 迴圈找出目前外交選取的國家，與其條約一起顯示在市場面板。
        self._text(surface, small_font, partner_text, (702, 193), (190, 198, 183))
        has_market = any(building.kind == "市場" for building in city.buildings)
        market_status = "市場已啟用" if has_market else "尚未建造市場：交易按鈕暫不可用"
        self._text(surface, small_font, market_status, (702, 219), (247, 220, 133))
        self._text(surface, small_font, "商品 / 單位價格", (702, 228), (180, 191, 176))
        # for 迴圈逐項顯示供需價格，並繪製買賣固定批量商品的操作按鈕。
        for index, resource in enumerate(TRADEABLE_RESOURCES):
            y = 242 + index * 53
            self._text(surface, small_font, f"{resource}  {market.prices[resource]:.1f} 金/單位",
                       (702, y + 6), (235, 232, 215))
            self.market_buttons[(resource, "buy")].draw(surface, small_font, pygame.mouse.get_pos())
            self.market_buttons[(resource, "sell")].draw(surface, small_font, pygame.mouse.get_pos())
        self._text(surface, small_font, f"城市黃金：{market.prices.get('黃金', 1.0):.1f} 基準價",
                   (702, 468), (190, 198, 183))
        self._text(surface, small_font, message[:34], (702, 574), (236, 218, 166))

    def _draw_city_panel(self, surface: pygame.Surface, small_font: pygame.font.Font,
                         city: City, tiles: list[list[str]], message: str) -> None:
        self._text(surface, small_font, "城市概況", (702, 158), (224, 208, 164))
        employed = 0
        # for 迴圈計算已有工作的居民數，與人口總數一同呈現城市勞動狀況。
        for resident in city.residents:
            if resident.occupation != "待分配":
                employed += 1
        self._text(surface, small_font,
                   f"人口 {city.population}  就業 {employed}  住房 {house_capacity(city.buildings)}",
                   (702, 193), (235, 232, 215))
        self._text(surface, small_font, "資源庫存", (702, 222), (180, 191, 176))
        # for 迴圈遍歷資源庫存，以兩欄呈現數量，供建造及每日收支決策使用。
        for index, (name, amount) in enumerate(city.resources.items()):
            column, row = index % 2, index // 2
            self._text(surface, small_font, f"{name} {display_amount(amount)}",
                       (710 + column * 205, 252 + row * 27), (235, 232, 215))

        # for 迴圈統計同類建築數量，讓玩家快速了解目前的產業結構。
        building_counts: dict[str, int] = {}
        for building in city.buildings:
            building_counts[building.kind] = building_counts.get(building.kind, 0) + 1
        # for 迴圈把建築種類與數量整理成簡短摘要，供玩家檢視產業配置。
        building_summary: list[str] = []
        for kind, count in building_counts.items():
            building_summary.append(f"{kind}{count}")
        summary = "現有建築：" + "、".join(building_summary)
        self._text(surface, small_font, summary[:31], (702, 321), (190, 198, 183))
        self._text(surface, small_font,
                   f"防務：{city.defense_posture}  防衛值 {city.defense_score}",
                   (702, 344), (193, 203, 180))
        instruction = f"放置：{self.build_mode}（點地圖格）" if self.build_mode else "選建築後點地圖格建造"
        self._text(surface, small_font, instruction, (702, 362), (247, 220, 133))
        health_status = (f"灰熱病：{city.sick_residents} 位病患／剩 {city.epidemic_days} 日"
                         if city.epidemic_days else "城內健康：目前無疫情")
        self._text(surface, small_font, health_status, (702, 377), (210, 170, 132))

        # for 迴圈逐一繪製建造選項，玩家可按成本和地形選擇城市發展方向。
        mouse = pygame.mouse.get_pos()
        for button in self.build_buttons.values():
            button.draw(surface, small_font, mouse)
        self.defense_button.label = f"切換防務姿態（目前：{city.defense_posture}）"
        self.defense_button.draw(surface, small_font, mouse)
        selected_building = building_at(city.buildings, self.selected) if self.selected else None
        self.upgrade_button.label = (
            f"升級選取建築（{selected_building.kind} Lv.{selected_building.level}）"
            if selected_building else "升級選取建築（先點選已建建築）"
        )
        self.upgrade_button.draw(surface, small_font, mouse)
        self._text(surface, small_font, message[:34], (702, 594), (236, 218, 166))
        if self.selected:
            x, y = self.selected
            self._text(surface, small_font, f"地形：{tiles[y][x]}", (54, 113), (247, 220, 133))

    def _draw_diplomacy_panel(self, surface: pygame.Surface, font: pygame.font.Font,
                              small_font: pygame.font.Font, world: WorldDiplomacy,
                              message: str) -> None:
        self._text(surface, font, "國家與外交", (702, 158), (224, 208, 164))
        self._text(surface, small_font, "選擇國家後可提出外交行動。", (702, 190), (190, 198, 183))
        # for 迴圈逐一呈現七國屬性、雙邊好感、關係和目前威脅等級。
        for index, nation in enumerate(world.nations):
            y = 212 + index * 36
            selected = nation.name == self.selected_country
            row_color = (73, 86, 67) if selected else (42, 51, 49)
            pygame.draw.rect(surface, row_color, pygame.Rect(697, y - 3, 430, 36), border_radius=5)
            relation = world.player_relations[nation.name]
            treaty = world.treaties[nation.name]
            label = relation_label(relation, treaty)
            row = (f"{nation.name}  好感 {relation:+d}  {label}  威脅 {world.threats[nation.name]}")
            self._text(surface, small_font, row, (705, y + 3), (239, 232, 210))
        self.trade_button.draw(surface, small_font, pygame.mouse.get_pos())
        self.alliance_button.draw(surface, small_font, pygame.mouse.get_pos())
        self.hostile_button.draw(surface, small_font, pygame.mouse.get_pos())
        self._text(surface, small_font, message[:34], (702, 574), (236, 218, 166))
        selected_nation = None
        # for 迴圈尋找目前選取的國家，並顯示它的經濟、軍事、外交屬性及最近行動。
        for nation in world.nations:
            if nation.name == self.selected_country:
                selected_nation = nation
                break
        if selected_nation:
            detail = (f"經濟 {selected_nation.economy}  軍事 {selected_nation.military}  "
                      f"外交 {selected_nation.diplomacy}  ·  {selected_nation.last_action}")
            self._text(surface, small_font, detail[:38], (702, 470), (193, 203, 180))

    @staticmethod
    def _text(surface: pygame.Surface, font: pygame.font.Font, value: str,
              pos: tuple[int, int], color: tuple[int, int, int]) -> None:
        surface.blit(font.render(value, True, color), pos)

    def click(self, position: tuple[int, int], tiles: list[list[str]],
              world: WorldDiplomacy) -> dict[str, object] | None:
        if self.pending_event:
            # for 迴圈只接受事件卡片上的選項，阻止遮罩下的地圖操作穿透。
            for index, button in enumerate(self.event_buttons):
                if button.clicked(position):
                    return {"action": "resolve_event", "option": self.pending_event.options[index].key}
            return None
        if self.technology_mode:
            # for 迴圈將研究按鈕映射成科技名稱，資源驗證與進度由科技系統負責。
            for name, button in self.technology_buttons.items():
                if button.clicked(position):
                    return {"action": "start_research", "technology": name}
            return None
        if self.diplomacy_mode:
            if self.trade_button.clicked(position):
                return {"action": "diplomacy", "kind": "trade", "nation": self.selected_country}
            if self.alliance_button.clicked(position):
                return {"action": "diplomacy", "kind": "alliance", "nation": self.selected_country}
            if self.hostile_button.clicked(position):
                return {"action": "diplomacy", "kind": "hostile", "nation": self.selected_country}
            # for 迴圈依面板列位置選取國家，所選對象會傳給外交規則模組處理。
            for index, nation in enumerate(world.nations):
                row = pygame.Rect(697, 209 + index * 36, 430, 34)
                if row.collidepoint(position):
                    self.selected_country = nation.name
                    return {"action": "select_country", "nation": nation.name}
            return None
        if self.market_mode:
            # for 迴圈依按鈕映射回傳商品與交易方向，實際收支由經濟系統驗證。
            for (resource, direction), button in self.market_buttons.items():
                if button.clicked(position):
                    return {"action": "market_trade", "resource": resource, "direction": direction}
            return None
        if self.world_map_mode:
            if self.world_tiles is None:
                self.world_tiles = create_world_map(world)
            x = (position[0] - self.origin[0]) // self.tile_size
            y = (position[1] - self.origin[1]) // self.tile_size
            if 0 <= y < len(self.world_tiles) and 0 <= x < len(self.world_tiles[y]):
                self.selected_world_tile = (x, y)
                tile = self.world_tiles[y][x]
                return {"action": "select_region", "tile": tile}
            return None
        if self.defense_button.clicked(position):
            return {"action": "change_defense"}
        if self.upgrade_button.clicked(position):
            return {"action": "upgrade"}
        # for 迴圈檢查建築按鈕命中，將建造種類交給遊戲層扣資源並更新城市狀態。
        for kind, button in self.build_buttons.items():
            if button.clicked(position):
                self.build_mode = kind
                return {"action": "build_mode", "kind": kind}
        x = (position[0] - self.origin[0]) // self.tile_size
        y = (position[1] - self.origin[1]) // self.tile_size
        if 0 <= y < len(tiles) and 0 <= x < len(tiles[y]):
            self.selected = (x, y)
            if self.build_mode:
                return {"action": "construct", "kind": self.build_mode, "tile": self.selected}
            return {"action": "select_tile", "tile": self.selected}
        return None

    def clear_build_mode(self) -> None:
        self.build_mode = None

    def toggle_diplomacy(self) -> None:
        self.diplomacy_mode = not self.diplomacy_mode
        self.market_mode = False
        self.technology_mode = False
        self.build_mode = None

    def toggle_world_map(self) -> None:
        self.world_map_mode = not self.world_map_mode
        self.market_mode = False
        self.technology_mode = False
        self.build_mode = None

    def toggle_market(self) -> None:
        self.market_mode = not self.market_mode
        self.diplomacy_mode = False
        self.world_map_mode = False
        self.technology_mode = False
        self.build_mode = None

    def toggle_technology(self) -> None:
        self.technology_mode = not self.technology_mode
        self.market_mode = False
        self.diplomacy_mode = False
        self.world_map_mode = False
        self.build_mode = None
