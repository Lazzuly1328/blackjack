from characters import Character, Boss
import random, sys
from cards import cards, card_label, hands_result
from display import Show_banker, Show_hand, Show_opponent, Line


stages = 1  # ステージ数
levels = stages  # 対戦相手のレベル

player = Character("Player", 30, True)  # プレイヤーのチップ数
enemy = Boss("Enemy", 30, levels, False)  # 対戦相手のチップ数、強さ、上位ステージ判定
players = [player, enemy]

ANTE = 1  # 場代
fv_count = 0  # 完全勝利の回数をカウントする変数


def Stage_reset(stages):  # ステージ毎のリセット処理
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
    for chara in players:
        chara.hole.clear()  # ハンドのリセット
        chara.up.clear()
        chara.bet = 0  # ベット額のリセット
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


def Turn_start():  # ターン前の処理
    global ANTE
    turns = 0  # 初期ターン数
    if enemy.boss_unleashed == False:  # 上位ステージ以外の処理
        while turns < 10:  # ターンのループ処理開始
            deck = Turn_reset()  # デッキとハンドを初期状態にする
            turns += 1
            player.chips -= ANTE
            enemy.chips -= ANTE
            if turns == 10:  # 最終ターンの場合はFinal Turn!!と表示する
                print("Final Turn!!")
            else:  # 最終ターン以外はターン数を表示する
                print(f"Turn {turns} !!")
            Deal(deck)  # カードを配る
            Show_opponent(enemy.hole, enemy.up)  # 合計値の表示
            Show_hand(player.hole, player.up)

            # ここにゲームのロジックを追加することができます

        print("Game Set!!")  # 最終ターンが終わった後はループ終了
    else:  # 上位ステージの処理
        while player.chips > 0 and enemy.chips > 0:  # どちらかのチップが尽きるまで継続
            deck = Turn_reset()  # デッキとハンドを初期状態にする
            turns += 1
            ANTE = ((turns -1) // 10) + 1
            player.chips -= ANTE
            enemy.chips -= ANTE
            if turns > 30:  # 制限ターンの超過判定
                print("Time Over...")
                break
            if turns == 30:  # 最終ターンの表示
                print("THE LAST TURN!!!")
            else:  # 1～29ターンまでの表示
                print(f"Turn {turns} !!")
            Deal(deck)  # カードを配る
            Show_opponent(enemy.hole, enemy.up)  # 合計値の表示
            Show_hand(player.hole, player.up)

            # ここにゲームのロジックを追加することができます

        print("Game Set!!")


def Bet_round(player, enemy):
    while True:
        if not enemy.banker:
            P_order = input("Your order? 'Check' , 'Bet' , 'Double Down' , 'Fold' : ")
            if P_order == "Check":
                pass
            elif P_order == "Bet":
                value = input("Your bet value? 'MIN' , 'MED' , 'MAX' , '◀ Back' : ")
                if 


def P_Draw_round(decks):  # プレイヤーのドローラウンド処理
    while True:  # breakルートへ分岐するまでループ
        Show_hand(player.hole, player.up)
        select = input("'Hit' or 'Stand' ? : ")  # 入力確認
        if select.lower() in ("h", "hit"):  #hitを選択した場合
            player.Draw(decks)
            up_result = hands_result([], player.up)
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
        elif select.lower() in ("s", "stand"):  # standでループ終了
            break
        else:
            print("Enter 'Hit' or 'Stand' !")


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
    if True in (player.open20, enemy.open20):  # 同ランクならULTRA21側が勝つ
        if not player.open20:
            return "E_win"
        elif not enemy.open20:
            return "P_win"
        return "Draw"
    elif True in (player.blackjack, enemy.blackjack):  # ULTRA21がない場合はBJが優位
        if not player.blackjack:
            return "E_win"
        elif not enemy.blackjack:
            return "P_win"
        return "Draw"
    return "Draw"


def Settle(player, enemy, judge):  # 精算処理
    reserve = player.bet - enemy.bet  # ベットの差異を算出
    pocket = abs(reserve)  # ポケット（オールインを上回る分のベット額）
    bets = min(player.bet, enemy.bet)  # ポケットの処理を補助する変数
    total_bet = bets * 2  # ポケット分を除いた全ベット額の合計
    if judge == "P_win":  # プレイヤーの勝利時の処理
        if enemy.fold:  # 対戦相手がフォールド負けだった場合
            player.chips += total_bet + ANTE *2
        elif player.d_down:  # ダブルダウンの処理
            if enemy.d_down:  # 両者ダブルダウンの場合はリスクとリターンが倍増する
                player.chips += total_bet * 2 + ANTE * 2
                enemy.chips -= total_bet * 2
            else:  # 自分だけダブルダウンしていた場合
                player.chips += total_bet + ANTE *2
                enemy.chips -= total_bet // 4
        else:  # 通常勝利の場合
            player.chips += total_bet + ANTE * 2
    elif judge == "E_win":  # 対戦相手の勝利時の処理
        if player.fold:  # プレイヤーがフォールド負けだった場合
            enemy.chips += total_bet + ANTE *2
        elif enemy.d_down:  # ダブルダウンの処理
            if player.d_down:  # 両者ダブルダウンの場合はリスクとリターンが倍増する
                enemy.chips += total_bet * 2 + ANTE * 2
                player.chips -= total_bet * 2
            else:  # 自分だけダブルダウンしていた場合
                enemy.chips += total_bet + ANTE * 2
                player.chips -= total_bet // 4
        else:  # 通常勝利の場合
            enemy.chips += total_bet + ANTE* 2
    elif judge == "Draw":  # 引き分け処理。賭け金は持ち戻し
        player.chips += bets + ANTE
        enemy.chips += bets + ANTE
    else:  # 両敗北。賭け金はお互いに全損失
        pass
    if reserve > 0:  # ポケットは持ち主返却
        player.chips += pocket
    elif reserve < 0:
        enemy.chips += pocket
    else:
        pass


def Stage_result(P_chips, E_chips):  # ゲーム終了後の処理
    global stages, fv_count
    if stages < 3:  # 1st stageと2nd stageの処理
        if P_chips > E_chips:  # プレイヤーのチップが多い場合
            if E_chips == 0:  # 対戦相手のチップ数が0の場合は完全勝利
                print("Flawless Victory!!!")
                fv_count += 1
            else:  # 両者のチップが1以上の場合
                print("You Win!!")
            stages += 1
            Stage_reset(stages)
        else:  # 対戦相手のチップが多い場合
            print("You Lose...")
            sys.exit()
    elif stages == 3:  # Final stageの処理
        if P_chips > E_chips:  # プレイヤーのチップが多い場合
            if E_chips == 0:  # 対戦相手のチップ数が0の場合は完全勝利
                print("Flawless Victory!!!")
                fv_count += 1
                if fv_count ==3:  # 上位ステージ進出判定
                    print("You are the Winner!!!", "And...", "The Champion is coming...!!", sep="\n")
                    stages += 1
                    Stage_reset(stages)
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
            if P_chips > E_chips:  # プレイヤーのチップが多い場合
                print("CONGRATULATIONS!!!!", "You are the Champion!!!", sep="\n")
                sys.exit()
            else:  # 対戦相手のチップが多い場合
                print("You Lose...", "Go Next...!", sep="\n")
                sys.exit()            
        else:  # 上位ステージの処理
            if P_chips:  # 対戦相手のチップが無くなった場合
                print("ULTRA VICTORYYYY!!!!!", "YOU ARE THE LEGEND!!!!", sep="\n")
                sys.exit()
            else:  # プレイヤーのチップが無くなった場合
                print("Defeat...", "Try again...!", sep="\n")
                sys.exit()


Turn_start()