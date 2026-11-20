"""世界疆域示意圖，將國家、首都、地形與資源分布放進同一份地圖資料。"""
from dataclasses import dataclass
from .countries import WorldDiplomacy

PLAYER_REGION = "灰燼邊城領"
OWNER_LAYOUT = (
    (0, 0, 0, 1, 1, 1, 2, 2, 2),
    (0, 0, 0, 1, 1, 2, 2, 2, 2),
    (0, 0, 1, 1, 1, 2, 2, 2, 3),
    (0, 0, 1, 1, 7, 2, 3, 3, 3),
    (4, 4, 4, 5, 5, 5, 6, 3, 3),
    (4, 4, 4, 5, 5, 6, 6, 6, 3),
    (4, 4, 5, 5, 6, 6, 6, 3, 3),
)
CAPITALS = {
    (1, 1): "灰燼堡", (4, 1): "霜河城", (6, 1): "靜木圍", (8, 3): "琥珀港",
    (1, 5): "赤嶺城", (4, 5): "鏡砂城", (6, 6): "曙光城", (4, 3): "灰燼邊城",
}
TERRAIN_KIND = {
    "荒地": "荒地", "河谷": "河流", "森林": "森林", "海港": "河流",
    "山谷": "山地", "荒原": "荒地", "高原": "山地", PLAYER_REGION: "草地",
}


@dataclass(frozen=True)
class WorldTile:
    owner: str
    terrain: str
    resource: str | None = None
    city: str | None = None


def create_world_map(world: WorldDiplomacy) -> list[list[WorldTile]]:
    """由區域配置與國家資料建立世界格；國家資源清單決定各格可見資源。"""
    tiles: list[list[WorldTile]] = []
    # 外層 for 遍歷七列世界區域；內層 for 依疆域編號放入國家、地形、城市與資源。
    for y, owner_row in enumerate(OWNER_LAYOUT):
        row: list[WorldTile] = []
        for x, owner_id in enumerate(owner_row):
            city_name = CAPITALS.get((x, y))
            if owner_id == 7:
                owner = PLAYER_REGION
                terrain = TERRAIN_KIND[PLAYER_REGION]
                resource = "糧食" if (x + y) % 2 == 1 else None
            else:
                nation = world.nations[owner_id]
                owner = nation.name
                terrain = TERRAIN_KIND[nation.terrain]
                resources = list(nation.resources)
                # 有資源的格位由所屬國家的優勢物產輪替選取，沒有資源的格位保留地形探索用途。
                resource = resources[(x + y) % len(resources)] if resources and (x + y) % 3 == 0 else None
            row.append(WorldTile(owner=owner, terrain=terrain, resource=resource, city=city_name))
        tiles.append(row)
    return tiles
