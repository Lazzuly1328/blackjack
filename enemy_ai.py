import math, random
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


def Predict_draw(enemy, boss_level, player):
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

    known_cards = enemy.hole + enemy.up + player.up  # CPU視点で知り得るカード情報
    known_counts = Counter(min(card[1], 10) for card in known_cards)  # カード全部の残り枚数分布
    remaining = full_counts - known_counts  # 知り得たカード以外のカードの残り枚数分布
    total_remaining = sum(remaining.values())  # remainingの総枚数

    if (enemy.d_down or enemy.b_up) and len(enemy.up) == 1:
        return {"Hit": 1.0, "Stand": 0.0}
    if (enemy.d_down or enemy.b_up) and len(enemy.up) >= 2:
        return {"Hit": 0.0, "Stand": 1.0}

    e_hands = hands_result(enemy.hole, enemy.up)  # 対戦相手のハンド合計
    reference = 21 - e_hands  # バーストまでの猶予

    if reference >= 11:
        return {"Hit": 1.0, "Stand": 0.0}

    if 1 <= reference <= 10:
        hit_threshold = Count_safe_draws(enemy, remaining)
        safe_rate = hit_threshold / total_remaining
        hit_rate = safe_rate + (0.5 - safe_rate) * stage_rate * 0.25

        correction = {1: 0.00, 2: 0.09, 3: 0.55, 4: 0.80}[boss_level]
        if enemy.boss_unleashed:
            correction = 0.95

        if e_hands < 17:
            hit_rate += (1.0 - hit_rate) * correction
        else:
            hit_rate += (0.0 - hit_rate) * correction
        return {"Hit": hit_rate, "Stand": 1 - hit_rate}

    if e_hands == 21:
        e_cards = [min(card[1], 10) for card in enemy.hole + enemy.up]
        if 1 in e_cards and sum(e_cards) == 11:
            hit_threshold = Count_safe_draws(enemy, remaining, keep_21=True)
            safe_rate = hit_threshold / total_remaining
            bluff_hit_rate = safe_rate * stage_rate * enemy.overconfidence * 0.05
            return {"Hit": bluff_hit_rate, "Stand": 1 - bluff_hit_rate}

    return {"Hit": 0.0, "Stand": 1.0}


def CPU_Draw_action(enemy, boss_level, player):
    thinking = Predict_draw(enemy, boss_level, player)
    return "Hit" if random.random() < thinking["Hit"] else "Stand"


def Update_overconfidence(enemy, result, *, player_ultra21=False,
                          player_open20_failed=False):
    if result == "E_win":  # CPUの勝ち
        confidence_change = 0.10 if player_open20_failed else 0.01
    elif result == "P_win":  # CPUの負け
        confidence_change = -0.10 if player_ultra21 else -0.01
    else:  # 引き分けは変化なし
        return

    enemy.overconfidence = max(
        0.00, min(1.00, enemy.overconfidence + confidence_change)
    )


