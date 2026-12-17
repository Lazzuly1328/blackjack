from characters import Character, Boss
from enemy_ai import CPU_Draw_action
import random, sys
from betting import Pay_bet
from cards import cards, card_label, hands_result, Open_result
from display import Show_banker, Show_hand, Show_opponent, Line


stages = 1  # ステージ数
levels = stages  # 対戦相手のレベル

player = Character("Player", 30, True)  # プレイヤーのチップ数
enemy = Boss("Enemy", 30, levels, False)  # 対戦相手のチップ数、強さ、上位ステージ判定
players = [player, enemy]
actor, opponent = enemy, player  # 初期先行・後攻

turns = 0  # 初期ターン数
ANTE = 1  # 場代
fv_count = 0  # 完全勝利の回数をカウントする変数


def Stage_reset(stages):  # ステージ毎のリセット処理
    global turns
    turns = 0
    enemy.overconfidence = 0.00
    if stages == 1:
        print("1st Stage!")
        return {"boss_level": 1}
    elif stages == 2:
        print("2nd Stage!")
        return {"boss_level": 2}
    elif stages == 3:
        print("Final Stage!")
        return {"boss_level": 3}
    else:
        if fv_count < 3:
            print("EX Stage!!")
        else:
            enemy.Unleash()
            print("DANGER!!!!")
        return {"boss_level": 4}


def Turn_reset():  # ターン毎のリセット処理
    global bet_round_count
    bet_round_count = 0  # ベットラウンドをリセットする処理
    for chara in players:
        chara.hole.clear()  # ハンドのリセット
        chara.up.clear()
        chara.bet = 0  # ターン毎のベット額のリセット
        chara.round_bet = 0  # ラウンド毎のベット額のリセット
        chara.paid = 0  # ターン毎の支払総額のリセット
        chara.extra = 0
        chara.all_in = False
        chara.b_up = False
        chara.blackjack = False
        chara.d_down = False  # ダブルダウン判定のリセット
        chara.bust = False  # バーストとフォールド判定のリセット
        chara.fold = False
        chara.open20 = False  # オープン20判定のリセット
        chara.win = False  # 勝敗判定のリセット
    shuffled = random.sample(cards, len(cards))  # デッキをシャッフルする
    return shuffled  # シャッフルしたデッキを戻り値として返す        


def Deal(decks):  # 最初に2枚カードを配る処理
    if enemy.banker:  # 対戦相手が親（バンカー）の時。バンカーは最後にカードが配られる
        order = players
    else:  # プレイヤーがバンカーの時
        order = players[::-1]
    for chara in order:  # 全員の伏せ札
        chara.Draw(decks)
    for chara in order:  # 全員の公開札
        chara.Draw(decks)


