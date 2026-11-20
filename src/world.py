"""基本世界地圖資料，採固定種子以便每次開局地圖一致。"""
import random

TERRAINS = ("草地", "森林", "山地", "河流", "荒地")
COLORS = {
    "草地": (103, 143, 91), "森林": (55, 105, 72), "山地": (130, 126, 117),
    "河流": (67, 125, 165), "荒地": (166, 142, 96),
}


def create_map(width: int = 9, height: int = 7) -> list[list[str]]:
    rng = random.Random(17)
    tiles: list[list[str]] = []
    # 外層 for 依序建立地圖的每一列，確保地圖高度符合設定。
    for _ in range(height):
        row: list[str] = []
        # 內層 for 為目前列產生各地形格，依權重抽出草地、森林、山地、河流或荒地。
        for _ in range(width):
            terrain = rng.choices(TERRAINS, weights=(38, 26, 17, 8, 11))[0]
            row.append(terrain)
        tiles.append(row)
    return tiles