def EV_basic(player, enemy, boss_level, bet_round_count):  # 期待値計算用関数
    if boss_level == 1:
        tension = 1.10
    elif boss_level == 2:
        tension = 1.08
    elif boss_level == 3:
        tension = 1.05
    else:
        tension = 1.02

    if enemy.boss_unleashed:
        tension = 1.00

    # 完成度予測
    visible = Counter(min(hand[1], 10) for hand in player.up + enemy.hole + enemy.up)
    full_cards = Counter(min(card[1], 10) for card in cards)
    invisible = full_cards - visible
    completion = {  # 21に対するハンド合計の完成度
        11: 0.00,  # 確定ドロー
        12: 0.05,
        13: 0.10,
        14: 0.15,
        15: 0.20,
        16: 0.30,
        17: 0.45,
        18: 0.60,
        19: 0.75,
        20: 0.90,
        21: 1.00,  # 21達成済み
        22: 0.00  # バースト
    }
    weighted_total = 0  # 完成度の累計を入れる変数

    # プレイヤーのハンド完成度予測
    for rank, count in invisible.items():
        p_score = hands_result([("_", rank)], player.up)
        p_predicted_value = completion.get(p_score, 0.00)
        weighted_total += p_predicted_value * count
    p_completion = weighted_total / sum(invisible.values())  # 予測値

    # CPU目線で見えてるカードを基にプレイヤーの期待値を計算する
    # 安全性予測。valueは評価値
    p_efficacy = 20 - Open_result(player.up)
    p_positive_cards = {n: c for n, c in invisible.items() if n <= p_efficacy}
    p_hit_chance = sum(p_positive_cards.values()) / sum(invisible.values())

    # CPU目線で見るプレイヤーのドロー後の期待完成度
    p_after_hit = 0

    for hole_rank, hole_count in invisible.items():
        invisible_hole_out = invisible.copy()
        invisible_hole_out[hole_rank] -= 1

        for draw_rank, draw_count in invisible_hole_out.items():
            p_total = hands_result(
                [("_", hole_rank)],
                player.up + [("_", draw_rank)]
            )
            p_after_hit += completion.get(p_total, 0.00) * (hole_count * draw_count)

    total = sum(invisible.values())
    p_hit_completion = p_after_hit / (total * (total - 1))
    p_hit_value = (p_hit_chance * 0.3 + p_hit_completion * 0.7) * tension
    p_stand_value = p_completion

    # CPUのハンドの完成度
    e_score = hands_result(enemy.hole, enemy.up)
    e_completion = completion.get(e_score, 0.00)

    # CPU目線で見えてるカードを基にCPUの期待値を計算する
    # 安全性計算。valueは評価値
    e_efficacy = 21 - e_score
    e_safe_count = Count_safe_draws(enemy, invisible)
    e_hit_chance = e_safe_count / sum(invisible.values())

    # 10を上回るほど2枚ドローの必要性=リスクが高まる
    e_over_positive = max(0, e_efficacy - 10)  

    # CPU自身のドロー後の期待完成度
    e_after_hit = 0

    for rank, count in invisible.items():
        next_up = enemy.up + [("_", rank)]
        next_score = hands_result(enemy.hole, next_up)
        e_after_hit += completion.get(next_score, 0.00) * count

    e_hit_completion = e_after_hit / total
    e_hit_value = (e_hit_chance * 0.3 + e_hit_completion * 0.7) * tension - e_over_positive * 0.04 / tension
    e_stand_value = e_completion

    # まとめ
    # hit_value:ドローラウンドでのヒットを想定した評価値
    # stand_value:現在の手札の完成度

    # プレイヤーとCPUの期待値を算出する。対戦相手ごとに強さが変わる設計
    if bet_round_count == 1:  # ドローラウンドが控えてるのでhit_valueを使う
        p_power = min(1.0, max(p_hit_value, p_stand_value))
        e_power = min(1.0, max(e_hit_value, e_stand_value))
    else:  # ドローラウンドは終わっているのでstand_valueのみで評価する
        p_power = p_stand_value
        e_power = e_stand_value

    # CPUが考える自身の勝率
    if e_efficacy < 0:
        win_rate = 0.05  # 裏バースト済みなので勝率は最低
    elif e_efficacy == 0:  # 21は特殊役による敗北や引き分けの可能性があるが、
        win_rate = 1.0     # CPUの消極的な行動を防ぐため、評価上は勝率100%とする
    else:
        win_rate = max(0.05, min(0.95, 0.5 + (e_power - p_power)))

    p_eff_fold = 1 - p_power  # 1-p_powerはプレイヤー側の期待値を反転=危険値=フォールド安定度
    return win_rate, p_eff_fold, e_hit_chance


