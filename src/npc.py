"""國家 NPC 的週期決策，依國力、關係與利益選擇行動。"""
import random
from .countries import WorldDiplomacy
from .diplomacy import adjust_player_relation


def advance_nations(world: WorldDiplomacy, food_stock: float, rng: random.Random) -> list[str]:
    """每週推演一次國家互動；關係微調和 NPC 對玩家的行動都使用有界隨機數。"""
    log: list[str] = []

    # 巢狀 for 遍歷國家配對；以雙方外交能力及固定宿怨緩慢調整好感度。
    for index, nation in enumerate(world.nations):
        for other in world.nations[index + 1:]:
            key = tuple(sorted((nation.name, other.name)))
            if rng.random() < 0.18:
                direction = 1 if nation.diplomacy + other.diplomacy >= 120 else -1
                world.relations[key] = max(-100, min(100, world.relations[key] + direction))

    # for 迴圈讓每個國家依自身軍事、外交、貿易偏好及玩家糧食狀況自主選擇策略。
    for nation in world.nations:
        relation = world.player_relations[nation.name]
        treaty = world.treaties[nation.name]
        trade_score = nation.economy * 0.25 + nation.trade_focus * 0.45 + relation * 0.25
        alliance_score = nation.diplomacy * 0.45 + relation * 0.65
        pressure_score = nation.military * 0.4 + nation.expansionism * 0.45 - relation * 0.35
        if treaty == "敵對":
            trade_score -= 35
        elif treaty == "同盟":
            pressure_score -= 25
        if food_stock < 40:
            trade_score += nation.trade_focus * 0.15
        if treaty == "貿易" and food_stock >= 0:
            # 穩定貿易會逐週建立互信，提供不靠重複點按也能改善關係的長期路徑。
            adjust_player_relation(world, nation.name, 1)
            relation = world.player_relations[nation.name]
        # for 迴圈逐項抽取小幅隨機擾動，讓相近利益的國家行動不會完全固定。
        scores = {"seek_trade": trade_score, "seek_alliance": alliance_score, "pressure": pressure_score}
        for action in scores:
            scores[action] += rng.uniform(-8, 8)
        choice = max(scores, key=scores.get)

        if choice == "pressure" and scores[choice] >= 68:
            nation.last_action = "邊境施壓"
            adjust_player_relation(world, nation.name, -2)
            world.threats[nation.name] = min(100, world.threats[nation.name] + 4)
            log.append(f"{nation.name}在邊境施壓，威脅升至 {world.threats[nation.name]}。")
        elif choice == "seek_trade" and scores[choice] >= 48:
            nation.last_action = "尋求通商"
            if relation >= -20 and world.treaties[nation.name] == "無":
                world.treaties[nation.name] = "貿易"
                adjust_player_relation(world, nation.name, 2)
                log.append(f"{nation.name}主動提出通商，雙方建立貿易關係。")
            else:
                log.append(f"{nation.name}正在尋找新的貿易機會。")
        elif choice == "seek_alliance" and scores[choice] >= 72:
            nation.last_action = "尋求同盟"
            if relation >= 55 and world.treaties[nation.name] == "無":
                world.treaties[nation.name] = "同盟"
                adjust_player_relation(world, nation.name, 3)
                log.append(f"{nation.name}主動提議結盟。")
            else:
                log.append(f"{nation.name}正評估與邊城建立同盟的可能。")
        else:
            nation.last_action = "整頓內政"
            if world.threats[nation.name] > 0:
                world.threats[nation.name] = max(0, world.threats[nation.name] - 1)
    world.turn_log = log
    return log
