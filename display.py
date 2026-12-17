from cards import card_label, hands_result, Open_result


def Show_banker(is_banker):  # バンカー表示
    if is_banker:
        print("Enemy is Banker!")
    else:
        print("You are Banker!")


def Show_hand(hole, up):  # プレイヤーの手札情報確認処理
    h_card = []
    u_card = []
    for card in hole:
        h_card.append(card_label(card))
    for card in up:
        u_card.append(card_label(card))
    print(f"Face Down / {' '.join(h_card)}")
    print(f"Face Up   / {' , '.join(u_card)}")
    print(f"Total : {hands_result(hole, up)} (Open : {Open_result(up, True)})")


def Show_opponent(hole, up):  # 対戦相手の手札情報確認処理
    h_card = []
    u_card = []
    for card in hole:  # 伏せハンド2枚以上のルール作成時に応用する用の処理コード
        card = "??"
        h_card.append(card)
    for card in up:
        u_card.append(card_label(card))
    print(f"Face Down / {' '.join(h_card)}")
    print(f"Face Up   / {' , '.join(u_card)}")
    print(f"Total : ?? (Open : {Open_result(up, True)})")


LINE_LENGTH = 40


def Line(lines=None):
    if lines == 1:
        print("-" * LINE_LENGTH)
    elif lines == 2:
        print("=" * LINE_LENGTH)
    elif isinstance(lines, str):
        print("/" * LINE_LENGTH)
    else:
        print("~" * LINE_LENGTH)