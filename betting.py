from characters import Character, Boss
from cards import hands_result


# ベッティング処理。actorとベッティング額が渡される。extraはダブルダウンやブラストアップによる追加支払い分
def Pay_bet(actor, amount, extra=0):
    actor.extra += extra
    actor.chips -= amount + extra  # 所持チップが減る計算
    actor.bet += amount  # ターン毎のベット額
    actor.round_bet += amount  # ラウンド毎のベット額
    actor.paid += amount + extra  # 支払い総額の計算


def Judge(player, enemy):  # 勝敗判定
    p_hand = hands_result(player.hole, player.up) 
    e_hand = hands_result(enemy.hole, enemy.up)
    if p_hand == 21:
        if len(player.hole + player.up) == 2:  # ハンド2枚で合計ランク21ならBJ
            player.blackjack = True
    if e_hand == 21:
        if len(enemy.hole + enemy.up) == 2:
            enemy.blackjack = True
    if True in (player.fold, enemy.fold):  # フォールドは性質上必ずどちらか一人のみ
        if player.fold:
            return "E_win"
        return "P_win"
    player.bust = player.bust or p_hand > 21
    enemy.bust = enemy.bust or e_hand > 21
    if True in (player.bust, enemy.bust):  # ショーダウン時にbustしていた場合の判定
        if not player.bust:  # 対戦相手のみbust
            return "P_win"
        elif not enemy.bust:  # プレイヤーのみbust
            return "E_win"
        return "D_lose"  # 両者bustは引き分けではなく両方負け扱い
    if p_hand > e_hand:  # ハンドの強さ比べ判定
        return "P_win"
    elif e_hand > p_hand:
        return "E_win"
    p_ultra = player.open20 and p_hand == 21
    e_ultra = enemy.open20 and e_hand == 21
    if True in (p_ultra, e_ultra):  # 同ランクならULTRA21側が勝つ
        if not p_ultra:
            return "E_win"
        elif not e_ultra:
            return "P_win"
        return "Draw"
    elif True in (player.blackjack, enemy.blackjack):  # ULTRA21がない場合はBJが優位
        if not player.blackjack:
            return "E_win"
        elif not enemy.blackjack:
            return "P_win"
        return "Draw"
    return "Draw"


def Settle(player, enemy, judge, ante):  # 精算処理
    ANTE = ante
    if judge == "P_win":
        winner, loser = player, enemy
    elif judge == "E_win":
        winner, loser = enemy, player
    else:
        winner, loser = None, None
    reserve = player.bet - enemy.bet  # ベットの差異を算出
    pocket = abs(reserve)  # ポケット（オールインを上回る分のベット額）
    bets = min(player.bet, enemy.bet)  # ポケットの処理を補助する変数
    extra_bets = player.extra + enemy.extra
    total_bet = bets * 2 + extra_bets  # ポケット分を除いた、ダブルダウンの追加ベット込みの全ベット額の合計

    if winner:  # winnerがNoneではない場合（引き分けや両敗北以外の場合）
        if loser.fold:  # 敗者がフォールド負けだった場合
            winner.chips += total_bet + ANTE * 2
        elif winner.d_down or loser.d_down:  # ダブルダウンの処理
            if winner.d_down and loser.d_down:  # 両者ダブルダウンの場合はリスクとリターンが倍増する
                loser.chips -= total_bet
                if loser.chips < 0:
                    winner.chips += total_bet * 2 - abs(loser.chips) + ANTE * 2
                    loser.chips = 0
                else:
                    winner.chips += total_bet * 2 + ANTE * 2
            elif winner.d_down:  # 勝者だけダブルダウンしていた場合
                loser.chips -= winner.extra
                if loser.chips < 0:
                    winner.chips += total_bet + winner.extra - abs(loser.chips) + ANTE * 2
                    loser.chips = 0
                else:
                    winner.chips += total_bet + winner.extra + ANTE * 2

            else:  # 敗者だけがダブルダウンしていた場合
                winner.chips += total_bet + ANTE * 2

        else:  # 通常勝利の場合
            winner.chips += total_bet + ANTE * 2

    elif judge == "Draw":  # 引き分け処理。賭け金は持ち戻し
        player.chips += bets + player.extra + ANTE
        enemy.chips += bets + enemy.extra + ANTE

    else:  # 両敗北。賭け金はお互いに全損失
        pass

    if reserve > 0:  # ポケットは持ち主返却
        player.chips += pocket
    elif reserve < 0:
        enemy.chips += pocket
    else:
        pass