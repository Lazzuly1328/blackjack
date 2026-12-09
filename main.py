from characters import Character, Boss
import random, sys
from cards import cards, card_label, hands_result
from display import Show_banker, Show_hand, Show_opponent, Line


stages = 1  # ステージ数
levels = stages  # 対戦相手のレベル

player = Character("Player", 30, True)  # プレイヤーのチップ数
enemy = Boss("Enemy", 30, levels, False)  # 対戦相手のチップ数、強さ、上位ステージ判定
players = [player, enemy]


fv_count = 0  # 完全勝利の回数をカウントする変数


def Stage_Reset(stages):  # ステージ毎のリセット処理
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


def Round_Reset():  # ラウンド毎のリセット処理
    for chara in players:
        chara.hole.clear()  # ハンドのリセット
        chara.up.clear()
        chara.bust = False  # バーストとフォールド判定のリセット
        chara.fold = False
        chara.open20 = False  # オープン20判定のリセット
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


def Round_Start():  # ラウンド前の処理
    rounds = 0  # 初期ラウンド数
    if enemy.boss_unleashed == False:  # 上位ステージ以外の処理
        while rounds < 10:  # ラウンドのループ処理開始
            deck = Round_Reset()  # デッキとハンドを初期状態にする
            rounds += 1
            if rounds == 10:  # 最終ラウンドの場合はFinal Round!!と表示する
                print("Final Round!!")
            else:  # 最終ラウンド以外はラウンド数を表示する
                print(f"Round {rounds} !!")
            Deal(deck)  # カードを配る
            Show_opponent(enemy.hole, enemy.up)  # 合計値の表示
            Show_hand(player.hole, player.up)
            # ここにゲームのロジックを追加することができます
        print("Game Set!!")  # 最終ラウンドが終わった後はループ終了
    else:  # 上位ステージの処理
        while player.chips > 0 and enemy.chips > 0:  # どちらかのチップが尽きるまで継続
            deck = Round_Reset()  # デッキとハンドを初期状態にする
            rounds += 1
            if rounds > 30:  # 制限ラウンドの超過判定
                print("Time Over...")
                break
            if rounds == 30:  # 最終ラウンドの表示
                print("THE LAST ROUND!!!")
            else:  # 1～29ラウンドまでの表示
                print(f"Round {rounds} !!")
            Deal(deck)  # カードを配る
            Show_opponent(enemy.hole, enemy.up)  # 合計値の表示
            Show_hand(player.hole, player.up)

            # ここにゲームのロジックを追加することができます
        print("Game Set!!")


def P_draw_phase(decks):  # プレイヤーのドローフェーズ処理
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


def Result(P_chips, E_chips):  # ゲーム終了後の処理
    if stages < 3:  # 1st stageと2nd stageの処理
        if P_chips > E_chips:  # プレイヤーのチップが多い場合
            if E_chips == 0:  # 対戦相手のチップ数が0の場合は完全勝利
                print("Flawless Victory!!!")
                fv_count += 1
            else:  # 両者のチップが1以上の場合
                print("You Win!!")
            stages += 1
            Stage_Reset(stages)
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
                    Stage_Reset(stages)
            else:  # 両者のチップが1以上の場合
                print("You are the Winner!!!", "Thank you for playing!!", sep="\n")
                sys.exit()
        else:
            print("You Lose...")
            sys.exit()    
    else:  # Ex stageの処理
        if not enemy.boss_unleashed:  # 通常EX Stageの処理
            if P_chips > E_chips:  # プレイヤーのチップが多い場合
                print("You are the Winner!!!", "Thank you for playing!!", sep="\n")
                sys.exit()
            else:  # 対戦相手のチップが多い場合
                print("You Lose...", "Go Next...!", sep="\n")
                sys.exit()            
        else:  # 上位ステージの処理
            if player.chips:  # 対戦相手のチップが無くなった場合
                print("CONGRATULATIONS!!!!", "You are the Champion!!!", sep="\n")
                sys.exit()
            else:  # プレイヤーのチップが無くなった場合
                print("Defeat...", "Try again...!", sep="\n")
                sys.exit()


Round_Start()