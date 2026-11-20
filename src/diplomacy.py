"""玩家外交互動、好感度與國家關係標籤。"""
from .countries import WorldDiplomacy


def relation_label(score: int, treaty: str = "無") -> str:
    """將數值關係轉成玩家易讀的狀態。"""
    if treaty == "敵對":
        return "敵對"
    if treaty == "同盟":
        return "同盟"
    if treaty == "貿易":
        return "貿易"
    if score >= 55:
        return "友好"
    if score <= -20:
        return "緊張"
    return "中立"


def adjust_player_relation(world: WorldDiplomacy, nation_name: str, change: int) -> int:
    """調整玩家與國家的關係分數，並限制在 -100 到 100。"""
    if nation_name not in world.player_relations:
        raise KeyError(f"未知國家：{nation_name}")
    world.player_relations[nation_name] = max(-100, min(100, world.player_relations[nation_name] + change))
    return world.player_relations[nation_name]


def player_diplomatic_action(world: WorldDiplomacy, nation_name: str, action: str) -> str:
    """處理建立貿易、提議同盟或宣告敵對等明確玩家決策。"""
    if nation_name not in world.player_relations:
        return "找不到這個國家。"
    relation = world.player_relations[nation_name]
    current = world.treaties[nation_name]
    if action == "trade":
        if current == "貿易":
            return f"目前已和{nation_name}保持貿易關係。"
        if current == "敵對" or relation < -20:
            return f"{nation_name}拒絕通商提議；雙方關係仍然緊張。"
        world.treaties[nation_name] = "貿易"
        adjust_player_relation(world, nation_name, 3)
        return f"已與{nation_name}建立貿易關係。"
    if action == "alliance":
        if current == "敵對" or relation < 55:
            return f"{nation_name}認為互信不足，暫不締結同盟。"
        world.treaties[nation_name] = "同盟"
        adjust_player_relation(world, nation_name, 5)
        return f"已與{nation_name}締結同盟。"
    if action == "hostile":
        if current == "敵對":
            return f"目前已與{nation_name}處於敵對狀態。"
        world.treaties[nation_name] = "敵對"
        adjust_player_relation(world, nation_name, -35)
        world.threats[nation_name] = min(100, world.threats[nation_name] + 25)
        return f"你宣布與{nation_name}敵對；邊境威脅升高。"
    return "未知的外交行動。"
