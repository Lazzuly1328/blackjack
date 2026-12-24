import random, sys
from characters import Character, Boss
from enemy_ai import (CPU_Bet_action, 
                      CPU_Draw_action,               
                      Update_overconfidence
                      )
from betting import Pay_bet, Judge, Settle
from cards import card_label, Deal, make_deck, hands_result, Open_result
from display import Show_banker, Show_hand, Show_opponent, Line


stages = 1  # ステージ数
levels = stages  # 対戦相手のレベル

player = Character("Player", 20, True)  # プレイヤーのチップ数
enemy = Boss("Enemy", 20, levels)  # 対戦相手のチップ数、強さ、上位ステージ判定
players = [player, enemy]
actor, opponent = enemy, player  # 初期先行・後攻

turns = 0  # 初期ターン数
ANTE = 1  # 場代
fv_count = 0  # 完全勝利の回数をカウントする変数
both_bust = False  # 両敗北フラグ。オンになった時点で上位ステージ進出不可


def Stage_reset(stages):  # ステージ毎のリセット処理
    Line(2)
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
        if fv_count < 3 or both_bust:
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
        chara.start_chips = chara.chips
    shuffled = make_deck()  # シャッフルされたデッキを作り直す
    return shuffled  # シャッフルしたデッキを戻り値として返す        


def Show_chips(player, enemy, ante, *, player_diff=None, enemy_diff=None, settled=False):
    """支払い直後は今回の増減、精算後はターン全体の収支を表示する。"""
    for name, hand, diff in (("Player", player, player_diff), ("Enemy", enemy, enemy_diff)):
        change = ""
        if diff is not None:
            change = f" ({diff:+})" if diff else " (±0)"
        print(f"{name:<6} : {hand.chips:>2}{change}")
    if not settled:
        pot = player.paid + enemy.paid + ante * 2
        print(f"Pot    : {pot:>2}")


def Size_options(options, rate):
    # 番号は固定。チップ数は現在のレートで計算した、このラウンドの目標額。
    levels = {"MIN": 1, "MED": 2, "MAX": 3}
    return " , ".join(f"[{levels[name]}] {name} ({levels[name] * rate})" for name in options)


