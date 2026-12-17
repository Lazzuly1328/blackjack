import random
from collections import Counter

from cards import cards, hands_result, Open_result


full_counts = Counter(min(card[1], 10) for card in cards)


def Count_safe_draws(enemy, remaining, keep_21=False):
    feasibility = 0
    for value, count in remaining.items():
        next_up = enemy.up + [('♠', value)]
        open_score = Open_result(next_up, True)
        total_score = hands_result(enemy.hole, next_up)

        if keep_21 and total_score != 21:
            continue
        if open_score <= 20 and total_score <= 21:
            feasibility += count

    return feasibility


def CPU_Draw_action(enemy, boss_level, player):
    if boss_level == 1:
        stage_rate = 1.00
    elif boss_level == 2:
        stage_rate = 0.75
    elif boss_level == 3:
        stage_rate = 0.50
    else:
        stage_rate = 0.25

    if enemy.boss_unleashed:
        stage_rate = 0.00

    known_cards = enemy.hole + enemy.up + player.up
    known_counts = Counter(min(card[1], 10) for card in known_cards)
    remaining = full_counts - known_counts
    total_remaining = sum(remaining.values())

    if (enemy.d_down or enemy.b_up) and len(enemy.up) == 1:
        return "Hit"
    if (enemy.d_down or enemy.b_up) and len(enemy.up) >= 2:
        return "Stand"

    e_hands = hands_result(enemy.hole, enemy.up)
    reference = 21 - e_hands

    if reference >= 11:
        return "Hit"

    if 1 <= reference <= 10:
        hit_threshold = Count_safe_draws(enemy, remaining)
        safe_rate = hit_threshold / total_remaining
        hit_rate = safe_rate + (0.5 - safe_rate) * stage_rate * 0.25
        return "Hit" if random.random() < hit_rate else "Stand"

    if e_hands == 21:
        e_cards = [min(card[1], 10) for card in enemy.hole + enemy.up]
        if 1 in e_cards and sum(e_cards) == 11:
            hit_threshold = Count_safe_draws(enemy, remaining, keep_21=True)
            safe_rate = hit_threshold / total_remaining
            bluff_hit_rate = safe_rate * stage_rate * enemy.overconfidence * 0.05
            if random.random() < bluff_hit_rate:
                return "Hit"

    return "Stand"