def Turn_start():  # 通常・覚醒ステージ共通のターン進行
    global ANTE, turns
    turn_limit = 30 if enemy.boss_unleashed else 10

    while turns < turn_limit and player.chips > 0 and enemy.chips > 0:
        deck = Turn_reset()
        turns += 1
        ANTE = ((turns - 1) // 10) + 1 if enemy.boss_unleashed else 1

        player.chips = max(0, player.chips - ANTE)
        enemy.chips = max(0, enemy.chips - ANTE)
        if player.chips == 0 or enemy.chips == 0:
            print("Chips are nothing...!")
            break

        if turns == turn_limit:
            print("THE LAST TURN!!!" if enemy.boss_unleashed else "Final Turn!!")
        else:
            print(f"Turn {turns} !!")

        Deal(deck)
        Show_opponent(enemy.hole, enemy.up)
        Show_hand(player.hole, player.up)

        Bet_round(player, enemy)

        if not (player.fold or enemy.fold):
            if actor == player:
                P_Draw_round(player, deck)
                if not player.bust:
                    E_Draw_round(enemy, deck)
            else:
                E_Draw_round(enemy, deck)
                if not enemy.bust:
                    P_Draw_round(player, deck)

        # 新たにベットできる場合だけ、第2ベットラウンドに進む
        if not (
            player.fold or enemy.fold
            or player.bust or enemy.bust
            or player.b_up or enemy.b_up
            or player.all_in or enemy.all_in
        ):
            Bet_round(player, enemy)

        Resolve_turn(player, enemy)

    if enemy.boss_unleashed and turns == turn_limit and player.chips > 0 and enemy.chips > 0:
        print("Time Over...")
    print("Game Set!!")


def Resolve_turn(player, enemy):
    # Judge() が手札全体のバーストを記録する前に、公開バーストと区別する
    reached_showdown = not (player.fold or enemy.fold or player.bust or enemy.bust)
    player_ultra21 = False
    player_open20_failed = False
    if reached_showdown and player.open20:
        player_ultra21 = hands_result(player.hole, player.up) == 21
        player_open20_failed = not player_ultra21

    judgement = Judge(player, enemy)
    Update_overconfidence(
        enemy,
        judgement,
        player_ultra21=player_ultra21,
        player_open20_failed=player_open20_failed,
    )
    Settle(player, enemy, judgement)  # フォールド時も通常どおり精算
    return judgement


def To_player():
    global actor, opponent
    actor, opponent = player, enemy


def To_enemy():
    global actor, opponent
    actor, opponent = enemy, player


def Bet_round(player, enemy):
    global bet_round_count, actor, opponent
    bet_round_count += 1
    suit_power = {"♠": 4, "♥": 3, "♦": 2, "♣": 1}
    p_suit = player.up[0][0]
    e_suit = enemy.up[0][0]
    p_open = hands_result([], [player.up[0]])
    e_open = hands_result([], [enemy.up[0]])
    step = 0
    bet_level = 0  # ベット出来る段階を表す変数
    rate = ANTE
    raise_options = ["MED", "MAX"]  # レイズの選択肢。ベットやレイズ毎に左から選択肢が消える
    if bet_round_count == 1:  # 第1ベットラウンド開始時にバンカーが決まる
        if p_open > e_open:
            enemy.banker = False
        elif p_open < e_open:
            enemy.banker = True
        else:
            if suit_power[p_suit] > suit_power[e_suit]:
                enemy.banker = False
            else:
                enemy.banker = True
    else:  # 第2ベットラウンド開始時は同処理は行わない。代わりに.raound_betをリセットする
        for chara in players:
            chara.round_bet = 0
    if not enemy.banker:  # ループ処理直後のactor入れ替え処理の為、先攻後攻の内部処理を逆転させておく
        To_enemy()
        print("You are The Banker!")
    else:
        To_player()
        print("Enemy is The Banker")
    while not actor.fold:  # ベットラウンドのループ処理。行動毎にactorを入れ替える
        if actor == player:
            To_enemy()
        else:
            To_player()

        options = []  # 選択肢。行動毎に変わるのでループ毎に内容をリセットする
        bet_options = []  # Bet選択肢。同上
        raise_options = []  # Raise選択肢。同上
        step += 1  # ラウンド内のステップ数。
        
        # コールを宣言する際の支払額
        if bet_round_count == 1 and bet_level == 4:
            call_amount = max(0, 3 * rate - actor.round_bet)
        else:
            call_amount = max(0, opponent.round_bet - actor.round_bet)

        # 以下は選択肢を加える処理

        # Check
        if step == 1:
            options.append("Check")

        # Bet    
        if bet_level == 0 and actor.chips > rate:
            options.append("Bet")

        # Raise
        if raise_options and not opponent.all_in:
            options.append("Raise")

        # Double Down
        if (  # 以下の条件時にダブルダウンを宣言出来る
            bet_round_count == 1 
            and step <= 2  # 二手目以内の時
            and bet_level < 4  # ベット段階が4未満の時
            and actor.chips >= 6 * rate  # 所持チップが6(×レート)以上ある時
            and not opponent.all_in  # 相手がオールインしていない時
        ):
            options.append("Double Down!!")

        # Call：通常ベットへの応答にも使える
        if bet_level != 4 and call_amount > 0 and actor.chips >= call_amount:
            options.append("Call")

        if bet_round_count == 1 and bet_level == 4:  # 条件：ベットラウンド進行度が1、ベット段階が4
            if call_amount > 0 and actor.chips >= call_amount:
                options.append("Call")

        # 非バンカーの初手のみ宣言可能
            if step == 2:
                if actor.chips >= 6 * rate:
                    options.append("BLAST UP!!!")
                elif actor.chips > 3 * rate:
                    options.append("FULL BLAST!!!!")

        # All-in
        if 0 < actor.chips <= 3 * rate - actor.round_bet:  # 所持チップがMAXベット以下（既に支払っていた分は考慮）の時
            options.append("All-in")

        # Fold
        options.append("Fold")  # フォールドは常に選択肢に入る

        # Bet内の選択肢も随時変わるようにする
        if actor.chips > 1 * rate:  # 最小ベットよりチップを持っていたらMIN追加。>=にしないのはオールインと被るから
            bet_options.append("MIN")

        if actor.chips > 2 * rate:  # 中段ベットよりチップを持っていたらMED追加
            bet_options.append("MED")

        if actor.chips > 3 * rate:  # 最大ベットよりチップを持っていたらMAX追加
            bet_options.append("MAX")

        # Raise内の選択肢も随時変わるようにする
        # 条件：ベット段階が1、チップが2（×レート）枚より多い ※既に支払った分は考慮する 
        if bet_level == 1 and actor.chips > 2 * rate - actor.round_bet:
            raise_options.append("MED")

        # 条件：ベット段階が1か2、チップが3（×レート）枚より多い ※既に支払った分は考慮する
        if bet_level in (1, 2) and actor.chips > 3 * rate - actor.round_bet:
            raise_options.append("MAX")

        # CPUベットAIができるまでの仮処理：先手ならCheck、応答はCall
        if actor == enemy:
            if call_amount > 0:
                Pay_bet(actor, min(actor.chips, call_amount))
                actor.all_in = actor.chips == 0
                print("Enemy calls.")
                return
            print("Enemy checks.")
            if step > 1:
                return
            continue

        if actor == player:  # actor：プレイヤー
            while True:  # プレイヤーがactorだった場合のループ処理
                p_order = input(f"Your order? {' , '.join(options)} : ").lower().strip(" !.")
                if "Check" in options and p_order in ("check", "c"):  # Checkが選択肢にある場合にチェックを選んだ場合
                    print("Check.")
                    break
                elif "Bet" in options and p_order in ("bet", "b"):  # Betが選択肢にある場合にベットを選んだ場合
                    confirmed = False  # ベット有無の判定
                    while True:
                        value = input(f"Which bet? {' , '.join(bet_options)} , '◀ Back' : ").lower().strip(" !.")
                        if value in ("back", "b", "◀ back", "◀back", "◀", "◀b", "◀ b"):  # backを選んだら戻る
                            break
                        elif "MIN" in bet_options and value in ("min", "mi", "mini", "minimum"):
                            bet_level = 1
                            Pay_bet(actor, 1 * rate)
                            print("Bet 1.")
                            confirmed = True
                            break
                        elif "MED" in bet_options and value in ("med", "me", "mid", "middle", "medium"):
                            bet_level = 2
                            Pay_bet(actor, 2 * rate)
                            del raise_options[:1]
                            print("Bet 2.")
                            confirmed = True
                            break
                        elif "MAX" in bet_options and value in ("max", "ma", "maxim", "maximum"):
                            bet_level = 3
                            Pay_bet(actor, 3 * rate)
                            raise_options.clear()
                            print("Bet 3!")
                            confirmed = True
                            break
                        else:
                            print("Please state your action clearly.")
                            continue
                    if confirmed:
                        break
                elif "Call" in options and p_order in ("call", "c"):  # callが選択肢にある場合にコールを選んだ場合
                    Pay_bet(actor, call_amount)
                    actor.all_in = actor.chips == 0
                    print("Call.")
                    return
                elif "Raise" in options and p_order in ("raise", "r"):  # raiseが選択肢にある場合にレイズを選んだ場合
                    confirmed = False  # レイズ有無の判定
                    while True:  # raise内の選択ループ処理
                        r_value = input(f"Raise size? {' , '.join(raise_options)} , '◀ Back' : ").lower().strip(" !.")
                        if r_value in ("back", "b", "◀ back", "◀back", "◀", "◀b", "◀ b"):  # backを選んだら戻る
                            break
                        elif "MED" in raise_options and r_value in ("med", "me", "mid", "middle", "medium"):
                            bet_level = 2
                            Pay_bet(actor, 2 * rate - actor.round_bet)
                            del raise_options[:1]
                            print("Make it 2.")
                            confirmed = True
                            break                            
                        elif "MAX" in raise_options and r_value in ("max", "ma", "maxim", "maximum"):
                            bet_level = 3
                            Pay_bet(actor, 3 * rate - actor.round_bet)
                            raise_options.clear()
                            print("Raise to 3!")
                            confirmed = True
                            break
                        else:
                            print("Please state your action clearly.")
                            continue
                    if confirmed:
                        break
                elif "Double Down!!" in options and p_order in ("double down", "d", "dd", "double", "down", "w"):  # raiseが選択肢にある場合にレイズを選んだ場合
                    confirmed = False
                    while True:
                        ready = input("Believe in victory...! 'GO!' , 'Wait' : ").lower().strip(" !.")
                        if ready in ("go", "g", "double down", "d", "dd", "double", "down"):
                            bet_level = 4
                            Pay_bet(actor, 3 * rate, 3 * rate)
                            raise_options.clear()
                            actor.d_down = True
                            print("DOUBLE DOWN!!")
                            confirmed = True
                            break
                        elif ready in ("wait", "w", "back", "b"):
                            break
                        else:
                            print("Speak up!")
                            continue
                    if confirmed:
                        break
                elif "BLAST UP!!!" in options and p_order in ("blast up", "b", "bu", "u", "up", "blast", "call", "c", "double down", "d", "dd", "double", "down"):  # raiseが選択肢にある場合にレイズを選んだ場合
                    confirmed = False
                    while True:
                        ready = input("Shall we dance...? 'Gladly!' , 'Wait' : ").lower().strip(" !.")
                        if ready in ("go", "g", "gladly", "call", "c", "double down", "d", "dd", "double", "down"):
                            Pay_bet(actor, 3 * rate, 3 * rate)
                            raise_options.clear()
                            actor.d_down = True
                            actor.b_up = True
                            actor.all_in = actor.chips == 0
                            print("BLAST UP!!!")
                            return
                        elif ready in ("wait", "w", "back", "b"):
                            break
                        else:
                            print("Speak up!")
                            continue
                    if confirmed:
                        break
                elif "All-in" in options and p_order in ("all-in", "all in", "ai", "a", "all", "in", "i"):
                    ready = input("Are you OK? 'Yes!' , 'No' : ").lower().strip(" !.")
                    if ready in ("all-in", "all in", "all", "a", "ai", "in", "i", "yes", "y", "ok", "o","sure","s", "of course"):
                        Pay_bet(actor, actor.chips)
                        actor.all_in = True
                        confirmed = True
                        if actor.round_bet >= 2 * rate:
                            bet_level = 2
                            raise_options.clear()
                        elif actor.round_bet >= 1 * rate:
                            bet_level = 1
                            del raise_options[:1]
                        break
                    elif ready in ("no", "n", "non"):
                        continue
                    else:
                        print("Please state your action clearly.")
                        continue                        
                elif p_order in ("fold", "f"):
                    sure = input("Are you sure? 'Yes' , 'No' : ").lower().strip(" !.")
                    if sure in ("yes", "y", "go", "g", "sure", "s", "final answer", "lock it in", "yeah"):
                        actor.fold = True
                        print("I fold.")
                        break
                    else:
                        continue
                else:
                    print("Please state your action clearly.")
                    continue

 

def P_Draw_round(player, decks):  # プレイヤーのドローラウンド処理
    while True:  # breakルートへ分岐するまでループ
        Show_hand(player.hole, player.up)
        select = input("'Hit' or 'Stand' ? : ").lower().strip(" !.")  # 入力確認
        if select in ("h", "hit"):  #hitを選択した場合
            player.Draw(decks)
            up_result = Open_result(player.up, True)
            if up_result > 20:  # アップカードの合計値が20より大きい場合は負け確定
                player.bust = True
                Show_hand(player.hole, player.up)
                print("BUST!!!")
                break
            elif up_result == 20:  # オープン20状態は強制stand
                player.open20 = True
                if hands_result(player.hole ,player.up) == 21:  # ホール1+オープン20だと
                    Show_hand(player.hole, player.up)
                    print("ULTRA 21 !!!")
                    break
                else:  # ハンドの合計値が22以上だとショーダウン時確定負け
                    print("BUST coming soon...")
                    break
        elif select in ("s", "stand"):  # standでループ終了
            break
        else:
            print("Enter 'Hit' or 'Stand' !")


def E_Draw_round(enemy, decks):
    if enemy.d_down or enemy.b_up:
            enemy.Draw(decks)
            up_result = Open_result(enemy.up, True)
            Show_opponent(enemy.hole, enemy.up)
            if up_result > 20:  # アップカードの合計値が20より大きい場合は負け確定
                enemy.bust = True
                print("BUST!!!")
                return

            elif up_result == 20:  # オープン20
                enemy.open20 = True
                says = random.choice(["You got this... right?", "Oh, come on. Only twenty!", "Okay, now it's a game!"])
                print(says)
                return

            else:  # アップ合計19以下。ホール込みのバーストは公開しない
                says = random.choice(["All that for this?", "Hah! We can work with that.", "See? We're still in this!"])
                print(says)
                return

    Show_opponent(enemy.hole, enemy.up)
    while CPU_Draw_action(enemy, enemy.levels, player) == "Hit":
        enemy.Draw(decks)
        up_result = Open_result(enemy.up, True)
        Show_opponent(enemy.hole, enemy.up)

        if up_result > 20:
            enemy.bust = True
            print("Enemy busts!")
            break
        if up_result == 20:
            enemy.open20 = True
            print("Enemy must stand!")
            break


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


def Settle(player, enemy, judge):  # 精算処理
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
            winner.chips += total_bet + ANTE *2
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


def Stage_result(player, enemy):  # ゲーム終了後の処理
    global stages, fv_count

    if stages < 3:  # 1st stageと2nd stageの処理
        if player.chips > enemy.chips:  # プレイヤーのチップが多い場合
            if enemy.chips == 0:  # 対戦相手のチップ数が0の場合は完全勝利
                print("Flawless Victory!!!")
                fv_count += 1
            else:  # 両者のチップが1以上の場合
                print("You Win!!")
            stages += 1

        else:  # 対戦相手のチップが多い場合
            print("You Lose...")
            sys.exit()
    elif stages == 3:  # Final stageの処理
        if player.chips > enemy.chips:  # プレイヤーのチップが多い場合
            if enemy.chips == 0:  # 対戦相手のチップ数が0の場合は完全勝利
                print("Flawless Victory!!!")
                fv_count += 1
                if fv_count ==3:  # 上位ステージ進出判定
                    print("You are the Winner!!!", "And...", "The Champion is coming...!!", sep="\n")
                    stages += 1

                else:
                    print("GAME CLEAR!!!", "Thank you for playing!!", sep="\n")
                    sys.exit()               
            else:  # 両者のチップが1以上の場合
                print("You are the Winner!!!", "Thank you for playing!!", sep="\n")
                sys.exit()
        else:
            print("You Lose...")
            sys.exit()    
    else:  # Ex stageの処理
        if not enemy.boss_unleashed:  # 通常EX Stageの処理
            if player.chips > enemy.chips:  # プレイヤーのチップが多い場合
                print("CONGRATULATIONS!!!!", "You are the Champion!!!", sep="\n")
                sys.exit()
            else:  # 対戦相手のチップが多い場合
                print("You Lose...", "Go Next...!", sep="\n")
                sys.exit()            
        else:  # 上位ステージの処理
            if enemy.chips <= 0 and player.chips > 0:  # 対戦相手のチップが無くなった場合
                print("ULTRA VICTORYYYY!!!!!", "YOU ARE THE LEGEND!!!!", sep="\n")
                sys.exit()
            else:  # プレイヤーのチップが無くなった場合
                print("Defeat...", "Try again...!", sep="\n")
                sys.exit()


def Run_game():
    while True:
        player.chips = 30
        enemy.chips = 30
        stage_config = Stage_reset(stages)
        enemy.levels = stage_config["boss_level"]
        Turn_start()
        Stage_result(player, enemy)


if __name__ == "__main__":
    Run_game()