def EV_advanced(player, 
                enemy, 
                boss_level, 
                increases, 
                bet_level, 
                turn, 
                ante, 
                bet_round_count
                ):
    rate = ante
    win_rate, p_eff_fold, e_hit_chance = EV_basic(player, 
                                                  enemy, 
                                                  boss_level, 
                                                  bet_round_count
                                                  )

    # 最大ターン
    if not enemy.boss_unleashed:
        max_turn = 15
    else:
        max_turn = 30

    # フォールドが使用不可になるターン
    if enemy.boss_unleashed:
        fold_limit = 28
    elif boss_level in (1, 2):
        fold_limit = 11
    else:
        fold_limit = 13

    # チップ差（負けてるほどプラス、勝ってるほどマイナス）× 終盤ほど効き目が強くなる
    chip_diff = (player.chips - enemy.chips) / max(1, player.chips + enemy.chips)
    turn_progress = turn / max_turn  # 序盤は小さく、終盤で 1.0
    urgency = chip_diff * turn_progress

    # 過信（overconfidence）と終盤の焦り（urgency）を合体
    aggression = enemy.overconfidence * 0.5 + urgency * 0.5

    # CPUの「体感勝率」（21のときはそのまま1.0）
    if win_rate == 1.0:
        eff_win_rate = 1.0
    else:
        eff_win_rate = max(0.05, min(0.95, win_rate + aggression * 0.15))

    # 同じラウンドでCPUが賭けた後、相手が通常のレイズで上乗せした場合のみ
    facing_raise = (
        bet_level in (2, 3)
        and 0 < enemy.round_bet < player.round_bet
        and not player.all_in
    )
    if facing_raise and bet_level == 3 and win_rate < 0.85:
        # MAXレイズを相手の強気な行動として評価する
        eff_win_rate = max(0.05, eff_win_rate - 0.18)

    efficiencies = {}  # 各アクションの強さ
    pot = player.paid + enemy.paid + ante * 2  # 場に出てるチップの数

    for action, bet_amount in increases.items():
        if action == "Check":
            efficiencies[action] = eff_win_rate * pot
        elif action == "Call":
            efficiencies[action] = eff_win_rate * pot - (1 - eff_win_rate) * bet_amount
        elif action == "Raise_MAX" and facing_raise:
            # 相手がコールする想定。相手が追加で払うのはMAXまでの差額だけ。
            extra = 3 * rate - player.round_bet
            efficiencies[action] = eff_win_rate * (pot + extra) - (1 - eff_win_rate) * bet_amount
        elif action == "Fold":

        # Check可能・DD・相手All-in・終盤・高勝率はFoldを候補から外す
            if (
                "Check" in increases 
                or bet_level == 4 
                or player.all_in
                or turn >= max_turn - 1 
                or turn >= fold_limit
                or win_rate >= 0.85
                ):
                continue

            efficiencies[action] = 0 if boss_level == 4 or facing_raise else -ante * 2

        else:
            # 相手がすでにAll-inなら降りられないので fold_p は 0
            if player.all_in:
                fold_p = 0.0
            else:
                fold_p = p_eff_fold * min(1.0, bet_amount / (3 * rate)) * 0.5

            # Double Down系は強制1枚ドローなので、バースト確率を織り込む
            if action in ("Double Down", "BLAST UP", "FULL BLAST"):
                if e_hit_chance == 0:
                    continue  # 21など引いたら確定バーストの手では絶対選ばない
                action_win_rate = eff_win_rate * e_hit_chance
            else:
                action_win_rate = eff_win_rate

            efficiencies[action] = fold_p * pot + (1 - fold_p) * (
                action_win_rate * (pot + bet_amount) - (1 - action_win_rate) * bet_amount
            )

    return efficiencies


def CPU_Bet_action(player, enemy, boss_level, increases, bet_level, turn, ante, bet_round_count):
    efficiencies = EV_advanced(player, enemy, boss_level, increases, bet_level, turn, ante, bet_round_count)
    temp_map = {1: 2.0, 2: 1.5, 3: 1.0, 4: 0.7}  # ステージ毎の対戦相手の熱度。低いほど冷徹
    temp = 0.5 if enemy.boss_unleashed else temp_map.get(boss_level, 1.0)  # 上位ステージ
    max_w = max(efficiencies.values())  # 最も有効な選択肢の重み

    action_list = []
    weight_list = []

    for action, weight in efficiencies.items():
        action_list.append(action)
        weight_list.append(math.exp((weight - max_w) / (temp * ante)))
        # 調整した数値を重みとして並べる。下のrandom.choicesで使う確率の重み用

        # ステージ1・2の6〜10ターン目はFoldの重みを半減
        if action == "Fold" and boss_level in (1, 2) and turn in range(6, 11):
            weight_list[-1] *= 0.5

    return random.choices(action_list, weights=weight_list, k=1)[0]