def Turn_start():  # 通常・覚醒ステージ共通のターン進行
    global ANTE, turns
    turn_limit = 30 if enemy.boss_unleashed else 15

    while turns < turn_limit and player.chips > 0 and enemy.chips > 0:
        deck = Turn_reset()
        turns += 1
        ANTE = ((turns - 1) // 10) + 1 if enemy.boss_unleashed else 1

        if player.chips < ANTE * 2 or enemy.chips < ANTE * 2:
            print("Not enough chips to continue...!")
            Line(1)
            break

        player.chips -= ANTE
        enemy.chips -= ANTE
        print("Paid ANTE.")
        Show_chips(player, enemy, ANTE, player_diff=-ANTE, enemy_diff=-ANTE)
        Line(1)

        if turns == turn_limit:
            print("THE LAST TURN!!!" if enemy.boss_unleashed else "Final Turn!!")
        else:
            print(f"Turn {turns} !!")

        Line(1)
        Deal(deck, enemy, players)
        Line(1)
        Show_opponent(enemy.hole, enemy.up)
        Line(1)
        Show_hand(player.hole, player.up)

        Line()
        Bet_round(player, enemy)
        Line(1)

        if not (player.fold or enemy.fold):
            if not enemy.banker:
                P_Draw_round(player, deck)
                Line(1)
                if not player.bust:
                    E_Draw_round(enemy, deck)
                    Line(1)
            else:
                E_Draw_round(enemy, deck)
                Line(1)
                if not enemy.bust:
                    P_Draw_round(player, deck)
                    Line(1)

        # 新たにベットできる場合だけ、第2ベットラウンドに進む
        if not (
            player.fold or enemy.fold
            or player.bust or enemy.bust
            or player.d_down or enemy.d_down            
            or player.b_up or enemy.b_up  # DDあってのBUなので実質意味ない部分
            or player.all_in or enemy.all_in
        ):
            Bet_round(player, enemy)
            Line(1)

        Resolve_turn(player, enemy)
        Line()

    if enemy.boss_unleashed and turns == turn_limit and player.chips >= ANTE * 2 and enemy.chips >= ANTE * 2:
        print("Time Over...")
        Line(1)
    print("Game Set!!")
    Line()


def Resolve_turn(player, enemy):
    global both_bust
    # Judge() が手札全体のバーストを記録する前に、公開バーストと区別する
    reached_showdown = not (player.fold or enemy.fold or player.bust or enemy.bust)
    player_ultra21 = False
    player_open20_failed = False
    if reached_showdown and player.open20:
        player_ultra21 = hands_result(player.hole, player.up) == 21
        player_open20_failed = not player_ultra21

    judgement = Judge(player, enemy)

    if judgement == "P_win":
        turn_result = "Win!"
    elif judgement == "E_win":
        turn_result = "Lose..."
    elif judgement == "D_lose":
        turn_result = "Double lose...!"
        both_bust = True
    else:
        turn_result = "Draw"

    Update_overconfidence(
        enemy,
        judgement,
        player_ultra21=player_ultra21,
        player_open20_failed=player_open20_failed,
    )
    Settle(player, enemy, judgement, ANTE)  # フォールド時も通常どおり精算

    p_diff = player.chips - player.start_chips
    e_diff = enemy.chips - enemy.start_chips
    Line()
    if reached_showdown:
        print("SHOWDOWN!")
        for name, hand in (("Player", player), ("Enemy", enemy)):
            cards = " ".join(card_label(card) for card in hand.hole + hand.up)
            total = hands_result(hand.hole, hand.up)
            print(f"{name:<6} : {cards}  |  Total : {total}")
        Line(1)

    print(turn_result)
    Show_chips(player, enemy, ANTE, player_diff=p_diff, enemy_diff=e_diff, settled=True)
    Line()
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
    else:  # 第2ベットラウンド開始時は同処理は行わない。代わりに.round_betをリセットする
        for chara in players:
            chara.round_bet = 0

    if bet_round_count == 1: 
        Show_banker(enemy.banker)
        Line()

    if not enemy.banker:  # ループ処理直後のactor入れ替え処理の為、先攻後攻の内部処理を逆転させておく
        To_enemy()
    else:
        To_player()

    Show_chips(player, enemy, rate)
    Line(1)

    while not actor.fold:  # ベットラウンドのループ処理。行動毎にactorを入れ替える
        if actor == player:
            To_enemy()
        else:
            To_player()

        options = []  # 選択肢。行動毎に変わるのでループ毎に内容をリセットする
        bet_options = []  # Bet選択肢。同上
        raise_options = []  # Raise選択肢。同上
        increases = {}  # AIアクションに必要なチップ数を辞書形式にまとめる
        chips_before = actor.chips
        step += 1  # ラウンド内のステップ数。
        
        # コールを宣言する際の支払額
        if bet_round_count == 1 and bet_level == 4:
            call_amount = max(0, 3 * rate - actor.round_bet)
        else:
            call_amount = max(0, opponent.round_bet - actor.round_bet)

        # 以下は選択肢を加える処理

        # Check
        check_after_dd = (  # 初手MAXに相手がDDした場合は、差額ゼロでCheckできる
            bet_round_count == 1
            and step == 3
            and opponent.d_down
            and actor.round_bet == 3 * rate
        )
        if step == 1 or check_after_dd:
            options.append("Check")
            increases["Check"] = 0

        # Bet    
        if bet_level == 0 and actor.chips > rate:
            options.append("Bet")

            # Bet内の選択肢も随時変わるようにする
            if actor.chips > 1 * rate:  # 最小ベットよりチップを持っていたらMIN追加。>=にしないのはオールインと被るから
                bet_options.append("MIN")
                increases["Bet_MIN"] = 1 * rate

            if actor.chips > 2 * rate:  # 中段ベットよりチップを持っていたらMED追加
                bet_options.append("MED")
                increases["Bet_MED"] = 2 * rate

            if actor.chips > 3 * rate:  # 最大ベットよりチップを持っていたらMAX追加
                bet_options.append("MAX")
                increases["Bet_MAX"] = 3 * rate

        # Raise
        if not opponent.all_in:
            # Raise内の選択肢も随時変わるようにする

            # 条件：ベット段階が1、チップが2（×レート）枚より多い ※既に支払った分は考慮する
            if bet_level == 1 and actor.chips > 2 * rate - actor.round_bet:
                raise_options.append("MED")
                increases["Raise_MED"] = 2 * rate - actor.round_bet

            # 条件：ベット段階が1か2、チップが3（×レート）枚より多い ※既に支払った分は考慮する
            if bet_level in (1, 2) and actor.chips > 3 * rate - actor.round_bet:
                raise_options.append("MAX")
                increases["Raise_MAX"] = 3 * rate - actor.round_bet

            # 中身が1つでも入っていたらRaiseを選択肢に追加
            if raise_options:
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
            increases["Double Down"] = 6 * rate

        # Call：通常ベットへの応答にも使える
        if bet_level != 4 and call_amount > 0 and actor.chips >= call_amount:
            options.append("Call")
            increases["Call"] = call_amount

        if bet_round_count == 1 and bet_level == 4:  # 条件：ベットラウンド進行度が1、ベット段階が4
            if call_amount > 0 and actor.chips >= call_amount:
                options.append("Call")
                increases["Call"] = call_amount

        # 非バンカーの初手のみ宣言可能
            if step == 2:
                if actor.chips >= 6 * rate:
                    options.append("BLAST UP!!!")
                    increases["BLAST UP"] = 6 * rate
                elif actor.chips > 3 * rate:
                    options.append("FULL BLAST!!!!")
                    increases["FULL BLAST"] = actor.chips

        # All-in
        if 0 < actor.chips <= 3 * rate - actor.round_bet:  # 所持チップがMAXベット以下（既に支払っていた分は考慮）の時
            options.append("All-in")
            increases["All-in"] = actor.chips

        # Fold
        options.append("Fold")  # フォールドは常に選択肢に入る
        increases["Fold"] = 0

        # CPUのベットアクション処理
        if actor == enemy:
            e_order = CPU_Bet_action(player, 
                                     enemy, 
                                     enemy.levels, 
                                     increases, 
                                     bet_level, 
                                     turns, 
                                     ANTE,
                                     bet_round_count,
                                     )

            if e_order == "Check":
                print("Enemy checks.")
                if check_after_dd:
                    return
                Line(1)
                continue
            elif e_order == "Bet_MIN":
                bet_level = 1
                Pay_bet(actor, 1 * rate)
                print(f"Enemy bets {actor.round_bet}.")
                Show_chips(player, enemy, rate, enemy_diff=actor.chips - chips_before)
                Line(1)
                continue
            elif e_order == "Bet_MED":
                bet_level = 2
                Pay_bet(actor, 2 * rate)
                print(f"Enemy bets {actor.round_bet}.")
                Show_chips(player, enemy, rate, enemy_diff=actor.chips - chips_before)
                Line(1)
                continue
            elif e_order == "Bet_MAX":
                bet_level = 3
                Pay_bet(actor, 3 * rate)
                print(f"Enemy bets {actor.round_bet}!")
                Show_chips(player, enemy, rate, enemy_diff=actor.chips - chips_before)
                Line(1)
                continue
            elif e_order == "Raise_MED":
                bet_level = 2
                Pay_bet(actor, 2 * rate - actor.round_bet)
                print(f"Enemy raises to {actor.round_bet}.")
                Show_chips(player, enemy, rate, enemy_diff=actor.chips - chips_before)
                Line(1)
                continue
            elif e_order == "Raise_MAX":
                bet_level = 3
                Pay_bet(actor, 3 * rate - actor.round_bet)
                print(f"Enemy raises to {actor.round_bet}!")
                Show_chips(player, enemy, rate, enemy_diff=actor.chips - chips_before)
                Line(1)
                continue
            elif e_order == "Call":
                Pay_bet(actor, call_amount)
                actor.all_in = actor.chips == 0
                print("Enemy calls.")
                Show_chips(player, enemy, rate, enemy_diff=actor.chips - chips_before)
                return
            elif e_order == "Double Down":
                bet_level = 4
                Pay_bet(actor, 3 * rate, 3 * rate)
                actor.d_down = True
                print("Enemy declares DOUBLE DOWN!!")
                Show_chips(player, enemy, rate, enemy_diff=actor.chips - chips_before)
                Line(1)
                continue
            elif e_order == "BLAST UP":
                Pay_bet(actor, 3 * rate, 3 * rate)
                actor.d_down = True
                actor.b_up = True
                actor.all_in = actor.chips == 0
                print("Enemy declares BLAST UP!!!")
                Show_chips(player, enemy, rate, enemy_diff=actor.chips - chips_before)
                return
            elif e_order == "FULL BLAST":
                Pay_bet(actor, 3 * rate, actor.chips - 3 * rate)
                actor.d_down = True
                actor.b_up = True
                actor.all_in = actor.chips == 0
                print("Enemy declares FULL BLAST!!!!")
                Show_chips(player, enemy, rate, enemy_diff=actor.chips - chips_before)
                return
            elif e_order == "All-in":
                Pay_bet(actor, actor.chips)
                actor.all_in = True
                print("Enemy goes All-in!")
                Show_chips(player, enemy, rate, enemy_diff=actor.chips - chips_before)
                if actor.round_bet >= 3 * rate:
                    bet_level = max(bet_level, 3)
                elif actor.round_bet >= 2 * rate:
                    bet_level = max(bet_level, 2)
                elif actor.round_bet >= 1 * rate:
                    bet_level = max(bet_level, 1)
                if bet_level == 4 or (call_amount > 0 and actor.round_bet <= opponent.round_bet):
                    return
                Line(1)
                continue
            elif e_order == "Fold":
                actor.fold = True
                print("Enemy folds.")
                return

        # プレイヤーのベットアクション処理
        if actor == player:
            while True:  # プレイヤーがactorだった場合のループ処理
                p_order = input(f"Your order? {' , '.join(options)} : ").lower().strip(" !.")
                Line(1)
                if "Check" in options and p_order in ("check", "c"):  # Checkが選択肢にある場合にチェックを選んだ場合
                    print("Check.")
                    if check_after_dd:
                        return
                    Line(1)
                    break
                elif "Bet" in options and p_order in ("bet", "b"):  # Betが選択肢にある場合にベットを選んだ場合
                    confirmed = False  # ベット有無の判定
                    while True:
                        value = input(f"Which bet? {Size_options(bet_options, rate)} , '◀ Back' : ").lower().strip(" !.")
                        Line(1)
                        if value in ("back", "b", "◀ back", "◀back", "◀", "◀b", "◀ b"):  # backを選んだら戻る
                            break
                        elif "MIN" in bet_options and value in ("1", "min", "mi", "mini", "minimum"):
                            bet_level = 1
                            Pay_bet(actor, 1 * rate)
                            print(f"Player bets {actor.round_bet}.")
                            Show_chips(player, enemy, rate, player_diff=actor.chips - chips_before)
                            Line(1)
                            confirmed = True
                            break
                        elif "MED" in bet_options and value in ("2", "med", "me", "mid", "middle", "medium"):
                            bet_level = 2
                            Pay_bet(actor, 2 * rate)
                            print(f"Player bets {actor.round_bet}.")
                            Show_chips(player, enemy, rate, player_diff=actor.chips - chips_before)
                            Line(1)
                            confirmed = True
                            break
                        elif "MAX" in bet_options and value in ("3", "max", "ma", "maxim", "maximum"):
                            bet_level = 3
                            Pay_bet(actor, 3 * rate)
                            print(f"Player bets {actor.round_bet}!")
                            Show_chips(player, enemy, rate, player_diff=actor.chips - chips_before)
                            Line(1)
                            confirmed = True
                            break
                        else:
                            print("Please state your action clearly.")
                            Line(1)
                            continue
                    if confirmed:
                        break
                elif "Call" in options and p_order in ("call", "c"):  # callが選択肢にある場合にコールを選んだ場合
                    Pay_bet(actor, call_amount)
                    actor.all_in = actor.chips == 0
                    print("Player calls.")
                    Show_chips(player, enemy, rate, player_diff=actor.chips - chips_before)
                    return
                elif "Raise" in options and p_order in ("raise", "r"):  # raiseが選択肢にある場合にレイズを選んだ場合
                    confirmed = False  # レイズ有無の判定
                    while True:  # raise内の選択ループ処理
                        r_value = input(f"Raise size? {Size_options(raise_options, rate)} , '◀ Back' : ").lower().strip(" !.")
                        Line(1)
                        if r_value in ("back", "b", "◀ back", "◀back", "◀", "◀b", "◀ b"):  # backを選んだら戻る
                            break
                        elif "MED" in raise_options and r_value in ("2", "med", "me", "mid", "middle", "medium"):
                            bet_level = 2
                            Pay_bet(actor, 2 * rate - actor.round_bet)
                            print(f"Player raises to {actor.round_bet}.")
                            Show_chips(player, enemy, rate, player_diff=actor.chips - chips_before)
                            Line(1)
                            confirmed = True
                            break                            
                        elif "MAX" in raise_options and r_value in ("3", "max", "ma", "maxim", "maximum"):
                            bet_level = 3
                            Pay_bet(actor, 3 * rate - actor.round_bet)
                            print(f"Player raises to {actor.round_bet}!")
                            Show_chips(player, enemy, rate, player_diff=actor.chips - chips_before)
                            Line(1)
                            confirmed = True
                            break
                        else:
                            print("Please state your action clearly.")
                            Line(1)
                            continue
                    if confirmed:
                        break
                elif "Double Down!!" in options and p_order in ("double down", "d", "dd", "double", "down", "w"):
                    confirmed = False
                    while True:
                        ready = input("Believe in victory...! 'GO!' , 'Wait' : ").lower().strip(" !.")
                        Line(1)
                        if ready in ("go", "g", "double down", "d", "dd", "double", "down"):
                            bet_level = 4
                            Pay_bet(actor, 3 * rate, 3 * rate)
                            actor.d_down = True
                            print("Player DOUBLE DOWN!!")
                            Show_chips(player, enemy, rate, player_diff=actor.chips - chips_before)
                            Line(1)
                            confirmed = True
                            break
                        elif ready in ("wait", "w", "back", "b"):
                            break
                        else:
                            print("Speak up!")
                            Line(1)
                            continue
                    if confirmed:
                        break
                elif "BLAST UP!!!" in options and p_order in ("blast up", "b", "bu", "u", "up", "blast", "double down", "d", "dd", "double", "down"):
                    confirmed = False
                    while True:
                        ready = input("Shall we dance...? 'Gladly!' , 'Wait' : ").lower().strip(" !.")
                        Line(1)
                        if ready in ("go", "g", "gladly", "blast up", "bu", "blast", "double down", "d", "dd", "double", "down"):
                            Pay_bet(actor, 3 * rate, 3 * rate)
                            actor.d_down = True
                            actor.b_up = True
                            actor.all_in = actor.chips == 0
                            print("Player BLAST UP!!!")
                            Show_chips(player, enemy, rate, player_diff=actor.chips - chips_before)
                            return
                        elif ready in ("wait", "w", "back", "b"):
                            break
                        else:
                            print("Speak up!")
                            Line(1)
                            continue
                    if confirmed:
                        break
                elif "FULL BLAST!!!!" in options and p_order in ("full blast", "fb", "full", "blast", "b", "double down", "d", "dd", "double", "down"):
                    confirmed = False
                    while True:
                        ready = input("Shall we dance...? 'Gladly!' , 'Wait' : ").lower().strip(" !.")
                        Line(1)
                        if ready in ("go", "g", "gladly", "full blast", "fb", "full", "blast", "double down", "d", "dd", "double", "down"):
                            Pay_bet(actor, 3 * rate, actor.chips - 3 * rate)
                            actor.d_down = True
                            actor.b_up = True
                            actor.all_in = actor.chips == 0
                            print("Player FULL BLAST!!!!")
                            Show_chips(player, enemy, rate, player_diff=actor.chips - chips_before)
                            return
                        elif ready in ("wait", "w", "back", "b"):
                            break
                        else:
                            print("Speak up!")
                            Line(1)
                            continue
                    if confirmed:
                        break
                elif "All-in" in options and p_order in ("all-in", "all in", "ai", "a", "all", "in", "i"):
                    ready = input("Are you OK? 'Yes!' , 'No' : ").lower().strip(" !.")
                    Line(1)
                    if ready in ("all-in", "all in", "all", "a", "ai", "in", "i", "yes", "y", "ok", "o","sure","s", "of course"):
                        Pay_bet(actor, actor.chips)
                        actor.all_in = True
                        print("Player goes All-in!")
                        Show_chips(player, enemy, rate, player_diff=actor.chips - chips_before)
                        if actor.round_bet >= 3 * rate:
                            bet_level = max(bet_level, 3)
                        elif actor.round_bet >= 2 * rate:
                            bet_level = max(bet_level, 2)
                        elif actor.round_bet >= 1 * rate:
                            bet_level = max(bet_level, 1)
                        if bet_level == 4 or (call_amount > 0 and actor.round_bet <= opponent.round_bet):
                            return
                        Line(1)
                        break
                    elif ready in ("no", "n", "non"):
                        continue
                    else:
                        print("Please state your action clearly.")
                        Line(1)
                        continue                        
                elif p_order in ("fold", "f"):
                    sure = input("Are you sure? 'Yes' , 'No' : ").lower().strip(" !.")
                    Line(1)
                    if sure in ("yes", "y", "go", "g", "sure", "s", "final answer", "lock it in", "yeah"):
                        actor.fold = True
                        print("I fold.")
                        return
                    else:
                        continue
                else:
                    print("Please state your action clearly.")
                    Line(1)
                    continue

 
def P_Draw_round(player, decks):  # プレイヤーのドローラウンド処理
    while True:  # breakルートへ分岐するまでループ
        if player.d_down:
            print("No turning back...!")
            Line(1)
            player.Draw(decks)
            Show_hand(player.hole, player.up)
            open_score = Open_result(player.up)
            total = hands_result(player.hole, player.up)
            if open_score == 20:
                player.open20 = True
                if total == 21:
                    Line(1)
                    print("ULTRA 21 !!!")
            elif 20 <= total <= 21:
                Line(1)
                print("Are you ready...?")
            return
        Show_hand(player.hole, player.up)
        select = input("'Hit' or 'Stand' ? : ").lower().strip(" !.")  # 入力確認
        if select in ("h", "hit"):  #hitを選択した場合
            Line(1)
            player.Draw(decks)
            up_result = Open_result(player.up)
            if up_result > 20:  # アップカードの合計値が20より大きい場合は負け確定
                player.bust = True
                Line(1)
                Show_hand(player.hole, player.up)
                print("BUST!!!")
                break
            elif up_result == 20:  # オープン20状態は強制stand
                player.open20 = True
                Line(1)
                if hands_result(player.hole ,player.up) == 21:  # ホール1+オープン20だと
                    Show_hand(player.hole, player.up)
                    print("ULTRA 21 !!!")
                    break
                else:  # ハンドの合計値が22以上だとショーダウン時確定負け
                    print("BUST coming soon...")
                    break
            Line(1)
        elif select in ("s", "stand"):  # standでループ終了
            break
        else:
            Line(1)
            print("Enter 'Hit' or 'Stand' !")
            Line(1)


def E_Draw_round(enemy, decks):
    if enemy.d_down or enemy.b_up:
        enemy.Draw(decks)
        Line(1)
        up_result = Open_result(enemy.up)
        Show_opponent(enemy.hole, enemy.up)
        Line(1)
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
        Line(1)
        enemy.Draw(decks)
        Line(1)
        up_result = Open_result(enemy.up)
        Show_opponent(enemy.hole, enemy.up)

        if up_result > 20:
            enemy.bust = True
            Line(1)
            print("Enemy busts!")
            break
        if up_result == 20:
            enemy.open20 = True
            Line(1)
            print("Enemy must stand!")
            break

    if not (enemy.bust or enemy.open20):
        Line(1)
        print("Enemy stands.")


def Ask_retry():  # 終了時のリトライ確認
    global stages, fv_count, ANTE, both_bust
    while True:
        Line(3)
        ans = input("Play again from 1st Stage? 'Yes' , 'No' : ").lower().strip(" !.")
        Line(1)
        if ans in ("yes", "y", "ok", "o", "retry", "r", "again", "play"):
            stages = 1
            fv_count = 0
            ANTE = 1
            enemy.boss_unleashed = False
            enemy.banker = False
            both_bust = False
            return
        elif ans in ("no", "n", "quit", "q", "exit", "end"):
            print("Thank you for playing !")
            Line(3)
            sys.exit()
        else:
            print("Please state your action clearly.")
            Line(1)


def Stage_result(player, enemy):  # ゲーム終了後の処理
    global stages, fv_count
    Line(3)

    if stages < 3:  # 1st stageと2nd stageの処理
        if player.chips > enemy.chips:  # プレイヤーのチップが多い場合
            if enemy.chips < ANTE * 2:  # 対戦相手が場代＋MINベットを払えない場合は完全勝利
                print("Flawless Victory!!!")
                fv_count += 1
            else:
                print("You Win!!")
            stages += 1
        elif player.chips == enemy.chips:  # 引き分け
            print("Draw...")
            Ask_retry()
        else:  # 対戦相手のチップが多い場合
            print("You Lose...")
            Ask_retry()
    elif stages == 3:  # Final stageの処理
        if player.chips > enemy.chips:  # プレイヤーのチップが多い場合
            if enemy.chips < ANTE * 2:  # 対戦相手が場代＋MINベットを払えない場合は完全勝利
                print("Flawless Victory!!!")
                fv_count += 1
                if fv_count == 3:  # 上位ステージ進出判定
                    print("You are the Winner!!!", 
                          "And...", "The Champion is coming...!!", 
                          sep="\n")
                    stages += 1
                else:
                    print("GAME CLEAR!!!", 
                          "Thank you for playing!!", 
                          sep="\n")
                    Ask_retry()
            else:
                print("You are the Winner!!!", 
                      "Thank you for playing!!", 
                      sep="\n")
                Ask_retry()
        elif player.chips == enemy.chips:  # 引き分け
            print("Draw...")
            Ask_retry()
        else:
            print("You Lose...")
            Ask_retry()

    # 勝敗条件を通常ステージと統一・演出を変更予定

    else:  # Ex stageの処理
        if not enemy.boss_unleashed:  # 通常EX Stageの処理
            if player.chips > enemy.chips:  # プレイヤーのチップが多い場合
                if enemy.chips < ANTE * 2:  # 対戦相手が場代＋MINベットを払えない場合は完全勝利   
                    print("CONGRATULATIONS!!!!", 
                          "You are the Champion!!!", 
                          sep="\n")
                else:
                    print("Well played!", 
                          "Yet... I know you can go even further.", 
                          sep="\n")
            elif player.chips == enemy.chips:  # 引き分け
                print("Draw.",
                      "So close!", 
                      sep="\n")
            else:  # 対戦相手のチップが多い場合
                print("You Lose...", 
                      "Go Next...!", 
                      sep="\n")
        else:  # 上位ステージの処理
            if player.chips > enemy.chips:  # プレイヤーのチップが多い場合
                if enemy.chips < ANTE * 2:  # 対戦相手が場代＋MINベットを払えない場合は完全勝利
                    print("UNBELIEVABLE!!!!!!",
                          "A NEW LEGEND IS BORN!!!!",
                          sep="\n")
                else:
                    print("EXCELLENT!!!!", 
                          "You are the ONE!!!", 
                          sep="\n")
            elif player.chips == enemy.chips:  # 引き分け
                print("Draw.",
                      "So close!", 
                      sep="\n")
            else:  # 対戦相手のチップが多い場合
                print("You Lose...", 
                      "Go Next...!", 
                      sep="\n")
        Ask_retry()


def Run_game():
    while True:
        player.chips = 20
        enemy.chips = {1: 10, 2: 15, 3: 20, 4: 30}[stages]
        stage_config = Stage_reset(stages)
        enemy.levels = stage_config["boss_level"]
        Line(2)
        Turn_start()
        Stage_result(player, enemy)


if __name__ == "__main__":
    Run_game()
